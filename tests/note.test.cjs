// Checks the inspection-note rules inside the built page. Run: node tests/note.test.cjs
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const read=f=>fs.readFileSync(path.join(__dirname,'..',f),'utf8');
const text=read('PathChinh.html').match(/id="data">(.+?)<\/script>/s)[1],{runs}=JSON.parse(text);
const note=JSON.parse(read('examples/quiet-note.json'));
const script=read('ui/app.js').split('let last=location.hash')[0];
const context={document:{getElementById:()=>({textContent:text})},location:{hash:''}};
vm.runInNewContext(script,context);
const verify=(a,run='quiet',zone=3)=>context.validateNote(a,runs[run],runs[run].zones[zone-1]);
verify(note);
assert.throws(()=>verify(note,'busy'));
assert.throws(()=>verify(note,'quiet',2));
const bad=[{evidence:['97/1/423']},{evidence:[]},{evidence:['0/3/68','0/3/68']},{action:'send'},{action:'toString'},{rationale:' '},{rationale:'x'.repeat(1501)},{snapshot:{}},{snapshot:{...note.snapshot,all_shifts:3}},{fingerprint:'bad'},{follow_up:''},{reviewed_at:'yesterday'},{extra:true}];
for(const change of bad)assert.throws(()=>verify({...note,...change}),JSON.stringify(change));
console.log(`PASS: example note accepted, ${bad.length+2} invalid notes rejected`);
