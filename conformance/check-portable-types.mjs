// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from 'node:fs';
import {compilePortableTypes} from './portable_types.mjs';
function runCases(model,vectors,compile){
  const check=(ok,id)=>{if(!ok)throw new Error(id);};
  const compiled=compile(model);
  for(const v of vectors)check(compiled.admit(v.type,v.value)===v.expected,v.id);
  const invalid=[
    {...model,normative_admission:true},
    {...model,types:[...model.types,model.types[0]]},
    {...model,types:[{id:"bad",kind:"sequence",item:"missing",max_items:1}]},
    {...model,types:[{id:"bad",kind:"sequence",item:"bad",max_items:1}]},
    {...model,types:[{id:"bad",kind:"integer",min:"2",max:"1"}]},
    {...model,types:[{id:"bad",kind:"enum",members:["same","same"]}]},
    {...model,types:[{id:"bad",kind:"record",fields:[{name:"a",type:"bad",required:1}]}]},
    {...model,types:[{id:"bad",kind:"union",variants:[{tag:"x"},{tag:"x"}]}]},
    {...model,types:[{id:"bad",kind:"sequence",item:"bad",max_items:65}]},
    {...model,types:Array.from({length:17},(_,i)=>i===16?{id:"T16",kind:"boolean"}:{id:"T"+i,kind:"sequence",item:"T"+(i+1),max_items:1})}
  ];
  for(const [i,m] of invalid.entries()){let refused=false;try{compile(m);}catch(e){if(!(e instanceof TypeError))throw e;refused=true;}check(refused,"invalid-model-"+i);}
  const mutable=JSON.parse(JSON.stringify(model));const before=compile(mutable);mutable.types[1].max="0";
  check(before.admit("int32","2147483647"),"compiled model mutation isolation");
  check(!compiled.admit("samples",new Array(1)),"sparse sequence");
  return {value_cases:vectors.length,invalid_models:invalid.length,additional_checks:2};
}
const model=JSON.parse(readFileSync(new URL('../idl/draft-portable-type-model-v1.json',import.meta.url),'utf8'));
const fixture=JSON.parse(readFileSync(new URL('../test-vectors/draft-portable-type-model-v1.json',import.meta.url),'utf8'));
if(fixture.status!=='REVIEW_ONLY'||fixture.format!=='oaif.portable-type-vectors/1'||!Array.isArray(fixture.vectors)||!fixture.vectors.length||new Set(fixture.vectors.map(v=>v.id)).size!==fixture.vectors.length)throw new Error('invalid review fixture');
console.log(JSON.stringify(runCases(model,fixture.vectors,compilePortableTypes)));
