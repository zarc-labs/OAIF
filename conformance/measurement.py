"""Portable resource and diagnostic metadata review checks."""
import re
from conformance.observation import identifier, integer
from conformance.stateful import MAX

MEASUREMENT = "draft.oaif.resource-measurement/1"
DIAGNOSTIC = "draft.oaif.diagnostic-correlation/1"
UNITS = {"memory-peak":"B","storage-read":"B","storage-write":"B",
         "cpu-time":"ns","energy":"uJ","network-received":"B","network-sent":"B"}
FIELDS = {"contract","revision","measurement","scope","origin","quantity","unit",
          "clock_domain","epoch","interval_start","interval_end","status"}
REASONS = {"unsupported","not-observed","invalid-source","out-of-range"}
DIAG_FIELDS = {"contract","revision","correlation","producer","epoch","clock_domain",
               "timestamp_ms","quality","build_sha256","configuration_sha256"}
DIGEST = re.compile(r"[0-9a-f]{64}")


def admit_measurement(record):
    if not isinstance(record,dict) or not FIELDS <= record.keys() <= FIELDS | {"value","reason"}:
        return False
    if (record["contract"] != MEASUREMENT or record["revision"] != "1.0.0"
            or not all(identifier(record[k]) for k in ("measurement","clock_domain","epoch"))
            or record["scope"] not in ("host-process","host-domain","target","supplied-samples")
            or record["origin"] not in ("observed","supplied")
            or (record["scope"]=="supplied-samples" and record["origin"]!="supplied")
            or not isinstance(record["quantity"],str) or record["quantity"] not in UNITS
            or record["unit"] != UNITS[record["quantity"]]
            or not all(integer(record[k],MAX) for k in ("interval_start","interval_end"))
            or record["interval_start"] > record["interval_end"]):
        return False
    if record["status"]=="available":
        return "reason" not in record and integer(record.get("value"),MAX)
    return (record["status"]=="unavailable" and "value" not in record
            and isinstance(record.get("reason"),str) and record["reason"] in REASONS)


def counter_delta(before,after):
    if not admit_measurement(before) or not admit_measurement(after):
        return "INVALID",None
    keys = ("measurement","scope","origin","quantity","unit","clock_domain","epoch")
    if any(before[k]!=after[k] for k in keys) or before["quantity"]=="memory-peak":
        return "INCOMPATIBLE",None
    if before["status"]!="available" or after["status"]!="available":
        return "UNAVAILABLE",None
    if before["interval_end"]>after["interval_start"] or before["value"]>after["value"]:
        return "REGRESSION",None
    return "OK",int(after["value"])-int(before["value"])


def admit_diagnostic(record):
    return (isinstance(record,dict) and set(record)==DIAG_FIELDS
            and record["contract"]==DIAGNOSTIC and record["revision"]=="1.0.0"
            and all(identifier(record[k]) for k in ("correlation","producer","epoch","clock_domain"))
            and integer(record["timestamp_ms"],MAX)
            and record["quality"] in ("valid","degraded","unknown","unavailable")
            and all(isinstance(record[k],str) and DIGEST.fullmatch(record[k]) is not None
                    for k in ("build_sha256","configuration_sha256")))


def correlate(allocation, records):
    if (not isinstance(allocation,dict) or not allocation or not isinstance(records,list)
            or len(allocation)>256 or len(records)>4096):
        return "INVALID",None
    for group, producers in allocation.items():
        if (not identifier(group) or not isinstance(producers,list) or not producers
                or len(producers)>64 or not all(identifier(x) for x in producers)
                or len(set(producers))!=len(producers)):
            return "INVALID",None
    groups = {key:set() for key in allocation}
    for record in records:
        if not admit_diagnostic(record):
            return "INVALID",None
        key, producer = record["correlation"],record["producer"]
        if key not in groups or producer not in allocation[key] or producer in groups[key]:
            return "INCOMPATIBLE",None
        groups[key].add(producer)
    result = []
    for group in sorted(groups):
        missing = sorted(set(allocation[group])-groups[group])
        result.append({"correlation":group,"received":sorted(groups[group]),"missing":missing,
                       "completeness":"INCOMPLETE" if missing else "COMPLETE"})
    return "OK",result
