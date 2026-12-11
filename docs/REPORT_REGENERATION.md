# Rebuild the report tables and figures

Leo Ayyashi Guillén — updated 11 December 2026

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
| **Main final strong scaling** | results/final_strong_scaling/job-43128 timings and metadata | experiments/final_strong_scaling: rebuilt scaling_summary.csv/Markdown and strong_scaling PNG/PDF |
| Historical resumed strong scaling | results/strong_scaling timings and metadata | experiments/strong_scaling: historical summary CSV/Markdown, PNG/PDF |
| Shared-memory strong scaling | results/shared_memory/job-31751 timings and metadata | experiments/shared_memory: summary, PNG/PDF |
| Archived preliminary scaling | archive/preliminary_scaling timings and metadata | experiments/preliminary_scaling: summary, PNG/PDF |
| Weak scaling | results/weak_scaling/job-38586 timings and metadata | experiments/weak_scaling: phase/efficiency summary, PNG/PDF |
| Worker pinning comparison | results/pinning/job-42908 timings and metadata | experiments/pinning: rebuilt weak_scaling_summary.csv/Markdown and figures/pinning.png + .pdf; pinned/unpinned kept separate |
| Full-size financial comparison | normal job-38558 and crisis one-CPU summary JSONs | experiments/financial_comparison: CSV/Markdown, PNG/PDF |
| **Main final Amdahl comparison** | saved baseline.pstats and rebuilt job-43128 summary | experiments/amdahl: 12 estimates including shared memory and 64 threads, profile fraction JSON, CSV/Markdown, PNG/PDF |
| Historical Amdahl comparison | saved baseline.pstats and historical resumed scaling | experiments/amdahl_historical: historical CSV/Markdown and JSON; no additional figure |
| Memory-bandwidth comparison | results/memory_bandwidth/job-43891 bandwidth.csv and metadata; rebuilt job-43128 summary | experiments/memory_bandwidth: rebuilt bandwidth_summary.csv/Markdown and memory_bandwidth PNG/PDF |
| Normal mathematical validation | saved validation.csv | tables/results/mathematical_check/measurements/validation.csv and .md |
| Sampling variation | job-32103 per-seed estimates | tables/results/sampling_variation/job-32103/measurements: recalculated spread CSV/Markdown |
| Parameter sensitivity | job-32422 per-seed estimates | tables/results/parameter_sensitivity/job-32422/measurements: recalculated paired changes and summary |
| Profile function rankings | saved baseline.pstats | tables/profiling: top 25 by exclusive and cumulative time |
| Resource and syscall evidence | saved time-v and strace text | line-numbered CSV/Markdown tables, preserving original text |
| Other data tables | every committed CSV in results and archived preliminary scaling | tables/ mirrors the input path with CSV and Markdown versions |
| Scalar summary evidence | saved summary/verification JSONs | tables/ mirrors the input path as field/value tables |

All seven saved PNG/PDF figure sets in snapshot e749c077 are regenerated through the existing plotting modules; the Amdahl figure and pinning comparison figure are additional (nine PNG/PDF pairs in total). The main strong-scaling, Amdahl and bandwidth comparison now select final job 43128; the earlier resumed experiment remains separately labelled historical. The command recomputes scaling medians/speedups/efficiencies, Amdahl estimates and financial comparisons; sampling/sensitivity summaries are recomputed from per-seed estimates. Individual estimates such as normal-validation VaR cannot be recomputed from losses that were not saved: their stored estimates are the authoritative input. Conceptual tables, assignments and prose are not experimental data and are not rewritten.

Although the assignment refers to saved CSVs, some existing outputs require saved JSON metadata, profile data and text evidence as well. These files are used explicitly, not replaced with invented CSV inputs. `pstats` formats can depend on Python version; use the course Python environment if your interpreter cannot read the saved profile.

## Validation and safeguards

```bash
python -m calculations.checks.check_regeneration
```

This integration check builds in a temporary directory, compares every saved CSV with its rebuilt counterpart (numeric tolerance 1e-10 relative, 1e-12 absolute), checks nine PNG/PDF pairs exist, and hashes original result/archive files to confirm that they were unchanged. It also checks rejection of incomplete configurations, incorrect results, non-finite timing values and an existing destination.

Tables retain full numeric precision; tiny rounding differences from NumPy versus Python statistics are tolerated. Financial source-path strings can differ when a build uses absolute paths; their source filenames and numeric contents are checked. Figures are regenerated, not required to be byte-identical across Matplotlib versions; PDF timestamps, fonts and rendering can differ.

Incomplete/incorrect timing evidence raises an error. On any failure, the destination contains FAILED.txt and no completed manifest/index; do not use partial assets. Timing metadata must say completed and include the expected configurations and repetitions. Original evidence is copied to the build area before the existing plotters are called because those plotters rewrite their summaries. Input hashes are checked again after generation.

## Scope and future integration

The supported experiment selection is explicit in the RECIPE mapping and the fixed financial/profile/seed paths. The current integration uses snapshot e749c077a8317bc909be91ccbc3c72af9b56809c (11 December). Main final strong scaling is job 43128, pinning is job 42908 and bandwidth is job 43891. A new arbitrary CSV is catalogued automatically, but that does not automatically implement its scientific aggregation or figure. This is coverage of the available snapshot, not a claim to cover future report assets. No final report document is present in this snapshot: matching the final submitted report's exact selection is still required. A separate overhead microbenchmark is not present and the current TEAM_TASKS marks it optional.

The main saved final Amdahl estimates are in results/amdahl_final/job-43128. The old results/amdahl files remain historical and are not overwritten. The regeneration command rebuilds both; their source-shaped table paths retain their original meaning.

The script retains labels and allocation caveats from the existing plotters; it does not revise teammates' plots or scientific interpretations. In particular, the existing strong-scaling title and shared-memory title remain the owning author's follow-up. The main Amdahl plot identifies the final single-allocation job 43128. The historical strong-scaling plot retains its resumed-allocation limitation.

## Work checked so far

Local regeneration completed successfully, including numerical agreement with saved summary tables and preservation of original evidence. No simulation was run. I subsequently ran both commands successfully from my own university cluster account on fortran. See CLUSTER_REGENERATION.md for the evidence. My review of the final selected report assets remains pending.

## Verification on my Mac — 4 December 2026

I ran `python -m calculations.checks.check_regeneration` successfully. The check confirmed that rebuilt tables match the saved CSVs, six PNG/PDF figure pairs were created, and the original evidence remained unchanged.

I then ran `python -m calculations.regenerate_report` successfully and created the permanent output in `report_generated/`, including `INDEX.md` and the input-hash manifest. No simulations were rerun.

## Pinning integration — 5 December 2026

I added results/pinning/job-42908 to the regeneration recipe. This experiment uses 1 and 32 workers with both unpinned and pinned placement. I preserve the six distinct method/placement names (threads, processes, shared memory, and each pinned variant) alongside the sequential baseline. The 65 raw timings remain split into 13 configurations with five repetitions each.

I rebuild median total time, min/max, phase medians and weak efficiency from the raw timing rows. Each placement's efficiency uses its own one-worker median; pinned and unpinned baselines are never mixed. The existing saved summary is checked numerically against the regenerated summary. The pinning figure compares median total elapsed times within job 42908 with min–max error bars, keeping 1-worker and 32-worker panels separate. It is generated by the pinning adapter in regenerate_report.py, without changing Diego's plot_weak_scaling.py or rerunning the experiment.

The check also validates the worker CPU records against the saved allocation and physical-core topology and requires matching result digests for every shared problem size. Missing pinned configurations, incorrect runs, duplicate pinned CPU assignments and inconsistent digests are rejected. The seven-figure expectation replaces the six-figure expectation for this updated build; earlier logs in CLUSTER_REGENERATION.md remain evidence for the original version only.

The development integration check passed with all saved CSVs matching, seven figure pairs and unchanged source evidence. I ran the updated integration check successfully on my Mac on 5 December 2026: seven figure pairs, 65 pinning runs in 13 configurations, matching tables and unchanged source evidence. At that date, the updated cluster check and Diego M's rerun integration were pending; both are superseded by the 11 December integration and CLUSTER_FINAL_REGENERATION.md. No new pinning or scaling simulations were submitted.

## Final-result integration — 11 December 2026

I added Diego Mainardi's completed single-allocation strong-scaling experiment (job 43128) and Mia's completed memory-bandwidth experiment (job 43891). I reuse the final plotter because the final experiment has different worker grids: threads at 1–64 and processes/shared memory at 8, 16 and 32. I keep all 70 measurements in 14 configurations and do not invent missing method/worker points. The existing final plotter rejects mixed jobs, nodes, workloads, digests and restarted allocations.

I switched the main Amdahl table and figure to the rebuilt final summary and saved the resulting 12 estimates under results/amdahl_final/job-43128. Its profiled serial-fraction estimate still comes from the earlier sequential diagnostic job 38554 (about 0.3262% excluding one-time imports); it is not a new final-size profile. Shared-memory estimates and the 64-thread point are now included. For example, 64 threads achieved about 5.58x measured speed-up against about 53.09x predicted by that diagnostic estimate. Effective serial fractions absorb overhead/contention and are not direct measurements of serial code.

The bandwidth adapter recalculates all 12 summaries from 60 raw measurements, checks correct results, rates, repetitions, job/node identity, kernel sizes and recorded CPU/socket placement, and recreates the existing bandwidth figure against job 43128's regenerated efficiencies. It uses the recorded 40-byte traffic convention and 0.6 STREAM-equivalent factor rather than silently changing units. The figure compares different jobs and the experiments' limitations remain in MEMORY_BANDWIDTH.md.

The CPU topology from job 43128 is an lscpu CSV with comment lines. I normalise its header only while reading it, preserving the original file and exposing CPU/Core/Socket columns in the generated table.

The development check passed: every saved CSV matches its rebuilt table; nine PNG/PDF pairs are produced; original evidence is unchanged. Additional rejection tests cover missing final configurations, mixed job IDs, restarted allocations and invalid bandwidth rows. I ran the updated integration check successfully on my Mac on 11 December 2026, and the earlier cluster evidence covers its recorded version only. No new simulations or bandwidth measurements were run.

For this update, use a fresh output folder, since an older report_generated already exists:

```bash
python -m calculations.checks.check_regeneration
python -m calculations.regenerate_report --output report_generated_dec11
```

Open report_generated_dec11/INDEX.md. The main final figure is experiments/final_strong_scaling/figures/strong_scaling.png; main Amdahl is experiments/amdahl/amdahl.png; bandwidth is experiments/memory_bandwidth/figures/memory_bandwidth.png. Review the final report's selected table/figure paths against the coverage table before submission.

## Final cluster verification — 11 December 2026

I ran both the updated integration check and normal regeneration successfully on fortran from my own account pc17, using Python 3.12.15, NumPy 2.5.4 and Matplotlib 3.11.2. Both exit codes were 0. The updated check confirmed nine PNG/PDF figure pairs, 70 final-scaling runs in 14 configurations, 60 bandwidth runs in 12 configurations, a final Amdahl comparison including shared memory and 64 threads, matching tables and unchanged evidence. No simulations were rerun.

I saved the full logs, exit codes, environment and manifest under results/report_regeneration/cluster-20261211-fortran. See CLUSTER_FINAL_REGENERATION.md for provenance, scope and limitations. The tested source archive is commit 212a74d4eb6407c6aea6eb63b709eb547bc9cc4c. The final-report asset-selection check remains separate from this successful execution check.
