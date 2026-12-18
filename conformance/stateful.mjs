// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Review state models. Independent-implementation status: this module and
// conformance/stateful.py were authored in the same campaign and are
// transliterations of one algorithm (identical ceil(elapsed*drift/1000) growth,
// identical guard order, identical elapsed>holdover test, identical
// original-anchor projection). They are cross-language agreement evidence, not
// independent organizational conformance. They must now agree by clause with
// OAIF-CL-VDM-001..009 in idl/version-domain-v1.json. No hardware effects or
// host clock reads.
// Version domain (OAIF-CL-VDM-001/002/003): an endpoint revision pair component
// is an unsigned integer 0..MAX_COMPONENT, at most five digits, no leading zero.
import {admit} from './observation.mjs';
const MAX_COMPONENT=65535;
const MAX=Number.MAX_SAFE_INTEGER;
const uint=(n,max=MAX)=>Number.isSafeInteger(n)&&n>=0&&n<=max;
const token=s=>typeof s==='string'&&/^[A-Za-z][A-Za-z0-9._-]{0,63}(?![\s\S])/.test(s);
const own=(o,k)=>Object.hasOwn(o,k);
export function anchor(domain,epoch,local,reference,base,source,drift,accuracy,holdover){
  if(!token(domain)||!token(epoch)||![local,reference,base,source,accuracy,holdover].every(x=>uint(x))||
     !uint(drift,1000000)||base<source||accuracy===0||holdover===0)throw new TypeError('invalid anchor');
  return {domain,epoch,local,reference,base,source,drift,accuracy,holdover,last:local,sourceLost:false,lost:false};
}
export function project(state,now,loss=false){
  if(!uint(now)||typeof loss!=='boolean')return [state,['INVALID',null,null]];
  if(state.lost||now<state.last)return [{...state,lost:true},['LOST',null,null]];
  const elapsed=BigInt(now)-BigInt(state.local);
  const uncertainty=BigInt(state.base)+(elapsed*BigInt(state.drift)+999n)/1000n;
  const time=BigInt(state.reference)+elapsed;
  const sourceLost=state.sourceLost||loss;
  const degraded=sourceLost||uncertainty>BigInt(state.accuracy);
  const next={...state,last:now,sourceLost};
  if(time>BigInt(MAX)||uncertainty>BigInt(MAX)||(degraded&&elapsed>BigInt(state.holdover)))
    return [{...next,lost:true},['LOST',null,null]];
  return [next,[degraded?'HOLDOVER':'SYNCHRONIZED',Number(time),Number(uncertainty)]];
}
export function beginSequence(producer,epoch,domain){
  if(![producer,epoch,domain].every(token))throw new TypeError('invalid sequence identity');
  return {producer,epoch,domain,sequence:null,timestamp:null};
}
export function observe(state,record){
  if(!admit(record))return [state,'INVALID'];
  if(record.producer!==state.producer||record.epoch!==state.epoch||record.clock_domain!==state.domain)
    return [state,'INCOMPATIBLE'];
  if(state.sequence!==null&&(record.sequence<=state.sequence||record.timestamp_ms<state.timestamp))
    return [state,'OUT_OF_ORDER'];
  return [{...state,sequence:record.sequence,timestamp:record.timestamp_ms},'OK'];
}
const transitions={STOPPED:['STARTING'],STARTING:['READY','FAILED'],READY:['DEGRADED','STOPPED','FAILED'],
                   DEGRADED:['READY','STOPPED','FAILED'],FAILED:['STOPPED']};
export function serviceRegistry(deps){
  if(!deps||typeof deps!=='object'||Array.isArray(deps)||Object.keys(deps).length===0)throw new TypeError('invalid registry');
  const ids=Object.keys(deps);
  for(const id of ids){
    const values=deps[id];
    if(!token(id)||!Array.isArray(values)||values.some(d=>!token(d)||d===id||!own(deps,d))||
       new Set(values).size!==values.length)throw new TypeError('invalid dependency');
  }
  const done=new Set();
  while(done.size<ids.length){
    const ready=ids.filter(id=>!done.has(id)&&deps[id].every(d=>done.has(d)));
    if(!ready.length)throw new TypeError('dependency cycle');
    ready.forEach(id=>done.add(id));
  }
  return Object.fromEntries(ids.map(id=>[id,'STOPPED']));
}
export function transition(deps,states,service,target,preconditions,elapsed,deadline){
  const initial=serviceRegistry(deps),ids=Object.keys(initial);
  if(!states||typeof states!=='object'||Object.keys(states).length!==ids.length||
     ids.some(id=>!own(states,id)||!own(transitions,states[id]))||
     !own(states,service)||!transitions[states[service]].includes(target)||
     preconditions!==true||!uint(elapsed)||!uint(deadline)||deadline===0||elapsed>deadline)
    return [states,'REFUSED'];
  if(target==='READY'&&deps[service].some(id=>states[id]!=='READY'))return [states,'REFUSED'];
  const next={...states,[service]:target};
  for(;;){
    const degraded=ids.filter(id=>next[id]==='READY'&&deps[id].some(dep=>next[dep]!=='READY'));
    if(!degraded.length)return [next,'OK'];
    degraded.forEach(id=>next[id]='DEGRADED');
  }
}
// Endpoint shape, OAIF-CL-VDM-005: exactly the keys contract, revisions,
// offered, required. Revisions are endpoint revision PAIRS (arity 2), not
// triples: OAIF-CL-VDM-003. Components bounded per OAIF-CL-VDM-001/002;
// uniqueness per OAIF-CL-VDM-006; required-subset-of-offered per
// OAIF-CL-VDM-009. conformance/stateful.py enforces the same five clauses.
function endpoint(e){
  if(!e||typeof e!=='object'||Array.isArray(e)||Object.keys(e).sort().join(',')!=='contract,offered,required,revisions'||
     typeof e.contract!=='string'||!e.contract||!Array.isArray(e.revisions)||!e.revisions.length)return false;
  const rev=e.revisions;
  if(rev.some(r=>!Array.isArray(r)||r.length!==2||!r.every(x=>uint(x,MAX_COMPONENT)))||
     new Set(rev.map(r=>r.join('.'))).size!==rev.length)return false;
  for(const key of ['offered','required']){
    if(!Array.isArray(e[key])||!e[key].every(token)||new Set(e[key]).size!==e[key].length)return false;
  }
  return e.required.every(x=>e.offered.includes(x));
}
export function negotiate(left,right){
  if(!endpoint(left)||!endpoint(right))return ['INVALID',null];
  const common=left.revisions.filter(a=>right.revisions.some(b=>a[0]===b[0]&&a[1]===b[1]));
  const features=left.offered.filter(x=>right.offered.includes(x)).sort();
  if(left.contract!==right.contract||!common.length||[...left.required,...right.required].some(x=>!features.includes(x)))
    return ['INCOMPATIBLE',null];
  // Selection, OAIF-CL-VDM-007: numerically greatest common pair (major first,
  // then minor). Pairs are unique, so no further tie-break is reachable.
  common.sort((a,b)=>b[0]-a[0]||b[1]-a[1]);
  return ['OK',{revision:common[0],features}];
}
