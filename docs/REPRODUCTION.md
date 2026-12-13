# Reproduction check (package A)

**Who:** Mia Marcelli
**When:** Monday 16 November 2026, 12:40 CET
**Where:** cluster account pc75, node haskell, interactive JupyterLab session (2 CPUs)
**Source:** ZIP of the `main` branch downloaded from GitHub on 16 November 2026 (no Git history)
**Environment:** Python 3.12.15, NumPy 2.5.4 (`/data/software/envs/ospc/bin/python`), the same versions as the
earlier runs in PROJECT_LOG.md.

## What I did

```bash
cd ~
unzip -q ospc_project-main.zip
cd ospc_project-main
export PATH=/data/software/envs/ospc/bin:$PATH
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1

mkdir -p results/teammate_reproduction
python -m calculations.checks.check > results/teammate_reproduction/check_outputs/check.txt 2>&1
python -m calculations.checks.check_parallel > results/teammate_reproduction/check_outputs/check_parallel.txt 2>&1
python -m calculations.simulate --scenarios 1000 --batch-size 4096 --output results/teammate_reproduction/demo > results/teammate_reproduction/check_outputs/demo.txt 2>&1
python -m calculations.plot_scaling archive/preliminary_scaling
```

All commands finished in about a minute in the 2-CPU JupyterLab session. No new Slurm jobs were submitted.

## Results

**check.py: PASS.** Hand-calculated drawdowns, flat market, disabled crises, repeatability, batch ordering, forced
crises, positive values, drawdown bounds, binary outputs, tail summaries, output protection and production-size
selection.

**check_parallel.py: PASS, 8 of 8.** Normal and crisis models, threads and processes, 1 and 2 workers. Every
output was byte-identical to the sequential baseline. Only 1 and 2 workers were tested because the
JupyterLab session has 2 CPUs.

**Demo (1,000 months, seed 20261115).** My results are identical to the ones recorded in PROJECT_LOG.md from
Diego's account:

| Statistic | Normal | Crisis |
|---|---:|---:|
| 99th percentile of maximum drawdown | 6.5199% | 15.7697% |
| Mean maximum drawdown in the worst 1% | 7.2408% | 18.5853% |
| Fraction of months with drawdown above 20% | 0% | 0.2% |
| Fraction of months with crisis days | 0% | 19% |

The example paths in `crisis_example_paths.csv` start at EUR 100,000 on day 0 and have 20 daily values, as
expected.

**Scaling plot (job 30338): PASS.** `plot_scaling.py` rebuilt `strong_scaling.png`, `strong_scaling.pdf` and
`scaling_summary.csv` from the saved `timings.csv` without rerunning any simulation (the three files show a new
modification time, while `timings.csv` and `metadata.json` are unchanged). The redrawn graph matches the one in
the repository. Note that the script overwrites these three files in place.

## Problems and corrections

1. **Files missing from GitHub.** README.md and TEAM_TASKS.md refer to `profile_baseline.slurm`,
   `normal_comparison.slurm` and `prepare_full.slurm`, but they are not in the repository. Packages B and D
   cannot start until they are pushed.
2. **Out-of-date message in check.py.** Its last line says "Still required: analytical normal-return benchmark
   and parallel equivalence tests". The parallel equivalence tests now exist (`check_parallel.py`) and pass;
   only the analytical benchmark is still missing (package C).
3. **Opening the ZIP in JupyterLab.** Double-clicking the uploaded ZIP in the file browser gives a
   "not UTF-8 encoded" error. This is harmless: unzip it in the terminal instead. Worth one line in the README.
4. **Equivalence check covers only 1 and 2 workers.** It would be stronger with 4 and 8 workers in a batch job.

## Conclusion

A second team member reproduced the correctness checks and the small financial demo from the GitHub code, in a
different cluster account, with identical results. This does **not** yet test the full-size runs, the Slurm job
scripts or a fresh `git clone`; the fresh `git clone` was later checked in the two fresh-clone tests below (5 and 11 December).

## Fresh-clone test (5 December 2026)

**Who:** Mia Marcelli, cluster account pc75
**Where:** node fortran, JupyterLab session (Slurm job 42991, 2 CPUs allocated; `nproc` reported 1)
**Source:** fresh `git clone` of the repository into a new folder, commit `b0cbf51`
**Environment:** Python 3.12.15, NumPy 2.5.4, Matplotlib 3.11.2
**Outputs:** [results/teammate_reproduction/fresh_clone](../results/teammate_reproduction/fresh_clone)

I followed every command under "Run a small example" in the README, unchanged (only redirecting each output to a file).

| Step | Result |
|---|---|
| `calculations.checks.check` | PASS, exit 0 |
| `calculations.checks.check_parallel` | PASS, 8 of 8, byte-identical to the sequential baseline, exit 0 |
| `calculations.simulate` demo (1,000 months, seed 20261115) | PASS, exit 0; all statistics identical to the 16 November reproduction |
| Total time | about 40 seconds, under the 5-minute requirement |

Demo results, identical to 16 November:

| Statistic | Normal | Crisis |
|---|---:|---:|
| 99th percentile of maximum drawdown | 6.5199% | 15.7697% |
| Mean maximum drawdown in the worst 1% | 7.2408% | 18.5853% |
| Fraction of months with drawdown above 20% | 0% | 0.2% |
| Fraction of months with crisis days | 0% | 19% |

**README problems found:** none that stopped the pipeline. Notes:
1. The clone did not ask for credentials from this account.
2. `check.py` still ends with "Still required: analytical normal-return benchmark and parallel equivalence tests", although both are now complete (the README already warns about this message).
3. The `.npy` arrays written by the demo were not committed, as the README says.

## Fresh-clone test of the expanded small example (11 December 2026)

I cloned commit e749c07 into a new folder on julia (Slurm job 44694, 2 CPUs; `nproc` reported 1) and ran the README "Run a small example" commands exactly as written, with Python 3.12.15 and NumPy 2.5.4.

| Step | Exit code | Seconds |
|---|---|---|
| git clone | 0 | 2 |
| check | 0 | 2 |
| check_parallel | 0 | 1 |
| check_shared | 0 | 2 |
| check_final_scaling | 0 | 16 |
| demo (1000 scenarios) | 0 | 0 |
| **Total, including the clone** | | **24** |

The total is well under the five-minute requirement. The demo risk measures are identical to the 5 December fresh-clone test: normal 6.5199% / 7.2408% / 0% / 0%; crisis 15.7697% / 18.5853% / 0.2% / 19% (99th-percentile drawdown / mean of worst 1% / probability above 20% / months with crisis days). check_shared reported byte-identical results for 1 and 2 workers with no shared-memory blocks left behind; check_final_scaling reported 15 correct small runs and rejection of invalid evidence. Times are whole seconds from bash `SECONDS`. This test does not cover the report-regeneration recipe.

Evidence: `results/teammate_reproduction/fresh_clone_2026-12-11/`.

## Final fresh-clone test of the latest commit (13 December 2026)

I cloned the latest commit, 0f50f70, into a new folder on fortran (Slurm job 45414, 2 CPUs; `nproc` reported 1) with Python 3.12.15, NumPy 2.5.4 and Matplotlib 3.11.2. I ran the README "Run a small example" commands exactly as written, then the report-regeneration check and the report rebuild.

| Step | Exit code | Seconds |
|---|---|---|
| git clone | 0 | 1 |
| check | 0 | 0 |
| check_parallel | 0 | 1 |
| check_shared | 0 | 1 |
| check_final_scaling | 0 | 5 |
| demo (1000 scenarios) | 0 | 0 |
| **Small example total, including the clone** | | **8** |
| check_regeneration | 0 | 7 |
| regenerate_report (fresh output folder) | 0 | 7 |

The small example is well under the five-minute requirement, and the demo risk measures are identical to the 5 and 11 December tests. check_regeneration reported that the saved CSVs match the rebuilt tables, nine figure pairs were created, final scaling (70 runs) and bandwidth (60 runs) were read correctly, and the original evidence was unchanged. regenerate_report rebuilt the report folder without rerunning any simulation. Times are whole seconds from bash `SECONDS`.

Evidence: `results/teammate_reproduction/fresh_clone_2026-12-13/`.
