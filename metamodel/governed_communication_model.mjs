// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/** Synthetic governed communication contract review: channels and sessions, no transport. */
const token=x=>typeof x==="string"&&/^[A-Za-z][A-Za-z0-9._-]{0,63}$/.test(x);
const version=x=>typeof x==="string"&&/^(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}$/.test(x)&&x.split(".").every(n=>Number(n)<=65535);
const uint=x=>Number.isSafeInteger(x)&&x>=0;
const clone=x=>JSON.parse(JSON.stringify(x));
const MODES=["request-response","pubsub"];

function contractOf(value){
  if(!value||typeof value!=="object"||Array.isArray(value))return null;
  const keys=Object.keys(value).sort();
  if(keys.length!==2||keys[0]!=="id"||keys[1]!=="revision")return null;
  if(!token(value.id)||!version(value.revision))return null;
  return {id:value.id,revision:value.revision};
}

function compatible(left,right){
  if(contractOf(left)===null||contractOf(right)===null)throw Error("contract");
  if(left.id!==right.id)return "UNKNOWN_CONTRACT";
  if(left.revision!==right.revision)return "INCOMPATIBLE_REVISION";
  return "COMPATIBLE";
}

function openChannel(contract,mode){
  const identity=contractOf(contract);
  if(identity===null||!MODES.includes(mode))throw Error("channel");
  return {contract:identity,mode,phase:"OPEN",requests:{},last:null};
}

function begin(channel,requestId,deadline){
  const refusal=status=>({status});
  if(channel.phase!=="OPEN")return refusal("LIFECYCLE_VIOLATION");
  if(!token(requestId)||!uint(deadline))return refusal("INVALID");
  if(requestId in channel.requests)return refusal("DUPLICATE_REQUEST");
  channel.requests[requestId]={deadline,phase:"PENDING"};
  return {status:"OK"};
}

function settle(channel,requestId,kind,time){
  const refusal=status=>({status});
  if(channel.phase!=="OPEN")return refusal("LIFECYCLE_VIOLATION");
  if(!token(requestId)||!["complete","refuse","expire"].includes(kind)||!uint(time))return refusal("INVALID");
  const request=channel.requests[requestId];
  if(request===undefined)return refusal("UNKNOWN_REQUEST");
  if(request.phase!=="PENDING")return refusal("LIFECYCLE_VIOLATION");
  if(kind==="expire"){
    if(time<=request.deadline)return refusal("NOT_DUE");
    request.phase="TIMED_OUT";
    return {status:"OK"};
  }
  if(time>request.deadline)return refusal("DEADLINE_EXCEEDED");
  request.phase=kind==="complete"?"COMPLETED":"REFUSED";
  return {status:"OK"};
}

function close(channel){
  if(channel.phase!=="OPEN")return {status:"LIFECYCLE_VIOLATION"};
  channel.phase="CLOSED";
  return {status:"OK"};
}

function publish(channel,sequence,value){
  const refusal=status=>({status});
  if(channel.mode!=="pubsub")return refusal("MODE_NOT_GOVERNED");
  if(channel.phase!=="OPEN")return refusal("LIFECYCLE_VIOLATION");
  if(!uint(sequence)||!(uint(value)||token(value)))return refusal("INVALID");
  if(channel.last!==null&&sequence<=channel.last)return refusal("DUPLICATE_PUBLICATION");
  channel.last=sequence;
  return {status:"PUBLISHED"};
}

const REFUSALS=new Set(["INVALID","DUPLICATE_REQUEST","LIFECYCLE_VIOLATION","UNKNOWN_REQUEST","NOT_DUE","DEADLINE_EXCEEDED","MODE_NOT_GOVERNED","DUPLICATE_PUBLICATION"]);
const CALLS={
  begin:(c,a)=>begin(c,a.request_id,a.deadline),
  settle:(c,a)=>settle(c,a.request_id,a.kind,a.time),
  close:(c,a)=>close(c),
  publish:(c,a)=>publish(c,a.sequence,a.value)
};

function verify(f){
  const counts={channels:0,steps:0,compatibilityCases:0};
  for(const c of f.compatibility??[]){
    const got=compatible(c.left,c.right);
    if(got!==c.expected)throw Error(c.id+": "+got);
    counts.compatibilityCases++;
  }
  for(const c of f.channels??[]){
    const channel=openChannel(c.contract,c.mode);
    for(const s of c.steps){
      const before=clone(channel);
      const got=CALLS[s.call.method](channel,s.call.args);
      if(JSON.stringify(got)!==JSON.stringify(s.expected))throw Error(c.id+": "+JSON.stringify(got));
      if(REFUSALS.has(got.status)&&JSON.stringify(channel)!==JSON.stringify(before))throw Error(c.id+": refusal mutated channel");
      counts.steps++;
    }
    counts.channels++;
  }
  return counts;
}

export {compatible,openChannel,begin,settle,close,publish,verify};