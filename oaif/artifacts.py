"""Structural intake of the two spec-named review artifacts.

`specification/review-values.md` names exactly two format dialects besides the
contract itself: the `oaif.value/2.0.0` review value document and the
contract-pinned `oaif.review-payload/2.0.0` offline envelope. These checks
verify document structure and the canonical-size bound only. They resolve no
type reference, apply no range rule, retrieve nothing, and never express
runtime authentication, command authority, delivery or timing.
"""
from __future__ import annotations
from typing import Any

from .contract import (MAX_BYTES, canonical, check_tree, digest, fail,
                       structural)
from .payload import pin

REVIEW_VALUE_FORMAT = "oaif.value/2.0.0"
REVIEW_PAYLOAD_FORMAT = "oaif.review-payload/2.0.0"
REVIEW_VALUE_SCHEMA = "review-value.schema.json"
REVIEW_PAYLOAD_SCHEMA = "review-payload.schema.json"


def validate_review_value(document: dict[str, Any]) -> dict[str, Any]:
    """Structure of an oaif.value/2.0.0 document; not a value check."""
    check_tree(document)
    structural(document, REVIEW_VALUE_SCHEMA)
    return {"status": "VALID_REVIEW_VALUE_STRUCTURE",
            "format": document["format"],
            "selects": "member" if "member" in document else "type",
            "sha256": digest(document),
            "type_resolution": "NOT_ASSESSED",
            "value_semantics": "NOT_ASSESSED",
            "runtime_conformance": "NOT_ASSESSED"}


def validate_review_payload(envelope: dict[str, Any],
                            contract: dict[str, Any] | None = None) -> dict[str, Any]:
    """Structure of the offline review envelope and its canonical size bound.

    When a candidate contract document is supplied, its exact identity pin is
    compared and a mismatch is refused; the contract itself is validated by the
    semantic checker, not here.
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
            "contract_pin": "CHECKED" if contract is not None else "NOT_SUPPLIED",
            "envelope_sha256": digest(envelope),
            "document_sha256": value["sha256"],
            "selects": value["selects"],
            "canonical_bytes": len(encoded),
            "type_resolution": "NOT_ASSESSED",
            "value_semantics": "NOT_ASSESSED",
            "delivery_semantics": "NOT_EXPRESSED",
            "approval": "NOT_ASSESSED"}
