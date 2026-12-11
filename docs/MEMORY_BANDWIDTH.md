# Memory bandwidth: does the node's memory stop the workers?

Mia Marcelli — 11 December 2026 (job 43891, haskell).

## 1. Question

Profiling (serial fraction about 0.33%), weak scaling and pinning showed that neither the serial section, pool start-up nor workers sharing a core explained why the simulation loses efficiency beyond 8 workers, or why threads at 32 workers (95.7 s) are slower than at 16 (81.9 s) in job 43128. The remaining hypothesis was a resource shared by all cores, most likely memory bandwidth. Following the professor's suggestion, we ran a direct test with a control for clock speed.

## 2. Method

[calculations/bandwidth.py](../calculations/bandwidth.py), job script [bandwidth.slurm](../calculations/jobs/bandwidth.slurm): 1, 2, 4, 8, 16 and 32 worker processes run at the same time, each pinned to its own physical core, in a 64-CPU job on haskell (the same node and size as job 43128). Two kernels, five repetitions each, in shuffled order:

- **Triad** `a = b + s * c` on arrays of 20 million float64 (160 MB each), far larger than the caches, so every iteration streams from memory. We add up the GB/s of all workers.
- **In-cache control:** the same kernel on 4,096 float64 per array (96 KB), which stays in each core's own cache. It barely touches memory, so any loss of efficiency comes from the cores themselves running slower (clock speed).

Each worker fills its arrays after pinning, runs one untimed warm-up and waits at a shared barrier, so all workers start the timed loop together. Every result was checked: all 60 runs were correct. Bytes are counted as NumPy moves them (40 per element and iteration; multiply by 0.6 for the STREAM convention).

## 3. Results

Median of five repetitions ([summary](../results/memory_bandwidth/job-43891/measurements/bandwidth_summary.csv), [all runs](../results/memory_bandwidth/job-43891/measurements/bandwidth.csv)). Efficiency = rate / (workers × one-worker rate). The last column is the simulation's threads efficiency from job 43128.

| Workers | Triad total (GB/s) | Triad per worker | Triad efficiency | Control efficiency | Simulation, threads (43128) |
|---:|---:|---:|---:|---:|---:|
| 1 | 15.1 | 15.1 | 1.00 | 1.00 | 1.02 |
| 2 | 15.0 | 7.5 | 0.49 | 0.98 | 0.99 |
| 4 | 14.3 | 3.6 | 0.24 | 0.98 | 0.98 |
| 8 | 19.9 | 2.5 | 0.16 | 0.96 | 0.89 |
| 16 | 32.4 | 2.0 | 0.13 | 0.92 | 0.60 |
| 32 | 50.7 (39.5–57.5) | 1.6 | 0.10 | 0.78 | 0.26 |

![Memory bandwidth, job 43891](../results/memory_bandwidth/job-43891/figures/memory_bandwidth.png)

## 4. Interpretation

1. **Memory traffic scales very poorly on haskell.** One worker streams 15 GB/s; with 32 workers each gets only 1.6 GB/s, and the total is 3.4 times one worker instead of 32.
2. **Clock speed explains a small part.** The in-cache control loses 4% at 8 workers, 8% at 16 and 22% at 32: the cores run slower when many are busy.
3. **The simulation's loss is larger than the control's.** Dividing the simulation's threads efficiency by the control's leaves about 0.93 at 8 workers, 0.65 at 16 and 0.33 at 32 that clock speed does not explain. The simulation does both computing and memory traffic, and its curve lies between the control and the triad, which is consistent with memory contention causing most of the remaining loss.
4. **Why threads at 32 are slower than at 16:** with 32 busy workers the cores run about 20% slower (control) and the workers compete harder for memory (triad); together these outweigh the extra workers.

## 5. Limits

- **Not the clean plateau we expected.** The triad total stays flat from 1 to 4 workers and then rises. The pinned CPUs were 66–97, all on socket 0. haskell's AMD EPYC processors group cores in blocks of 8 that share one path to memory; workers 1–4 all used one block (CPUs 64–71), and 8, 16 and 32 workers spread over 2, 3 and 5 blocks. The total therefore grows with the number of blocks, not of workers. This grouping is inferred from the CPU numbering and was not measured directly.
- **haskell was shared.** Other users' jobs ran throughout (1-minute load 58–69, recorded for every run), so the absolute GB/s are lower bounds, and the spread at 32 workers is wide (39.5–57.5 GB/s). We do not interpret differences smaller than the min–max spread.
- **Consistent with, not proof of, a cause.** The test shows that memory bandwidth and clock speed both fall as workers are added on this node; it does not measure the simulation's own memory traffic. A rerun on a quieter node, and pinning workers across separate blocks, would strengthen the conclusion.

## 6. Reproduce

From the repository root: `sbatch calculations/jobs/bandwidth.slurm` (check `squeue -w haskell` first; about 4 minutes). It writes `results/memory_bandwidth/job-<id>/` and redraws the figure with `python -m calculations.plot_bandwidth results/memory_bandwidth/job-<id> --compare results/final_strong_scaling/job-43128`.