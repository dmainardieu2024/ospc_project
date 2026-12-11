"""Integration check of saved-evidence regeneration; no simulations."""
import csv
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from calculations.regenerate_report import ROOT, timing_groups, validate_pinning, RECIPE, read_csv, bandwidth_summary, write_csv


def compare_csv(expected, actual):
    left=read_csv(expected)
    right=read_csv(actual)
    assert len(left)==len(right), (expected,'row count')
    for a,b in zip(left,right):
        assert a.keys()==b.keys(), (expected,'columns')
        for k,v in a.items():
            if k=='source':
                assert Path(v).name==Path(b[k]).name
                continue
            try: x,y=float(v),float(b[k])
            except ValueError: assert v==b[k],(expected,k,v,b[k])
            else:
                assert math.isfinite(x) and math.isfinite(y)
                assert math.isclose(x,y,rel_tol=1e-10,abs_tol=1e-12),(expected,k,x,y)


def main():
    raw={p:hashlib.sha256(p.read_bytes()).hexdigest()
         for folder in ['results','archive'] for p in (ROOT/folder).rglob('*') if p.is_file()}
    with TemporaryDirectory() as temp:
        out=Path(temp)/'build'
        subprocess.run([sys.executable,'-m','calculations.regenerate_report','--output',str(out)],cwd=ROOT,check=True)
        assert json.loads((out/'manifest.json').read_text())['status']=='completed'
        assert len(list(out.rglob('*.png')))==len(RECIPE)+2 and len(list(out.rglob('*.pdf')))==len(RECIPE)+2
        pinning = out/'experiments/pinning'
        assert (pinning/'figures/pinning.png').exists()
        assert (pinning/'figures/pinning.pdf').exists()
        summary = read_csv(pinning/'measurements/weak_scaling_summary.csv')
        assert len(summary)==13
        assert len(read_csv(pinning/'measurements/timings.csv'))==65
        assert {r['version'] for r in summary} == {'sequential','threads','threads-pinned',
            'processes','processes-pinned','shared','shared-pinned'}
        final=out/'experiments/final_strong_scaling'
        final_rows=read_csv(final/'measurements/timings.csv')
        final_meta=json.loads((final/'run_details/metadata.json').read_text())
        assert len(final_rows)==70 and len(read_csv(final/'measurements/scaling_summary.csv'))==14
        assert ('threads',64) in {tuple(c) for c in final_meta['expected_configurations']}
        assert (final/'figures/strong_scaling.png').exists()
        assert len(read_csv(out/'experiments/memory_bandwidth/measurements/bandwidth.csv'))==60
        assert (out/'experiments/memory_bandwidth/figures/memory_bandwidth.png').exists()
        main_amdahl=read_csv(out/'experiments/amdahl/amdahl_estimates.csv')
        assert len(main_amdahl)==12 and any(r['version']=='threads' and r['workers']=='64' for r in main_amdahl)
        assert any(r['version']=='shared' for r in main_amdahl)
        compare_csv(ROOT/'results/amdahl_final/job-43128/amdahl_estimates.csv',out/'experiments/amdahl/amdahl_estimates.csv')
        assert 'final_strong_scaling' in json.loads((out/'experiments/amdahl/profile_serial_fraction.json').read_text())['scaling_source']
        # Validate single-allocation plot safeguards using only staged copies.
        for fault in ['missing_configuration','mixed_job','restarted_allocation']:
            bad_rows=[dict(r) for r in final_rows]; bad_meta=dict(final_meta)
            if fault=='missing_configuration': bad_rows=[r for r in bad_rows if r['version']!='shared']
            if fault=='mixed_job': bad_rows[0]['slurm_job_id']='different'
            if fault=='restarted_allocation': bad_meta['slurm_restart_count']=1
            write_csv(final/'measurements/timings.csv',bad_rows)
            (final/'run_details/metadata.json').write_text(json.dumps(bad_meta))
            check=subprocess.run([sys.executable,'-m','calculations.plot_final_scaling',str(final)],cwd=ROOT,
                                  stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            assert check.returncode!=0, fault
        write_csv(final/'measurements/timings.csv',final_rows)
        (final/'run_details/metadata.json').write_text(json.dumps(final_meta))
        for path in [p for folder in ['results','archive/preliminary_scaling'] for p in (ROOT/folder).rglob('*.csv')]:
            actual=out/'tables'/path.relative_to(ROOT)
            assert actual.with_suffix('.md').exists()
            compare_csv(path,actual)
        assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in raw.items())
        before=(out/'INDEX.md').read_bytes()
        failed=subprocess.run([sys.executable,'-m','calculations.regenerate_report','--output',str(out)],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        assert failed.returncode!=0 and (out/'INDEX.md').read_bytes()==before
    meta={'status':'completed','methods':['threads'],'workers':[1],'repeats':1}
    valid=[dict(version='sequential',workers='1',correct='True',elapsed_seconds='1',repetition='1'),
           dict(version='threads',workers='1',correct='True',elapsed_seconds='1',repetition='1')]
    for bad in [valid[:-1],[dict(valid[0],correct='False'),valid[1]], [valid[0],dict(valid[1],elapsed_seconds='nan')]]:
        try: timing_groups(bad,meta)
        except ValueError: pass
        else: raise AssertionError('Invalid timing evidence accepted')
    pin = ROOT/'results/pinning/job-42908'
    rows=read_csv(pin/'measurements/timings.csv')
    metadata=json.loads((pin/'run_details/metadata.json').read_text())
    validate_pinning(timing_groups(rows,metadata),metadata)
    # Missing placement, an incorrect run and duplicate worker CPUs must be rejected.
    incomplete=[r for r in rows if r['version']!='threads-pinned']
    bad_result=[dict(r) for r in rows]; bad_result[0]['correct']='False'
    bad_cpus=[dict(r) for r in rows]
    row=next(r for r in bad_cpus if r['version']=='threads-pinned' and r['workers']=='32')
    cpus=row['worker_cpus'].split(); cpus[-1]=cpus[0]; row['worker_cpus']=' '.join(cpus)
    bad_digest=[dict(r) for r in rows]; bad_digest[0]['result_digest']='different'
    for invalid in [incomplete,bad_result,bad_cpus,bad_digest]:
        try: validate_pinning(timing_groups(invalid,metadata),metadata)
        except ValueError: pass
        else: raise AssertionError('Invalid pinning evidence accepted')
    band=ROOT/'results/memory_bandwidth/job-43891'
    band_rows=read_csv(band/'measurements/bandwidth.csv')
    band_meta=json.loads((band/'run_details/metadata.json').read_text())
    assert len(bandwidth_summary(band_rows,band_meta))==12
    for fault in ['missing_kernel','bad_rate','mixed_job','duplicate_cpu']:
        bad=[dict(r) for r in band_rows]
        if fault=='missing_kernel': bad=[r for r in bad if r['kernel']!='triad']
        if fault=='bad_rate': bad[0]['total_gb_per_s']='nan'
        if fault=='mixed_job': bad[0]['slurm_job_id']='different'
        if fault=='duplicate_cpu':
            row=next(r for r in bad if r['workers']=='32')
            cpus=row['worker_cpus'].split();cpus[-1]=cpus[0];row['worker_cpus']=' '.join(cpus)
        try: bandwidth_summary(bad,band_meta)
        except ValueError: pass
        else: raise AssertionError('Invalid bandwidth evidence accepted')
    print('PASS: saved CSVs match rebuilt tables; nine figure pairs; final scaling 70 runs/14 configurations; bandwidth 60 runs/12 configurations; final Amdahl includes shared memory and 64 threads; evidence unchanged; invalid evidence and existing outputs rejected.')


if __name__=='__main__': main()
