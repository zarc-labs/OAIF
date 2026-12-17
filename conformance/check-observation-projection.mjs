// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {project} from './observation_projection.mjs';
const fixture = JSON.parse(readFileSync(new URL('../test-vectors/review-observation-projection-v1.json', import.meta.url), 'utf8'));
assert.equal(fixture.status, 'REVIEW_ONLY');
assert.equal(fixture.normative_admission, false);
for (const vector of fixture.vectors) {
  const before = structuredClone(vector);
  assert.deepEqual(project(vector.record, vector.context), vector.expected, vector.id);
  assert.deepEqual(vector, before, vector.id);
}
console.log('Observation projection review vectors passed: ' + fixture.vectors.length);
