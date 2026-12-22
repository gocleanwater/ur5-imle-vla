"""높이 반복 진단 차트. 공개한 수치 CSV만 읽는다 (사진, 모델, 로봇 없음).

실행: python simulation/plots/plot_height_diagnosis.py   (필요: numpy, matplotlib)
"""
import csv
from pathlib import Path

import numpy as np

from viz_style import AQUA, BLUE, INK, MUTED, ORANGE, bars, figure, plt

ROOT = Path(__file__).resolve().parent.parent
DATA, OUT = ROOT / "data/height_diagnosis", ROOT / "assets/height_diagnosis"
SCENES = {"press": "D 누름 장면", "Dloop": "D 높이 반복 장면", "Hloop": "H 시험 장면"}
CAMERAS = {"RR": "실물\n실물", "RS": "실물\n시뮬", "SR": "시뮬\n실물", "SS": "시뮬\n시뮬"}


def read(name):
    with (DATA / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def save(fig, name):
    fig.savefig(OUT / name, dpi=150)
    plt.close(fig)


def height_sweep():
    rows = read("height_sweep.csv")
    fig, axes = figure(1, 3, 14, 5.4, "낮으면 올라가고, 65 mm 부근보다 높으면 내려간다",
                       "시뮬레이션 영상에서 시작 높이만 바꿨을 때, 첫 10행동의 높이 변화 (mm, 24후보 평균)", top=.71, bottom=.19, sharey=True,
                       note="0 위 = 상승, 0 아래 = 하강. 낮은 곳의 첫 상승은 정상적인 이동 준비일 수도 있다. 정책 안에 고정된 높이 기준이 있다는 뜻은 아니다.")
    styles = {"current": ("원래 위치", BLUE, "o"), "clear_same_ray": ("바깥으로 떨어진 위치", ORANGE, "s"),
              "clear_goal_back": ("목표 반대편 위치", AQUA, "D")}
    for ax, (scene, title) in zip(axes, SCENES.items()):
        ax.axhspan(0, 50, color="#eef4fc", zorder=0)
        for key, (label, color, marker) in styles.items():
            points = [r for r in rows if r["scene"] == scene and r["position"] == key]
            ax.plot([float(r["height_mm"]) for r in points], [float(r["dz10_mean_mm"]) for r in points], color=color,
                    marker=marker, mec="white", mew=1.2, label=label)
        ax.axhline(0, color=INK, lw=1)
        ax.set(title=title, xlabel="시작할 때 손끝 높이 (mm)", ylim=(-32, 50), xticks=range(10, 81, 10))
        ax.text(80, 45, "상승", ha="right", color=MUTED, fontsize=10.5)
        ax.text(11, -29, "하강", color=MUTED, fontsize=10.5)
    axes[0].set_ylabel("높이 변화 (mm)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(.025, .855), ncols=3, fontsize=11)
    save(fig, "height_sweep.png")


def height_and_camera():
    pairs, cameras = read("height_pairs.csv"), read("domain_comparison.csv")
    fig, axes = figure(1, 2, 14, 5.6, "실물 영상에서는 거의 옆으로 가지 않고, 높이만 되돌리려 한다",
                       "왼쪽: 실물 관측 6쌍 / 오른쪽: 상태와 난수는 그대로 두고 카메라 영상만 교체", top=.76, bottom=.18,
                       gridspec_kw={"wspace": .16},
                       note="관측 쌍은 시각이 서로 다르고 블록 추정 신뢰도가 낮다. 수평 이동이 크다고 목표를 맞춘 것은 아니다.")
    ax, x = axes[0], np.arange(len(pairs))
    bars(ax, x - .2, [float(r["low_dz10_mean_mm"]) for r in pairs], .37, BLUE, "손이 낮을 때 (33–41 mm)", "{:+.1f}")
    bars(ax, x + .2, [float(r["high_dz10_mean_mm"]) for r in pairs], .37, ORANGE, "손이 높을 때 (48–57 mm)", "{:+.1f}")
    ax.axhline(0, color=INK, lw=1)
    ax.set_xticks(x, [f"{'D' if r['pair'].startswith('161621') else 'H'} {r['pair'][-1]}" for r in pairs])
    ax.set_title("첫 10행동의 높이 변화 (mm)")
    ax.legend(loc="upper right", fontsize=10.5)
    ax, x = axes[1], np.arange(4)
    for shift, color, model, label in ((-.2, BLUE, "D", "D 20,000"), (.2, ORANGE, "H", "H 5,000")):
        values = {r["condition"]: float(r["xy_max_mm"]) for r in cameras if r["model"] == model}
        bars(ax, x + shift, [values[c] for c in CAMERAS], .37, color, label)
    ax.set_xticks(x, CAMERAS.values())
    ax.text(-.02, -.085, "외부\n손목", transform=ax.transAxes, ha="right", va="center", fontsize=11, color=MUTED, linespacing=1.35)
    ax.set_title("50행동 중 최대 수평 이동 (mm)")
    ax.legend(loc="upper left", fontsize=10.5)
    save(fig, "height_and_camera.png")


def closed_loop():
    rows = read("closed_loop_seed1001.csv")
    fig, axes = figure(2, 3, 14, 7.8, "계속 다시 보며 실행하면 움직이지만, 목표에 멈추지는 못했다",
                       "시뮬레이션 영상으로 재관측하며 최대 20초 실행 · 난수 1001", top=.79, bottom=.12, sharey="row", sharex=True,
                       gridspec_kw={"hspace": .16}, note="× = 윗면 누름으로 중단, ● = 20초 종료. 9개 실행 중 목표 정지 성공은 없다.")
    styles = {"current_z040": ("원래 위치 (높이 40 mm)", BLUE), "clear_goal_back_z010": ("멀리 떨어진 낮은 위치", ORANGE),
              "ready_z010": ("바로 밀 수 있는 낮은 위치", AQUA)}
    for k, (scene, title) in enumerate(SCENES.items()):
        for key, (label, color) in styles.items():
            part = [r for r in rows if r["case"] == f"{scene}_{key}"]
            t = [float(r["t_seconds"]) for r in part]
            for ax, column in zip(axes[:, k], ("tcp_height_mm", "block_goal_distance_mm")):
                y = [float(r[column]) for r in part]
                ax.plot(t, y, color=color, label=label, lw=1.8)
                ax.scatter(t[-1], y[-1], marker="X" if part[0]["stop"].startswith("pressed") else "o", s=60, color=color,
                           edgecolors="white", zorder=5, clip_on=False)
        axes[0, k].set_title(title)
        axes[1, k].axhline(10, color=MUTED, lw=1, ls=(0, (4, 3)))
        axes[1, k].set(xlabel="시간 (초)", xlim=(0, 20.4))
    axes[1, 0].set_ylim(0, 1.05 * max(float(r["block_goal_distance_mm"]) for r in rows))
    axes[1, 0].text(.3, 14, "성공 거리 10 mm", fontsize=9.5, color=MUTED)
    axes[0, 0].set_ylabel("손끝 높이 (mm)")
    axes[1, 0].set_ylabel("블록과 목표 거리 (mm)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(.025, .895), ncols=3, fontsize=11)
    save(fig, "closed_loop_height_goal.png")


def paths50():
    rows = read("paths50_seed1001.csv")
    for case, who in (("161621_p1_low", "D 20,000 · 높이 반복 장면"), ("165628_p1_low", "H 5,000 · 시험 장면")):
        fig, axes = figure(2, 4, 14, 7.2, f"{who}: 실물 외부 영상에서는 수평 계획이 짧다",
                           "한 관측에서 나온 8후보의 전체 50행동 · 진한 선 = 실제로 선택되는 후보 · 난수 1001", top=.80, bottom=.13,
                           sharex="row", sharey="row", gridspec_kw={"hspace": .42, "wspace": .1},
                           note="위: 위에서 본 이동 (출발점 = 0) / 아래: 행동 순서에 따른 높이 변화. 외부/손목 영상만 바꾸고 상태와 난수는 같다.")
        for k, camera in enumerate(CAMERAS):
            top, down = axes[:, k]
            for candidate in range(1, 9):
                part = [r for r in rows if (r["case"], r["condition"], r["candidate"]) == (case, camera, str(candidate))]
                x, y, z = (np.r_[0, [float(r[c]) for r in part]] for c in ("dx_mm", "dy_mm", "dz_mm"))
                chosen = part[0]["selected"] == "1"
                style = dict(color=BLUE if chosen else "#a9b9ca", lw=2.6 if chosen else 1.1, zorder=4 if chosen else 2)
                top.plot(x, y, **style)
                down.plot(range(51), z, **style)
            top.scatter(0, 0, s=55, facecolors="white", edgecolors=INK, linewidths=1.8, zorder=6)
            top.grid(True, axis="both")
            down.axhline(0, color=INK, lw=1)
            outside, wrist = CAMERAS[camera].split("\n")
            top.set_title(f"외부 {outside} · 손목 {wrist}", fontsize=12)
            top.set_xlabel("x 이동 (mm)")
            down.set_xlabel("행동 순서")
        axes[0, 0].set_ylabel("y 이동 (mm)")
        axes[1, 0].set_ylabel("높이 변화 (mm)")
        save(fig, f"{case}_paths50.png")


if __name__ == "__main__":
    height_sweep()
    height_and_camera()
    closed_loop()
    paths50()
    print("Wrote", OUT)
