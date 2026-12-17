// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from 'node:fs';
import {compilePortableTypes,assessCompatibility} from './portable_types.mjs';
function runStructured(model,fixture,compile,compare){
  const check=(ok,id)=>{if(!ok)throw new Error(id);};
  const clone=o=>JSON.parse(JSON.stringify(o));
  const engine=compile(model);
  const refuse=(fn,id)=>{let failed=false;try{fn();}catch(e){if(!(e instanceof TypeError))throw e;failed=true;}check(failed,id);};
  for(const v of fixture.values)check(engine.admit(v.type,v.value)===v.expected,v.id);
  for(const v of fixture.serialization){
    check(engine.encode(v.type,v.value)===v.canonical,v.id);
    check(engine.encode(v.type,engine.decode(v.type,v.canonical))===v.canonical,v.id+" roundtrip");
  }
  for(const v of fixture.rejected)refuse(()=>engine.decode(v.type,v.raw),v.id);
  const changed=fn=>{const m=clone(model);fn(m);return m;};
  const type=(m,id)=>m.types.find(t=>t.id===id);
  const bad=[
    changed(m=>m.format="oaif.portable-types-review/1"),
    changed(m=>type(m,"label").max_length=4097),
    changed(m=>type(m,"payload").max_bytes=-1),
    changed(m=>type(m,"nullable-int").item="missing"),
    changed(m=>type(m,"row").length=65),
    changed(m=>type(m,"matrix").item="matrix"),
    changed(m=>type(m,"measurements").max_entries=65),
    changed(m=>type(m,"measurements").max_key_length=0),
    changed(m=>type(m,"flags").width=65),
    changed(m=>type(m,"flags").fields[1].offset=0),
    changed(m=>type(m,"flags").fields[1].width=7),
    changed(m=>type(m,"flags").fields[1].name="ready")
  ];
  for(const [i,m] of bad.entries())refuse(()=>compile(m),"bad-model-"+i);
  const yes="STRUCTURAL_SUBSET",no="NOT_PROVEN";
  const compat=[
    ["identical",model,"frame",model,"frame",yes],
    ["wider-text",model,"frame",changed(m=>type(m,"label").max_length=32),"frame",yes],
    ["narrow-text",model,"frame",changed(m=>type(m,"label").max_length=8),"frame",no],
    ["reader-optional",model,"frame",changed(m=>type(m,"frame").fields.push({name:"more",type:"flag",required:false})),"frame",yes],
    ["reader-required",model,"frame",changed(m=>type(m,"frame").fields.push({name:"more",type:"flag",required:true})),"frame",no],
    ["writer-optional-unknown",changed(m=>type(m,"frame").fields.push({name:"more",type:"flag",required:false})),"frame",model,"frame",no],
    ["writer-optional-reader-required",model,"frame",changed(m=>type(m,"frame").fields.find(f=>f.name==="optional").required=true),"frame",no],
    ["integer-wider",model,"matrix",changed(m=>type(m,"int32").max="2147483648"),"matrix",yes],
    ["integer-narrow",model,"matrix",changed(m=>type(m,"int32").min="0"),"matrix",no],
    ["map-wider",model,"measurements",changed(m=>type(m,"measurements").max_entries=3),"measurements",yes],
    ["map-narrow-key",model,"measurements",changed(m=>type(m,"measurements").max_key_length=4),"measurements",no],
    ["array-length",model,"matrix",changed(m=>type(m,"row").length=3),"matrix",no],
    ["bit-layout",model,"flags",changed(m=>type(m,"flags").fields[1].offset=3),"flags",no],
    ["enum-add",model,"quality",changed(m=>type(m,"quality").members.push("lost")),"quality",yes],
    ["enum-remove",model,"quality",changed(m=>type(m,"quality").members.pop()),"quality",no],
    ["union-add",model,"availability",changed(m=>type(m,"availability").variants.push({tag:"lost"})),"availability",yes],
    ["union-remove",model,"availability",changed(m=>type(m,"availability").variants.pop()),"availability",no],
    ["unknown-type",model,"unknown",model,"unknown",no],
    ["rename",model,"label",changed(m=>type(m,"label").id="other") /* replaced below */,"other",no]
  ];
  // Use an unreferenced root for rename, so both models are valid.
  compat.pop();
  compat.push(["rename",model,"identity",changed(m=>m.types.push({id:"other",kind:"identifier",max_length:64})),"other",no]);
  for(const [id,w,wi,r,ri,expected] of compat)check(compare(w,wi,r,ri,compile)===expected,id);
  const budgetModel={format:model.format,status:model.status,normative_admission:false,types:[
    {id:"text",kind:"text",max_length:4096},{id:"list",kind:"sequence",item:"text",max_items:64},
    {id:"nested",kind:"sequence",item:"list",max_items:64}
  ]};
  const bounded=compile(budgetModel);
  const overBytes=Array(17).fill("a".repeat(4096));check(bounded.admit("list",overBytes),"admit semantic large");
  refuse(()=>bounded.encode("list",overBytes),"representation limit");
  check(!bounded.admit("nested",Array.from({length:64},()=>Array(64).fill(""))),"node budget");
  const m=clone(model),isolated=compile(m);type(m,"label").max_length=0;
  check(isolated.admit("label","yes"),"mutation isolation");
  return {value_cases:fixture.values.length,serialization_cases:fixture.serialization.length,rejected_encodings:fixture.rejected.length,invalid_models:bad.length,compatibility_cases:compat.length,additional_checks:4};
}
const read=path=>JSON.parse(readFileSync(new URL(path,import.meta.url),'utf8'));
const model=read('../idl/draft-portable-type-model-v2.json');
const fixture=read('../test-vectors/draft-structured-type-model-v2.json');
if(fixture.format!=='oaif.structured-type-vectors/1'||fixture.status!=='REVIEW_ONLY'||!['values','serialization','rejected'].every(k=>Array.isArray(fixture[k])&&fixture[k].length&&new Set(fixture[k].map(v=>v.id)).size===fixture[k].length))throw new Error('invalid review fixture');
console.log(JSON.stringify(runStructured(model,fixture,compilePortableTypes,assessCompatibility)));
