"""Validate and plot published numeric results; no cameras, weights or robot I/O.

Run: python simulation/plot_sim2real_followup.py [--check-only]
Dependencies: numpy, matplotlib. Inputs are relative to this script.
"""

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import Polygon

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
FOLLOW = DATA / "sim2real_followup"
PRED = DATA / "predicted_rollouts"
REAL = DATA / "real_trial_paths"
TAGS = ("D_loop", "H_loop", "D_press")
TITLES = ("D 20,000: repetition scene", "H 5,000: failure scene", "D 20,000: pressing scene")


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


def add_scene(ax, scene, start=False):
    ax.add_patch(Polygon(scene["goal_outline_xy_m"], color="#99e88a", alpha=.9))
    key = "block_at_trial_start_xy_m" if start else "block_at_failure_xy_m"
    ax.add_patch(Polygon(scene[key], facecolor="#9eb2c1", edgecolor="#627586", alpha=.9))


def path_plot(ax, xyz, original=False):
    xy = xyz[:, :2]
    segments = np.stack((xy[:-1], xy[1:]), axis=1)
    line = LineCollection(segments, cmap="plasma", norm=plt.Normalize(0, 1),
                          linewidths=2 if original else 1.1, alpha=.9)
    line.set_array(np.linspace(0, 1, len(segments)))
    ax.add_collection(line)


def plot_paths(output, summaries, observed=False):
    scenes = {row["tag"]: row for row in read_json(FOLLOW / "plot_manifest.json")}
    tracks = {}
    for tag in TAGS:
        if observed:
            points = read_csv(REAL / f"{tag}_full_path.csv")
            tracks[tag] = [(None, columns(points, ("x_actual_m", "y_actual_m", "z_actual_m")))]
        else:
            tracks[tag] = []
            for row in summaries:
                if row["group"] == tag:
                    points = read_csv(PRED / f"{tag}_candidate{row['initial_candidate']}_predicted_path.csv")
                    tracks[tag].append((row, columns(points, ("target_x_m", "target_y_m", "target_z_m"))))
    extent = np.vstack([part for tag in TAGS for part in
                        [np.array(scenes[tag]["goal_outline_xy_m"]),
                         np.array(scenes[tag]["block_at_trial_start_xy_m" if observed else "block_at_failure_xy_m"]),
                         *[xyz[:, :2] for _, xyz in tracks[tag]]]])
    low, high = extent.min(0) - .035, extent.max(0) + .035
    middle, span = (low + high) / 2, max(high - low)
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.8))
    for ax, tag, title in zip(axes, TAGS, TITLES):
        add_scene(ax, scenes[tag], start=observed)
        for row, xyz in tracks[tag]:
            path_plot(ax, xyz, original=observed or row["initial_candidate"] == row["original_selected_candidate"])
            if row:
                marker = "*" if row["success"] == "True" else "x" if row["stop"] == "pressed block top" else "o"
                ax.scatter(*xyz[-1, :2], marker=marker, s=30, c="#daa900", zorder=5)
        ax.scatter(*tracks[tag][0][1][0, :2], s=50, c="#2476ff", zorder=6)
        ax.set(xlim=(middle[0] - span / 2, middle[0] + span / 2),
               ylim=(middle[1] - span / 2, middle[1] + span / 2), aspect="equal", title=title)
        ax.axis("off")
    kind = "Recorded real TCP paths: start to end" if observed else "Eight branched policy rollouts from saved real failure observations"
    fig.suptitle(kind, fontsize=17)
    note = ("Observed logs, not model predictions. Gray T: initial block estimate; green T: goal; blue: initial TCP."
            if observed else "Initial real RGB; subsequent simulated RGB. Up to 60s. Each curve: purple start to yellow end. Not real futures.")
    fig.text(.5, .025, note, ha="center", fontsize=9)
    fig.tight_layout(rect=(0, .08, 1, .94))
    fig.savefig(output / ("observed_paths.png" if observed else "predicted_paths.png"), dpi=180)
    plt.close(fig)


def plot_comparisons(output, ablation, full):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, scope in zip(axes, ("D_loop", "H_loop")):
        rows = [row for row in full if row["scope"] == scope and row["study"] == "public_client"]
        x = np.arange(len(rows))
        ax.bar(x - .18, [float(row["xy_max_mean_mm"]) for row in rows], .36, label="Maximum XY, 50 actions")
        ax.bar(x + .18, [float(row["selected_prefix_xy_mean_mm"]) for row in rows], .36, label="Selected execution prefix XY")
        ax.set_xticks(x, [row["condition"] for row in rows])
        ax.set(title=scope, ylabel="Planned displacement (mm)")
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output / "full_frame_comparison.png", dpi=180)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].bar(["D before", "D after", "F/H before", "F/H after"], [86, 0, 56, 0], color=["#d95f59", "#339c88"] * 2)
    axes[0].set(title="Offline replay top-press stops", ylabel="Candidate paths")
    conditions = ("RR", "SS", "RS", "SR")
    camera_baseline = read_csv(FOLLOW / "guard_baseline.csv")
    for case, label in (("161621_c100", "D repetition observation"), ("165628_c250", "Observation from H trial")):
        points = [next(row for row in camera_baseline if row["case"] == case and row["condition"] == condition) for condition in conditions]
        axes[1].plot(conditions, [float(row["baseline_forward_mm"]) for row in points], "o-", label=label)
    axes[1].set(title="D policy: fixed state/noise, camera inputs varied", ylabel="Mean simulated forward block displacement (mm)")
    axes[1].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(output / "guard_and_camera_comparison.png", dpi=180)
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
    plot_paths(args.output_dir, summaries)
    plot_paths(args.output_dir, summaries, observed=True)
    plot_comparisons(args.output_dir, ablation, full)
    print(f"Wrote numeric figures to {args.output_dir}")


if __name__ == "__main__":
    main()
