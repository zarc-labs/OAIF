// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Review-only operation-scoped status descriptions, no recovery authority.
export function compileOutcomes(model){
 const require=ok=>{if(!ok)throw new TypeError("invalid outcome review input");};
 const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
 const obj=o=>o!==null&&typeof o==="object"&&!Array.isArray(o)&&(Object.getPrototypeOf(o)===Object.prototype||Object.getPrototypeOf(o)===null);
 const keys=(o,req,opt=[])=>obj(o)&&req.every(k=>own(o,k))&&Object.keys(o).every(k=>req.includes(k)||opt.includes(k));
 const token=x=>typeof x==="string"&&x.length<=80&&/^[A-Za-z][A-Za-z0-9._-]*$/.test(x)&&!/\s/.test(x);
 const local=x=>typeof x==="boolean"||token(x);
 const sha=x=>typeof x==="string"&&x.length===40&&/^[0-9a-f]{40}$/.test(x);
 const enums={decision:["accepted","refused","indeterminate"],result:["required","forbidden"],effect:["unchanged","may-change"],availability:["available","unavailable","not-applicable"],quality:["unassessed","synchronized","holdover","lost"],recovery:["caller-decision","correct-input","review-context"],severity:["unassessed","information","warning"]};
 require(keys(model,["format","status","normative_admission","sources","operations"])&&model.format==="oaif.common-outcomes-review/1"&&model.status==="REVIEW_ONLY"&&model.normative_admission===false&&obj(model.sources)&&Object.keys(model.sources).length>0&&Object.keys(model.sources).length<=32&&Array.isArray(model.operations)&&model.operations.length>0&&model.operations.length<=64);
 const sources=new Map(),ops=new Map();
 for(const [id,s] of Object.entries(model.sources)){
  require(token(id)&&keys(s,["path","commit","blob"])&&typeof s.path==="string"&&/^conformance\/[A-Za-z0-9_]+\.(?:py|mjs)$/.test(s.path)&&!/\s/.test(s.path)&&sha(s.commit)&&sha(s.blob));
  sources.set(id,Object.freeze({...s}));
 }
 for(const o of model.operations){
  require(keys(o,["id","source","rows"])&&token(o.id)&&!ops.has(o.id)&&sources.has(o.source)&&Array.isArray(o.rows)&&o.rows.length>0&&o.rows.length<=32);
  const rows=new Map();
  for(const r of o.rows){
   require(keys(r,["local","category",...Object.keys(enums)])&&local(r.local)&&!rows.has(r.local)&&token(r.category)&&Object.entries(enums).every(([k,v])=>v.includes(r[k])));
   require(r.decision==="accepted"||(r.result==="forbidden"&&r.effect==="unchanged"));
   require(r.availability!=="unavailable"||r.result==="forbidden");
   require(r.availability!=="available"||r.result==="required");
   require(r.quality!=="lost"||r.availability==="unavailable");
   require(!["synchronized","holdover"].includes(r.quality)||r.availability==="available");
   rows.set(r.local,Object.freeze({...r}));
  }
  ops.set(o.id,{source:sources.get(o.source),rows});
 }
 function lookup(operation,status){
  require(token(operation)&&local(status)&&ops.has(operation));
  const op=ops.get(operation);require(op.rows.has(status));return {op,row:op.rows.get(status)};
 }
 function classify(operation,status,context={}){
  const {op,row}=lookup(operation,status);
  require(keys(context,[],["correlation","producer","service","causes"]));
  const diagnostic={};
  for(const k of ["correlation","producer","service"])if(own(context,k)){require(token(context[k]));diagnostic[k]=context[k];}
  if(own(context,"causes")){
   require(Array.isArray(context.causes)&&context.causes.length<=8);
   diagnostic.causes=Array.from({length:context.causes.length},(_,i)=>{
    const c=context.causes[i];require(keys(c,["operation","local"]));lookup(c.operation,c.local);return {operation:c.operation,local:c.local};
   });
  }
  return {format:"oaif.outcome-description-review/1",operation,source:{...op.source},...row,context:diagnostic};
 }
 function checkEvidence(operation,status,evidence){
  const {row}=lookup(operation,status);
  require(keys(evidence,["result_present","state_changed"])&&typeof evidence.result_present==="boolean"&&typeof evidence.state_changed==="boolean");
  return evidence.result_present===(row.result==="required")&&(row.effect==="may-change"||!evidence.state_changed);
 }
 return Object.freeze({classify,checkEvidence});
}
