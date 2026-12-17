// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {admit} from "./epoch_model.mjs";
const f=JSON.parse(readFileSync(new URL("../test-vectors/d04-epoch-stream-v1.json",import.meta.url),"utf8"));
const seen=new Set();
for(const row of f.vectors){
 assert(!seen.has(row.id),row.id);seen.add(row.id);
 const before=JSON.stringify(row.document);
 assert.deepEqual(admit(row.document),row.expected,row.id);
 assert.equal(JSON.stringify(row.document),before,row.id);
}
console.log(JSON.stringify({vectors:seen.size}));