# Final strong scaling in one allocation

This is Diego Mainardi's final strong-scaling contribution. It does not change the simulation, existing benchmark, existing plotter or historical measurements.

## Completed final result — job 43128

**Status:** completed on haskell on 6 December 2026, in one allocation (4:45:07; exit 0:0; restart count 0). All 70 measurements were correct. The sequential median was 792.93 seconds, meeting the 600-second criterion. This is the main final strong-scaling result; submission instructions below are retained for reproduction, not a request for another run.

Evidence: [results/final_strong_scaling/job-43128](../results/final_strong_scaling/job-43128/). The [complete summary](../results/final_strong_scaling/job-43128/measurements/scaling_summary.csv) contains all 14 configurations. The fastest tested configuration was shared memory with 32 workers, median 62.78 seconds and 12.63x speedup.

| Method | Workers | Median seconds | Min–max seconds | Speedup | Efficiency |
|---|---:|---:|---:|---:|---:|
| Sequential | 1 | 792.93 | 791.34–855.14 | 1.00x | 100.0% |
| Threads | 8 | 111.04 | 102.81–117.51 | 7.14x | 89.3% |
| Threads | 16 | 81.94 | 65.65–98.00 | 9.68x | 60.5% |
| Threads | 32 | 95.68 | 75.81–103.16 | 8.29x | 25.9% |
| Threads | 64 | 142.01 | 104.98–164.70 | 5.58x | 8.7% |
| Processes | 16 | 130.21 | 87.75–145.47 | 6.09x | 38.1% |
| Processes | 32 | 87.56 | 83.27–102.45 | 9.06x | 28.3% |
| Shared memory | 16 | 74.70 | 65.05–100.26 | 10.61x | 66.3% |
| Shared memory | 32 | 62.78 | 60.31–77.58 | 12.63x | 39.5% |

The configuration medians describe this allocation. Every repetition and its node-load observations are preserved; run-to-run spread is substantial in some groups and is not removed. Differences from earlier jobs cannot by themselves identify a hardware or operating-system cause. The separate pinning and memory investigations address those questions.

To redraw only this completed result:

```bash
python -m calculations.plot_final_scaling results/final_strong_scaling/job-43128
```

**Integration update (11 December):** Leo's report-generation recipe now includes this run and uses it for the main Amdahl comparison. Final estimates are saved in [results/amdahl_final/job-43128](../results/amdahl_final/job-43128/); the old Amdahl table remains historical. Updated user checks and matching the final report's exact asset selection are still required; see [REPORT_REGENERATION.md](REPORT_REGENERATION.md). Five recorded source-file hashes match the files at main commit 8011d3f; source metadata is retained as recorded before the later Git rebase.

## Reproducibility check on fortran — job 42887

The separate [fortran run, job 42887](../results/final_strong_scaling/job-42887/), completed on 5 December 2026 in one allocation (4:14:14; exit 0:0; restart count 0). Its 70 measurements are retained alongside the main haskell run, job 43128. They are **not pooled**, and job 43128 remains the main final strong-scaling result.

Rechecking both raw timing CSVs confirms all 14 expected configurations have five unique correct repetitions. Workload settings, batch size, seed, Python/NumPy versions, five recorded source-file hashes and the output digest are identical. Each saved summary agrees with medians, minima, maxima and speedups recomputed from its own raw timings. This reproduces numerical results across allocations; absolute timings are sensitive to execution conditions.

| Method | Workers | Haskell 43128: median (min–max), s | Fortran 42887: median (min–max), s | Fortran / haskell | Ranges overlap? |
|---|---:|---:|---:|---:|:---:|
| sequential | 1 | 792.93 (791.34–855.14) | 781.96 (777.73–794.85) | 0.986 | Yes |
| threads | 1 | 779.69 (774.45–783.78) | 762.54 (757.71–771.82) | 0.978 | No |
| threads | 2 | 399.04 (384.20–399.67) | 384.27 (381.63–385.21) | 0.963 | Yes |
| threads | 4 | 201.55 (199.26–205.26) | 196.04 (193.78–203.81) | 0.973 | Yes |
| threads | 8 | 111.04 (102.81–117.51) | 102.86 (100.76–109.42) | 0.926 | Yes |
| threads | 16 | 81.94 (65.65–98.00) | 62.45 (61.30–64.58) | 0.762 | No |
| threads | 32 | 95.68 (75.81–103.16) | 58.37 (57.36–62.08) | 0.610 | No |
| threads | 64 | 142.01 (104.98–164.70) | 67.93 (64.90–73.76) | 0.478 | No |
| processes | 8 | 173.91 (113.98–221.75) | 136.19 (108.04–142.45) | 0.783 | Yes |
| processes | 16 | 130.21 (87.75–145.47) | 64.72 (62.65–95.18) | 0.497 | Yes |
| processes | 32 | 87.56 (83.27–102.45) | 43.60 (42.81–79.73) | 0.498 | No |
| shared | 8 | 114.50 (110.62–117.01) | 107.31 (104.76–110.37) | 0.937 | No |
| shared | 16 | 74.70 (65.05–100.26) | 57.98 (55.70–58.38) | 0.776 | No |
| shared | 32 | 62.78 (60.31–77.58) | 33.26 (32.90–40.73) | 0.530 | No |

A ratio below 1 means fortran was faster. Its medians were lower in all 14 configurations; the observed min–max ranges overlap in six. Range overlap is descriptive and is **not a statistical significance test**. For 32 shared-memory workers, fortran took 33.26 seconds (23.51x its own sequential baseline), versus 62.78 seconds on haskell (12.63x its own baseline). A speedup must use the sequential reference from the same allocation.

**Socket placement:** both metadata files map all 64 allocated logical CPUs to 32 physical cores on **socket 0**, on machines whose recorded topology contains two sockets. In particular, job 43128 did not spread its allocation across both sockets. Workers were unpinned within their allowed CPUs; the 64-thread point uses hardware threads on 32 physical cores. The saved allocation topology does not establish where other users' jobs ran, actual per-worker placement over time, memory placement or the cause of the timing difference. Different nodes, dates and concurrent activity remain confounded; these observations support reporting allocation variability rather than asserting that fortran is intrinsically faster or that a specific bottleneck is proven.

Regenerate this complete comparison table from the saved evidence, without simulating again:

```bash
python -m calculations.compare_allocations
```

The command also checks completeness, correctness, workload/source equivalence, saved summaries and allocation topology. Fortran's existing figures remain in its own job folder. If this table is selected for the final report, include this command alongside the report-regeneration recipe; it is a separate saved-data command, not part of the existing nine-figure pipeline.

## Plan

Crisis model; 64,000,000 months; 50 assets; 20 days; batch 4,096; seed 20261115.
Sequential plus threads at 1, 2, 4, 8, 16, 32, 64; processes and shared memory at 8, 16, 32.
Five randomized repetitions: 14 configurations, 70 timed measurements, plus one untimed full sequential correctness reference.
Threads at 64 intentionally use hardware threads. Workers are unpinned; Alfaro's pinning experiment remains separate.
The three execution kernels are reused without edits. All numerical-library thread counts are 1.
Correctness reference must also match the independently saved full-size baseline digest.

The runner requires exactly 64 allowed logical CPUs spanning 32 physical cores. It records topology, affinity, source hashes and commit.
The batch job snapshots committed code before execution, so subsequent edits/pulls do not change a running experiment.
No requeue/resumption: a preempted experiment stays incomplete; a new submission uses a fresh directory.
No Slurm option guarantees freedom from preemption on this shared partition.

## Before submission, from the repository root on the cluster

Load /data/software/envs/ospc/bin into PATH and set OMP_NUM_THREADS, OPENBLAS_NUM_THREADS and MKL_NUM_THREADS to 1.
Run the two correctness checks and:
`python -m calculations.final_strong_scaling --preflight --output /tmp/ospc-final-preflight`

Preflight performs no simulations; the full-size shared output arrays need 1.28 GB of /dev/shm free space plus a 10% margin. The batch job repeats the check.
The interactive allocation does not need 64 CPUs for preflight; actual CPU allocation is validated in the batch run.
Inspect squeue before submitting to avoid duplicate long jobs.

Submit once with `sbatch --nodelist=haskell calculations/jobs/final_strong_scaling.slurm`.
Record the ID. Stop your JupyterHub server to release its 2 CPUs: the batch job requests the full 64-CPU per-user allowance.
Closing the browser tab is insufficient. The batch job keeps running after the server stops.
Earlier measurements suggest approximately 5–7 hours after start, but timings/queue/preemption are not guaranteed. The time limit is eight hours.

## Evidence and completion

Output: results/final_strong_scaling/job-ID:
- measurements/timings.csv: 70 timed rows; scaling_summary.csv: 14 configurations.
- figures/strong_scaling.png and .pdf.
- run_details/: metadata, resources, complete experiment log, source.tar, commit and Slurm allocation/topology.

On success the runner requires a sequential median of at least 600 seconds. The plotter rejects missing/duplicate repetitions, nonpositive/nonfinite timings, incorrect results, mixed jobs/nodes/workloads/digests and restarted allocations.
After completion independently inspect `sacct -D -j ID -o JobID,State,Elapsed,ExitCode`, the log and CSV.
A failure can leave partial files in pending/; never label them a completed experiment.

To redraw: `python -m calculations.plot_final_scaling results/final_strong_scaling/job-ID`.
Keep the prior resumed experiment intact. Update the report-generation recipe after selecting this new final result.
Preserve small CSV/JSON/text evidence and figures in Git; source.tar contains only committed calculation/archive code and can remain on the cluster, since the source commit is recorded.

## Assistance and validation

ChatGPT drafted the new orchestration, plotter and job instructions from the existing repository. The financial kernels were not modified.
Local small sequential/thread runs check the new orchestration and plot safeguards. The local execution sandbox blocks POSIX shared-memory creation; no new local shared-memory runtime success is claimed. These checks do not establish full-size performance or the actual cluster environment.
Diego ran the interactive checks/preflight and final batch experiment from account pc47. The completed result above includes the full-size shared-memory runs. Those cluster checks and measurements supply the execution evidence; the local development checks do not substitute for them.


