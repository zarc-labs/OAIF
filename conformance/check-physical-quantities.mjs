// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from 'node:fs';
import {compileQuantities} from './physical_quantities.mjs';
function runCases(model,fixture,compile){
  const check=(ok,id)=>{if(!ok)throw new Error(id);};
  const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const engine=compile(model);
  for(const v of fixture.vectors)check(equal(engine.convert(v.input),v.expected),v.id);
  const change=(fn)=>{const copy=JSON.parse(JSON.stringify(model));fn(copy);return copy;};
  const invalid=[
    change(m=>m.normative_admission=true),
    change(m=>m.dimension_order.reverse()),
    change(m=>m.quantities[0].dimensions=[1,0]),
    change(m=>m.quantities.push(m.quantities[0])),
    change(m=>m.units.push(m.units[0])),
    change(m=>m.units[0].quantity="missing"),
    change(m=>m.units[1].scale={numerator:"0",denominator:"1"}),
    change(m=>m.units[1].scale={numerator:"-1",denominator:"1"}),
    change(m=>m.units[1].offset={numerator:"1",denominator:"1"}),
    change(m=>m.units[0].scale={numerator:"2",denominator:"1"}),
    change(m=>m.quantities[0].reference_unit="missing"),
    change(m=>m.quantities[0].affine=true),
    change(m=>m.quantities.find(q=>q.id==="absolute-temperature").reference_min={numerator:"-1",denominator:"1"}),
    change(m=>m.units[1].scale={numerator:"2",denominator:"4"})
  ];
  for(const [i,m] of invalid.entries()){let refused=false;try{compile(m);}catch(e){if(!(e instanceof TypeError))throw e;refused=true;}check(refused,"invalid-model-"+i);}
  let roundtrips=0;
  for(const a of model.units)for(const b of model.units){
    if(a.quantity!==b.quantity)continue;
    for(const value of [{numerator:"1000",denominator:"1"},{numerator:"3001",denominator:"3"}]){
      const input={source:a.id,target:b.id,availability:"available",value,output:{kind:"rational"}};
      const first=engine.convert(input);
      check(first.status==="OK","forward-"+a.id+"-"+b.id);
      const back=engine.convert({...input,source:b.id,target:a.id,value:first.value});
      check(equal(back,{status:"OK",value}),"roundtrip-"+a.id+"-"+b.id);roundtrips++;
    }
  }
  // Validate quantity identity and absence across every ordered unit pair,
  // then compare direct conversion with conversion through each compatible
  // intermediate unit. These are review algebra checks, not physical calibration.
  let availabilityPairs=0,incompatiblePairs=0,compositions=0;
  for(const a of model.units)for(const b of model.units){
    const request={source:a.id,target:b.id,availability:"unavailable",output:{kind:"rational"}};
    const compatible=a.quantity===b.quantity;
    check(equal(engine.convert(request),{status:compatible?"UNAVAILABLE":"INCOMPATIBLE"}),"absence "+a.id+" "+b.id);
    availabilityPairs++;
    if(!compatible){
      check(equal(engine.convert({...request,availability:"available",value:{numerator:"1",denominator:"1"}}),{status:"INCOMPATIBLE"}),"identity "+a.id+" "+b.id);
      incompatiblePairs++;continue;
    }
    const samples=[{numerator:"0",denominator:"1"},{numerator:"301",denominator:"3"}];
    if(a.quantity!=="absolute-temperature")samples.push({numerator:"-7",denominator:"3"});
    for(const mid of model.units.filter(u=>u.quantity===a.quantity))for(const value of samples){
      const input={...request,availability:"available",value};
      const first=engine.convert({...input,target:mid.id}),direct=engine.convert(input);
      check(first.status==="OK"&&direct.status==="OK","composition domain "+a.id+" "+mid.id+" "+b.id);
      check(equal(engine.convert({...input,source:mid.id,value:first.value}),direct),"composition "+a.id+" "+mid.id+" "+b.id);
      compositions++;
    }
  }
  const mutable=change(()=>{}),isolated=compile(mutable);mutable.units[1].scale.numerator="7";
  check(equal(isolated.convert(fixture.vectors[0].input),fixture.vectors[0].expected),"mutation isolation");
  return {value_cases:fixture.vectors.length,invalid_models:invalid.length,roundtrips,mutation_isolation:1,availability_pairs:availabilityPairs,incompatible_pairs:incompatiblePairs,compositions,quantities:model.quantities.length,units:model.units.length};
}
const model=JSON.parse(readFileSync(new URL('../idl/draft-physical-quantity-model-v1.json',import.meta.url),'utf8'));
const fixture=JSON.parse(readFileSync(new URL('../test-vectors/draft-physical-quantity-model-v1.json',import.meta.url),'utf8'));
if(fixture.format!=='oaif.physical-quantity-vectors/1'||fixture.status!=='REVIEW_ONLY'||!Array.isArray(fixture.vectors)||!fixture.vectors.length||new Set(fixture.vectors.map(v=>v.id)).size!==fixture.vectors.length)throw new Error('invalid review fixture');
console.log(JSON.stringify(runCases(model,fixture,compileQuantities)));
