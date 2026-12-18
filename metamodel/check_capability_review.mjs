// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {replay} from "./d02_capability_model.mjs";
const load=name=>JSON.parse(readFileSync(new URL("./d02-capability-review-01/"+name,import.meta.url),"utf8"));
const m=load("model.json"),f=load("vectors.json");
if(m.status!=="REVIEW_ONLY"||m.normative_admission!==false||f.status!=="REVIEW_ONLY"||f.normative_admission!==false)throw new Error("invalid review scope");
const seen=new Set();let steps=0;
for(const row of f.vectors){
  assert(!seen.has(row.id),row.id);seen.add(row.id);
  const before=JSON.stringify(row.input);
  const actual=replay(row.input);
  assert.deepEqual(actual,row.expected,row.id);
  assert.equal(JSON.stringify(row.input),before,row.id);
  steps+=actual.steps?.length??0;
}
assert.equal(seen.size,m.fixture_count,"fixture_count");
assert.equal(steps,m.event_count,"event_count");
console.log(JSON.stringify({vectors:seen.size,steps}));