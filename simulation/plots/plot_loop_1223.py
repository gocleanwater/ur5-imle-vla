"""12월 23일 수평 반복의 원인 분석 그림 2장 (data/loop_1223과 data/real_1223의 CSV만 읽는다).

실행: python simulation/plots/plot_loop_1223.py   (필요: numpy, matplotlib)
"""
import csv

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from plot_real_1223 import GOAL_POSE, ROOT, outline
from viz_style import BLOCK, BLOCK_EDGE, BLUE, GOAL, INK, MUTED, ORANGE, bars, figure, plt, scale_bar, tabletop

DATA, OUT = ROOT / "data" / "loop_1223", ROOT / "assets"
SPOTS = {"171710": ("D가 막힌 자리", (619, -45.5, -56.5)), "173752": ("R7D가 막힌 자리", (595, 32, -37))}
CONDITIONS = [("base", "실물 사진\n그대로"), ("no_glare", "반사\n지우기"), ("add_glare", "반사\n넣기"), ("full_goal", "목표를 다\n보이게"), ("no_goal_scene", "외부 사진에서\n목표 지우기"),
              ("other_state", "손 위치 숫자만\n반대편"), ("sim_wrist", "손목 사진만\n시뮬레이션"), ("blank_wrist", "손목 사진\n가리기"), ("sim_scene", "외부 사진만\n시뮬레이션"),
              ("sim_both", "둘 다\n시뮬레이션")]


def read(name):
    with open(DATA / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def plans():
    rows = read("plans.csv")
    fig, axes = figure(2, 4, 15, 8.6, top=.90, bottom=.11, gridspec_kw={"height_ratios": [1.5, 1], "hspace": .16, "wspace": .12})
    for k, (model, trial) in enumerate((m, t) for t in SPOTS for m in ("D", "R7D")):
        top, height = axes[0, k], axes[1, k]
        spot, block = SPOTS[trial]
        tabletop(top, outline(*GOAL_POSE), outline(*block))
        for side, color in (("left", BLUE), ("right", ORANGE)):
            part = [r for r in rows if r["model"] == model and r["trial"] == trial and r["side"] == side]
            for call in dict.fromkeys(r["call"] for r in part):
                path = [r for r in part if r["call"] == call]
                xyz = np.array([[float(r[c]) for c in ("x_mm", "y_mm", "z_mm")] for r in path])
                top.plot(*xyz[:, :2].T / 1000, color=color, lw=1.1, alpha=.7, zorder=4)
                top.plot(*xyz[0, :2] / 1000, "o", color=color, ms=5.5, mec="white", zorder=5)
                for r, p in zip(path, xyz):
                    if r["comes_down"] == "1":
                        top.plot(*p[:2] / 1000, "v", color=color, ms=9, mec=INK, mew=.8, zorder=6)
                height.plot(xyz[:, 2], color=color, lw=1.1, alpha=.7)
        top.set(xlim=(.47, .83), ylim=(-.22, .23), title=f"{model} · {spot}")
        scale_bar(top)
        height.axvspan(0, 10, color="#eef4fc", zorder=0)
        height.set(xlim=(0, 50), ylim=(0, 85), xlabel="계획의 걸음")
        if k:
            height.tick_params(labelleft=False)
    axes[1, 0].set_ylabel("손끝 높이 (mm)")
    fig.legend(handles=[Line2D([], [], color=BLUE, marker="o", label="손이 왼쪽 끝에 있을 때의 계획"),
                        Line2D([], [], color=ORANGE, marker="o", label="손이 오른쪽 끝에 있을 때의 계획"),
                        Line2D([], [], color=MUTED, marker="v", mec=INK, ls="", label="내려가려던 자리"),
                        Patch(fc=BLOCK, ec=BLOCK_EDGE, label="블록"), Patch(fc=GOAL, label="목표")],
               loc="lower left", bbox_to_anchor=(.06, 0), ncols=5, fontsize=10.5)
    fig.savefig(OUT / "loop_1223_plans.png", dpi=120)
    plt.close(fig)


def one_change():
    rows = {(r["model"], r["trial"], r["condition"]): r for r in read("one_change.csv")}
    fig, axes = figure(2, 1, 16, 8.8, top=.90, bottom=.10, gridspec_kw={"hspace": .42})
    x = np.arange(len(CONDITIONS))
    for ax, model in zip(axes, ("D", "R7D")):
        for shift, side, color, label in ((-.2, "left", BLUE, "손이 왼쪽 끝에 있을 때"), (.2, "right", ORANGE, "손이 오른쪽 끝에 있을 때")):
            values = [np.mean([float(rows[model, t, c][f"move_{side}_mm"]) for t in ("170942", "171710")]) for c, _ in CONDITIONS]
            bars(ax, x + shift, values, .37, color, label, "{:+.0f}")
        ax.axhline(0, color=INK, lw=1)
        ax.set_xticks(x, [label for _, label in CONDITIONS])
        ax.set(title=f"{model}: 다음 10걸음의 이동 (mm, +는 오른쪽)", ylim=(-62, 82))
    axes[0].legend(loc="upper left", bbox_to_anchor=(.45, 1.2), ncols=2)
    fig.savefig(OUT / "loop_1223_one_change.png", dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    plans()
    one_change()
