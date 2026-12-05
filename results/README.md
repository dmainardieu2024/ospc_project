# Results — start here

Each folder holds the saved evidence of one experiment; the linked document explains it.

| Folder | Question | Write-up |
|---|---|---|
| [strong_scaling](strong_scaling/) | How much faster is the full-size calculation with more workers? Main performance result (jobs 30691 and 31181). | [README](../README.md) |
| [one_cpu_baseline](one_cpu_baseline/) | Does one CPU take over ten minutes? How much memory? Also the full-size crisis-model risk summary (job 30375). | [README](one_cpu_baseline/README.md) |
| [mathematical_check](mathematical_check/) | Does a simple known-answer model give the expected result? (job 30985) | [NORMAL_VALIDATION.md](../docs/NORMAL_VALIDATION.md) |
| [teammate_reproduction](teammate_reproduction/) | Can another teammate run the shared work? | [REPRODUCTION.md](../docs/REPRODUCTION.md) |
| [shared_memory](shared_memory/) | Does writing results into shared memory remove the cost of sending them back from worker processes? (job 31751) | [SHARED_MEMORY.md](../docs/SHARED_MEMORY.md) |
| [profiling](profiling/) | Where does the sequential program spend its time? (job 38554) | [PROFILING.md](../docs/PROFILING.md) |
| [characterization](characterization/) | How much time goes to system calls? (job 38560) | [PROFILING.md](../docs/PROFILING.md) |
| [amdahl](amdahl/) | What speedup does Amdahl's law predict from the profiled serial fraction, and how does it compare with the measured speedup? | [PROFILING.md](../docs/PROFILING.md) |
| [financial_comparison](financial_comparison/) | How much worse are monthly drawdowns when the market can enter a crisis? (jobs 38558 and 30375) | [FINANCIAL_RESULTS.md](../docs/FINANCIAL_RESULTS.md) |
| [weak_scaling](weak_scaling/) | Does the run time stay flat when every worker always gets the same work? (job 38586) | [WEAK_SCALING.md](../docs/WEAK_SCALING.md) |
| [pinning](pinning/) | Does fixing each worker to its own physical core reduce the loss at 32 workers? (job 42908) | [WEAK_SCALING.md](../docs/WEAK_SCALING.md), Section 7 |
| [sampling_variation](sampling_variation/) | How much do the risk measures change with the random seed? (job 32103) | [SAMPLING_VARIATION.md](../docs/SAMPLING_VARIATION.md) |
| [parameter_sensitivity](parameter_sensitivity/) | How much do they change when a crisis setting moves by ±20%? (job 32422) | [PARAMETER_SENSITIVITY.md](../docs/PARAMETER_SENSITIVITY.md) |
| [report_regeneration](report_regeneration/) | Do the report tables and figures rebuild from the saved evidence on the cluster? | [CLUSTER_REGENERATION.md](../docs/CLUSTER_REGENERATION.md) |

Earlier 2.1-million-month scaling is preserved in [archive](../archive/preliminary_scaling/). The single-allocation strong-scaling rerun (job 42887) is still running and will get its own folder.
