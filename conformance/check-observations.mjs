// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {admit} from './observation.mjs';

const fixture = JSON.parse(readFileSync(new URL('../test-vectors/draft-observation-v1.json', import.meta.url), 'utf8'));
assert.equal(fixture.status, 'REVIEW_ONLY');
assert.ok(fixture.vectors.length > 0);
const ids = new Set();
for (const vector of fixture.vectors) {
  assert.equal(typeof vector.expected, 'boolean');
  assert.ok(!ids.has(vector.id), vector.id);
  ids.add(vector.id);
  const before = JSON.stringify(vector.record);
  assert.equal(admit(vector.record), vector.expected, vector.id);
  assert.equal(JSON.stringify(vector.record), before, vector.id + ': mutation');
}
console.log('JavaScript review vectors passed: ' + ids.size);
