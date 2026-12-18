"""Portable offline review-value envelope, unrelated to runtime transport."""
from .contract import MAX_BYTES, canonical, digest, fail, scan_json_depth, validate
from .value import validate_value
from .wire import parse_json


def pin(contract):
    return {"id": contract["id"], "version": contract["version"], "sha256": digest(contract)}


def pack(contract, document):
    validate_value(contract, document)
    result = canonical({"format": "oaif.review-payload/2.0.0", "contract": pin(contract), "document": document})
    if len(result) > MAX_BYTES:
        fail("payload", "review envelope exceeds 1 MiB")
    return result


def unpack(contract, payload):
    validate(contract)
    if not isinstance(payload, bytes) or not 1 <= len(payload) <= MAX_BYTES:
        fail("payload", "expected bounded review envelope bytes")
    try:
        scan_json_depth(payload.decode("utf-8", errors="strict"))
    except UnicodeError:
        fail("payload", "invalid UTF-8")
    envelope = parse_json(payload)
    if not isinstance(envelope, dict) or set(envelope) != {"format", "contract", "document"} or envelope["format"] != "oaif.review-payload/2.0.0":
        fail("payload", "unexpected envelope shape")
    if envelope["contract"] != pin(contract) or not isinstance(envelope["document"], dict):
        fail("payload", "contract pin mismatch or invalid value shape")
    if pack(contract, envelope["document"]) != payload:
        fail("payload", "noncanonical envelope")
    return envelope["document"]
