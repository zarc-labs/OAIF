// Review-only observation validator for parsed JSON values.
const required = [
  'contract', 'major', 'minor', 'producer', 'epoch', 'sequence',
  'clock_domain', 'timestamp_ms', 'quality', 'status', 'unit', 'mandatory',
];
const allowed = new Set([...required, 'uncertainty_us', 'value_ppm', 'optional']);
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const uint = (value, max) => Number.isSafeInteger(value) && value >= 0 && value <= max;
const identifier = value => typeof value === 'string' &&
  /^[A-Za-z][A-Za-z0-9._-]{0,63}(?![\s\S])/.test(value);

export function admit(record) {
  if (!object(record) || required.some(key => !Object.hasOwn(record, key)) ||
      Object.keys(record).some(key => !allowed.has(key))) return false;
  const {contract, major, minor, producer, epoch, clock_domain, sequence,
    timestamp_ms, quality, status, unit, mandatory} = record;
  if (contract !== 'draft.oaif.observation/1' || major !== 1 || minor !== 0 ||
      ![producer, epoch, clock_domain].every(identifier) ||
      ![sequence, timestamp_ms].every(v => uint(v, Number.MAX_SAFE_INTEGER))) return false;
  const clockValid = quality === 'synchronized'
    ? uint(record.uncertainty_us, 0xffffffff)
    : quality === 'local' && !Object.hasOwn(record, 'uncertainty_us');
  if (!clockValid || unit !== '1' || !Array.isArray(mandatory) ||
      mandatory.length !== 0 || (Object.hasOwn(record, 'optional') && !object(record.optional))) return false;
  return status === 'available' ? uint(record.value_ppm, 1000000)
    : status === 'unavailable' && !Object.hasOwn(record, 'value_ppm');
}
