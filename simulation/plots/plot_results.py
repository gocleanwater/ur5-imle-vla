"""Rebuild the final evaluation chart with Python 3.10+ and the standard library."""
import csv
from collections import Counter
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INK, MUTED, GREEN, ORANGE = "#172b43", "#50657b", "#007c72", "#cf572d"


class Chart:
    def __init__(self, height, title):
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 84 960 {height}" width="960" height="{height}" '
            'font-family="Segoe UI, Apple SD Gothic Neo, Malgun Gothic, sans-serif">',
            f'<title>{escape(title)}</title>',
        ]
        self.rect(0, 84, 960, height, "#ffffff", 0)

    def rect(self, x, y, w, h, color, radius=3):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w:g}" height="{h}" rx="{radius}" fill="{color}"/>')

    def text(self, x, y, label, size=17, color=INK, weight=400, anchor="start"):
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                          f'text-anchor="{anchor}" fill="{color}">{escape(str(label))}</text>')

    def save(self, name):
        (ROOT / "assets" / f"{name}.svg").write_text("\n".join(self.parts + ["</svg>", ""]), encoding="utf8", newline="\n")


def outcomes():
    with (ROOT / "data/D_020000_final.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    colors = {"rest at goal": GREEN, "pressed block top": ORANGE, "time": "#b9c8da", "out of reach": INK}
    counts = Counter(row["stop"] for row in rows)
    grid = {(int(r["repeat"]), int(r["seed"])): r for r in rows}
    if len(rows) != 400 or len(grid) != 400:
        raise ValueError("Expected one entry per seed and repeat")
    c = Chart(282, "최종 평가 400회의 종료 사유")
    for i, seed in enumerate(range(1950, 2000)):
        x = 83 + 16 * i
        if i % 5 == 0:
            c.text(x + 7, 111, seed, 15, MUTED, 500, "middle")
        for k in range(8):
            row = grid[k, seed]
            y = 121 + k * 23
            c.rect(x, y, 14, 20, colors[row["stop"]])
            if row["success"] == "1" and row["stop"] == "time":
                c.rect(x + 3, y + 6, 8, 8, INK, 4)
    c.text(927, 111, "성공", 15, MUTED, 500, "end")
    for k in range(8):
        y = 137 + k * 23
        c.text(32, y, f"r{k}", 16, MUTED)
        c.text(927, y, sum(int(grid[k, s]["success"]) for s in range(1950, 2000)), 16, INK, 700, "end")
    for x, key, label in zip([32, 211, 410, 592], colors, ["목표 정지", "윗면 누름", "시간 종료", "도달 범위 밖"]):
        c.rect(x, 334, 14, 16, colors[key])
        c.text(x + 22, 348, f"{label}  {counts[key]}", 17, INK, 600)
    c.text(922, 348, "●  시간 종료 시 성공", 16, INK, 500, "end")
    c.save("final_outcomes")


if __name__ == "__main__":
    outcomes()
