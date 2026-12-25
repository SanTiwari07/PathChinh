"""Read local-metre IIT Delhi series. No ML installation required."""
from pathlib import Path
import argparse,csv,math,json,re,statistics as st,collections
from analysis_core import Point,outputs
TYPES={'motorcycle':'motorcycle','motorbike':'motorcycle','m2w':'motorcycle','twowheeler':'motorcycle','car':'car','bus':'bus','bicycle':'bicycle','truck':'truck','heavyvehicle':'truck','mediumvehicle':'truck','hcv':'truck','lcv':'truck','tuktuk':'three_wheeler','m3w':'three_wheeler','autorickshaw':'three_wheeler'}
def norm(x):
    return re.sub('[^a-z0-9]','',x.lower().split('[')[0])
def load(file):
    by=collections.defaultdict(list);ignored=collections.Counter();total=0
    with Path(file).open(encoding='utf-8-sig',newline='') as f:
        first=f.readline()
        if '<html' in first.lower():raise ValueError('Expected CSV, got HTML')
        f.seek(0)
        reader=csv.reader(f,delimiter=';' if first.count(';')>first.count(',') else ',')
        headers=[norm(x) for x in next(reader)]
        idx=[headers.index(k) for k in ['trackid','type','x','y','time']]
        for line in reader:
            if not line:continue
            total+=1
            tid,cls,x,y,t=[line[i].strip() for i in idx]
            kind=TYPES.get(norm(cls))
            if kind is None:ignored[cls]+=1;continue
            x,y,t=(float(v.replace(',','.')) for v in [x,y,t])
            if not all(map(math.isfinite,(x,y,t))) or t<0:raise ValueError('Invalid timestamp or coordinates')
            by[int(tid)].append((t,x,y,kind))
    for a in by.values():a.sort()
    if not by:raise ValueError('No vehicle classes matched')
    steps=[b[0]-a[0] for series in by.values() for a,b in zip(series,series[1:])]
    dt=st.median(steps)
    if min(steps)<=0 or not .015<=dt<=.125:raise ValueError('Expected distinct samples at roughly 8–66 Hz')
    return by,dt,dict(source_rows=total,vehicle_ids=len(by),ignored_rows_by_class=dict(ignored),median_step_s=dt,
        measured_hz=round(1/dt,4),motorcycle_ids=sum(a[0][3]=='motorcycle' for a in by.values()))
def region(by,width,length):
    # Propose an axis-aligned window. Confirm the orientation and road edges visually.
    good=[a for a in by.values() if len(a)>20]
    m=[a for a in good if abs(a[-1][1]-a[0][1])>.4*length]
    if not m:raise ValueError('No long X-direction paths. Check orientation and supply explicit bounds.')
    sign=1 if st.median(a[-1][1]-a[0][1] for a in m)>0 else -1
    m=[a for a in m if sign*(a[-1][1]-a[0][1])>0]
    xc=st.median((a[0][1]+a[-1][1])/2 for a in m)
    yc=st.median(st.median(r[2] for r in a) for a in m)
    return [xc-sign*length/2,xc+sign*length/2,yc-width/2,yc+width/2]
def convert(by,dt,bounds):
    start,stop,low,high=bounds
    if start==stop or low>=high:raise ValueError('Invalid bounds')
    points=[];t0=min(series[0][0] for series in by.values())
    for i,series in by.items():
        for t,x,y,k in series:
            if min(start,stop)<=x<=max(start,stop) and low<=y<=high:
                # Retain observed times, aligned to a common sample tick for near-vehicle checks.
                frame=round((t-t0)/dt)
                points.append(Point(frame,round(t0+frame*dt,6),i,k,(y-low)/(high-low),(x-start)/(stop-start)))
    if not points:raise ValueError('No observations inside requested rectangle')
    return points
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file');ap.add_argument('--out',required=True)
    ap.add_argument('--bounds',nargs=4,type=float,metavar=('ENTRY_X','EXIT_X','MIN_Y','MAX_Y'))
    ap.add_argument('--threshold',type=float,default=.60)
    ap.add_argument('--source',default='User-supplied trajectory CSV • labels unavailable')
    opts=ap.parse_args();out=Path(opts.out)
    if out.exists() and any(out.iterdir()):raise SystemExit('Choose a new output directory.')
    by,dt,info=load(opts.file)
    bounds=opts.bounds or region(by,10.5,200.)
    points=convert(by,dt,bounds)
    info.update(bounds=bounds,automatic_bounds=not bool(opts.bounds),source=opts.source,shift_threshold_m=opts.threshold,retained_points=len(points))
    print(json.dumps(info,indent=2))
    note=' • provisional geometry' if not opts.bounds else ' • analyst-selected geometry'
    outputs(points,out,opts.source+note,width=bounds[3]-bounds[2],length=abs(bounds[1]-bounds[0]),threshold=opts.threshold)
    (out/'input_audit.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
if __name__=='__main__':main()
