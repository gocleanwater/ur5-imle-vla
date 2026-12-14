"""Positive control: our input conversion and the checkpoint on a LIBERO task it was trained on.

    CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 python sim/push_t/check_libero.py

Runs "push the plate to the front of the stove" in closed loop, with the images mirrored as in the
training data and, as a negative control, not mirrored.
"""

import os
import sys
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
from libero.libero import benchmark, get_libero_path
from libero.libero.envs import OffScreenRenderEnv
from scipy.spatial.transform import Rotation

from libero_input import model_image, to_axis_angle
from offline_inference import CHECKPOINT, EXECUTED_ACTIONS, Policy

TASK = 5  # in libero_goal
EPISODES = 3
MAX_STEPS = 300


def model_inputs(observation, mirrored):
    # robosuite returns images bottom row first; [::-1] makes them upright
    images = [model_image(observation[f"{c}_image"][::-1]) for c in ("agentview", "robot0_eye_in_hand")]
    if not mirrored:
        images = [image[:, ::-1] for image in images]
    rotation = Rotation.from_quat(observation["robot0_eef_quat"]).as_matrix()
    state = [observation["robot0_eef_pos"], to_axis_angle(rotation), observation["robot0_gripper_qpos"]]
    return *images, np.concatenate(state).astype(np.float32)


def run(policy, suite, episode, mirrored):
    task = suite.get_task(TASK)
    bddl = Path(get_libero_path("bddl_files")) / task.problem_folder / task.bddl_file
    env = OffScreenRenderEnv(bddl_file_name=str(bddl), camera_heights=256, camera_widths=256)
    try:
        env.seed(1)
        env.reset()
        env.set_init_state(suite.get_task_init_states(TASK)[episode])
        for _ in range(10):  # let the objects settle
            observation, *_ = env.step([0, 0, 0, 0, 0, 0, -1])
        step = 0
        while step < MAX_STEPS:
            chunk = policy(*model_inputs(observation, mirrored), task.language, 1, seed=step)[0]
            for action in chunk[:EXECUTED_ACTIONS]:
                observation, *_ = env.step(action)
                step += 1
                if env.check_success():
                    return True, step
        return False, step
    finally:
        env.close()


def main():
    policy = Policy(CHECKPOINT)
    suite = benchmark.get_benchmark_dict()["libero_goal"]()
    for mirrored in (True, False):
        for episode in range(EPISODES):
            success, steps = run(policy, suite, episode, mirrored)
            print(f"images mirrored={mirrored} episode={episode} success={success} steps={steps}", flush=True)


if __name__ == "__main__":
    main()
