"""SwerveTrace research prototype. Run with --help for options."""
import argparse, json, csv, math, sys
from pathlib import Path
from analysis_core import Point, outputs, read, project_setup, KINDS

def synthetic():
    points=[]
    for i in range(8):
        for f in range(101):
            shift=.16*min(1,max(0,(f-42)/7)) if i<5 else 0.
            n=i*120+f
            s=f/100
            x=.30+.016*i+shift
            points.append(Point(n,n/20,i,'motorcycle',x,s))
            if i<3 or i>=5:
                points.append(Point(n,n/20,100+i,'car',.53+.016*i,min(1.,s+.045)))
    return points

def choose(frame):
    import cv2
    h,w=frame.shape[:2]
    scale=min(1200/w,700/h,1.)
    points=[]
    def click(evt,x,y,*_):
        if evt==cv2.EVENT_LBUTTONDOWN and len(points)<4:points.append([x/scale,y/scale])
    name='Road rectangle | Enter accepts | R clears | Esc cancels'
    cv2.namedWindow(name)
    cv2.setMouseCallback(name,click)
    while True:
        img=cv2.resize(frame,None,fx=scale,fy=scale)
        for j,(x,y) in enumerate(points):
            pt=(round(x*scale),round(y*scale))
            cv2.circle(img,pt,5,(0,185,255),-1)
            cv2.putText(img,str(j+1),pt,0,.8,(255,255,255),2)
        cv2.putText(img,'1 entry left, 2 entry right, 3 exit right, 4 exit left',(8,28),0,.55,(0,210,255),2)
        cv2.imshow(name,img)
        k=cv2.waitKey(30)&255
        if k==27 or cv2.getWindowProperty(name,cv2.WND_PROP_VISIBLE)<1:raise SystemExit('Cancelled')
        if k in [82,114]:points.clear()
        if k in [10,13] and len(points)==4:break
    cv2.destroyAllWindows()
    return points

def video(args,folder):
    import cv2,ultralytics
    from ultralytics import YOLO
    if not Path(args.video).is_file(): raise SystemExit('Select an existing local file.')
    cap=cv2.VideoCapture(str(args.video))
    ok,frame=cap.read()
    fps=cap.get(cv2.CAP_PROP_FPS)
    if not ok or not math.isfinite(fps) or fps<=0: raise SystemExit('Cannot decode input or read FPS.')
    h,w=frame.shape[:2]
    if args.roi:
        cfg=json.loads(Path(args.roi).read_text())
        if cfg['size']!=[w,h]:raise SystemExit('ROI frame dimensions differ')
        corners=cfg['corners']
    else:corners=choose(frame)
    project=project_setup(corners)
    (folder/'roi.json').write_text(json.dumps(dict(size=[w,h],corners=corners,fps=fps,weights=args.weights,
        ultralytics=ultralytics.__version__,tracker='bytetrack.yaml',confidence=args.conf),indent=2))
    model=YOLO(args.weights)
    allowed=[i for i,v in model.names.items() if v in KINDS]
    if 'motorcycle' not in model.names.values():raise SystemExit('Need a vehicle model with a motorcycle class.')
    writer=None
    if args.overlay:
        writer=cv2.VideoWriter(str(folder/'private_overlay.mp4'),cv2.VideoWriter_fourcc(*'mp4v'),fps,(w,h))
        if not writer.isOpened():raise RuntimeError('Could not create overlay, retry without --overlay.')
    points=[];n=0
    try:
        while ok:
            result=model.track(frame,persist=True,tracker='bytetrack.yaml',classes=allowed,
                verbose=False,conf=args.conf,imgsz=args.imgsz,device=args.device)[0]
            boxes=result.boxes
            if boxes is not None and boxes.id is not None:
                for b,i,k in zip(boxes.xyxy.cpu().tolist(),boxes.id.int().cpu().tolist(),boxes.cls.int().cpu().tolist()):
                    x,s=project((b[0]+b[2])/2,b[3])
                    if 0<=x<=1 and 0<=s<=1:
                        points.append(Point(n,n/fps,i,model.names[k],x,s))
            if writer:writer.write(result.plot())
            n+=1
            if n%250==0: print(f'{n} frames processed')
            if args.limit and n>=args.limit:break
            ok,frame=cap.read()
    finally:
        cap.release()
        if writer:writer.release()
    if not points:print('WARNING: no usable tracked detections. Verify clip, classes, lighting, ROI and tracker.')
    return points

def validate(path):
    with open(path,encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    if rows and 'status' not in rows[0]:
        with open(Path(path).parent/'observations.csv',encoding='utf-8-sig',newline='') as f:
            ref=list(csv.DictReader(f))
        def key(r):return (int(r['track']),int(r['zone']),int(r['frame']))
        actual={key(r):r['status'] for r in ref}
        if len(rows)!=len(actual) or {key(r) for r in rows}!=set(actual):
            raise ValueError('Label sheet is incomplete or mismatched. Keep all rows and IDs.')
        for r in rows:r['status']=actual[key(r)]
    tally=dict(tp=0,fp=0,tn=0,fn=0,uncertain=0,missing=0)
    for r in rows:
        label=r['human_label'].strip().lower()
        if label not in ['yes','no','uncertain','']:raise ValueError('Labels must be yes, no, uncertain, or blank')
        if label in ['uncertain','']:
            tally[label or 'missing']+=1;continue
        pred=r['status']!='no_trigger'
        tally[('t' if pred==(label=='yes') else 'f')+('p' if pred else 'n')]+=1
    def ratio(n,d):return round(n/d,4) if d else None
    tp=tally['tp']
    tally.update(precision=ratio(tp,tp+tally['fp']),recall_within_tracked_rows=ratio(tp,tp+tally['fn']))
    print(json.dumps(tally,indent=2))
    print('These metrics cover human-labelled track-zone rows only. Audit entirely missed riders separately.')
    return tally

def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--example',action='store_true');mode.add_argument('--video');mode.add_argument('--csv');mode.add_argument('--validate')
    p.add_argument('--width',type=float);p.add_argument('--length',type=float);p.add_argument('--roi');p.add_argument('--out',default='review_output')
    p.add_argument('--limit',type=int,default=0);p.add_argument('--conf',type=float,default=.2)
    p.add_argument('--imgsz',type=int,default=960);p.add_argument('--weights',default='yolov8n.pt')
    p.add_argument('--device',default='cpu');p.add_argument('--overlay',action='store_true')
    a=p.parse_args()
    if a.validate:validate(a.validate);return
    if a.limit<0 or not 0<a.conf<1 or a.imgsz<32:p.error('Invalid detection parameters')
    folder=Path(a.out)
    if folder.exists() and any(folder.iterdir()):p.error('Use a fresh --out folder so existing labels stay intact.')
    folder.mkdir(exist_ok=True,parents=True)
    if a.example:
        points=synthetic();source='SYNTHETIC TEST • Invented trajectories, no field evidence'
    elif a.csv:
        points=read(a.csv);source='IMPORTED TRAJECTORIES • Origin and geometry require independent checks'
    else:
        points=video(a,folder);source='VIDEO MODEL OUTPUT • Unverified detections, human review required'
    outputs(points,folder,source,width=a.width,length=a.length)
    print((folder/'report.html').resolve())

if __name__=='__main__': main()
