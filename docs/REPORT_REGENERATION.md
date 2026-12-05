# Rebuild the report tables and figures

Leo Ayyashi Guillén — 4 December 2026

## One command

From the repository root, using the course Python environment with NumPy and Matplotlib installed:

```bash
python -m calculations.regenerate_report
```

Open `report_generated/INDEX.md` for a gallery of figures and links to tables. CSV tables are provided for reuse and Markdown versions for reading. `manifest.json` records input/code hashes, package versions and generated paths. No Slurm job, credentials or simulation arrays are required. The script runs only saved-evidence postprocessing.

The default directory must not already exist. For another build, use a fresh destination:

```bash
python -m calculations.regenerate_report --output report_generated_review2
```

Do not commit the generated folder wholesale; it includes copies of source evidence and all raw CSVs rendered as tables. The purpose is to rebuild assets when required. Commit this script, its check and this guide. If a final report selects figures, use the generated paths in the table below and identify the input experiment. Preserve the final report's chosen assets separately if the submission brief requires them.

## What the command covers

| Report content | Saved inputs | Rebuilt output under the destination |
|---|---|---|
| Full strong scaling | results/strong_scaling timings and metadata | experiments/strong_scaling: summary CSV/Markdown, PNG/PDF |
| Shared-memory strong scaling | results/shared_memory/job-31751 timings and metadata | experiments/shared_memory: summary, PNG/PDF |
| Archived preliminary scaling | archive/preliminary_scaling timings and metadata | experiments/preliminary_scaling: summary, PNG/PDF |
| Weak scaling | results/weak_scaling/job-38586 timings and metadata | experiments/weak_scaling: phase/efficiency summary, PNG/PDF |
| Worker pinning comparison | results/pinning/job-42908 timings and metadata | experiments/pinning: rebuilt weak_scaling_summary.csv/Markdown and figures/pinning.png + .pdf; pinned/unpinned kept separate |
| Full-size financial comparison | normal job-38558 and crisis one-CPU summary JSONs | experiments/financial_comparison: CSV/Markdown, PNG/PDF |
| Amdahl comparison | saved baseline.pstats and rebuilt strong-scaling summary | experiments/amdahl: estimates, profile fraction JSON, CSV/Markdown, new PNG/PDF |
| Normal mathematical validation | saved validation.csv | tables/results/mathematical_check/measurements/validation.csv and .md |
| Sampling variation | job-32103 per-seed estimates | tables/results/sampling_variation/job-32103/measurements: recalculated spread CSV/Markdown |
| Parameter sensitivity | job-32422 per-seed estimates | tables/results/parameter_sensitivity/job-32422/measurements: recalculated paired changes and summary |
| Profile function rankings | saved baseline.pstats | tables/profiling: top 25 by exclusive and cumulative time |
| Resource and syscall evidence | saved time-v and strace text | line-numbered CSV/Markdown tables, preserving original text |
| Other data tables | every committed CSV in results and archived preliminary scaling | tables/ mirrors the input path with CSV and Markdown versions |
| Scalar summary evidence | saved summary/verification JSONs | tables/ mirrors the input path as field/value tables |

All five PNG/PDF figure sets present in the supplied repository are regenerated through the existing plotting modules; the Amdahl figure and the pinning comparison figure are additional (seven PNG/PDF pairs in total). The command recomputes scaling medians/speedups/efficiencies, Amdahl estimates and financial comparisons; sampling/sensitivity summaries are recomputed from per-seed estimates. Individual estimates such as normal-validation VaR cannot be recomputed from losses that were not saved: their stored estimates are the authoritative input. Conceptual tables, assignments and prose are not experimental data and are not rewritten.

Although the assignment refers to saved CSVs, some existing outputs require saved JSON metadata, profile data and text evidence as well. These files are used explicitly, not replaced with invented CSV inputs. `pstats` formats can depend on Python version; use the course Python environment if your interpreter cannot read the saved profile.

## Validation and safeguards

```bash
python -m calculations.checks.check_regeneration
```

This integration check builds in a temporary directory, compares every saved CSV with its rebuilt counterpart (numeric tolerance 1e-10 relative, 1e-12 absolute), checks seven PNG/PDF pairs exist, and hashes original result/archive files to confirm that they were unchanged. It also checks rejection of incomplete configurations, incorrect results, non-finite timing values and an existing destination.

Tables retain full numeric precision; tiny rounding differences from NumPy versus Python statistics are tolerated. Financial source-path strings can differ when a build uses absolute paths; their source filenames and numeric contents are checked. Figures are regenerated, not required to be byte-identical across Matplotlib versions; PDF timestamps, fonts and rendering can differ.

Incomplete/incorrect timing evidence raises an error. On any failure, the destination contains FAILED.txt and no completed manifest/index; do not use partial assets. Timing metadata must say completed and include the expected configurations and repetitions. Original evidence is copied to the build area before the existing plotters are called because those plotters rewrite their summaries. Input hashes are checked again after generation.

## Scope and future integration

The supported experiment selection is explicit in the RECIPE mapping in calculations/regenerate_report.py and the fixed financial/profile/seed paths. This makes the selected jobs reviewable. The original implementation was tested against source snapshot 593d801. The 5 December update adds pinning job 42908 from snapshot 6b17fb5c8103301bb0718333149870d1155dc133. The new one-job strong-scaling rerun is not present in this snapshot: results/strong_scaling still identifies the original resumed experiment (jobs 30691 and 31181). When teammates add that rerun or overhead results, update the recipe/adapter and coverage table, rerun the integration check and confirm that the final report uses those outputs. A new arbitrary CSV is catalogued automatically, but that does not automatically implement its scientific aggregation or figure. This is coverage of the current snapshot, not a claim to cover future report assets.

The script retains labels and allocation caveats from the existing plotters; it does not revise teammates' plots or scientific interpretations. In particular, the existing strong-scaling title and shared-memory title remain the owning author's follow-up. The new Amdahl plot discloses the resumed strong-scaling allocation limitation.

## Work checked so far

Local regeneration completed successfully, including numerical agreement with saved summary tables and preservation of original evidence. No simulation was run. I subsequently ran both commands successfully from my own university cluster account on fortran. See CLUSTER_REGENERATION.md for the evidence. My review of the final selected report assets remains pending.

## Verification on my Mac — 4 December 2026

I ran `python -m calculations.checks.check_regeneration` successfully. The check confirmed that rebuilt tables match the saved CSVs, six PNG/PDF figure pairs were created, and the original evidence remained unchanged.

I then ran `python -m calculations.regenerate_report` successfully and created the permanent output in `report_generated/`, including `INDEX.md` and the input-hash manifest. No simulations were rerun.

## Pinning integration — 5 December 2026

I added results/pinning/job-42908 to the regeneration recipe. This experiment uses 1 and 32 workers with both unpinned and pinned placement. I preserve the six distinct method/placement names (threads, processes, shared memory, and each pinned variant) alongside the sequential baseline. The 65 raw timings remain split into 13 configurations with five repetitions each.

I rebuild median total time, min/max, phase medians and weak efficiency from the raw timing rows. Each placement's efficiency uses its own one-worker median; pinned and unpinned baselines are never mixed. The existing saved summary is checked numerically against the regenerated summary. The pinning figure compares median total elapsed times within job 42908 with min–max error bars, keeping 1-worker and 32-worker panels separate. It is generated by the pinning adapter in regenerate_report.py, without changing Diego's plot_weak_scaling.py or rerunning the experiment.

The check also validates the worker CPU records against the saved allocation and physical-core topology and requires matching result digests for every shared problem size. Missing pinned configurations, incorrect runs, duplicate pinned CPU assignments and inconsistent digests are rejected. The seven-figure expectation replaces the six-figure expectation for this updated build; earlier logs in CLUSTER_REGENERATION.md remain evidence for the original version only.

The development integration check passed with all saved CSVs matching, seven figure pairs and unchanged source evidence. I ran the updated integration check successfully on my Mac on 5 December 2026: seven figure pairs, 65 pinning runs in 13 configurations, matching tables and unchanged source evidence. A cluster check of this updated version remains pending. No new pinning or scaling simulations were submitted. Diego M's one-job rerun remains a follow-up until its results are committed.
