"""Contract-free structural intake of the spec-named review artifact classes.

`specification/review-values.md` names two record dialects besides the contract
itself: the `oaif.value/3.0.0` review value document and the contract-pinned
`oaif.review-payload/3.0.0` offline envelope. `oaif/value.py` and `oaif/payload.py`
already apply both schemas while resolving a contract; these entry points check a
record on its own, for tools that hold a document but not its contract.

They resolve no type reference, apply no range rule, retrieve nothing, and never
express runtime authentication, command authority, delivery, timing or approval. What
they do preserve is the artifact half of the obligation: the exact identity digest of
the record, the canonical UTF-8 JSON media type of its class, and the 1 MiB canonical
byte bound, reported on every accepted record so a consumer can re-identify the bytes
it was handed without re-deriving them.
"""
from __future__ import annotations
from typing import Any

from .contract import (MAX_BYTES, canonical, check_tree, digest, fail,
                       structural)
from . import __version__
from .payload import pin

REVIEW_VALUE_FORMAT = f"oaif.value/{__version__}"
REVIEW_PAYLOAD_FORMAT = f"oaif.review-payload/{__version__}"
# Names the structural schemas these entry points apply. The schema argument at each
# structural() call site below is written as a string literal on purpose: tests/
# test_artifact_classes.py discovers wiring with a regex over that literal and does not
# follow a module constant, so a constant-valued call site would read as unapplied.
# test_ac_structural_call_sites_use_schema_name_literals keeps these bindings and the
# literals from drifting apart.
REVIEW_VALUE_SCHEMA = "value.schema.json"
REVIEW_PAYLOAD_SCHEMA = "review-payload.schema.json"
# Both review artifact classes are canonical UTF-8 JSON documents, so their media type is
# a property of the class and not of a caller's file name.
REVIEW_MEDIA_TYPE = "application/json"


def validate_review_value(document: dict[str, Any]) -> dict[str, Any]:
    """Structure of an oaif.value/3.0.0 document; not a value or type check."""
    check_tree(document)
    structural(document, "value.schema.json")
    encoded = canonical(document)
    if len(encoded) > MAX_BYTES:
        fail("value", "review value document exceeds 1 MiB")
    return {"status": "VALID_REVIEW_VALUE_STRUCTURE",
            "format": document["format"],
            "media_type": REVIEW_MEDIA_TYPE,
            "selects": "member" if "member" in document else "type",
            "sha256": digest(document),
            "canonical_bytes": len(encoded),
            "byte_bound": MAX_BYTES,
            "type_resolution": "NOT_ASSESSED",
            "value_semantics": "NOT_ASSESSED",
            "runtime_conformance": "NOT_ASSESSED"}


def validate_review_payload(envelope: dict[str, Any],
                            contract: dict[str, Any] | None = None) -> dict[str, Any]:
    """Structure of the offline review envelope and its canonical size bound.

    When a candidate contract document is supplied its exact identity pin is
    compared and a mismatch is refused; validating that contract is the semantic
    checker's job, not this one's. The pinned identity is carried out of intake in
    full — id, version and digest — so a preserved artifact can still be named, and
    the media type and canonical byte bound of the class are reported with it.
    """
    check_tree(envelope)
    structural(envelope, "review-payload.schema.json")
    if contract is not None and (not isinstance(contract, dict)
                                 or not {"id", "version"} <= contract.keys()):
        fail("contract", "supply the candidate contract document the envelope pins")
    document = envelope["document"]
    value = validate_review_value(document)
    encoded = canonical(envelope)
    if len(encoded) > MAX_BYTES:
        fail("payload", "review envelope exceeds 1 MiB")
    if contract is not None and envelope["contract"] != pin(contract):
        fail("payload", "contract pin mismatch")
    return {"status": "VALID_REVIEW_ENVELOPE_STRUCTURE",
            "format": envelope["format"],
            "media_type": REVIEW_MEDIA_TYPE,
            "contract_pin": "CHECKED" if contract is not None else "NOT_SUPPLIED",
            "contract_id": envelope["contract"]["id"],
            "contract_version": envelope["contract"]["version"],
            "contract_sha256": envelope["contract"]["sha256"],
            "envelope_sha256": digest(envelope),
            "document_sha256": value["sha256"],
            "selects": value["selects"],
            "canonical_bytes": len(encoded),
            "byte_bound": MAX_BYTES,
            "type_resolution": "NOT_ASSESSED",
            "value_semantics": "NOT_ASSESSED",
            "delivery_semantics": "NOT_EXPRESSED",
            "approval": "NOT_ASSESSED"}
