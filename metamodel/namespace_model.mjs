// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/** Provider-independent namespace and identifier review model; draft only. */
const MAX=Number.MAX_SAFE_INTEGER;
// Tightened label grammar; mirrors metamodel/namespace_model.py and
// idl/namespace-authority-v1.json label_grammar. No empty label between
// separators and no separator at either end, plus an explicit length bound.
const TOKEN=/^(?:[A-Za-z][A-Za-z0-9]*(?:[._-][A-Za-z0-9]+)*)$/;
const MAX_TOKEN=64;
const PRINTABLE=/^[\x20-\x7e]*$/;
const MAX_EVENTS=128;
const MAX_BODY=256;
const token=x=>typeof x==="string"&&x.length<=MAX_TOKEN&&TOKEN.test(x);
const revision=x=>Number.isSafeInteger(x)&&x>=1&&x<=MAX;
const body=x=>typeof x==="string"&&x.length<=MAX_BODY&&PRINTABLE.test(x);
const fields=(x,k)=>x!==null&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===k.length&&k.every(y=>Object.prototype.hasOwnProperty.call(x,y));
function replay(query){
  if(!fields(query,["events"])||!Array.isArray(query.events)||query.events.length>MAX_EVENTS)return {status:"INVALID"};
  const namespaces=new Set();
  const entries=new Map();
  const steps=[];
  for(const event of query.events){
    const k=event!==null&&typeof event==="object"&&!Array.isArray(event)?event.kind:undefined;
    let status="INVALID";
    let extra={};
    if(k==="declare"){
      if(fields(event,["kind","namespace"])&&token(event.namespace)){
        if(namespaces.has(event.namespace))status="DUPLICATE";
        else{namespaces.add(event.namespace);status="OK";}
      }
    }else if(k==="define"){
      if(fields(event,["kind","namespace","identifier","revision","body"])&&token(event.namespace)&&token(event.identifier)&&revision(event.revision)&&body(event.body)){
        if(!namespaces.has(event.namespace))status="UNKNOWN_NAMESPACE";
        else{
          const key=event.namespace+"\u0000"+event.identifier;
          const entry=entries.get(key);
          if(entry!==undefined&&entry.retired)status="RETIRED";
          else if(entry===undefined){
            if(event.revision!==1)status="BAD_FIRST_REVISION";
            else{entries.set(key,{revision:1,body:event.body,retired:false});extra={revision:1};status="OK";}
          }else if(event.revision<entry.revision)status="STALE_REVISION";
          else if(event.revision===entry.revision)status="DUPLICATE_REVISION";
          else{entries.set(key,{revision:event.revision,body:event.body,retired:false});extra={revision:event.revision};status="OK";}
        }
      }
    }else if(k==="resolve"){
      const exact=fields(event,["kind","namespace","identifier","revision"]);
      const latest=fields(event,["kind","namespace","identifier"]);
      if((exact||latest)&&token(event.namespace)&&token(event.identifier)&&(!exact||revision(event.revision))){
        if(!namespaces.has(event.namespace))status="UNKNOWN_NAMESPACE";
        else{
          const key=event.namespace+"\u0000"+event.identifier;
          const entry=entries.get(key);
          if(entry===undefined)status="UNDEFINED";
          else if(entry.retired)status="RETIRED";
          else if(exact&&event.revision!==entry.revision)status="REVISION_MISMATCH";
          else{extra={value:{revision:entry.revision,body:entry.body}};status="OK";}
        }
      }
    }else if(k==="retire"){
      if(fields(event,["kind","namespace","identifier"])&&token(event.namespace)&&token(event.identifier)){
        if(!namespaces.has(event.namespace))status="UNKNOWN_NAMESPACE";
        else{
          const key=event.namespace+"\u0000"+event.identifier;
          const entry=entries.get(key);
          if(entry===undefined)status="UNDEFINED";
          else if(entry.retired)status="RETIRED";
          else{entry.retired=true;extra={revision:entry.revision};status="OK";}
        }
      }
    }
    steps.push({status,...extra});
  }
  return {status:"OK",steps};
}
export { replay };