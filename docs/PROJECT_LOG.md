# Project decisions and experiment log

## 11 December 2026 — integrate the completed final haskell experiment

**Owner:** Diego Mainardi (pc47). The experiment itself ran on 6 December. [Job 43128](../results/final_strong_scaling/job-43128/) completed on haskell in one uninterrupted allocation: Slurm COMPLETED, exit 0:0, elapsed 4:45:07, metadata restart count 0. This supersedes older pending-rerun status entries; all older entries remain historical records.

**Design and correctness:** 64,000,000 crisis-switching months, 50 assets, 20 trading days, batch 4,096, seed 20261115. Sequential; threads 1, 2, 4, 8, 16, 32, 64; processes/shared memory 8, 16, 32. Five repetitions per configuration, 70 measurements. Every digest matched the sequential reference and baseline digest recorded in metadata. The allocation contained 64 logical CPUs on 32 physical cores; workers were unpinned.

**Main result:** sequential median 792.93 s; shared memory at 32 workers 62.78 s (12.63x); processes at 32 workers 87.56 s (9.06x). Thread medians at 16, 32 and 64 workers were 81.94, 95.68 and 142.01 s. The full table preserves all repetitions and min–max spread. The 64-thread point uses hardware threads, not 64 physical cores.

**Earlier attempts:** job 42764 was preempted after 15:39 and is not included in this final dataset. Job 42887 completed separately on fortran. Its results were initially retained on the cluster; the 12 December update below records their later upload. It must not be mixed with job 43128. The older haskell run across jobs 30691/31181 remains historical evidence.

**Evidence and source:** the 11 uploaded evidence files include timings, summary, PNG/PDF, source hashes, topology, resources and Slurm completion/output. The recorded source commit predates a Git rebase. On 11 December, all five source-file SHA-256 values in the run metadata were checked against main commit 8011d3f and matched exactly; the code snapshot is therefore identifiable without changing the historical metadata.

**This integration:** update the main README/result guide, add completion/results to FINAL_STRONG_SCALING.md, distinguish current evidence from historical task notes and draft Diego's AI acknowledgement. The 70 raw timings and every numerical saved result remain unchanged. The summary values used here were independently recalculated from those 70 rows.

**Still pending:** Leo's final-run regeneration/Amdahl integration; completed memory-bandwidth evidence (scripts committed by Mia on 7 December); final report/slides and updated fresh-clone verification. This documentation change does not claim those tasks are completed.

## 17 November 2026 — shared-memory implementation and preliminary comparison

This entry supersedes "multiprocessing.shared_memory" in the further-work list of the entry below. Full write-up: [SHARED_MEMORY.md](SHARED_MEMORY.md).

**Implementation (Markel).** New execution method `compute_shared` in `calculations/parallel_shm.py`: process workers (spawn) write drawdowns, final values and crisis days directly into three `multiprocessing.shared_memory` blocks created by the parent, instead of returning pickled arrays. Same batches, seeds and financial model as the other methods; `simulate.py` and `parallel.py` unchanged. `benchmark.py` and `plot_scaling.py` accept `--methods shared`. After review, the timer was moved to include block close/unlink, and `calculations/checks/check_shared.py` now records the blocks it creates and fails if any remain (verified by removing `unlink()`).

**Correctness.** `check_shared`: 4/4 PASS, byte-identical to sequential for both models at 1 and 2 workers, 3 blocks created and removed per run ([outputs](../results/shared_memory/check_outputs)). Commit `ca093b2` saved failed check outputs (course environment not loaded, NumPy not found); `b4509f2` replaces them.

**Preliminary comparison, job 31751** (haskell, 64 logical CPUs, COMPLETED 0:0, 00:19:30; code at commit `6f55d60`, timer stopped before cleanup). Crisis model, 2,097,152 months, 50 assets, 20 days, batch size 4,096, seed 20261115; sequential, threads, processes and shared memory at 1–32 workers; five repetitions. All 95 timed results matched the sequential reference. Evidence: [results/shared_memory/job-31751/](../results/shared_memory/job-31751).

| Workers | Threads median (min–max), s | Processes | Shared memory |
|---:|---|---|---|
| 16 | 2.02 (2.00–2.09) | 3.02 (2.43–5.83) | 5.48 (2.24–11.96) |
| 32 | 2.35 (2.34–2.45) | 4.95 (2.70–10.78) | 4.10 (2.43–8.37) |

Threads stayed within 5% across runs; processes and shared memory varied up to 4–5 times from 8 workers on, so their medians cannot be compared. Fastest runs suggest shared memory removes part of the process overhead (16 workers: 2.24 s against 2.43 s; threads 2.00 s), but this is an indication, not a result. The variability affected only methods that start new processes; process start-up is the leading hypothesis and is not yet measured. Sequential median 25.57 s: preliminary size, does not replace the full-size experiment.

**Next:** direct measurement of pool start-up and of result transfer; repeat with the current timing boundary; full-size processes vs shared-memory run (estimated 5–6 h of the 64-CPU allowance, to be scheduled).

## 17 November 2026 — completed scaling and current status

This entry supersedes earlier pending-work statements for full-size scaling, the independent normal reference and the initial reproduction task. Earlier dated entries are retained as history. See [README.md](../README.md) for the current overview and [PROGRESS_REVIEW.md](PROGRESS_REVIEW.md) for the meeting guide.

### Full-size strong scaling — completed across two allocations

Workload: crisis model, 64,000,000 possible months, 50 assets, 20 days, batch size 4,096, seed 20261115. Sequential plus threads/processes at 1, 2, 4, 8, 16 and 32 workers; five repetitions each (65 measurements).

Job 30691 originally ran for 02:29:18 and was PREEMPTED on 16 November. It had saved 25 measurements. Its later restart failed with exit code 2 because benchmark.py protects nonempty output directories. The failure did not erase the earlier measurements.

Job 31181 used resume_scaling.py to validate the existing measurements and source hashes, check a fresh sequential reference, preserve a before-resumption backup and complete the 40 missing measurements. It completed successfully (COMPLETED, ExitCode 0:0) in 03:53:55. Metadata records completion on 17 November at 07:32 UTC. Both allocations ran on haskell; the logical CPU affinity lists differ and are retained.

Evidence was committed as 456f0320981487e7c2bd9f0c78f98a39a3a621b7. The original folder name is retained: [results/strong_scaling/](../results/strong_scaling). It contains timings.csv, metadata.json, scaling_summary.csv, strong_scaling.png/PDF and before-resumption copies of the original metadata/timings. [resume-scaling-31181.out](../results/strong_scaling/run_details/resume-scaling-31181.out) records the continuation.

An audit of the saved CSV found 65 unique configuration/repetition rows, exactly five repetitions per configuration, matching settings, all correct=True and one common digest:

~~~text
94a2c858b5df667aab580e85c656a80082fb084d8f8c0de443f4463aa22973b1
~~~

Recomputed medians, minimums, maximums, speedups and efficiencies agree with the published summary. This audits saved evidence; it is not a new cluster simulation.

| Configuration | Median seconds | Speedup vs sequential |
|---|---:|---:|
| Sequential | 810.939627 | 1.0000 |
| 1 thread | 783.724059 | 1.0347 |
| 2 threads | 402.106076 | 2.0167 |
| 4 threads | 199.221217 | 4.0705 |
| 8 threads | 104.466716 | 7.7627 |
| 16 threads | 67.338944 | 12.0427 |
| 32 threads | 76.546314 | 10.5941 |
| 1 process worker | 845.415032 | 0.9592 |
| 2 process workers | 424.834876 | 1.9088 |
| 4 process workers | 218.409592 | 3.7129 |
| 8 process workers | 118.629242 | 6.8359 |
| 16 process workers | 99.970034 | 8.1118 |
| 32 process workers | 87.159583 | 9.3041 |

Sixteen threads are fastest among tested configurations. Their range is 65.855586–69.863867 s; 32 threads range from 75.377779–78.108028 s. Processes continue improving from 16 to 32 workers at full size, unlike the preliminary experiment. Causes are unproven pending profiling/overhead measurements. Slightly above-ideal low-worker speedups are not evidence of a general superlinear benefit.

The sequential median remains above 600 seconds. The separate job 30375 is the pinned one-CPU qualification. The scaling timings include output allocation, seed setup, pool lifecycle, generation and gathering; they exclude validation, financial summaries and disk writing. Timing repetitions reuse the same scenarios and do not quantify financial sampling uncertainty.

**Limitation:** this experiment spans allocations after preemption and does not meet an uninterrupted single-allocation design. Disclose this at the review and obtain guidance on a clean single-allocation rerun for final assessment. Do not silently combine jobs while labelling them as one uninterrupted allocation.

### Teammate work now completed

- **Mia, package A:** [REPRODUCTION.md](REPRODUCTION.md) and [saved outputs](../results/teammate_reproduction) document independent checks, matching 1,000-month demo results and preliminary graph regeneration in account pc75. This used a GitHub ZIP; a fresh git-clone/environment-pinning test remains future work. The report's missing-script observations describe its earlier snapshot: profile_baseline.slurm and normal_comparison.slurm are now uploaded. The old prepare_full.slurm helper is unnecessary for the verified size.
- **Leo, package C:** [NORMAL_VALIDATION.md](NORMAL_VALIDATION.md), validate_normal.py and [job 30985 evidence](../results/mathematical_check) document one million one-day arithmetic-normal scenarios for each of seeds 11, 22 and 33. All VaR/ES comparisons passed the unchanged provisional 1% relative tolerance. This is a known-answer check for the separate reference case, not an analytical validation of monthly maximum drawdown or market realism. The tolerance is not a confidence interval.

### Current remaining work

Completed evidence is not yet uploaded for package B (profiling, bottlenecks and Amdahl estimates) or package D (matching full-size normal-model financial result and normal/crisis comparison). Their job scripts are available. Owners should report actual job IDs/status and upload evidence; absence here does not establish whether they have run jobs privately.

Further work: direct overhead measurements, multiprocessing.shared_memory, weak scaling, uncertainty across independent seeds, sensitivity, final report/presentation, fresh-clone reproducibility and syllabus-format AI acknowledgement. Specific approval of the revised question is still needed. This update changes documentation only; the measured simulation/parallel/benchmark code and raw evidence remain as recorded.

---

## Earlier entries — historical status at the time

This log distinguishes completed work from plans. Update it after each meaningful
change or experiment; commit the log with the relevant source and evidence.

## 15 November 2026 — agreed question and scope

The original proposal estimated 99% one-day VaR and Expected Shortfall for a
linear portfolio with correlated normal returns. The professor approved the
general Monte Carlo direction but pointed out that this case has a direct
mathematical answer, and requested a more justified simulation workload, clear
differentiation, reproducible batch streams, explicit profiling/measurement tools,
controlled numerical-library threads, and multiprocessing.shared_memory.

The group approved the revised direction in discussion: simulate a buy-and-hold
portfolio over 20 trading days and compare its maximum drawdown under constant
normal conditions versus persistent normal/crisis conditions. The revised
question has not yet received specific professor approval. Keep the original
arithmetic-normal one-day case as a future independent analytical benchmark.

One scenario is one complete possible month. The portfolio starts with EUR
100,000 equally invested across 50 fictional assets. It is not rebalanced daily.
Inputs are synthetic model assumptions, not historical estimates or real crash
predictions. The main outputs are the 99th percentile of maximum drawdown, the
mean of the largest 1% of drawdowns, and the frequency of drawdown above 20%.
These are drawdown measures, not the original one-day VaR/ES.

Normal/crisis mean daily log returns are 0.0002/-0.005; base standard deviations
are 0.012/0.035; asset shock correlations are 0.25/0.80. Fixed asset volatility
multipliers range from 0.8 to 1.2. A normal state enters crisis with daily
probability 0.01; crisis exits with daily probability 0.20. Changing these
assumptions requires documenting the change and assessing sensitivity.

The full-workload size is 64 million months per model. A one-core qualification
run completed as job 30375, with 799.935084 seconds of computation (see below).
This size follows the computing requirement, not an established statistical
accuracy requirement. Repeated full-size scaling remains to run.

## Correctness and first financial demonstration — completed

User: pc47; node: haskell. The reported cluster environment was Python 3.12.15
and NumPy 2.5.4. Small tests ran in the interactive Jupyter allocation, not as
formal performance experiments. Checks passed for hand-calculated drawdowns,
flat markets, disabled/forced crises, repeatability, batch order, output arrays,
tail summaries, output protection and production-size selection.

With 1,000 months, 50 assets, 20 days, batch size 4,096 and seed 20261115:

| Statistic | Normal | Crisis |
|---|---:|---:|
| 99th percentile of maximum drawdown | 6.5199% | 15.7697% |
| Mean maximum drawdown in worst 1% | 7.2408% | 18.5853% |
| Fraction of months with drawdown above 20% | 0% | 0.2% |
| Fraction of months with crisis days | 0% | 19% |

Each worst-tail mean uses only 10 observations, so these are demonstration
results, not precise final estimates. Saved files are in results/first_run on
the cluster. They are not the first scaling experiment.

Parallel equivalence checks also passed on the cluster for normal/crisis
models, threads/processes and 1/2 workers: all eight comparisons were
byte-identical to the sequential output. These are small-input checks; the
benchmark below additionally checks every timed full-workload result.

## Preliminary strong scaling — completed, job 30338

Date: 15 November 2026. Node: haskell. Account: pc2026; user: pc47.
64 logical CPUs requested (32 physical cores under the course's allocation
scheme); 16 GB requested. Library thread settings: OMP_NUM_THREADS=1,
OPENBLAS_NUM_THREADS=1, MKL_NUM_THREADS=1. Process pools explicitly use spawn.

Workload: crisis model, 2,097,152 months, 50 assets, 20 days, batch size 4,096,
seed 20261115. Five repetitions of each execution configuration, with randomized
configuration order in each repetition. The same scenarios are reused across
versions/repetitions. Every timed output digest matched the sequential reference.

The whole Slurm job completed in 00:11:47, State=COMPLETED, ExitCode=0:0.
That total is not the sequential baseline duration. The sequential median was
25.211230 seconds, so this workload does NOT meet the final 10-minute criterion.

| Workers | Threads median (s) | Thread speedup | Processes median (s) | Process speedup |
|---:|---:|---:|---:|---:|
| 1 | 25.581814 | 0.9855 | 27.454939 | 0.9183 |
| 2 | 12.826952 | 1.9655 | 13.776326 | 1.8300 |
| 4 | 6.406833 | 3.9351 | 7.002373 | 3.6004 |
| 8 | 3.296088 | 7.6488 | 3.836658 | 6.5711 |
| 16 | 1.908452 | 13.2103 | 2.454583 | 10.2711 |
| 32 | 2.223529 | 11.3384 | 2.547949 | 9.8947 |

Speedup uses the independently measured sequential median, not each pool's
one-worker time. Runtime includes output allocation, seed preparation, pool
start/stop, simulation, transfers and gathering; excludes output validation,
financial summary calculations and disk writing. Inputs are generated within
the timed computation. No full scenario arrays are written by this benchmark.

Evidence to preserve in Git under archive/preliminary_scaling/:

- timings.csv: every raw timing, validation result, node, job ID, date and node load.
- metadata.json: settings, environment, affinity list, source fingerprints and CPU topology.
- scaling_summary.csv: medians, minimum/maximum, speedup and efficiency.
- strong_scaling.png and strong_scaling.pdf: figures rebuilt from the CSV.

These files are on the cluster. This log summarizes the user's reported output;
the original CSVs/metadata must be retained as the authoritative evidence.

Initial interpretation: 16 threads are the fastest tested configuration for this
size and allocation; threads scale almost ideally through 8 workers. Both pools
stop improving beyond 16. The causes are NOT yet established. Pool startup,
serialization/copying, shared memory bandwidth/cache limits, physical-core
placement and contention are hypotheses to measure, not proven explanations.

## Scheduling issue and resolution

Job 30327 was pending and cancelled; replacement job 30338 was explicitly
requested on haskell. Early queue output showed Reservation. A later job report
showed QOSMaxCpuPerUserLimit, and the student QoS confirmed cpu=64 per user.
The 2-CPU Jupyter allocation plus a 64-CPU batch request exceeded that allowance.
The Jupyter server was stopped to release the interactive allocation; job 30338
subsequently completed. Do not diagnose future waits solely from one stale
pending reason. Check job details and per-user usage before resubmitting.

## Full-size baseline — completed, job 30375

Date: 15 November 2026. Node: haskell. Requested 2 logical CPUs, 16 GB; Python
execution pinned to the single logical CPU 65. Library thread limits were all 1.
Crisis model, 64,000,000 months, 50 assets, 20 days, batch size 4,096, seed 20261115.

- Job State=COMPLETED, ExitCode=0:0; total job elapsed 00:13:25.
- Actual computation: 799.935084 seconds (13 minutes 19.935 seconds).
- Risk-summary calculation: 0.758458 seconds; result writing: 2.378131 seconds.
- ten_minute_workload_verified=true and array_bounds_and_shapes_passed=true.
- Output arrays: 1,280,000,000 bytes before file headers, not full stock paths.
- Raw result digest: 94a2c858b5df667aab580e85c656a80082fb084d8f8c0de443f4463aa22973b1.
- simulate.py SHA256: a3e60ca0a4c342526311578b0749aad72c7aae21907a49185b6c9f194b86ccec.
- full_baseline.py SHA256: 7fdc1291bd3329692626ac8585e5b575c0d6da2f3d7d4d2a9732e2a259bbf7a6.

Job 30376 was an accidental duplicate and was cancelled while 30375 was running.
It briefly overlapped the baseline, so this single qualification timing should
not be treated as the final repeated performance estimate. Retain node-load
records and use repeated full-size experiments for scaling results.

Evidence lives on the cluster in results/one_cpu_baseline/:
resource_usage.txt, data/crisis_summary.json, data/baseline_verification.json,
data/crisis_example_paths.csv, and the three large .npy result arrays. Preserve
small evidence files in Git; exclude large arrays.

The resource report and complete financial summary were subsequently reviewed:

| Resource measurement | Reported result |
|---|---:|
| User CPU time | 758.76 s |
| System CPU time | 42.41 s |
| Total command wall time | 804.92 s |
| Reported CPU utilization | 99% |
| Peak resident memory | 1,853,996 KiB (about 1.768 GiB) |
| Major page faults | 2 |
| Minor page faults | 97,040,659 |
| Swaps | 0 |
| Voluntary / involuntary context switches | 5,049 / 9,767 |

The single CPU stayed busy and the footprint was well below the 16 GB request.
This supports a computation/allocation-heavy workload rather than substantial
blocking on disk or swapping. It does NOT distinguish arithmetic from memory
bandwidth/cache limits; CPU utilization alone cannot establish that distinction.
The large minor-fault count warrants investigating allocation/page-management
costs with profiling rather than attributing the parallel slowdown to one cause.
The resource report covers the whole command, including summaries, disk output
and saved-array checks; the separate 799.935084 s figure times computation only.

Full-size crisis-model financial results, conditional on the synthetic settings:

| Statistic | Result |
|---|---:|
| 99th percentile of maximum monthly drawdown | 15.4045455% |
| Mean maximum drawdown in the worst 1% | 19.1946177% |
| Months in the empirical worst-tail mean | 640,000 |
| Fraction with maximum drawdown above 20% | 0.3094765625% |
| Count with maximum drawdown above 20% | 198,065 of 64,000,000 |
| Fraction of months with crisis days | 18.2039671875% |

This is the crisis model only; the full-size normal-model comparison is still
pending. More scenarios alone do not establish model realism or quantified
statistical precision. Independent-seed uncertainty and sensitivity checks remain.

This verifies the full workload's >=600-second runtime on one core. It does not
establish repeated full-size scaling, statistical precision, or complete model
validation. The independent analytical normal-case benchmark is still needed.

## Remaining work

- Repeat strong scaling at the verified 64-million-month size.
- Profile the baseline and estimate its parallelizable/serial fraction.
- Measure at least one overhead directly; implement/compare shared memory.
- Weak scaling and Amdahl comparison; investigate the 16-to-32-worker slowdown.
- Independent-seed statistical uncertainty/convergence and parameter sensitivity.
- Independent analytical normal-case benchmark.
- Final normal/crisis financial comparison at a justified scenario count.
- Reproducible README/fresh-clone test, report, teaching section and presentation.
- Group members' own commits and the syllabus-required AI acknowledgement.

Five timing repetitions measure execution-time variability on fixed scenarios.
They do not create extra independent Monte Carlo samples. Statistical uncertainty
requires a separate design. AI-assisted code/explanations have been used in this
work; the full acknowledgement must follow the syllabus format, which has not
been checked in this workspace yet.


## 12 December 2026 — separate fortran reproducibility evidence

Uploaded job 42887 in commit 42647e8: 70 timings, summaries, figures, metadata, CPU topology, completion status and Slurm output. The large source archive remains outside Git. No simulation was rerun.

Compared both complete raw datasets and independently recalculated the saved summaries: all 140 results are correct, with identical workload settings, recorded source hashes and output digest. Added `calculations/compare_allocations.py` to regenerate the table and repeat the evidence checks. Both allocations used 64 logical CPUs / 32 physical cores, all on socket 0. Fortran medians are lower, but differences in node/time/activity prevent causal attribution. Haskell job 43128 remains the main final result. See FINAL_STRONG_SCALING.md for the full table and caveats.
