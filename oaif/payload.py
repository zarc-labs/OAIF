"""Portable offline review-value envelope, unrelated to runtime transport."""
from typing import Any
from . import GRAMMAR_IDENTITY
from .contract import MAX_BYTES, canonical, digest, fail, scan_json_depth, structural, validate
from .value import validate_value
from .wire import parse_json

# The three fields a contract pin carries; nothing else can be part of identity.
PIN_FIELDS = ("id", "version", "sha256")


def pin(contract: dict[str, Any]) -> dict[str, Any]:
    return {key: (digest(contract) if key == "sha256" else contract[key]) for key in PIN_FIELDS}


def resolve(declared: object, document: dict[str, Any]) -> dict[str, Any]:
    """Return the contract a declared pin names, refusing bytes that disagree with it.

    specification/assurance.md:17 states that "A hash binds bytes, not identity", so a
    pin quoted from a report is never evidence on its own: the checker validates the
    document, re-derives its canonical digest and refuses the pair unless both the
    identity fields and the digest agree. This proves agreement between bytes and a
    pin, nothing more; it does not approve, assess or qualify the contract.
    """
    if not isinstance(declared, dict) or set(declared) != set(PIN_FIELDS):
        fail("payload", "contract pin must carry exactly id, version and sha256")
    observed = validate(document)
    if declared != pin(observed):
        fail("payload", "contract pin does not match the contract bytes it cites")
    return observed


def pack(contract: dict[str, Any], document: dict[str, Any]) -> bytes:
    validate_value(contract, document)
    envelope = {"format": f"oaif.review-payload/{GRAMMAR_IDENTITY}", "contract": pin(contract), "document": document}
    structural(envelope, "review-payload.schema.json")
    result = canonical(envelope)
    if len(result) > MAX_BYTES:
        fail("payload", "review envelope exceeds 1 MiB")
    return result


def unpack(contract: dict[str, Any], payload: bytes) -> dict[str, Any]:
    validate(contract)
    if not isinstance(payload, bytes) or not 1 <= len(payload) <= MAX_BYTES:
        fail("payload", "expected bounded review envelope bytes")
    try:
        scan_json_depth(payload.decode("utf-8", errors="strict"))
    except UnicodeError:
        fail("payload", "invalid UTF-8")
    envelope = parse_json(payload,"payload")
    structural(envelope, "review-payload.schema.json")
    if envelope["contract"] != pin(contract) or not isinstance(envelope["document"], dict):
        fail("payload", "contract pin mismatch or invalid value shape")
    if pack(contract, envelope["document"]) != payload:
        fail("payload", "noncanonical envelope")
    return envelope["document"]
