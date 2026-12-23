"""Run on the server: pytest sim/push_t (needs MuJoCo and the ROS ur_description package)."""

import json
import os
import shutil

os.environ.setdefault("MUJOCO_GL", "egl")

import numpy as np
import pytest

from record import CAMERAS, EpisodeRecorder, frame_path
from verify_episode import verify_episode

DT = 0.004
ROWS = 60
CONTACT_ROW = 10
TOOL_BLOCK = ["block_bar", "tool_collision"]


def synthetic_row(k, episode_id="ep"):
    """Block rests, is pushed 20 mm along +y from CONTACT_ROW, then stands still."""
    y = 0.02 * np.clip((k - CONTACT_ROW) / 20, 0, 1)
    identity = [1.0, 0.0, 0.0, 0.0]
    wrist = [0.0, float(y), 0.2]
    return {
        "episode_id": episode_id,
        "step_id": k,
        "sim_time": k * DT,
        "frames": {c: frame_path(c, k) for c in CAMERAS},
        "tcp_pose": {"position_m": [0.0, float(y) - 0.03, 0.01], "quaternion_wxyz": identity},
        "block_pose": {"position_m": [0.5, float(y), 0.02], "quaternion_wxyz": identity},
        "wrist_link_pose": {"position_m": wrist, "quaternion_wxyz": identity},
        "camera_poses": {
            "scene": {"position_m": [1.0, 0.0, 0.5], "quaternion_wxyz": identity},
            "wrist": {"position_m": [0.1, wrist[1], 0.2], "quaternion_wxyz": identity},
        },
        "joint_positions_rad": [0.0] * 6,
        "action": None
        if k == ROWS - 1
        else {
            "joint_targets_rad": [0.1] * 6,
            "tcp_waypoint": {"position_m": [0.0, float(y), 0.01], "quaternion_wxyz": identity},
        },
        "contacts": [{"geoms": ["block_bar", "table_top"], "distance_m": -1e-5, "normal_force_n": 5.0}]
        + ([{"geoms": TOOL_BLOCK, "distance_m": -1e-5, "normal_force_n": 1.0}] if k >= CONTACT_ROW else []),
    }


METADATA = {
    "timestep_s": DT,
    "image_size": {"width": 8, "height": 6},
    "joint_names": [f"j{i}" for i in range(6)],
    "geoms": {
        "tool": ["tool_collision"],
        "table": ["table_top"],
        "block": ["block_bar", "block_stem"],
        "gripper_body": ["gripper_hand_collision"],
        "arm": ["wrist_3_link_collision"],
    },
    "goal_pose": {"position_m": [0.5, 0.03, 0.02], "quaternion_wxyz": [1.0, 0.0, 0.0, 0.0]},
}


@pytest.fixture
def episode(tmp_path):
    recorder = EpisodeRecorder(tmp_path, "ep")
    for k in range(ROWS):
        image = np.full((6, 8, 3), k, dtype=np.uint8)
        image[0, 0] = 255
        recorder.write(synthetic_row(k), {c: image for c in CAMERAS})
    recorder.close(METADATA)
    return recorder.directory


def edit_rows(episode, edit):
    path = episode / "steps.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    rows = edit(rows) or rows
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def failed(episode):
    report = verify_episode(episode)
    assert report["passed"] == (not report["failures"])
    return {name for name, ok in report["checks"].items() if not ok}


def test_valid_episode_passes_with_measurements(episode):
    report = verify_episode(episode)
    assert report["failures"] == []
    m = report["measurements"]
    assert m["first_contact_step"] == CONTACT_ROW
    assert m["first_contact_geoms"] == TOOL_BLOCK
    assert m["net_goal_displacement_mm"] == pytest.approx(20.0)
    assert (m["rows"], m["physics_steps"], m["frames"]) == (ROWS, ROWS - 1, {"scene": ROWS, "wrist": ROWS})


def test_two_fingers_in_contact_count_as_one_step(episode):
    def add(rows):
        for r in rows[CONTACT_ROW:]:
            r["contacts"].append({"geoms": TOOL_BLOCK, "distance_m": -1e-5, "normal_force_n": 1.5})

    edit_rows(episode, add)
    m = verify_episode(episode)["measurements"]
    assert m["tool_block_contact_steps"] == ROWS - CONTACT_ROW
    assert m["max_tool_block_normal_force_n"] == pytest.approx(2.5)


def test_recorder_refuses_to_overwrite_an_episode(episode):
    with pytest.raises(FileExistsError):
        EpisodeRecorder(episode.parent, "ep")


def test_missing_frame(episode):
    (episode / frame_path("wrist", 7)).unlink()
    assert failed(episode) == {"frame_keys_match_rows"}


def test_extra_frame(episode):
    shutil.copy(episode / frame_path("scene", 7), episode / frame_path("scene", ROWS))
    assert "frame_keys_match_rows" in failed(episode)


def test_frame_whose_embedded_key_is_another_step(episode):
    shutil.copy(episode / frame_path("scene", 7), episode / frame_path("scene", 8))
    assert failed(episode) == {"frame_embedded_keys"}


def test_unreadable_frame(episode):
    (episode / frame_path("scene", 7)).write_bytes(b"not a png")
    assert "frame_embedded_keys" in failed(episode)


def test_duplicate_row(episode):
    edit_rows(episode, lambda rows: rows[:5] + [rows[4]] + rows[5:])
    assert "row_keys_unique_and_contiguous" in failed(episode)


def test_missing_row(episode):
    edit_rows(episode, lambda rows: rows[:5] + rows[6:])
    assert {"row_keys_unique_and_contiguous", "frame_keys_match_rows"} <= failed(episode)


def test_row_from_another_episode(episode):
    edit_rows(episode, lambda rows: rows[5].update(episode_id="other"))
    assert "row_keys_unique_and_contiguous" in failed(episode)


def test_time_gap(episode):
    edit_rows(episode, lambda rows: rows[5].update(sim_time=rows[5]["sim_time"] + 0.001))
    assert failed(episode) == {"time_step_matches_physics"}


@pytest.mark.parametrize("action", [None, {"joint_targets_rad": [0.0] * 5}, {"joint_targets_rad": [float("nan")] * 6}])
def test_bad_action_before_the_terminal_row(episode, action):
    edit_rows(episode, lambda rows: rows[5].update(action=action))
    assert failed(episode) == {"actions_present_except_terminal"}


def test_terminal_row_must_have_no_action(episode):
    edit_rows(episode, lambda rows: rows[-1].update(action=rows[-2]["action"]))
    assert failed(episode) == {"actions_present_except_terminal"}


def test_drift_before_contact(episode):
    def drift(rows):
        rows[4]["block_pose"]["position_m"][0] += 0.0011

    edit_rows(episode, drift)
    assert failed(episode) == {"pre_contact_drift"}


def test_displacement_too_small(episode):
    def shrink(rows):
        for r in rows:
            r["block_pose"]["position_m"][1] *= 0.4

    edit_rows(episode, shrink)
    assert failed(episode) == {"net_goal_displacement"}


def test_block_still_moving_at_the_end(episode):
    def move(rows):
        rows[-1]["block_pose"]["position_m"][1] += 0.001

    edit_rows(episode, move)
    assert failed(episode) == {"stopped_at_end"}


def test_no_tool_contact(episode):
    def drop(rows):
        for r in rows:
            r["contacts"] = r["contacts"][:1]

    edit_rows(episode, drop)
    assert "tool_block_contact" in failed(episode)


@pytest.mark.parametrize(
    "geoms",
    [
        ["table_top", "tool_collision"],
        ["block_stem", "wrist_3_link_collision"],
        ["block_bar", "gripper_hand_collision"],
    ],
)
def test_forbidden_contact(episode, geoms):
    contact = {"geoms": geoms, "distance_m": -1e-5, "normal_force_n": 1.0}
    edit_rows(episode, lambda rows: rows[20]["contacts"].append(contact))
    assert failed(episode) == {"no_unexpected_contacts"}


@pytest.mark.parametrize(
    "camera, check", [("scene", "scene_camera_fixed_in_world"), ("wrist", "wrist_camera_fixed_to_wrist_link")]
)
def test_camera_that_moves(episode, camera, check):
    def move(rows):
        rows[20]["camera_poses"][camera]["position_m"][0] += 1e-4

    edit_rows(episode, move)
    assert failed(episode) == {check}


# --- scene and motion: real UR5 model ---------------------------------------


@pytest.fixture(scope="module")
def built():
    import scene

    config = scene.load_config()
    return scene, config, scene.build_spec(config).compile()


def test_scene_contains_the_required_objects(built):
    scene, config, model = built
    assert [model.joint(i).name for i in range(6)] == scene.JOINT_NAMES
    assert model.nu == 6 and model.nq == 6 + 7
    assert {model.camera(i).name for i in range(model.ncam)} == {"wrist", "scene"}
    assert model.site("tcp").id >= 0
    assert model.body("block").mass[0] == pytest.approx(config["block"]["mass_kg"])
    for name in ("goal_bar", "goal_stem"):
        assert model.geom(name).contype[0] == 0 and model.geom(name).conaffinity[0] == 0


def gripper_points(model, data, names):
    """World vertices of collision geoms (mesh vertices or box corners)."""
    points = []
    for name in names:
        geom = model.geom(name)
        mesh = geom.dataid[0]
        if mesh >= 0:
            start = model.mesh_vertadr[mesh]
            local = model.mesh_vert[start : start + model.mesh_vertnum[mesh]]
        else:
            local = geom.size * np.array(np.meshgrid(*[[-1, 1]] * 3)).reshape(3, -1).T
        points.append(local @ data.geom(name).xmat.reshape(3, 3).T + data.geom(name).xpos)
    return np.concatenate(points)


def test_gripper_is_a_closed_rigid_2f85(built):
    import mujoco

    scene, config, model = built
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    pads = [model.geom(f"gripper_{side}_fingerpad_collision").id for side in ("left", "right")]
    assert 0 <= mujoco.mj_geomDistance(model, data, *pads, 0.1, None) < 0.002
    hand = model.body("gripper_robotiq_85_adapter_link")
    assert hand.weldid[0] == model.body("wrist_3_link").id
    assert hand.subtreemass[0] == pytest.approx(config["gripper"]["mass_kg"])
    groups = scene.geom_groups(model)
    colliding = {model.geom(i).name for i in range(model.ngeom) if model.geom(i).contype[0]}
    assert colliding == {name for names in groups.values() for name in names}


def test_gripper_matches_the_manufacturer_specification(built):
    """Robotiq 2F-85 & 2F-140 manual, 2021-06-23, section 5.2.3 (coupling included)."""
    import mujoco

    _, _, model = built
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    flange = data.body("tool0")
    to_flange = flange.xmat.reshape(3, 3).T
    hand = model.body("gripper_robotiq_85_adapter_link").id
    assert model.body_subtreemass[hand] == pytest.approx(0.921)
    np.testing.assert_allclose(to_flange @ (data.subtree_com[hand] - flange.xpos), [0, 0, 0.060], atol=1e-6)
    np.testing.assert_allclose(to_flange @ (data.site("tcp").xpos - flange.xpos), [0, 0, 0.174], atol=1e-9)
    # Manual axes: x along the finger motion, z along the fingers. Here the fingers move along the body y.
    np.testing.assert_allclose(model.body_inertia[hand], [0.00508, 0.00418, 0.00125])
    fingers = [data.body(f"gripper_{side}_inner_finger").xpos for side in ("left", "right")]
    motion = data.xmat[hand].reshape(3, 3).T @ (fingers[1] - fingers[0])
    np.testing.assert_allclose(motion[[0, 2]], 0, atol=1e-6)
    np.testing.assert_allclose(to_flange @ data.site("tcp").xmat.reshape(3, 3), np.eye(3), atol=1e-9)


def test_wrist_camera_sees_the_gripper_level_from_the_robot_side(built):
    import mujoco
    from run_episode import solve_joint_targets

    _, config, model = built
    data = mujoco.MjData(model)
    data.qpos[:6] = solve_joint_targets(model, config, [[0.5, -0.2, 0.1]])[0]
    mujoco.mj_forward(model, data)
    camera = data.camera("wrist")
    axes = camera.xmat.reshape(3, 3)  # columns: image right, image up, backwards
    position = camera.xpos - data.site("tcp").xpos
    assert position[0] < -0.05 and position[1] == pytest.approx(0, abs=1e-5)
    np.testing.assert_allclose(axes[2, 0], 0, atol=1e-5)  # the image is not rolled
    left, right = sorted(
        ((data.body(f"gripper_{side}_inner_finger").xpos - camera.xpos) @ axes for side in ("left", "right")),
        key=lambda p: p[0],
    )
    assert left[0] == pytest.approx(-right[0], abs=1e-5)  # fingers left and right of the centre line
    np.testing.assert_allclose(left[1:], right[1:], atol=1e-5)  # and at the same height
    assert left[1] < 0  # in the lower half of the image


def test_tcp_is_the_lowest_point_between_the_fingertips(built):
    import mujoco
    from run_episode import solve_joint_targets

    scene, config, model = built
    data = mujoco.MjData(model)
    data.qpos[:6] = solve_joint_targets(model, config, [[0.5, -0.2, 0.06]])[0]
    mujoco.mj_forward(model, data)
    fingers = gripper_points(model, data, scene.geom_groups(model)["tool"])
    tcp = data.site("tcp").xpos
    assert fingers[:, 2].min() == pytest.approx(tcp[2], abs=1e-4)
    np.testing.assert_allclose((fingers.min(0) + fingers.max(0))[:2] / 2, tcp[:2], atol=5e-4)


def test_fingers_just_touch_the_bar_at_the_planned_touch_point(built):
    import mujoco
    from run_episode import solve_joint_targets, touch_position

    scene, config, model = built
    data = mujoco.MjData(model)
    groups = scene.geom_groups(model)

    def touching(shift):
        tcp = np.add(touch_position(config), [0, shift, 0])
        data.qpos[:6] = solve_joint_targets(model, config, [tcp])[0]
        mujoco.mj_forward(model, data)
        pairs = [{model.geom(int(g)).name for g in contact.geom} for contact in data.contact]
        return any("block_bar" in pair and pair & set(groups["tool"]) for pair in pairs)

    assert not touching(-2e-4)
    assert touching(2e-4)
    body = gripper_points(model, data, groups["gripper_body"])
    bar = gripper_points(model, data, ["block_bar"])
    assert body[:, 2].min() > bar[:, 2].max() + 0.005  # wider gripper parts pass above the block


def test_block_has_the_drawn_outline(built):
    _, _, model = built
    bar, stem = model.geom("block_bar"), model.geom("block_stem")
    np.testing.assert_allclose(2 * bar.size, [0.200, 0.050, 0.040])
    np.testing.assert_allclose(2 * stem.size, [0.050, 0.150, 0.040])
    assert stem.pos[1] - stem.size[1] == pytest.approx(bar.pos[1] + bar.size[1])
    assert (stem.pos[1] + stem.size[1]) - (bar.pos[1] - bar.size[1]) == pytest.approx(0.200)


def test_path_is_a_straight_clear_push_along_the_symmetry_axis(built):
    from run_episode import plan_tcp_path

    _, config, _ = built
    phases, path = plan_tcp_path(config)
    push = path[[p == "push" for p in phases]]
    face_y = config["block"]["initial_bar_center_xy_m"][1] - config["block"]["bar_size_m"][1] / 2
    assert np.ptp(push[:, 0]) == 0 and np.ptp(push[:, 2]) == 0
    assert push[0, 0] == config["block"]["initial_bar_center_xy_m"][0]
    assert push[-1, 1] + config["gripper"]["finger_half_extent_y_m"] - face_y == pytest.approx(0.030)
    assert path[:, 2].min() >= 0.01
    assert np.all(np.diff(path[:, 1]) >= 0)


def test_ik_reaches_the_path(built):
    import mujoco
    from run_episode import plan_tcp_path, solve_joint_targets

    scene, config, model = built
    _, path = plan_tcp_path(config)
    path = path[::100]
    targets = solve_joint_targets(model, config, path)
    data = mujoco.MjData(model)
    for q, position in zip(targets, path):
        data.qpos[:6] = q
        mujoco.mj_kinematics(model, data)
        np.testing.assert_allclose(data.site("tcp").xpos, position, atol=1e-5)
        np.testing.assert_allclose(data.site("tcp").xmat.reshape(3, 3)[:, 2], [0, 0, -1], atol=1e-5)


def test_full_episode_meets_every_criterion(built, tmp_path):
    from run_episode import run_episode

    _, config, _ = built
    config = json.loads(json.dumps(config))
    config["image_size"] = {"width": 64, "height": 48}
    report = verify_episode(run_episode(config, tmp_path, "ep"))
    assert report["failures"] == []
