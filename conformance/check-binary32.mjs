// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {convert} from './binary32.mjs';
const {vectors} = JSON.parse(readFileSync(new URL('../test-vectors/draft-binary32-v1.json', import.meta.url), 'utf8'));
assert.ok(vectors.length);
for (const v of vectors) assert.deepEqual(convert(v.bits), [v.status, v.value], v.id);
console.log('Binary32 JavaScript vectors passed: ' + vectors.length);
