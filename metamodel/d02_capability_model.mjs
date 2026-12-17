// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/** Provider-independent capability and quality review model; draft only. */
const MODES=["read","write","configure","diagnose"];
const QUALITY_LADDER=["UNREVIEWED","SELF_DECLARED","QUALIFIED"];
const MAX_EVENTS=128;
const TOKEN=/^[A-Za-z][A-Za-z0-9._-]{0,63}$/;
const token=x=>typeof x==="string"&&TOKEN.test(x);
const fields=(x,k)=>x!==null&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===k.length&&k.every(y=>Object.prototype.hasOwnProperty.call(x,y));
function replay(query){
  if(!fields(query,["events"])||!Array.isArray(query.events)||query.events.length>MAX_EVENTS)return {status:"INVALID"};
  const capabilities=new Map();
  const steps=[];
  for(const event of query.events){
    const k=event!==null&&typeof event==="object"&&!Array.isArray(event)?event.kind:undefined;
    let status="INVALID";
    let extra={};
    if(k==="declare"){
      if(fields(event,["kind","capability","mode"])&&token(event.capability)&&MODES.includes(event.mode)){
        if(capabilities.has(event.capability))status="DUPLICATE";
        else{capabilities.set(event.capability,{mode:event.mode,quality:"UNREVIEWED",retired:false});status="OK";}
      }
    }else if(k==="annotate"){
      if(fields(event,["kind","capability","quality"])&&token(event.capability)&&QUALITY_LADDER.includes(event.quality)){
        const entry=capabilities.get(event.capability);
        if(entry===undefined)status="UNDEFINED";
        else if(entry.retired)status="RETIRED";
        else{
          const current=QUALITY_LADDER.indexOf(entry.quality);
          const requested=QUALITY_LADDER.indexOf(event.quality);
          if(requested===current)status="NO_CHANGE";
          else if(requested<current)status="DOWNGRADE_REFUSED";
          else{entry.quality=event.quality;extra={quality:event.quality};status="OK";}
        }
      }
    }else if(k==="invoke"){
      if(fields(event,["kind","capability","mode"])&&token(event.capability)&&MODES.includes(event.mode)){
        const entry=capabilities.get(event.capability);
        if(entry===undefined)status="UNDEFINED";
        else if(entry.retired)status="RETIRED";
        else if(entry.mode!==event.mode)status="MODE_MISMATCH";
        else{extra={mode:event.mode};status="OK";}
      }
    }else if(k==="retire"){
      if(fields(event,["kind","capability"])&&token(event.capability)){
        const entry=capabilities.get(event.capability);
        if(entry===undefined)status="UNDEFINED";
        else if(entry.retired)status="RETIRED";
        else{entry.retired=true;status="OK";}
      }
    }
    steps.push({status,...extra});
  }
  return {status:"OK",steps};
}
export { replay };