// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {replay} from "./storage_ownership_review.mjs";
const f=JSON.parse(readFileSync(new URL("./storage-ownership-review-01/vectors.json",import.meta.url),"utf8"));
const seen=new Set();let steps=0;
for(const row of f.vectors){
  assert(!seen.has(row.id),row.id);seen.add(row.id);
  const before=JSON.stringify(row.input);
  const actual=replay(row.input);
  assert.deepEqual(actual,row.expected,row.id);
  assert.equal(JSON.stringify(row.input),before,row.id);
  steps+=actual.steps?.length??0;
}
console.log(JSON.stringify({vectors:seen.size,steps}));
