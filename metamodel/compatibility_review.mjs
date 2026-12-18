// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/** Informative exact-revision composition and negotiation helpers.
 *
 * Version domain (OAIF-CL-VDM-001/002/004, idl/version-domain-v1.json): a
 * revision triple whose components are unsigned integers 0..MAX_COMPONENT, at
 * most MAX_COMPONENT_DIGITS decimal digits, no leading zero.
 */
const MAX_COMPONENT=65535;
const MAX_COMPONENT_DIGITS=5;
const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
const keys=(x,ks)=>obj(x)&&Object.keys(x).length===ks.length&&ks.every(k=>Object.hasOwn(x,k));
const token=x=>typeof x==="string"&&x.length>0&&x.length<=64&&/^[A-Za-z]/.test(x)&&!/[^A-Za-z0-9._-]/.test(x);
const unique=x=>Array.isArray(x)&&x.every(token)&&new Set(x).size===x.length;
const rev=x=>{
  if(typeof x!=="string"||x.length>17||/[^0-9.]/.test(x))return null;
  const a=x.split(".");
  if(a.length!==3||a.some(n=>!n.length||(n.length>1&&n[0]==="0")||n.length>MAX_COMPONENT_DIGITS||Number(n)>MAX_COMPONENT))return null;
  return a.map(Number);
};
const digest=x=>typeof x==="string"&&x.length===64&&!/[^a-f0-9]/.test(x);
const pair=x=>keys(x,["id","revision"])&&token(x.id)&&rev(x.revision)!==null;
const ref=x=>x.id+"@"+x.revision;
const sorted=x=>[...x].sort();
function validateRegistry(rows){
  if(!Array.isArray(rows)||!rows.length)throw Error("registry");
  const map=new Map();
  for(const p of rows){
    if(!obj(p)||!token(p.id)||!rev(p.revision)||map.has(ref(p))||
       !Array.isArray(p.dependencies)||!p.dependencies.every(pair)||
       new Set(p.dependencies.map(ref)).size!==p.dependencies.length||
       !Array.isArray(p.excludes)||!p.excludes.every(pair)||
       new Set(p.excludes.map(ref)).size!==p.excludes.length||
       !Array.isArray(p.features)||p.features.some(f=>!keys(f,["id","requires"])||!token(f.id)||!unique(f.requires))||
       new Set(p.features.map(f=>f.id)).size!==p.features.length)throw Error("descriptor");
    map.set(ref(p),p);
  }
  function visit(k,active,done,edges){
    if(active.has(k)||!edges.has(k))throw Error("cycle or missing reference");
    if(done.has(k))return;
    active.add(k);for(const d of edges.get(k))visit(d,active,done,edges);active.delete(k);done.add(k);
  }
  const graph=new Map([...map].map(([k,p])=>[k,p.dependencies.map(ref)]));
  const done=new Set();for(const k of graph.keys())visit(k,new Set(),done,graph);
  for(const [k,p] of map){
    if(p.excludes.some(x=>!map.has(ref(x))||ref(x)===k))throw Error("invalid exclusion");
    const graph=new Map(p.features.map(f=>[f.id,f.requires])),done=new Set();
    for(const f of graph.keys())visit(f,new Set(),done,graph);
  }
  return map;
}
function compose(rows,selection){
  let map;try{map=validateRegistry(rows)}catch{return {status:"INVALID_REGISTRY"}}
  if(!Array.isArray(selection)||!selection.length||selection.some(s=>!keys(s,["id","revision","features"])||
      !token(s.id)||!rev(s.revision)||!unique(s.features))||
      new Set(selection.map(s=>s.id)).size!==selection.length)return {status:"INVALID_SELECTION"};
  const selected=new Map(selection.map(s=>[s.id,s]));
  const ordered=[...selection].sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);
  for(const s of ordered){
    const p=map.get(ref(s));
    if(!p)return {status:"UNKNOWN_REVISION",profile:ref(s)};
    for(const f of sorted(s.features)){
      const spec=p.features.find(x=>x.id===f);
      if(!spec)return {status:"UNKNOWN_FEATURE",profile:ref(s),feature:f};
      for(const d of sorted(spec.requires))if(!s.features.includes(d))
        return {status:"MISSING_FEATURE_DEPENDENCY",profile:ref(s),feature:f,dependency:d};
    }
    for(const d of [...p.dependencies].sort((a,b)=>ref(a)<ref(b)?-1:ref(a)>ref(b)?1:0)){
      const found=selected.get(d.id);
      if(!found)return {status:"MISSING_DEPENDENCY",profile:ref(s),dependency:ref(d)};
      if(found.revision!==d.revision)return {status:"INCOMPATIBLE_DEPENDENCY",profile:ref(s),dependency:ref(d)};
    }
    for(const x of p.excludes)if(selected.get(x.id)?.revision===x.revision)
      return {status:"INCOMPATIBLE_COMBINATION",profile:ref(s),conflict:ref(x)};
  }
  return {status:"OK",selected:ordered.map(s=>({id:s.id,revision:s.revision,features:sorted(s.features)}))};
}
function endpoint(x){
  if(!keys(x,["contract","revisions"])||typeof x.contract!=="string"||!x.contract.length||
      !Array.isArray(x.revisions)||!x.revisions.length)return null;
  const map=new Map();
  for(const r of x.revisions){
    if(!keys(r,["revision","digest","representations","offered","required"])||!rev(r.revision)||
       !digest(r.digest)||map.has(r.revision)||!unique(r.representations)||!r.representations.length||
       !unique(r.offered)||!unique(r.required)||r.required.some(f=>!r.offered.includes(f)))return null;
    map.set(r.revision,r);
  }
  return map;
}
function negotiate(left,right,pins){
  const l=endpoint(left),r=endpoint(right);
  if(!l||!r||!Array.isArray(pins)||pins.some(p=>!keys(p,["contract","revision","digest"])||
       typeof p.contract!=="string"||!p.contract.length||!rev(p.revision)||!digest(p.digest))||
       new Set(pins.map(p=>JSON.stringify([p.contract,p.revision]))).size!==pins.length)return {status:"INVALID"};
  if(left.contract!==right.contract)return {status:"CONTRACT"};
  const versions=[...l.keys()].filter(x=>r.has(x)).sort((a,b)=>{
    const x=rev(a),y=rev(b);return y[0]-x[0]||y[1]-x[1]||y[2]-x[2];
  });
  for(const v of versions){
    const a=l.get(v),b=r.get(v),p=pins.find(x=>x.contract===left.contract&&x.revision===v);
    if(!p||a.digest!==b.digest||a.digest!==p.digest)continue;
    const representations=sorted(a.representations.filter(x=>b.representations.includes(x)));
    const features=sorted(a.offered.filter(x=>b.offered.includes(x)));
    if(!representations.length||[...a.required,...b.required].some(x=>!features.includes(x)))continue;
    return {status:"OK",context:{contract:left.contract,revision:v,digest:p.digest,
      representation:representations[0],features}};
  }
  return {status:"INCOMPATIBLE"};
}
function verify(model,fixtures){
  const rows=[...model.profiles,...model.synthetic_profiles];
  let compositions=0,negotiations=0,registryRefusals=0;
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  for(const f of fixtures.compositions){
    const before=JSON.stringify(f.selection);
    const got=compose(rows,f.selection);
    if(!same(got,f.expected)||JSON.stringify(f.selection)!==before)throw Error(f.id+": "+JSON.stringify(got));
    compositions++;
  }
  for(const f of fixtures.negotiations){
    const before=JSON.stringify(f);
    const got=negotiate(f.left,f.right,f.pins);
    if(!same(got,f.expected)||JSON.stringify(f)!==before)throw Error(f.id+": "+JSON.stringify(got));
    negotiations++;
  }
  for(const f of fixtures.registries){
    let rejected=false;try{validateRegistry(f.rows)}catch{rejected=true}
    if(!rejected)throw Error(f.id);registryRefusals++;
  }
  return {compositions,negotiations,registryRefusals};
}
export { validateRegistry, compose, negotiate, verify };
