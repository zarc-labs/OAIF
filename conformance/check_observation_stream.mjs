// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {admit as admitStream} from '../metamodel/epoch_model.mjs';
import {admit as admitExtension} from './observation_extensions.mjs';

const streamFixture = JSON.parse(readFileSync(new URL('../test-vectors/d04-epoch-stream-v1.json', import.meta.url), 'utf8'));
assert.equal(streamFixture.status, 'REVIEW_ONLY');
assert.ok(streamFixture.vectors.length > 0);
const streamIds = new Set();
for (const vector of streamFixture.vectors) {
  assert.equal(typeof vector.expected, 'object');
  assert.ok(!streamIds.has(vector.id), vector.id);
  streamIds.add(vector.id);
  const before = JSON.stringify(vector.document);
  assert.deepEqual(admitStream(vector.document), vector.expected, vector.id);
  assert.equal(JSON.stringify(vector.document), before, vector.id + ': mutation');
}
console.log('observation-stream stream review vectors passed: ' + streamIds.size);

const extensionFixture = JSON.parse(readFileSync(new URL('../test-vectors/d04-observation-provenance-v1.json', import.meta.url), 'utf8'));
assert.equal(extensionFixture.status, 'REVIEW_ONLY');
assert.ok(extensionFixture.vectors.length > 0);
const extensionIds = new Set();
for (const vector of extensionFixture.vectors) {
  assert.equal(typeof vector.expected, 'object');
  assert.ok(!extensionIds.has(vector.id), vector.id);
  extensionIds.add(vector.id);
  const before = JSON.stringify(vector.record);
  assert.deepEqual(admitExtension(vector.record), vector.expected, vector.id);
  assert.equal(JSON.stringify(vector.record), before, vector.id + ': mutation');
}
console.log('observation-stream envelope extension review vectors passed: ' + extensionIds.size);
console.log('observation-stream total review vectors passed: ' + (streamIds.size + extensionIds.size));