#!/bin/bash
#SBATCH --job-name=crash-weak
#SBATCH --partition=cpu
#SBATCH --nodelist=haskell
#SBATCH --cpus-per-task=64
#SBATCH --mem=16G
#SBATCH --time=01:30:00
#SBATCH --output=weak-scaling-%j.out

# Weak scaling: 524,288 months per worker, 1 to 32 workers, threads, processes and
# shared memory, five repetitions. 64 logical CPUs = 32 physical cores, one per worker.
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

root="results/weak_scaling/job-${SLURM_JOB_ID}"
python -m calculations.weak_scaling --months-per-worker 524288 --batch-size 4096 \
    --workers 1 2 4 8 16 32 --methods threads processes shared --repeats 5 \
    --output "${root}"
python -m calculations.layout "${root}"
