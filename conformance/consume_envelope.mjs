// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Separate local review consumer for canonical envelope bytes.
import {readFileSync} from 'node:fs';
import {decode} from './envelope_json.mjs';
let outcome;
try {
  const record = decode(readFileSync(0,'utf8'));
  outcome = {status:'OK', producer:record.producer, stream:record.stream,
             epoch:record.epoch, sequence:record.sequence, clock:record.clock,
             observation_status:record.status, value_ppm:record.value_ppm ?? null};
} catch {
  outcome = {status:'INVALID'};
}
process.stdout.write(JSON.stringify(outcome)+'\n');
