// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/**
 * Review-only observation stream model for epochs, restarts, sequence
 * continuity and clock-domain identity (Programme D track observation-stream).
 *
 * Draft, non-normative, review proposal only. This module admits synthetic
 * parsed JSON stream documents against the declared stream header and returns
 * explicit outcomes. It is not a durable store, a trusted epoch allocator, a
 * clock authority or a physical qualification claim. Timestamps are only ever
 * compared within one declared clock domain; cross-domain ordering is never
 * interpreted. Physical clock accuracy remains target-specific qualification
 * and is out of scope here.
 */
const CONTRACT = 'draft.oaif.observation-stream/1';
const REVISION = '1.0.0';
const MAX = Number.MAX_SAFE_INTEGER;
const QUALITIES = new Set(['synchronized', 'holdover', 'local', 'lost']);

const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const identifier = value => typeof value === 'string' &&
  /^[A-Za-z][A-Za-z0-9._-]{0,63}(?![\s\S])/.test(value);
const uint = (value, max) => Number.isSafeInteger(value) && value >= 0 && value <= max;
const exact = (value, fields) => object(value) && Object.keys(value).length === fields.length &&
  fields.every(field => Object.prototype.hasOwnProperty.call(value, field));

const DOCUMENT_FIELDS = ['contract', 'revision', 'producer', 'stream', 'clock_domains', 'first_epoch', 'records'];
const BASE_RECORD_FIELDS = ['epoch', 'sequence', 'clock_domain', 'quality'];

function refuse(outcome) {
  return {status: 'REFUSED', outcome};
}

function structure(document) {
  if (!exact(document, DOCUMENT_FIELDS)) return 'INVALID_DOCUMENT';
  if (document.contract !== CONTRACT || document.revision !== REVISION) return 'INVALID_DOCUMENT';
  if (![document.producer, document.stream, document.first_epoch].every(identifier)) return 'INVALID_DOCUMENT';
  const {clock_domains, records} = document;
  if (!Array.isArray(clock_domains) || clock_domains.length === 0 || !clock_domains.every(identifier)) {
    return 'INVALID_DOCUMENT';
  }
  if (new Set(clock_domains).size !== clock_domains.length) return 'INVALID_DOCUMENT';
  if (!Array.isArray(records) || records.length === 0 || !records.every(object)) return 'INVALID_DOCUMENT';
  for (const record of records) {
    const keys = Object.keys(record);
    if (!BASE_RECORD_FIELDS.every(field => keys.includes(field))) return 'INVALID_DOCUMENT';
    if (keys.some(key => !BASE_RECORD_FIELDS.includes(key) && key !== 'timestamp_ms' &&
        key !== 'uncertainty_us' && key !== 'restart')) return 'INVALID_DOCUMENT';
    if (!QUALITIES.has(record.quality)) return 'INVALID_CLOCK_ANNOTATION';
    if (record.quality === 'lost') {
      if (Object.hasOwn(record, 'timestamp_ms') || Object.hasOwn(record, 'uncertainty_us')) {
        return 'INVALID_CLOCK_ANNOTATION';
      }
    } else if (record.quality === 'local') {
      if (!uint(record.timestamp_ms, MAX) || Object.hasOwn(record, 'uncertainty_us')) {
        return 'INVALID_CLOCK_ANNOTATION';
      }
    } else if (!uint(record.timestamp_ms, MAX) || !uint(record.uncertainty_us, MAX)) {
      return 'INVALID_CLOCK_ANNOTATION';
    }
    if (!identifier(record.epoch) || !identifier(record.clock_domain)) return 'INVALID_DOCUMENT';
    if (!uint(record.sequence, MAX)) return 'INVALID_DOCUMENT';
    if (Object.hasOwn(record, 'restart')) {
      if (!exact(record.restart, ['previous_epoch', 'restart_id'])) return 'INVALID_DOCUMENT';
      if (![record.restart.previous_epoch, record.restart.restart_id].every(identifier)) return 'INVALID_DOCUMENT';
    }
  }
  return null;
}

export function admit(document) {
  const structural = structure(document);
  if (structural) return refuse(structural);
  const declared = new Set(document.clock_domains);
  const lastTimestamps = new Map();
  const retiredEpochs = new Set();
  let currentEpoch = null;
  let lastSequence = null;
  let freshRun = false;
  for (const [index, record] of document.records.entries()) {
    if (!declared.has(record.clock_domain)) return refuse('UNKNOWN_CLOCK_DOMAIN');
    if (index === 0) {
      if (Object.hasOwn(record, 'restart')) return refuse('RESTART_WITHOUT_PREDECESSOR');
      if (record.epoch !== document.first_epoch) return refuse('FIRST_EPOCH_MISMATCH');
      currentEpoch = record.epoch;
      freshRun = true;
      lastSequence = null;
    } else {
      if (record.epoch === currentEpoch) {
        if (Object.hasOwn(record, 'restart')) return refuse('RESTART_SAME_EPOCH');
      } else {
        if (retiredEpochs.has(record.epoch)) return refuse('EPOCH_REGRESSION');
        if (!Object.hasOwn(record, 'restart')) return refuse('UNANNOTATED_EPOCH_TRANSITION');
        if (record.restart.previous_epoch !== currentEpoch) return refuse('RESTART_EPOCH_MISMATCH');
        retiredEpochs.add(currentEpoch);
        currentEpoch = record.epoch;
        freshRun = true;
        lastSequence = null;
      }
    }
    if (freshRun) {
      if (record.sequence !== 0) return refuse('SEQUENCE_NOT_INITIAL');
      freshRun = false;
    } else {
      if (record.sequence === lastSequence) return refuse('DUPLICATE_SEQUENCE_ID');
      if (record.sequence < lastSequence) return refuse('SEQUENCE_REGRESSION');
      if (record.sequence > lastSequence + 1) return refuse('SEQUENCE_GAP');
    }
    lastSequence = record.sequence;
    if (record.quality !== 'lost') {
      // Clock-domain identity: timestamps are compared only within one domain.
      const previous = lastTimestamps.get(record.clock_domain);
      if (previous !== undefined && record.timestamp_ms < previous) return refuse('TIMESTAMP_REGRESSION');
      lastTimestamps.set(record.clock_domain, record.timestamp_ms);
    }
  }
  return {status: 'ACCEPTED', record_count: document.records.length};
}