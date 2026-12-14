"""Show saved offline inference results in a window. Loads no model and moves nothing.

    DISPLAY=:1 python sim/push_t/show_inference.py ~/ur5-runs/push_t/<episode_id>_offline_inference

Space pauses, the left and right arrow keys change the page, Esc closes the window.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageTk

from libero_input import BASE_X, TABLE_TOP_Z, model_image
from record import read_episode, read_frame

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-{}.ttc"
WIDTH, HEIGHT, PANEL = 1500, 900, 560
PANELS = {"normal": 130, "mirrored": 810}  # left edge of each panel
PANEL_TOP = 170
PROMPT = "push the red block to the green area"
WHITE, GREY, GREEN, RED, YELLOW = "#ffffff", "#b4bcc8", "#3ddc84", "#ff5a5a", "#ffd54a"
DIRECTION_LENGTH_M = 0.12
# (view, step, title)
SCENES = [
    ("recorded", 667, "장면 1 · 손가락이 블록에 닿은 순간"),
    ("libero", 500, "장면 2 · 닿기 전, 카메라와 손을 학습 환경처럼 맞춤"),
]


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


class Pages:
    def __init__(self, folder):
        from offline_inference import libero_view_config

        self.folder = folder
        self.report = json.loads((folder / "results.json").read_text())
        episode = Path(self.report["episode"])
        metadata, rows = read_episode(episode)
        self.config = metadata["config"]
        self.cameras = {
            "recorded": self.config["cameras"]["scene"],
            "libero": libero_view_config(self.config)["cameras"]["scene"],
        }
        for camera in self.cameras.values():
            camera.setdefault("up", [0, 0, 1])
        self.fonts = {
            (size, bold): ImageFont.truetype(FONT.format("Bold" if bold else "Regular"), size, index=1)
            for size in (22, 26, 30, 42)
            for bold in (False, True)
        }
        steps = range(0, len(rows), 25)
        frames = [np.asarray(read_frame(episode / rows[k]["frames"]["scene"])[1]) for k in steps]
        self.movie = [(k, Image.fromarray(model_image(f)).resize((PANEL, PANEL))) for k, f in zip(steps, frames)]
        self.pages = [(self.movie_page, (i,), 90) for i in range(len(self.movie))]
        self.pages[-1] = (*self.pages[-1][:2], 2500)
        for scene in SCENES:
            self.pages += [(self.scene_page, (*scene, stage), ms) for stage, ms in ((1, 6000), (2, 5000), (3, 11000))]

    def text(self, draw, xy, text, size=26, color=WHITE, bold=False, anchor="la"):
        draw.text(xy, text, font=self.fonts[size, bold], fill=color, anchor=anchor)

    def canvas(self, title, subtitle):
        image = Image.new("RGB", (WIDTH, HEIGHT), "#171a21")
        draw = ImageDraw.Draw(image)
        self.text(draw, (60, 28), title, 42, bold=True)
        self.text(draw, (60, 92), subtitle, 26, GREY)
        return image, draw

    def movie_page(self, index):
        step, frame = self.movie[index]
        image, draw = self.canvas(
            "먼저 · 저장해 둔 시연 영상", "모델이 아니라, 미리 짜 둔 프로그램이 가상 UR5를 움직여 민 기록이에요."
        )
        image.paste(frame, (130, PANEL_TOP))
        for i, (text, color) in enumerate(
            [
                (f"{step * 0.004:.1f}초 / 4.8초", WHITE),
                ("", WHITE),
                ("이 기록에서 한 순간을 골라", WHITE),
                ("사진과 손 위치를 모델에 주고", WHITE),
                ("“너라면 어디로 움직일래?”라고", YELLOW),
                ("물어본 것이 오프라인 추론이에요.", WHITE),
                ("", WHITE),
                ("모델의 답으로 로봇을 움직이지는 않았어요.", GREY),
            ]
        ):
            self.text(draw, (760, 240 + 52 * i), text, 30, color)
        return image

    def result(self, view, variant, step):
        return next(
            r
            for r in self.report["results"]
            if (r["view"], r["variant"], r["step"], r["prompt"]) == (view, variant, step, PROMPT)
        )

    def arrow(self, draw, variant, view, state, motion, color):
        """Horizontal motion from the fingertips, drawn to scale on the image the model received."""
        start = np.array([state[0] - BASE_X, state[1], state[2] - TABLE_TOP_Z + self.config["table"]["top_z_m"]])
        ends = []
        for point in (start, start + [motion[0], motion[1], 0]):
            # Both panels show +y (the robot's left) on the left: undo the mirroring of each world.
            u, v = project(self.cameras[view], point if variant == "normal" else point * [1, -1, 1], PANEL)
            ends.append(np.array([PANEL - u if variant == "normal" else u, v]) + [PANELS[variant], PANEL_TOP])
        (a, b), direction = ends, ends[1] - ends[0]
        direction /= np.linalg.norm(direction)
        side = np.array([-direction[1], direction[0]])
        draw.line([*a, *(b - 18 * direction)], fill=color, width=10)
        draw.polygon([tuple(b), tuple(b - 30 * direction + 18 * side), tuple(b - 30 * direction - 18 * side)], fill=color)

    def scene_page(self, view, step, title, stage):
        subtitle = {
            1: "① 모델에 준 것: 이 사진, 손목 사진, 손 위치, 그리고 영어 문장",
            2: "② 정답 방향: 초록 자리 쪽으로 밀어야 해요 (초록 화살표, 방향만 표시)",
            3: "③ 모델의 답: 앞으로 0.5초 동안 가려는 곳 (빨간 화살표, 실제 길이)",
        }[stage]
        image, draw = self.canvas(title, subtitle)
        for variant, left in PANELS.items():
            result = self.result(view, variant, step)
            pair = Image.open(self.folder / f"input_{view}_{variant}_{step:04d}.png")
            image.paste(pair.crop((0, 0, 256, 256)).resize((PANEL, PANEL), Image.Resampling.LANCZOS), (left, PANEL_TOP))
            image.paste(pair.crop((256, 0, 512, 256)).resize((150, 150)), (left + PANEL - 156, PANEL_TOP + 6))
            draw.rectangle([left + PANEL - 157, PANEL_TOP + 5, left + PANEL - 6, PANEL_TOP + 156], outline=WHITE)
            self.text(draw, (left + PANEL - 81, PANEL_TOP + 160), "손목 사진", 22, WHITE, anchor="ma")
            name = "원래 장면" if variant == "normal" else "좌우를 뒤집은 장면"
            self.text(draw, (left, PANEL_TOP - 36), name, 26, YELLOW, bold=True)
            correct = 1 if variant == "normal" else -1
            below = PANEL_TOP + PANEL + 12
            if stage >= 2:
                self.arrow(draw, variant, view, result["state"], [0, correct * DIRECTION_LENGTH_M], GREEN)
                self.text(draw, (left, below), f"정답: {'왼쪽' if correct > 0 else '오른쪽'}", 30, GREEN, bold=True)
            if stage == 3:
                motion = np.mean(result["commanded_motion_mm"], axis=0)
                self.arrow(draw, variant, view, result["state"], motion / 1000, RED)
                answer = f"모델: {'왼쪽' if motion[1] > 0 else '오른쪽'} {abs(motion[1]):.0f}mm"
                self.text(draw, (left + 200, below), answer, 30, RED, bold=True)
        if stage == 1:
            self.text(draw, (60, 780), f"질문 문장: “{PROMPT}”", 30, YELLOW)
            self.text(draw, (60, 826), "= 빨간 블록을 초록 영역으로 밀어라", 26, GREY)
        if stage == 3:
            self.text(draw, (60, 800), "정답이 반대인 두 장면에서 똑같이 왼쪽 → 블록을 보고 정한 답이 아니에요.", 30, YELLOW, bold=True)
        self.text(
            draw, (WIDTH - 60, HEIGHT - 34), "스페이스: 멈춤 · ←→: 넘기기 · Esc: 닫기   (저장된 결과, 로봇은 안 움직임)", 22, GREY, anchor="ra"
        )
        return image

    def render(self, index):
        function, arguments, _ = self.pages[index]
        return function(*arguments)


def show(pages):
    import tkinter

    window = tkinter.Tk()
    window.title("IMLE-VLA 오프라인 추론 보기")
    window.geometry(f"{WIDTH}x{HEIGHT}+200+60")
    label = tkinter.Label(window, borderwidth=0)
    label.pack()
    state = {"index": 0, "paused": False, "timer": None}

    def draw():
        label.image = ImageTk.PhotoImage(pages.render(state["index"]))
        label.configure(image=label.image)
        if state["timer"]:
            window.after_cancel(state["timer"])
        state["timer"] = None if state["paused"] else window.after(pages.pages[state["index"]][2], move, 1)

    def move(amount):
        state["index"] = (state["index"] + amount) % len(pages.pages)
        draw()

    def pause(_):
        state["paused"] = not state["paused"]
        draw()

    window.bind("<space>", pause)
    window.bind("<Right>", lambda _: move(1))
    window.bind("<Left>", lambda _: move(-1))
    window.bind("<Escape>", lambda _: window.destroy())
    draw()
    window.mainloop()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results", type=Path)
    parser.add_argument("--save-pages", type=Path, help="write the still pages here instead of opening a window")
    args = parser.parse_args()
    pages = Pages(args.results.expanduser())
    if args.save_pages:
        args.save_pages.mkdir(parents=True, exist_ok=True)
        for index in range(len(pages.movie) - 1, len(pages.pages)):
            pages.render(index).save(args.save_pages / f"page_{index:03d}.png")
    else:
        show(pages)


if __name__ == "__main__":
    main()
