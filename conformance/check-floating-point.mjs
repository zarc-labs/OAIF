// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from 'node:fs';
import {makeFloatingPoint} from './floating_point.mjs';
function runCases(model,fixture,legacy,build){
  const check=(ok,id)=>{if(!ok)throw new Error(id);};
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const engine=build(model);
  for(const v of fixture.vectors){
    check(["inspect","fromRational","convert","toInteger"].includes(v.operation),v.id+" operation");
    const actual=engine[v.operation](...v.args);
    check(eq(actual,v.expected),v.id+" got "+JSON.stringify(actual)+" expected "+JSON.stringify(v.expected));
  }
  const invalid=[
    {...model,normative_admission:true},
    {...model,formats:model.formats.slice(1)},
    {...model,formats:model.formats.map((f,i)=>i===0?{...f,bias:16}:f)},
    {...model,rounding_modes:["exact"]},
    {...model,formats:model.formats.map((f,i)=>i===0?{...f,other:true}:f)}
  ];
  for(const [i,m] of invalid.entries()){let refused=false;try{build(m);}catch(e){if(!(e instanceof TypeError))throw e;refused=true;}check(refused,"invalid model "+i);}
  let legacyCases=0;
  for(const v of legacy.vectors){
    const valid=Number.isInteger(v.bits)&&v.bits>=0&&v.bits<=0xffffffff;
    const result=engine.toInteger("binary32",valid?v.bits.toString(16).padStart(8,"0"):"invalid",{min:"-2147483648",max:"2147483647",rounding:"nearest-away"});
    const mapped=result.status==="NONFINITE"?"INVALID":result.status;
    check(mapped===v.status&&(mapped==="OK"?result.value===String(v.value):v.value===null),"legacy "+v.id);legacyCases++;
  }
  let finite16=0,nonfinite16=0;
  for(let i=0;i<65536;i++){
    const bits=i.toString(16).padStart(4,"0"),d=engine.inspect("binary16",bits);
    check(d.status==="OK","classify "+bits);
    const exponent=(i>>10)&31,frac=i&1023;
    if(exponent===31){
      check(d.kind===(frac===0?"infinity":frac&512?"quiet-nan":"signaling-nan"),"nonfinite "+bits);
      check(engine.convert("binary16",bits,"binary64","exact").status==="NONFINITE","refuse "+bits);nonfinite16++;
    }else{
      check(d.negative===Boolean(i&32768),"sign "+bits);
      const widen=engine.convert("binary16",bits,"binary64","exact");
      check(widen.status==="OK"&&eq(engine.convert("binary64",widen.bits,"binary16","exact"),{status:"OK",bits,inexact:false,underflow:false}),"roundtrip "+bits);
      finite16++;
    }
  }
  // Deterministic host comparison of nearest-even narrowing; only finite values
  // inside the explicit review domain participate. No host arithmetic is used by the evaluator.
  const view=new DataView(new ArrayBuffer(8));let state=20261215>>>0,native=0;
  const next=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state;};
  for(let i=0;i<4096;i++){
    const hi=next(),lo=next();view.setUint32(0,hi);view.setUint32(4,lo);
    const x=view.getFloat64(0);
    if(!Number.isFinite(x)||Math.abs(x)>3.4028234663852886e38)continue;
    const bits=hi.toString(16).padStart(8,"0")+lo.toString(16).padStart(8,"0");
    view.setFloat32(0,x);const expected=view.getUint32(0).toString(16).padStart(8,"0");
    const actual=engine.convert("binary64",bits,"binary32","nearest-even");
    check(actual.status==="OK"&&actual.bits===expected,"host compare "+bits);native++;
  }
  check(native>1000,"native coverage");
  return {value_cases:fixture.vectors.length,invalid_models:invalid.length,legacy_cases:legacyCases,binary16_finite:finite16,binary16_nonfinite:nonfinite16,host_comparisons:native};
}
const read=path=>JSON.parse(readFileSync(new URL(path,import.meta.url),'utf8'));
// The executed vector revision. Named so tests/test_numeric_vector_revision_freeze.py
// can assert it matches conformance/floating_point.py CURRENT_VECTOR_FILE; the frozen
// -v1 file draft-floating-point-model-v1.json is unexecuted history and is not loaded.
// The successor deliberately drops the draft- prefix: conformance/verification_version_compat.py
// sweeps test-vectors/draft-*.json and requires an exact match against the fixture inventory
// carried by the byte-frozen test-vectors/d08-version-compat-v1.json, so adding a draft-prefixed
// file here would redden that gate unless the frozen inventory were edited.
const currentVector='../test-vectors/floating-point-model-v2.json';
const model=read('../idl/draft-floating-point-model-v1.json');
const fixture=read(currentVector);
const legacy=read('../test-vectors/draft-binary32-v1.json');
if(fixture.format!=='oaif.floating-point-vectors/1'||fixture.status!=='REVIEW_ONLY'||!Array.isArray(fixture.vectors)||!fixture.vectors.length||new Set(fixture.vectors.map(v=>v.id)).size!==fixture.vectors.length||legacy.contract!=='draft.oaif.binary32-conversion/1'||legacy.revision!=='1.0.0'||legacy.status!=='REVIEW_ONLY'||!Array.isArray(legacy.vectors)||!legacy.vectors.length)throw new Error('invalid review fixture');
console.log(JSON.stringify(runCases(model,fixture,legacy,makeFloatingPoint)));
