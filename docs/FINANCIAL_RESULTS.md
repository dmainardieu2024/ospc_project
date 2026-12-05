# Normal versus crisis: full-size financial comparison

Diego Alfaro — 5 December 2026

## Purpose

The project asks how much worse a month can get for a EUR 100,000 buy-and-hold portfolio of 50 stocks when the market can enter a persistent crisis state. This document compares the two models at full size, 64 million simulated months each, using the three risk measures defined in the README: the 99th-percentile maximum drawdown, the average of the worst 1% of drawdowns, and the frequency of drawdowns above 20%.

All inputs are illustrative assumptions, not a calibration to historical data. The results describe this model, not real markets.

## What was compared

| | Normal model | Crisis model |
|---|---|---|
| Job (account) | 38558 (pc09) | 30375 (one-CPU baseline) |
| Node | haskell | haskell |
| Months simulated | 64,000,000 | 64,000,000 |
| Seed, batch size | 20261115, 4,096 | 20261115, 4,096 |
| Model settings | identical (checked) | identical (checked) |
| Evidence | `results/financial_comparison/job-38558/` | `results/one_cpu_baseline/measurements/crisis_summary.json` |

`calculations/financial_comparison.py` reads the two summaries and refuses to compare them unless the scenario count, seed, batch size and every model setting match. Both runs used NumPy 2.5.4.

The two models run the same code. The only difference is whether the daily crisis switch is active: in the normal model it never turns on, so every day uses the normal mean (0.0002), volatility (0.012) and correlation (0.25). In the crisis model a normal day enters crisis with probability 1% and a crisis day returns to normal with probability 20%; crisis days use a mean of -0.005, volatility of 0.035 and correlation of 0.80.

## Results

| Measure | Normal | Crisis | Difference |
|---|---:|---:|---:|
| 99th-percentile maximum drawdown | 6.50% | 15.40% | +8.90 pp (2.37×) |
| Average drawdown in the worst 1% (640,000 months) | 7.26% | 19.19% | +11.94 pp (2.64×) |
| Months with drawdown above 20% | 0 (0.000%) | 198,065 (0.309%) | |
| Months containing at least one crisis day | 0.00% | 18.20% | |

pp = percentage points. The figure is `results/financial_comparison/financial_comparison.png` (PDF alongside); the exact values are in `results/financial_comparison/financial_comparison.csv`.

A maximum drawdown is the largest fall from the month's running peak, measured as a fraction of that peak. A 15.40% drawdown therefore means the portfolio fell 15.40% below the highest value it had reached earlier in the same month.

## Interpretation

- **The crisis state more than doubles the tail risk.** One month in a hundred loses at least 6.50% from its peak in the normal model and at least 15.40% in the crisis model. The worst 1% of months lose 7.26% on average in the normal model and 19.19% in the crisis model.
- **The gap grows further into the tail.** The ratio is 2.37 at the 99th percentile and 2.64 for the worst-1% average, so the crisis model does not just shift the distribution; it stretches its extreme end.
- **Drops above 20% come only from the crisis model.** It produced 198,065 such months (about 3 in 1,000); the normal model produced none in 64 million.
- **All of the difference comes from months that contain crisis days.** Both models draw the same random numbers for a given seed and batch (see the comment in `simulate_batch`). A month in which the crisis model never enters crisis therefore uses exactly the same inputs and parameters as in the normal model, and follows the same path. The 81.80% of months without a crisis day are identical in both runs; the difference comes from the other 18.20%, about 11.65 million months. This follows from the code; we did not save per-month arrays to check it directly.
- **The difference is far larger than the sampling noise we measured.** In Leo's sampling-variation experiment (job 32103, five seeds of 262,144 months), the 99th percentile varied with a sample standard deviation of 0.02 pp in the normal model and 0.05 pp in the crisis model, against a gap of 8.90 pp here. The full-size 99th-percentile and worst-1% values for both models also fall inside the ranges across those five seeds.

## What this does not show

- **No single cause.** On a crisis day the mean, volatility and correlation all change together, so this comparison cannot say how much each contributes. Leo's parameter-sensitivity experiment (job 32422) changes them one at a time.
- **No zero probability.** No normal-model month exceeded 20% in this sample. That does not mean such a month is impossible under the normal model.
- **No confidence interval.** Each model was run once at full size with one seed. The across-seed spread cited above comes from a smaller experiment and is descriptive only.
- **No runtime comparison.** The normal run took 814.28 s of computation and the crisis run 799.94 s, but they ran on different days under different node load (load averages at summary of 3.07 versus 4.92 over one minute). These timings are not evidence that one model is faster.

## Reproduction

From the repository root on the cluster:

```bash
sbatch calculations/jobs/normal_comparison.slurm    # about 14 minutes; job 38558 took 13:40
python -m calculations.financial_comparison \
    --normal results/financial_comparison/job-<JOBID>/measurements/normal_summary.json
```

The job runs the normal model on one pinned logical CPU with the same settings as the crisis baseline. The second command only reads the saved summaries; it does not simulate. Large `.npy` arrays written by the job are not committed.

## Files

- `calculations/jobs/normal_comparison.slurm`: full-size normal-model job.
- `calculations/financial_comparison.py`: workload check, comparison table and figure.
- `results/financial_comparison/job-38558/measurements/normal_summary.json`: normal-model summary.
- `results/financial_comparison/job-38558/run_details/`: Slurm output, `/usr/bin/time -v` resources and job status (COMPLETED, exit code 0:0).
- `results/one_cpu_baseline/measurements/crisis_summary.json`: crisis-model summary from job 30375.
- `results/financial_comparison/financial_comparison.{csv,png,pdf}`: comparison outputs.

## AI acknowledgement

This part of the project was developed with the help of Claude (Anthropic), used as a step-by-step guide. Claude wrote `calculations/financial_comparison.py`, explained the outputs and drafted this document from the saved results. Diego Alfaro ran job 38558 from his own account (pc09), verified the outputs and made all commits. All numbers were checked against the files listed above.
