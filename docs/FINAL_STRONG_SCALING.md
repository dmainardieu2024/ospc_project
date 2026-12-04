# Final strong scaling in one allocation

This is Diego Mainardi's final strong-scaling contribution. It does not change the simulation, existing benchmark, existing plotter or historical measurements.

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
Diego must run the interactive checks/preflight and batch experiment from his account and review the evidence.


