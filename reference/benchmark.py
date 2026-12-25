"""Reproducible synthetic location tests. All input tracks are invented."""
from pathlib import Path
import random,math,json,csv,sys
from analysis_core import Point,analyse,outputs,write
from zone_score import rank_zones
from functools import lru_cache

def rider(i,z,near=True,duration=.6,jitter=0,side=1):
    # Straight 60 by 7 m road, one rider at 10 m/s per time slot. Centre of shift at target station.
    for j in range(121):
        t=j/20;frame=140*i+j
        middle=((z or 3)-.5)*1.2+jitter
        phase=min(1.,max(0.,(t-middle)/duration+.5))
        x=.42+(side*.5*(1-math.cos(math.pi*phase))/7 if z else 0)
        yield Point(frame,frame/20,i,'motorcycle',x,t/6)
        if near:yield Point(frame,frame/20,5000+i,'car',x+.085,t/6+.035 if t/6<=.965 else 1.)

def case(n,zone=None,seed=0,planted=False,near=True):
    rng=random.Random(seed)
    for i in range(n):
        z=zone or (rng.randrange(2,6) if rng.random()<.3 else 0)
        if planted and i<30:z=3
        yield from rider(i,z,near,.6,rng.uniform(-.18,.18),rng.choice([-1,1]))

def check():
    result=[]
    for name,pts in [('busy_uniform',list(case(100,seed=19))),('quiet_cluster',list(case(20,3,near=False)))]:
        rows,_,s=analyse(pts)
        result.append([name,[r['zone'] for r in s if r['nearby_shifts']>=3],[r['zone'] for r in s if r['repeat_location']=='inspect video']])
    return result

@lru_cache(None)
def template(z,jitter,side):
    # Use the same relative clock for these independent single-rider slots.
    return analyse(list(rider(0,z,True,.6,jitter,side)))[0]

def simulate():
    table=[]
    for trial in range(60):
        for planted in (False,True):
            rng=random.Random(10000+trial)
            rows=[]
            for i in range(100):
                z=rng.randrange(2,6) if rng.random()<.30 else 0
                if planted and i<30:z=3
                sample=template(z,rng.choice([-.15,-.1,-.05,0,.05,.1,.15]),rng.choice([-1,1]))
                rows.extend(dict(r,track=i) for r in sample)
            scores=rank_zones(rows)
            old=[r['zone'] for r in scores if r['nearby_shifts']>=3]
            new=[r['zone'] for r in scores if r['repeat_location']=='inspect video']
            table.append(dict(seed=trial+10000,planted=int(planted),old_zones=' '.join(map(str,old)),
                new_zones=' '.join(map(str,new)),target_found=int(planted and 3 in new),
                extra_zones=len(set(new)-({3} if planted else set()))))
    return table

def main():
    folder=Path(sys.argv[1] if len(sys.argv)>1 else 'bench')
    folder.mkdir(parents=True,exist_ok=True)
    if any(folder.iterdir()):raise SystemExit('Choose a new directory')
    table=simulate()
    write(folder/'trials.csv',table,list(table[0]))
    report=dict(cases=check(),planted_hits_of_60=sum(r['target_found'] for r in table),
        extra_zones_planted=sum(r['extra_zones'] for r in table if r['planted']),
        no_hazard_total_flagged_zones=sum(r['extra_zones'] for r in table if not r['planted']),
        no_hazard_trials_flagged_of_60=sum(bool(r['extra_zones']) for r in table if not r['planted']),
        old_no_hazard_trials_flagged_of_60=sum(bool(r['old_zones']) for r in table if not r['planted']))
    # Sensitivity across 40 sub-frame offsets. A shift can land in the neighbouring zone.
    report['duration_hits_of_40']={}
    for duration in (.4,.8,1,1.25,1.5,1.75,2):
        report['duration_hits_of_40'][str(duration)]=sum(
            any(r['status']!='no_trigger' for r in analyse(list(rider(0,3,False,duration,j*.05/40)))[0]) for j in range(40))
    print(json.dumps(report,indent=2))
    (folder/'summary.json').write_text(json.dumps(report,indent=2))
    outputs(list(case(20,3,near=False)),folder/'quiet','SYNTHETIC • 20 riders shifting near one location, without adjacent traffic')
    outputs(list(case(100,seed=19)),folder/'busy','SYNTHETIC • random shifts with an adjacent car, no planted cluster')
if __name__=='__main__':main()
