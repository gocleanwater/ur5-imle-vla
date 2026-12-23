"""Translate recorded UR5 Push-T observations into the input convention of the LIBERO checkpoints.

Measured in LIBERO's tabletop scenes: the robot base is at x = -0.66 m and the table top at z = 0.90 m,
axes are parallel to ours (x away from the robot, y to its left, z up), the fingers open along the hand's
y axis, and the images given to the policy are mirrored left to right.
"""

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

BASE_X = -0.66
TABLE_TOP_Z = 0.90
IMAGE_SIZE = 256
MAX_STEP_M = 0.05  # OSC_POSE: action 1.0 commands 5 cm per control step
CONTROL_HZ = 20


def model_position(tcp_position, table_top_z):
    x, y, z = tcp_position
    return np.array([x + BASE_X, y, z - table_top_z + TABLE_TOP_Z])


def hand_rotation(tcp_quat_wxyz, gripper_yaw_deg):
    """World rotation of the hand frame: z is the approach direction, y the finger motion."""
    w, x, y, z = tcp_quat_wxyz
    return (Rotation.from_quat([x, y, z, w]) * Rotation.from_euler("z", gripper_yaw_deg, degrees=True)).as_matrix()


def to_axis_angle(rotation):
    """LiberoProcessorStep's 2 acos(w) * axis, on the branch with positive x used in the data."""
    x, y, z, w = quat = Rotation.from_matrix(rotation).as_quat()
    if x < 0:
        x, y, z, w = -quat
    return 2 * np.arccos(np.clip(w, -1, 1)) * np.array([x, y, z]) / max(np.sqrt(1 - w * w), 1e-10)


def model_state(tcp_pose, gripper_yaw_deg, table_top_z):
    """[position 3, axis-angle 3, finger positions 2]; the gripper is always closed (0, 0)."""
    position = model_position(tcp_pose["position_m"], table_top_z)
    rotation = hand_rotation(tcp_pose["quaternion_wxyz"], gripper_yaw_deg)
    return np.concatenate([position, to_axis_angle(rotation), [0, 0]]).astype(np.float32)


def model_image(image):
    """Central square of an upright RGB image, 256 x 256, mirrored left to right."""
    height, width = image.shape[:2]
    side = min(height, width)
    top, left = (height - side) // 2, (width - side) // 2
    square = Image.fromarray(image[top : top + side, left : left + side])
    return np.asarray(square.resize((IMAGE_SIZE, IMAGE_SIZE), Image.Resampling.BOX))[:, ::-1].copy()


def project(camera, point, size):
    """Pixel (u, v) of a world point in the upright, unmirrored square image."""
    position = np.asarray(camera["position_m"], dtype=float)
    forward = np.asarray(camera["target_m"], dtype=float) - position
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, camera["up"])
    right /= np.linalg.norm(right)
    offset = np.asarray(point, dtype=float) - position
    focal = size / 2 / np.tan(np.deg2rad(camera["fovy_deg"]) / 2)
    depth = offset @ forward
    return size / 2 + focal * (offset @ right) / depth, size / 2 - focal * (offset @ np.cross(right, forward)) / depth


def mirror_state(state):
    """State of the same scene reflected in the robot's x-z plane (y -> -y)."""
    reflect = np.diag([1, -1, 1])
    rotation = reflect @ Rotation.from_rotvec(state[3:6]).as_matrix() @ reflect
    position = np.asarray(state[:3]) * [1, -1, 1]
    return np.concatenate([position, to_axis_angle(rotation), state[6:]]).astype(np.float32)


def commanded_motion(actions):
    """Translation in metres commanded by each action, in the (shared) robot base axes."""
    return np.clip(np.asarray(actions)[:, :3], -1, 1) * MAX_STEP_M
