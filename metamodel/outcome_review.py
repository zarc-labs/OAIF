# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only classifier of exact contract/revision/facet/label identities.

Uses the existing scoped catalogue; it does not assert interchangeable
outcomes, validate operation state, or create a normative outcome namespace.
"""

_FIELDS = ("contract", "revision", "facet", "label")
_SCOPE = _FIELDS[:3]


def classify_outcome(catalog, request):
    if (type(request) is not dict or set(request) != set(_FIELDS)
            or not all(type(request[key]) is str for key in _FIELDS)
            or type(catalog) is not dict
            or catalog.get("status") != "REVIEW_ONLY"
            or catalog.get("normative_admission") is not False
            or type(catalog.get("groups")) is not list):
        return {"status": "INVALID"}
    groups = catalog["groups"]
    if any(type(group) is not dict or
           not all(type(group.get(key)) is str for key in _SCOPE)
           or type(group.get("labels")) is not list for group in groups):
        return {"status": "INVALID"}
    matches = [group for group in groups if
               all(group[key] == request[key] for key in _SCOPE)]
    if len(matches) != 1:
        return {"status": "UNMAPPED"}
    labels = matches[0]["labels"]
    if any(type(row) is not dict or
           not all(type(row.get(key)) is str
                   for key in ("label", "semantic_class", "state_effect"))
           for row in labels):
        return {"status": "INVALID"}
    selected = [row for row in labels if row["label"] == request["label"]]
    if len(selected) != 1:
        return {"status": "UNMAPPED"}
    row = selected[0]
    return {"status": "CLASSIFIED", "identity": dict(request),
            "semantic_class": row["semantic_class"], "state_effect": row["state_effect"]}
