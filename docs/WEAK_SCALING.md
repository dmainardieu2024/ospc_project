# Weak scaling

Diego Alfaro — 27 November 2026 (job 38586); pinning test 5 December 2026 (job 42908). Both on haskell. Updated on 12 December 2026 with the final strong-scaling run (job 43128) and the memory-bandwidth test (job 43891).

## 1. Question

Strong scaling keeps the problem fixed and adds workers; our full-size results stop improving after 16 threads. Weak scaling asks a different question: if every worker always gets the same amount of work, does the run time stay flat as workers are added? The brief requires weak scaling, and the professor's feedback of 22 November asks why threads stop improving after 16 and whether memory bandwidth is involved. Lecture 16 explains why weak scaling is not flat in practice: workers share memory and caches, costs that come once per worker grow with the number of workers, and two busy workers on one core each run at about half speed. It also asks to time the start of the pool separately.

## 2. Design

`calculations/weak_scaling.py` gives every worker 524,288 months (128 batches of 4,096), so the problem grows with the workers: 524,288 months for 1 worker, 16,777,216 for 32. With perfect weak scaling, every run would take as long as one worker's share.

- **Methods:** threads, processes and shared memory at 1, 2, 4, 8, 16 and 32 workers, plus the sequential baseline at one worker's share: 19 configurations.
- **Repetitions:** 5 per configuration, in a different random order in each repetition, all in one job: 95 timed runs.
- **Model:** crisis, 50 assets, 20 days, seed 20261115; the same batches, seeds and functions as `simulate.py`, `parallel.py` and `parallel_shm.py`.
- **Resources:** 64 logical CPUs on haskell, i.e. 32 physical cores with both hardware threads each; numerical-library threads fixed at 1. The CPU layout recorded in `metadata.json` shows that all 32 cores belong to the same processor (socket 0).
- **Three timed phases per run:**
  - *pool start:* create the pool (and, for shared memory, the shared blocks) and wait until all n workers are running. One warm-up task per worker waits at a barrier, so it can only finish once n workers exist;
  - *compute:* simulate all batches on the running workers and gather the results;
  - *shutdown:* stop the pool (for shared memory also copy the results out and unlink the blocks).
- **Recorded for every run:** version, workers, problem size, repetition, the three phase times and their total, correctness, result digest, node, Slurm job ID, date, and the node's load before and after.

## 3. Correctness

Before timing anything, the job reran `check_parallel` and `check_shared`: all outputs byte-identical to the sequential baseline, and every shared-memory block removed. For each problem size the job then computed an untimed sequential reference, and every one of the 95 timed results had the same digest as the reference of its size. A local preview in a 2-CPU session (35/35 correct) is saved in `results/weak_scaling/check_outputs/` as a pipeline test, not a measurement.

The sequential references also confirm that the work grows in proportion to the workers: 6.79 s for 524,288 months and 201.92 s for 16,777,216 (12.96 and 12.04 µs per month; the first includes one-time warm-up).

## 4. Results

Median of 5 runs. Run time = pool start + compute + shutdown. Efficiency = the same method's one-worker median divided by its n-worker median (1.00 is ideal).

| Method | Workers | Months | Run time, s (min–max) | Pool start, s | Compute, s | Shutdown, s | Efficiency |
|---|---:|---:|---|---:|---:|---:|---:|
| Sequential | 1 | 524,288 | 6.42 (6.33–6.44) | — | 6.42 | — | — |
| Threads | 1 | 524,288 | 6.44 (6.41–6.48) | 0.001 | 6.44 | 0.000 | 1.00 |
| Threads | 8 | 4,194,304 | 6.65 (6.64–6.72) | 0.006 | 6.65 | 0.001 | 0.97 |
| Threads | 16 | 8,388,608 | 8.32 (8.28–8.35) | 0.010 | 8.31 | 0.001 | 0.77 |
| Threads | 32 | 16,777,216 | 19.24 (19.12–19.58) | 0.020 | 19.22 | 0.002 | 0.33 |
| Processes | 1 | 524,288 | 6.94 (6.83–7.00) | 0.100 | 6.82 | 0.016 | 1.00 |
| Processes | 8 | 4,194,304 | 7.27 (7.17–7.43) | 0.110 | 7.14 | 0.020 | 0.95 |
| Processes | 16 | 8,388,608 | 11.11 (9.73–13.06) | 0.121 | 10.94 | 0.041 | 0.62 |
| Processes | 32 | 16,777,216 | 23.39 (22.89–24.08) | 0.160 | 23.18 | 0.057 | 0.30 |
| Shared memory | 1 | 524,288 | 6.88 (6.86–6.89) | 0.099 | 6.75 | 0.020 | 1.00 |
| Shared memory | 8 | 4,194,304 | 7.15 (7.07–7.24) | 0.113 | 6.96 | 0.042 | 0.96 |
| Shared memory | 16 | 8,388,608 | 8.42 (8.18–8.51) | 0.123 | 7.99 | 0.192 | 0.82 |
| Shared memory | 32 | 16,777,216 | 19.50 (19.10–19.71) | 0.157 | 18.81 | 0.524 | 0.35 |

All 1, 2, 4 and 8-worker results stay at 0.95 or above; the full table, including 2 and 4 workers, is in `weak_scaling_summary.csv`. The node's one-minute load ranged from about 7 to 27 during the job, on a node with 512 logical CPUs.

![Weak scaling, job 38586](../results/weak_scaling/job-38586/figures/weak_scaling.png)

## 5. Interpretation

**What the measurements show**

- **Flat up to 8 workers, then a sharp loss.** Every method keeps at least 95% of its one-worker speed with 8 workers. At 32 workers each worker does the same work as alone, yet the run takes about three times as long.
- **Starting the workers is not the cause.** Pool start-up is at most 0.16 s (processes, 32 workers), under 1% of the run time; shutdown is small too, except the shared-memory copy-out at 32 workers (0.52 s). The loss is in the compute phase.
- **All three methods lose by a similar factor.** Processes do not share a Global Interpreter Lock, and threads send no results back, yet both fall to an efficiency of about one third at 32 workers. Neither the GIL nor result transfer can therefore be the main cause.
- **The same pattern appears in strong scaling.** Threads keep 0.77 and 0.33 of ideal at 16 and 32 workers here, against 0.60 and 0.26 in the final full-size strong-scaling run (job 43128) and 0.75 and 0.33 in the earlier resumed run (jobs 30691 and 31181). In every case, efficiency drops sharply beyond 8 workers.
- **Shared memory removes the extra cost of processes.** At 16 and 32 workers the shared-memory runs are faster than the process runs in every repetition (8.18–8.51 s against 9.73–13.06 s; 19.10–19.71 s against 22.89–24.08 s), and their compute time is close to that of threads (18.81 s against 19.22 s at 32 workers). With processes, the parent receives each batch's results through a pipe and copies them; with shared memory, workers write directly into the parent's arrays. This is the comparison our additional technique was meant to test (see SHARED_MEMORY.md), here with repeatable results.
- **Process runs at 16 workers varied by 34%** (9.73–13.06 s), while all other configurations stayed within 6%. The node load at those runs was similar to the others, so the load average does not explain it.

**What we think causes the loss (tested in Section 7 and in MEMORY_BANDWIDTH.md)**

What all methods share is the hardware. All 32 cores belong to one processor, so every worker uses the same memory controllers and shared caches; the simulation creates and fills large temporary arrays every simulated day (see PROFILING.md, Section 3), which makes it sensitive to memory bandwidth. In addition, the 64 logical CPUs are two hardware threads on each of 32 cores, and Linux may place two busy workers on the same core, where each runs at about half speed (Lecture 16). A threefold slowdown is more than core sharing alone would cause, which points to memory bandwidth as well. These are hypotheses consistent with the data; this experiment does not separate them. Section 7 tests the core-sharing part, and MEMORY_BANDWIDTH.md (job 43891) tests memory bandwidth directly.

## 6. Limitations

- Medium problem sizes: 524,288 months per worker (about 6.5 s of work), up to 16,777,216 months in total, below the 64,000,000-month workload of strong scaling.
- One job on 27 November; other users' jobs shared the node (load about 7–27).
- Efficiency is measured against each method's own one-worker run, which is slower than the sequential baseline for processes and shared memory (6.94 and 6.88 s against 6.42 s).
- Worker placement on cores was left to Linux and was not recorded; Section 7 tests its effect.
- The compute phase includes gathering results in the parent, so it is not purely simulation.

## 7. Pinning test (job 42908)

**Question.** Lecture 16 (slide 21) suggests pinning workers to cores to separate the two hypotheses above. If 32 workers pinned to 32 different physical cores are much faster than 32 unpinned workers, two workers sharing a core explains a large part of the loss; if pinned workers lose almost as much, a resource shared by all cores becomes the main suspect.

**Design.** `weak_scaling.py` gained a `--placements` option. *Unpinned* is the behaviour of job 38586: Linux may run a worker on any of the job's 64 logical CPUs. *Pinned* fixes each worker, when it starts, to its own logical CPU, taking one CPU per physical core (`os.sched_setaffinity`). Each worker reports the CPUs it is allowed to use; the run stops unless every pinned worker has exactly one CPU and no two share one, and the CPUs are saved in the `worker_cpus` column. The parent process is not pinned. Job 42908 used the same work per worker as job 38586 (524,288 months), 1 and 32 workers, threads, processes and shared memory, each unpinned and pinned, plus the sequential baseline: 13 configurations, 5 repetitions in shuffled order, 65 timed runs on 64 logical CPUs of haskell. Every result matched its sequential reference. A 2-CPU preview (`results/weak_scaling/check_outputs/pinning_preview.txt`) only tests that pinning works, not its effect on run time. If a preview has fewer physical cores than workers, the script falls back to one logical CPU per worker; outside `--local-preview` it refuses to run instead.

**Results.** Compute time, median of 5 (min–max); efficiency = the same placement's one-worker median divided by its 32-worker median.

| Method | 1 worker, unpinned / pinned (s) | 32 workers, unpinned (s) | 32 workers, pinned (s) | Pinned − unpinned | Efficiency, unpinned → pinned |
|---|---|---|---|---:|---|
| Threads | 6.41 / 6.43 | 25.87 (23.60–26.49) | 20.49 (18.15–21.04) | −5.38 s (−21%) | 0.25 → 0.31 |
| Processes | 6.87 / 6.79 | 27.16 (24.76–28.52) | 20.16 (18.94–20.55) | −7.00 s (−26%) | 0.25 → 0.34 |
| Shared memory | 6.84 / 6.83 | 21.65 (20.11–22.68) | 19.62 (18.78–20.68) | −2.03 s (−9%) | 0.32 → 0.35 |

The sequential baseline took 6.50 s. The node's one-minute load at the start of the 32-worker runs was 49.8–78.9, in the same range for pinned and unpinned runs, because the two were interleaved.

**Interpretation**

- **With one worker, pinning changes nothing** (differences under 0.1 s), as expected: a single worker cannot share a core with another one.
- **For threads and processes, pinning clearly helps at 32 workers.** Every pinned repetition was faster than every unpinned one, and the median compute time fell by 21% and 26%.
- **For shared memory the effect is not clear.** The median fell by 9%, but the ranges overlap (the fastest unpinned run, 20.11 s, beat two pinned ones), so five repetitions cannot separate it from run-to-run variation.
- **Most of the loss remains.** Even with one worker per physical core, 32 workers take about three times as long as one (efficiency 0.31–0.35). Core sharing or worker placement explains part of the weak-scaling loss, not most of it. This supports, but does not prove, the hypothesis that a resource shared by all cores, such as memory bandwidth or the shared caches, limits the 32-worker runs. A direct memory test followed (MEMORY_BANDWIDTH.md, job 43891): 32 pinned workers move only 3.4 times as much data as one, and an in-cache control loses 22% at 32 workers because the cores run slower. Memory contention and lower clock speed are therefore consistent with most of the loss; this is supporting evidence, not proof.
- **Pinning changes two things at once.** It prevents two workers from sharing a core and stops Linux from moving workers between CPUs. This test cannot say which of the two produced the gain.
- **The unpinned runs were slower than in job 38586** (compute medians 25.87, 27.16 and 21.65 s against 19.22, 23.18 and 18.81 s), while the node was more loaded (about 50–79 against 7–27). The pinned medians (19.62–20.49 s) are close to the job 38586 unpinned values. The valid comparison is pinned against unpinned *within* job 42908; comparisons across the two jobs mix in different node conditions.

**Limitations.** One job; five repetitions; only 1 and 32 workers; other users' jobs shared the node (when the job was submitted: 24 and 8 CPUs); the parent process was not pinned. Job 38586 ran an earlier version of `weak_scaling.py` without `--placements` (its `metadata.json` records that file's hash); with the default placement the new version runs the same experiment.

## 8. Files and how to reproduce

| File | Content |
|---|---|
| `calculations/weak_scaling.py` | weak-scaling experiment with three timed phases |
| `calculations/jobs/weak_scaling.slurm` | job script (64 CPUs on haskell) |
| `calculations/plot_weak_scaling.py` | figure from `timings.csv` |
| `results/weak_scaling/job-38586/measurements/` | `timings.csv` (95 runs), `weak_scaling_summary.csv` |
| `results/weak_scaling/job-38586/run_details/` | `metadata.json` (settings, CPUs, layout, source hashes), Slurm log, job status |
| `results/weak_scaling/job-38586/figures/` | `weak_scaling.png`, `weak_scaling.pdf` |
| `results/weak_scaling/check_outputs/local_preview.txt` | 2-CPU pipeline test |
| `calculations/jobs/pinning.slurm` | pinning job script (64 CPUs on haskell) |
| `results/pinning/job-42908/measurements/` | `timings.csv` (65 runs, with `worker_cpus`), `weak_scaling_summary.csv` |
| `results/pinning/job-42908/run_details/` | `metadata.json` (including the pinned CPUs), Slurm log, job status |
| `results/weak_scaling/check_outputs/pinning_preview.txt` | 2-CPU test that pinning works |

From the repository root on the cluster:

~~~bash
sbatch calculations/jobs/weak_scaling.slurm      # about 22 minutes; stop your Jupyter server (64 CPUs)
sbatch calculations/jobs/pinning.slurm           # about 20 minutes; stop your Jupyter server (64 CPUs)
python -m calculations.plot_weak_scaling results/weak_scaling/job-38586
~~~

Job 38586's time limit was lowered from 1:30 to 1:00 while it waited in the queue (`scontrol update`); it ran for 21 min 42 s. Job 42908's limit was lowered from 0:45 to 0:30 in the same way; it ran for 19 min 18 s.

## AI acknowledgement

This part of the project was developed with the help of Claude (Anthropic), used as a step-by-step guide. Claude proposed the design, wrote the code for `calculations/weak_scaling.py` (including the pinning option), `calculations/jobs/weak_scaling.slurm`, `calculations/jobs/pinning.slurm` and `calculations/plot_weak_scaling.py`, tested it on small local cases, explained the results, and drafted this document from them. A first version of the start-up measurement could let one worker take every warm-up task; Claude's local test caught it and the barrier was moved into the warm-up task. Diego Alfaro ran the previews and the cluster jobs from his own account (pc09, jobs 38586 and 42908), verified the outputs, made all commits, and reviewed the text. All numbers were checked against the files in `results/weak_scaling/` and `results/pinning/`.
