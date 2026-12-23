import json
import os

os.environ.setdefault("MUJOCO_GL", "egl")

import numpy as np
import pytest

from block_geometry import corners, coverage, outline, pose_error, yaw_of
from record import read_episode
from verify_demo import verify_demo

BAR, STEM = [0.2, 0.05], [0.05, 0.15]


def test_corners_of_the_drawn_t():
    points = corners(BAR, STEM, [0, 0, 0])
    assert len(points) == 8
    np.testing.assert_allclose(points.min(0), [-0.1, -0.025])
    np.testing.assert_allclose(points.max(0), [0.1, 0.175])
    turned = corners(BAR, STEM, [0.5, 0.1, np.pi / 2])  # the stem now extends along -x
    np.testing.assert_allclose(turned.min(0), [0.325, 0.0], atol=1e-12)


def test_outline_normals_point_out_of_the_block():
    for start, end, normal in outline(BAR, STEM):
        outside = (start + end) / 2 + 1e-4 * normal
        inside = (start + end) / 2 - 1e-4 * normal
        in_t = [
            (abs(x) < 0.1 and abs(y) < 0.025) or (abs(x) < 0.025 and -0.025 < y < 0.175) for x, y in (outside, inside)
        ]
        assert in_t == [False, True]
    assert sum(np.linalg.norm(e - s) for s, e, _ in outline(BAR, STEM)) == pytest.approx(0.8)


def test_pose_error_wraps_the_angle():
    distance, angle = pose_error([0.003, 0.004, np.deg2rad(179)], [0, 0, np.deg2rad(-179)])
    assert distance == pytest.approx(0.005) and np.rad2deg(angle) == pytest.approx(2)


def test_coverage():
    assert coverage(BAR, STEM, [0.5, 0, 0.3], [0.5, 0, 0.3]) == pytest.approx(1, abs=0.01)
    assert coverage(BAR, STEM, [0.5, 0, 0], [1.5, 0, 0]) == 0
    # shifting by half the bar width along y leaves the bar half covered and the stem almost whole
    assert 0.5 < coverage(BAR, STEM, [0, 0, 0], [0, 0.025, 0]) < 0.8


def test_yaw_of_quaternion():
    assert yaw_of([np.cos(0.35), 0, 0, np.sin(0.35)]) == pytest.approx(0.7)


# --- recorded demonstration --------------------------------------------------


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    from demo import demo_config, record_demo

    directory = record_demo(demo_config({"width": 64, "height": 48}), tmp_path_factory.mktemp("demos"), seed=0)
    return read_episode(directory)[0]["config"], directory


def test_demo_reaches_the_goal_and_passes_the_disk_check(demo):
    report = verify_demo(demo[1])
    assert report["failures"] == []


def test_layouts_are_random_far_apart_and_visible():
    from demo import demo_config, sample_layout
    from libero_input import project

    config = demo_config()
    layouts = [sample_layout(config, np.random.default_rng(s)) for s in range(100)]
    np.testing.assert_equal(sample_layout(config, np.random.default_rng(3)), layouts[3])
    camera = config["cameras"]["scene"]
    for layout in layouts:
        assert np.linalg.norm(layout["block"][:2] - layout["goal"][:2]) >= 0.20
        assert coverage(BAR, STEM, layout["block"], layout["goal"]) == 0
        for pose in (layout["block"], layout["goal"]):
            for point in corners(BAR, STEM, pose):
                assert 0 < min(project(camera, [*point, 0], 256)) and max(project(camera, [*point, 0], 256)) < 256
        assert layout["tcp"][2] > config["block"]["height_m"] + 0.02  # starts above the block
    for name, spread in (("goal", 0.08), ("block", 0.08), ("tcp", 0.1)):
        assert np.std([layout[name][:2] for layout in layouts], axis=0).max() > spread
    for name in ("goal", "block"):  # every direction occurs
        assert len({int(layout[name][2] // (np.pi / 2)) for layout in layouts}) == 4


def test_goal_marker_is_drawn_where_the_goal_pose_says():
    import mujoco
    import scene
    from demo import demo_config

    config = demo_config()
    config["goal"] = {"bar_center_xy_m": [0.5, 0.1], "yaw_rad": 0.7}
    model = scene.build_spec(config).compile()
    data = mujoco.MjData(model)
    data.qpos[6:9], data.qpos[9:13] = scene.goal_position(config), scene.goal_quaternion(config)
    mujoco.mj_forward(model, data)
    for part in ("bar", "stem"):
        block, goal = data.geom(f"block_{part}"), data.geom(f"goal_{part}")
        np.testing.assert_allclose(block.xpos[:2], goal.xpos[:2], atol=1e-9)
        np.testing.assert_allclose(block.xmat, goal.xmat, atol=1e-9)


def test_recorded_actions_alone_reproduce_the_episode(demo):
    """The saved commands, not hidden state, must be what moved the block."""
    import mujoco
    import scene
    from demo import apply_targets

    config, directory = demo
    metadata, rows = read_episode(directory)
    model = scene.build_spec(config).compile()
    data = mujoco.MjData(model)
    data.qpos[:] = metadata["initial_qpos"]
    data.ctrl[:] = metadata["initial_ctrl"]
    for row in rows[:-1]:
        apply_targets(model, data, row["action"]["joint_targets_rad"], metadata["substeps"])
    np.testing.assert_allclose(data.qpos[6:9], rows[-1]["block_pose"]["position_m"], atol=1e-9)


@pytest.fixture
def copy(demo, tmp_path):
    import shutil

    target = tmp_path / demo[1].name
    shutil.copytree(demo[1], target)

    def edit(change):
        path = target / "steps.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        change(rows)
        path.write_text("".join(json.dumps(r) + "\n" for r in rows))
        return {name for name, ok in verify_demo(target)["checks"].items() if not ok}

    return edit


def test_verifier_rejects_a_block_away_from_the_goal(copy):
    def away(rows):
        for row in rows[-30:]:
            row["block_pose"]["position_m"][0] += 0.02

    assert "goal_reached" in copy(away)


def test_verifier_rejects_a_block_that_moves_untouched(copy):
    def jump(rows):
        for row in rows[3:]:
            row["block_pose"]["position_m"][0] += 0.002

    assert "block_moves_only_when_pushed" in copy(jump)


def test_verifier_rejects_an_arm_contact(copy):
    contact = {"geoms": ["block_bar", "wrist_3_link_collision"], "distance_m": 0.0, "normal_force_n": 1.0}
    assert copy(lambda rows: rows[5]["contacts"].append(contact)) == {"no_unexpected_contacts"}


def test_verifier_rejects_a_missing_action(copy):
    assert copy(lambda rows: rows[5].update(action=None)) == {"actions_present_except_terminal"}


def test_planner_knows_how_wide_the_fingers_are_at_the_top_of_the_block():
    """The closed fingers get wider upwards, so they meet the block's upper edge first."""
    import scene
    from demo import Planner, demo_config

    config = demo_config({"width": 64, "height": 48})
    config["goal"] = {"bar_center_xy_m": [0.5, 0.1], "yaw_rad": 0.7}
    planner = Planner(scene.build_spec(config).compile(), config)
    # 0.0228 m is where MuJoCo first reports a contact with the fixed scene's bar.
    reach = planner.finger_points[:, 1].max(), -planner.finger_points[:, 1].min()
    np.testing.assert_allclose(reach, 0.0228, atol=2e-4)
