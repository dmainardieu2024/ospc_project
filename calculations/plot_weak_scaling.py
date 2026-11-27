"""Draw the weak-scaling figure from a saved timings.csv (no simulation is run).

Left: median run time per method (bars show min-max of the repetitions); with
perfect weak scaling every line would stay flat. Right: weak-scaling efficiency,
each method's one-worker median divided by its n-worker median (1.0 is ideal).

Usage (from the repository root):
    python -m calculations.plot_weak_scaling results/weak_scaling/job-38586
"""

import argparse
import csv
import json
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Same colours as plot_scaling.py, so a method looks the same in every figure.
# Markers and direct labels give a second cue besides colour.
STYLE = {"threads": ("#2878B5", "o"), "processes": ("#D46A28", "s"),
         "shared": ("#3A9A5B", "^")}
NAMES = {"threads": "Threads", "processes": "Processes", "shared": "Shared memory"}
INK, INK_SECONDARY, GRID = "#1f1f1f", "#5f5f5f", "#e6e6e6"


def load(directory):
    with (directory / "measurements" / "timings.csv").open(newline="") as file:
        rows = list(csv.DictReader(file))
    if not all(r["correct"] == "True" for r in rows):
        raise ValueError("Some runs did not match the sequential reference")
    times = {}
    for r in rows:
        times.setdefault((r["version"], int(r["workers"])), []).append(
            float(r["elapsed_seconds"]))
    metadata = json.loads((directory / "run_details" / "metadata.json").read_text())
    return times, metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    times, metadata = load(args.directory)

    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.4), layout="constrained")
    sequential = statistics.median(times[("sequential", 1)])
    left.axhline(sequential, color="0.55", linestyle="--", linewidth=1.5, zorder=1)
    last = max(n for _, n in times)
    left.annotate("Sequential, one worker's share", (last, sequential), xytext=(0, -13),
                  textcoords="offset points", ha="right", color=INK_SECONDARY, fontsize=8)
    right.axhline(1.0, color="0.55", linestyle="--", linewidth=1.5, zorder=1)
    right.annotate("Ideal", (last, 1.0), xytext=(0, 6), textcoords="offset points",
                   ha="right", color=INK_SECONDARY, fontsize=8)
    end_labels = []

    for method in [m for m in STYLE if (m, 1) in times]:
        color, marker = STYLE[method]
        workers = sorted(n for v, n in times if v == method)
        medians = [statistics.median(times[(method, n)]) for n in workers]
        low = [m - min(times[(method, n)]) for m, n in zip(medians, workers)]
        high = [max(times[(method, n)]) - m for m, n in zip(medians, workers)]
        left.errorbar(workers, medians, yerr=[low, high], color=color, marker=marker,
                      markersize=7, linewidth=2, capsize=3, label=NAMES[method], zorder=3)
        efficiency = [medians[0] / m for m in medians]
        right.plot(workers, efficiency, color=color, marker=marker, markersize=7,
                   linewidth=2, label=NAMES[method], zorder=3)
        end_labels.append([efficiency[-1], workers[-1], f"{NAMES[method]} {efficiency[-1]:.2f}"])

    # Direct labels at the right end, nudged apart so they never overlap.
    end_labels.sort()
    for i in range(1, len(end_labels)):
        end_labels[i][0] = max(end_labels[i][0], end_labels[i - 1][0] + 0.06)
    for y, x, text in end_labels:
        right.annotate(text, (x, y), xytext=(8, 0), textcoords="offset points",
                       va="center", color=INK, fontsize=9)

    for ax, title, ylabel in [
            (left, "Run time per method", "Run time, median of repetitions (s)"),
            (right, "Weak-scaling efficiency", "One-worker time / n-worker time")]:
        ax.set_xscale("log", base=2)
        ax.set_xticks(sorted({n for _, n in times}), [str(n) for n in sorted({n for _, n in times})])
        ax.set_xlabel("Workers (months grow with workers)", color=INK_SECONDARY)
        ax.set_ylabel(ylabel, color=INK_SECONDARY)
        ax.set_title(title, color=INK, fontsize=11, loc="left")
        ax.grid(True, color=GRID, zorder=0)
        ax.tick_params(colors=INK_SECONDARY, length=0)
        for side in ["top", "right"]:
            ax.spines[side].set_visible(False)
        for side in ["left", "bottom"]:
            ax.spines[side].set_color(INK_SECONDARY)
    left.set_ylim(bottom=0)
    right.set_ylim(0, 1.15)
    right.set_xlim(right=last * 3.2)
    left.legend(frameon=False, loc="upper left")

    months = metadata["months_per_worker"]
    fig.suptitle(f"Weak scaling: {months:,} simulated months per worker, "
                 f"up to {months * max(n for _, n in times):,} in total",
                 color=INK, fontsize=12, x=0.01, ha="left")
    repeats = len(times[("sequential", 1)])
    fig.text(0.01, -0.03,
             f"{repeats} repetitions per point; bars show min-max. Run time includes pool "
             f"start-up and shutdown. Node {metadata['node']}, job {metadata['slurm_job_id']}, "
             f"{len(metadata['allowed_logical_cpus'])} logical CPUs (2 per worker).",
             fontsize=8, color=INK_SECONDARY)
    figures = args.directory / "figures"
    figures.mkdir(exist_ok=True)
    for suffix in ["png", "pdf"]:
        fig.savefig(figures / f"weak_scaling.{suffix}", dpi=200, bbox_inches="tight")
    print(f"Saved weak_scaling.png and weak_scaling.pdf in {figures}")


if __name__ == "__main__":
    main()
