"""Review-only projection between the two existing observation profiles."""
from conformance import envelope, observation

CONTEXT_FIELDS = (*envelope.IDENTITIES, "unit")


def project(record, context):
    """Project in one declared lane; never narrow uncertainty or alias clock states."""
    if not envelope.admit(record):
        return {"status": "INVALID_SOURCE"}
    if (not isinstance(context, dict) or set(context) != set(CONTEXT_FIELDS)
            or not all(observation.identifier(context[k]) for k in envelope.IDENTITIES)
            or context["unit"] != "1"):
        return {"status": "INVALID_CONTEXT"}
    if any(record[k] != context[k] for k in CONTEXT_FIELDS):
        return {"status": "CONTEXT_MISMATCH"}
    if "correlation" in record:
        return {"status": "UNREPRESENTABLE_CORRELATION"}
    clock = record["clock"]
    if clock["quality"] not in ("synchronized", "local"):
        return {"status": "UNREPRESENTABLE_CLOCK"}
    if clock["quality"] == "synchronized" and clock["uncertainty_us"] > 2**32 - 1:
        return {"status": "UNREPRESENTABLE_UNCERTAINTY"}
    projected = {
        "contract": observation.CONTRACT, "major": 1, "minor": 0,
        "producer": record["producer"], "epoch": record["epoch"],
        "clock_domain": record["clock_domain"], "sequence": int(record["sequence"]),
        "timestamp_ms": int(clock["timestamp_ms"]), "quality": clock["quality"],
        "status": record["status"], "unit": record["unit"], "mandatory": [],
    }
    if clock["quality"] == "synchronized":
        projected["uncertainty_us"] = int(clock["uncertainty_us"])
    if record["status"] == "available":
        projected["value_ppm"] = int(record["value_ppm"])
    if not observation.admit(projected):
        raise AssertionError("projection violates target profile")
    return {"status": "REVIEW_PROJECTED", "record": projected, "context": dict(context)}
