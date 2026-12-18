// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {replay} from "../metamodel/namespace_model.mjs";
const root=new URL("../",import.meta.url);
const read=p=>JSON.parse(readFileSync(new URL(p,root),"utf8"));
const model=read("metamodel/namespace-review-01/model.json");
const fixture=read("metamodel/namespace-review-01/vectors.json");
const idl=read("idl/draft-namespace-model-v1.json");
assert(model.status==="REVIEW_ONLY"&&model.normative_admission===false,"model scope");
assert(fixture.status==="REVIEW_ONLY"&&fixture.normative_admission===false,"fixture scope");
assert(idl.format==="oaif.namespace-model-review/1"&&idl.status==="REVIEW_ONLY"&&idl.normative_admission===false,"idl scope");
assert(idl.models.vectors==="metamodel/namespace-review-01/vectors.json","idl vector pointer");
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
// The IDL token must be self-anchored: an unanchored pattern tested with .test()
// passes any string that merely starts with a legal token, which is how the
// superseded grammar let a 65-character label slip through a "conforms" check.
assert(idl.grammar.token.startsWith("^")&&idl.grammar.token.endsWith("$"),"idl token not anchored");
assert(idl.grammar.max_length===64,"idl grammar length bound");
const conforms=t=>token.test(t)&&t.length<=idl.grammar.max_length;
for(const ns of idl.examples.namespaces)assert(conforms(ns),"idl example namespace "+ns);
for(const id of idl.examples.identifiers)assert(conforms(id),"idl example identifier "+id);
// The authority artifact and the model must state one grammar, not two.
const authority=read("idl/namespace-authority-v1.json");
assert(authority.format==="oaif.namespace-authority-review/1","authority format");
assert(authority.status==="REVIEW_ONLY"&&authority.normative_admission===false,"authority scope");
assert(authority.label_grammar.token===idl.grammar.token,"authority/model grammar drift");
assert(authority.label_grammar.max_length===idl.grammar.max_length,"authority/model length drift");
for(const f of authority.label_grammar.accepted_forms)
  assert(conforms(f.token),"authority accepted form rejected: "+f.token);
for(const f of authority.label_grammar.rejected_forms)
  assert(!conforms(f.token),"authority rejected form accepted: "+f.token);
for(const ns of idl.examples.illustrative_only)assert(conforms(ns),"illustrative example "+ns);
for(const s of authority.segments)
  assert(authority.reserved_first_labels.includes(s.label),"undeclared segment "+s.label);
for(const ns of idl.examples.namespaces)
  assert(["partner","vendor"].includes(ns.split(".")[0]),"conforming example outside an open segment: "+ns);
assert(idl.events.declare.length===2&&idl.events.define.length===5&&idl.events.resolve.length===3&&idl.events.resolve_exact.length===4&&idl.events.retire.length===3,"idl event fields");
assert(idl.grammar.max_events===128&&idl.grammar.max_body_length===256,"idl bounds");
console.log(JSON.stringify({schema:"oaif.d02-namespace-conformance/1",scope:"REVIEW_ONLY",vectors:seen.size,steps,statuses_exercised:[...usedStatuses].sort(),idl_statuses:idl.statuses.length,authority_segments:authority.segments.length,grammar_rejections_exercised:authority.label_grammar.rejected_forms.length,grammar_acceptances_exercised:authority.label_grammar.accepted_forms.length,status:"PASS",normative_admission:false,independent_qualification:"NOT RUN"}));