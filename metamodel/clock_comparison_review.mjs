// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/** Review-only interval comparison. No clock I/O or calibration assurance. */
const MAX=9007199254740991n;
const keys=(v,k)=>v!==null&&typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).length===k.length&&k.every(x=>Object.prototype.hasOwnProperty.call(v,x));
const token=v=>typeof v==="string"&&/^[A-Za-z][A-Za-z0-9._-]{0,63}$/.test(v)&&!/[\r\n]/.test(v);
function number(v){
  if(typeof v!=="string"||v.length>16||!/^(0|[1-9][0-9]*)$/.test(v)||/[\r\n]/.test(v))throw Error("invalid");
  const x=BigInt(v);if(x>MAX)throw Error("invalid");return x;
}
function identity(v){
  if(!keys(v,["domain","epoch"])||!token(v.domain)||!token(v.epoch))throw Error("invalid");
  return v;
}
const same=(a,b)=>a.domain===b.domain&&a.epoch===b.epoch;
function interval(v){
  if(!Array.isArray(v)||v.length!==2)throw Error("invalid");
  const a=v.map(number);if(a[0]>a[1])throw Error("invalid");return a;
}
function record(v){
  if(!keys(v,["clock","interval_us"]))throw Error("invalid");
  return {clock:identity(v.clock),interval:v.interval_us===null?null:interval(v.interval_us)};
}
function mapping(v){
  if(v===null)return null;
  if(!keys(v,["source","reference","valid_us","local_anchor_us","reference_anchor_us","error_bound_us"]))throw Error("invalid");
  const source=identity(v.source),reference=identity(v.reference),valid=interval(v.valid_us),local=number(v.local_anchor_us),ref=number(v.reference_anchor_us),error=number(v.error_bound_us);
  if(local<valid[0]||local>valid[1])throw Error("invalid");
  return {source,reference,valid,local,ref,error};
}
function project(r,m){
  if(r.interval[0]<m.valid[0]||r.interval[1]>m.valid[1])return {status:"OUTSIDE_VALIDITY"};
  const a=r.interval[0]-m.local+m.ref-m.error,b=r.interval[1]-m.local+m.ref+m.error;
  if(a<0n||b>MAX)return {status:"OUT_OF_RANGE"};
  return {status:"OK",interval:[a,b]};
}
function compare(q){
  let a,b,l,r;
  try{
    if(!keys(q,["left","right","left_mapping","right_mapping"]))throw Error("invalid");
    a=record(q.left);b=record(q.right);l=mapping(q.left_mapping);r=mapping(q.right_mapping);
  }catch{return {status:"INVALID"};}
  if(a.interval===null||b.interval===null)return {status:"UNAVAILABLE"};
  let reference,left,right;
  if(same(a.clock,b.clock)){
    if(l!==null||r!==null)return {status:"INCOMPATIBLE"};
    reference=a.clock;left=a.interval;right=b.interval;
  }else{
    if(l===null||r===null||!same(l.source,a.clock)||!same(r.source,b.clock)||!same(l.reference,r.reference))return {status:"INCOMPATIBLE"};
    reference=l.reference;
    const lp=project(a,l),rp=project(b,r);
    if(lp.status!=="OK")return {status:lp.status};
    if(rp.status!=="OK")return {status:rp.status};
    left=lp.interval;right=rp.interval;
  }
  const status=left[1]<right[0]?"BEFORE":right[1]<left[0]?"AFTER":"OVERLAP";
  return {status,reference:{...reference},left_us:left.map(String),right_us:right.map(String)};
}
export { compare };
