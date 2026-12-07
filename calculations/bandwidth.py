"""Memory bandwidth: does the node's memory stop the workers?

The professor's suggested test for the remaining weak- and strong-scaling loss
(feedback of 7 December). n pinned worker processes run the same NumPy kernel at
the same time, one per physical core, and we add up the bytes per second of all
of them. Two kernels:

  triad  a = b + s * c on arrays much bigger than the caches (default 20 million
         float64 per array, 160 MB each). Every iteration streams the arrays from
         memory, so the total GB/s of all workers is limited by the memory system.
         If the total stops growing at about the worker count where our scaling
         efficiency drops, memory bandwidth explains that loss.
  cache  the same kernel on small arrays that stay in each core's own cache
         (default 4,096 float64 per array, 96 KB in total). It hardly touches
         memory. If it also loses efficiency at 32 workers, part of the loss is
         clock speed (a CPU runs slower when many of its cores are busy).

How a run works: the parent starts n processes; each one pins itself to its own
physical core, allocates and fills its arrays there (so the memory is placed
next to that core), runs one untimed warm-up iteration and waits at a barrier.
After the barrier all n workers run the timed loop at the same time. The total
rate is all the bytes moved divided by the time from the first start to the
last finish, so it only counts time when the workers really overlap.

Bytes counted per element and iteration: NumPy computes the triad in two passes
without temporaries, np.multiply(c, s, out=a) then np.add(a, b, out=a): read c
and write a (16 bytes), then read a and b and write a (24 bytes), 40 bytes in
total. The STREAM benchmark counts 24 bytes (read b and c, write a); multiply
our GB/s by 0.6 to compare with STREAM figures. The shape of the curve, which is
what the test is about, does not depend on this choice.

Every iteration is checked: after the loop all elements must equal b + s * c.

Usage (from the repository root, as a Slurm job):
    sbatch calculations/jobs/bandwidth.slurm
"""

import argparse
import csv
import json
import multiprocessing as mp
import os
import platform
import random
import socket
import statistics
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from calculations.weak_scaling import one_cpu_per_core

SCALE = 3.0
B_VALUE, C_VALUE = 1.0, 2.0
EXPECTED = B_VALUE + SCALE * C_VALUE
BYTES_PER_ELEMENT = 40  # two NumPy passes, see the module docstring
STREAM_FACTOR = 24 / 40


def socket_of(cpu):
    """Processor (socket) number of a logical CPU, from Linux sysfs; None elsewhere."""
    path = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology/physical_package_id")
    return int(path.read_text()) if path.exists() else None


def worker(cpu, elements, iterations, barrier, results):
    """Pin, allocate, warm up, wait for the others, run the timed loop, report."""
    if cpu is not None:
        os.sched_setaffinity(0, {cpu})
    # Filling the arrays after pinning places their memory next to this core.
    b = np.full(elements, B_VALUE)
    c = np.full(elements, C_VALUE)
    a = np.empty(elements)
    np.multiply(c, SCALE, out=a)
    np.add(a, b, out=a)  # warm-up iteration, untimed
    barrier.wait()
    start = time.monotonic()  # CLOCK_MONOTONIC: comparable between processes
    for _ in range(iterations):
        np.multiply(c, SCALE, out=a)
        np.add(a, b, out=a)
    end = time.monotonic()
    correct = bool(np.all(a == EXPECTED))
    allowed = sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else []
    results.put((cpu, start, end, correct, allowed))


def run(n, cpus, elements, iterations):
    """Run n workers at the same time; return their (cpu, start, end, ok, allowed)."""
    context = mp.get_context("fork")
    barrier = context.Barrier(n)
    results = context.Queue()
    processes = [context.Process(target=worker,
                                 args=(cpus[i] if cpus else None, elements, iterations,
                                       barrier, results))
                 for i in range(n)]
    for p in processes:
        p.start()
    reports = [results.get(timeout=600) for _ in processes]
    for p in processes:
        p.join()
        if p.exitcode != 0:
            raise RuntimeError(f"A worker failed (exit code {p.exitcode})")
    return reports


def summarize(rows):
    """Median, min and max per kernel and worker count, plus efficiency vs 1 worker."""
    groups = {}
    for r in rows:
        groups.setdefault((r["kernel"], r["workers"]), []).append(r)
    one = {k: statistics.median(x["total_gb_per_s"] for x in g)
           for (k, n), g in groups.items() if n == 1}
    summary = []
    for (kernel, n), group in sorted(groups.items()):
        totals = [x["total_gb_per_s"] for x in group]
        median = statistics.median(totals)
        summary.append({
            "kernel": kernel, "workers": n, "repeats": len(group),
            "median_total_gb_per_s": median, "min_total_gb_per_s": min(totals),
            "max_total_gb_per_s": max(totals),
            "median_gb_per_s_per_worker": median / n,
            "efficiency_vs_one_worker": median / (n * one[kernel]) if kernel in one else "",
            "median_stream_equivalent_gb_per_s": median * STREAM_FACTOR,
        })
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workers", type=int, nargs="+", default=[1, 2, 4, 8, 16, 32])
    parser.add_argument("--kernels", nargs="+", choices=["triad", "cache"],
                        default=["triad", "cache"])
    parser.add_argument("--triad-elements", type=int, default=20_000_000,
                        help="float64 per array for the triad (default 20 million)")
    parser.add_argument("--triad-iterations", type=int, default=20)
    parser.add_argument("--cache-elements", type=int, default=4_096,
                        help="float64 per array for the in-cache control")
    parser.add_argument("--cache-iterations", type=int, default=100_000)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seed", type=int, default=20261207)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--local-preview", action="store_true")
    args = parser.parse_args()

    workers = sorted(set(args.workers))
    if min(workers + [args.triad_elements, args.triad_iterations, args.cache_elements,
                      args.cache_iterations]) < 1:
        parser.error("Sizes, iterations and worker counts must be positive")
    if args.repeats < 5:
        parser.error("At least five repetitions are required")
    if args.output.exists() and any(args.output.iterdir()):
        parser.error("Output directory must be empty")
    if not args.local_preview and not os.environ.get("SLURM_JOB_ID"):
        parser.error("Submit with Slurm; --local-preview is only for development")
    for name in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
        if os.environ.get(name) != "1":
            parser.error(f"Set {name}=1 before starting Python")
    if not hasattr(os, "sched_setaffinity"):
        parser.error("Pinning needs Linux (sched_setaffinity)")
    allowed = sorted(os.sched_getaffinity(0))
    pin_cpus = one_cpu_per_core(allowed)
    if len(pin_cpus) < max(workers):
        if not args.local_preview or len(allowed) < 1:
            parser.error(f"{max(workers)} workers need as many physical cores; "
                         f"this job has {len(pin_cpus)}")
        # Preview only: too few cores, so workers share them (results not meaningful).
        pin_cpus = [allowed[i % len(allowed)] for i in range(max(workers))]

    sizes = {"triad": (args.triad_elements, args.triad_iterations),
             "cache": (args.cache_elements, args.cache_iterations)}
    args.output.mkdir(parents=True, exist_ok=True)
    metadata = {
        "experiment": "memory_bandwidth",
        "context": "local_preview" if args.local_preview else "cluster_batch",
        "kernels": {k: {"elements_per_array": sizes[k][0], "iterations": sizes[k][1],
                        "bytes_per_worker_array_set": 3 * 8 * sizes[k][0]}
                    for k in args.kernels},
        "bytes_counted_per_element_and_iteration": BYTES_PER_ELEMENT,
        "stream_equivalent_factor": STREAM_FACTOR,
        "workers": workers, "repeats": args.repeats, "seed": args.seed,
        "pin_cpus": pin_cpus[:max(workers)],
        "pin_cpu_sockets": [socket_of(c) for c in pin_cpus[:max(workers)]],
        "node": socket.gethostname(), "slurm_job_id": os.environ.get("SLURM_JOB_ID"),
        "slurm_cpus_per_task": os.environ.get("SLURM_CPUS_PER_TASK"),
        "allowed_logical_cpus": allowed, "numpy_version": np.__version__,
        "python_version": platform.python_version(),
        "timing": "total rate = all bytes / (last worker end - first worker start), "
                  "measured with CLOCK_MONOTONIC after a shared barrier; allocation, "
                  "first touch and one warm-up iteration excluded",
        "started_utc": datetime.now(timezone.utc).isoformat(), "status": "running",
    }
    try:
        metadata["cpu_topology_lscpu"] = subprocess.check_output(
            ["lscpu", "-p=CPU,CORE,SOCKET"], text=True)
    except (OSError, subprocess.CalledProcessError):
        metadata["cpu_topology_lscpu"] = None
    (args.output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")

    fields = ["kernel", "workers", "repetition", "elements_per_array", "iterations",
              "total_gb_per_s", "window_seconds", "min_worker_gb_per_s",
              "max_worker_gb_per_s", "start_spread_seconds", "correct", "node",
              "slurm_job_id", "date_utc", "load1_at_start", "load5_at_start",
              "load15_at_start", "load1_at_end", "worker_cpus", "worker_sockets"]
    configurations = [(k, n) for k in args.kernels for n in workers]
    rows = []
    with (args.output / "bandwidth.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for repetition in range(1, args.repeats + 1):
            order = configurations.copy()
            random.Random(args.seed + repetition).shuffle(order)
            for kernel, n in order:
                elements, iterations = sizes[kernel]
                load = os.getloadavg()
                date = datetime.now(timezone.utc).isoformat()
                reports = run(n, pin_cpus, elements, iterations)
                if args.local_preview is False and any(
                        allowed_cpus != [cpu] for cpu, _, _, _, allowed_cpus in reports):
                    raise RuntimeError("A worker was not pinned to exactly one CPU")
                starts = [r[1] for r in reports]
                ends = [r[2] for r in reports]
                bytes_per_worker = BYTES_PER_ELEMENT * elements * iterations
                window = max(ends) - min(starts)
                per_worker = [bytes_per_worker / (e - s) / 1e9 for _, s, e, _, _ in reports]
                correct = all(r[3] for r in reports)
                cpus = sorted(r[0] for r in reports)
                row = {
                    "kernel": kernel, "workers": n, "repetition": repetition,
                    "elements_per_array": elements, "iterations": iterations,
                    "total_gb_per_s": n * bytes_per_worker / window / 1e9,
                    "window_seconds": window,
                    "min_worker_gb_per_s": min(per_worker),
                    "max_worker_gb_per_s": max(per_worker),
                    "start_spread_seconds": max(starts) - min(starts),
                    "correct": correct, "node": metadata["node"],
                    "slurm_job_id": metadata["slurm_job_id"], "date_utc": date,
                    "load1_at_start": load[0], "load5_at_start": load[1],
                    "load15_at_start": load[2], "load1_at_end": os.getloadavg()[0],
                    "worker_cpus": " ".join(map(str, cpus)),
                    "worker_sockets": " ".join(str(socket_of(c)) for c in cpus),
                }
                writer.writerow(row)
                file.flush()
                rows.append(row)
                print(f"repeat {repetition}: {kernel:5s} {n:2d} workers: "
                      f"{row['total_gb_per_s']:8.1f} GB/s in total, "
                      f"{row['total_gb_per_s'] / n:6.1f} per worker, "
                      f"window {window:6.2f} s, correct={correct}", flush=True)
                if not correct:
                    raise RuntimeError("A worker computed a wrong triad result")

    summary = summarize(rows)
    with (args.output / "bandwidth_summary.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    metadata["status"] = "completed"
    metadata["completed_utc"] = datetime.now(timezone.utc).isoformat()
    (args.output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(f"Saved bandwidth.csv, bandwidth_summary.csv and metadata.json in {args.output}")


if __name__ == "__main__":
    main()
    