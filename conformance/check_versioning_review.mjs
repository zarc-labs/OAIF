// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {compare,classify,compatible,admitSequence} from "../metamodel/d02_versioning_model.mjs";
const root=new URL("../",import.meta.url);
const read=p=>JSON.parse(readFileSync(new URL(p,root),"utf8"));
const model=read("metamodel/d02-versioning-review-01/model.json");
const fixture=read("metamodel/d02-versioning-review-01/vectors.json");
const idl=read("idl/draft-versioning-policy-v1.json");
assert(model.status==="REVIEW_ONLY"&&model.normative_admission===false,"model scope");
assert(fixture.status==="REVIEW_ONLY"&&fixture.normative_admission===false,"fixture scope");
assert(idl.format==="oaif.versioning-policy-review/1"&&idl.status==="REVIEW_ONLY"&&idl.normative_admission===false,"idl scope");
assert(idl.models.vectors==="metamodel/d02-versioning-review-01/vectors.json","idl vector pointer");
for(const p of [idl.models.python,idl.models.javascript,...idl.models.checks])assert(p.startsWith("metamodel/")||p.startsWith("conformance/"),"idl pointer shape");
const ops={compare,classify,compatible,admit_sequence:admitSequence};
assert.deepEqual([...idl.operations].sort(),Object.keys(ops).sort(),"idl operations");
const seen=new Set();let cases=0;
const grammar=new RegExp("^"+idl.grammar.version+"$");
for(const row of fixture.cases){
  assert(!seen.has(row.id),row.id);seen.add(row.id);
  assert(row.op in ops,row.id);
  const actual=row.op==="admit_sequence"?admitSequence(row.input):ops[row.op](...row.input);
  assert.deepEqual(actual,row.expected,row.id);
  const result=typeof actual==="string"?actual:actual.status;
  assert(idl.statuses[row.op].includes(result),"idl status missing "+result);
  cases++;
}
assert.equal(cases,model.case_count,"case_count");
for(const v of idl.examples.versions)assert(grammar.test(v),"idl example version "+v);
for(const seq of idl.examples.sequences)for(const v of seq)assert(grammar.test(v),"idl example sequence version "+v);
assert(idl.grammar.components===3&&idl.grammar.max_sequence_length===64,"idl bounds");
console.log(JSON.stringify({schema:"oaif.d02-versioning-conformance/1",scope:"REVIEW_ONLY",cases,status:"PASS",normative_admission:false,independent_qualification:"NOT RUN"}));