"""Draw the memory-bandwidth figure from a saved bandwidth.csv (no measurement is run).

Left: total GB/s of all workers for the triad (median, bars show min-max of the
repetitions), with the ideal line (n times the one-worker median). If the total
stops growing, the workers are limited by the node's memory bandwidth.
Right: efficiency (total rate / (n x one-worker rate)) of the triad and of the
in-cache control, next to the strong-scaling efficiency of the simulation from
another job (--compare), so the worker counts where they drop can be compared.

Usage (from the repository root):
    python -m calculations.plot_bandwidth results/memory_bandwidth/job-XXXXX \
        --compare results/final_strong_scaling/job-43128
"""

import argparse
import csv
import json
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, INK_SECONDARY, GRID = "#1f1f1f", "#5f5f5f", "#e6e6e6"
STYLE = {"triad": ("#7B3FA0", "D", "Triad (memory)"),
         "cache": ("#8A8A8A", "v", "In-cache control"),
         "threads": ("#2878B5", "o", "Simulation, threads"),
         "processes": ("#D46A28", "s", "Simulation, processes")}


def find(directory, name, section):
    """A file in <directory>/<section>/ (after layout.py) or directly in <directory>."""
    path = directory / section / name
    return path if path.exists() else directory / name


def load(directory):
    with find(directory, "bandwidth.csv", "measurements").open(newline="") as file:
        rows = list(csv.DictReader(file))
    if not all(r["correct"] == "True" for r in rows):
        raise ValueError("Some runs computed a wrong triad result")
    rates = {}
    for r in rows:
        rates.setdefault((r["kernel"], int(r["workers"])), []).append(
            float(r["total_gb_per_s"]))
    metadata = json.loads(find(directory, "metadata.json", "run_details").read_text())
    return rates, metadata


def load_strong(directory):
    """Efficiency per method and worker count from a strong-scaling summary."""
    path = find(directory, "scaling_summary.csv", "measurements")
    efficiency = {}
    with path.open(newline="") as file:
        for r in csv.DictReader(file):
            if r["version"] in ("threads", "processes"):
                efficiency.setdefault(r["version"], {})[int(r["workers"])] = float(
                    r["efficiency_vs_sequential"])
    return efficiency


def style_axis(axis, workers):
    axis.set_xscale("log", base=2)
    axis.set_xticks(workers)
    axis.set_xticklabels([str(n) for n in workers])
    axis.set_xlabel("Workers running at the same time (one per physical core)", color=INK)
    axis.grid(True, color=GRID, linewidth=0.8)
    axis.set_axisbelow(True)
    for side in ("top", "right"):
        axis.spines[side].set_visible(False)
    axis.tick_params(colors=INK_SECONDARY)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--compare", type=Path,
                        help="strong-scaling job folder, e.g. results/final_strong_scaling/job-43128")
    args = parser.parse_args()
    rates, metadata = load(args.directory)
    kernels = [k for k in ("triad", "cache") if any(key[0] == k for key in rates)]
    workers = sorted({n for _, n in rates})

    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.4), layout="constrained")

    if "triad" in kernels:
        counts = [n for n in workers if ("triad", n) in rates]
        medians = [statistics.median(rates[("triad", n)]) for n in counts]
        low = [m - min(rates[("triad", n)]) for m, n in zip(medians, counts)]
        high = [max(rates[("triad", n)]) - m for m, n in zip(medians, counts)]
        colour, marker, label = STYLE["triad"]
        one = medians[0] if counts[0] == 1 else None
        if one is not None:
            left.plot(counts, [one * n for n in counts], color="0.55", linestyle="--",
                      linewidth=1.5, zorder=1, label="Ideal: n x one worker")
        left.errorbar(counts, medians, yerr=[low, high], fmt=marker + "-", color=colour,
                      capsize=4, linewidth=2, markersize=6, label=label, zorder=3)
        left.set_ylim(bottom=0, top=max(max(medians) * 1.35,
                                        (one or 0) * min(counts[-1], 4) * 1.1))
        left.set_ylabel("Total memory traffic (GB/s)", color=INK)
        left.set_title("Triad: total bandwidth of all workers", color=INK, loc="left",
                       fontsize=11)
        left.legend(frameon=False, fontsize=8, loc="upper left")
    style_axis(left, workers)

    right.axhline(1.0, color="0.55", linestyle="--", linewidth=1.5, zorder=1)
    right.annotate("Ideal", (workers[-1], 1.0), xytext=(0, 6), textcoords="offset points",
                   ha="right", color=INK_SECONDARY, fontsize=8)
    series = {}
    for kernel in kernels:
        counts = [n for n in workers if (kernel, n) in rates]
        if counts[0] != 1:
            continue
        one = statistics.median(rates[(kernel, 1)])
        series[kernel] = {n: statistics.median(rates[(kernel, n)]) / (n * one)
                          for n in counts}
    if args.compare:
        series.update(load_strong(args.compare))
    for name, points in series.items():
        colour, marker, label = STYLE[name]
        counts = [n for n in sorted(points) if n <= max(workers)]
        dashed = name in ("threads", "processes")
        right.plot(counts, [points[n] for n in counts], marker=marker, color=colour,
                   linestyle="--" if dashed else "-", linewidth=1.6 if dashed else 2,
                   markersize=6, label=label, zorder=3)
    right.set_ylim(0, 1.15)
    right.set_ylabel("Efficiency (1.0 = no loss)", color=INK)
    right.set_title("Where each one loses efficiency", color=INK, loc="left", fontsize=11)
    right.legend(frameon=False, fontsize=8, loc="lower left")
    style_axis(right, workers)

    job = metadata.get("slurm_job_id") or "local preview"
    triad = metadata["kernels"].get("triad", {})
    note = (f"Node {metadata['node']}, job {job}; {metadata['repeats']} repeats, bars show "
            f"min-max. Triad a = b + s*c on {triad.get('elements_per_array', 0):,} float64 "
            f"per array, {metadata['bytes_counted_per_element_and_iteration']} bytes counted "
            f"per element (x0.6 for STREAM).")
    if args.compare:
        note += f" Dashed: simulation strong-scaling efficiency from {args.compare.name}."
    fig.text(0.01, -0.02, note, fontsize=7.5, color=INK_SECONDARY, ha="left", va="top",
             wrap=True)
    figures = args.directory / "figures"
    figures.mkdir(exist_ok=True)
    for suffix in ("png", "pdf"):
        fig.savefig(figures / f"memory_bandwidth.{suffix}", dpi=200, bbox_inches="tight")
    print(f"Saved {figures / 'memory_bandwidth.png'} and .pdf")


if __name__ == "__main__":
    main()
