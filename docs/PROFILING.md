# Profiling, workload characterization and the Amdahl estimate

Diego Alfaro — 27 November 2026. Jobs 38554 and 38560 on haskell.

## 1. Question

The brief asks us to profile the sequential baseline, find the bottleneck and the parts that cannot be parallelized, and estimate the parallelizable fraction so that it can be compared with our scaling measurements. The professor's feedback of 22 November lists profiling and the Amdahl estimate as a priority and asks why threads stop improving after 16 workers. Our full-size strong scaling reached 12.04x with 16 threads but only 10.59x with 32. This document asks two questions: what limits the one-CPU program (processor, I/O or memory), and could a serial section explain why the speedup stops growing? Profiling can rule that explanation in or out; it cannot by itself identify the cause of the slowdown.

## 2. How we measured

Both jobs run the unchanged sequential baseline (`calculations/simulate.py`) on the crisis model with 1,048,576 months, 50 assets, 20 days, batches of 4,096 (256 batches) and seed 20261115. This is a diagnostic size, 1/61 of the full 64,000,000-month workload, chosen so that the profiler's output stays small. Each job requested 2 logical CPUs on haskell, the node of all our scaling runs, and pinned Python to one of them with `taskset`. Numerical-library threads were fixed at 1.

| Job | Tool | What it records |
|---|---|---|
| 38554 | `cProfile` and `/usr/bin/time -v` | time per Python function; user/system time, CPU use, memory, page faults |
| 38560 | `strace -c -f` | number and time of system calls (requests to the operating system) |

`calculations/amdahl.py` then reads the saved profile and the full-size strong-scaling summary and computes both serial-fraction estimates.

## 3. What limits the workload

The program is limited by the processor, not by I/O:

- **System calls are negligible.** In job 38560 the program spent 0.029 s in 9,659 system calls against 13.47 s of computation (0.21%). Most calls load Python and NumPy at start-up (`openat`, `stat`, `read`); the program writes only 9 times.
- **Nearly all time is user computation.** In job 38554, `/usr/bin/time -v` reports 12.82 s user and 0.67 s system time. The full-size baseline (job 30375) shows the same split: 758.76 s user, 42.41 s system, 99% CPU, no swapping.
- **Memory size is not a limit.** Peak resident memory was 71 MB here and 1.77 GiB at full size, far below the requested memory.

Memory is nonetheless active. The run had 1,599,363 minor page faults, 1.53 per simulated month; the full-size baseline had 97,040,659, also 1.52 per month. Page faults therefore grow in proportion to the work. `strace` shows a matching pattern: 5,711 calls to `brk`, which grows or shrinks the program's heap, for 5,120 simulated batch-days (1.12 per batch-day; 1.07 in a 16-batch test). This is consistent with each simulated day allocating large temporary arrays, returning the memory to the operating system and requesting it again. System time (about 5% of CPU time) is much larger than the time inside system calls (0.2%), which fits kernel work on page faults, since page faults are not system calls. These are inferences from counts: neither tool shows the mechanism directly.

The CPU share in job 38554 was 85% rather than 99% because this short run spends part of its 16 seconds loading libraries from the shared filesystem (49 major page faults).

## 4. Where the time goes

`compute()` took 14.01 s under the profiler. Of this, `simulate_batch`, the per-batch simulation that the parallel versions divide among workers, accounts for 13.29 s (94.9%). NumPy's internal work is counted inside it, because NumPy runs in compiled code that `cProfile` does not break down.

The remaining 0.72 s (5.1%) first looked like a serial section. Checking the callers shows that 0.674 s of it is a single call from `generate()` to NumPy's module `__getattr__`: the first use of `numpy.random` loads that module. This is a one-time import, not work that grows with the problem. `benchmark.py` runs an untimed warm-up before every scaling experiment, so this cost never appears in our scaling timings. Without it, the work outside the batches is 0.046 s: **a profiled serial fraction of 0.33%**.

The profiler slows the program by about 4% (14.01 s against 13.47 s in job 38560). The baseline rate here, 12.84 µs per month, is close to the full-size baseline's 12.50 µs.

## 5. Amdahl: profile against measurements

Amdahl's law predicts the speedup with n workers from the serial fraction s: S(n) = 1 / (s + (1 − s)/n). For each measured speedup we also compute the effective serial fraction e = (1/S − 1/n) / (1 − 1/n), the value of s that would make Amdahl's law fit that point exactly. Speedups are against the full-size sequential median (810.94 s; jobs 30691 and 31181).

| Workers | Amdahl, s = 0.33% | Threads: measured | measured / predicted | effective e | Processes: measured | effective e |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 1.99x | 2.02x | 1.01 | −0.83% | 1.91x | 4.78% |
| 4 | 3.96x | 4.07x | 1.03 | −0.58% | 3.71x | 2.58% |
| 8 | 7.82x | 7.76x | 0.99 | 0.44% | 6.84x | 2.43% |
| 16 | 15.25x | 12.04x | 0.79 | 2.19% | 8.11x | 6.48% |
| 32 | 29.07x | 10.59x | 0.36 | 6.52% | 9.30x | 7.87% |

**Up to 8 threads, Amdahl's law with the profiled serial fraction matches the measurements.** Beyond 8 the measured speedup falls far below the prediction, and the effective serial fraction rises from 0.44% to 6.52%. A fixed serial section would give a constant e; a rising e means the loss grows with the number of workers. The slowdown therefore comes from costs that Amdahl's law leaves out, not from a serial section of the program. Negative values at 2 and 4 threads reflect speedups slightly above ideal; they are not physical serial fractions. Processes show a larger e at every count, consistent with their extra start-up and data-transfer costs, which are measured separately (see SHARED_MEMORY.md).

Candidate causes, not yet measured: more busy workers than physical cores (the job had 64 logical CPUs, i.e. 32 physical cores, and Linux may place two workers on one core); shared memory bandwidth and caches; the repeated page faults of Section 3, which in a threaded program all affect one shared address space; and the Python code between NumPy calls, which holds the Global Interpreter Lock. Weak scaling, with pool start-up timed separately, is the next experiment to separate them.

## 6. Limitations

- The profile uses 1,048,576 months, not the full 64,000,000; per-month cost is similar (12.84 µs against 12.50 µs), but a one-time cost weighs 61 times more here than at full size.
- `cProfile` adds overhead and cannot see inside NumPy, so it cannot tell arithmetic from memory traffic.
- The profiled serial fraction describes the sequential program. The parallel versions add costs it does not contain: starting workers, sending tasks, collecting results.
- The effective serial fraction absorbs all of those costs; it is a summary of the measurements, not a measurement of a serial section.
- The memory interpretation in Section 3 is inferred from counts, not observed directly.
- Each job ran once; the strong-scaling speedups are medians of five runs measured across two allocations after preemption (see PROJECT_LOG.md).

## 7. Files and how to reproduce

| File | Content |
|---|---|
| `calculations/jobs/profile_baseline.slurm` | profiling job (cProfile and `/usr/bin/time -v`) |
| `calculations/jobs/strace_baseline.slurm` | system-call job (`strace -c -f`) |
| `calculations/amdahl.py` | both serial-fraction estimates from saved files |
| `results/profiling/job-38554/` | `top25.txt`, `baseline.pstats`, `profile_summary.json`, `resources.txt`, Slurm log |
| `results/characterization/job-38560/` | `strace_summary.txt`, summary JSON, Slurm log |
| `results/amdahl/` | `amdahl_estimates.csv`, `profile_serial_fraction.json` |

From the repository root on the cluster:

~~~bash
sbatch --nodelist=haskell calculations/jobs/profile_baseline.slurm   # about 20 s
sbatch --nodelist=haskell calculations/jobs/strace_baseline.slurm    # about 15 s
python -m calculations.amdahl   # recomputes results/amdahl from the saved files
~~~

## AI acknowledgement

This part of the project was developed with the help of Claude (Anthropic), used as a step-by-step guide. Claude proposed the measurements, wrote the code for `calculations/amdahl.py` and `calculations/jobs/strace_baseline.slurm`, explained the profiler and `strace` outputs, and drafted this document from our results. Diego Alfaro ran every job from his own cluster account (pc09: jobs 38554 and 38560), verified the outputs, made all commits, and reviewed and adapted the text. All numbers were checked against the files in `results/profiling/`, `results/characterization/` and `results/amdahl/`.
