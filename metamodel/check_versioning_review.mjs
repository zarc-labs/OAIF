// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {compare,classify,compatible,admitSequence} from "./d02_versioning_model.mjs";
const load=name=>JSON.parse(readFileSync(new URL("./d02-versioning-review-01/"+name,import.meta.url),"utf8"));
const m=load("model.json"),f=load("vectors.json");
if(m.status!=="REVIEW_ONLY"||m.normative_admission!==false||f.status!=="REVIEW_ONLY"||f.normative_admission!==false)throw new Error("invalid review scope");
const ops={compare,classify,compatible,admit_sequence:admitSequence};
const seen=new Set();let cases=0;
for(const row of f.cases){
  assert(!seen.has(row.id),row.id);seen.add(row.id);
  assert(row.op in ops,row.id);
  const actual=row.op==="admit_sequence"?admitSequence(row.input):ops[row.op](...row.input);
  assert.deepEqual(actual,row.expected,row.id);
  cases++;
}
assert.equal(cases,m.case_count,"case_count");
console.log(JSON.stringify({cases}));