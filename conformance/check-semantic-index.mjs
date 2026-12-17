// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {compileSemanticIndex} from './semantic_index.mjs';
function runCases(index,registry,models,compile){
 const check=(ok,id)=>{if(!ok)throw Error(id);},clone=x=>JSON.parse(JSON.stringify(x));
 const engine=compile(index,registry,models);let profile_cases=0,relation_cases=0,operation_cases=0,symbol_cases=0;
 for(const p of index.profiles){const d=engine.describeProfile(p.id,p.revision);check(d.profile.id===p.id&&d.compatibility==="NOT_PROVEN"&&!d.normative_admission,"profile");profile_cases++;for(const {model,space,symbol} of p.relations){const r=engine.resolve({model,space,symbol});check(r.compatibility==="NOT_PROVEN"&&!r.synthetic,"relation");relation_cases++;}}
 for(const b of index.operation_bindings){const d=engine.describeOperation(b.operation);check(d.owner.id===b.owner.id&&d.outcomes.id===b.operation&&d.scope==="REVIEW_MAPPING_ONLY"&&!d.normative_admission,"operation");operation_cases++;}
 for(const m of index.models)for(const [space,field] of Object.entries(m.spaces))for(const value of models[m.id][field]){const symbol=typeof value==="string"?value:value.id;const r=engine.resolve({model:m.id,space,symbol});check(r.symbol===symbol&&r.synthetic===m.synthetic&&r.compatibility==="NOT_PROVEN","symbol");symbol_cases++;}
 const reject=(fn,id)=>{let refused=false;try{fn();}catch(e){if(!(e instanceof TypeError))throw e;refused=true;}check(refused,id);};
 const bad=[
 i=>i.normative_admission=true,i=>i.status="APPROVED",i=>i.reference_commit="latest",i=>i.models.pop(),i=>i.models[0].spaces.type="units",i=>i.models[0].blob="invalid",i=>i.models[0].path="../outside.json",i=>i.models[0].synthetic=true,i=>i.models[0].path=i.registry.path,
 i=>i.profiles.pop(),i=>i.profiles.push(i.profiles[0]),i=>i.profiles[0].revision="2.0.0",i=>i.profiles[0].relations[0].relation="EQUIVALENT",i=>i.profiles[0].relations[0].symbol="missing",i=>i.profiles[0].relations[0]={model:"dependency",space:"contract",symbol:"app",relation:"RELATED_REVIEW_ONLY"},i=>i.profiles[0].relations.push(i.profiles[0].relations[0]),i=>i.profiles[0].limit="",
 i=>i.operation_bindings.pop(),i=>i.operation_bindings.push(i.operation_bindings[0]),i=>i.operation_bindings[0].owner.id="unknown",i=>i.operation_bindings[0].scope="NORMATIVE"];
 for(const [n,fn] of bad.entries()){const i=clone(index);fn(i);reject(()=>compile(i,registry,models),"bad index "+n);}
 const bm=[m=>m.quantity.normative_admission=true,m=>m.float.formats.push(m.float.formats[0]),m=>m["portable-v1"].types.splice(m["portable-v1"].types.findIndex(t=>t.id==="identity"),1),m=>m.outcomes.operations.pop(),m=>m.dependency.format="wrong"];
 for(const [n,fn] of bm.entries()){const m=clone(models);fn(m);reject(()=>compile(index,registry,m),"bad model "+n);}
 const br=[r=>r.status="ADMITTED",r=>r.entries.pop(),r=>r.entries[0].rights_clearance="CLEARED"];
 for(const [n,fn] of br.entries()){const r=clone(registry);fn(r);reject(()=>compile(index,r,models),"bad registry "+n);}
 const lookups=[()=>engine.describeProfile("missing","1.0.0"),()=>engine.describeProfile(index.profiles[0].id,"1.0.1"),()=>engine.describeOperation("unknown"),()=>engine.resolve({model:"float",space:"type",symbol:"binary32"}),()=>engine.resolve({model:"quantity",space:"unit",symbol:"unknown"}),()=>engine.resolve({model:"float",space:"model",symbol:"binary32"})];
 for(const [n,fn] of lookups.entries())reject(fn,"bad lookup "+n);
 const i=clone(index),r=clone(registry),m=clone(models),isolated=compile(i,r,m);
 i.profiles[0].limit="changed";r.entries[0].kind="changed";m["portable-v1"].types[0].kind="changed";
 const first=isolated.describeProfile(index.profiles[0].id,index.profiles[0].revision);first.profile.kind="changed";first.relations[0].symbol="changed";
 const second=isolated.describeProfile(index.profiles[0].id,index.profiles[0].revision);
 check(second.profile.kind===registry.entries[0].kind&&second.limit===index.profiles[0].limit&&second.relations[0].symbol===index.profiles[0].relations[0].symbol,"isolation");
 return {profile_cases,relation_cases,operation_cases,symbol_cases,invalid_indexes:bad.length,invalid_models:bm.length,invalid_registries:br.length,invalid_lookups:lookups.length,isolation:1,inventory:engine.inventory()};
}
const root=fileURLToPath(new URL('../',import.meta.url));
const read=p=>readFileSync(new URL('../'+p,import.meta.url));
const index=JSON.parse(read('governance/semantic-metamodel-index-review.json'));
const artifact_sha256={};
function pinned(entry){
 const {path,blob}=entry;
 if(!/^(?:registry|idl)\/[A-Za-z0-9._-]+\.json$/.test(path)||! /^[a-f0-9]{40}$/.test(blob))throw Error('invalid artifact path or pin');
 const bytes=read(path);
 if(createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex')!==blob)throw Error('artifact blob mismatch '+path);
 artifact_sha256[path]=createHash('sha256').update(bytes).digest('hex');return JSON.parse(bytes);
}
const registry=pinned(index.registry),models=Object.fromEntries(index.models.map(m=>[m.id,pinned(m)]));
const result=runCases(index,registry,models,compileSemanticIndex);
const commit=execFileSync('git',['rev-parse','HEAD'],{cwd:root,encoding:'utf8'}).trim();
execFileSync('git',['diff','--quiet','HEAD','--'],{cwd:root});
console.log(JSON.stringify({schema:'oaif.semantic-index-report/1',scope:'REVIEW_ONLY',source_commit:commit,reference_commit:index.reference_commit,artifact_sha256,...result,status:'PASS',normative_admission:false,independent_qualification:'NOT RUN'}));
