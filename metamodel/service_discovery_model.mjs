// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/** Synthetic local service discovery review, not a transport or normative API. */
const token=x=>typeof x==="string"&&/^[A-Za-z][A-Za-z0-9._-]{0,63}$/.test(x);
const version=x=>typeof x==="string"&&/^(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}$/.test(x)&&x.split(".").every(n=>Number(n)<=65535);
const clone=x=>JSON.parse(JSON.stringify(x));

function identityOf(value){
  if(!value||typeof value!=="object"||Array.isArray(value))return null;
  const keys=Object.keys(value).sort();
  if(keys.length!==3||keys[0]!=="contract"||keys[1]!=="revision"||keys[2]!=="service")return null;
  if(!token(value.service)||!token(value.contract)||!version(value.revision))return null;
  return [value.service,value.contract,value.revision];
}

function register(rows,row){
  const refusal=status=>({status});
  if(!row||typeof row!=="object"||Array.isArray(row))return refusal("INVALID");
  const keys=Object.keys(row).sort();
  if(keys.length!==5||keys.join()!=="available,contract,dependencies,revision,service")return refusal("INVALID");
  if(!token(row.service)||!token(row.contract)||!version(row.revision))return refusal("INVALID");
  if(typeof row.available!=="boolean")return refusal("INVALID");
  if(!Array.isArray(row.dependencies)||!row.dependencies.every(token))return refusal("INVALID");
  const identity=[row.service,row.contract,row.revision];
  if(rows.some(r=>r.service===identity[0]&&r.contract===identity[1]&&r.revision===identity[2]))return refusal("DUPLICATE_ENTRY");
  rows.push({service:row.service,contract:row.contract,revision:row.revision,available:row.available,dependencies:[...row.dependencies]});
  return {status:"REGISTERED"};
}

function discover(rows,query){
  const identity=identityOf(query);
  if(identity===null)return {status:"INVALID"};
  if(!rows.some(r=>r.service===identity[0]))return {status:"UNKNOWN_SERVICE"};
  const found=rows.find(r=>r.service===identity[0]&&r.contract===identity[1]&&r.revision===identity[2]);
  if(!found)return {status:"UNSUPPORTED_REVISION"};
  return {status:found.available?"AVAILABLE":"UNAVAILABLE",identity:{service:found.service,contract:found.contract,revision:found.revision}};
}

function closure(rows,row,visiting){
  if(!row.available)return "UNAVAILABLE";
  for(const name of row.dependencies){
    if(visiting.includes(name))return "CYCLIC_DEPENDENCY";
    const declared=rows.filter(r=>r.service===name);
    if(declared.length===0)return "DEPENDENCY_UNKNOWN";
    if(!declared[0].available)return "DEPENDENCY_UNAVAILABLE";
    const outcome=closure(rows,declared[0],[...visiting,row.service]);
    if(outcome!=="AVAILABLE")return outcome;
  }
  return "AVAILABLE";
}

function resolve(rows,target){
  const found=discover(rows,target);
  if(found.status!=="AVAILABLE")return found;
  const row=rows.find(r=>r.service===target.service&&r.contract===target.contract&&r.revision===target.revision);
  const outcome=closure(rows,row,[]);
  if(outcome!=="AVAILABLE")return {status:outcome};
  return {status:"AVAILABLE",identity:found.identity};
}

function verify(f){
  const counts={registrations:0,discoveryCases:0,resolutionCases:0};
  for(const c of f.registrations??[]){
    const rows=clone(c.rows);
    const got=register(rows,c.row);
    if(got.status!==c.expected.status)throw Error(c.id+": "+got.status);
    if(got.status==="REGISTERED"&&rows.length!==c.rows.length+1)throw Error(c.id+": registration did not append");
    if(got.status!=="REGISTERED"&&JSON.stringify(rows)!==JSON.stringify(c.rows))throw Error(c.id+": refusal mutated registry");
    counts.registrations++;
  }
  for(const c of f.discovery??[]){
    const rows=clone(c.rows);
    const got=discover(rows,c.query);
    if(got.status!==c.expected.status)throw Error(c.id+": "+got.status);
    if(JSON.stringify(rows)!==JSON.stringify(c.rows))throw Error(c.id+": discovery mutated registry");
    counts.discoveryCases++;
  }
  for(const c of f.resolution??[]){
    const rows=clone(c.rows);
    const got=resolve(rows,c.target);
    if(got.status!==c.expected.status)throw Error(c.id+": "+got.status);
    if(JSON.stringify(rows)!==JSON.stringify(c.rows))throw Error(c.id+": resolution mutated registry");
    counts.resolutionCases++;
  }
  return counts;
}

export {token,version,register,discover,resolve,verify};