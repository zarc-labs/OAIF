// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/**
 * Review-only observation envelope extension for provenance chains, restart
 * annotations and clock uncertainty annotation (Programme D track observation-stream).
 *
 * Draft, non-normative, review proposal only. Extends the identity and clock
 * semantics of draft.oaif.observation-envelope/1 without editing it: adds a
 * required provenance chain and an optional restart annotation. This is not an
 * authentication, trust or durability claim; digests are syntactic only and no
 * expected-pin comparison is made. Physical clock accuracy remains
 * target-specific qualification and is out of scope here.
 */
const CONTRACT = 'draft.oaif.observation-envelope-extension/1';
const REVISION = '1.0.0';
const MAX = Number.MAX_SAFE_INTEGER;
const VALUE_MAX = 1000000;
const CHAIN_MAX = 16;

const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const identifier = value => typeof value === 'string' &&
  /^[A-Za-z][A-Za-z0-9._-]{0,63}(?![\s\S])/.test(value);
const digest = value => typeof value === 'string' && /^[0-9a-f]{64}$/.test(value);
const uint = (value, max) => Number.isSafeInteger(value) && value >= 0 && value <= max;
const exact = (value, fields) => object(value) && Object.keys(value).length === fields.length &&
  fields.every(field => Object.prototype.hasOwnProperty.call(value, field));

const REQUIRED = ['contract', 'revision', 'producer', 'stream', 'quantity', 'build',
  'configuration', 'epoch', 'clock_domain', 'sequence', 'clock', 'status', 'unit', 'provenance'];
const OPTIONAL = ['restart', 'value_ppm'];
const IDENTITY = ['producer', 'stream', 'quantity', 'build', 'configuration', 'epoch', 'clock_domain'];

function refuse(outcome) {
  return {status: 'REFUSED', outcome};
}

function validClock(clock) {
  if (!object(clock)) return false;
  const quality = clock.quality;
  if (quality === 'lost') return Object.keys(clock).length === 1;
  if (quality === 'local') {
    return exact(clock, ['quality', 'timestamp_ms']) && uint(clock.timestamp_ms, MAX);
  }
  if (quality === 'synchronized' || quality === 'holdover') {
    return exact(clock, ['quality', 'timestamp_ms', 'uncertainty_us'])
      && uint(clock.timestamp_ms, MAX) && uint(clock.uncertainty_us, MAX);
  }
  return false;
}

export function admit(record) {
  if (!object(record)) return refuse('INVALID_STRUCTURE');
  const keys = Object.keys(record);
  if (keys.some(key => !REQUIRED.includes(key) && !OPTIONAL.includes(key))) return refuse('INVALID_STRUCTURE');
  if (!REQUIRED.every(key => Object.hasOwn(record, key))) return refuse('INVALID_STRUCTURE');
  if (record.contract !== CONTRACT || record.revision !== REVISION) return refuse('INVALID_STRUCTURE');
  if (!IDENTITY.every(key => identifier(record[key]))) return refuse('INVALID_STRUCTURE');
  if (!uint(record.sequence, MAX) || record.unit !== '1') return refuse('INVALID_STRUCTURE');
  if (!['available', 'unavailable'].includes(record.status)) return refuse('INVALID_STRUCTURE');
  if (Object.hasOwn(record, 'restart') && !exact(record.restart, ['previous_epoch', 'restart_id'])) {
    return refuse('INVALID_STRUCTURE');
  }
  if (Object.hasOwn(record, 'restart') &&
      ![record.restart.previous_epoch, record.restart.restart_id].every(identifier)) {
    return refuse('INVALID_STRUCTURE');
  }
  if (!validClock(record.clock)) return refuse('INVALID_CLOCK_ANNOTATION');
  const provenance = record.provenance;
  if (!exact(provenance, ['producer', 'configuration_sha256', 'upstream'])) return refuse('PROVENANCE_MALFORMED');
  if (!identifier(provenance.producer) || !digest(provenance.configuration_sha256)) {
    return refuse('PROVENANCE_MALFORMED');
  }
  if (!Array.isArray(provenance.upstream) || provenance.upstream.length > CHAIN_MAX - 1) {
    return refuse('PROVENANCE_MALFORMED');
  }
  const links = [[provenance.producer, provenance.configuration_sha256]];
  for (const link of provenance.upstream) {
    if (!exact(link, ['producer', 'configuration_sha256'])) return refuse('PROVENANCE_MALFORMED');
    if (!identifier(link.producer) || !digest(link.configuration_sha256)) return refuse('PROVENANCE_MALFORMED');
    links.push([link.producer, link.configuration_sha256]);
  }
  const unique = new Set(links.map(([producer, sha]) => producer + '\u0000' + sha));
  if (unique.size !== links.length) return refuse('PROVENANCE_CYCLE');
  if (record.status === 'available') {
    if (record.clock.quality === 'lost' || !uint(record.value_ppm, VALUE_MAX)) return refuse('INVALID_VALUE');
  } else if (Object.hasOwn(record, 'value_ppm')) {
    return refuse('INVALID_VALUE');
  }
  if (Object.hasOwn(record, 'restart') && record.restart.previous_epoch === record.epoch) {
    return refuse('RESTART_EPOCH_MISMATCH');
  }
  return {status: 'VALID_ENVELOPE_EXTENSION'};
}