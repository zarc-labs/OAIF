"""Review-only observation validator; no product dependencies."""
import math
import re

CONTRACT = "draft.oaif.observation/1"
REQUIRED = {
    "contract", "major", "minor", "producer", "epoch", "sequence",
    "clock_domain", "timestamp_ms", "quality", "status", "unit", "mandatory",
}
OPTIONAL = {"uncertainty_us", "value_ppm", "optional"}


def integer(value, maximum):
    if type(value) is int:
        return 0 <= value <= maximum
    return (type(value) is float and math.isfinite(value)
            and value.is_integer() and 0 <= value <= maximum)


def identifier(value):
    return isinstance(value, str) and re.fullmatch(
        r"[A-Za-z][A-Za-z0-9._-]{0,63}", value
    ) is not None


def admit(record):
    """Return admission of a parsed record without modifying it."""
    if not isinstance(record, dict):
        return False
    if not REQUIRED <= record.keys() <= REQUIRED | OPTIONAL:
        return False
    if (record["contract"] != CONTRACT
            or not integer(record["major"], 1) or record["major"] != 1
            or not integer(record["minor"], 0)):
        return False
    if not all(identifier(record[key]) for key in ("producer", "epoch", "clock_domain")):
        return False
    if not all(integer(record[key], 2**53 - 1) for key in ("sequence", "timestamp_ms")):
        return False
    if record["quality"] == "synchronized":
        if not integer(record.get("uncertainty_us"), 2**32 - 1):
            return False
    elif record["quality"] != "local" or "uncertainty_us" in record:
        return False
    if record["unit"] != "1" or record["mandatory"] != []:
        return False
    if "optional" in record and not isinstance(record["optional"], dict):
        return False
    if record["status"] == "available":
        return integer(record.get("value_ppm"), 1_000_000)
    return record["status"] == "unavailable" and "value_ppm" not in record
