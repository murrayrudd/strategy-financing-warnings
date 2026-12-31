// Numeric checks of the offline document. Node standard library, no browser required.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert'),path=require('node:path');
const get=p=>fs.readFileSync(path.join(__dirname,p),'utf8');
const src=get('Strategy-Test-Explorer-v01.html'),controls={};
for (const m of src.matchAll(/id="([^"]+)"/g)) {
  const k=m[1]; assert(!controls[k]);
  controls[k]={addEventListener:(name,cb)=>{controls[k][name]=cb}};
}
for (const m of src.matchAll(/<select id="([^"]+)">(.+?)<\/select>/g)){
 const q=controls[m[1]],opts=[...m[2].matchAll(/<option(?: value="([^"]+)")?( selected)?>([^<]+)<\/option>/g)];
 q.values=opts.map(z=>z[1]||z[3]);Object.defineProperty(q,'selectedIndex',{set(i){q.value=q.values[i]}});
 q.selectedIndex=Math.max(0,opts.findIndex(z=>!!z[2]));
}
const sandbox={document:{getElementById:k=>controls[k]}};
vm.runInNewContext(src.match(/<script>([\s\S]+?)<\/script>/)[1],sandbox);
function rows(file){const [h,...lines]=get('summary/'+file+'.csv').trim().split(/\r?\n/);const names=h.split(',');return lines.map(t=>Object.fromEntries(t.split(',').map((v,i)=>[names[i],v])))}
const grid=rows('decision_grid'),cost=rows('costs'),policies=rows('policies');
let n=0;
for(const g of grid){
 const filter=r=>r.family===g.family&&r.delay===g.delay&&r.endpoint===g.endpoint;
 controls.family.value=g.family; controls.event.value=g.endpoint; controls.lag.value=g.delay;
 for (const w of controls.weight.values){
  controls.weight.value=w; controls.weight.change(); n++;
  const losses=[...controls.bars.innerHTML.matchAll(/<strong>([\d.]+)<\/strong>/g)].map(z=>+z[1]);
  const entries=cost.filter(filter).filter(r=>+r.weight===+w);
  const x=entries.find(r=>r.model==='basic'),y=entries.find(r=>r.model==='uses');
  assert(losses.length===3);
  [x.loss,y.loss,x.never].forEach((q,i)=>assert(Math.abs(+q-losses[i])<=.000501));
  assert(controls.band.innerHTML.includes(g.status==='pass'?'Passed':'Failed'));
  assert(controls.policy.innerHTML.match(/<tr>/g).length===(g.family==='contingent'?1:12));
  assert(controls.reps.innerHTML.match(/<tr>/g).length===3);
  for (const c of Object.values(controls))assert(!/NaN|undefined|Infinity/.test((c.innerHTML||'')+(c.textContent||'')));
 }
}
assert(n===324);
controls.reset.click();
assert(controls.band.innerHTML.includes('−0.620')&&controls.weight.value==='5');
console.log('All',n,'interactive states match the loss tables, comparison labels and policy counts. Reset passed.');
