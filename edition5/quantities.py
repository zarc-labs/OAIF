"""Exact affine unit transformations for the experimental units@1 vocabulary."""
from fractions import Fraction

# Physical kind, scale and offset into the base unit.
UNITS = {
    "K": ("temperature", 1, 0),
    "Cel": ("temperature", 1, Fraction(27315, 100)),
    "m/s": ("speed", 1, 0),
    "km/h": ("speed", Fraction(5, 18), 0),
    "Pa": ("pressure", 1, 0), "kPa": ("pressure", 1000, 0),
    "V": ("voltage", 1, 0), "mV": ("voltage", Fraction(1, 1000), 0),
    "A": ("current", 1, 0), "mA": ("current", Fraction(1, 1000), 0),
    "1": ("dimensionless", 1, 0),
}


def kind(spec):
    unit = spec["unit"]
    if type(unit) is not str or unit not in UNITS:
        raise ValueError("E_UNIT")
    default = UNITS[unit][0]
    value = spec.get("kind", default)
    if value != default and not (default == "temperature" and value == "temperature_interval"):
        raise ValueError("E_KIND_UNIT")
    return value


def decimal(x):
    for places in range(65):
        if x.denominator == 1:
            raw = str(abs(x.numerator)).zfill(places + 1)
            if places:
                raw = raw[:-places] + "." + raw[-places:]
            return ("-" if x < 0 else "") + raw
        x *= 10
    raise ValueError("E_INEXACT")


def transform(bundle, source, target, text):
    from model import validate, number, require
    validate(bundle)

    def lookup(ref):
        require(type(ref) is str and ref.count("/") == 1, "E_TYPE")
        module, name = ref.split("/")
        types = bundle["modules"].get(module, {}).get("types", {})
        require(name in types, "E_TYPE")
        return types[name]

    def check(spec, n):
        low, high, step = (number(spec[f]) for f in ("min", "max", "step"))
        require(low <= n <= high and (n-low) % step == 0, "E_VALUE")

    a, b = lookup(source), lookup(target)
    require(kind(a) == kind(b), "E_DIMENSION")
    _, scale, offset = UNITS[a["unit"]]
    _, divisor, origin = UNITS[b["unit"]]
    if kind(a) == "temperature_interval":
        offset = origin = 0
    x = number(text)
    check(a, x)
    result = (x * scale + offset - origin) / divisor
    check(b, result)
    encoded = decimal(result)
    require(number(encoded) == result, "E_INEXACT")
    return encoded
