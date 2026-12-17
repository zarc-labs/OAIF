// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from 'node:fs';
import {compileDependencyResolver} from './dependency_negotiation.mjs';
function runCases(catalogue,fixture,compile,legacy){
 const check=(ok,id)=>{if(!ok)throw new Error(id);};
 const canonical=v=>v===null||typeof v!=="object"?JSON.stringify(v):Array.isArray(v)?"["+v.map(canonical).join(",")+"]":"{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+canonical(v[k])).join(",")+"}";
 const eq=(a,b)=>canonical(a)===canonical(b), clone=x=>JSON.parse(JSON.stringify(x));
 const summarize=r=>r.status==="OK"?{status:r.status,selection:r.plan.map(p=>[p.contract,p.revision,p.representation.id,p.features,p.dependencies])}:r;
 const engine=compile(catalogue);
 for(const v of fixture.vectors){
  const got=summarize(engine.resolve(v.left,v.right,v.roots,v.maxStates));
  check(eq(got,v.expected),v.id+" got "+JSON.stringify(got));
  const reversed=clone(v);reversed.left.contracts.reverse();reversed.right.contracts.reverse();reversed.roots.reverse();
  for(const e of [reversed.left,reversed.right])for(const c of e.contracts)c.revisions.reverse();
  check(eq(summarize(engine.resolve(reversed.left,reversed.right,reversed.roots,v.maxStates)),v.expected),v.id+" order");
 }
 const changed=fn=>{const c=clone(catalogue);fn(c);return c;};
 const bad=[
 changed(c=>c.normative_admission=true),
 changed(c=>c.contracts.push(c.contracts[0])),
 changed(c=>c.contracts[0].revisions.push(c.contracts[0].revisions[0])),
 changed(c=>c.contracts[0].revisions[0].digest="bad"),
 changed(c=>c.contracts[0].revisions[0].representations.push(c.contracts[0].revisions[0].representations[0])),
 changed(c=>c.contracts[0].revisions[0].dependencies[0].contract="missing"),
 changed(c=>c.contracts[0].revisions[0].dependencies[0].revisions=["9.0.0"]),
 changed(c=>c.contracts[0].revisions[0].dependencies[1].when_feature="undeclared"),
 changed(c=>c.contracts[0].revisions[0].dependencies[0].features=["unknown"]),
 changed(c=>c.contracts[0].revisions[0].dependencies.push(c.contracts[0].revisions[0].dependencies[0])),
 changed(c=>c.contracts[0].revisions[0].revision="2.00.0"),
 changed(c=>c.contracts[0].revisions[0].representations[0].digest="f".repeat(63))
 ];
 for(const [i,c] of bad.entries()){let refused=false;try{compile(c);}catch(e){if(!(e instanceof TypeError))throw e;refused=true;}check(refused,"bad-catalogue "+i);}
 const v=fixture.vectors[0],mutable=clone(catalogue),isolated=compile(mutable);
 mutable.contracts[0].revisions[0].digest="0".repeat(64);
 const plan=isolated.resolve(v.left,v.right,v.roots);
 check(plan.status==="OK","catalogue isolation");
 plan.plan[0].features.push("injected");plan.plan[0].representation.digest="0".repeat(64);
 check(eq(summarize(isolated.resolve(v.left,v.right,v.roots)),v.expected),"result isolation");
 let legacyCases=0;
 const legacyRep=id=>({id,digest:"f".repeat(64)});
 for(const v of legacy.vectors){
  const adapt=e=>({contracts:[{id:e.contract,revisions:e.revisions.map(r=>({...r,representations:r.representations.map(legacyRep)}))}]});
  const allFeatures=[...new Set(v.left.revisions.flatMap(r=>r.offered).concat(v.right.revisions.flatMap(r=>r.offered)))];
  const cat={format:"oaif.dependency-review/1",status:"REVIEW_ONLY",normative_admission:false,contracts:[{id:v.left.contract,revisions:[{revision:"1.0.0",digest:legacy.digest,representations:[legacyRep("parsed-json")],features:allFeatures,dependencies:[]}]}]};
  const actual=compile(cat).resolve(adapt(v.left),adapt(v.right),[{contract:v.left.contract,revisions:["1.0.0"],features:[]}]);
  check(actual.status===(v.expected==="OK"?"OK":"NO_SOLUTION"),"legacy "+v.id);legacyCases++;
 }
 return {explicit_vectors:fixture.vectors.length,order_invariance:fixture.vectors.length,invalid_catalogues:bad.length,isolation:2,legacy_vectors:legacyCases};
}
const read=path=>JSON.parse(readFileSync(new URL(path,import.meta.url),'utf8'));
const model=read('../idl/draft-dependency-model-v1.json');
const fixture=read('../test-vectors/draft-dependency-model-v1.json');
const legacy=read('../test-vectors/draft-negotiated-admission-v1.json');
if(fixture.format!=='oaif.dependency-vectors/1'||fixture.status!=='REVIEW_ONLY'||!Array.isArray(fixture.vectors)||!fixture.vectors.length||new Set(fixture.vectors.map(v=>v.id)).size!==fixture.vectors.length)throw new Error('invalid fixture');
console.log(JSON.stringify(runCases(model,fixture,compileDependencyResolver,legacy)));
