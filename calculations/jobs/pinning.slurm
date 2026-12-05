#!/bin/bash
#SBATCH --job-name=crash-pinning
#SBATCH --partition=cpu
#SBATCH --nodelist=haskell
#SBATCH --cpus-per-task=64
#SBATCH --mem=16G
#SBATCH --time=00:45:00
#SBATCH --output=pinning-%j.out

# Pinning test for the weak-scaling loss at 32 workers (job 38586). Same work per
# worker (524,288 months), 1 and 32 workers, threads, processes and shared memory,
# each unpinned and pinned (one worker per physical core), five repetitions in
# shuffled order. 64 logical CPUs = 32 physical cores with 2 hardware threads each.
# Stop your Jupyter server after submitting: 64 CPUs is the whole per-user allowance.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
export PATH="/data/software/envs/ospc/bin:${PATH}"
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
echo "Node: $(hostname), job: ${SLURM_JOB_ID}, logical CPUs: ${SLURM_CPUS_PER_TASK}"

# Stop before timing anything if a parallel version no longer matches the baseline.
python -m calculations.checks.check_parallel
python -m calculations.checks.check_shared

root="results/pinning/job-${SLURM_JOB_ID}"
python -m calculations.weak_scaling --months-per-worker 524288 --batch-size 4096 \
    --workers 1 32 --methods threads processes shared --placements unpinned pinned \
    --repeats 5 --output "${root}"
python -m calculations.layout "${root}"
