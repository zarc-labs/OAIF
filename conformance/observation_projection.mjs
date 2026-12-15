// Review-only projection between existing observation profiles.
import {admit as admitEnvelope} from './envelope_json.mjs';
import {admit as admitObservation} from './observation.mjs';
import {METADATA} from '../bindings/generated/envelope_metadata.mjs';

const identity = METADATA.identity_fields;
const contextFields = [...identity, 'unit'];
const token = value => typeof value === 'string' && /^[A-Za-z][A-Za-z0-9._-]{0,63}(?![\s\S])/.test(value);
export function project(record, context) {
  if (!admitEnvelope(record)) return {status: 'INVALID_SOURCE'};
  if (context === null || typeof context !== 'object' || Array.isArray(context) ||
      Object.keys(context).length !== contextFields.length ||
      !contextFields.every(key => Object.hasOwn(context, key)) ||
      !identity.every(key => token(context[key])) || context.unit !== '1')
    return {status: 'INVALID_CONTEXT'};
  if (contextFields.some(key => context[key] !== record[key]))
    return {status: 'CONTEXT_MISMATCH'};
  if (Object.hasOwn(record, 'correlation')) return {status: 'UNREPRESENTABLE_CORRELATION'};
  const clock = record.clock;
  if (!['synchronized', 'local'].includes(clock.quality)) return {status: 'UNREPRESENTABLE_CLOCK'};
  if (clock.quality === 'synchronized' && clock.uncertainty_us > 0xffffffff)
    return {status: 'UNREPRESENTABLE_UNCERTAINTY'};
  const result = {
    contract: 'draft.oaif.observation/1', major: 1, minor: 0,
    producer: record.producer, epoch: record.epoch, clock_domain: record.clock_domain,
    sequence: record.sequence, timestamp_ms: clock.timestamp_ms, quality: clock.quality,
    status: record.status, unit: record.unit, mandatory: [],
  };
  if (clock.quality === 'synchronized') result.uncertainty_us = clock.uncertainty_us;
  if (record.status === 'available') result.value_ppm = record.value_ppm;
  if (!admitObservation(result)) throw new Error('projection violates target profile');
  return {status: 'REVIEW_PROJECTED', record: result, context: {...context}};
}
