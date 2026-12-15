"""Review-only typed envelope, clock mapping and explicit stream context."""
from dataclasses import dataclass, replace
from conformance.observation import identifier, integer
from conformance.stateful import MAX

CONTRACT = "draft.oaif.observation-envelope/1"
IDENTITIES = ("producer", "stream", "quantity", "build", "configuration", "epoch", "clock_domain")
REQUIRED = set(IDENTITIES) | {"contract", "revision", "sequence", "clock", "status", "unit"}
OPTIONAL = {"correlation", "value_ppm"}


def valid_clock(clock):
    if not isinstance(clock, dict):
        return False
    quality = clock.get("quality")
    if quality == "lost":
        return set(clock) == {"quality"}
    if quality == "local":
        return set(clock) == {"quality", "timestamp_ms"} and integer(clock["timestamp_ms"], MAX)
    return (quality in ("synchronized", "holdover")
            and set(clock) == {"quality", "timestamp_ms", "uncertainty_us"}
            and integer(clock["timestamp_ms"], MAX) and integer(clock["uncertainty_us"], MAX))


def map_projection(projection):
    if not isinstance(projection, (list, tuple)) or len(projection) != 3:
        return None
    quality, timestamp, uncertainty = projection
    if quality == "LOST" and timestamp is None and uncertainty is None:
        return {"quality": "lost"}
    if quality not in ("SYNCHRONIZED", "HOLDOVER"):
        return None
    clock = {"quality": quality.lower(), "timestamp_ms": timestamp, "uncertainty_us": uncertainty}
    return clock if valid_clock(clock) else None


def admit(record):
    if not isinstance(record, dict) or not REQUIRED <= record.keys() <= REQUIRED | OPTIONAL:
        return False
    if (record["contract"] != CONTRACT or record["revision"] != "1.0.0"
            or not all(identifier(record[k]) for k in IDENTITIES)
            or not integer(record["sequence"], MAX) or record["unit"] != "1"
            or not valid_clock(record["clock"])):
        return False
    if "correlation" in record and not identifier(record["correlation"]):
        return False
    if record["status"] == "available":
        return record["clock"]["quality"] != "lost" and integer(record.get("value_ppm"), 1000000)
    return record["status"] == "unavailable" and "value_ppm" not in record


def freshness(record, domain, epoch, now, max_age):
    if not admit(record) or not integer(now, MAX) or not integer(max_age, MAX):
        return "INVALID"
    if (record["clock_domain"], record["epoch"]) != (domain, epoch):
        return "INCOMPATIBLE"
    clock = record["clock"]
    if clock["quality"] == "lost":
        return "UNAVAILABLE"
    age = now - clock["timestamp_ms"]
    return "FUTURE" if age < 0 else "STALE" if age > max_age else "OK"


@dataclass(frozen=True)
class Stream:
    identity: tuple
    retired: frozenset = frozenset()
    sequence: int | None = None
    timestamp: int | None = None


def register(registry, record):
    if not admit(record):
        return registry, "INVALID"
    key = (record["producer"], record["stream"])
    if key in registry:
        return registry, "REFUSED"
    return {**registry, key: Stream(tuple(record[k] for k in IDENTITIES) + (record["unit"],))}, "OK"


def replace_epoch(registry, record):
    if not admit(record):
        return registry, "INVALID"
    key = (record["producer"], record["stream"])
    old = registry.get(key)
    epoch_index = IDENTITIES.index("epoch")
    if old is None or record["epoch"] in old.retired | {old.identity[epoch_index]}:
        return registry, "REFUSED"
    new = Stream(tuple(record[k] for k in IDENTITIES) + (record["unit"],),
                 old.retired | {old.identity[epoch_index]})
    return {**registry, key: new}, "OK"


def consume(registry, record):
    if not admit(record):
        return registry, "INVALID"
    key = (record["producer"], record["stream"])
    state = registry.get(key)
    if state is None or state.identity != tuple(record[k] for k in IDENTITIES) + (record["unit"],):
        return registry, "INCOMPATIBLE"
    seq = int(record["sequence"])
    stamp = record["clock"].get("timestamp_ms")
    if ((state.sequence is not None and seq <= state.sequence)
            or (stamp is not None and state.timestamp is not None and stamp < state.timestamp)):
        return registry, "OUT_OF_ORDER"
    new = replace(state, sequence=seq, timestamp=state.timestamp if stamp is None else int(stamp))
    return {**registry, key: new}, "OK"
