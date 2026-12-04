"""Plot the complete final experiment, checking configuration and allocation identity."""

import argparse
import csv
import json
import math
import statistics
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", help="Directory containing timings.csv and metadata.json")
    args = parser.parse_args()
    from pathlib import Path
    directory = Path(args.directory)
    details = directory / "run_details" if (directory / "run_details/metadata.json").exists() else directory
    measurements = directory / "measurements" if (directory / "measurements/timings.csv").exists() else directory
    figures = directory / "figures"
    figures.mkdir(exist_ok=True)
    metadata = json.loads((details / "metadata.json").read_text())
    if metadata.get("status") != "completed":
        raise ValueError("Benchmark did not complete; do not plot partial data as a complete experiment")
    with (measurements / "timings.csv").open() as file:
        rows = list(csv.DictReader(file))
    groups = defaultdict(list)
    for row in rows:
        if row["correct"] != "True":
            raise ValueError("Incorrect results cannot be used for performance plots")
        groups[(row["version"], int(row["workers"]))].append(float(row["elapsed_seconds"]))
    expected = {tuple(c) for c in metadata["expected_configurations"]}
    identities = [(r["version"], int(r["workers"]), int(r["repetition"])) for r in rows]
    if len(set(identities)) != len(identities):
        raise ValueError("Duplicate configuration/repetition")
    if any(not math.isfinite(float(r["elapsed_seconds"])) or float(r["elapsed_seconds"]) <= 0 for r in rows):
        raise ValueError("Timings must be finite and positive")
    if any(int(r["problem_size"]) != metadata["scenarios"] or
           r["node"] != metadata["node"] or
           r["slurm_job_id"] != str(metadata["slurm_job_id"] or "") or
           r["result_digest"] != metadata["reference_digest"] for r in rows):
        raise ValueError("Measurements must have one workload, node, job and result digest")
    if any(set(int(r["repetition"]) for r in rows if (r["version"], int(r["workers"])) == c)
           != set(range(1, metadata["repeats"] + 1)) for c in expected):
        raise ValueError("Missing or unexpected repetition numbers")
    if metadata.get("slurm_restart_count") or metadata.get("resume_attempts"):
        raise ValueError("Final experiment must not combine restarted allocations")
    if set(groups) != expected:
        raise ValueError("Missing or unexpected configurations")
    if any(len(times) != metadata["repeats"] or len(times) < 5 for times in groups.values()):
        raise ValueError("Every configuration must have the expected number of repeats (>=5)")
    baseline = statistics.median(groups[("sequential", 1)])
    summary = []
    for (method, workers), times in sorted(groups.items()):
        median = statistics.median(times)
        summary.append({"version": method, "workers": workers, "repeats": len(times),
                        "median_seconds": median, "min_seconds": min(times),
                        "max_seconds": max(times), "speedup_vs_sequential": baseline / median,
                        "efficiency_vs_sequential": baseline / median / workers})
    with (measurements / "scaling_summary.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.7))
    colors = {"threads": "#2878B5", "processes": "#D46A28", "shared": "#3A9A5B"}
    for method in dict.fromkeys(metadata["methods"]):
        selected = sorted((row for row in summary if row["version"] == method),
                          key=lambda row: row["workers"])
        x = [row["workers"] for row in selected]
        y = [row["median_seconds"] for row in selected]
        error = [[row["median_seconds"] - row["min_seconds"] for row in selected],
                 [row["max_seconds"] - row["median_seconds"] for row in selected]]
        axes[0].errorbar(x, y, yerr=error, fmt="o-", capsize=4,
                         color=colors[method], label=method.title())
        axes[1].plot(x, [row["speedup_vs_sequential"] for row in selected],
                     "o-", color=colors[method], label=method.title())
    workers = sorted(set(metadata["workers"]))
    axes[0].plot(workers, [baseline / n for n in workers], "--", color="0.5", label="Ideal")
    axes[0].axhline(baseline, color="0.3", linestyle=":", label="Sequential median")
    axes[1].plot(workers, workers, "--", color="0.5", label="Ideal")
    axes[0].set_ylabel("Computation time (seconds)")
    axes[1].set_ylabel("Speedup vs sequential median")
    for axis in axes:
        axis.set_xscale("log", base=2)
        axis.set_xticks(workers, [str(n) for n in workers])
        axis.set_xlabel("Workers")
        axis.grid(alpha=0.2)
        axis.legend(fontsize=8)
    label = "LOCAL DEVELOPMENT TEST" if metadata["context"] == "local_preview" else metadata["title"]
    fig.suptitle(f"{label}\n{metadata['scenarios']:,} months · {metadata['settings']['assets']} stocks · {metadata['settings']['days']} days")
    note = (f"{metadata['repeats']} repeats; runtime bars show min–max. Pool startup and gathering included. "
            f"Node: {metadata['node']}; job: {metadata['slurm_job_id']}.")
    note += "\nUnpinned workers; 64 threads use hardware threads on 32 physical cores."
    if metadata.get("resume_attempts"):
        jobs = list(dict.fromkeys([str(metadata['slurm_job_id'])] +
                    [str(attempt['job_id']) for attempt in metadata['resume_attempts']]))
        note = (f"{metadata['repeats']} repeats; runtime bars show min–max. Pool startup and gathering included. "
                f"Node: {metadata['node']}; jobs: {', '.join(jobs)}."
                "\nResumed after preemption; measurements span allocations.")
    if not metadata["sequential_median_at_least_10_minutes"]:
        note += "\nPreliminary size: the final 10-minute sequential-workload requirement is not met."
    fig.text(0.5, 0.015, note, ha="center", fontsize=8)
    fig.tight_layout(rect=(0, 0.105, 1, 0.90))
    fig.savefig(figures / "strong_scaling.png", dpi=180)
    fig.savefig(figures / "strong_scaling.pdf")
    plt.close(fig)
    print(f"Saved strong_scaling.png, strong_scaling.pdf, and scaling_summary.csv in {directory}")


if __name__ == "__main__":
    main()


