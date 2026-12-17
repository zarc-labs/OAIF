// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {compare} from "./clock_comparison_review.mjs";
const f=JSON.parse(readFileSync(new URL("./clock-comparison-review-01/vectors.json",import.meta.url),"utf8"));
const seen=new Set();
for(const row of f.vectors){
  assert(!seen.has(row.id),row.id);seen.add(row.id);
  const before=JSON.stringify(row.request);
  assert.deepEqual(compare(row.request),row.expected,row.id);
  assert.equal(JSON.stringify(row.request),before,row.id);
}
console.log(JSON.stringify({vectors:seen.size}));
