"""Re-read a recorded Push-T demonstration from disk and judge it. Never imports the simulator.

    python sim/push_t/verify_demo.py <episode directory> ...
"""

import json
import sys
from pathlib import Path

import numpy as np

from block_geometry import coverage, planar_pose, pose_error
from record import CAMERAS, read_episode, read_frame
from verify_episode import valid_action

MAX_GOAL_DISTANCE_M = 0.010
MAX_GOAL_ANGLE_DEG = 5.0
MAX_UNTOUCHED_MOTION_M = 0.0005  # between two rows without tool contact
STOP_WINDOW_ROWS = 10
STOP_TOLERANCE_M = 0.0001


def verify_demo(directory):
    directory = Path(directory).expanduser()
    metadata, rows = read_episode(directory)
    checks, failures, m = {}, [], {}

    def check(name, ok, detail):
        checks[name] = bool(ok)
        if not ok:
            failures.append(f"{name}: {detail}")

    keys = [(r["episode_id"], r["step_id"]) for r in rows]
    check("row_keys_unique_and_contiguous", keys == [(directory.name, k) for k in range(len(rows))], len(rows))
    size, bad, unmatched = metadata["image_size"], [], []
    for camera in CAMERAS:
        files = {str(p.relative_to(directory)) for p in (directory / "frames" / camera).iterdir()}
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
                bad.append(path)
    check("frame_keys_match_rows", not unmatched, unmatched[:3])
    check("frame_embedded_keys", not bad, bad[:3])
    times = np.array([r["sim_time"] for r in rows])
    error = np.abs(times - np.arange(len(rows)) / metadata["control_hz"]).max()
    check("time_matches_control_rate", error < 1e-6, f"max error {error} s")
    joints = len(metadata["joint_names"])
    missing = [r["step_id"] for r in rows[:-1] if not valid_action(r["action"], joints)]
    check("actions_present_except_terminal", not missing and rows[-1]["action"] is None, missing[:5])

    group = {geom: name for name, geoms in metadata["geoms"].items() for geom in geoms}
    unexpected, touched = {}, []
    for row in rows:
        pairs = [frozenset(group.get(g, g) for g in c["geoms"]) for c in row["contacts"]]
        touched.append({"tool", "block"} in pairs or bool(row["tool_touched_block_since_last_row"]))
        for pair, contact in zip(pairs, row["contacts"]):
            if pair not in ({"tool", "block"}, {"block", "table"}):
                unexpected.setdefault(" / ".join(contact["geoms"]), row["step_id"])
    unexpected.update({name: "between rows" for name in metadata["unexpected_contacts_between_rows"]})
    check("no_unexpected_contacts", not unexpected, unexpected)
    check("pushed_by_the_tool", any(touched) and not touched[0], "never touched, or touched from the start")

    block = np.array([r["block_pose"]["position_m"] for r in rows])
    moved = np.linalg.norm(np.diff(block[:, :2], axis=0), axis=1)
    free = [d for d, before, after in zip(moved, touched, touched[1:]) if not before and not after]
    m["max_untouched_motion_mm"] = 1000 * max(free, default=0.0)
    check("block_moves_only_when_pushed", max(free, default=0) <= MAX_UNTOUCHED_MOTION_M, m["max_untouched_motion_mm"])
    residual = np.linalg.norm(block[-STOP_WINDOW_ROWS:] - block[-1], axis=1).max()
    check("stopped_at_end", residual <= STOP_TOLERANCE_M and not touched[-1], f"{1000 * residual:.3f} mm")

    start, end, goal = (planar_pose(p) for p in (rows[0]["block_pose"], rows[-1]["block_pose"], metadata["goal_pose"]))
    shape = [metadata["config"]["block"][k] for k in ("bar_size_m", "stem_size_m")]
    for name, pose in (("start", start), ("final", end)):
        distance, angle = pose_error(pose, goal)
        m[f"{name}_distance_mm"], m[f"{name}_angle_deg"] = 1000 * distance, float(np.rad2deg(angle))
        m[f"{name}_coverage"] = coverage(*shape, pose, goal)
    check(
        "goal_reached",
        distance <= MAX_GOAL_DISTANCE_M and np.rad2deg(angle) <= MAX_GOAL_ANGLE_DEG,
        f"{1000 * distance:.1f} mm, {np.rad2deg(angle):.1f} deg",
    )
    m["rows"], m["duration_s"], m["pushes"] = len(rows), float(times[-1]), len(metadata["pushes"])
    m["min_tcp_height_mm"] = 1000 * min(r["tcp_pose"]["position_m"][2] for r in rows)
    return {"passed": not failures, "checks": checks, "failures": failures, "measurements": m}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    reports = {d: verify_demo(d) for d in sys.argv[1:]}
    print(json.dumps(reports, indent=2))
    sys.exit(not all(r["passed"] for r in reports.values()))
