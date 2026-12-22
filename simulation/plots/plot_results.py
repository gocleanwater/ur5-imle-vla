"""Rebuild the README charts with Python 3.10+ and the standard library."""
import csv
import re
from collections import Counter
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INK, MUTED, GREEN, ORANGE, BLUE = "#172b43", "#50657b", "#007c72", "#cf572d", "#5479bd"
PAPER = "#f4f7fb"


class Chart:
    def __init__(self, height, title, subtitle):
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {height}" width="960" height="{height}" '
            'font-family="Segoe UI, Apple SD Gothic Neo, Malgun Gothic, sans-serif">',
            f'<title>{escape(title)}</title>',
        ]
        self.rect(0, 0, 960, height, PAPER, 16)
        self.text(32, 43, title, 25, INK, 700)
        self.text(32, 74, subtitle, 17, MUTED)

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
    c = Chart(382, "같은 배치에서 여덟 번 시도하면", "D 20,000   /   최종 평가 50개 배치 × 8회   ·   한 칸은 한 번의 시도, 색은 종료 사유")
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


def comparison(section, name, title, subtitle, n):
    source = (ROOT / "RESULTS.md").read_text(encoding="utf8").split(section + "\n", 1)[1]
    table = re.search(r"^\|.+(?:\n\|.+)+", source, re.M).group()
    rows = []
    for line in table.splitlines()[2:]:
        label, _, result, *_ = [s.strip() for s in line.replace("*", "").strip("|").split("|")]
        if "/" in result:  # 200-trial reference excluded from the 400-trial ranking
            continue
        rows.append((label.replace(" (선택)", ""), int(result.split()[0])))
    if len(rows) != 6:
        raise ValueError(f"Check table for {section}")
    c = Chart(342, title, subtitle)
    scale = 560 / max(v for _, v in rows)
    for i, (label, v) in enumerate(rows):
        y = 101 + 39 * i
        c.text(32, y + 17, label, 18, INK, 700 if i == 0 else 500)
        c.rect(202, y, 560, 21, "#e1e8f1", 5)
        c.rect(202, y, v * scale, 21, GREEN if i == 0 else BLUE, 5)
        c.text(820, y + 17, v, 19, INK, 700, "end")
        c.text(926, y + 17, f"{100*v/n:g}%", 18, MUTED, 500, "end")
    c.save(name)


if __name__ == "__main__":
    outcomes()
    comparison("## 1. 실행 방법 비교", "planning", "다시 계획하는 시점을 바꾼 실험",
               "1단계 모델   /   방법별 200회   ·   막대 길이는 성공 횟수", 200)
    comparison("### 최종 저장본 고르기", "candidates", "3라운드 후보별 성공 횟수",
               "선택용 배치 1900–1949   /   후보별 400회   ·   윗면 누르기 실패 규칙 적용", 400)
