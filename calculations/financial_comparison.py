"""Full-size normal vs crisis comparison of monthly maximum drawdown (package D).

Reads the two saved summary JSON files, checks that both runs used the same
workload (scenarios, seed, batch size and model settings), and writes one CSV
row per model plus a labelled bar chart in percent. No simulation is run here.

Usage (from the repository root):
    python -m calculations.financial_comparison \
        --normal results/financial_comparison/job-38558/measurements/normal_summary.json
"""

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = {"normal": "#257de0", "crisis": "#f47230"}  # validated categorical pair
INK, INK_SECONDARY, GRID = "#1f1f1f", "#5f5f5f", "#e6e6e6"


def load(path, expected_model):
    summary = json.loads(Path(path).read_text())
    if summary["model"] != expected_model:
        raise ValueError(f"{path} is the {summary['model']} model, expected {expected_model}")
    return summary


def check_same_workload(normal, crisis):
    """The two runs may differ only in the model choice."""
    for field in ["scenarios", "seed", "batch_size", "settings"]:
        if normal[field] != crisis[field]:
            raise ValueError(f"Runs differ in {field}: {normal[field]} vs {crisis[field]}")
    if normal["numpy_version"] != crisis["numpy_version"]:
        print(f"Note: NumPy versions differ ({normal['numpy_version']} vs "
              f"{crisis['numpy_version']}); record this in the report.")


def row(summary, path):
    n = summary["scenarios"]
    above = summary["probability_drawdown_above_20_percent"]
    return {
        "model": summary["model"],
        "scenarios": n,
        "seed": summary["seed"],
        "drawdown_99th_percentile_pct": 100 * summary["drawdown_99th_percentile"],
        "mean_drawdown_worst_one_percent_pct": 100 * summary["mean_drawdown_worst_one_percent"],
        "worst_tail_sample_count": summary["worst_tail_sample_count"],
        "probability_drawdown_above_20_percent_pct": 100 * above,
        "months_above_20_percent": round(above * n),
        "fraction_months_with_crisis_days_pct": 100 * summary["fraction_months_with_crisis_days"],
        "node": summary["node"],
        "slurm_job_id": summary["slurm_job_id"],
        "numpy_version": summary["numpy_version"],
        "source": str(path),
    }


def plot(rows, output):
    metrics = [("drawdown_99th_percentile_pct", "99th-percentile drawdown"),
               ("mean_drawdown_worst_one_percent_pct", "Average of the worst 1%")]
    width = 0.36
    fig, ax = plt.subplots(figsize=(7.5, 4.6), layout="constrained")
    for i, r in enumerate(rows):
        positions = [m + (i - 0.5) * width for m in range(len(metrics))]
        values = [r[key] for key, _ in metrics]
        bars = ax.bar(positions, values, width, color=COLORS[r["model"]],
                      edgecolor="white", linewidth=2, label=f"{r['model'].capitalize()} model",
                      zorder=3)
        ax.bar_label(bars, labels=[f"{v:.2f}%" for v in values], padding=3,
                     color=INK, fontsize=10)
    ax.set_xticks(range(len(metrics)), [label for _, label in metrics], color=INK)
    ax.set_ylabel("Maximum drawdown within 20 trading days (%)", color=INK_SECONDARY)
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.set_axisbelow(True)
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(INK_SECONDARY)
    ax.tick_params(colors=INK_SECONDARY, length=0)
    ax.set_ylim(0, max(r["mean_drawdown_worst_one_percent_pct"] for r in rows) * 1.32)
    ax.legend(frameon=False, loc="upper left")
    n = rows[0]["scenarios"]
    ax.set_title(f"Tail drawdown risk, normal vs crisis model ({n:,} simulated months each)",
                 color=INK, fontsize=11, loc="left")
    fig.text(0.01, -0.02, "Synthetic assumptions; settings differ only in crisis switching. "
             f"Jobs {rows[0]['slurm_job_id']} and {rows[1]['slurm_job_id']} on "
             f"{rows[0]['node']}.", fontsize=8, color=INK_SECONDARY)
    for suffix in ["png", "pdf"]:
        fig.savefig(output / f"financial_comparison.{suffix}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--normal", type=Path, required=True)
    parser.add_argument("--crisis", type=Path,
                        default=Path("results/one_cpu_baseline/measurements/crisis_summary.json"))
    parser.add_argument("--output", type=Path, default=Path("results/financial_comparison"))
    args = parser.parse_args()

    normal, crisis = load(args.normal, "normal"), load(args.crisis, "crisis")
    check_same_workload(normal, crisis)
    rows = [row(normal, args.normal), row(crisis, args.crisis)]

    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "financial_comparison.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    plot(rows, args.output)

    for r in rows:
        print(f"{r['model']:7s} 99th pct {r['drawdown_99th_percentile_pct']:6.2f}%  "
              f"worst-1% mean {r['mean_drawdown_worst_one_percent_pct']:6.2f}%  "
              f">20%: {r['probability_drawdown_above_20_percent_pct']:.4f}% "
              f"({r['months_above_20_percent']:,} months)  "
              f"crisis days: {r['fraction_months_with_crisis_days_pct']:.2f}%")
    print(f"Saved financial_comparison.csv, .png and .pdf in {args.output}")


if __name__ == "__main__":
    main()
