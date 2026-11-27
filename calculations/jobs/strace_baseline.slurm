#!/bin/bash
#SBATCH --job-name=crash-strace
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:15:00
#SBATCH --output=strace-baseline-%j.out

set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
export PATH="/data/software/envs/ospc/bin:${PATH}"
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1

root="results/characterization/job-${SLURM_JOB_ID}"
mkdir -p "${root}"
first_cpu=$(python -c 'import os; print(min(os.sched_getaffinity(0)))')
echo "Node: $(hostname), job: ${SLURM_JOB_ID}, pinned CPU: ${first_cpu}"
# System-call counts for the same diagnostic workload as the profiling job 38554.
# strace -c summarises the calls; -f follows any threads the program starts.
taskset -c "${first_cpu}" strace -c -f -o "${root}/strace_summary.txt" \
    python -m calculations.simulate --model crisis --scenarios 1048576 \
    --batch-size 4096 --assets 50 --days 20 --seed 20261115 --output "${root}/data"

python -m calculations.layout "${root}"
