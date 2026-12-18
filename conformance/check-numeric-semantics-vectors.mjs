// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// numeric-semantics numerical and quantity semantics evaluator (Node ESM, review only).
//
// JavaScript implementation of the draft.oaif.d03-numeric-semantics/1
// vector protocol shared with conformance/numeric_semantics_vectors.py,
// tests/native/numeric_semantics_vectors.c and tests/native/numeric_semantics_vectors.cpp.
// Integer operations use BigInt so 32-bit saturation products are computed
// exactly; binary64 results are reported as the 16 lowercase hex digits of the
// big-endian IEEE 754 bits. The four evaluators were authored in one campaign
// and each vector carries ONE specification-derived expectation replicated under
// four keys, so agreement is a consistency check, not independent verification.
// No normative admission and no IEEE-754 conformance
// claim beyond what the executed vectors prove.
//
// Usage: node conformance/check-numeric-semantics-vectors.mjs [vector-file ...]
// With no argument the current revision of every family in CURRENT_VECTOR_FILES
// is evaluated. That is an explicit selection, not a test-vectors/d03-*.json
// glob: a family that published a semantic -v2 revision executes ONLY the -v2
// file, because its -v1 file is frozen byte-identical as immutable history
// (docs/codename-rename-map.md section 8 step 1). Exit status is 0 only when
// every vector agrees with its expected "node" outcome.
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {dirname, resolve} from 'node:path';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
// The executed numeric-semantics vector set: exactly ONE revision per family, in
// the same sorted order as conformance/numeric_semantics_vectors.py
// CURRENT_VECTOR_FILES. A family that published a semantic -v2 revision executes
// only its -v2 file; the frozen -v1 file stays in the tree as history and is
// never executed here. tests/test_numeric_vector_revision_freeze.py checks the
// two lists name the same files, because a drift between them would silently
// change which expectation the Node evaluator is judged against.
const CURRENT_VECTOR_FILES = [
  'test-vectors/d03-fixed-point-v1.json',
  'test-vectors/d03-integer-edge-v2.json',
  'test-vectors/d03-precision-boundary-v2.json',
  'test-vectors/d03-rounding-modes-v2.json',
  'test-vectors/d03-saturation-v2.json',
  'test-vectors/d03-unit-conversion-v2.json',
];
const INT32_MIN = -2147483648n;
const INT32_MAX = 2147483647n;
const EXACT_LIMIT = 9007199254740992n; // 2^53
const MODES = new Set(['half_away', 'half_even', 'floor', 'ceil']);
const BINARY64_OPS = new Set(['f64_exact', 'celsius_to_fahrenheit', 'km_to_miles']);

const isInt32 = (x) =>
  Number.isInteger(x) && BigInt(x) >= INT32_MIN && BigInt(x) <= INT32_MAX;

const floatView = new DataView(new ArrayBuffer(8));
const bitsOf = (x) => {
  floatView.setFloat64(0, x);
  return floatView.getBigUint64(0, false).toString(16).padStart(16, '0');
};

// Floor division with d > 0: returns [floorQuotient, remainder] with 0 <= r < d.
function floorDivMod(p, d) {
  let q = p / d; // BigInt division truncates toward zero
  const r = p % d;
  if (r !== 0n && r < 0n) q -= 1n;
  return [q, p - q * d];
}

function roundExact(p, d, mode) {
  const [q, r] = floorDivMod(p, d);
  if (mode === 'floor') return q;
  if (mode === 'ceil') return r === 0n ? q : q + 1n;
  const twice = 2n * r;
  if (twice < d) return q;
  if (twice > d) return q + 1n;
  if (mode === 'half_even') return q % 2n === 0n ? q : q + 1n;
  return p >= 0n ? q + 1n : q; // half_away
}

function fixedScale(value, numerator, denominator, mode) {
  if (![value, numerator, denominator].every(isInt32) ||
      denominator <= 0 || !MODES.has(mode)) {
    return ['INVALID', null];
  }
  const result = roundExact(BigInt(value) * BigInt(numerator), BigInt(denominator), mode);
  if (result < INT32_MIN || result > INT32_MAX) return ['OVERFLOW', null];
  return ['OK', result.toString()];
}

function q16Mul(value, numerator) {
  return fixedScale(value, numerator, 65536, 'half_away');
}

function saturate(total) {
  if (total < INT32_MIN) return ['SATURATED', INT32_MIN.toString()];
  if (total > INT32_MAX) return ['SATURATED', INT32_MAX.toString()];
  return ['OK', total.toString()];
}

function satAdd(a, b) {
  if (!isInt32(a) || !isInt32(b)) return ['INVALID', null];
  return saturate(BigInt(a) + BigInt(b));
}

function satMul(a, b) {
  if (!isInt32(a) || !isInt32(b)) return ['INVALID', null];
  return saturate(BigInt(a) * BigInt(b));
}

// JavaScript has no standard hexadecimal-float string parser, so parse the
// IEEE 754-2008 5.12.13 form used by the vectors: (-)0x<hexdigits>[.][pP]exp.
// All vector inputs are exactly representable, so the reconstructed value is
// exact (each power-of-two factor and the mantissa product round cleanly).
const HEX_FLOAT = /^(-?)0x([0-9a-fA-F]+)(?:\.([0-9a-fA-F]*))?[pP]([+-]?\d+)$/;
function parseHexFloat(text) {
  const m = HEX_FLOAT.exec(text);
  if (m === null) return NaN;
  const sign = m[1] === '-' ? -1 : 1;
  const frac = m[3] ?? '';
  const mantissa = Number.parseInt(m[2] + frac, 16);
  const exponent = Number.parseInt(m[4], 10) - 4 * frac.length;
  return sign * mantissa * Math.pow(2, exponent);
}

function f64Exact(n) {
  if (typeof n !== 'string' || !/^-?\d+$/.test(n)) return ['INVALID', null];
  const value = BigInt(n);
  const magnitude = value < 0n ? -value : value;
  if (magnitude <= EXACT_LIMIT) return ['OK', bitsOf(Number(value))];
  return ['NOT_EXACT', null];
}

const celsiusToFahrenheit = (x) => ['OK', bitsOf(x * 9.0 / 5.0 + 32.0)];
// The international mile is exactly 1.609344 km, so kilometres -> miles divides
// by that factor (multiplying by it converts miles -> kilometres).
const MILES_IN_KILOMETRES = 1.609344;
const kmToMiles = (x) => ['OK', bitsOf(x / MILES_IN_KILOMETRES)];

const OPERATIONS = {
  fixed_scale: fixedScale,
  q16_mul: q16Mul,
  sat_add: satAdd,
  sat_mul: satMul,
  f64_exact: f64Exact,
  celsius_to_fahrenheit: celsiusToFahrenheit,
  km_to_miles: kmToMiles,
};

function evaluate(vector) {
  const operation = OPERATIONS[vector.op];
  if (operation === undefined) throw new Error('unknown operation: ' + vector.op);
  const args = vector.args.map((arg) => {
    if (vector.op === 'celsius_to_fahrenheit' || vector.op === 'km_to_miles') {
      return parseHexFloat(arg);
    }
    return arg;
  });
  return operation(...args);
}

function outcomeLine(vector, status, value) {
  let rendered;
  if (value === null) rendered = 'null';
  else if (BINARY64_OPS.has(vector.op)) rendered = value;
  else rendered = String(value);
  return `${vector.id} ${status} ${rendered}`;
}

const paths = process.argv.slice(2).length > 0
  ? process.argv.slice(2)
  : CURRENT_VECTOR_FILES.map((name) => resolve(ROOT, name));

const mismatches = [];
let count = 0;
for (const path of paths) {
  const data = JSON.parse(readFileSync(path, 'utf8'));
  if (data.status !== 'REVIEW_ONLY') throw new Error(path + ': fixture must be REVIEW_ONLY');
  for (const vector of data.vectors) {
    const [status, value] = evaluate(vector);
    const line = outcomeLine(vector, status, value);
    console.log(line);
    const expected = vector.expected.node;
    const expectedLine = outcomeLine(vector, expected.status, expected.value);
    if (line !== expectedLine) mismatches.push([vector.id, expectedLine, line]);
    count += 1;
  }
}
console.log(`# numeric-semantics JavaScript vectors evaluated: ${count}`);
if (mismatches.length > 0) {
  for (const [id, expected, actual] of mismatches) {
    console.log(`# MISMATCH node ${id}: expected ${expected} got ${actual}`);
  }
  process.exitCode = 1;
} else {
  console.log(`# numeric-semantics JavaScript vectors verified: ${count}`);
}