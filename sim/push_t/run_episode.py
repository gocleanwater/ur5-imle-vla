"""Run, record and verify one fixed-layout UR5 push.

    python sim/push_t/run_episode.py [--episode-id ID] [--output-root DIR]

Row k holds the state s[k] and the command u[k] applied during the physics step s[k] -> s[k+1].
After initialisation the arm moves only through its actuators and the block only through contact.
"""

import argparse
import datetime
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")

import mujoco
import numpy as np

import scene
from record import CAMERAS, EpisodeRecorder, frame_path
from verify_episode import verify_and_report


def touch_position(config):
    """TCP position at which the closed fingers just meet the centre of the bar's outer face."""
    block = config["block"]
    x, bar_y = block["initial_bar_center_xy_m"]
    y = bar_y - block["bar_size_m"][1] / 2 - config["gripper"]["finger_half_extent_y_m"]
    return [x, y, config["table"]["top_z_m"] + config["motion"]["tip_height_m"]]


def plan_tcp_path(config):
    """One TCP position per physics step; every segment starts and ends at rest (minimum jerk)."""
    motion, dt = config["motion"], config["timestep_s"]
    x, touch_y, low = touch_position(config)
    standoff = [x, touch_y - motion["standoff_m"], low]
    hover = [*standoff[:2], config["table"]["top_z_m"] + motion["hover_height_m"]]
    near = [x, touch_y - motion["touch_gap_m"], low]
    end = [x, touch_y + motion["push_distance_m"], low]
    phases, path = [], []
    for phase, start, stop in (
        ("settle", hover, hover),
        ("descend", hover, standoff),
        ("approach", standoff, near),
        ("push", near, end),
        ("hold", end, end),
    ):
        steps = round(motion[f"{phase}_s"] / dt)
        s = np.linspace(0, 1, steps)[:, None]
        path.append(np.array(start) + (10 * s**3 - 15 * s**4 + 6 * s**5) * np.subtract(stop, start))
        phases += [phase] * steps
    return phases, np.concatenate(path)


def solve_joint_targets(model, config, path, seed=None):
    """Damped least-squares IK along the path, each solve seeded by the previous one."""
    data = mujoco.MjData(model)  # planning copy, separate from the simulated state
    site = model.site("tcp").id
    q = np.array(config["robot"]["ik_seed_rad"] if seed is None else seed, dtype=float)
    goal_quat = np.array(scene.TOOL_DOWN_WXYZ)
    jacobian, error, quat, inverse, delta = np.zeros((6, model.nv)), np.zeros(6), *np.zeros((3, 4))
    targets = []
    for position in path:
        for _ in range(200):
            data.qpos[:6] = q
            mujoco.mj_kinematics(model, data)
            mujoco.mj_comPos(model, data)
            error[:3] = position - data.site_xpos[site]
            mujoco.mju_mat2Quat(quat, data.site_xmat[site])
            mujoco.mju_negQuat(inverse, quat)
            mujoco.mju_mulQuat(delta, goal_quat, inverse)
            mujoco.mju_quat2Vel(error[3:], delta, 1.0)
            if np.linalg.norm(error[:3]) < 1e-7 and np.linalg.norm(error[3:]) < 1e-7:
                break
            mujoco.mj_jacSite(model, data, jacobian[:3], jacobian[3:], site)
            j = jacobian[:, :6]
            step = j.T @ np.linalg.solve(j @ j.T + 1e-6 * np.eye(6), error)
            q = q + np.clip(step, -0.2, 0.2)
        else:
            raise RuntimeError(f"IK did not converge for TCP position {position}")
        targets.append(q.copy())
    return np.array(targets)


def pose(position, rotation):
    quat = np.array(rotation, dtype=float).ravel()
    if quat.size == 9:
        quat = np.empty(4)
        mujoco.mju_mat2Quat(quat, np.asarray(rotation).ravel())
    return {"position_m": np.asarray(position).tolist(), "quaternion_wxyz": quat.tolist()}


def read_contacts(model, data):
    """Merge contact points per pair of collision geoms."""
    pairs = {}
    force = np.zeros(6)
    for i in range(data.ncon):
        contact = data.contact[i]
        geoms = tuple(sorted(model.geom(int(g)).name for g in contact.geom))
        mujoco.mj_contactForce(model, data, i, force)
        distance, total = pairs.get(geoms, (np.inf, 0.0))
        pairs[geoms] = (min(distance, float(contact.dist)), total + float(force[0]))
    return [
        {"geoms": list(geoms), "distance_m": distance, "normal_force_n": total}
        for geoms, (distance, total) in sorted(pairs.items())
    ]


def read_state(model, data):
    """Everything below is derived from the same qpos, refreshed by the preceding mj_forward."""
    return {
        "tcp_pose": pose(data.site("tcp").xpos, data.site("tcp").xmat),
        "block_pose": pose(data.body("block").xpos, data.body("block").xquat),
        "wrist_link_pose": pose(data.body("wrist_3_link").xpos, data.body("wrist_3_link").xquat),
        "camera_poses": {c: pose(data.camera(c).xpos, data.camera(c).xmat) for c in CAMERAS},
        "joint_positions_rad": data.qpos[:6].tolist(),
        "contacts": read_contacts(model, data),
    }


def run_episode(config, output_root, episode_id):
    spec = scene.build_spec(config)
    model = spec.compile()
    phases, path = plan_tcp_path(config)
    targets = solve_joint_targets(model, config, path)
    steps = len(path)

    data = mujoco.MjData(model)
    data.qpos[:6] = targets[0]  # the only write to qpos: the initial layout
    initial_qpos = data.qpos.tolist()
    recorder = EpisodeRecorder(output_root, episode_id)
    size = config["image_size"]
    with mujoco.Renderer(model, size["height"], size["width"]) as renderer:
        for k in range(steps + 1):
            terminal = k == steps
            if not terminal:
                data.ctrl[:] = targets[k]
            mujoco.mj_forward(model, data)  # refresh derived quantities of s[k]; no integration
            images = {}
            for camera in CAMERAS:
                renderer.update_scene(data, camera=camera)
                images[camera] = renderer.render()
            row = {
                "episode_id": episode_id,
                "step_id": k,
                "sim_time": data.time,
                "phase": "terminal" if terminal else phases[k],
                "frames": {c: frame_path(c, k) for c in CAMERAS},
                **read_state(model, data),
                "action": None
                if terminal
                else {
                    "joint_targets_rad": data.ctrl.tolist(),
                    "tcp_waypoint": pose(path[k], scene.TOOL_DOWN_WXYZ),
                },
            }
            recorder.write(row, images)
            if not terminal:
                mujoco.mj_step(model, data)

    (recorder.directory / "scene.xml").write_text(spec.to_xml())
    identity = [1.0, 0.0, 0.0, 0.0]
    recorder.close(
        {
            "episode_id": episode_id,
            "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "row_semantics": "row k = state s[k] and command u[k] applied for s[k] -> s[k+1]; "
            "the terminal row has action null",
            "units": {"position": "m", "angle": "rad", "time": "s", "quaternion": "wxyz, world frame"},
            "timestep_s": model.opt.timestep,
            "physics_steps": steps,
            "joint_names": scene.JOINT_NAMES,
            "action_type": "joint position targets of the MuJoCo position actuators (data.ctrl)",
            "image_size": size,
            "cameras": list(CAMERAS),
            "fixed_tool": {
                "model": "Robotiq 2F-85 from robosuite, fingers fixed closed",
                "parent_link": "tool0",
                "tcp_in_tool0": {
                    "position_m": [0, 0, config["gripper"]["tcp_from_flange_m"]],
                    "quaternion_wxyz": identity,
                },
                **config["gripper"],
            },
            "block_frame": "origin at the centre of the bar; the stem extends along +y",
            "goal_pose": {"position_m": scene.goal_position(config), "quaternion_wxyz": identity},
            "geoms": scene.geom_groups(model),
            "initial_qpos": initial_qpos,
            "arm_gravity_compensation": True,
            "mujoco_version": mujoco.__version__,
            "config": config,
        }
    )
    return recorder.directory


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", type=Path, default=scene.CONFIG_PATH)
    parser.add_argument("--output-root", type=Path, default=Path("~/ur5-runs/push_t"))
    parser.add_argument("--episode-id", default=f"fixed_{datetime.datetime.now():%Y%m%d_%H%M%S}")
    args = parser.parse_args()
    directory = run_episode(scene.load_config(args.config), args.output_root, args.episode_id)
    return verify_and_report(directory)


if __name__ == "__main__":
    sys.exit(main())
