"""Conventions below were measured by running LIBERO (libero_goal, task 5) on the server."""

import numpy as np
import pytest

from libero_input import (
    commanded_motion,
    hand_rotation,
    mirror_state,
    model_image,
    model_position,
    model_state,
    to_axis_angle,
)

TOOL_DOWN = [0.0, 1.0, 0.0, 0.0]


def test_position_moves_to_the_libero_tabletop_origin():
    # Robot base at x = -0.66 and table top at z = 0.90 in LIBERO.
    np.testing.assert_allclose(model_position([0.5, -0.2, 0.05], table_top_z=0.0), [-0.16, -0.2, 0.95])
    np.testing.assert_allclose(model_position([0.5, -0.2, 0.073], table_top_z=0.023), [-0.16, -0.2, 0.95])


def test_hand_frame_has_fingers_along_y_and_approach_along_z():
    rotation = hand_rotation(TOOL_DOWN, gripper_yaw_deg=90)
    np.testing.assert_allclose(rotation[:, 2], [0, 0, -1], atol=1e-12)
    np.testing.assert_allclose(np.abs(rotation[:, 1]), [1, 0, 0], atol=1e-12)  # fingers along world x
    np.testing.assert_allclose(rotation[:, 0], [0, -1, 0], atol=1e-12)


def test_axis_angle_matches_the_libero_start_pose():
    # quaternion xyzw measured in LIBERO and its conversion by LiberoProcessorStep
    from scipy.spatial.transform import Rotation

    xyzw = np.array([0.999576984, 0.000290888207, -0.0290791205, -0.000415403445])
    expected = 2 * np.arccos(xyzw[3]) * xyzw[:3] / np.sqrt(1 - xyzw[3] ** 2)
    result = to_axis_angle(Rotation.from_quat(xyzw).as_matrix())
    np.testing.assert_allclose(result, expected, atol=1e-5)
    assert result[0] > 3


def test_state_of_the_closed_gripper():
    state = model_state({"position_m": [0.5, -0.2, 0.05], "quaternion_wxyz": TOOL_DOWN}, 90, 0.0)
    half_turn = np.pi / np.sqrt(2)
    np.testing.assert_allclose(state, [-0.16, -0.2, 0.95, half_turn, -half_turn, 0, 0, 0], atol=1e-6)
    assert state.dtype == np.float32


def test_image_is_square_256_and_mirrored_left_to_right():
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    image[:240, 80:200] = [255, 0, 0]  # upper left corner of the central square
    result = model_image(image)
    assert result.shape == (256, 256, 3) and result.dtype == np.uint8
    np.testing.assert_array_equal(result[10, -10], [255, 0, 0])
    assert result[10, 10].sum() == 0 and result[-10, -10].sum() == 0


def test_mirroring_the_world_twice_changes_nothing():
    state = model_state({"position_m": [0.5, -0.2, 0.05], "quaternion_wxyz": [0.1, 0.97, 0.15, 0.05]}, 90, 0.0)
    mirrored = mirror_state(state)
    assert mirrored[1] == pytest.approx(0.2) and mirrored[0] == state[0] and mirrored[2] == state[2]
    np.testing.assert_allclose(mirror_state(mirrored), state, atol=1e-5)


def test_commanded_motion_scales_and_clips_like_the_libero_controller():
    actions = np.zeros((3, 7))
    actions[:, 1] = [1.0, 0.5, 2.0]
    np.testing.assert_allclose(commanded_motion(actions), [[0, 0.05, 0], [0, 0.025, 0], [0, 0.05, 0]])
