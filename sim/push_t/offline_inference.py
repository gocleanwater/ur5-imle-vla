"""Ask the public IMLE-VLA LIBERO checkpoint what it would do in a recorded episode. Nothing moves.

    CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=1 \
        python sim/push_t/offline_inference.py ~/ur5-runs/push_t/<episode_id>

Two views of the same recorded robot and block states are tried:
  recorded  the saved frames and the real hand direction
  libero    frames rendered again with LIBERO's camera poses and the hand turned so that the fingers
            open sideways, as in the training data (only steps before contact)
Each is also given as its mirror image, where a policy that sees the scene must push the other way.
"""

import argparse
import copy
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
sys.path.insert(0, str(Path(__file__).parent))

import mujoco
import numpy as np
import torch
from PIL import Image

import scene
from libero_input import BASE_X, TABLE_TOP_Z, commanded_motion, mirror_state, model_image, model_state
from record import read_episode, read_frame

CHECKPOINT = "~/Documents/IMLE-VLA/lerobot/ckpt/libero/imle_vla_libero_h10_overall/pretrained_model"
EXECUTED_ACTIONS = 10  # execution horizon of the h10 checkpoints
PROMPTS = [
    "push the red block to the green area",
    "push the T-shaped block to the green target",
    "push the plate to the front of the stove",  # a training task; its objects are absent here
]


class Policy:
    """The checkpoint with its own pre- and postprocessing, float32 and without EMA as run before in LIBERO."""

    def __init__(self, checkpoint):
        from lerobot.configs.policies import PreTrainedConfig
        from lerobot.policies.factory import make_pre_post_processors
        from lerobot.policies.pi05.modeling_pi05 import PI05Policy

        path = str(Path(checkpoint).expanduser())
        config = PreTrainedConfig.from_pretrained(path)
        config.device, config.dtype = "cuda", "float32"
        config.use_ema = config.compile_model = config.gradient_checkpointing = False
        self.policy = PI05Policy.from_pretrained(path, config=config).to("cuda").eval()
        self.before, self.after = make_pre_post_processors(
            policy_cfg=config,
            pretrained_path=path,
            preprocessor_overrides={"device_processor": {"device": "cuda"}},
        )
        self.noise_shape = (config.chunk_size, config.max_action_dim)

    def __call__(self, scene_image, wrist_image, state, prompt, samples, seed=0):
        """Action chunks [samples, chunk, 7], one per noise sample."""

        def image(array):
            return torch.from_numpy(array.copy()).permute(2, 0, 1).float().div(255).expand(samples, -1, -1, -1)

        batch = self.before(
            {
                "observation.images.image": image(scene_image),
                "observation.images.image2": image(wrist_image),
                "observation.state": torch.from_numpy(state).expand(samples, -1),
                "task": [prompt] * samples,
            }
        )
        generator = torch.Generator("cuda").manual_seed(seed)
        noise = torch.randn(samples, *self.noise_shape, generator=generator, device="cuda")
        with torch.no_grad():
            chunk = self.policy.predict_action_chunk(batch, noise=noise)
        return torch.stack([self.after(chunk[:, i]) for i in range(chunk.shape[1])], 1).float().cpu().numpy()


def libero_view_config(config):
    """The recorded scene with cameras where LIBERO has them relative to the table and the hand."""
    config = copy.deepcopy(config)
    config["image_size"] = {"width": 256, "height": 256}
    yaw = np.deg2rad(config["gripper"]["yaw_in_tool0_deg"])
    x_axis = np.array([np.cos(yaw), np.sin(yaw), 0])  # hand x axis in tool0
    agent = np.array([0.6586 - BASE_X, 0.0, 1.6104 - TABLE_TOP_Z + config["table"]["top_z_m"]])
    eye = 0.05 * x_axis + [0, 0, config["gripper"]["tcp_from_flange_m"] - 0.097]
    config["cameras"] = {
        "scene": {
            "position_m": agent.tolist(),
            "target_m": (agent - [0.778, 0, 0.628]).tolist(),
            "up": [0, 0, 1],
            "fovy_deg": 45,
        },
        "wrist": {
            "position_m": eye.tolist(),
            "target_m": (eye + [0, 0, 1]).tolist(),
            "up": x_axis.tolist(),
            "fovy_deg": 75,
        },
    }
    return config


def recorded_view(episode, metadata, rows, steps):
    config = metadata["config"]
    for k in steps:
        images = {c: np.asarray(read_frame(episode / rows[k]["frames"][c])[1]) for c in ("scene", "wrist")}
        state = model_state(
            rows[k]["tcp_pose"], config["gripper"]["yaw_in_tool0_deg"], config["table"]["top_z_m"]
        )
        yield k, images, state


def libero_view(metadata, rows, steps):
    config = libero_view_config(metadata["config"])
    model = scene.build_spec(config).compile()
    data = mujoco.MjData(model)
    with mujoco.Renderer(model, 256, 256) as renderer:
        for k in steps:
            data.qpos[:6] = rows[k]["joint_positions_rad"]
            # the tool axis is vertical, so this only turns the hand to LIBERO's direction
            data.qpos[5] -= np.deg2rad(config["gripper"]["yaw_in_tool0_deg"])
            data.qpos[6:9] = rows[k]["block_pose"]["position_m"]
            data.qpos[9:13] = rows[k]["block_pose"]["quaternion_wxyz"]
            mujoco.mj_forward(model, data)
            images = {}
            for camera in ("scene", "wrist"):
                renderer.update_scene(data, camera=camera)
                images[camera] = renderer.render()
            quat = np.empty(4)
            mujoco.mju_mat2Quat(quat, data.site("tcp").xmat)
            pose = {"position_m": data.site("tcp").xpos, "quaternion_wxyz": quat}
            yield k, images, model_state(pose, config["gripper"]["yaw_in_tool0_deg"], config["table"]["top_z_m"])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("episode", type=Path)
    parser.add_argument("--checkpoint", default=CHECKPOINT)
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--output", type=Path, help="default: <episode>_offline_inference")
    args = parser.parse_args()
    episode = args.episode.expanduser()
    output = args.output or episode.with_name(episode.name + "_offline_inference")
    output.mkdir(parents=True, exist_ok=False)

    metadata, rows = read_episode(episode)
    first_contact = next(
        k for k, r in enumerate(rows) if any("gripper" in g for c in r["contacts"] for g in c["geoms"])
    )
    before = [0, 200, 350, 500]
    views = {
        "recorded": recorded_view(episode, metadata, rows, [*before, first_contact, 900]),
        "libero": libero_view(metadata, rows, before),
    }
    policy = Policy(args.checkpoint)
    results = []
    for view, frames in views.items():
        for step, images, state in frames:
            inputs = {c: model_image(images[c]) for c in ("scene", "wrist")}
            variants = {
                "normal": (inputs["scene"], inputs["wrist"], state),
                "mirrored": (inputs["scene"][:, ::-1], inputs["wrist"][:, ::-1], mirror_state(state)),
            }
            for variant, (scene_image, wrist_image, variant_state) in variants.items():
                pair = np.concatenate([scene_image, wrist_image], axis=1)
                Image.fromarray(pair).save(output / f"input_{view}_{variant}_{step:04d}.png")
                for prompt in PROMPTS:
                    actions = policy(scene_image, wrist_image, variant_state, prompt, args.samples)
                    motion = np.stack([commanded_motion(a[:EXECUTED_ACTIONS]).sum(0) for a in actions])
                    results.append(
                        {
                            "view": view,
                            "variant": variant,
                            "step": step,
                            "phase": rows[step]["phase"],
                            "prompt": prompt,
                            "state": variant_state.tolist(),
                            "commanded_motion_mm": (1000 * motion).tolist(),
                            "actions": actions[:, :EXECUTED_ACTIONS].tolist(),
                        }
                    )
                    mean, spread = 1000 * motion.mean(0), 1000 * motion.std(0)
                    print(view, variant, step, prompt, "mm", mean.round(0), "+-", spread.round(0), flush=True)
    report = {
        "episode": str(episode),
        "checkpoint": str(args.checkpoint),
        "samples": args.samples,
        "axes": "x away from the robot, y to its left, z up; the recorded push is along +y",
        "executed_actions": EXECUTED_ACTIONS,
        "results": results,
    }
    (output / "results.json").write_text(json.dumps(report) + "\n")
    print(output)


if __name__ == "__main__":
    main()
