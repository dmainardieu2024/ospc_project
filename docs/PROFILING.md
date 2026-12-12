# Profiling, workload characterization and the Amdahl estimate

Diego Alfaro — 27 November 2026. Jobs 38554 and 38560 on haskell. Section 5 updated on 12 December 2026 with the final strong-scaling run (job 43128).

## 1. Question

The brief asks us to profile the sequential baseline, find the bottleneck and the parts that cannot be parallelized, and estimate the parallelizable fraction so that it can be compared with our scaling measurements. The professor's feedback of 22 November lists profiling and the Amdahl estimate as a priority and asks why threads stop improving after 16 workers. Our final full-size strong scaling (job 43128) reached 9.68x with 16 threads but only 8.29x with 32 (the earlier resumed run showed the same pattern: 12.04x and 10.59x). This document asks two questions: what limits the one-CPU program (processor, I/O or memory), and could a serial section explain why the speedup stops growing? Profiling can rule that explanation in or out; it cannot by itself identify the cause of the slowdown.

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

Amdahl's law predicts the speedup with n workers from the serial fraction s: S(n) = 1 / (s + (1 − s)/n). For each measured speedup we also compute the effective serial fraction e = (1/S − 1/n) / (1 − 1/n), the value of s that would make Amdahl's law fit that point exactly. Speedups are against the sequential median of the final strong-scaling run (792.93 s; job 43128, one allocation on haskell). In that run threads used 2 to 64 workers, processes and shared memory 8, 16 and 32.

| Workers | Amdahl, s = 0.33% | Threads: measured | measured / predicted | effective e | Processes: measured | effective e | Shared memory: measured | effective e |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 1.99x | 1.99x | 1.00 | 0.65% | — | — | — | — |
| 4 | 3.96x | 3.93x | 0.99 | 0.56% | — | — | — | — |
| 8 | 7.82x | 7.14x | 0.91 | 1.72% | 4.56x | 10.78% | 6.93x | 2.22% |
| 16 | 15.25x | 9.68x | 0.63 | 4.36% | 6.09x | 10.85% | 10.61x | 3.38% |
| 32 | 29.06x | 8.29x | 0.29 | 9.23% | 9.06x | 8.17% | 12.63x | 4.95% |
| 64 | 53.09x | 5.58x | 0.11 | 16.61% | — | — | — | — |

**Up to 4 threads, Amdahl's law with the profiled serial fraction matches the measurements.** From 8 threads on, the measured speedup falls increasingly below the prediction, and the effective serial fraction rises from 0.56% at 4 threads to 4.36% at 16, 9.23% at 32 and 16.61% at 64. A fixed serial section would give a constant e; a rising e means the loss grows with the number of workers. The slowdown therefore comes from costs that Amdahl's law leaves out, not from a serial section of the program. The 64-thread point uses both hardware threads of the job's 32 physical cores. Processes have the largest e at 8 and 16 workers, consistent with their extra start-up and data-transfer costs; shared memory, which removes the result transfer, has the smallest e at 16 and 32 workers (see SHARED_MEMORY.md).

The first version of this section used the earlier resumed run (jobs 30691 and 31181; 810.94 s sequential, 12.04x at 16 threads and 10.59x at 32). Its estimates remain in `results/amdahl/` and lead to the same conclusion.

**What causes the loss.** Later experiments tested the candidate causes. Weak scaling timed pool start-up separately (at most 0.16 s) and pinning one worker per physical core made threads and processes 21–26% faster at 32 workers, but most of the loss remained (WEAK_SCALING.md). A direct memory test (MEMORY_BANDWIDTH.md, job 43891) found that 32 workers move only 3.4 times as much data as one, and that an in-cache control loses 22% at 32 workers because the cores run slower. Memory contention and lower clock speed are therefore consistent with most of the loss; this is supporting evidence, not proof.

## 6. Limitations

- The profile uses 1,048,576 months, not the full 64,000,000; per-month cost is similar (12.84 µs against 12.50 µs), but a one-time cost weighs 61 times more here than at full size.
- `cProfile` adds overhead and cannot see inside NumPy, so it cannot tell arithmetic from memory traffic.
- The profiled serial fraction describes the sequential program. The parallel versions add costs it does not contain: starting workers, sending tasks, collecting results.
- The effective serial fraction absorbs all of those costs; it is a summary of the measurements, not a measurement of a serial section.
- The memory interpretation in Section 3 is inferred from counts, not observed directly.
- Each profiling job ran once. The strong-scaling speedups are medians of five runs from one allocation (job 43128), with workers left unpinned.

## 7. Files and how to reproduce

| File | Content |
|---|---|
| `calculations/jobs/profile_baseline.slurm` | profiling job (cProfile and `/usr/bin/time -v`) |
| `calculations/jobs/strace_baseline.slurm` | system-call job (`strace -c -f`) |
| `calculations/amdahl.py` | both serial-fraction estimates from saved files |
| `results/profiling/job-38554/` | `top25.txt`, `baseline.pstats`, `profile_summary.json`, `resources.txt`, Slurm log |
| `results/characterization/job-38560/` | `strace_summary.txt`, summary JSON, Slurm log |
| `results/amdahl_final/job-43128/` | `amdahl_estimates.csv`, `profile_serial_fraction.json` for the final run (Section 5) |
| `results/amdahl/` | the same files for the earlier resumed run (historical) |

From the repository root on the cluster:

~~~bash
sbatch --nodelist=haskell calculations/jobs/profile_baseline.slurm   # about 20 s
sbatch --nodelist=haskell calculations/jobs/strace_baseline.slurm    # about 15 s
python -m calculations.amdahl --scaling results/final_strong_scaling/job-43128/measurements/scaling_summary.csv --output results/amdahl_final/job-43128
python -m calculations.amdahl   # historical table in results/amdahl (resumed run)
~~~

## AI acknowledgement

This part of the project was developed with the help of Claude (Anthropic), used as a step-by-step guide. Claude proposed the measurements, wrote the code for `calculations/amdahl.py` and `calculations/jobs/strace_baseline.slurm`, explained the profiler and `strace` outputs, and drafted this document from our results. Diego Alfaro ran every job from his own cluster account (pc09: jobs 38554 and 38560), verified the outputs, made all commits, and reviewed the text. All numbers were checked against the files in `results/profiling/`, `results/characterization/`, `results/amdahl/` and `results/amdahl_final/`.
