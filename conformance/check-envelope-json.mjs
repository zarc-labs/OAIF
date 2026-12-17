// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {admit,encode,decode} from './envelope_json.mjs';
const load = name => JSON.parse(readFileSync(new URL('../test-vectors/'+name,import.meta.url),'utf8'));
const fixture = load('draft-envelope-json-v1.json');
for (const v of fixture.vectors) {
  assert.equal(encode(v.record),v.canonical,v.id);
  assert.deepEqual(decode(v.canonical),v.record,v.id);
}
for (const v of fixture.rejected) assert.throws(()=>decode(v));
for (const v of load('draft-observation-envelope-v1.json').vectors) assert.equal(admit(v.record),v.expected,v.id);
console.log('Envelope JSON canonical vectors passed: '+fixture.vectors.length+'; refused: '+fixture.rejected.length);
