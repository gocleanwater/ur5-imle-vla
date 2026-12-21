"""Re-read a recorded episode from disk and judge it. Never imports the simulator.

    python sim/push_t/verify_episode.py <episode directory>
"""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from record import CAMERAS, read_episode, read_frame

MAX_DRIFT_M = 0.001
MIN_DISPLACEMENT_M = 0.010
STOP_WINDOW_STEPS = 25
STOP_TOLERANCE_M = 0.0001
CAMERA_POSITION_TOLERANCE_M = 1e-9
CAMERA_ROTATION_TOLERANCE_RAD = 1e-6


def rotation(quat):
    w, x, y, z = np.moveaxis(np.asarray(quat, dtype=float), -1, 0)
    return np.stack(
        [
            np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
            np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
            np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1),
        ],
        -2,
    )


def spread(positions, rotations):
    """Largest position (m) and angle (rad) deviation from the first pose."""
    chord = np.linalg.norm(rotations - rotations[0], axis=(1, 2)) / np.sqrt(8)
    return (
        float(np.linalg.norm(positions - positions[0], axis=1).max()),
        float(2 * np.arcsin(np.clip(chord, 0, 1)).max()),
    )


def poses(rows, get):
    items = [get(r) for r in rows]
    return np.array([p["position_m"] for p in items]), rotation([p["quaternion_wxyz"] for p in items])


def valid_action(action, joints):
    if not action:
        return False
    targets = action.get("joint_targets_rad") or []
    waypoint = action.get("tcp_waypoint") or {}
    values = [*targets, *waypoint.get("position_m", []), *waypoint.get("quaternion_wxyz", [])]
    return len(targets) == joints and len(values) == joints + 7 and bool(np.isfinite(values).all())


def verify_episode(directory):
    directory = Path(directory).expanduser()
    metadata, rows = read_episode(directory)
    episode_id, dt, size = directory.name, metadata["timestep_s"], metadata["image_size"]
    failures, checks, m = [], {}, {}

    def check(name, ok, detail):
        checks[name] = bool(ok)
        if not ok:
            failures.append(f"{name}: {detail}")

    # Records
    keys = [(r["episode_id"], r["step_id"]) for r in rows]
    check(
        "row_keys_unique_and_contiguous",
        keys == [(episode_id, k) for k in range(len(rows))],
        f"duplicates {[k for k, n in Counter(keys).items() if n > 1][:5]}, rows {len(rows)}",
    )
    m["rows"], m["physics_steps"], m["frames"] = len(rows), len(rows) - 1, {}
    unmatched, bad_frames = [], []
    for camera in sorted(CAMERAS):
        files = {p.relative_to(directory).as_posix() for p in (directory / "frames" / camera).iterdir()}
        m["frames"][camera] = len(files)
        listed = {r["frames"][camera]: (r["episode_id"], r["step_id"], camera) for r in rows}
        unmatched += sorted(files ^ set(listed))
        for path in sorted(files & set(listed)):
            try:
                key, image = read_frame(directory / path)
                ok = key == listed[path] and image.mode == "RGB" and image.size == (size["width"], size["height"])
                ok = ok and any(low != high for low, high in image.getextrema())
            except (OSError, KeyError, ValueError, SyntaxError):
                ok = False
            if not ok:
                bad_frames.append(path)
    check("frame_keys_match_rows", not unmatched, f"{len(unmatched)} unmatched, e.g. {unmatched[:3]}")
    check("frame_embedded_keys", not bad_frames, f"{len(bad_frames)} bad, e.g. {bad_frames[:3]}")

    expected_time = rows[0]["sim_time"] + dt * np.arange(len(rows))
    time_error = float(np.abs(np.array([r["sim_time"] for r in rows]) - expected_time).max())
    m["max_time_error_s"] = time_error
    check("time_step_matches_physics", time_error < 1e-9, f"max error {time_error} s")

    joints = len(metadata["joint_names"])
    bad_actions = [r["step_id"] for r in rows[:-1] if not valid_action(r["action"], joints)]
    check(
        "actions_present_except_terminal",
        not bad_actions and rows[-1]["action"] is None,
        f"bad steps {bad_actions[:5]}, terminal action {rows[-1]['action']}",
    )

    # Contacts
    group = {geom: name for name, geoms in metadata["geoms"].items() for geom in geoms}
    first, unexpected = None, {}
    for index, row in enumerate(rows):
        for contact in row["contacts"]:
            pair = {group.get(g, g) for g in contact["geoms"]}
            if pair == {"tool", "block"}:
                if first is None:
                    first = index
                    m["first_contact_step"] = row["step_id"]
                    m["first_contact_geoms"] = contact["geoms"]
            elif pair != {"block", "table"}:
                unexpected.setdefault(" / ".join(contact["geoms"]), row["step_id"])
    m["unexpected_contacts_first_step"] = unexpected
    check("no_unexpected_contacts", not unexpected, unexpected)
    touching = [
        [c["normal_force_n"] for c in r["contacts"] if {group.get(g) for g in c["geoms"]} == {"tool", "block"}]
        for r in rows
    ]
    forces = [sum(step) for step in touching if step]  # both fingertips may touch in the same step
    m["tool_block_contact_steps"] = len(forces)
    m["max_tool_block_normal_force_n"] = max(forces, default=0.0)
    check("tool_block_contact", first and max(forces) > 0, "no loaded contact after a contact-free start")

    # Block motion
    block = np.array([r["block_pose"]["position_m"] for r in rows])
    pre = block[: first or len(rows)]
    drift = float(np.linalg.norm(pre[:, :2] - pre[0, :2], axis=1).max())
    m["pre_contact_max_planar_drift_mm"] = 1000 * drift
    check("pre_contact_drift", drift <= MAX_DRIFT_M, f"{1000 * drift:.4f} mm")
    to_goal = np.array(metadata["goal_pose"]["position_m"])[:2] - block[0, :2]
    displacement = float((block[-1] - pre[-1])[:2] @ to_goal / np.linalg.norm(to_goal))
    m["net_goal_displacement_mm"] = 1000 * displacement
    check("net_goal_displacement", displacement >= MIN_DISPLACEMENT_M, f"{1000 * displacement:.4f} mm")
    window = block[-STOP_WINDOW_STEPS:]
    residual = float(np.linalg.norm(window - window[-1], axis=1).max())
    m["motion_in_last_steps_mm"] = 1000 * residual
    check("stopped_at_end", residual <= STOP_TOLERANCE_M, f"{1000 * residual:.4f} mm in {STOP_WINDOW_STEPS} steps")
    m["min_tcp_height_mm"] = 1000 * min(r["tcp_pose"]["position_m"][2] for r in rows)

    # Cameras
    position, orientation = poses(rows, lambda r: r["camera_poses"]["scene"])
    m["scene_camera_world_spread_m_rad"] = spread(position, orientation)
    wrist_p, wrist_r = poses(rows, lambda r: r["wrist_link_pose"])
    position, orientation = poses(rows, lambda r: r["camera_poses"]["wrist"])
    m["wrist_camera_world_travel_m"] = spread(position, orientation)[0]
    inverse = np.swapaxes(wrist_r, 1, 2)
    relative = (inverse @ (position - wrist_p)[..., None])[..., 0], inverse @ orientation
    m["wrist_camera_in_wrist_3_link_spread_m_rad"] = spread(*relative)
    for name, key in (
        ("scene_camera_fixed_in_world", "scene_camera_world_spread_m_rad"),
        ("wrist_camera_fixed_to_wrist_link", "wrist_camera_in_wrist_3_link_spread_m_rad"),
    ):
        ok = m[key][0] <= CAMERA_POSITION_TOLERANCE_M and m[key][1] <= CAMERA_ROTATION_TOLERANCE_RAD
        check(name, ok, f"spread {m[key]}")

    return {"passed": not failures, "checks": checks, "failures": failures, "measurements": m}


def verify_and_report(directory):
    report = verify_episode(directory)
    print(json.dumps(report, indent=2))
    print(f"{'PASS' if report['passed'] else 'FAIL'} {Path(directory).expanduser()}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(verify_and_report(sys.argv[1]))
