// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Separate review implementation of the restricted observation envelope representation.
import {METADATA} from '../bindings/generated/envelope_metadata.mjs';
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const identifier = value => typeof value === 'string' && /^[A-Za-z][A-Za-z0-9._-]{0,63}(?![\s\S])/.test(value);
const uint = (value, limit=Number.MAX_SAFE_INTEGER) => Number.isSafeInteger(value) && value >= 0 && value <= limit;
const identities = METADATA.identity_fields;
const required = METADATA.required_fields;
const allowed = new Set([...required,...METADATA.optional_fields]);
const exact = (obj, keys) => object(obj) && Object.keys(obj).length === keys.length && keys.every(key => Object.hasOwn(obj,key));
function clock(value) {
  if (!object(value)) return false;
  if (value.quality === 'lost') return exact(value,['quality']);
  if (value.quality === 'local') return exact(value,['quality','timestamp_ms']) && uint(value.timestamp_ms);
  return ['synchronized','holdover'].includes(value.quality) &&
    exact(value,['quality','timestamp_ms','uncertainty_us']) && uint(value.timestamp_ms) && uint(value.uncertainty_us);
}
export function admit(record) {
  if (!object(record) || required.some(key=>!Object.hasOwn(record,key)) ||
      Object.keys(record).some(key=>!allowed.has(key)) ||
      record.contract !== METADATA.contract || record.revision !== METADATA.revision ||
      !identities.every(key=>identifier(record[key])) || !uint(record.sequence) || record.unit !== METADATA.unit ||
      !clock(record.clock) || (Object.hasOwn(record,'correlation') && !identifier(record.correlation))) return false;
  return record.status === 'available' ? record.clock.quality !== 'lost' && uint(record.value_ppm,METADATA.value_max)
    : record.status === 'unavailable' && !Object.hasOwn(record,'value_ppm');
}
function sort(value) {
  if (object(value)) return Object.fromEntries(Object.keys(value).sort().map(key=>[key,sort(value[key])]));
  return value;
}
export function encode(record) {
  if (!admit(record)) throw new TypeError('invalid envelope');
  const raw = JSON.stringify(sort(record));
  if (raw.length > 4096) throw new RangeError('envelope exceeds size limit');
  return raw;
}
export function decode(raw) {
  if (typeof raw !== 'string' || raw.length < 1 || raw.length > 4096 || /[^\x00-\x7f]/.test(raw))
    throw new TypeError('invalid representation');
  const record = JSON.parse(raw);
  if (encode(record) !== raw) throw new TypeError('noncanonical envelope');
  return record;
}
