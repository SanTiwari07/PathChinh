"""Conditional location screen. Every distinct ID contributes at most once per zone."""
from collections import defaultdict
from math import fsum

def upper_tail(ps,k):
    # P(sum of independent Bernoulli variables >= k), computed by convolution.
    if k<=0:return 1.
    if k>len(ps):return 0.
    dist=[1.]
    for p in ps:
        if p==0:continue
        dist=[(1-p)*a+p*b for a,b in zip(dist+[0.],[0.]+dist)]
    return min(1.,fsum(dist[k:]))

def rank_zones(rows,bins=5,minimum=15):
    by=defaultdict(dict)
    for row in rows:
        t,z=row['track'],row['zone']
        if z in by[t] or z not in range(1,bins+1):raise ValueError('Expected unique valid track-zone pairs')
        if row['status'] not in ('shift_only','review','no_trigger'): raise ValueError('Unknown shift label')
        by[t][z]=row['status']
    result=[]
    for z in range(1,bins+1):
        observed=[v for v in by.values() if z in v]
        matched=[v for v in observed if len(v)>=3]
        n=len(matched)
        hit=lambda status:int(status!='no_trigger')
        count=sum(hit(v[z]) for v in matched)
        prox=sum(v[z]=='review' for v in matched)
        totals=[sum(map(hit,v.values())) for v in matched]
        ps=[t/len(v) for t,v in zip(totals,matched)]
        rate=count/n if n else 0.
        other=fsum((t-hit(v[z]))/(len(v)-1) for t,v in zip(totals,matched))/n if n else 0.
        gap=rate-other
        p=upper_tail(ps,count) if n else 1.
        adj=min(1.,p*bins)
        flag=n>=minimum and gap>=.05-1e-12 and adj<=.05
        result.append(dict(zone=z,observed_tracks=len(observed),eligible_tracks=n,
            all_shifts=count,nearby_shifts=prox,shift_only=count-prox,
            per_100=round(rate*100,3) if n else '',baseline_per_100=round(other*100,3) if n else '',
            excess_pp=round(gap*100,3) if n else '',p_adjusted=float(f'{adj:.6g}') if n else '',
            repeat_location='inspect video' if flag else ('insufficient coverage' if n<minimum else 'no signal'),
            review_priority=''))
    # Proximity never changes membership, location or the statistical screen.
    signals=[r for r in result if r['repeat_location']=='inspect video']
    for i,r in enumerate(sorted(signals,key=lambda a:(-a['nearby_shifts']/a['eligible_tracks'],-a['excess_pp'],a['zone'])),1):
        r['review_priority']=i
    return result
