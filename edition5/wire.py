"""Portable observation value bindings. No transport or deployment."""
from io import BytesIO
import json

from composition import digest
from model import decode, require, shape
from observations import accept

TARGETS = ("RFC-8259", "RFC-8949", "MSGPACK", "AVRO", "CLOUDEVENTS")
AVRO = {"type": "record", "name": "Observation", "namespace": "oaif.experimental",
        "fields": [{"name": key, "type": "string"} for key in ("module", "member", "value")]}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def encode(target, module, member, value, event_id=None):
    row = dict(module=module, member=member, value=value)
    if target == "RFC-8259":
        return canonical(row).encode()
    if target == "RFC-8949":
        import cbor2
        return cbor2.dumps(row, canonical=True)
    if target == "MSGPACK":
        import msgpack
        return msgpack.packb(row, use_bin_type=True)
    if target == "AVRO":
        from fastavro import schemaless_writer
        buf = BytesIO()
        schemaless_writer(buf, AVRO, dict(row, value=canonical(value)))
        return buf.getvalue()
    require(target == "CLOUDEVENTS" and type(event_id) is str and event_id, "E_EVENT_ID")
    return canonical(dict(specversion="1.0", id=event_id, source="/oaif/" + module,
                          type="org.oaif.observation", subject=member,
                          datacontenttype="application/json", data=row)).encode()


def unpack(target, raw):
    if target == "RFC-8259":
        row = decode(raw.decode("utf-8"))
    elif target == "RFC-8949":
        import cbor2
        row = cbor2.loads(raw)
    elif target == "MSGPACK":
        import msgpack
        row = msgpack.unpackb(raw, raw=False)
    elif target == "AVRO":
        from fastavro import schemaless_reader
        row = schemaless_reader(BytesIO(raw), AVRO)
        row["value"] = decode(row["value"])
    else:
        require(target == "CLOUDEVENTS", "E_TARGET")
        event = decode(raw.decode("utf-8"))
        shape(event, "specversion id source type subject datacontenttype data")
        row = event["data"]
    shape(row, "module member value")
    require(type(row["module"]) is type(row["member"]) is str, "E_ADDRESS")
    event_id = event["id"] if target == "CLOUDEVENTS" else None
    require(encode(target, **row, event_id=event_id) == raw, "E_WIRE_CANONICAL")
    return row


def receive(bundle, target, raw, module, member):
    row = unpack(target, raw)
    require(row["module"] == module and row["member"] == member, "E_ADDRESS")
    require(module in bundle["modules"], "E_MODULE")
    return accept(bundle["modules"][module]["observations"], member, row["value"])


def campaign(bundle, cases):
    from cloudevents.http import from_http
    counts = {key: {"accepted": 0, "rejected": 0} for key in TARGETS}
    seen = set()
    for case in cases:
        key = case["contract"] + "@" + case["revision"]
        name, value = case["interaction"], case["value"]
        profile = bundle["modules"][key]["observations"]
        require(profile["source_sha256"] == case["declaration_sha256"], "E_SOURCE_DIGEST")
        member = profile["members"][name]
        require(member["payload"] == case["type"], "E_CASE_TYPE")
        identity = key, name, case["expected"]
        require(identity not in seen, "E_DUPLICATE_CASE")
        seen.add(identity)
        for target in TARGETS:
            raw = encode(target, key, name, value, event_id=digest(identity))
            if target == "CLOUDEVENTS":
                parsed = from_http({"content-type": "application/cloudevents+json"}, raw)
                require(parsed.data == unpack(target, raw), "E_CLOUD_EVENT")
            require(canonical(unpack(target, raw)["value"]) == canonical(value), "E_LOSS")
            try:
                restored = receive(bundle, target, raw, key, name)
            except ValueError:
                require(case["expected"] == "reject", "E_FALSE_REJECTION " + name)
                counts[target]["rejected"] += 1
            else:
                require(case["expected"] == "accept" and restored == value, "E_FALSE_ACCEPT " + name)
                counts[target]["accepted"] += 1
    expected = {(key, name, verdict) for key, module in bundle["modules"].items()
                for name in module["observations"]["members"] for verdict in ("accept", "reject")}
    require(seen == expected and seen, "E_CASE_COVERAGE")
    return counts


if __name__ == "__main__":
    from pathlib import Path
    import sys
    from model import validate
    bundle = decode(Path(sys.argv[1]).read_text(encoding="utf-8"))
    validate(bundle)
    cases = Path(sys.argv[2]).read_text(encoding="utf-8").split("\n")
    counts = campaign(bundle, (decode(line) for line in cases if line))
    print(json.dumps(dict(source=digest(bundle), results=counts, qualified=False,
                          direction="round-trip", fidelity="RESTRICTED",
                          scope="OAIF observation envelopes only", avro_schema=AVRO), indent=2))
