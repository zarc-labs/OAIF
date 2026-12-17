// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {compilePortableTypes,assessCompatibility} from './portable_types.mjs';
import {compileQuantities} from './physical_quantities.mjs';
import {makeFloatingPoint} from './floating_point.mjs';
import {compileOutcomes} from './common_outcomes.mjs';
import {compileDependencyResolver} from './dependency_negotiation.mjs';
function runIntegration(models,fixture,factories,digests){
 const check=(condition,id)=>{if(!condition)throw Error(id);};
 const canonical=v=>v===null||typeof v!=="object"?JSON.stringify(v):Array.isArray(v)?"["+v.map(canonical).join(",")+"]":"{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+canonical(v[k])).join(",")+"}";
 const eq=(a,b)=>canonical(a)===canonical(b);
 const clone=x=>JSON.parse(JSON.stringify(x));
 const types=clone(models.types);
 types.types.push({id:"numeric-bits",kind:"bytes",max_bytes:8},{id:"numeric-format",kind:"enum",members:["binary16","binary32","binary64"]},{id:"review-packet",kind:"record",fields:[
 {name:"unit",type:"identity",required:true},{name:"quantity",type:"ratio",required:true},{name:"format",type:"numeric-format",required:true},{name:"bits",type:"numeric-bits",required:true},{name:"inexact",type:"flag",required:true}
 ]});
 const codec=factories.types.compilePortableTypes(types),quantity=factories.quantity(models.quantity),floating=factories.float(models.float),outcomes=factories.outcomes(models.outcomes);
 const rows=[];
 for(const v of fixture.vectors){
  const q=quantity.convert(v.quantity),qEvidence={result_present:Object.hasOwn(q,"value"),state_changed:false};
  check(q.status===v.expected.quantity_status&&outcomes.checkEvidence("quantity.convert",q.status,qEvidence),v.id+" quantity");
  const row={id:v.id,quantity:q,descriptions:[outcomes.classify("quantity.convert",q.status)],evidence:[{operation:"quantity.convert",local:q.status,...qEvidence}]};
  if(q.status==="OK"){
   check(eq(q.value,v.expected.value),v.id+" exact quantity");
   const negative=q.value.numerator.startsWith("-");
   const f=floating.fromRational(v.format,{negative,numerator:negative?q.value.numerator.slice(1):q.value.numerator,denominator:q.value.denominator},v.rounding);
   const fEvidence={result_present:Object.hasOwn(f,"bits"),state_changed:false};
   check(f.status===v.expected.float_status&&outcomes.checkEvidence("float.from-rational",f.status,fEvidence),v.id+" float");
   row.floating=f;row.descriptions.push(outcomes.classify("float.from-rational",f.status));row.evidence.push({operation:"float.from-rational",local:f.status,...fEvidence});
   if(f.status==="OK"){
    check(f.bits===v.expected.bits&&f.inexact===v.expected.inexact,v.id+" bits");
    const packet={unit:v.quantity.target,quantity:q.value,format:v.format,bits:f.bits,inexact:f.inexact};
    const raw=codec.encode("review-packet",packet);
    check(raw===canonical(packet)&&eq(codec.decode("review-packet",raw),packet),v.id+" representation");
    const inspection=floating.inspect(v.format,f.bits);
    check(inspection.status==="OK"&&inspection.negative===negative,v.id+" inspection");
    if(!f.inexact)check(inspection.numerator===(negative?q.value.numerator.slice(1):q.value.numerator)&&inspection.denominator===q.value.denominator,v.id+" semantic preservation");
    row.packet=packet;row.canonical=raw;row.inspection=inspection;
   }
  }
  rows.push(row);
 }
 const wider=clone(types);wider.types.find(t=>t.id==="numeric-bits").max_bytes=16;
 const narrower=clone(types);narrower.types.find(t=>t.id==="numeric-bits").max_bytes=2;
 check(factories.types.assessCompatibility(types,"review-packet",wider,"review-packet")==="STRUCTURAL_SUBSET","schema widening");
 check(factories.types.assessCompatibility(types,"review-packet",narrower,"review-packet")==="NOT_PROVEN","schema narrowing");
 // This session negotiates exact actual file digests, not proof of semantic equivalence.
 const ids=["types","quantity","float","outcomes"],rev="1.0.0";
 const representation={id:"review-json",digest:digests.types};
 const dep=id=>({contract:id,revisions:[rev],features:[],when_feature:null});
 const catalogue={format:"oaif.dependency-review/1",status:"REVIEW_ONLY",normative_admission:false,contracts:ids.map(id=>({id,revisions:[{revision:rev,digest:digests[id],representations:[representation],features:[],dependencies:id==="outcomes"?ids.filter(x=>x!=="outcomes").map(dep):[]}]}))};
 const endpoint={contracts:catalogue.contracts.map(c=>({id:c.id,revisions:c.revisions.map(r=>({revision:r.revision,digest:r.digest,representations:r.representations,offered:[],required:[]}))}))};
 const resolver=factories.dependency(catalogue),roots=[{contract:"outcomes",revisions:[rev],features:[]}];
 const plan=resolver.resolve(endpoint,endpoint,roots);
 check(plan.status==="OK"&&plan.plan.length===4&&plan.plan.at(-1).contract==="outcomes"&&plan.plan.every(r=>r.digest===digests[r.contract]),"digest plan");
 const wrong=clone(endpoint);wrong.contracts.find(c=>c.id==="float").revisions[0].digest="0".repeat(64);
 check(resolver.resolve(endpoint,wrong,roots).status==="NO_SOLUTION","digest mismatch");
 const wrongRep=clone(endpoint);wrongRep.contracts.find(c=>c.id==="types").revisions[0].representations[0].digest="0".repeat(64);
 check(resolver.resolve(endpoint,wrongRep,roots).status==="NO_SOLUTION","representation mismatch");
 return {vectors:rows,structural_checks:2,negotiation_checks:3,negotiated_plan:plan.plan};
}
const root=fileURLToPath(new URL('../',import.meta.url));
const read=path=>readFileSync(new URL('../'+path,import.meta.url));
const parse=path=>JSON.parse(read(path));
const manifest=parse('governance/semantic-review-integration.json');
const fixture=parse('test-vectors/draft-semantic-integration-v1.json');
if(manifest.schema!=='oaif.semantic-integration-review/1'||manifest.status!=='REVIEW_ONLY'||manifest.normative_admission!==false||
 fixture.format!=='oaif.semantic-integration-vectors/1'||fixture.status!=='REVIEW_ONLY'||!Array.isArray(fixture.vectors)||!fixture.vectors.length||
 new Set(fixture.vectors.map(v=>v.id)).size!==fixture.vectors.length)throw Error('invalid review identity');
const source_commit=execFileSync('git',['rev-parse','HEAD'],{cwd:root,encoding:'utf8'}).trim();
execFileSync('git',['diff','--quiet','HEAD','--'],{cwd:root});
const artifact_sha256={};
for(const [path,pin] of Object.entries(manifest.artifacts)){
 if(!/^(?:conformance|idl)\/[A-Za-z0-9._-]+$/.test(path)||! /^[a-f0-9]{40}$/.test(pin))throw Error('invalid artifact path or pin');
 const bytes=read(path);
 const blob=createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
 if(blob!==pin)throw Error('artifact blob mismatch '+path);
 artifact_sha256[path]=createHash('sha256').update(bytes).digest('hex');
}
const models=Object.fromEntries(Object.entries(manifest.model_paths).map(([k,p])=>[k,parse(p)]));
const digests=Object.fromEntries(Object.entries(manifest.model_paths).map(([k,p])=>[k,artifact_sha256[p]]));
const factories={types:{compilePortableTypes,assessCompatibility},quantity:compileQuantities,float:makeFloatingPoint,outcomes:compileOutcomes,dependency:compileDependencyResolver};
const result=runIntegration(models,fixture,factories,digests);
console.log(JSON.stringify({schema:'oaif.semantic-integration-report/1',scope:'REVIEW_ONLY',normative_admission:false,independent_qualification:'NOT RUN',source_commit,artifact_sha256,...result,status:'PASS'}));
