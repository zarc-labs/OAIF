// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Review-only discovery; no runtime or admission authority.
export function compileSemanticIndex(index,registry,models){
 const check=ok=>{if(!ok)throw new TypeError("invalid semantic review index");};
 const plain=o=>o!==null&&typeof o==="object"&&!Array.isArray(o)&&(Object.getPrototypeOf(o)===Object.prototype||Object.getPrototypeOf(o)===null);
 const keys=(o,k)=>plain(o)&&Object.keys(o).length===k.length&&k.every(x=>Object.hasOwn(o,x));
 const token=x=>typeof x==="string"&&x.length>0&&x.length<=128&&/^[A-Za-z0-9][A-Za-z0-9._/-]*$/.test(x)&&!/\s/.test(x);
 const path=x=>typeof x==="string"&&/^(?:registry|idl)\/[A-Za-z0-9._-]+\.json$/.test(x)&&!/\s/.test(x);
 const sha=x=>typeof x==="string"&&x.length===40&&/^[a-f0-9]{40}$/.test(x);
 const list=(a,min,max,f)=>Array.isArray(a)&&a.length>=min&&a.length<=max&&Array.from(a).every(f);
 const clone=x=>JSON.parse(JSON.stringify(x));
 const families={
 "portable-v1":["oaif.portable-types-review/1",{type:"types"},false],
 "portable-v2":["oaif.portable-types-review/2",{type:"types"},false],
 quantity:["oaif.physical-quantity-review/1",{quantity:"quantities",unit:"units"},false],
 float:["oaif.floating-point-review/1",{format:"formats",rounding:"rounding_modes"},false],
 outcomes:["oaif.common-outcomes-review/1",{operation:"operations"},false],
 dependency:["oaif.dependency-review/1",{contract:"contracts"},true]};
 check(keys(index,["format","status","normative_admission","reference_commit","registry","models","profiles","operation_bindings"])&&index.format==="oaif.semantic-metamodel-index-review/1"&&index.status==="REVIEW_ONLY"&&index.normative_admission===false&&sha(index.reference_commit)&&keys(index.registry,["path","blob"])&&path(index.registry.path)&&sha(index.registry.blob)&&keys(models,Object.keys(families))&&list(index.models,6,6,plain));
 check(keys(registry,["schema","status","normative_admission","entries"])&&registry.schema==="oaif.draft-interface-registry/1"&&registry.status==="REVIEW_ONLY"&&registry.normative_admission===false&&list(registry.entries,1,128,plain));
 const paths=new Set([index.registry.path]),catalogues=new Map(),registered=new Map();
 for(const entry of index.models){
  check(keys(entry,["id","path","format","spaces","synthetic","blob"])&&typeof entry.id==="string"&&Object.hasOwn(families,entry.id)&&!catalogues.has(entry.id)&&path(entry.path)&&sha(entry.blob)&&!paths.has(entry.path));
  const [format,spaces,synthetic]=families[entry.id],m=models[entry.id];
  check(entry.format===format&&entry.synthetic===synthetic&&keys(entry.spaces,Object.keys(spaces))&&Object.entries(spaces).every(([k,v])=>entry.spaces[k]===v)&&plain(m)&&m.format===format&&m.status==="REVIEW_ONLY"&&m.normative_admission===false);
  paths.add(entry.path);const symbols=new Map();
  for(const [space,field] of Object.entries(spaces)){
   check(list(m[field],1,512,x=>typeof x==="string"?token(x):plain(x)&&token(x.id)));
   const values=new Map();
   for(const v of m[field]){const id=typeof v==="string"?v:v.id;check(!values.has(id));values.set(id,clone(v));}
   symbols.set(space,values);
  }
  catalogues.set(entry.id,{descriptor:clone(entry),symbols});
 }
 for(const p of registry.entries){
  check(token(p.id)&&!registered.has(p.id)&&token(p.revision)&&token(p.kind)&&p.status==="DRAFT"&&p.rights_clearance==="NOT_RECORDED"&&typeof p.specification==="string"&&typeof p.vectors==="string"&&list(p.review_checks,1,32,token)&&new Set(p.review_checks).size===p.review_checks.length);
  registered.set(p.id,clone(p));
 }
 function resolve(target){
  check(keys(target,["model","space","symbol"])&&token(target.model)&&token(target.space)&&token(target.symbol)&&catalogues.has(target.model));
  const m=catalogues.get(target.model);
  if(target.space==="model"){
   check(target.symbol===m.descriptor.format);
   return {...target,definition:clone(m.descriptor),synthetic:false,compatibility:"NOT_PROVEN"};
  }
  check(m.symbols.has(target.space)&&m.symbols.get(target.space).has(target.symbol));
  return {...target,definition:clone(m.symbols.get(target.space).get(target.symbol)),synthetic:m.descriptor.synthetic,compatibility:"NOT_PROVEN"};
 }
 const descriptions=new Map(),related=new Set();
 check(list(index.profiles,registered.size,registered.size,plain));
 for(const p of index.profiles){
  check(keys(p,["id","revision","relations","limit"])&&registered.has(p.id)&&!descriptions.has(p.id)&&p.revision===registered.get(p.id).revision&&list(p.relations,1,32,plain)&&typeof p.limit==="string"&&p.limit.trim().length>0&&p.limit.length<=512);
  const refs=[];
  for(const r of p.relations){
   check(keys(r,["model","space","symbol","relation"])&&r.relation==="RELATED_REVIEW_ONLY");
   const target=resolve({model:r.model,space:r.space,symbol:r.symbol});
   check(!target.synthetic);related.add(r.model);refs.push(JSON.stringify([r.model,r.space,r.symbol]));
  }
  check(new Set(refs).size===refs.length);descriptions.set(p.id,clone(p));
 }
 check(related.size===catalogues.size);
 const operationMap=new Map(),outcomes=catalogues.get("outcomes").symbols.get("operation");
 check(list(index.operation_bindings,outcomes.size,outcomes.size,plain));
 for(const b of index.operation_bindings){
  check(keys(b,["operation","owner","scope"])&&outcomes.has(b.operation)&&!operationMap.has(b.operation)&&b.scope==="REVIEW_MAPPING_ONLY"&&keys(b.owner,["kind","id"])&&((b.owner.kind==="profile"&&registered.has(b.owner.id))||(b.owner.kind==="model"&&catalogues.has(b.owner.id)&&!["dependency","outcomes"].includes(b.owner.id))));
  operationMap.set(b.operation,clone(b));
 }
 function describeProfile(id,revision){
  check(token(id)&&registered.has(id)&&registered.get(id).revision===revision);
  return {profile:clone(registered.get(id)),relations:clone(descriptions.get(id).relations),limit:descriptions.get(id).limit,operations:[...operationMap.values()].filter(b=>b.owner.kind==="profile"&&b.owner.id===id).map(b=>b.operation).sort(),compatibility:"NOT_PROVEN",normative_admission:false};
 }
 function describeOperation(id){
  check(token(id)&&operationMap.has(id));return {...clone(operationMap.get(id)),outcomes:clone(outcomes.get(id)),compatibility:"NOT_PROVEN",normative_admission:false};
 }
 function inventory(){return {profiles:registered.size,models:catalogues.size,operations:operationMap.size,artifacts:paths.size,model_symbols:[...catalogues].map(([id,m])=>({id,spaces:[...m.symbols].map(([space,s])=>({space,count:s.size}))})).sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0),normative_admission:false};}
 return Object.freeze({resolve,describeProfile,describeOperation,inventory});
}
