// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from 'node:fs';
import {compileOutcomes} from './common_outcomes.mjs';
function runCases(model,fixture,compile){
 const check=(ok,id)=>{if(!ok)throw new Error(id);};
 const canonical=v=>v===null||typeof v!=="object"?JSON.stringify(v):Array.isArray(v)?"["+v.map(canonical).join(",")+"]":"{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+canonical(v[k])).join(",")+"}";
 const eq=(a,b)=>canonical(a)===canonical(b),clone=x=>JSON.parse(JSON.stringify(x));
 const engine=compile(model);
 const reject=(fn,id)=>{let refused=false;try{fn();}catch(e){if(!(e instanceof TypeError))throw e;refused=true;}check(refused,id);};
 for(const v of fixture.vectors){
  const r=engine.classify(v.operation,v.local,v.context);
  check(r.operation===v.operation&&r.local===v.local&&eq(r.context,v.context),v.id+" identity/context");
  for(const [k,value] of Object.entries(v.expected))check(eq(r[k],value),v.id+" "+k);
 }
 let rows=0,evidence=0;
 for(const o of model.operations)for(const r of o.rows){
  const d=engine.classify(o.id,r.local);
  for(const [k,v] of Object.entries(r))check(eq(d[k],v),"row "+o.id);
  check(eq(d.source,model.sources[o.source]),"source "+o.id);rows++;
  for(const result_present of [false,true])for(const state_changed of [false,true]){
   const expected=result_present===(r.result==="required")&&(r.effect==="may-change"||!state_changed);
   check(engine.checkEvidence(o.id,r.local,{result_present,state_changed})===expected,"evidence "+o.id);evidence++;
  }
 }
 const change=fn=>{const m=clone(model);fn(m);return m;};
 const bad=[
  change(m=>m.normative_admission=true),change(m=>m.operations.push(m.operations[0])),change(m=>m.operations[0].rows.push(m.operations[0].rows[0])),
  change(m=>m.operations[0].source="missing"),change(m=>m.sources.numeric.blob="unknown"),change(m=>m.sources.numeric.path="../bad.py"),
  change(m=>m.operations[0].rows[1].effect="may-change"),change(m=>m.operations[0].rows[1].result="required"),change(m=>m.operations[0].rows[0].availability="unavailable"),
  change(m=>m.operations[0].rows[0].quality="lost"),change(m=>m.operations[0].rows[0].recovery="retry-now"),change(m=>m.operations[0].rows[0].severity="fatal"),change(m=>m.operations[0].rows[0].local=1)
 ];
 for(const [i,m] of bad.entries())reject(()=>compile(m),"bad-model "+i);
 const inputs=[
  ()=>engine.classify("missing","OK"),()=>engine.classify("numeric.scale","LOST"),()=>engine.classify("types.admit","false"),()=>engine.classify("types.admit",0),
  ()=>engine.classify("numeric.scale","OK",{message:"arbitrary payload"}),()=>engine.classify("numeric.scale","OK",{correlation:"bad\n"}),
  ()=>engine.classify("numeric.scale","OK",{causes:Array(9).fill({operation:"numeric.scale",local:"INVALID"})}),
  ()=>engine.classify("numeric.scale","OK",{causes:[{operation:"numeric.scale",local:"LOST"}]}),
  ()=>engine.classify("numeric.scale","OK",{causes:new Array(1)}),
  ()=>engine.classify("numeric.scale","OK",null),()=>engine.checkEvidence("numeric.scale","OK",{result_present:1,state_changed:false}),
  ()=>engine.checkEvidence("numeric.scale","OK",{result_present:true,state_changed:false,extra:true})
 ];
 for(const [i,fn] of inputs.entries())reject(fn,"bad-input "+i);
 const mutable=clone(model),isolated=compile(mutable);mutable.operations[0].rows[0].decision="refused";
 const first=isolated.classify("numeric.scale","OK");first.source.commit="changed";first.decision="refused";
 check(isolated.classify("numeric.scale","OK").decision==="accepted"&&isolated.classify("numeric.scale","OK").source.commit===model.sources.numeric.commit,"isolation");
 return {explicit_vectors:fixture.vectors.length,source_status_rows:rows,evidence_cases:evidence,invalid_models:bad.length,invalid_inputs:inputs.length,isolation:1};
}
const read=path=>JSON.parse(readFileSync(new URL(path,import.meta.url),'utf8'));
const model=read('../idl/draft-common-outcome-model-v1.json');
const fixture=read('../test-vectors/draft-common-outcome-model-v1.json');
if(fixture.format!=='oaif.common-outcome-vectors/1'||fixture.status!=='REVIEW_ONLY'||!Array.isArray(fixture.vectors)||!fixture.vectors.length||new Set(fixture.vectors.map(v=>v.id)).size!==fixture.vectors.length)throw new Error('invalid fixture');
console.log(JSON.stringify(runCases(model,fixture,compileOutcomes)));
