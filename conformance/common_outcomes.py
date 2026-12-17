# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only Python outcome mapping consumer. No operational authority."""
import re
from copy import deepcopy

_MISSING = object()


def _token(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9._-]{0,79}", value) is not None


def _local(value):
    return type(value) is bool or _token(value)


def _require(condition):
    if not condition:
        raise ValueError("invalid outcome review input")


class Outcomes:
    """Consume the fixed, reviewed catalogue. Validate before copying."""

    def __init__(self, model):
        _require(isinstance(model, dict) and set(model) == {"format", "status", "normative_admission", "sources", "operations"}
                 and model["format"] == "oaif.common-outcomes-review/1" and model["status"] == "REVIEW_ONLY"
                 and model["normative_admission"] is False)
        sources, operations = model["sources"], model["operations"]
        _require(isinstance(sources, dict) and 0 < len(sources) <= 32 and isinstance(operations, list)
                 and 0 < len(operations) <= 64)
        for key, source in sources.items():
            _require(_token(key) and isinstance(source, dict) and set(source) == {"path", "commit", "blob"}
                     and isinstance(source["path"], str)
                     and re.fullmatch(r"conformance/[A-Za-z0-9_]+\.(?:py|mjs)", source["path"]) is not None
                     and all(isinstance(source[x], str) and re.fullmatch(r"[0-9a-f]{40}", source[x]) for x in ("commit", "blob")))
        self._ops = {}
        enums = {
            "decision": {"accepted", "refused", "indeterminate"},
            "result": {"required", "forbidden"},
            "effect": {"unchanged", "may-change"},
            "availability": {"available", "unavailable", "not-applicable"},
            "quality": {"unassessed", "synchronized", "holdover", "lost"},
            "recovery": {"caller-decision", "correct-input", "review-context"},
            "severity": {"unassessed", "information", "warning"},
        }
        for op in operations:
            _require(isinstance(op, dict) and set(op) == {"id", "source", "rows"} and _token(op["id"])
                     and op["id"] not in self._ops and _token(op["source"]) and op["source"] in sources
                     and isinstance(op["rows"], list) and 0 < len(op["rows"]) <= 32)
            rows = {}
            for row in op["rows"]:
                _require(isinstance(row, dict) and set(row) == {"local", "category", *enums}
                         and _local(row["local"]) and _token(row["category"])
                         and all(isinstance(row[k], str) and row[k] in allowed for k, allowed in enums.items()))
                key = (type(row["local"]), row["local"])
                _require(key not in rows)
                _require(row["decision"] == "accepted" or (row["result"] == "forbidden" and row["effect"] == "unchanged"))
                _require(row["availability"] != "unavailable" or row["result"] == "forbidden")
                _require(row["availability"] != "available" or row["result"] == "required")
                _require(row["quality"] != "lost" or row["availability"] == "unavailable")
                _require(row["quality"] not in ("synchronized", "holdover") or row["availability"] == "available")
                rows[key] = deepcopy(row)
            self._ops[op["id"]] = (deepcopy(sources[op["source"]]), rows)

    def _lookup(self, operation, status):
        _require(_token(operation) and _local(status) and operation in self._ops)
        source, rows = self._ops[operation]
        key = (type(status), status)
        _require(key in rows)
        return source, rows[key]

    def classify(self, operation, status, context=_MISSING):
        source, row = self._lookup(operation, status)
        if context is _MISSING:
            context = {}
        _require(isinstance(context, dict) and set(context) <= {"correlation", "producer", "service", "causes"})
        for key in ("correlation", "producer", "service"):
            _require(key not in context or _token(context[key]))
        if "causes" in context:
            _require(isinstance(context["causes"], list) and len(context["causes"]) <= 8)
            for cause in context["causes"]:
                _require(isinstance(cause, dict) and set(cause) == {"operation", "local"})
                self._lookup(cause["operation"], cause["local"])
        return {"format": "oaif.outcome-description-review/1", "operation": operation,
                "source": deepcopy(source), **deepcopy(row), "context": deepcopy(context)}

    def check_evidence(self, operation, status, evidence):
        _, row = self._lookup(operation, status)
        _require(isinstance(evidence, dict) and set(evidence) == {"result_present", "state_changed"}
                 and all(type(value) is bool for value in evidence.values()))
        return (evidence["result_present"] == (row["result"] == "required")
                and (row["effect"] == "may-change" or not evidence["state_changed"]))
