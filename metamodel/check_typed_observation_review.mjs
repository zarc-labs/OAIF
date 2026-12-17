// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {admit} from "./typed_observation_review.mjs";
const f=JSON.parse(readFileSync(new URL("./typed-observation-review-01/vectors.json",import.meta.url),"utf8"));
const seen=new Set();
for(const row of f.vectors){
 assert(!seen.has(row.id),row.id);seen.add(row.id);
 const before=JSON.stringify(row.input);
 assert.deepEqual(admit(row.input),row.expected,row.id);
 assert.equal(JSON.stringify(row.input),before,row.id);
}
console.log(JSON.stringify({vectors:seen.size}));
