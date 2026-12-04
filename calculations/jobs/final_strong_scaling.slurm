#!/bin/bash
#SBATCH --job-name=crash-final-scale
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=64
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --no-requeue
#SBATCH --output=final-scaling-%j.out

set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
export PATH="/data/software/envs/ospc/bin:${PATH}"
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export PYTHONUNBUFFERED=1
export MPLCONFIGDIR="${SLURM_TMPDIR:-/tmp}/ospc-mpl-${SLURM_JOB_ID}"
if [[ "${SLURM_RESTART_COUNT:-0}" != 0 ]]; then
    echo "Refusing a restarted allocation; submit a fresh experiment."
    exit 2
fi
if [[ -n "$(git status --porcelain --untracked-files=no)" ]]; then
    echo "Tracked files have local edits. Commit them before submission."
    exit 2
fi
export OSPC_SOURCE_COMMIT
OSPC_SOURCE_COMMIT=$(git rev-parse HEAD)
output="${SLURM_SUBMIT_DIR}/results/final_strong_scaling/job-${SLURM_JOB_ID}"
if [[ -e "${output}" ]]; then
    echo "Output already exists; refusing to overwrite or resume."
    exit 2
fi
mkdir -p "${output}/run_details" "${output}/measurements"
exec > >(tee "${output}/run_details/experiment.log") 2>&1
snapshot=$(mktemp -d "${SLURM_TMPDIR:-/tmp}/ospc-final-${SLURM_JOB_ID}.XXXXXX")
trap 'rm -rf -- "${snapshot}"' EXIT
git archive --format=tar "${OSPC_SOURCE_COMMIT}" calculations archive > "${output}/run_details/source.tar"
printf '%s\n' "${OSPC_SOURCE_COMMIT}" > "${output}/run_details/source_commit.txt"
tar -xf "${output}/run_details/source.tar" -C "${snapshot}"
scontrol show job "${SLURM_JOB_ID}" > "${output}/run_details/slurm_job.txt"
lscpu -p=CPU,CORE,SOCKET > "${output}/run_details/cpu_topology.csv"
cd "${snapshot}"
echo "Node: $(hostname); job: ${SLURM_JOB_ID}; code: ${OSPC_SOURCE_COMMIT}"
python -m calculations.checks.check_parallel
python -m calculations.checks.check_shared
python -m calculations.final_strong_scaling --preflight --output "${output}/pending"
/usr/bin/time -v -o "${output}/run_details/resource_usage.txt" \
    python -m calculations.final_strong_scaling \
    --expected-digest 94a2c858b5df667aab580e85c656a80082fb084d8f8c0de443f4463aa22973b1 \
    --output "${output}/pending"
mv "${output}/pending/metadata.json" "${output}/run_details/"
mv "${output}/pending/timings.csv" "${output}/measurements/"
rmdir "${output}/pending"
python -m calculations.plot_final_scaling "${output}"
echo "COMPLETE: 70 correct timing measurements and final figures saved in ${output}"


