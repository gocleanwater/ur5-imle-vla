"""Validate and plot published numeric results; no cameras, weights or robot I/O.

Run: python simulation/plots/plot_sim2real_followup.py [--check-only]
Dependencies: numpy, matplotlib. Inputs are relative to this script.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from viz_style import (BAD, BLOCK, BLOCK_EDGE, BLUE, GOAL, INK, MUTED, OK, ORANGE, TIME, bars, figure, plt, scale_bar,
                       tabletop, time_key, time_line)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FOLLOW = DATA / "sim2real_followup"
PRED = DATA / "predicted_rollouts"
REAL = DATA / "real_trial_paths"
TAGS = ("D_loop", "H_loop", "D_press")
TITLES = ("D 20,000 · 높이 반복 장면", "H 5,000 · 조금씩 밀던 장면", "D 20,000 · 윗면 누름 장면")


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def columns(rows, names):
    result = np.array([[float(row[name]) for name in names] for row in rows])
    if not np.isfinite(result).all():
        raise ValueError(f"Nonfinite values in {names}")
    return result


def validate():
    ablation = read_csv(FOLLOW / "ablation_summary.csv")
    protected = read_csv(FOLLOW / "protected_task_control.csv")
    assert sum(int(row["n"]) for row in ablation) == 3552
    assert sum(int(row["n"]) for row in protected) == 240
    baseline = read_csv(FOLLOW / "guard_baseline.csv")
    guard = read_csv(FOLLOW / "guard_final_summary.csv")
    holdout = read_csv(FOLLOW / "holdout_FH_summary.csv")
    assert len(baseline) == len(guard) == 20
    assert sum(int(row["n"]) for row in baseline) == 480
    assert sum(int(row["baseline_press5"]) for row in baseline) == 86
    assert sum(int(row["press5"]) for row in guard) == 0
    assert sum(int(row["press5"]) for row in holdout if row["phase"] == "before") == 56
    assert sum(int(row["press5"]) for row in holdout if row["phase"] == "after") == 0
    full = read_csv(FOLLOW / "full_frame_comparison_summary.csv")
    assert len(full) == 30
    for row in full:
        columns([row], ("xy_max_mean_mm", "dz10_mean_mm", "goal_improvement_mean_mm"))
    full_verification = read_json(FOLLOW / "full_frame_verification.json")
    assert full_verification["batches"] == 390
    assert full_verification["candidate_paths"] == 3120
    assert full_verification["baseline_max_action_difference_between_studies"] == 0
    summaries = read_csv(PRED / "branch_summary.csv")
    assert len(summaries) == 24
    expected = {"D_loop": (1, 4, 3), "H_loop": (6, 1, 1), "D_press": (0, 7, 1)}
    controls = 0
    for tag in TAGS:
        subset = [row for row in summaries if row["group"] == tag]
        assert sorted(int(row["initial_candidate"]) for row in subset) == list(range(1, 9))
        counts = tuple(sum(row["stop"] == reason for row in subset)
                       for reason in ("rest at goal", "pressed block top", "60 seconds"))
        assert counts == expected[tag]
        for row in subset:
            trajectory = read_csv(PRED / f"{tag}_candidate{row['initial_candidate']}_predicted_path.csv")
            steps = int(row["control_steps"])
            assert len(trajectory) == steps + 1
            array = columns(trajectory, ("step", "sim_seconds", "target_x_m", "target_y_m", "target_z_m"))
            np.testing.assert_array_equal(array[:, 0], np.arange(steps + 1))
            np.testing.assert_allclose(array[:, 1], np.arange(steps + 1) / 20)
            assert float(row["seconds"]) == steps / 20
            controls += steps
    assert controls == 15197
    manifest = read_json(REAL / "manifest.json")
    assert sum(row["logged_steps"] for row in manifest) == 6644
    for row in manifest:
        points = read_csv(REAL / f"{row['tag']}_full_path.csv")
        assert len(points) == row["points"]
        assert float(points[-1]["t_seconds"]) == row["last_logged_seconds"]
        columns(points, ("t_seconds", "x_actual_m", "y_actual_m", "z_actual_m"))
    return ablation, full, summaries


def plot_predicted(output, summaries):
    scenes = {row["tag"]: row for row in read_json(FOLLOW / "plot_manifest.json")}
    fig, axes = figure(1, 3, 14, 6.6, "같은 실패 장면에서도 후보마다 결말이 갈렸다",
                       "실패 관측의 8후보를 각각 따라간 시뮬레이션 분기 · 위에서 본 손끝 목표 경로 · 최대 60초", top=.79, bottom=.16,
                       note="첫 관측만 실물 영상이고 이후는 시뮬레이션 영상이다. 실물의 미래나 성공률이 아니며, 장면이 서로 달라 모델 순위로 읽지 않는다.")
    tracks = {tag: [(row, columns(read_csv(PRED / f"{tag}_candidate{row['initial_candidate']}_predicted_path.csv"),
                                  ("target_x_m", "target_y_m"))) for row in summaries if row["group"] == tag] for tag in TAGS}
    parts = [p for tag in TAGS for p in [np.array(scenes[tag]["goal_outline_xy_m"]), *[xy for _, xy in tracks[tag]]]]
    low, high = np.vstack(parts).min(0) - .03, np.vstack(parts).max(0) + .03
    marks = {"rest at goal": ("*", 190, OK, "목표 정지"), "pressed block top": ("X", 75, BAD, "윗면 누름"),
             "60 seconds": ("o", 55, TIME, "60초 종료")}
    for ax, tag, title in zip(axes, TAGS, TITLES):
        tabletop(ax, scenes[tag]["goal_outline_xy_m"], scenes[tag]["block_at_failure_xy_m"])
        for row, xy in tracks[tag]:
            time_line(ax, xy, 1.3, .7)
            marker, size, color, _ = marks[row["stop"]]
            ax.scatter(*xy[-1], marker=marker, s=size, c=color, edgecolors="white", linewidths=1.2, zorder=6)
        ax.scatter(*tracks[tag][0][1][0], s=90, facecolors="white", edgecolors=INK, linewidths=2.2, zorder=7)
        ax.set(xlim=(low[0], high[0]), ylim=(low[1], high[1]))
        count = {k: sum(row["stop"] == k for row, _ in tracks[tag]) for k in marks}
        ax.set_title(f"{title}\n", pad=8)
        ax.text(0, 1.02, " · ".join(f"{marks[k][3]} {count[k]}" for k in marks), transform=ax.transAxes, fontsize=11, color=MUTED)
        scale_bar(ax)
    keys = [Line2D([], [], ls="", marker="o", mfc="white", mec=INK, mew=2, ms=9, label="시작 손끝")]
    keys += [Line2D([], [], ls="", marker=m, mfc=c, mec="white", ms=np.sqrt(z) + 1, label=l) for m, z, c, l in marks.values()]
    keys += [Patch(fc=BLOCK, ec=BLOCK_EDGE, label="블록 추정"), Patch(fc=GOAL, label="목표")]
    fig.legend(handles=keys, loc="lower left", bbox_to_anchor=(.025, .06), ncols=6, fontsize=10.5, columnspacing=1.4)
    time_key(fig, (.75, .085, .18, .02), ("분기 시작", "끝"))
    fig.savefig(output / "predicted_paths.png", dpi=150)
    plt.close(fig)


def plot_observed(output):
    scenes = {row["tag"]: row for row in read_json(FOLLOW / "plot_manifest.json")}
    fig, axes = figure(2, 3, 14, 8.4, "접근은 하지만, 블록 옆에서는 높이만 오르내린다",
                       "실물 시험에 기록된 실제 손끝 경로 · 위: 위에서 본 경로 / 아래: 탁자 위 높이", top=.84, bottom=.13,
                       gridspec_kw={"height_ratios": [1.55, 1], "hspace": .3, "wspace": .16},
                       note="모델 예측이 아니라 실제 기록이다. 블록은 시험 시작 때의 추정 위치다. 세 시험의 시간 길이가 다르다.")
    data = {tag: columns(read_csv(REAL / f"{tag}_full_path.csv"), ("t_seconds", "x_actual_m", "y_actual_m", "z_actual_m")) for tag in TAGS}
    parts = [p for tag in TAGS for p in [np.array(scenes[tag]["goal_outline_xy_m"]),
                                         np.array(scenes[tag]["block_at_trial_start_xy_m"]), data[tag][:, 1:3]]]
    low, high = np.vstack(parts).min(0) - .025, np.vstack(parts).max(0) + .025
    for k, (tag, title) in enumerate(zip(TAGS, TITLES)):
        ax, d = axes[0, k], data[tag]
        tabletop(ax, scenes[tag]["goal_outline_xy_m"], scenes[tag]["block_at_trial_start_xy_m"])
        time_line(ax, d[:, 1:3], 2.4)
        ax.scatter(*d[0, 1:3], s=90, facecolors="white", edgecolors=INK, linewidths=2.2, zorder=7)
        ax.set(xlim=(low[0], high[0]), ylim=(low[1], high[1]), title=title)
        scale_bar(ax)
        ax = axes[1, k]
        time_line(ax, np.column_stack([d[:, 0], d[:, 3] * 1000]), 1.4)
        ax.set(xlim=(0, d[-1, 0]), ylim=(0, 160), xlabel="시험 시간 (초)")
        ax.axhline(40, color=MUTED, lw=1, ls=(0, (4, 3)))
    axes[1, 0].set_ylabel("손끝 높이 (mm)")
    keys = [Line2D([], [], ls="", marker="o", mfc="white", mec=INK, mew=2, ms=9, label="시작 손끝"),
            Patch(fc=BLOCK, ec=BLOCK_EDGE, label="블록 추정"), Patch(fc=GOAL, label="목표"),
            Line2D([], [], color=MUTED, lw=1, ls=(0, (4, 3)), label="블록 윗면 높이 40 mm")]
    fig.legend(handles=keys, loc="lower left", bbox_to_anchor=(.025, .035), ncols=4, fontsize=10.5)
    time_key(fig, (.75, .055, .18, .016))
    fig.savefig(output / "observed_paths.png", dpi=150)
    plt.close(fig)


def plot_comparisons(output, full):
    names = {"CC": "기존\n(중앙 자르기)", "BC": "외부만\n전체 영상", "CB": "손목만\n전체 영상", "BB": "둘 다\n전체 영상", "UU": "둘 다 전체\n+ 반전 제거"}
    fig, axes = figure(1, 2, 13, 5.6, "전체 영상을 넣으면 예측은 커져도, 실제 실행분은 조금만 늘었다",
                       "수평 이동 평균 (mm) · 관측 6개 × 난수 3개 × 후보 8개", top=.73, bottom=.2, sharey=True,
                       note="이동이 커진 것과 블록을 잘 미는 것은 다르다. 전체 영상 조건에서는 초기 상승도 함께 늘었다.")
    for ax, scope, title in zip(axes, ("D_loop", "H_loop"), ("D 20,000 · 자기 반복 장면", "H 5,000 · 자기 시험 장면")):
        rows = [row for row in full if row["scope"] == scope and row["study"] == "public_client"]
        x = np.arange(len(rows))
        bars(ax, x - .2, [float(row["xy_max_mean_mm"]) for row in rows], .37, BLUE, "50행동 중 최대 이동")
        bars(ax, x + .2, [float(row["selected_prefix_xy_mean_mm"]) for row in rows], .37, ORANGE, "선택 후보가 실제 실행하는 앞부분")
        ax.set_xticks(x, [names[row["condition"]] for row in rows])
        ax.set_title(title)
    axes[0].set_ylabel("수평 이동 (mm)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(.025, .86), ncols=2, fontsize=11)
    fig.savefig(output / "full_frame_comparison.png", dpi=150)
    plt.close(fig)

    fig, axes = figure(1, 2, 13, 5.4, "검사는 누름을 막았고, 외부 영상을 바꾸면 밀기가 나왔다",
                       "저장된 행동을 복원한 시뮬레이션에서 재생한 결과", top=.74, bottom=.17, gridspec_kw={"width_ratios": [1, 1.5], "wspace": .2},
                       note="복원 장면의 모의 결과이며 실물 측정이 아니다. 검사는 누름만 막고, 없던 수평 밀기를 만들어 주지는 않는다.")
    ax = axes[0]
    x = np.arange(2)
    bars(ax, x - .2, [100 * 86 / 480, 100 * 56 / 384], .37, BAD, "검사 없음", "{:.1f}%")
    bars(ax, x + .2, [0, 0], .37, OK, "하강 검사 적용", "{:.0f}%")
    ax.set_xticks(x, ["D · 조정 세트\n86/480 → 0/480", "F·H · 추가 검증\n56/384 → 0/384"])
    ax.set(title="윗면 누름으로 중단된 후보", ylabel="비율 (%)")
    ax.legend(loc="upper right", fontsize=10.5)
    ax = axes[1]
    labels = {"RR": "실물\n실물", "RS": "실물\n시뮬", "SR": "시뮬\n실물", "SS": "시뮬\n시뮬"}
    baseline = read_csv(FOLLOW / "guard_baseline.csv")
    x = np.arange(4)
    for shift, color, case, label in ((-.2, BLUE, "161621_c100", "D 반복 관측"), (.2, ORANGE, "165628_c250", "H 시험 관측")):
        values = [round(float(next(r for r in baseline if r["case"] == case and r["condition"] == c)["baseline_forward_mm"]), 1) + 0. for c in labels]
        bars(ax, x + shift, values, .37, color, label)
    ax.set_xticks(x, labels.values())
    ax.text(-.02, -.085, "외부\n손목", transform=ax.transAxes, ha="right", va="center", fontsize=11, color=MUTED, linespacing=1.35)
    ax.set_title("카메라 영상을 바꿨을 때 블록이 목표 쪽으로 간 거리 (mm)")
    ax.legend(loc="upper left", fontsize=10.5)
    fig.savefig(output / "guard_and_camera_comparison.png", dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "assets/sim2real_followup")
    args = parser.parse_args()
    ablation, full, summaries = validate()
    print("Validated: guard 86+56 -> 0; full-frame 390 batches; 24 branches / 15,197 controls; all real log points.")
    if args.check_only:
        return
    args.output_dir.mkdir(parents=True, exist_ok=True)
    plot_predicted(args.output_dir, summaries)
    plot_observed(args.output_dir)
    plot_comparisons(args.output_dir, full)
    print(f"Wrote numeric figures to {args.output_dir}")


if __name__ == "__main__":
    main()
