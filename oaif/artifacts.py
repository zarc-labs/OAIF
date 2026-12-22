"""Contract-free structural intake of the spec-named review artifact classes.

`specification/review-values.md` names two record dialects besides the contract
itself: the `oaif.value/4.0.0` review value document and the contract-pinned
`oaif.review-payload/4.0.0` offline envelope. `oaif/value.py` and `oaif/payload.py`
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
from . import GRAMMAR_IDENTITY
from .payload import pin

REVIEW_VALUE_FORMAT = f"oaif.value/{GRAMMAR_IDENTITY}"
REVIEW_PAYLOAD_FORMAT = f"oaif.review-payload/{GRAMMAR_IDENTITY}"
# Names the structural schemas these entry points apply, and the single authority for them:
# each structural() call site below reads these bindings instead of restating a path, so the
# module and its tests agree on one spelling of each schema. The gate
# test_ac_structural_call_sites_use_schema_name_literals holds each call site to this table by
# reading the schema name an entry point hands the validator at runtime, so a call site that is
# absent, delegated away or pointed at another file fails it rather than passing a search over
# this module's source text.
REVIEW_VALUE_SCHEMA = "value.schema.json"
REVIEW_PAYLOAD_SCHEMA = "review-payload.schema.json"
# Both review artifact classes are canonical UTF-8 JSON documents, so their media type is
# a property of the class and not of a caller's file name.
REVIEW_MEDIA_TYPE = "application/json"


def validate_review_value(document: dict[str, Any]) -> dict[str, Any]:
    """Structure of an oaif.value/4.0.0 document; not a value or type check."""
    check_tree(document)
    structural(document, REVIEW_VALUE_SCHEMA)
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
    structural(envelope, REVIEW_PAYLOAD_SCHEMA)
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
