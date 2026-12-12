"""Validate saved final runs and print their separate timing comparison. No simulation."""
import csv
import json
import math
from pathlib import Path
from statistics import median

EXPECTED = {('sequential', 1)} | {('threads', n) for n in (1, 2, 4, 8, 16, 32, 64)} | {
    (method, n) for method in ('processes', 'shared') for n in (8, 16, 32)
}
ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_run(job, node):
    folder = ROOT / 'results' / 'final_strong_scaling' / f'job-{job}'
    meta = json.loads((folder / 'run_details/metadata.json').read_text())
    require(meta['status'] == 'completed' and meta['slurm_restart_count'] == 0,
            f'{job}: incomplete or restarted')
    require(meta['node'] == node and str(meta['slurm_job_id']) == job, f'{job}: allocation mismatch')
    require({tuple(x) for x in meta['expected_configurations']} == EXPECTED, f'{job}: grid mismatch')
    require(meta['repeats'] == 5, f'{job}: repeat count mismatch')
    with (folder / 'measurements/timings.csv').open(newline='') as handle:
        rows = list(csv.DictReader(handle))
    require(len(rows) == 70, f'{job}: expected 70 measurements')
    groups, seen = {}, set()
    for row in rows:
        key = row['version'], int(row['workers'])
        identity = key, int(row['repetition'])
        require(key in EXPECTED and identity not in seen and 1 <= identity[1] <= 5,
                f'{job}: unexpected or duplicate repetition')
        seen.add(identity)
        require(row['node'] == node and row['slurm_job_id'] == job, f'{job}: mixed allocation')
        require(row['correct'] == 'True' and row['result_digest'] == meta['reference_digest'],
                f'{job}: incorrect result')
        for field, value in (('problem_size', meta['scenarios']), ('assets', meta['settings']['assets']),
                             ('days', meta['settings']['days']), ('batch_size', meta['batch_size']),
                             ('seed', meta['seed'])):
            require(int(row[field]) == value, f'{job}: {field} mismatch')
        seconds = float(row['elapsed_seconds'])
        require(math.isfinite(seconds) and seconds > 0, f'{job}: invalid time')
        groups.setdefault(key, []).append(seconds)
    require(set(groups) == EXPECTED and all(len(v) == 5 for v in groups.values()),
            f'{job}: missing configurations')
    summaries = {key: (median(values), min(values), max(values)) for key, values in groups.items()}
    with (folder / 'measurements/scaling_summary.csv').open(newline='') as handle:
        saved = list(csv.DictReader(handle))
    require(len(saved) == 14 and len({(r['version'], int(r['workers'])) for r in saved}) == 14,
            f'{job}: duplicate or missing summaries')
    baseline = summaries['sequential', 1][0]
    for row in saved:
        key = row['version'], int(row['workers'])
        require(key in summaries and int(row['repeats']) == 5, f'{job}: invalid summary')
        values = (*summaries[key], baseline / summaries[key][0], baseline / summaries[key][0] / key[1])
        for field, value in zip(('median_seconds', 'min_seconds', 'max_seconds',
                                 'speedup_vs_sequential', 'efficiency_vs_sequential'), values):
            require(math.isclose(float(row[field]), value, rel_tol=1e-10), f'{job}: stale {field}')
    topology = {}
    for line in meta['cpu_topology_lscpu'].splitlines():
        if line and not line.startswith('#'):
            cpu, core, socket = map(int, line.split(','))
            topology[cpu] = core, socket
    allowed = meta['allowed_logical_cpus']
    require(len(allowed) == len(set(allowed)) == 64 and all(cpu in topology for cpu in allowed),
            f'{job}: invalid or unmapped CPU allocation')
    require(len({topology[cpu] for cpu in allowed}) == 32, f'{job}: expected 32 physical cores')
    sockets = sorted({topology[cpu][1] for cpu in allowed})
    return meta, summaries, sockets


def main():
    h, hs, hsocket = load_run('43128', 'haskell')
    f, fs, fsocket = load_run('42887', 'fortran')
    for key in ('model', 'settings', 'scenarios', 'batch_size', 'seed', 'worker_grid', 'repeats',
                'python_version', 'numpy_version', 'source_sha256', 'reference_digest', 'timing_boundary'):
        require(h[key] == f[key], f'Runs differ in {key}')
    print('| Method | Workers | Haskell 43128: median (min–max), s | Fortran 42887: median (min–max), s | Fortran / haskell | Ranges overlap? |')
    print('|---|---:|---:|---:|---:|:---:|')
    order = {'sequential': 0, 'threads': 1, 'processes': 2, 'shared': 3}
    for key in sorted(EXPECTED, key=lambda x: (order[x[0]], x[1])):
        a, b = hs[key], fs[key]
        overlap = max(a[1], b[1]) <= min(a[2], b[2])
        print(f'| {key[0]} | {key[1]} | {a[0]:.2f} ({a[1]:.2f}–{a[2]:.2f}) | '
              f'{b[0]:.2f} ({b[1]:.2f}–{b[2]:.2f}) | {b[0]/a[0]:.3f} | {"Yes" if overlap else "No"} |')
    print(f'\nVerified: 70 correct measurements per job; identical workload, recorded source hashes, '
          f'Python/NumPy versions and output digest. Haskell allocation sockets: {hsocket}; '
          f'fortran allocation sockets: {fsocket}. Each used 64 logical CPUs on 32 physical cores.')
    print('Ratios below 1 mean fortran was faster. Range overlap is descriptive, not a significance test. '
          'Keep allocations separate; each speedup uses its own sequential baseline.')


if __name__ == '__main__':
    main()
