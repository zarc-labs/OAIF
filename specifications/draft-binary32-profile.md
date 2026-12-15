# Draft binary32 to signed integer conversion

REVIEW PROPOSAL only. Provisional contract draft.oaif.binary32-conversion/1,
revision 1.0.0; rights and independent semantic review pending.

Input is an unsigned 32-bit numerical bit pattern, not serialized bytes.
Bit 31 is sign, bits 30–23 exponent E, bits 22–0 fraction F.
For E=255 return INVALID. For E=0 the exact magnitude is F × 2^-149;
otherwise it is (2^23+F) × 2^(E-150). Round the magnitude to the nearest
integer with halfway cases rounded up, then apply the sign. Signed zero
maps to integer zero. If the rounded result is outside signed 32-bit
range return OVERFLOW; otherwise return OK and the integer. Invalid
input or overflow has no value and must not change a binding destination.
Host floating-point modes and native byte layout have no bearing.
Native float adapters and wire encodings are outside this profile.

This proposal follows the semantic direction identified by the existing
numeric source review; no product code or product ABI is incorporated.
Shared vectors exercise two separately coded review examples; neither is
independent organizational conformance evidence.
