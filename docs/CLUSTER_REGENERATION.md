# Report regeneration: university cluster verification

Leo Ayyashi Guillén — 4 December 2026

## What I tested

I tested the report-regeneration contribution on the university cluster after it passed on my Mac. I uploaded a Git archive of my committed project, extracted it into a fresh folder in my own account (pc17) and ran the course Python environment on fortran. This was a fresh ZIP extraction, not a Git clone or a full README reproducibility test. It complements the broader README test assigned to Mia.

I ran two commands:

```bash
python -m calculations.checks.check_regeneration
python -m calculations.regenerate_report
```

Both commands exited with code 0. No simulation or Slurm experiment was run. The commands only read saved evidence and rebuild tables and figures. This was an interactive JupyterLab terminal test, so there is no separate batch job ID or Slurm runtime claim.

## Environment and result

| Item | Recorded value |
|---|---|
| Account | pc17 |
| Node | fortran |
| Environment timestamp | 4 December 2026, 16:40:09 UTC (17:40:09 Madrid) |
| Python | 3.12.15 |
| NumPy | 2.5.4 |
| Matplotlib | 3.11.2 |
| Integration check exit code | 0 |
| Normal regeneration exit code | 0 |
| Generated figures | 6 PNG and 6 PDF |
| Total generated files, including index and manifest | 113 |
| Saved evidence inputs recorded in manifest | 66 |
| Top-level calculation modules recorded in manifest | 14 |

The integration check reported:

> PASS: saved CSVs match rebuilt tables; six figure pairs; evidence unchanged; existing outputs and invalid timings rejected.

The normal command also completed and created report_generated/INDEX.md. This confirms that the implementation worked on my Mac and in this course cluster environment. The integration check compared numerical table values, checked the expected figure files existed and verified the original evidence remained unchanged. Figure existence is not an independent visual assessment of every plot, and cross-platform PDFs are not expected to be byte-identical.

I preserved the complete terminal logs, exit codes, software versions, generated index, manifest and generated-file hash inventory. The 66 input hashes and 14 calculation-module hashes were checked against the development repository copy. The manifest and index hashes match the inventory. The inventory lists 113 generated paths; it is consistent with the manifest's output list plus the index and manifest themselves. The full generated images were not uploaded with this evidence, so their recorded hashes were not independently checked against transferred image bytes. The images can be regenerated using the saved code and inputs.

## Evidence

Files are under results/report_regeneration/cluster-20261204-fortran/:

- environment.txt: recorded node, timestamp and numerical-package versions.
- check_output.txt and check_exit_code.txt: complete integration-check log and exit status.
- regeneration_output.txt and regeneration_exit_code.txt: normal build log and exit status.
- manifest.json: input/code hashes, versions and generated paths.
- generated_files.json: source ZIP checksum and checksums for every generated file.
- INDEX.md: unmodified snapshot of the generated index. Its relative image/table links refer to the full generated directory; this evidence-only folder does not contain those assets. To browse working links, open INDEX.md in a newly generated report folder.

The ZIP checksum identifies the uploaded archive. The tested implementation was committed as c2f7edc; a ZIP has no Git history, so commit identity is supplied by the recorded preparation steps, not inferred from a Git checkout on the cluster. Absolute paths in the logs identify temporary build folders or my cluster workspace; those paths need not exist on another machine.

## Commands and thread limits

I used:

```bash
export PATH=/data/software/envs/ospc/bin:$PATH
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
```

I redirected each command's full stdout/stderr to its evidence log and saved its exit status immediately afterwards. The source archive was extracted into ~/report_regeneration_check. The normal command wrote ~/report_regeneration_check/report_generated; the integration check used a temporary directory.

For another test, use a fresh extraction and run the two commands above. If the normal output already exists, choose a fresh destination with --output. Keep evidence logs outside results/archive while running the check so live log writes cannot affect the source-evidence preservation check.

## Scope and next action

This verification covers the saved experiments supported by the current regeneration recipe. It does not complete the teammates' future strong-scaling rerun, pinning or overhead experiments. When those results arrive, I need to update the recipe and rerun this check against the assets selected for the final report. No claim is made that the final report or all future repository outputs are already covered.

## Assistance

ChatGPT helped prepare the verification commands, inspect the evidence and draft this account. I ran both commands from my own university cluster account and supplied the saved logs and metadata. This supplements my section in AI_ACKNOWLEDGEMENT.md.
