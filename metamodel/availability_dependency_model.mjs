// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/** Synthetic availability and dependency composition review; no transport. */
const token=x=>typeof x==="string"&&/^[A-Za-z][A-Za-z0-9._-]{0,63}$/.test(x);
const uint=x=>Number.isSafeInteger(x)&&x>=0;
const clone=x=>JSON.parse(JSON.stringify(x));

function newGraph(){
  return {services:{},processed:[]};
}

function declare(graph,service,dependencies,available){
  const refusal=status=>({status});
  if(!token(service)||!Array.isArray(dependencies)||!dependencies.every(token)||dependencies.includes(service)||typeof available!=="boolean")return refusal("INVALID");
  if(service in graph.services)return refusal("DUPLICATE_SERVICE");
  graph.services[service]={available,dependencies:[...dependencies]};
  return {status:"DECLARED"};
}

function setAvailable(graph,service,available){
  if(!token(service)||typeof available!=="boolean")return {status:"INVALID"};
  if(!(service in graph.services))return {status:"UNKNOWN_SERVICE"};
  graph.services[service].available=available;
  return {status:"OK"};
}

function effective(graph,service,visiting=[]){
  if(!(service in graph.services))return "UNKNOWN_SERVICE";
  if(visiting.includes(service))return "CYCLIC_DEPENDENCY";
  const row=graph.services[service];
  if(!row.available)return "UNAVAILABLE";
  for(const name of row.dependencies){
    if(visiting.includes(name))return "CYCLIC_DEPENDENCY";
    if(!(name in graph.services))return "DEPENDENCY_MISSING";
    if(!graph.services[name].available)return "DEPENDENCY_UNAVAILABLE";
    const outcome=effective(graph,name,[...visiting,service]);
    if(outcome!=="AVAILABLE")return outcome;
  }
  return "AVAILABLE";
}

function invoke(graph,service,requestId,time,deadline){
  const refusal=status=>({status});
  if(!token(service)||!token(requestId)||!uint(time)||!uint(deadline))return refusal("INVALID");
  if(!(service in graph.services))return refusal("UNKNOWN_SERVICE");
  if(graph.processed.includes(requestId))return refusal("DUPLICATE_REQUEST");
  if(time>deadline)return refusal("DEADLINE_EXCEEDED");
  const outcome=effective(graph,service);
  if(outcome!=="AVAILABLE")return refusal(outcome);
  graph.processed.push(requestId);
  return {status:"COMPLETED",response:{service,request_id:requestId}};
}

const REFUSALS=new Set(["INVALID","DUPLICATE_SERVICE","UNKNOWN_SERVICE","DUPLICATE_REQUEST","DEADLINE_EXCEEDED","UNAVAILABLE","DEPENDENCY_MISSING","DEPENDENCY_UNAVAILABLE","CYCLIC_DEPENDENCY"]);
const CALLS={
  declare:(g,a)=>declare(g,a.service,a.dependencies,a.available),
  set_available:(g,a)=>setAvailable(g,a.service,a.available),
  effective:(g,a)=>({status:effective(g,a.service)}),
  invoke:(g,a)=>invoke(g,a.service,a.request_id,a.time,a.deadline)
};

function verify(f){
  const counts={graphs:0,steps:0};
  for(const c of f.graphs??[]){
    const graph=newGraph();
    for(const s of c.steps){
      const before=clone(graph);
      const got=CALLS[s.call.method](graph,s.call.args);
      if(JSON.stringify(got)!==JSON.stringify(s.expected))throw Error(c.id+": "+JSON.stringify(got));
      if(REFUSALS.has(got.status)&&JSON.stringify(graph)!==JSON.stringify(before))throw Error(c.id+": refusal mutated graph");
      counts.steps++;
    }
    counts.graphs++;
  }
  return counts;
}

export {newGraph,declare,setAvailable,effective,invoke,verify};