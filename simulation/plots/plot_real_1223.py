"""12월 23일 실물 시험의 손끝 경로 (data/real_1223의 CSV만 읽는다)."""
import csv
from pathlib import Path

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon

from viz_style import BLOCK, BLOCK_EDGE, GOAL, INK, MUTED, figure, plt, scale_bar, tabletop, time_key, time_line

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "real_1223"
GOAL_POSE = (668.6, 58.1, 89.6)  # mm, mm, 도
SCENES = (("170942", "D 20,000 · 밀고 나서 수평 반복"), ("173115", "R7D 5,000 · 가장 많이 나아간 시험"),
          ("172346", "R7D 5,000 · 막대 끝을 누름"))


def outline(x, y, yaw_deg):
    """T 블록의 윤곽 (m): 막대 200 × 50 mm, 다리 50 × 150 mm."""
    corners = np.array([[-.1, -.025], [.1, -.025], [.1, .025], [.025, .025], [.025, .175], [-.025, .175], [-.025, .025], [-.1, .025]])
    c, s = np.cos(np.radians(yaw_deg)), np.sin(np.radians(yaw_deg))
    return corners @ np.array([[c, s], [-s, c]]) + np.array([x, y]) / 1000


def main():
    with open(DATA / "trials.csv", encoding="utf-8") as f:
        trials = {row["trial"]: row for row in csv.DictReader(f)}
    fig, axes = figure(2, 3, 14, 8.8, top=.92, bottom=.13, gridspec_kw={"height_ratios": [1.6, 1], "hspace": .28, "wspace": .16})
    for k, (name, title) in enumerate(SCENES):
        row = trials[name]
        start, end = ([float(row[f"{when}_{key}"]) for key in ("x_mm", "y_mm", "yaw_deg")] for when in ("start", "end"))
        path = np.loadtxt(DATA / f"path_{name}.csv", delimiter=",", skiprows=1)
        ax = axes[0, k]
        tabletop(ax, outline(*GOAL_POSE), outline(*end))
        ax.add_patch(Polygon(outline(*start), fill=False, edgecolor=BLOCK_EDGE, lw=1.3, ls=(0, (4, 3)), zorder=2))
        time_line(ax, path[:, 1:3] / 1000, 1.6)
        ax.scatter(*path[0, 1:3] / 1000, s=90, facecolors="white", edgecolors=INK, linewidths=2.2, zorder=7)
        ax.set(xlim=(.43, .87), ylim=(-.33, .21), title=title)
        scale_bar(ax)
        ax = axes[1, k]
        time_line(ax, path[:, [0, 3]], 1.3)
        ax.axhline(40, color=MUTED, lw=1, ls=(0, (4, 3)))
        ax.set(xlim=(0, path[-1, 0]), ylim=(0, 160), xlabel="시험 시간 (초)")
    axes[1, 0].set_ylabel("손끝 높이 (mm)")
    fig.legend(handles=[Line2D([], [], ls="", marker="o", mfc="white", mec=INK, mew=2, ms=9, label="시작 손끝"),
                        Line2D([], [], color=BLOCK_EDGE, lw=1.3, ls=(0, (4, 3)), label="블록 시작"),
                        Patch(fc=BLOCK, ec=BLOCK_EDGE, label="블록 끝"), Patch(fc=GOAL, label="목표"),
                        Line2D([], [], color=MUTED, lw=1, ls=(0, (4, 3)), label="블록 윗면 높이 40 mm")],
               loc="lower left", bbox_to_anchor=(.025, .025), ncols=5, fontsize=10.5)
    time_key(fig, (.76, .045, .17, .016))
    fig.savefig(ROOT / "assets" / "real_1223_paths.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    main()
