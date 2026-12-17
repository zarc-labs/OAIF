// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Read-only review demonstration; no product dependencies or transport claims.
import {readFileSync} from 'node:fs';
import {admit} from './observation.mjs';
const request = JSON.parse(readFileSync(0, 'utf8'));
if (!Array.isArray(request)) throw new TypeError('expected record array');
process.stdout.write(JSON.stringify(request.map(record => ({
  admitted: admit(record), record: admit(record) ? record : null
}))) + '\n');
