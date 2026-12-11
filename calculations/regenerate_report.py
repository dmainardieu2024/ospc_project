"""Rebuild report assets from saved evidence only; never submit or run simulations."""
import argparse
import csv
import hashlib
import json
import math
import platform
import pstats
import shutil
import statistics as st
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECIPE = {
    'strong_scaling': 'results/strong_scaling',  # historical resumed experiment
    'final_strong_scaling': 'results/final_strong_scaling/job-43128',
    'shared_memory': 'results/shared_memory/job-31751',
    'preliminary_scaling': 'archive/preliminary_scaling',
    'weak_scaling': 'results/weak_scaling/job-38586',
    'pinning': 'results/pinning/job-42908',
    'memory_bandwidth': 'results/memory_bandwidth/job-43891',
}


def read_csv(path):
    with path.open(newline='') as f:
        lines = list(f)
    # lscpu --parse writes comments before its column header. Keep the saved
    # file intact and normalise only the in-memory table representation.
    if any(line.strip() == '# CPU,Core,Socket' for line in lines):
        lines = ['CPU,Core,Socket\n'] + [line for line in lines if line.strip() and not line.startswith('#')]
    return list(csv.DictReader(lines))


def write_csv(path, rows):
    if not rows:
        raise ValueError(f'No rows for {path}')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def timing_groups(rows, metadata):
    if metadata.get('status') != 'completed':
        raise ValueError('Timing metadata must say completed')
    groups = defaultdict(list)
    for r in rows:
        if r['correct'] != 'True':
            raise ValueError('Incorrect timing result')
        value = float(r['elapsed_seconds'])
        if not math.isfinite(value) or value <= 0:
            raise ValueError('Timing must be finite and positive')
        groups[(r['version'], int(r['workers']))].append(r)
    workers = metadata.get('workers') or [int(n) for n in metadata['problem_sizes']]
    placements = metadata.get('placements', ['unpinned'])
    if not placements or any(p not in {'unpinned','pinned'} for p in placements):
        raise ValueError('Unknown worker placement')
    versions = [m + ('-pinned' if p == 'pinned' else '')
                for m in metadata['methods'] for p in placements]
    expected = ({tuple(c) for c in metadata['expected_configurations']}
                if 'expected_configurations' in metadata else
                {(m, n) for m in versions for n in workers} | {('sequential', 1)})
    if set(groups) != expected or any(len(v) != metadata['repeats'] for v in groups.values()):
        raise ValueError('Missing configurations or repetitions')
    for key, group in groups.items():
        if {int(r['repetition']) for r in group} != set(range(1, metadata['repeats']+1)):
            raise ValueError(f'Duplicate repetition: {key}')
    return groups


def weak_summary(groups):
    med = {key: {phase: st.median(float(r[phase]) for r in group)
            for phase in ['elapsed_seconds','pool_start_seconds','compute_seconds','shutdown_seconds']}
           for key, group in groups.items()}
    result = []
    for (method, n), m in sorted(med.items()):
        group = groups[(method,n)]
        elapsed = [float(r['elapsed_seconds']) for r in group]
        one = med[(method,1)]
        result.append(dict(version=method, workers=n, problem_size=int(group[0]['problem_size']),
            repeats=len(group), median_elapsed_seconds=m['elapsed_seconds'],
            min_elapsed_seconds=min(elapsed), max_elapsed_seconds=max(elapsed),
            median_pool_start_seconds=m['pool_start_seconds'], median_compute_seconds=m['compute_seconds'],
            median_shutdown_seconds=m['shutdown_seconds'],
            weak_efficiency_elapsed=one['elapsed_seconds']/m['elapsed_seconds'],
            weak_efficiency_compute=one['compute_seconds']/m['compute_seconds']))
    return result


def validate_pinning(groups, metadata):
    """Check saved worker placement and matching outputs, without running workers."""
    topology = {}
    for line in metadata['cpu_topology_lscpu'].splitlines():
        if line and not line.startswith('#'):
            cpu, core, socket = map(int, line.split(','))
            topology[cpu] = (socket, core)
    digests = defaultdict(set)
    for (method, n), group in groups.items():
        for row in group:
            digests[int(row['problem_size'])].add(row['result_digest'])
            if method.endswith('-pinned'):
                cpus = [int(cpu) for cpu in row['worker_cpus'].split()]
                if (len(cpus) != n or len(set(cpus)) != n or
                    set(cpus) != set(metadata['pin_cpus'][:n]) or
                    not set(cpus) <= set(metadata['allowed_logical_cpus']) or
                    len({topology[cpu] for cpu in cpus}) != n):
                    raise ValueError('Pinned worker CPUs do not identify distinct allocated physical cores')
    if any(len(values) != 1 for values in digests.values()):
        raise ValueError('Pinning result digests disagree at the same problem size')


def plot_pinning(summary, metadata, directory):
    """Keep placement explicit; compare only measurements within this job."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    colors = {'threads':'#2878B5','processes':'#D46A28','shared':'#3A9A5B'}
    names = {'threads':'Threads','processes':'Processes','shared':'Shared memory'}
    workers = sorted(int(n) for n in metadata['problem_sizes'])
    fig, axes = plt.subplots(1, len(workers), figsize=(6*len(workers),4.8), squeeze=False)
    for ax, n in zip(axes[0], workers):
        for offset, pinned in [(-0.18,False),(0.18,True)]:
            versions = [m + ('-pinned' if pinned else '') for m in metadata['methods']]
            rows = [next(r for r in summary if r['version']==v and int(r['workers'])==n) for v in versions]
            medians = [float(r['median_elapsed_seconds']) for r in rows]
            errors = [[m-float(r['min_elapsed_seconds']) for m,r in zip(medians,rows)],
                      [float(r['max_elapsed_seconds'])-m for m,r in zip(medians,rows)]]
            bars = ax.bar([i+offset for i in range(len(rows))],medians,width=.34,
                color=[colors[m] for m in metadata['methods']],
                alpha=1 if pinned else .45, hatch='//' if pinned else '',
                label='Pinned: one worker per core' if pinned else 'Unpinned',
                yerr=errors,capsize=3)
            ax.bar_label(bars,fmt='%.2f',padding=3,fontsize=8)
        ax.set_xticks(range(len(metadata['methods'])),[names[m] for m in metadata['methods']])
        ax.set_title(f'{n} worker(s); {metadata["months_per_worker"]*n:,} months')
        ax.set_ylabel('Total elapsed time (seconds)')
        ax.set_ylim(0,ax.get_ylim()[1]*1.18)
        ax.grid(axis='y',alpha=.2); ax.set_axisbelow(True)
        ax.legend(fontsize=8,loc='upper left')
    fig.suptitle(f'Worker pinning: same-job comparison on {metadata["node"]}, job {metadata["slurm_job_id"]}')
    fig.text(.5,.015,f'{metadata["repeats"]} repetitions; bars show medians, error bars min–max. '
             'Elapsed time includes pool start, compute and shutdown.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.06,1,.93))
    figures = directory/'figures'; figures.mkdir(exist_ok=True)
    for suffix in ['png','pdf']:
        fig.savefig(figures/f'pinning.{suffix}',dpi=180)
    plt.close(fig)


def bandwidth_summary(rows, metadata):
    """Validate saved bandwidth evidence and recompute its descriptive summary."""
    if metadata.get('status') != 'completed':
        raise ValueError('Bandwidth experiment is incomplete')
    groups = defaultdict(list)
    expected = {(kernel, n) for kernel in metadata['kernels'] for n in metadata['workers']}
    for r in rows:
        kernel, n = r['kernel'], int(r['workers'])
        if (kernel,n) not in expected or r['correct'] != 'True':
            raise ValueError('Unexpected or incorrect bandwidth configuration')
        if r['node'] != metadata['node'] or r['slurm_job_id'] != str(metadata['slurm_job_id']):
            raise ValueError('Mixed bandwidth nodes or jobs')
        for field in ['total_gb_per_s','window_seconds']:
            if not math.isfinite(float(r[field])) or float(r[field]) <= 0:
                raise ValueError('Bandwidth rates and durations must be finite and positive')
        settings = metadata['kernels'][kernel]
        if any(int(r[k]) != settings[k] for k in ['elements_per_array','iterations']):
            raise ValueError('Bandwidth kernel settings differ')
        cpus = [int(x) for x in r['worker_cpus'].split()]
        sockets = [int(x) for x in r['worker_sockets'].split()]
        if (len(cpus)!=n or len(set(cpus))!=n or set(cpus)!=set(metadata['pin_cpus'][:n])
                or sockets!=metadata['pin_cpu_sockets'][:n]):
            raise ValueError('Bandwidth worker placement differs')
        # Rate counts all workers over their common elapsed window.
        expected_rate = (n * settings['elements_per_array'] * settings['iterations']
                         * metadata['bytes_counted_per_element_and_iteration']
                         / float(r['window_seconds']) / 1e9)
        if not math.isclose(float(r['total_gb_per_s']), expected_rate, rel_tol=1e-10):
            raise ValueError('Bandwidth byte-rate calculation differs')
        groups[(kernel,n)].append(r)
    if set(groups) != expected or any(len(g)!=metadata['repeats'] for g in groups.values()):
        raise ValueError('Missing bandwidth configurations or repetitions')
    for group in groups.values():
        if {int(r['repetition']) for r in group} != set(range(1,metadata['repeats']+1)):
            raise ValueError('Duplicate or missing bandwidth repetition')
    one = {k:st.median(float(r['total_gb_per_s']) for r in g) for (k,n),g in groups.items() if n==1}
    result=[]
    for (kernel,n), group in sorted(groups.items()):
        values=[float(r['total_gb_per_s']) for r in group]; median=st.median(values)
        result.append(dict(kernel=kernel,workers=n,repeats=len(group),
            median_total_gb_per_s=median,min_total_gb_per_s=min(values),max_total_gb_per_s=max(values),
            median_gb_per_s_per_worker=median/n,efficiency_vs_one_worker=median/(n*one[kernel]),
            median_stream_equivalent_gb_per_s=median*metadata['stream_equivalent_factor']))
    return result


def markdown_table(path):
    rows = read_csv(path)
    fields = list(rows[0])
    def escape(v):
        return str(v).replace('|', '\\|').replace('\n',' ')
    lines = ['| ' + ' | '.join(fields) + ' |', '| ' + ' | '.join(['---']*len(fields)) + ' |']
    lines += ['| ' + ' | '.join(escape(r[k]) for k in fields) + ' |' for r in rows]
    path.with_suffix('.md').write_text('\n'.join(lines)+'\n')


def run_module(module, *args):
    subprocess.run([sys.executable,'-m',module,*map(str,args)], cwd=ROOT, check=True)


def rebuild(output):
    # Inputs include CSV observations plus the JSON/profiler/text evidence needed
    # for workload provenance, resource tables and cProfile. They are never modified.
    inputs = sorted(p for folder in ['results','archive/preliminary_scaling']
                    for p in (ROOT/folder).rglob('*')
                    if p.is_file() and p.suffix in {'.csv','.json','.txt','.out','.pstats'})
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    sources = []
    for label, relative in RECIPE.items():
        src = ROOT/relative
        dest = output/'experiments'/label
        datafile = 'bandwidth.csv' if label == 'memory_bandwidth' else 'timings.csv'
        for name in [f'measurements/{datafile}','run_details/metadata.json']:
            target = dest/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src/name,target)
        metadata = json.loads((dest/'run_details/metadata.json').read_text())
        rows = read_csv(dest/'measurements'/datafile)
        if label == 'memory_bandwidth':
            write_csv(dest/'measurements/bandwidth_summary.csv', bandwidth_summary(rows, metadata))
            run_module('calculations.plot_bandwidth', dest, '--compare', output/'experiments/final_strong_scaling')
            sources.append((label, relative))
            continue
        groups = timing_groups(rows, metadata)
        if label in {'weak_scaling', 'pinning'}:
            for (method,n), group in groups.items():
                if any(int(r['problem_size']) != metadata['months_per_worker']*n for r in group):
                    raise ValueError('Weak-scaling workload mismatch')
            write_csv(dest/'measurements/weak_scaling_summary.csv', weak_summary(groups))
            if label == 'pinning':
                validate_pinning(groups, metadata)
                plot_pinning(read_csv(dest/'measurements/weak_scaling_summary.csv'), metadata, dest)
            else:
                run_module('calculations.plot_weak_scaling',dest)
        else:
            plotter = 'calculations.plot_final_scaling' if label == 'final_strong_scaling' else 'calculations.plot_scaling'
            run_module(plotter,dest)
        sources.append((label,relative))
    normal = ROOT/'results/financial_comparison/job-38558/measurements/normal_summary.json'
    crisis = ROOT/'results/one_cpu_baseline/measurements/crisis_summary.json'
    run_module('calculations.financial_comparison','--normal',normal,'--crisis',crisis,
               '--output',output/'experiments/financial_comparison')
    run_module('calculations.amdahl', '--profile',ROOT/'results/profiling/job-38554/run_details/baseline.pstats',
               '--scaling',output/'experiments/final_strong_scaling/measurements/scaling_summary.csv',
               '--output',output/'experiments/amdahl')
    # Preserve the historical Amdahl table under its own generated label.
    run_module('calculations.amdahl', '--profile',ROOT/'results/profiling/job-38554/run_details/baseline.pstats',
               '--scaling',output/'experiments/strong_scaling/measurements/scaling_summary.csv',
               '--output',output/'experiments/amdahl_historical')
    # Every committed CSV gets a readable table, including raw timings and example
    # paths. Derived experiment summaries above are rebuilt from raw timings.
    for p in inputs:
        if p.suffix == '.csv':
            rows = read_csv(p)
            if not rows:
                raise ValueError(f'Empty CSV: {p}')
            write_csv(output/'tables'/p.relative_to(ROOT),rows)
    # Use rebuilt derived tables in the source-shaped table catalogue as well.
    for label, relative in RECIPE.items():
        summary_name = ('bandwidth_summary.csv' if label == 'memory_bandwidth' else
                        'weak_scaling_summary.csv' if label in {'weak_scaling','pinning'} else 'scaling_summary.csv')
        write_csv(output/'tables'/relative/'measurements'/summary_name,
                  read_csv(output/'experiments'/label/'measurements'/summary_name))
    for label, filename in [('financial_comparison','financial_comparison.csv'),('amdahl','amdahl_estimates.csv')]:
        write_csv(output/'tables/results'/label/filename, read_csv(output/'experiments'/('amdahl_historical' if label=='amdahl' else label)/filename))
    write_csv(output/'tables/results/amdahl_final/job-43128/amdahl_estimates.csv',
              read_csv(output/'experiments/amdahl/amdahl_estimates.csv'))
    # Recalculate descriptive seed summaries rather than relying on copied summaries.
    for kind, job in [('sampling_variation','32103'),('parameter_sensitivity','32422')]:
        src = ROOT/f'results/{kind}/job-{job}/measurements/seed_estimates.csv'
        rows = read_csv(src)
        metrics = ['drawdown_99th_percentile','mean_drawdown_worst_one_percent',
                   'probability_drawdown_above_20_percent','fraction_months_with_crisis_days']
        result, paired = [], []
        key = 'model' if kind == 'sampling_variation' else 'case'
        baseline = {r['seed']:r for r in rows if r.get('case')=='baseline'}
        for name in dict.fromkeys(r[key] for r in rows):
            group = [r for r in rows if r[key]==name]
            if len(group)<3 or len({r['seed'] for r in group}) != len(group):
                raise ValueError('Insufficient or duplicate seed evidence')
            for metric in metrics:
                values = [float(r[metric])*100 for r in group]
                if kind == 'sampling_variation':
                    result.append(dict(model=name,metric=metric,seed_count=len(group),mean_percent=st.mean(values),
                        sample_sd_percentage_points=st.stdev(values),min_percent=min(values),
                        max_percent=max(values),range_percentage_points=max(values)-min(values)))
                else:
                    changes = [(float(r[metric])-float(baseline[r['seed']][metric]))*100 for r in group]
                    result.append(dict(case=name,metric=metric,seed_count=len(group),mean_percent=st.mean(values),
                        mean_paired_change_pp=st.mean(changes),sample_sd_paired_change_pp=st.stdev(changes),
                        min_paired_change_pp=min(changes),max_paired_change_pp=max(changes)))
                    if name!='baseline':
                        for r, value, change in zip(group,values,changes):
                            paired.append(dict(case=name,metric=metric,seed=r['seed'],
                                baseline_percent=float(baseline[r['seed']][metric])*100,
                                variant_percent=value,paired_change_pp=change))
        dest = output/'tables'/src.parent.relative_to(ROOT)
        write_csv(dest/('sampling_spread.csv' if kind=='sampling_variation' else 'sensitivity_summary.csv'),result)
        if paired:
            write_csv(dest/'paired_changes.csv',paired)
    # Machine-readable tables for evidence that was not saved as CSV.
    for p in inputs:
        if p.name.endswith('_summary.json') or p.name in {'profile_serial_fraction.json','baseline_verification.json'}:
            data = json.loads(p.read_text())
            scalar = [dict(field=k,value=v) for k,v in data.items() if not isinstance(v,(dict,list))]
            if scalar:
                write_csv(output/'tables'/p.relative_to(ROOT).with_suffix('.csv'),scalar)
        if p.name in {'resources.txt','resource_usage.txt','strace_summary.txt'}:
            # Keep full literal lines: no guesses about platform-specific time/strace formats.
            write_csv(output/'tables'/p.relative_to(ROOT).with_suffix('.csv'),
                      [dict(line=i,text=line) for i,line in enumerate(p.read_text().splitlines(),1)])
    profile = pstats.Stats(str(ROOT/'results/profiling/job-38554/run_details/baseline.pstats'))
    functions = [dict(file=k[0],line=k[1],function=k[2],primitive_calls=v[0],total_calls=v[1],
                      exclusive_seconds=v[2],cumulative_seconds=v[3]) for k,v in profile.stats.items()]
    for field in ['exclusive_seconds','cumulative_seconds']:
        write_csv(output/'tables/profiling'/f'top25_{field}.csv',sorted(functions,key=lambda r:r[field],reverse=True)[:25])
    # Main Amdahl figure uses the final, single-allocation result.
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax = plt.subplots(figsize=(7,4.5))
    rows = read_csv(output/'experiments/amdahl/amdahl_estimates.csv')
    colors = {'threads':'#2878B5','processes':'#D46A28','shared':'#3A9A5B'}
    for method in dict.fromkeys(r['version'] for r in rows):
        group = sorted([r for r in rows if r['version']==method],key=lambda r:int(r['workers']))
        ax.plot([int(r['workers']) for r in group],[float(r['measured_speedup']) for r in group],'o-',label=method, color=colors.get(method))
    group = sorted({int(r['workers']):float(r['amdahl_speedup_from_profile']) for r in rows}.items())
    ax.plot(*zip(*group),'k--',label='Amdahl: profile estimate')
    ax.set(xlabel='Workers',ylabel='Speed-up versus sequential',title='Profile prediction and final strong scaling (job 43128)')
    ax.set_xscale('log',base=2)
    ax.set_xticks([n for n,_ in group],[str(n) for n,_ in group])
    ax.legend(); ax.grid(alpha=.2)
    fig.text(.5,.015,'Measured: single-allocation job 43128; sequential profile estimate is diagnostic.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.05,1,1))
    for ext in ['png','pdf']:
        fig.savefig(output/'experiments/amdahl'/f'amdahl.{ext}',dpi=180)
    plt.close(fig)
    for p in sorted(output.rglob('*.csv')):
        markdown_table(p)
    if any(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h for p,h in hashes.items()):
        raise ValueError('Source evidence changed during regeneration')
    code = sorted((ROOT/'calculations').glob('*.py'))
    import numpy as np
    manifest = dict(status='completed',python=platform.python_version(),numpy=np.__version__,matplotlib=matplotlib.__version__,
        inputs_sha256=hashes,code_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in code},
        outputs=[str(p.relative_to(output)) for p in sorted(output.rglob('*')) if p.is_file()],
        recipes=dict(sources), main_strong_scaling='final_strong_scaling',
        amdahl_scaling_source=RECIPE['final_strong_scaling'],
        bandwidth_comparison_source=RECIPE['final_strong_scaling'],note='Saved evidence only. No simulations. CSV/JSON/text/profile inputs retained; original results untouched.')
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    figures=sorted(output.rglob('*.png'))
    tables=sorted(output.rglob('*.md'))
    lines=['# Regenerated report assets','','Generated from saved evidence only. See manifest.json for input hashes.',
        '','Main strong-scaling and Amdahl inputs: job 43128. Bandwidth: job 43891. Earlier scaling is historical.',
        '','Figures preserve original experiment labels and allocation limitations. Archived preliminary figures are labelled by their original plotter.',
        '','## Figures','']
    for p in figures:
        relative=p.relative_to(output).as_posix()
        lines += [f'### {p.parent.parent.name}',f'![{p.stem}]({relative})','']
    lines+=['## Tables','','All saved CSVs have a readable table. Experiment summaries are recalculated from raw timings;',
            'sampling and sensitivity summaries are recalculated from individual seed estimates.','']
    lines += [f'- [{p.relative_to(output)}]({p.relative_to(output).as_posix()})' for p in tables]
    (output/'INDEX.md').write_text('\n'.join(lines)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'report_generated')
    args=parser.parse_args()
    output=args.output.resolve()
    if output.exists():
        parser.error('Output exists; choose a fresh folder to preserve previous builds')
    if output==ROOT or ROOT in output.parents and output.relative_to(ROOT).parts[0] in {'results','archive','calculations','docs'}:
        parser.error('Output must not be inside source/evidence folders')
    output.mkdir(parents=True)
    try:
        rebuild(output)
    except Exception:
        (output/'FAILED.txt').write_text('Build failed. Do not use partial assets; inspect terminal error.\n')
        raise
    print(f'Completed: {output / "INDEX.md"}')


if __name__=='__main__':
    main()
