"""Planar geometry of the T block. A pose is (x, y, yaw) of the bar centre; the stem extends along +y."""

import numpy as np


def to_world(points, pose):
    c, s = np.cos(pose[2]), np.sin(pose[2])
    return np.asarray(points) @ np.array([[c, s], [-s, c]]) + pose[:2]


def local_corners(bar, stem):
    (w, h), (sw, sh) = np.array(bar) / 2, (stem[0] / 2, stem[1])
    return np.array([[-w, -h], [w, -h], [w, h], [sw, h], [sw, h + sh], [-sw, h + sh], [-sw, h], [-w, h]])


def corners(bar, stem, pose):
    return to_world(local_corners(bar, stem), pose)


def outline(bar, stem):
    """(start, end, outward normal) of the eight edges in the block frame, counter-clockwise."""
    points = local_corners(bar, stem)
    edges = []
    for start, end in zip(points, np.roll(points, -1, axis=0)):
        along = (end - start) / np.linalg.norm(end - start)
        edges.append((start, end, np.array([along[1], -along[0]])))
    return edges


def yaw_of(quat_wxyz):
    w, x, y, z = quat_wxyz
    return float(np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))


def planar_pose(pose):
    """(x, y, yaw) of a recorded {position_m, quaternion_wxyz}."""
    return np.array([*pose["position_m"][:2], yaw_of(pose["quaternion_wxyz"])])


def pose_error(pose, goal):
    """Distance in metres and absolute angle in radians."""
    angle = (pose[2] - goal[2] + np.pi) % (2 * np.pi) - np.pi
    return float(np.hypot(pose[0] - goal[0], pose[1] - goal[1])), float(abs(angle))


def coverage(bar, stem, pose, goal, cell=0.001):
    """Fraction of the goal area covered by the block."""
    low, high = local_corners(bar, stem).min(0), local_corners(bar, stem).max(0)
    grid = np.stack(np.meshgrid(*[np.arange(a + cell / 2, b, cell) for a, b in zip(low, high)]), -1).reshape(-1, 2)

    def inside(p):
        in_bar = (np.abs(p[:, 0]) <= bar[0] / 2) & (np.abs(p[:, 1]) <= bar[1] / 2)
        return in_bar | (np.abs(p[:, 0]) <= stem[0] / 2) & (p[:, 1] >= 0) & (p[:, 1] <= bar[1] / 2 + stem[1])

    goal_points = to_world(grid[inside(grid)], goal)
    c, s = np.cos(pose[2]), np.sin(pose[2])
    return float(inside((goal_points - pose[:2]) @ np.array([[c, -s], [s, c]])).mean())
