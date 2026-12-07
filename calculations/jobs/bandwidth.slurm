#!/bin/bash
#SBATCH --job-name=crash-bandwidth
#SBATCH --partition=cpu
#SBATCH --nodelist=haskell
#SBATCH --cpus-per-task=64
#SBATCH --mem=24G
#SBATCH --time=00:30:00
#SBATCH --output=bandwidth-%j.out

# Memory-bandwidth test suggested in the professor's feedback of 7 December.
# 1, 2, 4, 8, 16 and 32 pinned processes (one per physical core) run at the same
# time: a NumPy triad on 20 million float64 per array (far bigger than the caches)
# and an in-cache control on 4,096 float64 per array; five repetitions in shuffled
# order. Same node and CPU count as the final strong-scaling job 43128.
# Before submitting: check that haskell is not busy with another of our 64-CPU
# jobs (squeue -w haskell). After submitting: stop your Jupyter server, because
# 64 CPUs is the whole per-user allowance.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
export PATH="/data/software/envs/ospc/bin:${PATH}"
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
echo "Node: $(hostname), job: ${SLURM_JOB_ID}, logical CPUs: ${SLURM_CPUS_PER_TASK}"

root="results/memory_bandwidth/job-${SLURM_JOB_ID}"
python -m calculations.bandwidth --workers 1 2 4 8 16 32 --kernels triad cache \
    --repeats 5 --output "${root}"
python -m calculations.layout "${root}"
python -m calculations.plot_bandwidth "${root}" \
    --compare results/final_strong_scaling/job-43128
cp "bandwidth-${SLURM_JOB_ID}.out" "${root}/run_details/" 2>/dev/null || true
