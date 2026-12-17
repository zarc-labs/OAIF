// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {replay} from "../metamodel/d02_namespace_model.mjs";
const root=new URL("../",import.meta.url);
const read=p=>JSON.parse(readFileSync(new URL(p,root),"utf8"));
const model=read("metamodel/d02-namespace-review-01/model.json");
const fixture=read("metamodel/d02-namespace-review-01/vectors.json");
const idl=read("idl/draft-namespace-model-v1.json");
assert(model.status==="REVIEW_ONLY"&&model.normative_admission===false,"model scope");
assert(fixture.status==="REVIEW_ONLY"&&fixture.normative_admission===false,"fixture scope");
assert(idl.format==="oaif.namespace-model-review/1"&&idl.status==="REVIEW_ONLY"&&idl.normative_admission===false,"idl scope");
assert(idl.models.vectors==="metamodel/d02-namespace-review-01/vectors.json","idl vector pointer");
for(const p of [idl.models.python,idl.models.javascript,...idl.models.checks])assert(p.startsWith("metamodel/")||p.startsWith("conformance/"),"idl pointer shape");
// IDL grammar and status tables must agree with the exercised vectors.
const seen=new Set();let steps=0;const usedStatuses=new Set();
for(const row of fixture.vectors){
  assert(!seen.has(row.id),row.id);seen.add(row.id);
  const before=JSON.stringify(row.input);
  const actual=replay(row.input);
  assert.deepEqual(actual,row.expected,row.id);
  assert.equal(JSON.stringify(row.input),before,row.id);
  for(const s of actual.steps??[])usedStatuses.add(s.status);
  steps+=actual.steps?.length??0;
}
assert.equal(seen.size,model.fixture_count,"fixture_count");
assert.equal(steps,model.event_count,"event_count");
for(const s of usedStatuses)assert(idl.statuses.includes(s),"idl status missing "+s);
const token=new RegExp(idl.grammar.token);
for(const ns of idl.examples.namespaces)assert(token.test(ns),"idl example namespace "+ns);
for(const id of idl.examples.identifiers)assert(token.test(id),"idl example identifier "+id);
assert(idl.events.declare.length===2&&idl.events.define.length===5&&idl.events.resolve.length===3&&idl.events.resolve_exact.length===4&&idl.events.retire.length===3,"idl event fields");
assert(idl.grammar.max_events===128&&idl.grammar.max_body_length===256,"idl bounds");
console.log(JSON.stringify({schema:"oaif.d02-namespace-conformance/1",scope:"REVIEW_ONLY",vectors:seen.size,steps,statuses_exercised:[...usedStatuses].sort(),idl_statuses:idl.statuses.length,status:"PASS",normative_admission:false,independent_qualification:"NOT RUN"}));