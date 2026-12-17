// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Numerical bit pattern, not a byte-order or native-float binding.
export function convert(bits) {
  if (!Number.isInteger(bits) || bits < 0 || bits > 0xffffffff) return ['INVALID', null];
  const sign = bits >= 0x80000000 ? -1 : 1;
  const exponent = (bits >>> 23) & 255;
  if (exponent === 255) return ['INVALID', null];
  const fraction = bits & 0x7fffff;
  const significand = BigInt(exponent === 0 ? fraction : fraction + 0x800000);
  const power = BigInt(exponent === 0 ? -149 : exponent - 150);
  let rounded;
  if (power >= 0n) rounded = significand << power;
  else {
    const divisor = 1n << -power;
    const q = significand / divisor;
    rounded = q + (significand % divisor >= divisor / 2n ? 1n : 0n);
  }
  const value = BigInt(sign) * rounded;
  return value < -2147483648n || value > 2147483647n
    ? ['OVERFLOW', null] : ['OK', Number(value)];
}
