'use strict';
const by=id=>document.getElementById(id);
const {order,runs,evidence}=JSON.parse(by('data').textContent),main=by('main');
const esc=v=>String(v).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const link=(url,text,primary=false)=>`<a class="btn ${primary?'primary':''}" href="#${url}">${text}</a>`;
// Columns starting with '#' hold numbers and align right.
const table=(heads,rows,cls='')=>`<div class="scroll ${cls}" tabindex="0"><table><thead><tr>${heads.map(h=>`<th scope="col" ${h[0]==='#'?'class="num"':''}>${h.replace('#','')}</th>`).join('')}</tr></thead><tbody>${rows.map(([cells,c='',key=''])=>`<tr class="${c}" ${key?`data-key="${key}"`:''}>${cells.map((v,i)=>`<td ${heads[i][0]==='#'?'class="num"':''} ${heads[i]?`data-h="${heads[i].replace('#','')}"`:''}>${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
const pct=v=>v===''?'Unavailable':v.toFixed(1)+'%';
const pp=v=>v===''?'Unavailable':(v>0?'+':'')+v.toFixed(1);
const prob=v=>v===''?'Unavailable':v<.001?'under 0.001':v.toFixed(v<.1?3:2);
const status={review:'Shifted beside traffic',shift_only:'Shifted, nobody close',no_trigger:'Held line'};
const code=e=>[e.track,e.zone,e.frame].join('/');
const isHit=z=>z.repeat_location==='inspect video';
const result=z=>isHit(z)?'Inspect':z.eligible_tracks<15?'Too few riders':'No signal';
const at=(r,z)=>r.observations.filter(e=>e.zone===z);
const name=r=>r.id==='noida'?'Noida, NDA_1, first 2 minutes':r.title;
const made=r=>r.source==='Simulated';
const tag=r=>`<span class="tag ${made(r)?'made':''}">${made(r)?'Simulated riders':'Real traffic, no hazard labels'} · shift threshold ${esc(r.mode)}</span>`;
const crumb=(r,back,label)=>`<div class="crumb"><a href="#${back}">← ${esc(label)}</a>${tag(r)}</div>`;
const credit=r=>`<small>Data: ${esc(r.credit)}</small>`;
const minutes=r=>r.audit.duration_s?Math.round(r.audit.duration_s/60)+' min':r.id==='noida'?'2 min':'—';
let stop=()=>{},dirty=false;

/* Road diagram. Travel runs left to right. */
function lines(r,pick,t){
  const shifted=new Set(r.observations.filter(e=>e.status!=='no_trigger').map(e=>e.track));
  const ids=pick?[pick.track,...(pick.nearby_ids?pick.nearby_ids.split(' ').map(Number):[])]:Object.keys(r.paths).map(Number);
  const many=ids.length>60;
  let out='',marks='';
  for(const k of ids.sort((a,b)=>shifted.has(a)-shifted.has(b)||a-b)){
    let pts=r.paths[k]||[];
    if(!pick&&pts[0]?.[4]!=='motorcycle')continue;
    if(pick)pts=pts.filter(p=>Math.abs(p[1]-pick.seconds)<=3.0005);
    const strong=pick?k===pick.track:shifted.has(k),color=strong?'#f0b45a':'#a9d8c5';
    let last=-10,d='';
    for(const [,time,x,s] of pts){
      const a=(s*900).toFixed(1),b=(74+x*196).toFixed(1);
      d+=(time-last>.24?'M':'L')+a+' '+b;last=time;
      if(pick&&time===t)marks+=`<circle cx="${a}" cy="${b}" r="9" stroke="#fff" stroke-width="3" fill="${color}"/>`;
    }
    out+=`<path d="${d}" stroke="${color}" opacity="${pick?1:strong?(many?.5:.85):.32}" stroke-width="${pick?4:1.8}" fill="none"/>`;
  }
  return out+marks;
}
function drawing(r,zone=0,pick=null,t=null){
  let bands='';
  for(let j=0;j<5;j++)bands+=`<rect x="${j*180}" width="180" height="290" fill="${j+1===zone?'#1d6650':j%2?'#0b4636':'#083c2f'}"/>`;
  return `<svg viewBox="0 0 900 290" role="img" aria-label="Rider paths. Travel runs from zone 1 on the left to zone 5 on the right. Sideways distance is enlarged.">${bands}${lines(r,pick,t)}</svg>`;
}
const zoneLabels=zone=>`<div class="strips" aria-hidden="true" style="pointer-events:none">${[1,2,3,4,5].map(n=>`<button tabindex="-1" class="${n===zone?'on':''}">Zone ${n}</button>`).join('')}</div>`;
const figure=(r,zone,pick,t)=>`<div class="road">${drawing(r,zone,pick,t)}${zoneLabels(zone)}</div>`;

function home(){
  const lead=runs.del4||runs[order[0]],real=order.filter(k=>!made(runs[k])),sim=order.filter(k=>made(runs[k]));
  const rows=keys=>table(['Road','#Riders in view','#Recorded','#Zones flagged',''],keys.map(k=>{
    const r=runs[k];return [[`<strong>${esc(name(r))}</strong>`,r.observed.toLocaleString('en-IN'),minutes(r),r.zones.filter(isHit).length,link(k,'Open road',k==='quiet')]];
  }),'stack');
  main.innerHTML=`<div class="hero"><div><h1>A rider who dodges a hazard leaves no impact. They leave a path.</h1>
  <p>PathChinh finds the stretch of road where riders who normally hold their line keep moving sideways, so an engineer knows where to look before someone falls.</p>
  <div class="actions">${runs.quiet?link('quiet/3','See a flagged zone',true):''}${evidence?link('evidence','How well does it work?'):''}</div></div>
  <figure>${figure(lead,0)}<figcaption>${esc(lead.title)}. ${new Set(lead.observations.filter(e=>e.status!=='no_trigger').map(e=>e.track)).size} riders who shifted sideways at least ${esc(lead.mode)}, out of ${lead.observed.toLocaleString('en-IN')}. Travel is left to right. Sideways distance is enlarged.</figcaption></figure></div>
  ${real.length?`<h2>Real roads</h2><p>Drone recordings of mixed Indian traffic. Nobody has labelled hazards here, so “no zone flagged” does not mean “safe”.</p>${rows(real)}`:''}
  ${sim.length?`<h2>Practice roads with known answers</h2><p>Invented riders. One road has a planted problem and no other traffic. The other is busy and has none.</p>${rows(sim)}`:''}`;
}

function overview(r){
  const hits=r.zones.filter(isHit);
  main.innerHTML=crumb(r,'home','All roads')+`<h1>${esc(name(r))}: ${hits.length?'inspect zone '+hits.map(z=>z.zone).join(' and '):'no zone flagged'}</h1>
  <p>${r.observed.toLocaleString('en-IN')} riders in view. ${r.matched.toLocaleString('en-IN')} covered at least three zones, so each can be compared with their own riding elsewhere on this road.</p>
  <div class="road">${drawing(r)}<div class="strips">${r.zones.map(z=>`<button data-zone="${z.zone}" class="${isHit(z)?'hit':''}" aria-label="Zone ${z.zone}, ${result(z)}, ${z.all_shifts} of ${z.eligible_tracks} matched riders shifted. Open zone">Zone ${z.zone}<span>${z.eligible_tracks?z.all_shifts+' of '+z.eligible_tracks:'no riders'}</span></button>`).join('')}</div></div>
  <p class="readout" id="readout"></p>
  ${table(['Zone','#Matched riders','#Shifted','#Beside traffic','#Rate here','#Same riders elsewhere','#Excess, points','#Adjusted p','Outcome'],r.zones.map(z=>[[`<a href="#${r.id}/${z.zone}">Zone ${z.zone}</a>`,z.eligible_tracks,z.all_shifts,z.nearby_shifts,pct(z.per_100),pct(z.baseline_per_100),pp(z.excess_pp),prob(z.p_adjusted),result(z)],isHit(z)?'hit':'',String(z.zone)]))}
  <p class="quiet">${r.shifted_paths_only?'The drawing shows riders who shifted. ':'Amber paths belong to riders who shifted. '}“Beside traffic” is part of “Shifted”, not extra.</p>
  ${r.excluded.length?`<details><summary>${r.excluded.length} riders left out, and why</summary>${table(['Reason','#Riders'],Object.entries(r.excluded.reduce((n,e)=>({...n,[e.reason]:(n[e.reason]||0)+1}),{})).map(([k,v])=>[[k[0].toUpperCase()+k.slice(1),v]]))}</details>`:''}${credit(r)}`;
  const idle='Choose a zone on the road or in the table.';
  const show=n=>{
    const z=r.zones[n-1];
    main.querySelectorAll('.strips button').forEach(b=>b.classList.toggle('on',+b.dataset.zone===n));
    main.querySelectorAll('tr[data-key]').forEach(t=>t.classList.toggle('on',+t.dataset.key===n));
    by('readout').textContent=!z?idle:z.eligible_tracks?`Zone ${n}: ${z.all_shifts} of ${z.eligible_tracks} matched riders shifted (${pct(z.per_100)}). The same riders shifted ${pct(z.baseline_per_100)} of the time elsewhere. ${result(z)}.`:`Zone ${n}: no matched riders, so there is no rate.`;
  };
  main.querySelectorAll('.strips button').forEach(b=>{
    const n=+b.dataset.zone;
    b.onmouseenter=b.onfocus=()=>show(n);b.onmouseleave=b.onblur=()=>show(0);b.onclick=()=>{location.hash=r.id+'/'+n};
  });
  show(0);
}

function sensitivity(r,n){
  if(!r.sensitivity[60])return '';
  return `<h2>Does the threshold change the answer?</h2><p>60 cm was fixed before we looked at the results. The other two rows only show how much the choice matters.</p>${table(['Smallest shift counted','#Shifted','#Matched riders','#Adjusted p','Outcome'],[45,60,75].map(cm=>{
    const z=r.sensitivity[cm][n-1];return [[cm+' cm'+(cm===60?' (used)':''),z.all_shifts,z.eligible_tracks,prob(z.p_adjusted),result(z)],cm===60?'chosen':''];
  }))}`;
}

/* Where the reviewer was in a zone before opening a rider. Kept in memory only. */
let place=null;
function zoneView(r,z,resume){
  const n=z.zone,obs=at(r,n),url=r.id+'/'+n,first=z.eligible_tracks>60&&z.all_shifts?'shift':'matched';
  const gate=(ok,value,text)=>`<li class="${ok?'pass':''}"><b>${value}</b>${text}. ${ok?'Met':'Not met'}</li>`;
  main.innerHTML=crumb(r,r.id,'All five zones')+`<h1>Zone ${n}: ${isHit(z)?'send someone to look':result(z).toLowerCase()}</h1>
  <p>${z.eligible_tracks?`${z.all_shifts} of ${z.eligible_tracks} matched riders moved sideways here (${pct(z.per_100)}). Those same riders did so ${pct(z.baseline_per_100)} of the time in other zones. ${z.nearby_shifts} had a vehicle close by.`:'No matched riders covered this zone, so there is no rate to compare.'}</p>
  <ul class="gates" aria-label="All three tests must be met">${gate(z.eligible_tracks>=15,z.eligible_tracks,'matched riders, 15 needed')}${gate(z.excess_pp!==''&&z.excess_pp>=5,pp(z.excess_pp),'points above their own rate, 5 needed')}${gate(z.p_adjusted!==''&&z.p_adjusted<=.05,prob(z.p_adjusted),'adjusted p, 0.05 or less needed')}</ul>
  <div class="crumb">${link(url+'/note','Record a decision',true)}<label>Show <select id="filter"><option value="shift">Riders who shifted</option><option value="matched">All matched riders</option><option value="other">Riders not compared</option></select></label></div>
  <div id="events"></div>${sensitivity(r,n)}${credit(r)}`;
  const render=()=>{
    const mode=by('filter').value;
    const rows=obs.filter(e=>mode==='other'?!e.matched:e.matched&&(mode==='matched'||e.status!=='no_trigger')).sort((a,b)=>(a.status==='no_trigger')-(b.status==='no_trigger')||a.seconds-b.seconds);
    const shown=rows.slice(0,300);
    by('events').innerHTML=(mode==='other'?'<p>These riders covered fewer than three zones, so they do not count towards the rate.</p>':'')+(shown.length?table(['Rider','#Time','What happened','Vehicles close by',''],shown.map(e=>[[e.track,e.seconds.toFixed(3)+' s',status[e.status],e.nearby_ids||'None',r.paths[e.track]?link(url+'/'+e.track+'/'+e.frame,'Follow rider '+e.track):'Path not stored'],'',code(e)])):'<p>No riders match this choice.</p>')+(rows.length>shown.length?`<p class="quiet">Showing 300 of ${rows.length}. The full list is in results/.</p>`:'');
    by('events').querySelectorAll('a').forEach(a=>a.onclick=()=>{place={zone:url,filter:mode,key:a.closest('tr').dataset.key,scroll:scrollY}});
  };
  const back=resume&&place?.zone===url?place:null;
  by('filter').value=back?back.filter:first;by('filter').onchange=render;render();
  if(back){
    const row=main.querySelector(`tr[data-key="${back.key}"]`);
    row?.classList.add('chosen');
    return ()=>{row?.querySelector('a').focus({preventScroll:true});scrollTo(0,back.scroll)};
  }
}

function replay(r,e){
  const url=r.id+'/'+e.zone,pts=r.paths[e.track].filter(p=>Math.abs(p[1]-e.seconds)<=3.0005),origin=Math.max(0,pts.findIndex(p=>p[0]===e.frame));
  const width=parseFloat(r.mode)&&!r.mode.includes('%')?(r.audit.bounds[3]-r.audit.bounds[2]):0;
  const size=Math.abs(e.lateral_fraction);
  let i=origin,timer=null;
  main.innerHTML=crumb(r,url,'Zone '+e.zone)+`<h1>Rider ${e.track}: ${status[e.status].toLowerCase()}</h1>
  <p>${e.status==='no_trigger'?'This rider did not shift here. The marker is the middle of the zone.':`Moved ${width?(size*width).toFixed(2)+' m':(size*100).toFixed(1)+'% of the road width'} sideways at ${e.seconds.toFixed(3)} s.`} ${e.nearby_ids?'Vehicles close by: '+e.nearby_ids+'.':e.status==='no_trigger'?'':'No other vehicle was close.'}${e.matched?'':' This rider is not part of the comparison.'}</p>
  <div id="scene"></div>
  <input type="range" id="scrub" min="0" max="${pts.length-1}" value="${i}" aria-label="Sample">
  <div class="actions"><output id="clock" class="big"></output><button id="play" class="primary">Play</button><button id="prev">Step back</button><button id="next">Step forward</button><button id="reset">Go to the shift</button><button id="speed" aria-label="Playback speed">1×</button>${link(url+'/note','Record a decision')}</div>
  <small>Drawn from recorded positions. There is no video. Amber is this rider. Sideways distance is enlarged.</small>${credit(r)}`;
  const draw=()=>{
    by('scene').innerHTML=figure(r,e.zone,e,pts[i][1]);by('clock').textContent=pts[i][1].toFixed(2)+' s';
    by('scrub').value=i;by('prev').disabled=i===0;by('next').disabled=i===pts.length-1;
  };
  stop=()=>{clearTimeout(timer);timer=null;by('play').textContent='Play'};
  const tick=()=>{
    if(i===pts.length-1){stop();return}
    by('play').textContent='Pause';
    timer=setTimeout(()=>{i++;draw();tick()},(pts[i+1][1]-pts[i][1])*(by('speed').textContent==='1×'?1000:2000));
  };
  by('play').onclick=()=>{if(timer!==null)return stop();if(i===pts.length-1){i=0;draw()}tick()};
  by('prev').onclick=()=>{stop();i--;draw()};by('next').onclick=()=>{stop();i++;draw()};
  by('speed').onclick=()=>{by('speed').textContent=by('speed').textContent==='1×'?'0.5×':'1×'};
  by('reset').onclick=()=>{stop();i=origin;draw()};by('scrub').oninput=()=>{stop();i=+by('scrub').value;draw()};draw();
}

const actions={request_inspection:'Request an inspection',collect_evidence:'Collect more evidence',close_review:'Close this review'};
function validateNote(a,r,z){
  const required='action alternative_evidence evidence fingerprint follow_up method rationale reviewed_at run snapshot source version zone';
  if(!a||Object.keys(a).sort().join(' ')!==required||a.version!==1||a.run!==r.id||a.zone!==z.zone||a.fingerprint!==r.fingerprint||a.method!==r.method+' · '+r.mode||a.source!==r.source+' · '+r.credit||!a.snapshot||Object.keys(a.snapshot).length!==Object.keys(z).length||Object.keys(z).some(k=>a.snapshot[k]!==z[k]))throw Error('This file belongs to a different road, zone or analysis.');
  if(typeof a.action!=='string'||!Object.prototype.hasOwnProperty.call(actions,a.action)||typeof a.reviewed_at!=='string'||isNaN(new Date(a.reviewed_at))||new Date(a.reviewed_at).toISOString()!==a.reviewed_at)throw Error('The action or time in this file is not valid.');
  const valid=new Set(at(r,z.zone).map(code));
  if(!Array.isArray(a.evidence)||a.evidence.some(k=>!valid.has(k))||new Set(a.evidence).size!==a.evidence.length)throw Error('An attached rider does not exist in this zone.');
  for(const [key,max,needed,ask] of [['rationale',1500,true,'Write a reason for your decision.'],['follow_up',500,a.action!=='close_review','Say what happens next, or close the review.'],['alternative_evidence',500,!a.evidence.length,'Attach a rider, or describe your other evidence.']]){
    if(typeof a[key]!=='string'||a[key].length>max||(needed&&!a[key].trim()))throw Error(ask);
  }
}
function decision(r,z){
  const n=z.zone,all=at(r,n).filter(e=>e.status!=='no_trigger'||at(r,n).length<=60).sort((a,b)=>(a.status==='no_trigger')-(b.status==='no_trigger')||a.seconds-b.seconds);
  main.innerHTML=crumb(r,r.id+'/'+n,'Zone '+n)+`<h1>Zone ${n}: record a decision</h1>
  <p>Your judgement is separate from the result. Save a copy before you leave, because this page keeps nothing.</p>
  <div class="split"><form class="pad" id="form">
  <label for="action" style="margin-top:0">Decision</label><select id="action">${Object.entries(actions).map(([k,v])=>`<option value="${k}" ${k==='collect_evidence'?'selected':''}>${v}</option>`).join('')}</select>
  <label for="reason">Reason</label><textarea id="reason" maxlength="1500" required></textarea>
  <label for="follow">What happens next</label><textarea id="follow" maxlength="500"></textarea>
  <details open><summary>Attach riders</summary><div class="choices">${all.map(e=>`<label><input type="checkbox" value="${code(e)}">Rider ${e.track}, ${e.seconds.toFixed(3)} s, ${status[e.status].toLowerCase()}${e.matched?'':', not compared'}</label>`).join('')||'No riders to attach.'}</div></details>
  <label for="alt">Other evidence, if you attach no rider</label><textarea id="alt" maxlength="500"></textarea>
  <div class="actions"><button class="primary" type="button" id="save">Save note</button><button type="button" id="print">Print</button></div>
  <label for="load">Open a saved note for this zone</label><input type="file" id="load" accept=".json">
  <div role="status" id="msg" class="error"></div></form>
  <div class="pad"><h3>PathChinh inspection note</h3><div id="preview"></div></div></div>`;
  const make=()=>({version:1,run:r.id,zone:n,fingerprint:r.fingerprint,source:r.source+' · '+r.credit,method:r.method+' · '+r.mode,snapshot:z,
    action:by('action').value,rationale:by('reason').value.trim(),follow_up:by('follow').value.trim(),alternative_evidence:by('alt').value.trim(),
    reviewed_at:new Date().toISOString(),evidence:Array.from(main.querySelectorAll('input:checked'),x=>x.value)});
  const preview=(a=make())=>{
    by('preview').textContent=[`${name(r)}, zone ${n}`,made(r)?'SIMULATED RIDERS. Not a real place.':'Real traffic without hazard labels.','',
      `Screen result: ${result(z)}`,`${z.all_shifts} of ${z.eligible_tracks} matched riders shifted, ${z.nearby_shifts} beside traffic`,
      `Rate here ${pct(z.per_100)}, same riders elsewhere ${pct(z.baseline_per_100)}`,`Excess ${pp(z.excess_pp)} points, adjusted p ${prob(z.p_adjusted)}`,`Smallest shift counted: ${r.mode}`,
      '',`Decision: ${actions[a.action]}`,`Reason: ${a.rationale||'—'}`,`Next: ${a.follow_up||'—'}`,a.evidence.length?`Riders (rider/zone/frame): ${a.evidence.join(', ')}`:`Other evidence: ${a.alternative_evidence||'—'}`,
      '',a.reviewed_at,'A sideways movement does not prove its cause.','',`Data: ${r.credit}`].join('\n');
  };
  by('form').oninput=ev=>{if(ev.target.type!=='file'){dirty=true;preview();by('msg').textContent=''}};
  by('form').onsubmit=ev=>ev.preventDefault();
  const finish=printOnly=>{
    try{
      const a=make();validateNote(a,r,z);preview(a);
      if(printOnly){window.print();return}
      const file=document.createElement('a');file.href=URL.createObjectURL(new Blob([JSON.stringify(a,null,2)],{type:'application/json'}));
      file.download=`pathchinh-${r.id}-z${n}.json`;file.click();setTimeout(()=>URL.revokeObjectURL(file.href),2000);
      dirty=false;by('msg').textContent='Saved to your downloads.';
    }catch(ex){by('msg').textContent=ex.message}
  };
  by('save').onclick=()=>finish(false);by('print').onclick=()=>finish(true);
  by('load').onchange=async ev=>{
    const file=ev.target.files[0];if(!file)return;
    try{
      if(file.size>262144)throw Error('This file is larger than 256 KB, so it is not a PathChinh note.');
      let a;try{a=JSON.parse(await file.text())}catch{throw Error('This file is not a PathChinh note.')}
      validateNote(a,r,z);
      if(!ev.target.isConnected||dirty&&!confirm('Replace this unsaved draft?'))return;
      by('action').value=a.action;by('reason').value=a.rationale;by('follow').value=a.follow_up;by('alt').value=a.alternative_evidence;
      main.querySelectorAll('input[type=checkbox]').forEach(x=>x.checked=a.evidence.includes(x.value));
      dirty=false;preview(a);by('msg').textContent='Note opened.';
    }catch(ex){if(ev.target.isConnected)by('msg').textContent=ex.message+' Your draft is unchanged.'}
    ev.target.value='';
  };
  preview();
}

/* How often a planted hazard is found, by share of riders who dodge it. */
const methods={'matched-v1':['Method we use','#12805f',''],'matched-v2x':['Slow-shift trial','#c0660c','7 5']};
function chart(rows){
  const W=820,H=360,L=52,R=170,T=16,B=52,x=v=>L+(v-5)/25*(W-L-R),y=v=>T+(1-v)*(H-T-B);
  let g=[0,.25,.5,.75,1].map(v=>`<line x1="${L}" x2="${W-R}" y1="${y(v)}" y2="${y(v)}" stroke="#dcded6"/><text x="${L-10}" y="${y(v)+5}" text-anchor="end">${v*100}%</text>`).join('');
  g+=[5,10,15,20,30].map(v=>`<text x="${x(v)}" y="${H-B+24}" text-anchor="middle">${v}%</text>`).join('')+`<text x="${(L+W-R)/2}" y="${H-4}" text-anchor="middle">Riders who dodge the hazard</text>`;
  for(const [k,[name,color,dash]] of Object.entries(methods)){
    const s=rows.filter(q=>q.method===k).sort((a,b)=>a.share-b.share);if(!s.length)continue;
    g+=`<polyline points="${s.map(q=>x(q.share)+','+y(q.found/q.runs)).join(' ')}" fill="none" stroke="${color}" stroke-width="2.5" stroke-dasharray="${dash}"/>`+s.map(q=>`<circle cx="${x(q.share)}" cy="${y(q.found/q.runs)}" r="5" fill="${color}" stroke="#fbfaf6" stroke-width="2"/>`).join('');
    const end=s[s.length-1];g+=`<text class="name" x="${x(end.share)+14}" y="${y(end.found/end.runs)+(k==='matched-v1'?0:16)}">${name}</text>`;
  }
  g+=[5,10,15,20,30].map(v=>`<rect class="band" data-share="${v}" x="${x(v)-24}" y="0" width="48" height="${H-B}" fill="transparent"/>`).join('');
  return `<div class="chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Share of planted hazards found. The table below has every value.">${g}</svg><div class="tip" hidden></div></div>`;
}
function evidenceView(){
  if(!evidence){missing();return}
  const rows=evidence.planted,ours=rows.filter(q=>q.method==='matched-v1'),of=s=>ours.find(q=>q.share===s),total=ours.reduce((n,q)=>n+q.runs,0);
  const real=['del4','nda1','nda2'].map(k=>runs[k]).filter(Boolean);
  main.innerHTML=`<article><h1>Hide a hazard in real traffic. Does it get found?</h1>
  <p>Real recordings have no hazard labels. So we took the real tracks, made some riders dodge sideways by one metre in a chosen zone, and ran the screen without telling it where. We did this ${total.toLocaleString('en-IN')} times across three sites and all five zones.</p></article>
  ${chart(rows)}
  <p>With 15% of riders dodging, it found ${of(15).found} of ${of(15).runs}. With 20%, ${of(20).found} of ${of(20).runs}. At 5% it found only ${of(5).found} of ${of(5).runs}, so a hazard that few riders avoid will be missed.</p>
  ${table(['Method','#Riders who dodge','#Runs','#Correct zone found','#Next zone also flagged','#Anywhere else'],rows.map(q=>[[methods[q.method][0],q.share+'%',q.runs,q.found,q.next,q.elsewhere]]))}
  <article><p>Riders often finish returning to their line in the next zone, so it can be flagged too. Treat a flag as “here or just before”. In ${total.toLocaleString('en-IN')} runs the method we use never flagged anywhere else.</p>
  <h2>On the untouched recordings</h2><p>${real.reduce((n,r)=>n+r.observed,0).toLocaleString('en-IN')} riders at ${real.length} sites, ${real.length*5} zones, ${real.reduce((n,r)=>n+r.zones.filter(isHit).length,0)} flagged at 60 cm. We had predicted that the side-road merge at Noida NDA_1 would stand out. It did not, and that prediction is published with the results.</p>
  <h2>What did not work</h2><p>Our method misses a one-metre shift that takes 1.5 seconds or longer in simulation. We built a second detector for slow shifts. It was perfect on invented riders and worse on real ones, because ordinary lane drift looks the same. It stays out of the product.</p>
  <h2>What this does not show</h2><p>The dodges are artificial. No engineer has checked a flagged road yet, and no crash reduction has been measured. Night, rain and rural roads are untested.</p></article>`;
  const box=main.querySelector('.chart'),tip=box.querySelector('.tip');
  box.querySelectorAll('.band').forEach(b=>{
    b.onmouseenter=()=>{
      const v=+b.dataset.share;tip.hidden=false;
      tip.innerHTML=`<strong>${v}% of riders dodge</strong><br>`+rows.filter(q=>q.share===v).map(q=>`${methods[q.method][0]}: ${q.found} of ${q.runs}`).join('<br>');
      const c=b.getBoundingClientRect(),p=box.getBoundingClientRect();
      tip.style.left=Math.min(c.left-p.left+54*p.width/820,Math.max(0,p.width-tip.offsetWidth))+'px';tip.style.top='40%';
    };
    b.onmouseleave=()=>{tip.hidden=true};
  });
}

function method(){
  main.innerHTML=`<article><h1>How it decides</h1>
  <h2 style="margin-top:0">1. Find sideways shifts</h2><p>We compare where a rider was half a second ago with where they are now. If they were holding a line and then moved at least 60 cm, that is a shift. It counts whether or not another vehicle was close.</p>
  <h2>2. Compare riders with themselves</h2><p>A busy road has more shifts because it has more riders. So we never count shifts alone. The road is split into five zones, and each rider’s behaviour in one zone is compared with the same rider’s behaviour in the others. A rider who weaves everywhere tells us about the rider. Riders who weave only here tell us about the place.</p>
  <h2>3. Flag only when three tests pass</h2><p>At least 15 riders who covered three or more zones. A shift rate at least five points above their own average elsewhere. An adjusted p-value of 0.05 or less after correcting for five zones.</p>
  <h2>4. A person decides</h2><p>A flag means “look here”. It could be a pothole, a parked truck, a drain cover, a queue or a turning lane. The engineer follows individual riders, records a reason and decides.</p>
  <h2>Assumptions that can fail</h2><p>The test assumes riders act independently and that each zone gives a similar chance to shift. Groups, queues, turns and junctions can break that.</p>
  <h2>Earlier work</h2><p>PathChinh grew out of IPDS, a pothole detector that needed a wheel to hit the hole, and SwerveTrace, the working name of the first path analysis. Here the evidence is the rider who avoided it.</p>
  <small>Trajectories: Yawar Ali, K. Ramachandra Rao, Ashish Bhaskar and Niladri Chatterjee, CC BY 4.0. doi.org/10.5281/zenodo.19699810 and doi.org/10.5281/zenodo.17948345</small></article>`;
}
function missing(){main.innerHTML=`<h1>That page does not exist</h1><p>The road, zone or rider in this link is not in this file.</p>${link('home','See all roads',true)}`}

let last=location.hash;
function render(){
  if(dirty&&location.hash!==last&&!confirm('Leave without saving this note?')){history.replaceState(null,'',last);return}
  const from=last.slice(1).split('/');
  dirty=false;last=location.hash;stop();stop=()=>{};
  const parts=location.hash.slice(1).split('/'),[key,n,t,f]=parts;
  const r=Object.prototype.hasOwnProperty.call(runs,key)?runs[key]:null,z=r?.zones.find(x=>String(x.zone)===n);
  const e=z&&at(r,z.zone).find(x=>String(x.track)===t&&String(x.frame)===f);
  let after;
  if(!key||key==='home')home();
  else if(key==='method'&&parts.length===1)method();
  else if(key==='evidence'&&parts.length===1)evidenceView();
  else if(r&&parts.length===1)overview(r);
  else if(z&&parts.length===2)after=zoneView(r,z,from.length>2&&from[0]===key&&from[1]===n);
  else if(z&&parts.length===3&&t==='note')decision(r,z);
  else if(e&&parts.length===4&&r.paths[e.track])replay(r,e);
  else missing();
  document.querySelectorAll('nav [data-nav]').forEach(a=>{const on=a.dataset.nav===(['method','evidence'].includes(key)?key:'home');on?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current')});
  document.title=main.querySelector('h1').textContent+' · PathChinh';
  if(after)after();else{main.focus({preventScroll:true});scrollTo(0,0)}
}
history.scrollRestoration='manual';
document.querySelector('.skip').onclick=ev=>{ev.preventDefault();main.focus()};
// Ask before leaving, not during: Chrome may close a prompt that opens while the page is changing.
document.addEventListener('click',ev=>{
  const a=ev.target.closest('a[href^="#"]');
  if(!a||!dirty||a.classList.contains('skip')||a.hash===location.hash)return;
  if(confirm('Leave without saving this note?'))dirty=false;else ev.preventDefault();
});
addEventListener('hashchange',render);
addEventListener('beforeunload',ev=>{if(dirty){ev.preventDefault();ev.returnValue=true}});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
render();
