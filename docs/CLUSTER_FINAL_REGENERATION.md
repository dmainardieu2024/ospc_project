# Final report-regeneration verification on the university cluster

Leo Ayyashi Guillén — 11 December 2026

## What I ran

After the final integration passed on my Mac, I tested the committed version on the university cluster from my own account, pc17. I uploaded a Git archive of commit 212a74d4eb6407c6aea6eb63b709eb547bc9cc4c, extracted it into a fresh directory, and used the course Python environment on fortran. This was a fresh ZIP extraction, not a Git clone or a full README pipeline test.

I ran:

```bash
python -m calculations.checks.check_regeneration
python -m calculations.regenerate_report
```

Both commands exited with code 0. No simulation, bandwidth measurement or Slurm job was submitted. These commands only rebuild assets from saved evidence.

## Recorded environment

| Item | Value |
|---|---|
| Account / node | pc17 / fortran |
| Environment timestamp | 11 December 2026, 11:25:37 UTC (12:25:37 Madrid) |
| Python | 3.12.15 |
| NumPy | 2.5.4 |
| Matplotlib | 3.11.2 |
| Integration check exit code | 0 |
| Normal regeneration exit code | 0 |
| Figure output | 9 PNG and 9 PDF |
| Total generated paths, including index and manifest | 165 |
| Input-file hashes in the manifest | 102 |
| Calculation-module hashes in the manifest | 18 |

## Verified coverage

The check reported matching saved CSVs and rebuilt tables, nine figure pairs, unchanged source evidence, and rejection of invalid evidence and an existing destination. It explicitly checked:

- Final strong-scaling job 43128: 70 runs, 14 configurations, including 64 threads.
- Bandwidth job 43891: 60 runs, 12 configurations.
- Main final Amdahl comparison: includes shared memory and the 64-thread point, using job 43128.
- Pinning job 42908 and the earlier supported experiments remain included.

The manifest confirms that final_strong_scaling is the main selected strong-scaling result and that both the main Amdahl calculation and bandwidth comparison use results/final_strong_scaling/job-43128. The logs also show the historical Amdahl calculation being rebuilt afterwards. Its old values at the end of the terminal log are expected: they belong to experiments/amdahl_historical and do not replace the main final table.

The normal command created report_generated/INDEX.md in my fresh cluster workspace. This verifies the completed integration on both my Mac and the course cluster environment, while retaining the final-run allocation checks and source-evidence safeguards.

## Saved evidence and provenance checks

Evidence is under results/report_regeneration/cluster-20261211-fortran:

- environment.txt: timestamp, node and package versions.
- check_output.txt / check_exit_code.txt: complete integration-check output and exit status.
- regeneration_output.txt / regeneration_exit_code.txt: normal build output and exit status.
- manifest.json: selected source paths, input/code hashes, versions and generated paths.
- generated_files.json: the uploaded ZIP checksum and output hash inventory.
- INDEX.md: unmodified snapshot of the generated index. Its relative links refer to the full generated directory, which is not included in this compact evidence folder. Rebuild the outputs and open their INDEX.md for working links.

After downloading the evidence, its source-archive checksum matched the uploaded project archive exactly. All 102 recorded input hashes and 18 module hashes matched the corresponding files in that archive. The saved index and manifest matched their entries in the generated-file inventory, and the 165-path inventory matched the manifest plus index/manifest. The full generated images were not transferred in this evidence ZIP, so their recorded checksums were not independently checked against downloaded image bytes. Figure existence and table correctness were checked by the cluster integration test; this is not a claim that every figure was independently visually reviewed there.

## Reproduction and limits

I used /data/software/envs/ospc/bin on PATH and fixed OMP_NUM_THREADS, OPENBLAS_NUM_THREADS and MKL_NUM_THREADS to 1. I saved each command's full stdout/stderr and its exit code immediately afterwards. The working directory was ~/final_regeneration_check_dec11. Logs remained in verification_evidence, outside results/archive, to avoid changing source evidence during the check.

A fresh build can use the two commands above. If the normal output folder exists, choose another with --output. Input paths are relative to the repository; absolute output paths in my logs need not exist elsewhere. Package versions may affect rendering and PDF metadata.

This completes my updated regeneration check for the available repository assets. It does not certify the full final README small pipeline, a fresh Git clone, a final submission archive, or the exact table/figure selection of a report that was not supplied. The remaining editorial check is to match the submitted report's actual assets with REPORT_REGENERATION.md's coverage table. The 4 December evidence remains intact and records the earlier six-figure implementation.

## Assistance

ChatGPT helped prepare the verification and packaging commands, inspect the saved logs and hashes, and draft this account. I ran both commands from my own university cluster account and supplied the saved evidence. This supplements my own section in AI_ACKNOWLEDGEMENT.md.
