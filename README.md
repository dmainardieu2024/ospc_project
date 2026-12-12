# OSPC: portfolio drawdowns and parallel simulation

## Repository guide

| Folder | Purpose |
|---|---|
| [calculations/](calculations/) | Main calculation, checks/ and jobs/. Run Python modules from the repository root. |
| [results/](results/) | Start here for plain-English experiment guides and the main graph. |
| [docs/](docs/) | Meeting guide, task status, validation/reproduction reports and project history. |
| [archive/](archive/) | Earlier preparation, preliminary experiment and recovery tools. |

**Main graph:** [final haskell strong scaling, job 43128](results/final_strong_scaling/job-43128/figures/strong_scaling.png).
**Complete measurements:** [job 43128](results/final_strong_scaling/job-43128/).
**Migration/provenance:** [docs/REPOSITORY_MAP.md](docs/REPOSITORY_MAP.md).
Future Slurm jobs must be submitted from the repository root, for example `sbatch calculations/jobs/full_scaling.slurm`. New runs use job-ID subfolders within their purpose folder. Read saved historical commands in older reports alongside the migration map.


**Status: 11 December 2026.** The final single-allocation haskell run is complete and uploaded. Its 70 correct measurements are the main strong-scaling evidence. The memory-bandwidth test is complete ([MEMORY_BANDWIDTH.md](docs/MEMORY_BANDWIDTH.md), job 43891). Final report regeneration/Amdahl integration passed on my Mac and the university cluster; final report asset selection and submission preparation remain. The [meeting guide](docs/PROGRESS_REVIEW.md) is the historical 17 November progress review.

## The question

We simulate EUR 100,000 initially split equally across 50 fictional stocks and held for 20 trading days. For each possible month, we calculate maximum drawdown: the largest percentage fall from an earlier portfolio high. A portfolio rising from EUR 100,000 to EUR 110,000 and then falling to EUR 77,000 has a 30% drawdown, whatever its final value.

We examine the 99th-percentile drawdown threshold, the average of the largest 1% of drawdowns, and the frequency of drawdowns above 20%. The financial comparison is between constant normal conditions and a model that can enter persistent crisis conditions with higher volatility, stronger correlations and more negative mean log returns. Inputs are illustrative assumptions, not historical calibration or real crash forecasts.

The original one-day normal VaR problem has an analytical answer. Monthly maximum drawdown depends on the daily path. We retained the simple one-day arithmetic-normal model as a separate known-answer test; [that validation is completed](docs/NORMAL_VALIDATION.md). The one-day reference validates that separate known-answer case; it is not an analytical solution of monthly maximum drawdown.

## Completed work

| Work | Evidence and result |
|---|---|
| Small correctness checks | Hand-calculated paths, controlled cases and output checks; see [reproduction outputs](results/teammate_reproduction). |
| Parallel equivalence | Both models match sequential outputs in small thread/process checks. Every timed full-size crisis result also matched its reference. |
| Independent reproduction — Mia | [REPRODUCTION.md](docs/REPRODUCTION.md): earlier ZIP checks and a fresh-clone test of commit b0cbf51 on 5 December; the small pipeline passed in about 40 seconds. On 11 December, a fresh clone of commit e749c07 passed the expanded small example (including check_shared and check_final_scaling) in 24 seconds. |
| Analytical normal reference — Leo | [NORMAL_VALIDATION.md](docs/NORMAL_VALIDATION.md): three seeds, one million scenarios each; all VaR/ES comparisons within the stated 1% tolerance. This is not an analytical validation of monthly drawdown. |
| One-CPU qualification | [Job 30375](results/one_cpu_baseline): 64 million months, 799.94 s computation on one pinned logical CPU, peak RSS about 1.77 GiB. |
| Final full-size strong scaling — Diego M | [Job 43128](results/final_strong_scaling/job-43128/): 70 correct measurements, 14 configurations, five repetitions, one uninterrupted allocation on haskell; 32 shared-memory workers reached 12.63x speedup. |
| Shared memory (additional technique) — Markel | [SHARED_MEMORY.md](docs/SHARED_MEMORY.md): implementation, correctness and earlier comparisons. Final job 43128 also compares it at full size with 8, 16 and 32 workers. |
| Profiling and Amdahl's law — Diego A | [PROFILING.md](docs/PROFILING.md): cProfile, `/usr/bin/time` and `strace` (jobs 38554 and 38560). Profiled serial fraction about 0.33% excluding one-time imports. Historical estimates remain under results/amdahl; the [final Amdahl estimates](results/amdahl_final/job-43128/amdahl_estimates.csv) use job 43128 and are rebuilt by the report command. |
| Normal vs crisis, full size — Diego A | [FINANCIAL_RESULTS.md](docs/FINANCIAL_RESULTS.md): 64 million months per model (jobs 38558 and 30375). 99th-percentile drawdown 6.50% vs 15.40%; average of the worst 1% 7.26% vs 19.19%. |
| Weak scaling and pinning — Diego A | [WEAK_SCALING.md](docs/WEAK_SCALING.md): jobs 38586 and 42908. Efficiency 0.95 or above up to 8 workers, 0.30–0.35 at 32. One worker per physical core makes threads and processes 21–26% faster at 32 workers, but most of the loss remains. |
| Memory bandwidth — Mia | [MEMORY_BANDWIDTH.md](docs/MEMORY_BANDWIDTH.md): job 43891, 1–32 pinned processes on haskell. Triad memory traffic scales poorly (32 workers reach 3.4 times one worker); an in-cache control loses 22% at 32 workers (clock speed). Consistent with memory contention plus clock speed explaining the loss beyond 16 workers. |
| Sampling variation — Leo | [SAMPLING_VARIATION.md](docs/SAMPLING_VARIATION.md): five seeds of 262,144 months (job 32103); the 99th-percentile drawdown varied by 0.05 (normal) and 0.14 (crisis) percentage points. |
| Parameter sensitivity — Leo | [PARAMETER_SENSITIVITY.md](docs/PARAMETER_SENSITIVITY.md): ±20% changes to three crisis settings (job 32422); crisis volatility moved the 99th-percentile drawdown most (13.34–17.42% around 15.40%). |
| Report regeneration — Leo | [REPORT_REGENERATION.md](docs/REPORT_REGENERATION.md): recipe covers final job 43128, bandwidth job 43891, pinning and earlier experiments. Updated checks passed on my Mac and fortran with nine figure pairs. [Final cluster evidence](docs/CLUSTER_FINAL_REGENERATION.md) records both commands exiting 0; the earlier cluster check retains its original scope. |

## Main performance result

The final result is [job 43128](results/final_strong_scaling/job-43128/), completed on haskell on 6 December in **one uninterrupted allocation** (4:45:07, Slurm COMPLETED, exit 0:0, no restarts). It replaces the resumed experiment as the main strong-scaling result.

The same **64 million possible months, 50 stocks and 20 days** are calculated in every configuration. The crisis-switching model, batch size 4,096 and seed 20261115 are fixed. Threads use 1, 2, 4, 8, 16, 32 and 64 workers; processes and shared memory use 8, 16 and 32. Fourteen configurations are repeated five times in shuffled order: **70 correct timing measurements**, plus an untimed full sequential reference.

Selected configurations are below; the [complete table](results/final_strong_scaling/job-43128/measurements/scaling_summary.csv) includes all 14. Speedup and efficiency use this job's own sequential median.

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

![Final single-allocation strong scaling on haskell](results/final_strong_scaling/job-43128/figures/strong_scaling.png)

**The fastest tested configuration was shared memory with 32 workers:** 62.78 seconds versus 792.93 seconds sequentially, a 12.63x speedup. At 32 workers, plain processes took 87.56 seconds. The thread median improved through 16 workers, then rose at 32 and 64. The 64-thread point uses hardware threads on the allocation's 32 physical cores; it is not a 64-physical-core experiment. Workers were unpinned; the separate pinning test controls placement.

Runtime bars show the minimum and maximum of five runs. Spreads are substantial for some configurations, including processes at 8 workers and threads at 64; all observations are retained. The CSV records node load for each run, but load alone does not establish a cause. Comparisons among methods should use results within this job; earlier allocations had different CPU placement and node conditions.

Fixed batch IDs receive reproducible SeedSequence.spawn streams. All 70 result digests match the sequential reference and the independently recorded full-size baseline digest. Timings include output allocation, seeds, pool startup/shutdown, simulation and gathering, including shared-memory cleanup. Validation, financial summaries and disk output are excluded; numerical-library thread counts are 1. These five repetitions measure runtime variation, not financial sampling uncertainty.

**Interpretation and integration:** profiling, weak scaling and pinning are completed, but their existing write-ups and the saved Amdahl table use earlier strong-scaling measurements. The regeneration recipe now selects job 43128 for the main strong-scaling and Amdahl outputs, preserving the resumed run as historical. See [final Amdahl estimates](results/amdahl_final/job-43128/amdahl_estimates.csv). The memory-bandwidth test is complete ([MEMORY_BANDWIDTH.md](docs/MEMORY_BANDWIDTH.md), job 43891): memory traffic scales poorly on haskell and an in-cache control loses 22% at 32 workers, so clock speed explains part of the loss and memory contention is consistent with the rest; this is evidence, not proof, of the cause.

The old [resumed experiment](results/strong_scaling/) remains historical evidence. Its 810.94-second baseline and 12.04x best thread speedup describe that earlier experiment, not this final run. The separate [fortran run, job 42887](results/final_strong_scaling/job-42887/), is now uploaded as a reproducibility comparison. The [side-by-side table and socket-placement discussion](docs/FINAL_STRONG_SCALING.md#reproducibility-check-on-fortran--job-42887) keep both allocations separate; job 43128 remains the main result. Regenerate that table with `python -m calculations.compare_allocations`.

## Where the results are

| Folder | Purpose |
|---|---|
| [final_strong_scaling/job-43128](results/final_strong_scaling/job-43128/) | **Main final result:** 70 measurements and graphs from one haskell allocation. |
| [strong_scaling](results/strong_scaling) | Historical full-size run resumed across jobs 30691 and 31181; preserve its measurements and allocation caveats. |
| [full-baseline-30375](results/one_cpu_baseline) | One-CPU runtime/memory evidence and full-size crisis financial summary. |
| [scaling-30338](archive/preliminary_scaling) | Preliminary 2,097,152-month experiment, retained as earlier evidence. |
| [normal-validation-30985](results/mathematical_check) | Separate mathematical reference test and cluster evidence. |
| [reproduction](results/teammate_reproduction) | Another account's correctness and demo outputs. |
| [shared_memory](results/shared_memory) | Shared-memory scaling (job 31751). |
| [profiling](results/profiling), [characterization](results/characterization), [amdahl](results/amdahl) | Profile, system-call count and Amdahl estimates. |
| [financial_comparison](results/financial_comparison) | Full-size normal-model run and normal/crisis comparison. |
| [weak_scaling](results/weak_scaling), [pinning](results/pinning) | Weak scaling (job 38586) and pinning test (job 42908). |
| [memory_bandwidth/job-43891](results/memory_bandwidth/job-43891/) | Memory-bandwidth triad and in-cache control (job 43891). |
| [sampling_variation](results/sampling_variation), [parameter_sensitivity](results/parameter_sensitivity) | Seed spread and parameter sensitivity. |
| [report_regeneration](results/report_regeneration) | Evidence that the report assets rebuild on the cluster. |

In the final experiment folder, `measurements/timings.csv` holds 70 measurements; `scaling_summary.csv` holds 14 summaries; `run_details/metadata.json` records settings, hashes and the allocation. To redraw without simulating again:

~~~bash
python -m calculations.plot_final_scaling results/final_strong_scaling/job-43128
~~~

The older plotter and `results/strong_scaling` still reproduce the historical resumed experiment. The saved `results/amdahl` currently belongs to that earlier analysis.

## Code and tools

| Files/tool | Role |
|---|---|
| simulate.py / parallel.py | Financial calculation; sequential and thread/process execution. |
| check.py / check_parallel.py / validate_normal.py | Controlled correctness, equivalence and known-answer checks. |
| benchmark.py / plot_scaling.py | Earlier repeated timings and graphs. |
| final_strong_scaling.py / plot_final_scaling.py / final_strong_scaling.slurm | Final one-allocation experiment, method-specific worker counts and hardware-thread point. |
| bandwidth.py / bandwidth.slurm / plot_bandwidth.py | Pinned memory-traffic test and in-cache control; results in [results/memory_bandwidth/job-43891](results/memory_bandwidth/job-43891/), write-up in [MEMORY_BANDWIDTH.md](docs/MEMORY_BANDWIDTH.md). |
| full_baseline.py and .slurm files | Baseline verification and cluster job instructions. |
| resume_scaling.py / resume_scaling.slurm | Recovery of missing measurements after preemption. |
| parallel_shm.py / shared_scaling.slurm | Shared-memory execution method and its scaling job. |
| profile_baseline.slurm / strace_baseline.slurm / amdahl.py | Profiling, system-call count and Amdahl estimates. |
| normal_comparison.slurm / financial_comparison.py | Full-size normal-model run and normal/crisis comparison. |
| weak_scaling.py / weak_scaling.slurm / pinning.slurm / plot_weak_scaling.py | Weak scaling, pinning test and figure. |
| sampling_variation.py / parameter_sensitivity.py | Seed spread and parameter sensitivity. |
| regenerate_report.py | Rebuilds report tables and figures from saved evidence. |
| calibrate.py / produce.py | Earlier workload-preparation helpers. |
| JupyterLab / Slurm / GitHub | Cluster workspace / job scheduler / shared versioned source and evidence. |

See [PROJECT_LOG.md](docs/PROJECT_LOG.md) for history and [TEAM_TASKS.md](docs/TEAM_TASKS.md) for task status and commands.

## Run a small example

Use your own cluster account. The repository is public; write access requires collaboration permissions. From a fresh directory:

~~~bash
cd ~
git clone https://github.com/dmainardieu2024/ospc_project.git
cd ospc_project
export PATH=/data/software/envs/ospc/bin:$PATH
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
python -m calculations.checks.check
python -m calculations.checks.check_parallel
python -m calculations.checks.check_shared
python -m calculations.checks.check_final_scaling
python -m calculations.simulate --scenarios 1000 --batch-size 4096 --output results/my-demo
~~~

For an existing clone, save/commit local work and integrate upstream changes before running updated code. A GitHub ZIP is an alternative snapshot; extract it with unzip in the terminal. Double-clicking a ZIP as text in JupyterLab can produce a harmless UTF-8 error. Use a fresh output folder to preserve earlier results. Never share credentials or tokens.

The verified cluster environment was Python 3.12.15 and NumPy 2.5.4; Matplotlib is needed for plots. Record actual versions. Mia verified the expanded small example above from a fresh clone of commit e749c07 on 11 December 2026 (julia, Slurm job 44694, 2 CPUs): all six steps exited 0 and the total time, including the clone, was 24 seconds ([evidence](results/teammate_reproduction/fresh_clone_2026-12-11/), [REPRODUCTION.md](docs/REPRODUCTION.md)). Leo verified both the updated report-regeneration check and normal regeneration on fortran from a fresh ZIP extraction, with both commands exiting 0 and nine figure pairs generated ([evidence and scope](docs/CLUSTER_FINAL_REGENERATION.md)). This regeneration test was not performed from a Git clone; a fresh-clone check of that workflow remains separate. The environment is not fully pinned. Large .npy scenario arrays are excluded from Git. Push small evidence files so teammates can access them; another cluster account cannot automatically see your home folder. The old final message in check.py predates the completed parallel and analytical checks; consult the dedicated checks and reports for their current status.

## Remaining work

- Verify the updated report-regeneration command and match its outputs to the final report. Job 43128, its Amdahl comparison and bandwidth job 43891 are integrated; the final plotter handles the different method worker grids.
- Optional: rerun the memory-bandwidth test on a quieter haskell to strengthen the evidence (job 43891 ran while other users' jobs were active).
- Reconcile older performance write-ups with the selected final evidence, retaining historical experiments as historical evidence.
- Review all five AI-acknowledgement sections against actual assistance and the syllabus format; Diego M's section is included as a draft for his review.
- Finish the final PDF report and presentation, including resource cost, practical value, limitations and group reflection.
- Verify the selected report-regeneration workflow from a fresh clone on the cluster and save the outputs (the small example was verified on 11 December, commit e749c07). Earlier checks retain their original scope.

No additional strong-scaling simulation is needed merely to finish the rerun or to obtain a full-size shared-memory comparison at the selected worker counts. A separately proposed result-transfer microbenchmark is optional; pool-startup overhead was already measured in weak scaling.
