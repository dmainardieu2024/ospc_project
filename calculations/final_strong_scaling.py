"""Final one-allocation strong scaling; original simulation kernels unchanged."""

import argparse
import csv
import hashlib
import json
import os
import platform
import shutil
import random
import resource
import socket
import statistics
import subprocess
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from calculations.parallel import compute_parallel, result_digest
from calculations.parallel_shm import compute_shared
from calculations.simulate import Settings, compute


def cpu_seconds():
    own = resource.getrusage(resource.RUSAGE_SELF)
    children = resource.getrusage(resource.RUSAGE_CHILDREN)
    return own.ru_utime + own.ru_stime + children.ru_utime + children.ru_stime


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenarios", type=int, default=64_000_000)
    parser.add_argument("--batch-size", type=int, default=4096)
    parser.add_argument("--assets", type=int, default=50)
    parser.add_argument("--days", type=int, default=20)
    parser.add_argument("--seed", type=int, default=20261115)
    parser.add_argument("--thread-workers", type=int, nargs="+", default=[1, 2, 4, 8, 16, 32, 64])
    parser.add_argument("--process-workers", type=int, nargs="+", default=[8, 16, 32])
    parser.add_argument("--shared-workers", type=int, nargs="+", default=[8, 16, 32])
    parser.add_argument("--preflight", action="store_true", help="Validate inputs and shared-memory capacity without simulating")
    parser.add_argument("--expected-digest", help="Optional independently recorded full-size result digest")
    parser.add_argument("--methods", nargs="+", choices=["threads", "processes", "shared"],
                        default=["threads", "processes", "shared"])
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--local-preview", action="store_true")
    args = parser.parse_args()
    worker_grid = {"threads": sorted(set(args.thread_workers)),
                   "processes": sorted(set(args.process_workers)),
                   "shared": sorted(set(args.shared_workers))}
    args.methods = list(dict.fromkeys(args.methods))
    worker_grid = {method: worker_grid[method] for method in args.methods}
    configurations = [("sequential", 1)] + [
        (method, count) for method, counts in worker_grid.items() for count in counts]
    all_workers = sorted({count for counts in worker_grid.values() for count in counts})
    if min(args.scenarios, args.batch_size, args.assets, args.days, *all_workers) < 1:
        parser.error("All sizes and worker counts must be positive")
    if args.repeats < 5:
        parser.error("At least five repetitions are required")
    if args.output.exists() and any(args.output.iterdir()):
        parser.error("Output directory must be empty")
    if not args.local_preview and not args.preflight and not os.environ.get("SLURM_JOB_ID"):
        parser.error("Submit with Slurm; --local-preview is only for development")
    allowed = sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else []
    topology = subprocess.check_output(["lscpu", "-p=CPU,CORE,SOCKET"], text=True) if hasattr(os, "sched_getaffinity") else None
    physical_cores = set()
    for line in (topology or "").splitlines():
        if line and not line.startswith("#"):
            cpu, core, socket_id = map(int, line.split(","))
            if cpu in allowed:
                physical_cores.add((socket_id, core))
    if not args.local_preview and not args.preflight:
        if int(os.environ.get("SLURM_RESTART_COUNT", "0")):
            parser.error("Restarted allocations cannot be used for this final experiment")
        if len(allowed) < max(all_workers):
            parser.error("Workers exceed the allowed logical CPUs")
        if len(physical_cores) != 32 or len(allowed) != 64:
            parser.error("Final run requires exactly 64 allowed logical CPUs on 32 physical cores")
        if any(n > len(physical_cores) for m in ("processes", "shared") for n in worker_grid.get(m, [])):
            parser.error("Process/shared counts must fit the allocated physical cores")
    if "shared" in args.methods:
        if not Path("/dev/shm").is_dir():
            if not args.local_preview:
                parser.error("Linux /dev/shm is required for full-size shared-memory preflight")
        else:
            required = args.scenarios * 20
            free = shutil.disk_usage("/dev/shm").free
            if free < required * 1.1:
                parser.error(f"Shared memory needs {required:,} bytes plus 10% margin; only {free:,} free")
            print(f"Shared-memory capacity PASS: {free:,} bytes free; arrays need {required:,}", flush=True)
    for name in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
        if os.environ.get(name) != "1":
            parser.error(f"Set {name}=1 before starting Python")

    if args.preflight:
        print(json.dumps({"preflight": "PASS", "scenarios": args.scenarios,
                          "worker_grid": worker_grid, "timed_runs": len(configurations) * args.repeats,
                          "numpy_version": np.__version__, "python_version": platform.python_version(),
                          "note": "No simulations run; allocation is checked again inside the batch job."}, indent=2))
        return
    args.output.mkdir(parents=True, exist_ok=True)
    settings = Settings(assets=args.assets, days=args.days)
    metadata = {
        "context": "local_preview" if args.local_preview else "cluster_batch",
        "experiment": "final_single_allocation_strong_scaling", "model": "crisis",
        "status": "running", "title": "Final strong scaling: one allocation",
        "worker_grid": worker_grid,
        "expected_configurations": [list(c) for c in configurations],
        "source_commit": os.environ.get("OSPC_SOURCE_COMMIT"),
        "slurm_restart_count": int(os.environ.get("SLURM_RESTART_COUNT", "0")),
        "allocated_physical_core_count": len(physical_cores),
        "placement": "Unpinned workers; 64 threads use hardware threads. Pinning is a separate experiment.",
        "settings": asdict(settings), "scenarios": args.scenarios,
        "batch_size": args.batch_size, "seed": args.seed,
        "workers": all_workers, "methods": args.methods, "repeats": args.repeats,
        "node": socket.gethostname(), "slurm_job_id": os.environ.get("SLURM_JOB_ID"),
        "slurm_job_name": os.environ.get("SLURM_JOB_NAME"),
        "slurm_cpus_per_task": os.environ.get("SLURM_CPUS_PER_TASK"),
        "allowed_logical_cpus": allowed, "numpy_version": np.__version__,
        "python_version": platform.python_version(),
        "source_sha256": {
            name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in ["simulate.py", "parallel.py", "parallel_shm.py", "final_strong_scaling.py", "plot_final_scaling.py"]
        },
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "timing_boundary": "allocation + seeds + pool lifecycle + simulation + gathering; excludes validation, statistics and disk output",
        "input_loading_seconds": 0,
        "workload_output_writing_seconds": 0,
        "note": "Synthetic input is generated inside the timed computation. Only timings are saved here, not full scenario datasets. Five repeats reuse the same scenarios; they do not estimate statistical sampling uncertainty.",
    }
    try:
        metadata["cpu_topology_lscpu"] = subprocess.check_output(
            ["lscpu", "-p=CPU,CORE,SOCKET"], text=True)
    except (OSError, subprocess.CalledProcessError):
        metadata["cpu_topology_lscpu"] = None
    (args.output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")

    # One unreported sequential run supplies the full-workload correctness
    # reference and warms up this parent process. Worker starts remain timed.
    reference = compute(settings, args.scenarios, args.batch_size, args.seed, "crisis")
    expected_digest = result_digest(reference)
    del reference
    if args.expected_digest and expected_digest != args.expected_digest:
        raise RuntimeError("Reference differs from the independent baseline digest")
    metadata["reference_digest"] = expected_digest
    (args.output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    fields = ["version", "workers", "problem_size", "assets", "days", "batch_size",
              "seed", "repetition", "elapsed_seconds", "cpu_seconds",
              "validation_seconds", "correct", "result_digest", "node",
              "slurm_job_id", "date_utc", "load1_at_start", "load5_at_start",
              "load15_at_start", "load1_at_end"]
    sequential_times = []
    with (args.output / "timings.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for repetition in range(1, args.repeats + 1):
            order = configurations.copy()
            random.Random(args.seed + repetition).shuffle(order)
            for method, workers in order:
                load = os.getloadavg()
                date = datetime.now(timezone.utc).isoformat()
                before_cpu = cpu_seconds()
                if method == "sequential":
                    result = compute(settings, args.scenarios, args.batch_size, args.seed, "crisis")
                elif method == "shared":
                    result = compute_shared(settings, args.scenarios, args.batch_size,
                                            args.seed, "crisis", workers)
                else:
                    result = compute_parallel(settings, args.scenarios, args.batch_size,
                                              args.seed, "crisis", workers, method)
                used_cpu = cpu_seconds() - before_cpu
                elapsed = result[-1]
                validation_start = time.perf_counter()
                digest = result_digest(result)
                correct = digest == expected_digest
                validation_seconds = time.perf_counter() - validation_start
                del result
                writer.writerow(dict(zip(fields, [
                    method, workers, args.scenarios, args.assets, args.days, args.batch_size,
                    args.seed, repetition, elapsed, used_cpu, validation_seconds,
                    correct, digest, metadata["node"], metadata["slurm_job_id"], date,
                    load[0], load[1], load[2], os.getloadavg()[0]])))
                file.flush()
                print(f"repeat {repetition}: {method:10s} {workers:2d} workers, "
                      f"{elapsed:.3f}s, correct={correct}", flush=True)
                if not correct:
                    raise RuntimeError("Full-workload output differs from baseline; do not report speedup")
                if method == "sequential":
                    sequential_times.append(elapsed)
    metadata["sequential_median_seconds"] = statistics.median(sequential_times)
    metadata["sequential_median_at_least_10_minutes"] = statistics.median(sequential_times) >= 600
    metadata["status"] = "completed" if args.local_preview or metadata["sequential_median_at_least_10_minutes"] else "failed_qualification"
    metadata["completed_utc"] = datetime.now(timezone.utc).isoformat()
    (args.output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    if metadata["status"] != "completed":
        raise RuntimeError("Sequential median is below 600 seconds; final workload does not qualify")
    print(f"Saved repeated timings to {args.output}")


if __name__ == "__main__":
    main()


