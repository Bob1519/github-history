"""Checkpoint 6 figures, drawn from the committed benchmark outputs (no network, no OpenAI).

    python tests/cp6_plots.py                     # bge-m3 results (after running cp6_benchmark.py)
    python tests/cp6_plots.py --embedder hashing  # bag-of-words baseline results

Reads  tests/test_output/cp6/rolling_results[_<embedder>].json
Writes tests/test_output/cp6/plots/{coverage_by_config,coverage_by_position,filter_kept}[_<embedder>].png
"""
import argparse
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from cp4_common import ROOT  # noqa: E402

OUT = ROOT / "tests" / "test_output" / "cp6"
# Categorical slots 1-4 of the reference palette, validated (CVD dE >= 11.8). Three are below 3:1
# contrast on white, so every bar carries a visible value label.
COLORS = {"single_v1": "#257de0", "single_v2": "#f47230", "rolling_v1": "#00b894", "rolling_v2": "#f2a600"}
LABELS = {"single_v1": "Single pass, filter v1 (old)", "single_v2": "Single pass, filter v2",
          "rolling_v1": "Rolling window, filter v1", "rolling_v2": "Rolling window, filter v2 (new)"}
TEXT, MUTED, GRID = "#191919", "#666666", "#e5e5e5"


def style(ax, ylabel):
    ax.set_ylabel(ylabel, color=MUTED)
    ax.tick_params(colors=MUTED, length=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def grouped(ax, groups, series, values, labels):
    """values[s][g] -> bar height, labels[s][g] -> text above the bar."""
    n = len(series)
    width = 0.8 / n
    for i, s in enumerate(series):
        xs = [g + (i - (n - 1) / 2) * width for g in range(len(groups))]
        bars = ax.bar(xs, values[s], width * 0.92, color=COLORS[s], label=LABELS[s], zorder=2)
        for b, lab in zip(bars, labels[s]):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, lab, ha="center", va="bottom",
                    fontsize=8, color=TEXT)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels(groups, color=TEXT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--embedder", default="bge-m3")
    args = ap.parse_args()
    suffix = "" if args.embedder in ("bge-m3", "bge-m3-512") else f"_{args.embedder}"
    data = json.load(open(OUT / f"rolling_results{suffix}.json"))
    out = OUT / "plots"
    out.mkdir(parents=True, exist_ok=True)
    configs = list(COLORS)
    repos = list(data)
    names = [f"{r}\n({data[r]['range_commits']} commits)" for r in repos]
    sub = f"embedder: {data[repos[0]]['embedder']}"

    # 1. share of changelog milestones whose commit reaches the LLM
    fig, ax = plt.subplots(figsize=(10, 4.8))
    vals = {c: [100 * data[r]["configs"][c]["milestones_covered"] / data[r]["configs"][c]["milestones_total"]
                for r in repos] for c in configs}
    labs = {c: [f"{data[r]['configs'][c]['milestones_covered']}/{data[r]['configs'][c]['milestones_total']}"
                for r in repos] for c in configs}
    grouped(ax, names, configs, vals, labs)
    style(ax, "Milestones in LLM context (%)")
    ax.set_ylim(0, 112)
    ax.set_title(f"Changelog milestones whose commit reaches the LLM ({sub})", loc="left", color=TEXT, fontsize=11)
    ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=8.5, labelcolor=TEXT)
    fig.tight_layout()
    fig.savefig(out / f"coverage_by_config{suffix}.png", dpi=150, bbox_inches="tight")

    # 2. where in the range the milestones are found (largest range only)
    big = max(repos, key=lambda r: data[r]["range_commits"])
    thirds = [("Oldest third", 0, 1 / 3), ("Middle third", 1 / 3, 2 / 3), ("Newest third", 2 / 3, 1.01)]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    vals, labs = {}, {}
    for c in configs:
        ms = data[big]["configs"][c]["by_milestone"]
        vals[c], labs[c] = [], []
        for _, lo, hi in thirds:
            part = [m for m in ms if m["position"] is not None and lo <= m["position"] < hi]
            hit = sum(m["covered"] for m in part)
            vals[c].append(100 * hit / len(part) if part else 0)
            labs[c].append(f"{hit}/{len(part)}")
    grouped(ax, [t[0] for t in thirds], configs, vals, labs)
    style(ax, "Milestones in LLM context (%)")
    ax.set_ylim(0, 112)
    ax.set_title(f"{big} {data[big]['range']}: coverage by position in the range ({sub})",
                 loc="left", color=TEXT, fontsize=11)
    ax.legend(frameon=False, ncol=2, loc="upper left", fontsize=8.5, labelcolor=TEXT)
    fig.tight_layout()
    fig.savefig(out / f"coverage_by_position{suffix}.png", dpi=150)

    # 3. commits kept by the noise filter, v1 vs v2 (single pass)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    vals = {c: [100 * data[r]["configs"][c]["kept_commits"] / data[r]["range_commits"] for r in repos]
            for c in ("single_v1", "single_v2")}
    labs = {c: [str(data[r]["configs"][c]["kept_commits"]) for r in repos] for c in ("single_v1", "single_v2")}
    grouped(ax, names, ["single_v1", "single_v2"], vals, labs)
    style(ax, "Commits kept (% of range)")
    ax.set_ylim(0, 112)
    ax.set_title("Commits left after the noise filter (labels: commits kept)", loc="left", color=TEXT, fontsize=11)
    h, _ = ax.get_legend_handles_labels()
    ax.legend(h, ["Filter v1 (CP4 rules)", "Filter v2 (+ docs-only, dependency-pin-only)"], frameon=False,
              loc="upper right", fontsize=8.5, labelcolor=TEXT)
    fig.tight_layout()
    fig.savefig(out / f"filter_kept{suffix}.png", dpi=150)
    print("wrote", sorted(p.name for p in out.glob(f"*{suffix}.png")))


if __name__ == "__main__":
    main()
