"""Review-only mathematical scaling functions."""
MINIMUM = -(2**31)
MAXIMUM = 2**31 - 1


def scale(value, numerator, denominator):
    if any(type(x) is not int or not MINIMUM <= x <= MAXIMUM
           for x in (value, numerator, denominator)) or denominator <= 0:
        return "INVALID", None
    product = value * numerator
    rounded = (2 * abs(product) + denominator) // (2 * denominator)
    result = -rounded if product < 0 else rounded
    if not MINIMUM <= result <= MAXIMUM:
        return "OVERFLOW", None
    return "OK", result


def q16(value, numerator):
    return scale(value, numerator, 65536)
