"""On-disk format of one episode.

<root>/<episode_id>/frames/<camera>/<step_id>.png   RGB; the key is also embedded as PNG text
<root>/<episode_id>/steps.jsonl                     one row per state s[k] and the command u[k]
<root>/<episode_id>/metadata.json                   written last, so its absence marks a partial run
"""

import json
from pathlib import Path

from PIL import Image
from PIL.PngImagePlugin import PngInfo

CAMERAS = ("wrist", "scene")


def frame_path(camera, step_id):
    return f"frames/{camera}/{step_id:06d}.png"


class EpisodeRecorder:
    def __init__(self, root, episode_id):
        self.episode_id = episode_id
        self.directory = Path(root).expanduser() / episode_id
        self.directory.mkdir(parents=True, exist_ok=False)
        for camera in CAMERAS:
            (self.directory / "frames" / camera).mkdir(parents=True)
        self._rows = (self.directory / "steps.jsonl").open("w")

    def write(self, row, images):
        for camera in CAMERAS:
            key = PngInfo()
            key.add_text("episode_id", row["episode_id"])
            key.add_text("step_id", str(row["step_id"]))
            key.add_text("camera", camera)
            Image.fromarray(images[camera]).save(
                self.directory / row["frames"][camera], pnginfo=key, compress_level=1
            )
        self._rows.write(json.dumps(row, allow_nan=False) + "\n")

    def close(self, metadata):
        self._rows.close()
        (self.directory / "metadata.json").write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        )


def read_episode(directory):
    directory = Path(directory)
    metadata = json.loads((directory / "metadata.json").read_text())
    rows = [json.loads(line) for line in (directory / "steps.jsonl").read_text().splitlines()]
    return metadata, rows


def read_frame(path):
    """Return (embedded (episode_id, step_id, camera), RGB image)."""
    with Image.open(path) as image:
        image.load()
        text = image.text
        return (text["episode_id"], int(text["step_id"]), text["camera"]), image.copy()
