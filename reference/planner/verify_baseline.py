"""Rebuild the shipped analysis in a temporary folder using the current interpreter."""
import csv
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def run(*args):
    subprocess.run([sys.executable, *map(str, args)], cwd=ROOT, check=True,
                   env={**os.environ, 'PYTHONDONTWRITEBYTECODE':'1', 'PYTHONUTF8':'1'})


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def near(a, b):
    # cos() may differ in the last bit between C libraries. Nothing larger is accepted.
    if a == b:
        return True
    try:
        return abs(float(a) - float(b)) <= 1e-12
    except ValueError:
        return False


def same(actual, expected):
    a, b = rows(actual), rows(expected)
    ok = len(a) == len(b) and all(x.keys() == y.keys() and all(near(x[k], y[k]) for k in x) for x, y in zip(a, b))
    check(ok, 'CSV mismatch against ' + str(expected.relative_to(ROOT)))


def verify(tmp):
    run('-m', 'unittest', '-q')
    run('benchmark.py', tmp/'checks')
    for name in ('busy','quiet'):
        for f in ('zones.csv','observations.csv','tracks.csv','excluded.csv'):
            same(tmp/'checks'/name/f, ROOT/'checks'/name/f)
    same(tmp/'checks/trials.csv', ROOT/'checks/trials.csv')
    summary = json.loads((tmp/'checks/summary.json').read_text())
    check(summary == json.loads((ROOT/'checks/summary.json').read_text()), 'Benchmark changed')
    check(summary['cases']==[['busy_uniform',[2,3,4,5],[]],['quiet_cluster',[],[3]]], 'Location regression')
    check(summary['planted_hits_of_60']==60 and summary['no_hazard_trials_flagged_of_60']==2,'Trial counts')
    check(summary['duration_hits_of_40']['1.5']==0, 'Duration behaviour has changed')
    for cm,hits,p in [(60,2,.20),(45,3,.04),(75,1,1.)]:
        out=tmp/str(cm)
        run('noida.py','--out',out,*(['--threshold',str(cm/100)] if cm!=60 else []))
        same(out/'zones.csv',ROOT/'sensitivity'/f'{cm}cm.csv')
        z=rows(out/'zones.csv')[0]
        check((int(z['zone']),int(z['eligible_tracks']),int(z['all_shifts']),float(z['p_adjusted']))==(1,15,hits,p),'Sensitivity mismatch')
        if cm==60:
            for f in ('zones.csv','observations.csv','tracks.csv','excluded.csv'):
                same(out/f,ROOT/'noida'/f)
            audit=json.loads((out/'input_audit.json').read_text(encoding='utf8'))
            ids={r['track'] for r in rows(out/'tracks.csv') if r['kind']=='motorcycle'}
            obs=rows(out/'observations.csv')
            counts=Counter(r['track'] for r in obs)
            check((audit['source_rows'],audit['motorcycle_ids'],len(ids),len(counts),sum(n>=3 for n in counts.values()))==(14747,51,34,19,17),'Coverage changed')
            check({(r['track'],r['frame'],r['seconds']) for r in obs if r['status']=='shift_only'}=={('97','423','41.951'),('176','881','87.373')},'Replay keys changed')
    print('PASS | Reference tests, synthetic trials, Noida coverage, replay keys and three thresholds.')
    print('This checks repeatability only. No camera, interface or hazard accuracy was tested.')


if __name__ == '__main__':
    with TemporaryDirectory(prefix='swerve-') as d:
        verify(Path(d))
