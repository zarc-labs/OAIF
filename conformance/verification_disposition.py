# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle verification-disposition computation over the 90 draft-increment
candidate requirements.

Single source of truth shared by the review document
(``docs/verification-bundle-disposition-review.md``) and its regression test
(``tests/test_verification_bundle_disposition_review.py``). Inputs are the read-only
``requirements/draft-increment-01/candidates.json`` and
``requirements/draft-increment-01/review-evidence-index.json``; nothing here
modifies them and nothing claims normative admission.

Disposition rules (applied in order, deterministically):

1. Evidence-index disposition ``EXTERNAL_OR_APPROVAL_GATE``
   -> ``external-gate``; references the indexed review tests that carry the
   owner-gated admission/review evidence.
2. Evidence-index disposition ``RESEARCH_LEAD_ONLY``
   -> ``analysis``; these are exactly the requirements without explicit
   case links, so each receives a deliberate analysis disposition tied to
   its candidate record (research-lead gated; executable cases remain open).
3. Otherwise, if the candidate verification method includes ``test``
   -> ``executable-test``; references the indexed ``related_tests``.
4. Otherwise -> ``review``; references the indexed ``related_design``.

One documented override: ``OAIF-REQ-C030`` (offline conformance) moves from
``review`` to ``executable-test`` because the verification-bundle offline conformance bundle
builder/verifier and its tests now provide an executable artifact.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = "requirements/draft-increment-01/candidates.json"
INDEX = "requirements/draft-increment-01/review-evidence-index.json"

# verification-bundle supplementary artifacts cited for requirements they directly exercise.
SUPPLEMENTS = {
    "OAIF-REQ-C011": ["test-vectors/d08-golden-numeric-v1.json"],
    "OAIF-REQ-C012": ["test-vectors/d08-golden-observation-v1.json"],
    "OAIF-REQ-C013": ["test-vectors/d08-golden-observation-v1.json"],
    "OAIF-REQ-C014": ["test-vectors/d08-golden-envelope-v1.json"],
    "OAIF-REQ-C015": ["test-vectors/d08-golden-envelope-v1.json"],
    "OAIF-REQ-C016": ["test-vectors/d08-golden-envelope-v1.json"],
    "OAIF-REQ-C021": ["conformance/verification_version_compat.py"],
    "OAIF-REQ-C022": ["conformance/verification_version_compat.py"],
    "OAIF-REQ-C025": ["test-vectors/d08-golden-binary32-v1.json"],
    "OAIF-REQ-C028": ["conformance/verification_crosslang_aggregate.py"],
    "OAIF-REQ-C030": ["conformance/verification_bundle.py", "tests/test_verification_bundle.py"],
    "OAIF-REQ-C073": ["test-vectors/d08-golden-observation-v1.json",
                      "test-vectors/d08-golden-numeric-v1.json",
                      "test-vectors/d08-golden-binary32-v1.json",
                      "test-vectors/d08-golden-envelope-v1.json"],
    "OAIF-REQ-C078": ["test-vectors/d08-golden-binary32-v1.json"],
    "OAIF-REQ-C082": ["test-vectors/d08-golden-observation-v1.json"],
}

# Documented deliberate overrides of the rule outcome.
OVERRIDES = {
    "OAIF-REQ-C030": ("executable-test",
                      "verification-bundle offline conformance bundle builder/verifier plus "
                      "tests/test_verification_bundle.py make offline conformance an "
                      "executable review artifact"),
}

DISPOSITIONS = ("executable-test", "analysis", "review", "external-gate")


def load_inputs(root=ROOT):
    candidates = json.loads((Path(root) / CANDIDATES).read_text(encoding="utf-8"))
    index = json.loads((Path(root) / INDEX).read_text(encoding="utf-8"))
    records = {record["id"]: record for record in candidates["records"]}
    rows = {row["requirement"]: row for row in index["rows"]}
    if sorted(records) != sorted(rows) or len(records) != 90:
        raise ValueError("candidate/index requirement sets disagree")
    return candidates, records, index, rows


def disposition_for(requirement, record, row):
    """Return (disposition, references, note) for one requirement."""
    if requirement in OVERRIDES:
        disposition, note = OVERRIDES[requirement]
        references = [item["path"] for item in row.get("related_tests", [])]
        return disposition, references, note
    indexed = row["disposition"]
    if indexed == "EXTERNAL_OR_APPROVAL_GATE":
        references = [item["path"] for item in row.get("related_tests", [])]
        return "external-gate", references, \
            "owner-gated admission/review evidence; no track-local closure"
    if indexed == "RESEARCH_LEAD_ONLY":
        references = [f"{CANDIDATES}#{requirement}"]
        return "analysis", references, \
            "no explicit case link; research-lead gated analysis disposition"
    if "test" in record["method"]:
        references = [item["path"] for item in row.get("related_tests", [])]
        return "executable-test", references, ""
    references = [item["path"] for item in row.get("related_design", [])]
    return "review", references, ""


def compute_all(root=ROOT):
    _candidates, records, _index, rows = load_inputs(root)
    results = {}
    for requirement in sorted(records):
        disposition, references, note = disposition_for(
            requirement, records[requirement], rows[requirement])
        supplements = SUPPLEMENTS.get(requirement, [])
        results[requirement] = {
            "domain": records[requirement]["domain"],
            "method": records[requirement]["method"],
            "indexed_disposition": rows[requirement]["disposition"],
            "disposition": disposition,
            "references": references,
            "supplements": supplements,
            "note": note,
        }
    return results


def summary(results):
    counts = {name: 0 for name in DISPOSITIONS}
    for row in results.values():
        counts[row["disposition"]] += 1
    return counts