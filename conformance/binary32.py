"""Review-only conversion of numerical binary32 bit patterns."""
def convert(bits):
    if type(bits) is not int or not 0 <= bits < 2**32:
        return "INVALID", None
    sign = -1 if bits >> 31 else 1
    exponent = (bits >> 23) & 255
    fraction = bits & ((1 << 23) - 1)
    if exponent == 255:
        return "INVALID", None
    significand = fraction if exponent == 0 else fraction + (1 << 23)
    power = -149 if exponent == 0 else exponent - 150
    if power >= 0:
        rounded = significand << power
    else:
        denominator = 1 << -power
        rounded = (2 * significand + denominator) // (2 * denominator)
    result = sign * rounded
    if not -(2**31) <= result < 2**31:
        return "OVERFLOW", None
    return "OK", result
