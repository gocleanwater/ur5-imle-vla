"""Record scripted Push-T demonstrations: random goal, random distant block, random arm start, several pushes.

    python sim/push_t/demo.py --seeds 0-9 [--workers 4] [--output-root DIR]

Before every push the block pose is read again, many straight pushes are tried in a copy of the
simulation, and the one that brings the block closest to the goal is executed. Row k holds the state
at 20 Hz and the command that moves the arm to the next row. Failed attempts are kept with the suffix
_failed, so that they cannot be mistaken for training data.
"""

import argparse
import datetime
import functools
import multiprocessing
import os
import sys
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")

import mujoco
import numpy as np
from scipy.spatial import ConvexHull

import scene
from block_geometry import corners, coverage, outline, pose_error, to_world, yaw_of
from libero_input import project
from record import CAMERAS, EpisodeRecorder, frame_path
from run_episode import pose, read_state, solve_joint_targets
from verify_demo import verify_demo

TIMESTEP_S = 0.0025
CONTROL_HZ = 20
SUBSTEPS = round(1 / CONTROL_HZ / TIMESTEP_S)
MIN_START_DISTANCE_M = 0.20  # between block and goal, which must not overlap either
WORKSPACE = np.array([[0.28, -0.36], [0.74, 0.32]])  # corners of the block and the goal start inside
IMAGE_MARGIN = 0.03  # and inside the square image given to the policy, with this margin
TOOL_WORKSPACE = np.array([[0.22, -0.46], [0.80, 0.42]])
TOOL_RADIUS_M = (0.24, 0.80)  # horizontal distance of the TCP from the robot base
START_TCP_HEIGHT_M = (0.08, 0.22)
TIP_HEIGHT_M, TRAVEL_HEIGHT_M = 0.01, 0.07
APPROACH_GAP_M = 0.015
PUSH_SPEED, TRAVEL_SPEED, VERTICAL_SPEED = 0.06, 0.20, 0.10  # mean speeds, m/s
MAX_PUSH_M = 0.40
MAX_PUSHES = 15
STOP_PERIODS = 15  # control periods at rest before the episode ends
PUSH_ANGLES = np.deg2rad([-25, 0, 25])
DONE_DISTANCE_M, DONE_ANGLE_RAD = 0.006, np.deg2rad(3)  # stricter than verify_demo


def demo_config(image_size=None):
    config = scene.load_config()
    config["timestep_s"] = TIMESTEP_S
    config["image_size"] = image_size or config["image_size"]
    return config


def block_shape(config):
    return config["block"]["bar_size_m"], config["block"]["stem_size_m"]


def goal_pose(config):
    return np.array([*config["goal"]["bar_center_xy_m"], config["goal"]["yaw_rad"]])


def tool_allowed(points):
    points = np.atleast_2d(points)[:, :2]
    radius = np.linalg.norm(points, axis=1)
    inside = (points >= TOOL_WORKSPACE[0]).all(1) & (points <= TOOL_WORKSPACE[1]).all(1)
    return inside & (radius >= TOOL_RADIUS_M[0]) & (radius <= TOOL_RADIUS_M[1])


def sample_layout(config, rng):
    """Random goal and block poses (x, y, yaw), far apart and both visible, and a random TCP start."""
    shape, camera = block_shape(config), config["cameras"]["scene"]

    def sample_pose():
        while True:
            candidate = np.array([*rng.uniform(*WORKSPACE), rng.uniform(-np.pi, np.pi)])
            points = corners(*shape, candidate)
            pixels = np.array([project(camera, [*p, config["table"]["top_z_m"]], 1) for p in points])
            visible = (pixels > IMAGE_MARGIN).all() and (pixels < 1 - IMAGE_MARGIN).all()
            if visible and (points >= WORKSPACE[0]).all() and (points <= WORKSPACE[1]).all():
                return candidate

    goal = sample_pose()
    while True:
        block = sample_pose()
        if np.linalg.norm(block[:2] - goal[:2]) >= MIN_START_DISTANCE_M and coverage(*shape, block, goal) == 0:
            break
    while True:
        tcp = rng.uniform([*TOOL_WORKSPACE[0], START_TCP_HEIGHT_M[0]], [*TOOL_WORKSPACE[1], START_TCP_HEIGHT_M[1]])
        if tool_allowed(tcp).all():
            return {"goal": goal, "block": block, "tcp": tcp + [0, 0, config["table"]["top_z_m"]]}


def apply_targets(model, data, targets, substeps, after_step=None):
    """One control period: the joint command moves linearly to the new targets."""
    start = data.ctrl.copy()
    for i in range(1, substeps + 1):
        data.ctrl[:] = start + (np.asarray(targets) - start) * i / substeps
        mujoco.mj_step(model, data)
        if after_step:
            after_step()


def straight(start, end, speed):
    """Minimum-jerk TCP waypoints, one per control period, without the start point."""
    length = np.linalg.norm(np.subtract(end, start))
    n = max(2, int(np.ceil(length / speed * CONTROL_HZ)))
    s = np.arange(1, n + 1)[:, None] / n
    return np.array(start) + (10 * s**3 - 15 * s**4 + 6 * s**5) * np.subtract(end, start)


class Planner:
    """Chooses the next push by trying candidates in a private copy of the simulation."""

    def __init__(self, model, config):
        self.model, self.config, self.goal = model, config, goal_pose(config)
        self.data = mujoco.MjData(model)
        self.goal_corners = corners(*block_shape(config), self.goal)
        self.low = config["table"]["top_z_m"] + TIP_HEIGHT_M
        groups = scene.geom_groups(model)
        self.group = {model.geom(name).id: g for g, names in groups.items() for name in names}
        self.finger_points = self._finger_outline(groups["tool"])

    def _finger_outline(self, names):
        """Horizontal outline around the TCP of the finger parts that are level with the block while pushing."""
        model, data = self.model, self.data
        data.qpos[:6] = solve_joint_targets(model, self.config, [[0.5, -0.2, 0.1]])[0]
        mujoco.mj_forward(model, data)
        top = self.config["block"]["height_m"] - TIP_HEIGHT_M  # block top above the fingertips while pushing
        outline_points = []
        for name in names:
            geom = model.geom(name)
            mesh = geom.dataid[0]
            if mesh >= 0:
                first = model.mesh_vertadr[mesh]
                local = model.mesh_vert[first : first + model.mesh_vertnum[mesh]]
            else:
                local = geom.size * np.array(np.meshgrid(*[[-1, 1]] * 3)).reshape(3, -1).T
            points = local @ data.geom(name).xmat.reshape(3, 3).T + data.geom(name).xpos - data.site("tcp").xpos
            low, high = points[points[:, 2] <= top], points[points[:, 2] > top]
            outline_points.append(low[:, :2])
            # MuJoCo collides with convex hulls: every line from below to above the block top crosses it
            t = (top - low[:, None, 2]) / (high[None, :, 2] - low[:, None, 2])
            crossing = low[:, None, :2] + t[..., None] * (high[None, :, :2] - low[:, None, :2])
            outline_points.append(crossing.reshape(-1, 2))
        points = np.concatenate(outline_points)
        return points[ConvexHull(points).vertices]

    def cost(self, block):
        """Mean distance of the block corners from where they belong."""
        points = corners(*block_shape(self.config), block)
        return float(np.linalg.norm(points - self.goal_corners, axis=1).mean())

    def candidates(self, block):
        """(TCP start, push direction) for points along every edge of the block."""
        for start, end, normal in outline(*block_shape(self.config)):
            count = max(1, round(np.linalg.norm(end - start) / 0.02))
            for t in (np.arange(count) + 0.5) / count:
                point = to_world(start + t * (end - start), block)
                outward = to_world(normal, [0, 0, block[2]])
                reach = (self.finger_points @ -outward).max()
                tcp = point + (reach + APPROACH_GAP_M) * outward
                for angle in PUSH_ANGLES:
                    direction = to_world(-outward, [0, 0, angle])
                    yield np.array([*tcp, self.low]), direction

    def try_push(self, block_qpos, start, direction, q_start, best):
        """Lowest cost along one push and the push length that reaches it, or None."""
        model, data = self.model, self.data
        length = np.arange(1, int(MAX_PUSH_M / PUSH_SPEED * CONTROL_HZ) + 1)[:, None] * PUSH_SPEED / CONTROL_HZ
        path = start + length * np.array([*direction, 0])
        inside = tool_allowed(path)
        path = path[: len(path) if inside.all() else int(np.argmin(inside))]
        mujoco.mj_resetData(model, data)
        data.qpos[:6], data.ctrl[:], data.qpos[6:] = q_start, q_start, block_qpos
        mujoco.mj_forward(model, data)
        if any(self.group.get(int(g)) in ("tool", "gripper_body", "arm") for c in data.contact for g in c.geom):
            return None  # the fingers would come down on the block
        found, q, lowest = None, q_start, np.inf
        for i, point in enumerate(path):
            try:
                q = solve_joint_targets(model, self.config, [point], seed=q)[0]
            except RuntimeError:  # out of reach
                break
            apply_targets(model, data, q, SUBSTEPS)
            if any(self.group.get(int(g)) in ("gripper_body", "arm") for c in data.contact for g in c.geom):
                break
            cost = self.cost([*data.qpos[6:8], yaw_of(data.qpos[9:13])])
            if cost < lowest:
                lowest = cost
                if cost < best:
                    found, best = (cost, float(length[i, 0])), cost
            elif cost > lowest + 0.01:
                break
        return found

    def choose(self, block_qpos):
        block = np.array([*block_qpos[:2], yaw_of(block_qpos[3:7])])
        now = self.cost(block)
        best, choice = now - 0.0005, None  # a push must help by at least half a millimetre
        for start, direction in self.candidates(block):
            if not tool_allowed(start).all():
                continue
            try:
                q = solve_joint_targets(self.model, self.config, [start])[0]
            except RuntimeError:  # out of reach
                continue
            found = self.try_push(block_qpos, start, direction, q, best)
            if found:
                best, choice = found[0], (start, direction, found[1], found[0])
        return now, choice


class Episode:
    """The real (recorded) simulation; moves only through joint commands."""

    def __init__(self, config, output_root, episode_id, start_block, start_tcp):
        self.config, self.episode_id = config, episode_id
        self.spec = scene.build_spec(config)
        self.model = self.spec.compile()
        self.data = mujoco.MjData(self.model)
        top = config["table"]["top_z_m"]
        self.tcp = np.array(start_tcp)
        self.q = solve_joint_targets(self.model, config, [self.tcp])[0]
        z = top + config["block"]["height_m"] / 2
        half = start_block[2] / 2
        self.data.qpos[:] = [*self.q, *start_block[:2], z, np.cos(half), 0, 0, np.sin(half)]
        self.data.ctrl[:] = self.q
        self.initial_qpos, self.initial_ctrl = self.data.qpos.tolist(), self.data.ctrl.tolist()
        groups = scene.geom_groups(self.model)
        self.group = {self.model.geom(name).id: g for g, names in groups.items() for name in names}
        self.recorder = EpisodeRecorder(output_root, episode_id)
        size = config["image_size"]
        self.renderer = mujoco.Renderer(self.model, size["height"], size["width"])
        self.step, self.touched, self.unexpected = 0, False, set()
        self.phase = "start"

    def _watch_contacts(self):
        for contact in self.data.contact:
            pair = {self.group.get(int(g)) for g in contact.geom}
            if pair == {"tool", "block"}:
                self.touched = True
            elif pair != {"block", "table"}:
                self.unexpected.add(" / ".join(sorted(self.model.geom(int(g)).name for g in contact.geom)))

    def record(self, action):
        mujoco.mj_forward(self.model, self.data)
        images = {}
        for camera in CAMERAS:
            self.renderer.update_scene(self.data, camera=camera)
            images[camera] = self.renderer.render()
        row = {
            "episode_id": self.episode_id,
            "step_id": self.step,
            "sim_time": self.data.time,
            "phase": self.phase if action else "terminal",
            "frames": {c: frame_path(c, self.step) for c in CAMERAS},
            **read_state(self.model, self.data),
            "tool_touched_block_since_last_row": self.touched,
            "action": action,
        }
        self.recorder.write(row, images)
        self.step += 1
        self.touched = False

    def move(self, phase, end, speed):
        self.phase = phase
        for point in straight(self.tcp, end, speed):
            self.q = solve_joint_targets(self.model, self.config, [point], seed=self.q)[0]
            self.record({"joint_targets_rad": self.q.tolist(), "tcp_waypoint": pose(point, scene.TOOL_DOWN_WXYZ)})
            apply_targets(self.model, self.data, self.q, SUBSTEPS, self._watch_contacts)
            self.tcp = point

    def hold(self, phase, periods):
        self.phase = phase
        for _ in range(periods):
            self.record({"joint_targets_rad": self.q.tolist(), "tcp_waypoint": pose(self.tcp, scene.TOOL_DOWN_WXYZ)})
            apply_targets(self.model, self.data, self.q, SUBSTEPS, self._watch_contacts)

    def push(self, start, direction, length):
        high = self.config["table"]["top_z_m"] + TRAVEL_HEIGHT_M
        self.move("travel", [*start[:2], high], TRAVEL_SPEED)
        self.move("descend", start, VERTICAL_SPEED)
        self.move("push", start + length * np.array([*direction, 0]), PUSH_SPEED)
        self.hold("settle", 3)
        self.move("retreat", self.tcp - APPROACH_GAP_M * np.array([*direction, 0]), PUSH_SPEED)
        self.move("lift", [*self.tcp[:2], high], VERTICAL_SPEED)

    def block(self):
        return np.array([*self.data.qpos[6:8], yaw_of(self.data.qpos[9:13])])


def record_demo(config, output_root, seed):
    layout = sample_layout(config, np.random.default_rng(seed))
    goal = layout["goal"]
    config = {**config, "goal": {"bar_center_xy_m": goal[:2].tolist(), "yaw_rad": float(goal[2])}}
    episode = Episode(config, output_root, f"demo_{seed:04d}", layout["block"], layout["tcp"])
    planner = Planner(episode.model, config)
    pushes = []
    episode.hold("start", 4)
    while len(pushes) < MAX_PUSHES:
        distance, angle = pose_error(episode.block(), goal)
        if distance <= DONE_DISTANCE_M and angle <= DONE_ANGLE_RAD:
            break
        before, choice = planner.choose(episode.data.qpos[6:].copy())
        if choice is None:
            break
        episode.push(*choice[:3])
        pushes.append(
            {
                "tcp_start_m": choice[0].tolist(),
                "direction": choice[1].tolist(),
                "length_m": choice[2],
                "corner_error_before_m": before,
                "corner_error_predicted_m": choice[3],
                "corner_error_after_m": planner.cost(episode.block()),
            }
        )
    episode.hold("finish", STOP_PERIODS)
    episode.record(None)
    episode.renderer.close()
    (episode.recorder.directory / "scene.xml").write_text(episode.spec.to_xml())
    episode.recorder.close(
        {
            "episode_id": episode.episode_id,
            "seed": seed,
            "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "source": "scripted expert that tries pushes in a copy of the simulation; not a learned policy",
            "row_semantics": "row k = state at k / control_hz and the command applied until row k + 1: the joint "
            "targets are reached by linear interpolation over the period; the terminal row has action null",
            "units": {"position": "m", "angle": "rad", "time": "s", "quaternion": "wxyz, world frame"},
            "timestep_s": TIMESTEP_S,
            "control_hz": CONTROL_HZ,
            "substeps": SUBSTEPS,
            "joint_names": scene.JOINT_NAMES,
            "image_size": config["image_size"],
            "cameras": list(CAMERAS),
            "block_frame": "origin at the centre of the bar; the stem extends along +y",
            "layout": {name: values.tolist() for name, values in layout.items()},
            "goal_pose": {
                "position_m": scene.goal_position(config),
                "quaternion_wxyz": scene.goal_quaternion(config),
            },
            "pushes": pushes,
            "unexpected_contacts_between_rows": sorted(episode.unexpected),
            "geoms": scene.geom_groups(episode.model),
            "initial_qpos": episode.initial_qpos,
            "initial_ctrl": episode.initial_ctrl,
            "mujoco_version": mujoco.__version__,
            "config": config,
        }
    )
    return episode.recorder.directory


def record_and_verify(output_root, image_size, seed):
    directory = record_demo(demo_config(image_size), output_root, seed)
    report = verify_demo(directory)
    if not report["passed"]:
        directory = directory.rename(directory.with_name(directory.name + "_failed"))
    return seed, directory, report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seeds", default="0-9", help="one seed or an inclusive range such as 0-9")
    parser.add_argument("--small-images", action="store_true", help="64x48 frames, to measure the success rate quickly")
    parser.add_argument("--output-root", type=Path, default=Path("~/ur5-runs/push_t_random"))
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    first, _, last = args.seeds.partition("-")
    seeds = range(int(first), int(last or first) + 1)
    image_size = {"width": 64, "height": 48} if args.small_images else None
    passed = 0
    with multiprocessing.get_context("spawn").Pool(args.workers) as pool:
        work = functools.partial(record_and_verify, args.output_root.expanduser(), image_size)
        for seed, directory, report in pool.imap_unordered(work, seeds):
            m = report["measurements"]
            passed += report["passed"]
            print(
                f"{'PASS' if report['passed'] else 'FAIL'} seed {seed}: "
                f"{m['start_distance_mm']:.0f} mm {m['start_angle_deg']:.0f} deg -> "
                f"{m['final_distance_mm']:.1f} mm {m['final_angle_deg']:.1f} deg, coverage {m['final_coverage']:.3f}, "
                f"{m['pushes']} pushes, {m['duration_s']:.0f} s  {directory}  {report['failures'] or ''}",
                flush=True,
            )
    print(f"{passed} of {len(seeds)} demonstrations passed")
    return 0 if passed == len(seeds) else 1


if __name__ == "__main__":
    sys.exit(main())
