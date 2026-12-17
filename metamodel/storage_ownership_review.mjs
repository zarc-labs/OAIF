// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/** Review-only serialized single-slot ownership; no actual memory or executor. */
const MAX=Number.MAX_SAFE_INTEGER;
const uint=x=>Number.isSafeInteger(x)&&x>=0;
const token=x=>typeof x==="string"&&x.length>=1&&x.length<=64&&/^[A-Za-z]/.test(x)&&!/[^A-Za-z0-9._-]/.test(x);
const fields=(x,k)=>x!==null&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===k.length&&k.every(y=>Object.prototype.hasOwnProperty.call(x,y));
const empty=generation=>({generation,owner:null,request:null,cancel_requested:false,terminal:null,access_ceased:false});
function replay(input){
  if(!fields(input,["initial_generation","events"])||!uint(input.initial_generation)||!Array.isArray(input.events)||input.events.length>128)return {status:"INVALID"};
  let state=empty(input.initial_generation);
  const steps=[];
  for(const e of input.events){
    let status="REFUSED";
    const k=e?.kind;
    if(k==="acquire"){
      if(!fields(e,["kind","owner"])||!token(e.owner))status="INVALID";
      else if(state.owner!==null)status="BUSY";
      else if(state.generation===MAX)status="EXHAUSTED";
      else{state={...empty(state.generation+1),owner:e.owner};status="OK";}
    }else{
      const common=["kind","owner","generation"];
      const required=k==="submit"?[...common,"request"]:k==="release"?common:k==="terminal"?[...common,"request","outcome"]:["cancel","cease"].includes(k)?[...common,"request"]:null;
      if(required===null||!fields(e,required)||!token(e.owner)||!uint(e.generation)||(required.includes("request")&&!token(e.request))||(k==="terminal"&&!["COMPLETED","CANCELLED","FAILED"].includes(e.outcome)))status="INVALID";
      else if(state.owner===null||state.owner!==e.owner||state.generation!==e.generation)status="STALE_OR_FOREIGN";
      else if(k==="release"){
        if(state.request===null||(state.terminal!==null&&state.access_ceased)){state=empty(state.generation);status="OK";}
      }else if(k==="submit"){
        if(state.request===null){state={...state,request:e.request};status="OK";}
      }else if(state.request===null||state.request!==e.request)status="STALE_OR_FOREIGN";
      else if(k==="cancel"){
        if(state.terminal===null&&!state.cancel_requested){state={...state,cancel_requested:true};status="OK";}
      }else if(k==="terminal"){
        if(state.terminal===null&&(e.outcome!=="CANCELLED"||state.cancel_requested)){state={...state,terminal:e.outcome};status="OK";}
      }else if(k==="cease"){
        if(!state.access_ceased){state={...state,access_ceased:true};status="OK";}
      }
    }
    steps.push({status,state:{...state}});
  }
  return {status:"OK",steps};
}
export { replay };
