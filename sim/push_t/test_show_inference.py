import numpy as np

from show_inference import project

LIBERO_AGENTVIEW = {
    "position_m": [0.6586, 0.0, 1.6104],
    "target_m": [0.6586 - 0.778, 0.0, 1.6104 - 0.628],
    "up": [0, 0, 1],
    "fovy_deg": 45,
}


def test_projection_matches_the_plate_seen_in_libero():
    # plate position and its pixel in LIBERO's 256 px agentview, measured by hiding the plate
    u, v = project(LIBERO_AGENTVIEW, [0.052, -0.028, 0.903], 256)
    np.testing.assert_allclose([u, v], [118.9, 184.4], atol=1.5)


def test_robot_left_is_image_right_before_mirroring():
    left = project(LIBERO_AGENTVIEW, [0, 0.1, 0.9], 256)[0]
    right = project(LIBERO_AGENTVIEW, [0, -0.1, 0.9], 256)[0]
    assert left > 128 > right
