"""Integration check of saved-evidence regeneration; no simulations."""
import csv
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from calculations.regenerate_report import ROOT, timing_groups, validate_pinning, RECIPE, read_csv


def compare_csv(expected, actual):
    with expected.open(newline='') as f: left=list(csv.DictReader(f))
    with actual.open(newline='') as f: right=list(csv.DictReader(f))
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
    print('PASS: saved CSVs match rebuilt tables; seven figure pairs; 65 pinning runs kept in 13 configurations; evidence unchanged; invalid timings/placements/digests and existing outputs rejected.')


if __name__=='__main__': main()
