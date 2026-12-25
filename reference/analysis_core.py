"""Offline review of normalized vehicle trajectories. No external libraries required."""
from collections import defaultdict, Counter
from dataclasses import dataclass,asdict
from pathlib import Path
import csv, math, json, statistics as st
from html import escape

@dataclass(frozen=True)
class Point:
    frame:int
    seconds:float
    track:int
    kind:str
    x:float  # across the observed road rectangle, [0,1]
    s:float  # along the observed road rectangle, [0,1]

from zone_score import rank_zones
KINDS={'three_wheeler','motorcycle','car','bus','truck','bicycle'}
BINS=5
SHIFT=.105  # road-width fractions, proposed heuristic only
GAP=.24    # maximum accepted time gap in a rider track

def write(path, rows, columns):
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=columns)
        w.writeheader()
        w.writerows(rows)

def read(path):
    with open(path,newline='',encoding='utf-8-sig') as f:
        return [Point(int(r['frame']),float(r['seconds']),int(r['track']),r['kind'],
                      float(r['x']),float(r['s'])) for r in csv.DictReader(f)]

def project_setup(corners):
    """Project an image quadrilateral onto a unit square via an 8x8 linear solve."""
    import numpy as np
    points=np.array(corners,float)
    if points.shape!=(4,2) or not np.isfinite(points).all():
        raise ValueError('Need four image coordinates')
    edges=np.roll(points,-1,axis=0)-points
    cross=[a[0]*b[1]-a[1]*b[0] for a,b in zip(edges,np.roll(edges,-1,axis=0))]
    if not (min(cross)>1 or max(cross)<-1):
        raise ValueError('Select a convex rectangle in perimeter order')
    A=[];b=[]
    for (u,v),(x,s) in zip(points,[(0,0),(1,0),(1,1),(0,1)]):
        A.extend([[u,v,1,0,0,0,-u*x,-v*x],[0,0,0,u,v,1,-u*s,-v*s]])
        b.extend([x,s])
    params=np.linalg.solve(A,b)
    def project(u,v):
        a,b,c,d,e,f,g,h=params
        z=g*u+h*v+1
        if abs(z)<1e-9: return (-1.,-1.)
        return (float((a*u+b*v+c)/z),float((d*u+e*v+f)/z))
    return project

def median(xs):
    return st.median(xs)

def analyse(points, *, width=None, length=None, threshold=.60):
    if (width is None)!=(length is None) or (width is not None and any(not math.isfinite(v) or v<=0 for v in (width,length,threshold))):
        raise ValueError('Invalid road geometry')
    shift_min=threshold/width if width else SHIFT
    move_min=1.0/length if length else .05
    along_tol=4.0/length if length else .085
    cross_tol=1.6/width if width else .115
    frames=defaultdict(list)
    ids=defaultdict(list)
    keys=set()
    clock={}
    for p in points:
        if (not all(math.isfinite(z) for z in [p.s,p.x,p.seconds])
            or not 0<=p.s<=1 or not 0<=p.x<=1 or p.seconds<0 or p.frame<0 or p.track<0
            or p.kind not in KINDS):
            raise ValueError('Invalid point: '+repr(p))
        if (p.track,p.frame) in keys: raise ValueError('Duplicate track in frame')
        keys.add((p.track,p.frame))
        if clock.setdefault(p.frame,p.seconds)!=p.seconds: raise ValueError('Inconsistent frame time')
        frames[p.frame].append(p);ids[p.track].append(p)
    times=[clock[i] for i in sorted(clock)]
    if any(a>=b for a,b in zip(times,times[1:])): raise ValueError('Nonmonotonic frame times')
    rows=[];rejected=[]
    for tid,pts in sorted(ids.items()):
        if not any(p.kind=='motorcycle' for p in pts): continue
        pts.sort(key=lambda p:p.frame)
        def reject(reason):
            rejected.append(dict(track=tid,reason=reason))
        if sum(p.kind=='motorcycle' for p in pts)<.8*len(pts):
            reject('unstable class');continue
        if len(pts)<12 or pts[-1].seconds-pts[0].seconds<.75:
            reject('short track');continue
        if max(b.seconds-a.seconds for a,b in zip(pts,pts[1:]))>GAP:
            reject('tracking gap');continue
        if pts[-1].s-pts[0].s<.25:
            reject('reverse or insufficient forward movement');continue
        if any(b.s<a.s-.055 for a,b in zip(pts,pts[1:])):
            reject('sudden reverse or ID switch');continue
        events={}
        for i,p in enumerate(pts):
            # Use a local change from a stable approach. Reject gradual diagonal travel.
            a=[q for q in pts[max(0,i-120):i] if .50<=p.seconds-q.seconds<=.75]
            b=[q for q in pts[max(0,i-120):i] if .27<=p.seconds-q.seconds<.50]
            d=[q for q in pts[i:i+50] if q.seconds-p.seconds<=.18]
            if min(len(a),len(b),len(d))<2:continue
            if p.s-median([q.s for q in a])<move_min:continue
            x0,x1,x2=[median([q.x for q in part]) for part in [a,b,d]]
            shift=x2-x0
            if abs(x1-x0)>(.28/width if width else .045) or abs(shift)<shift_min:continue
            # A second track must be nearby in the target strip on multiple frames.
            counts=Counter()
            for q in d:
                for z in frames[q.frame]:
                    if z.track!=tid and abs(q.s-z.s)<=along_tol and abs(q.x-z.x)<=cross_tol:
                        counts[z.track]+=1
            nearby=sorted(t for t,k in counts.items() if k>=2)
            events[p.frame]=(p,shift,nearby)
        # Collapse consecutive windows before assigning an event to one zone.
        groups=[]
        for hit in events.values():
            if not groups or hit[0].seconds-groups[-1][-1][0].seconds>.4:
                groups.append([])
            groups[-1].append(hit)
        peaks=[max(g,key=lambda r:abs(r[1])) for g in groups]
        events={r[0].frame:r for r in peaks}
        before=len(rows)
        # Count each track once in each zone. Require actual coverage bracketing the zone centre.
        for zone in range(BINS):
            center=(zone+.5)/BINS
            if not pts[0].s<=center-.055 or not pts[-1].s>=center+.055:continue
            part=[p for p in pts if zone/BINS<=p.s<(zone+1)/BINS]
            if len(part)<3: continue
            mid=min(part,key=lambda p:abs(p.s-center))
            if mid.seconds-pts[0].seconds<.75 or pts[-1].seconds-mid.seconds<.18: continue
            opts=[events[p.frame] for p in part if p.frame in events]
            p,dx,peers=max(opts,key=lambda a:abs(a[1])) if opts else (mid,0,[])
            status='review' if peers else ('shift_only' if opts else 'no_trigger')
            rows.append(dict(track=tid,zone=zone+1,frame=p.frame,seconds=round(p.seconds,3),
                             status=status,lateral_fraction=round(dx,4),nearby_ids=' '.join(map(str,peers))))
        if len(rows)==before:reject('no eligible zone')
    return rows,rejected,rank_zones(rows,BINS)

def outputs(points,folder,source,**geometry):
    out=Path(folder);out.mkdir(parents=True,exist_ok=True)
    rows,rej,stats=analyse(points,**geometry)
    write(out/'tracks.csv',(asdict(p) for p in points),list(Point.__annotations__))
    write(out/'observations.csv',rows,'track zone frame seconds status lateral_fraction nearby_ids'.split())
    write(out/'excluded.csv',rej,['track','reason'])
    write(out/'zones.csv',stats,list(stats[0]))
    write(out/'review.csv',({**r,'human_label':'','notes':''} for r in rows),list(rows[0])+['human_label','notes'] if rows else ['track','zone','status','human_label','notes'])
    write(out/'blind_labels.csv',({k:r[k] for k in ('track','zone','frame','seconds')} for r in rows),
          ['track','zone','frame','seconds','human_label','notes'])
    report(out,source,points,rows,stats,rej)
    print(source,'|',len(points),'samples |',len(rows),'track-zone observations |',sum(r['status']!='no_trigger' for r in rows),'shifts |',sum(r['repeat_location']=='inspect video' for r in stats),'candidate zones')
    return rows

def report(out,source,points,rows,stats,rej):
    zones={k['zone'] for k in stats if k['repeat_location']=='inspect video'}
    ids=defaultdict(list)
    for p in sorted(points,key=lambda p:p.frame):
        if p.kind=='motorcycle':ids[p.track].append(p)
    shifted={r['track'] for r in rows if r['status']!='no_trigger'}
    svg='<svg viewBox="0 0 330 470" role="img" aria-label="Motorcycle tracks, movement from bottom to top">'
    for i in range(5):
        y=376-94*i
        svg+=f'<rect x="40" y="{y}" width="289" height="93" fill="#{["16373e","1a4248"][i%2]}"/><text x="3" y="{y+51}" fill="#17343d">Z{i+1}</text>'
    for tid in sorted(ids,key=lambda t:t in shifted):
        xy=' '.join(f'{40+289*p.x:.1f},{470-470*p.s:.1f}' for p in ids[tid][::max(1,len(ids[tid])//200)])
        colour='#ffd185' if tid in shifted else '#83ddd5'
        svg+=f'<polyline stroke="{colour}" stroke-width="1.4" opacity=".55" fill="none" points="{xy}"><title>ID {tid}</title></polyline>'
    svg+='</svg>'
    h="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SwerveTrace | Location screen</title><style>
body{max-width:1140px;margin:36px auto;background:#f6f6ef;color:#17343d;padding:0 4%;font:16px/1.5 Arial,sans-serif}h1{font-size:clamp(28px,4vw,46px);line-height:1.06;letter-spacing:-.04em;margin:19px 0}h2{font-size:20px}header{font-weight:bold;color:#066b61;border-bottom:1px solid #b7cbc5;padding-bottom:14px}b{color:#865217}main{display:grid;grid-template-columns:29% 68%;gap:3%;margin-top:24px}section{overflow:auto}table{border-collapse:collapse;background:white;font-size:14px;width:100%}th,td{padding:10px;border-bottom:1px solid #dae2dd;text-align:left}th{background:#123b42;color:white}tr.hit{background:#ffe6b5}p{max-width:88ch}svg{width:100%}small{color:#536665} @media(max-width:820px){main{display:block}svg{max-width:290px}}</style>
<header>SWERVETRACE &nbsp; / &nbsp; ROAD SECTION REVIEW</header>"""
    h+='<h1>'+('Review '+', '.join('Z'+str(i) for i in sorted(zones)) if zones else ('No zone passed the screen' if any(s['eligible_tracks']>=15 for s in stats) else 'Too few comparable riders'))+'</h1><b>'+escape(source)+'</b>'
    h+='<p>All qualifying shifts count. Each rider serves as their own comparison across eligible sections. Nearby traffic only affects the order of review. A signal cannot establish the cause or severity of a hazard.</p>'
    h+='<main><div>'+svg+'<small>Travel from bottom to top. Amber indicates a track with a shift. All observed motorcycle IDs are drawn, including exclusions.</small></div><section><h2>Shift rates per 100 matched riders</h2>'
    h+='<table><tr>'+''.join('<th>'+x+'</th>' for x in ['Zone','Riders','Shifts','Nearby','Rate','Other zones','Gap (pp)','Adj. p','Decision'])+'</tr>'
    for s in stats:
        h+='<tr class="'+('hit' if s['zone'] in zones else '')+'">'+''.join('<td>'+str(s[k] if s[k]!='' else '–')+'</td>' for k in ['zone','eligible_tracks','all_shifts','nearby_shifts','per_100','baseline_per_100','excess_pp','p_adjusted','repeat_location'])+'</tr>'
    h+=f'</table><p>{len(ids)} motorcycle IDs seen. {len(rej)} excluded before matching. Each ID needs at least three eligible zones. At least 15 matched riders, a five-point excess and adjusted p ≤ 0.05 are required. These are provisional screening rules.</p>'
    h+='<h2>Individual shifts for review</h2><table><tr><th>Time, s</th><th>Zone</th><th>Track</th><th>Shift, % width</th><th>Nearby IDs</th></tr>'
    for r in sorted(rows,key=lambda k:k['seconds']):
        if r['status']!='no_trigger':
            h+='<tr>'+''.join(f'<td>{v}</td>' for v in [r['seconds'],r['zone'],r['track'],round(r['lateral_fraction']*100,1),r['nearby_ids'] or '–'])+'</tr>'
    (out/'report.html').write_text(h+'</table><small>Includes unmatched shifts. See observations.csv for all eligible track-zone rows. Unlabelled traffic cannot establish accuracy or a false-alarm rate.</small></section></main></html>',encoding='utf-8')
