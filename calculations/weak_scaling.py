"""Weak scaling: the number of months grows in proportion to the number of workers.

Every worker always gets the same amount of work (--months-per-worker), so with
perfect scaling the run time would stay flat. Each timed run is split into three
phases, timed separately:

  pool_start  create the pool (and, for shared memory, the shared blocks) and wait
              until all n workers are running: one warm-up task per worker waits at
              a barrier, so it can only finish once n workers exist
  compute     simulate all batches on the already running workers and gather results
  shutdown    stop the pool (and, for shared memory, copy out, close and unlink)

The financial model, batches and seeds are the same as in simulate.py, parallel.py
and parallel_shm.py; this module only reuses their functions. Every timed result
is compared with an untimed sequential reference of the same size.

Usage (from the repository root, as a Slurm job):
    sbatch calculations/jobs/weak_scaling.slurm
"""

import argparse
import csv
import hashlib
import json
import multiprocessing
import os
import platform
import random
import socket
import statistics
import subprocess
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime, timezone
from multiprocessing import shared_memory
from pathlib import Path

import numpy as np

from calculations import parallel_shm
from calculations.parallel import batch_task, result_digest
from calculations.simulate import Settings, compute

MODEL = "crisis"


_barrier = None  # this worker's copy of the start-up barrier


def keep_barrier(barrier):
    """Pool initializer: runs once in each worker when it starts."""
    global _barrier
    _barrier = barrier


def attach_and_keep_barrier(barrier, block_names, scenarios):
    parallel_shm.attach(block_names, scenarios)
    keep_barrier(barrier)


def worker_id(_):
    """Warm-up task: returns only when n tasks are running at once, i.e. on n workers."""
    _barrier.wait(timeout=600)
    return os.getpid(), threading.get_ident()


def make_tasks(settings, scenarios, batch_size, seed):
    batches = (scenarios + batch_size - 1) // batch_size
    seeds = np.random.SeedSequence(seed).spawn(batches)
    return [(b * batch_size, min(batch_size, scenarios - b * batch_size), s, settings, MODEL)
            for b, s in enumerate(seeds)]


def start_pool(executor, workers):
    """Submit one task per worker and wait; the barrier forces n distinct workers."""
    ids = set(executor.map(worker_id, range(workers)))
    if len(ids) != workers:
        raise RuntimeError(f"Expected {workers} distinct workers, got {len(ids)}")


def run_pool(method, settings, scenarios, batch_size, seed, workers):
    """One timed run of threads or processes; returns (result, phase times)."""
    t0 = time.perf_counter()
    drawdowns = np.empty(scenarios)
    final_values = np.empty(scenarios)
    crisis_days = np.empty(scenarios, dtype=np.int32)
    examples = None
    tasks = make_tasks(settings, scenarios, batch_size, seed)
    if method == "threads":
        executor = ThreadPoolExecutor(max_workers=workers, initializer=keep_barrier,
                                      initargs=(threading.Barrier(workers),))
    else:
        context = multiprocessing.get_context("spawn")
        executor = ProcessPoolExecutor(max_workers=workers, mp_context=context,
                                       initializer=keep_barrier,
                                       initargs=(context.Barrier(workers),))
    start_pool(executor, workers)
    t1 = time.perf_counter()
    for start, batch_drawdowns, batch_values, batch_days, batch_examples in executor.map(
            batch_task, tasks, chunksize=1):
        stop = start + len(batch_drawdowns)
        drawdowns[start:stop] = batch_drawdowns
        final_values[start:stop] = batch_values
        crisis_days[start:stop] = batch_days
        if start == 0:
            examples = batch_examples
    t2 = time.perf_counter()
    executor.shutdown(wait=True)
    t3 = time.perf_counter()
    return (drawdowns, final_values, crisis_days, examples), (t1 - t0, t2 - t1, t3 - t2)


def run_shared(settings, scenarios, batch_size, seed, workers):
    """One timed run of the shared-memory pool; returns (result, phase times)."""
    t0 = time.perf_counter()
    blocks = []
    try:
        for _, dtype in parallel_shm.OUTPUTS:
            blocks.append(shared_memory.SharedMemory(
                create=True, size=scenarios * np.dtype(dtype).itemsize))
        tasks = make_tasks(settings, scenarios, batch_size, seed)
        context = multiprocessing.get_context("spawn")
        executor = ProcessPoolExecutor(
            max_workers=workers, mp_context=context, initializer=attach_and_keep_barrier,
            initargs=(context.Barrier(workers), [b.name for b in blocks], scenarios))
        start_pool(executor, workers)
        t1 = time.perf_counter()
        examples = None
        for batch_examples in executor.map(parallel_shm.shm_task, tasks, chunksize=1):
            if batch_examples is not None:
                examples = batch_examples
        t2 = time.perf_counter()
        executor.shutdown(wait=True)
        result = [np.ndarray((scenarios,), dtype=dtype, buffer=block.buf).copy()
                  for (_, dtype), block in zip(parallel_shm.OUTPUTS, blocks)]
    finally:
        for block in blocks:
            block.close()
            block.unlink()
    t3 = time.perf_counter()
    return (*result, examples), (t1 - t0, t2 - t1, t3 - t2)


def summarize(rows):
    groups = {}
    for r in rows:
        groups.setdefault((r["version"], r["workers"]), []).append(r)
    medians = {key: {phase: statistics.median(float(r[phase]) for r in group)
                     for phase in ["elapsed_seconds", "pool_start_seconds",
                                   "compute_seconds", "shutdown_seconds"]}
               for key, group in groups.items()}
    summary = []
    for (version, workers), m in sorted(medians.items()):
        group = groups[(version, workers)]
        one = medians.get((version, 1))
        elapsed = [float(r["elapsed_seconds"]) for r in group]
        summary.append({
            "version": version, "workers": workers,
            "problem_size": group[0]["problem_size"], "repeats": len(group),
            "median_elapsed_seconds": m["elapsed_seconds"],
            "min_elapsed_seconds": min(elapsed), "max_elapsed_seconds": max(elapsed),
            "median_pool_start_seconds": m["pool_start_seconds"],
            "median_compute_seconds": m["compute_seconds"],
            "median_shutdown_seconds": m["shutdown_seconds"],
            # Weak-scaling efficiency: same method's one-worker time / n-worker time.
            "weak_efficiency_elapsed": one["elapsed_seconds"] / m["elapsed_seconds"] if one else "",
            "weak_efficiency_compute": one["compute_seconds"] / m["compute_seconds"] if one else "",
        })
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--months-per-worker", type=int, default=524_288)
    parser.add_argument("--batch-size", type=int, default=4096)
    parser.add_argument("--workers", type=int, nargs="+", default=[1, 2, 4, 8, 16, 32])
    parser.add_argument("--methods", nargs="+", choices=["threads", "processes", "shared"],
                        default=["threads", "processes", "shared"])
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seed", type=int, default=20261115)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--local-preview", action="store_true")
    args = parser.parse_args()
    if min(args.months_per_worker, args.batch_size, *args.workers) < 1:
        parser.error("Sizes and worker counts must be positive")
    if args.months_per_worker % args.batch_size:
        parser.error("--months-per-worker must be a multiple of --batch-size, so that "
                     "every worker gets the same number of whole batches")
    if args.repeats < 5:
        parser.error("At least five repetitions are required")
    if args.output.exists() and any(args.output.iterdir()):
        parser.error("Output directory must be empty")
    if not args.local_preview and not os.environ.get("SLURM_JOB_ID"):
        parser.error("Submit with Slurm; --local-preview is only for development")
    allowed = sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else []
    if not args.local_preview and len(allowed) < 2 * max(args.workers):
        parser.error("Request 2 logical CPUs per worker (one physical core each)")
    for name in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
        if os.environ.get(name) != "1":
            parser.error(f"Set {name}=1 before starting Python")

    args.output.mkdir(parents=True, exist_ok=True)
    settings = Settings()
    workers = sorted(set(args.workers))
    sizes = {n: n * args.months_per_worker for n in workers}
    here = Path(__file__).parent
    metadata = {
        "experiment": "weak_scaling", "model": MODEL, "settings": asdict(settings),
        "context": "local_preview" if args.local_preview else "cluster_batch",
        "months_per_worker": args.months_per_worker, "batch_size": args.batch_size,
        "batches_per_worker": args.months_per_worker // args.batch_size,
        "problem_sizes": sizes, "methods": args.methods, "repeats": args.repeats,
        "seed": args.seed, "node": socket.gethostname(),
        "slurm_job_id": os.environ.get("SLURM_JOB_ID"),
        "slurm_cpus_per_task": os.environ.get("SLURM_CPUS_PER_TASK"),
        "allowed_logical_cpus": allowed, "numpy_version": np.__version__,
        "python_version": platform.python_version(),
        "source_sha256": {name: hashlib.sha256((here / name).read_bytes()).hexdigest()
                          for name in ["simulate.py", "parallel.py", "parallel_shm.py",
                                       "weak_scaling.py"]},
        "timing": "elapsed = pool_start + compute + shutdown; output arrays and tasks are "
                  "prepared inside pool_start; validation, statistics and disk output excluded",
        "started_utc": datetime.now(timezone.utc).isoformat(), "status": "running",
    }
    try:
        metadata["cpu_topology_lscpu"] = subprocess.check_output(
            ["lscpu", "-p=CPU,CORE,SOCKET"], text=True)
    except (OSError, subprocess.CalledProcessError):
        metadata["cpu_topology_lscpu"] = None
    (args.output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")

    # Untimed sequential reference for every problem size (also warms up the parent).
    references, reference_seconds = {}, {}
    for n in workers:
        start = time.perf_counter()
        references[n] = result_digest(compute(settings, sizes[n], args.batch_size,
                                              args.seed, MODEL))
        reference_seconds[n] = time.perf_counter() - start
        print(f"reference for {n:2d} workers: {sizes[n]:,} months, "
              f"{reference_seconds[n]:.2f} s", flush=True)
    metadata["sequential_reference_seconds"] = reference_seconds

    configurations = [("sequential", 1)] + [(m, n) for m in args.methods for n in workers]
    fields = ["version", "workers", "problem_size", "months_per_worker", "repetition",
              "elapsed_seconds", "pool_start_seconds", "compute_seconds",
              "shutdown_seconds", "correct", "result_digest", "node", "slurm_job_id",
              "date_utc", "load1_at_start", "load5_at_start", "load15_at_start",
              "load1_at_end"]
    rows = []
    with (args.output / "timings.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for repetition in range(1, args.repeats + 1):
            order = configurations.copy()
            random.Random(args.seed + repetition).shuffle(order)
            for method, n in order:
                load = os.getloadavg()
                date = datetime.now(timezone.utc).isoformat()
                if method == "sequential":
                    start = time.perf_counter()
                    result = compute(settings, sizes[n], args.batch_size, args.seed, MODEL)
                    phases = (0.0, time.perf_counter() - start, 0.0)
                elif method == "shared":
                    result, phases = run_shared(settings, sizes[n], args.batch_size,
                                                args.seed, n)
                else:
                    result, phases = run_pool(method, settings, sizes[n], args.batch_size,
                                              args.seed, n)
                digest = result_digest(result)
                correct = digest == references[n]
                del result
                row = dict(zip(fields, [
                    method, n, sizes[n], args.months_per_worker, repetition, sum(phases),
                    phases[0], phases[1], phases[2], correct, digest, metadata["node"],
                    metadata["slurm_job_id"], date, load[0], load[1], load[2],
                    os.getloadavg()[0]]))
                writer.writerow(row)
                file.flush()
                rows.append(row)
                print(f"repeat {repetition}: {method:10s} {n:2d} workers, "
                      f"{sizes[n]:>11,} months: start {phases[0]:6.2f}s, "
                      f"compute {phases[1]:7.2f}s, shutdown {phases[2]:5.2f}s, "
                      f"correct={correct}", flush=True)
                if not correct:
                    raise RuntimeError("Output differs from the sequential reference")

    summary = summarize(rows)
    with (args.output / "weak_scaling_summary.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    metadata["status"] = "completed"
    metadata["completed_utc"] = datetime.now(timezone.utc).isoformat()
    (args.output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(f"Saved timings.csv, weak_scaling_summary.csv and metadata.json in {args.output}")


if __name__ == "__main__":
    main()
