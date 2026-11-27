"""Serial fraction estimated two ways, for the Amdahl comparison in the report.

1. From the one-CPU profile (cProfile): the share of compute() time spent
   outside simulate_batch, the per-batch work that the parallel versions split
   among workers. A one-time import of numpy.random, triggered inside generate(),
   is reported separately: benchmark.py runs an untimed warm-up first, so this
   cost never appears in the timed scaling runs.
2. From measured speedups (strong scaling): the effective serial fraction
       e = (1/S - 1/n) / (1 - 1/n)
   which is the serial fraction that would make Amdahl's law fit speedup S
   with n workers exactly. It also absorbs overhead and contention, so it is
   not a direct measurement of a serial section.

Usage (from the repository root):
    python -m calculations.amdahl
"""

import argparse
import csv
import json
import pstats
from pathlib import Path


def find(stats, function, file_end):
    """Return the single pstats key for function defined in a file ending in file_end."""
    keys = [key for key in stats if key[2] == function and key[0].endswith(file_end)]
    if len(keys) != 1:
        raise ValueError(f"Expected one {function} in {file_end}, found {len(keys)}")
    return keys[0]


def profile_serial_fraction(pstats_path):
    # stats[key] = (primitive calls, total calls, own time, cumulative time, callers)
    stats = pstats.Stats(str(pstats_path)).stats
    compute = find(stats, "compute", "simulate.py")
    generate = find(stats, "generate", "simulate.py")
    batch = find(stats, "simulate_batch", "simulate.py")
    compute_seconds = stats[compute][3]
    batch_seconds = stats[batch][3]

    # Lazy loading of numpy submodules goes through numpy's module __getattr__.
    # Count only the calls made from generate() (where np.random is first used).
    import_seconds = 0.0
    for key, entry in stats.items():
        if key[2] == "__getattr__" and "numpy" in key[0] and key[0].endswith("__init__.py"):
            callers = entry[4]
            if generate in callers:
                import_seconds += callers[generate][3]

    outside_batches = compute_seconds - batch_seconds
    return {
        "profile": str(pstats_path),
        "compute_seconds": compute_seconds,
        "simulate_batch_seconds": batch_seconds,
        "outside_batches_seconds": outside_batches,
        "one_time_import_seconds": import_seconds,
        "serial_fraction_including_import": outside_batches / compute_seconds,
        "serial_fraction_excluding_import": (outside_batches - import_seconds) / compute_seconds,
        "note": "Profiler overhead and timer boundaries affect these values; "
                "NumPy's internal work is attributed to simulate_batch.",
    }


def amdahl_speedup(serial_fraction, workers):
    return 1.0 / (serial_fraction + (1.0 - serial_fraction) / workers)


def effective_serial_fraction(speedup, workers):
    return (1.0 / speedup - 1.0 / workers) / (1.0 - 1.0 / workers)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--profile", type=Path,
                        default=Path("results/profiling/job-38554/run_details/baseline.pstats"))
    parser.add_argument("--scaling", type=Path,
                        default=Path("results/strong_scaling/measurements/scaling_summary.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/amdahl"))
    args = parser.parse_args()

    profile = profile_serial_fraction(args.profile)
    s = profile["serial_fraction_excluding_import"]

    rows = []
    with args.scaling.open(newline="") as file:
        for row in csv.DictReader(file):
            workers = int(row["workers"])
            if row["version"] == "sequential" or workers < 2:
                continue  # e is undefined for one worker
            speedup = float(row["speedup_vs_sequential"])
            predicted = amdahl_speedup(s, workers)
            rows.append({
                "version": row["version"],
                "workers": workers,
                "median_seconds": float(row["median_seconds"]),
                "measured_speedup": speedup,
                "effective_serial_fraction": effective_serial_fraction(speedup, workers),
                "amdahl_speedup_from_profile": predicted,
                "measured_over_predicted": speedup / predicted,
            })
    rows.sort(key=lambda r: (r["version"], r["workers"]))

    args.output.mkdir(parents=True, exist_ok=True)
    profile["scaling_source"] = str(args.scaling)
    (args.output / "profile_serial_fraction.json").write_text(json.dumps(profile, indent=2) + "\n")
    with (args.output / "amdahl_estimates.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Profile serial fraction: {profile['serial_fraction_including_import']:.4%} "
          f"including the one-time import, {s:.4%} excluding it")
    print(f"{'version':10s} {'n':>3s} {'measured S':>11s} {'effective e':>12s} "
          f"{'Amdahl S':>9s} {'measured/Amdahl':>16s}")
    for r in rows:
        print(f"{r['version']:10s} {r['workers']:3d} {r['measured_speedup']:11.2f} "
              f"{r['effective_serial_fraction']:12.2%} {r['amdahl_speedup_from_profile']:9.2f} "
              f"{r['measured_over_predicted']:16.2f}")
    print(f"Saved {args.output}/amdahl_estimates.csv and profile_serial_fraction.json")


if __name__ == "__main__":
    main()
