# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Recompute the OAIF-side ZARC derivation claims (OAIF-S08); review-only.

`specifications/draft-stateful-profile.md`, `specifications/draft-numeric-profile.md`
and `specifications/draft-measurement-diagnostic-profiles.md` each say the draft
was informed by inspection of named ZARC sources at one revision. Before this
module, nothing checked that statement: the revision appeared as prose, the per-file
identities appeared only inside separate audit registers, and no gate joined them.

This validator joins them, and stops exactly where the repository's knowledge
stops. It recomputes, from the committed tree at HEAD:

* that every register the derivation register leans on is present and hashable;
* that each recorded ZARC blob really appears in the recording register at the
  recorded commit (cross-register agreement, which is all this repo can prove);
* that the pinned specification documents still carry the same digest as the
  release-scope register claims;
* that each document still cites the pinned commit on the recorded line, and
  still carries its "review proposal / not normative" caveat; and
* that nothing in the register claims independent ZARC-side verification.

A non-empty error list means the derivation claim is inconsistent. ZARC-side
independent verification and re-resolution of e4ffab66 against the ZARC object
database are external acts and are reported as NOT_RECORDED, never fabricated.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = "governance/zarc-derivation-register-v1.json"
SCOPE_REGISTER = "governance/semantic-release-scope-review.json"
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(ROOT), *args])


def blob_id(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def load_head(path: str) -> bytes:
    return git("show", f"HEAD:{path}")


def json_head(path: str):
    return json.loads(load_head(path).decode("utf-8"))


def validate(register: dict) -> list[str]:
    errors: list[str] = []
    if register.get("schema") != "oaif.zarc-derivation-review/1":
        errors.append("unknown derivation register schema")
    if register.get("status") != "REVIEW_ONLY":
        errors.append("derivation register must stay REVIEW_ONLY")
    if register.get("normative_admission") is not False:
        errors.append("derivation register must not admit anything normative")
    if register.get("verification_state") != "RECORDED_NOT_INDEPENDENTLY_VERIFIED":
        errors.append("verification_state must state that verification is not independent")
    text = load_head(REGISTER).decode("utf-8")
    for forbidden in ("independently verified by ZARC", "ZARC-side approval", "rights cleared"):
        if forbidden.lower() in text.lower():
            errors.append(f"register asserts {forbidden!r}")

    source = register.get("source_revision") or {}
    commit, tree = source.get("commit", ""), source.get("tree", "")
    if not HEX40.match(commit) or not HEX40.match(tree):
        return errors + ["source commit and tree must be full hex object ids"]
    if source.get("repository") != "zarc-labs/ZARC":
        errors.append("source repository must be named exactly")
    if "NOT_RESOLVED_AGAINST_THE_ZARC_OBJECT_DB" not in source.get("resolution_state", ""):
        errors.append("resolution_state must state that the ZARC object db was not consulted")

    pins = {row["path"]: row["git_blob"] for row in json_head(SCOPE_REGISTER)["artifacts"]}
    recorders: dict[str, dict] = {}
    for path in source.get("recorded_in", []):
        try:
            recorder = json_head(path)
        except subprocess.CalledProcessError:
            errors.append(f"recording register missing at HEAD: {path}")
            continue
        if blob_id(load_head(path)) == "":
            errors.append(f"recording register unreadable: {path}")
        recorded = next((row for row in recorder.get("source_revisions", [])
                         if row.get("repository") == source["repository"]), None)
        if recorded is None:
            errors.append(f"{path} records no revision for {source['repository']}")
            continue
        if recorded.get("commit") != commit or recorded.get("tree") != tree:
            errors.append(f"{path} disagrees with the pinned source revision")
        recorders[path] = recorder

    claims = register.get("derivation_claims") or []
    if len(claims) != 3:
        errors.append("the register must cover all three deriving documents")
    for claim in claims:
        doc = claim.get("document", "")
        if doc not in pins:
            errors.append(f"{doc} is not digest-pinned by {SCOPE_REGISTER}")
        elif pins[doc] != claim.get("document_pin"):
            errors.append(f"{doc} drifted from its recorded pin {claim.get('document_pin')}")
        try:
            body = load_head(doc).decode("utf-8")
        except subprocess.CalledProcessError:
            errors.append(f"deriving document missing at HEAD: {doc}")
            continue
        lines = body.splitlines()
        at = int(claim.get("claim_lines", [-1])[0])
        if not (1 <= at <= len(lines) and commit in lines[at - 1]):
            errors.append(f"{doc} line {at} no longer cites {commit}; the derivation claim moved")
        if commit not in body:
            errors.append(f"{doc} no longer states the pinned source revision")
        for caveat in claim.get("caveats_required", []):
            if caveat not in body:
                errors.append(f"{doc} dropped the caveat {caveat!r}")
        for row in claim.get("sources", []):
            path, blob = row.get("path", ""), row.get("git_blob", "")
            if not HEX40.match(blob):
                errors.append(f"{doc}: {path} records no valid blob id")
                continue
            recorder = row.get("recorded_in", "")
            if recorder not in recorders:
                errors.append(f"{doc}: {path} leans on an undeclared register {recorder}")
                continue
            rows = [e for e in recorders[recorder].get("entries", [])
                    if isinstance(e, dict) and e.get("path") == path
                    and e.get("repository") == source["repository"]
                    and e.get("commit") == commit]
            if not rows:
                errors.append(f"{recorder} has no {path} row at {commit[:8]}")
            elif all(r.get("git_blob") != blob for r in rows):
                errors.append(f"{recorder}:{path} records "
                              f"{sorted({r.get('git_blob') for r in rows})}, not {blob}")

    external = register.get("external_dependency") or {}
    if external.get("state") != "NOT_RECORDED" or external.get("normative_admission") is not False:
        errors.append("the external dependency must stay NOT_RECORDED and unadmitted")
    if "OWNER_OR_EXTERNAL" not in external.get("gating", ""):
        errors.append("the external dependency must name its gating")
    checks = register.get("checks") or {}
    if not checks.get("performed") or not checks.get("not_performed"):
        errors.append("the register must state both what it checks and what it does not")
    return errors


def report() -> dict:
    register = json_head(REGISTER)
    errors = validate(register)
    return {
        "schema": "oaif.zarc-derivation-validation/1",
        "status": "PASS" if not errors else "FAIL",
        "scope": "REVIEW_ONLY",
        "documents": len(register.get("derivation_claims") or []),
        "sources_pinned": sum(len(c.get("sources", []))
                              for c in register.get("derivation_claims") or []),
        "errors": errors,
        "independent_zarc_verification": "NOT_RECORDED",
        "normative_admission": False,
    }


def main() -> int:
    result = report()
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
