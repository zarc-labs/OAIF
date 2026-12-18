# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Build a deterministic, honest public status site for OAIF.

The site is derived exclusively from committed repository artifacts at one
exact Git revision: the project policy decision, the admission readiness
record, the branch-protection enforcement record, the draft interface
registry, and the committed file inventory. It makes no claim beyond what
those records state, and it states no governance *value* from a template
literal: every recorded value that appears on the page or in status.json is
read from a committed record at the built revision, together with the date
that record carries. No capability is invented.

Because the published negative declarations are derived from record values
instead of being written unconditionally, a change to a record can invalidate
a published claim. ``--verify`` is the falsifiable form of that property: it
re-derives every record-bound expectation from the commit and compares it
against a rendered site, and it fails (non-zero exit) when the page states
something the committed records no longer support, omits a declaration the
records require, quotes a recorded value that has drifted from the record it
claims to quote, or embeds a live snapshot whose provenance does not recompute.
The publish workflow runs it before deploying.

Usage:
    python -m governance.build_status_site --commit <40-hex> --output <dir>
        [--issues-json <file>] [--issues-as-of <UTC-stamp>] [--issues-limit <n>]
    python -m governance.build_status_site --commit <40-hex> --verify <dir>
        [--issues-json <file>] [--issues-as-of <UTC-stamp>] [--issues-limit <n>]

Everything the site states from committed artifacts is deterministic for a
given commit: building the same commit twice from the same issue snapshot
produces byte-identical files. The open-issue snapshot is the single exception,
and it is labelled as such wherever it appears: it is live third-party content
that the commit does not pin, so the snapshot's fetch timestamp, returned
count, requested limit, truncation state and SHA-256 digest are recorded beside
it in both the page and status.json. A snapshot whose provenance cannot be
established is refused rather than embedded.
"""

import argparse
import hashlib
import html
import json
import re
from pathlib import Path

from governance.build_review_bundle import (
    ROOT,
    committed_bytes,
    require,
    require_commit,
    tree_entries,
)

POLICY_PATH = "governance/project-policy-decision.json"
READINESS_PATH = "governance/admission-readiness.json"
REGISTRY_PATH = "registry/draft-interfaces.json"
ENFORCEMENT_PATH = "governance/branch-protection-enforcement.json"

ISSUE_SNAPSHOT_SCHEMA = "oaif.open-issue-snapshot/1"
AS_OF_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")

# The declaration sentences the publish workflow refuses to deploy without.
# Each is emitted only while the committed records support it, so a record
# change that removes the support also removes the sentence and trips the gate.
DECLARATION_UNAPPROVED = "no normative specification or production release is approved"
DECLARATION_NEGATIVE_SECTION = "NOT implemented or NOT operational"
NOT_ACHIEVED = "NOT ACHIEVED"
ACHIEVED = "RECORDED AS ACHIEVED"
NOT_RECORDED = "NOT RECORDED"

# Values this site would like to publish but no committed record carries today.
# They are surfaced as NOT RECORDED instead of being asserted in either direction,
# and they stop being listed the moment a record does carry them.
UNRECORDED_FIELDS = ("required_signatures",)


def _committed_json(repo, revision, path):
    return json.loads(committed_bytes(repo, revision, path))


def _committed_paths(repo, revision, prefix, suffix):
    return sorted(
        path for _, kind, _, path in tree_entries(repo, revision)
        if kind == "blob" and path.startswith(prefix) and path.endswith(suffix)
    )


def _as_json(value):
    """Render a recorded value exactly as the record states it."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def _negative_gate(record, field, value):
    """Classify one recorded gate from its value alone; no literal verdicts."""
    return {
        "record": record,
        "field": field,
        "value": value,
        "state": NOT_ACHIEVED if value is False else ACHIEVED,
        "unmet": value is False,
    }


def negative_gates(policy, readiness, registry):
    """The not-implemented / not-operational list, derived from record values."""
    execution = policy["execution"]
    return [
        _negative_gate(POLICY_PATH, "execution.normative_admission",
                       execution["normative_admission"]),
        _negative_gate(READINESS_PATH, "normative_admission",
                       readiness["normative_admission"]),
        _negative_gate(REGISTRY_PATH, "normative_admission",
                       registry["normative_admission"]),
        _negative_gate(POLICY_PATH, "execution.production_qualified",
                       execution["production_qualified"]),
        _negative_gate(POLICY_PATH,
                       "execution.publication_authorized_for_specific_revision",
                       execution["publication_authorized_for_specific_revision"]),
    ]


def declarations(policy, readiness, registry, gates):
    """Every published declaration together with the record state behind it.

    ``supported`` is computed from record values, never from a constant, so the
    publish-time honesty gate has a fact to be false against.
    """
    admission = [g for g in gates if g["field"].endswith("normative_admission")]
    release = [g for g in gates if not g["field"].endswith("normative_admission")]
    return {
        DECLARATION_UNAPPROVED: {
            "statement": DECLARATION_UNAPPROVED,
            "supported": bool(admission) and bool(release)
            and all(g["unmet"] for g in admission + release),
            "evidence": [
                {"record": g["record"], "field": g["field"], "value": g["value"]}
                for g in admission + release
            ],
        },
        DECLARATION_NEGATIVE_SECTION: {
            "statement": DECLARATION_NEGATIVE_SECTION,
            "supported": any(g["unmet"] for g in gates),
            "evidence": [
                {"record": g["record"], "field": g["field"], "value": g["value"]}
                for g in gates if g["unmet"]
            ],
        },
    }


def _branch_view(readback_entry, observed_entry, applied):
    """One branch's recorded protection state, from the record field holding it."""
    if isinstance(readback_entry, dict):
        source = "enforcement_applied.readback"
        # Every field the record read back is published, including fields a later
        # refresh adds: the page quotes the record, it does not restate a fixed list.
        values = dict(readback_entry)
    elif isinstance(observed_entry, dict):
        # Fallback for a record with no enforcement applied yet: an earlier
        # observation is published as an observation, never as enforcement.
        source = "live_state_observed (pre-enforcement observation)"
        values = {"protected": observed_entry.get("protected", NOT_RECORDED)}
    else:
        source = NOT_RECORDED
        values = {}
    return {
        "source": source,
        "values": values,
        "not_recorded": [
            field for field in UNRECORDED_FIELDS
            if field not in values and field not in (readback_entry or {})
        ],
        "recorded_enforcement": bool(applied),
    }


def enforcement_view(enforcement):
    """Branch-protection facts read out of the committed enforcement record.

    Keys that a later refresh of that record may add or drop are read with
    explicit fallbacks; a missing key is published as NOT RECORDED rather than
    assumed to hold a convenient value.
    """
    applied = enforcement.get("enforcement_applied") or {}
    readback = applied.get("readback") or {}
    observed = enforcement.get("live_state_observed") or {}
    workflow = enforcement.get("workflow_enforcement_present") or {}
    branches = applied.get("branches") or sorted(readback) or [
        name for name in ("main", "pre-main") if name in observed or name in readback
    ]
    elements = enforcement.get("approved_policy_elements") or []
    deviations = enforcement.get("deviation_from_approved_policy") or []
    unapplied = sorted(
        element["element"] for element in elements
        if element.get("applied") is False and isinstance(element.get("element"), str))
    return {
        "record": ENFORCEMENT_PATH,
        "record_schema": enforcement.get("schema", NOT_RECORDED),
        "record_status": enforcement.get("status", NOT_RECORDED),
        "record_date": enforcement.get("date", NOT_RECORDED),
        "issue": enforcement.get("issue", NOT_RECORDED),
        "applied_on": applied.get("applied_on", enforcement.get("enforced_on",
                                                               NOT_RECORDED)),
        "readback_at": applied.get("readback_at", NOT_RECORDED),
        "required_context": workflow.get("recommended_required_context", NOT_RECORDED),
        "verdict_workflow": workflow.get("workflow", NOT_RECORDED),
        "rulesets_after_enforcement": applied.get("rulesets_after_enforcement",
                                                 NOT_RECORDED),
        "branches": {
            name: _branch_view(readback.get(name), observed.get(name), bool(applied))
            for name in sorted(branches)
        },
        "unapplied_policy_elements": unapplied,
        "deviation_effects": sorted(
            deviation["effect_while_unapplied"] for deviation in deviations
            if deviation.get("applied") is False
            and isinstance(deviation.get("effect_while_unapplied"), str)),
        "owner_decisions": sorted(
            (deviation.get("owner_decision_recorded") or {}).get("decision", NOT_RECORDED)
            for deviation in deviations if deviation.get("applied") is False),
        "limitations": sorted(enforcement.get("limitations") or []),
    }


def readiness_protection(readiness, enforcement, view):
    """The admission-readiness ``branch_protection`` field, quoted verbatim.

    That field is digest-pinned. Where it disagrees with the enforcement record, the
    disagreement itself is published, together with the recorded reason the pin was not
    refreshed; where the pin has been refreshed under an owner decision, the executed
    refresh and its successor blob are published instead. Nothing here is hidden behind
    a single hardcoded string either way.
    """
    recorded = readiness.get("branch_protection") or {}
    divergence = []
    refreshed = []
    for stale in enforcement.get("dependent_artifacts_not_refreshed") or []:
        if stale.get("path") == READINESS_PATH and "branch_protection" in str(
                stale.get("field", "")):
            divergence.append({
                "field": stale.get("field"),
                "refresh_decision": (stale.get("refresh_decision") or {}).get(
                    "decision", NOT_RECORDED),
                "why_present": stale.get("why"),
            })
    for done in enforcement.get("dependent_artifacts_refreshed") or []:
        if done.get("path") == READINESS_PATH and "branch_protection" in str(
                done.get("field", "")):
            refreshed.append({
                "field": done.get("field"),
                "decision": (done.get("refresh_decision") or {}).get(
                    "decision", NOT_RECORDED),
                "record": (done.get("refresh_decision") or {}).get("record",
                                                                   NOT_RECORDED),
                "blob_pin": done.get("blob_pin", NOT_RECORDED),
                "successor_blob": done.get("successor_blob", NOT_RECORDED),
            })
    return {
        "record": READINESS_PATH,
        "values": {key: recorded[key] for key in sorted(recorded)},
        "measured_on": recorded.get("measured_on",
                                    view.get("record_date", NOT_RECORDED)),
        "refresh_record": recorded.get("refresh_record", NOT_RECORDED),
        "divergence": sorted(divergence, key=lambda item: str(item["field"])),
        "refreshed": sorted(refreshed, key=lambda item: str(item["field"])),
    }


def collect(repo, revision, issues=None):
    """Gather every fact the site states, from committed artifacts only."""
    require_commit(repo, revision)
    policy = _committed_json(repo, revision, POLICY_PATH)
    readiness = _committed_json(repo, revision, READINESS_PATH)
    registry = _committed_json(repo, revision, REGISTRY_PATH)
    enforcement = _committed_json(repo, revision, ENFORCEMENT_PATH)
    gates = negative_gates(policy, readiness, registry)
    view = enforcement_view(enforcement)
    specifications = _committed_paths(repo, revision, "specifications/", ".md")
    vectors = _committed_paths(repo, revision, "test-vectors/", ".json")
    python_checks = _committed_paths(repo, revision, "conformance/", ".py")
    node_checks = _committed_paths(repo, revision, "conformance/", ".mjs")
    tests = sorted(
        path for _, kind, _, path in tree_entries(repo, revision)
        if kind == "blob" and path.startswith("tests/")
        and path.rsplit("/", 1)[-1].startswith("test_") and path.endswith(".py")
    )
    return {
        "revision": revision,
        "policy_status": policy["status"],
        "policy_date": policy["date"],
        "outstanding": list(policy["outstanding"]),
        "target_version": policy["policy"]["target_product_version"],
        "execution": policy["execution"],
        "candidate_version": readiness["candidate_version"],
        "contract_id": readiness["contract_id"],
        "contract_sha256": readiness["contract_sha256"],
        "current_authority": readiness["current_authority"],
        "decisions": readiness["decisions"],
        "branch_protection": readiness["branch_protection"],
        "record_sources": {
            "policy": POLICY_PATH,
            "readiness": READINESS_PATH,
            "registry": REGISTRY_PATH,
            "enforcement": ENFORCEMENT_PATH,
        },
        "negative_gates": gates,
        "declarations": declarations(policy, readiness, registry, gates),
        "branch_protection_enforcement": view,
        "branch_protection_readiness": readiness_protection(readiness, enforcement, view),
        "registry_status": registry["status"],
        "registry_normative_admission": registry["normative_admission"],
        "registry_entries": [
            {"id": entry["id"], "status": entry["status"]}
            for entry in sorted(registry["entries"], key=lambda e: e["id"])
        ],
        "specifications": specifications,
        "vectors": vectors,
        "python_checks": python_checks,
        "node_checks": node_checks,
        "tests": tests,
        "issues": issues,
    }


def _esc(value):
    return html.escape(str(value), quote=True)


def _list(items):
    return "\n".join(f"      <li><code>{_esc(item)}</code></li>" for item in items)


def _protection_rows(view):
    rows = []
    for name in sorted(view["branches"]):
        branch = view["branches"][name]
        cells = "; ".join(
            f"{field}={_esc(_as_json(branch['values'][field]))}"
            for field in sorted(branch["values"])
        )
        unrecorded = ", ".join(branch["not_recorded"]) or "none"
        rows.append(
            f"      <tr><td><code>{_esc(name)}</code></td>"
            f"<td>{cells or _esc(NOT_RECORDED)}</td>"
            f"<td><code>{_esc(branch['source'])}</code></td>"
            f"<td>{_esc(unrecorded)}</td></tr>"
        )
    return "\n".join(rows) or (
        f"      <tr><td colspan=\"4\">the enforcement record names no protected "
        f"branch: {_esc(NOT_RECORDED)}</td></tr>")


def _readiness_rows(readiness_view, branches):
    rows = [
        f"      <tr><td><code>{_esc(name)}</code></td>"
        f"<td><code>{_esc(_as_json(value))}</code></td></tr>"
        for name, value in sorted(readiness_view["values"].items())
        if name in branches
    ]
    return "\n".join(rows) or (
        "      <tr><td colspan=\"2\">no per-branch value recorded</td></tr>")


def _gate_bullets(gates):
    # One token per gate: the page quotes it as ``field=value`` and verify_site
    # requires the same token, so a gate cannot be dropped silently.
    return "\n".join(
        f"      <li><strong>{_esc(gate['state'])}</strong> — "
        f"<code>{_esc(gate['field'])}={_esc(_as_json(gate['value']))}</code> in "
        f"<code>{_esc(gate['record'])}</code>.</li>"
        for gate in sorted(gates, key=lambda g: (g["record"], g["field"]))
    )


def _notice(claims, revision):
    """The status notice, emitted only for a claim the records support."""
    claim = claims[DECLARATION_UNAPPROVED]
    if claim["supported"]:
        return (
            "  <p class=\"notice\"><strong>Status:</strong> "
            f"{_esc(claim['statement'])};\n"
            "  this site is generated from committed repository artifacts at\n"
            f"  <code>{revision}</code> and states no capability beyond those\n"
            "  records.</p>"
        )
    evidence = "; ".join(
        f"{item['field']}={_as_json(item['value'])} in {item['record']}"
        for item in claim["evidence"])
    # The unsupported sentence is deliberately NOT restated here: repeating it would
    # let the publish workflow's retained grep match a page that only quotes it to
    # withdraw it, which is the tautology this gate exists to remove.
    return (
        "  <p class=\"notice\"><strong>Status:</strong> the committed records for\n"
        f"  <code>{revision}</code> no longer support the project-direction-only status\n"
        f"  statement this page otherwise publishes ({_esc(evidence)}). The publish\n"
        f"  workflow's honesty gate refuses publication on this revision; nothing on\n"
        f"  this page may be read as an approved specification, an approved release or\n"
        f"  a certified capability.</p>"
    )


def _recorded_quoted_values(view):
    """Every ``field=value`` token the page must quote from the record."""
    tokens = []
    for name in sorted(view["branches"]):
        branch = view["branches"][name]
        for field in sorted(branch["values"]):
            tokens.append(f"{field}={_as_json(branch['values'][field])}")
    return tokens


def render(facts):
    """Render index.html deterministically from the collected facts."""
    claims = facts["declarations"]
    gates = facts["negative_gates"]
    enforcement = facts["branch_protection_enforcement"]
    readiness_view = facts["branch_protection_readiness"]
    branches = set(enforcement["branches"])
    if readiness_view["divergence"]:
        readiness_note = (
            "Where it differs from the enforcement record above, the difference is a "
            "known unrefreshed pin recorded as <code>{}</code> in the enforcement "
            "record. It is published as that record's own historical statement, not as "
            "a current platform claim.".format(
                _esc(readiness_view["divergence"][0]["refresh_decision"])))
    elif readiness_view["refreshed"]:
        done = readiness_view["refreshed"][0]
        readiness_note = (
            "This field was refreshed under an owner decision ({}; successor blob "
            "<code>{}</code> of the historical anchor <code>{}</code>), so the values "
            "below are the recorded read-back rather than a superseded statement. They "
            "remain quoted verbatim from the record, and "
            "<code>{}</code> stays the register the authority index names authoritative "
            "for branch protection state.".format(
                _esc(done["record"]), _esc(done["successor_blob"]),
                _esc(done["blob_pin"]), _esc(ENFORCEMENT_PATH)))
    else:
        readiness_note = (
            "No divergence from the enforcement record above is recorded, and no "
            "refresh decision is recorded either: the values below are quoted verbatim "
            "from the record and carry no independent live measurement here.")
    revision = _esc(facts["revision"])
    decisions = "\n".join(
        f"      <tr><td><code>{_esc(name)}</code></td>"
        f"<td>{_esc(state)}</td></tr>"
        for name, state in sorted(
            (key, value["state"]) for key, value in facts["decisions"].items()
        )
    )
    entries = "\n".join(
        f"      <tr><td><code>{_esc(entry['id'])}</code></td>"
        f"<td>{_esc(entry['status'])}</td></tr>"
        for entry in facts["registry_entries"]
    )
    if facts["issues"] is None:
        issues_block = (
            "    <p>Open issue tracking is not embedded in this static site. "
            "The live issue tracker is authoritative: "
            "<a href=\"https://github.com/zarc-labs/OAIF/issues\">"
            "github.com/zarc-labs/OAIF/issues</a>.</p>\n"
        )
    else:
        snapshot = facts["issues"]
        truncation = (
            "TRUNCATED at the requested limit — the list below is incomplete"
            if snapshot["truncated"] else "not truncated at the requested limit")
        rows = "\n".join(
            f"      <tr><td>#{_esc(issue['number'])}</td>"
            f"<td>{_esc(issue['title'])}</td></tr>"
            for issue in snapshot["issues"]
        )
        issues_block = (
            "    <p><strong>LIVE SNAPSHOT — NOT DERIVED FROM THIS COMMIT AND NOT\n"
            "    REPRODUCIBLE FROM IT.</strong> The titles below are third-party tracker\n"
            "    content snapshotted at publish time (the live tracker is\n"
            "    authoritative); this section is excluded from the commit-derived\n"
            "    reproducibility statement.</p>\n"
            "    <ul>\n"
            f"      <li>fetched (as_of): <code>{_esc(snapshot['as_of'])}</code></li>\n"
            f"      <li>returned: <code>{_esc(snapshot['returned_count'])}</code> of "
            f"requested limit <code>{_esc(snapshot['requested_limit'])}</code> "
            f"({_esc(truncation)})</li>\n"
            f"      <li>snapshot SHA-256: <code>{_esc(snapshot['sha256'])}</code></li>\n"
            "    </ul>\n"
            "    <table>\n      <tr><th>Issue</th><th>Title</th></tr>\n"
            f"{rows}\n    </table>\n"
        )
    unmet = [gate for gate in gates if gate["unmet"]]
    achieved = [gate for gate in gates if not gate["unmet"]]
    if claims[DECLARATION_NEGATIVE_SECTION]["supported"]:
        gates_section = (
            f"    <h2>What is {claims[DECLARATION_NEGATIVE_SECTION]['statement']}</h2>\n"
            "    <ul>\n"
            f"{_gate_bullets(unmet)}\n"
        )
    else:
        gates_section = (
            "    <h2>Recorded gate states</h2>\n"
            "    <p>The committed records leave no gate open on the admission or\n"
            "    release fields this page quotes, so no not-implemented declaration\n"
            "    is published.</p>\n"
            "    <ul>\n"
        )
    scope_items = [
        "      <li>This site quotes only the records named above, so it records no "
        "certification, signed artifact or approved runtime: the committed records it "
        "reads state none, and no value on this page is asserted from a template "
        "literal.</li>",
        f"      <li>Consumer contract authority is recorded as "
        f"<code>{_esc(facts['current_authority'])}</code> in "
        f"<code>{_esc(READINESS_PATH)}</code>; this site records no authority change "
        f"beyond that field.</li>",
    ]
    achieved_note = ""
    if achieved:
        achieved_note = (
            "    <p>The following quoted gates are recorded as achieved in the\n"
            "    committed records, so no negative statement is made about them:</p>\n"
            "    <p><code>"
            + _esc("; ".join(f"{g['record']}#{g['field']}={_as_json(g['value'])}"
                             for g in achieved))
            + "</code></p>\n"
        )
    gap_items = [
        f"      <li>{_esc(effect)}</li>" for effect in enforcement["deviation_effects"]
    ] + [
        f"      <li>Approved policy element not applied: <code>{_esc(element)}</code></li>"
        for element in enforcement["unapplied_policy_elements"]
    ] + [
        f"      <li>Owner posture recorded for the unapplied element: "
        f"<code>{_esc(decision)}</code></li>" for decision in enforcement["owner_decisions"]
    ] + [
        f"      <li><code>{_esc(field)}</code> is {NOT_RECORDED} in "
        f"<code>{_esc(ENFORCEMENT_PATH)}</code>; this site makes no claim about it in "
        f"either direction.</li>"
        for branch in enforcement["branches"].values() for field in branch["not_recorded"]
    ] + [
        f"      <li>Recorded limitation: {_esc(limitation)}</li>"
        for limitation in enforcement["limitations"]
    ] + [
        f"      <li>The publish workflow does not evaluate the consolidated verification "
        f"verdict context <code>{_esc(enforcement['required_context'])}</code> produced by "
        f"<code>{_esc(enforcement['verdict_workflow'])}</code>; deployment depends on this "
        f"workflow's own build and site-verification jobs, and the platform setting that "
        f"would require the verdict can be bypassed by an administrator while the "
        f"deviation above stands.</li>",
        f"      <li>This build makes no live platform query: the branch-protection values "
        f"above are the recorded readback taken at <code>{_esc(enforcement['readback_at'])}</code>"
        f", and the state of the platform at the moment this page is read is not verified "
        f"by it.</li>",
    ]
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>OAIF public status</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 60rem;
           line-height: 1.55; color: #1a1a1a; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #ccc; padding: 0.35rem 0.6rem; text-align: left; }}
    code {{ background: #f4f4f4; padding: 0.1rem 0.25rem; }}
    .notice {{ border: 2px solid #8a6d00; background: #fff8e1; padding: 0.8rem 1rem; }}
  </style>
</head>
<body>
  <h1>OAIF — Open Automotive Interface Framework</h1>
{_notice(claims, revision)}
  <p>Every governance value on this page is read at build time from the committed
  records <code>{_esc(facts['record_sources']['policy'])}</code>,
  <code>{_esc(facts['record_sources']['readiness'])}</code>,
  <code>{_esc(facts['record_sources']['registry'])}</code> and
  <code>{_esc(facts['record_sources']['enforcement'])}</code> at revision
  <code>{revision}</code>. Project direction is recorded as approved
  (<code>{_esc(facts['policy_status'])}</code>, {_esc(facts['policy_date'])}).</p>

  <h2>What exists (review-only)</h2>
  <ul>
    <li><strong>Draft interface registry</strong> — {len(facts['registry_entries'])}
    draft entries, registry status
    <code>{_esc(facts['registry_status'])}</code>, normative admission
    <code>{_esc(_as_json(facts['registry_normative_admission']))}</code>.</li>
    <li><strong>Draft specification documents</strong> —
    {len(facts['specifications'])} committed under <code>specifications/</code>.</li>
    <li><strong>Test vectors</strong> — {len(facts['vectors'])} committed under
    <code>test-vectors/</code>.</li>
    <li><strong>Standalone conformance review checks</strong> —
    {len(facts['python_checks'])} Python and {len(facts['node_checks'])} Node review
    programs under <code>conformance/</code>, executed by the standalone review
    verification workflow.</li>
    <li><strong>Standalone verification suite</strong> —
    {len(facts['tests'])} test modules under <code>tests/</code>
    (<code>{_esc(enforcement['verdict_workflow'])}</code>).</li>
    <li><strong>Synthetic review candidate</strong> —
    <code>{_esc(facts['candidate_version'])}</code> (contract
    <code>{_esc(facts['contract_id'])}</code>, SHA-256
    <code>{_esc(facts['contract_sha256'])}</code>): a byte-pinned MIT-licensed
    experimental review copy. Not a normative release.</li>
  </ul>

  <h2>Draft interface entries</h2>
  <table>
    <tr><th>Identifier</th><th>Status</th></tr>
{entries}
  </table>

  <h2>Recorded admission decisions</h2>
  <table>
    <tr><th>Decision</th><th>State</th></tr>
{decisions}
  </table>

{gates_section}
{chr(10).join(scope_items)}
    </ul>
{achieved_note.rstrip(chr(10))}
  <h2>Branch protection (from committed records)</h2>
  <p>The values below are read from <code>{_esc(ENFORCEMENT_PATH)}</code>: record
  status <code>{_esc(enforcement['record_status'])}</code>, record schema
  <code>{_esc(enforcement['record_schema'])}</code>, recorded
  <code>{_esc(enforcement['record_date'])}</code>, applied
  <code>{_esc(enforcement['applied_on'])}</code>, independent readback
  <code>{_esc(enforcement['readback_at'])}</code>, source
  <code>{_esc(enforcement['issue'])}</code>. This build makes no live platform query,
  so enforcement is stated only as far as that recorded readback states it.</p>
  <table>
    <tr><th>Branch</th><th>Recorded state</th><th>Record field it came from</th>
    <th>Fields the record does not carry</th></tr>
{_protection_rows(enforcement)}
  </table>
  <p>Rulesets recorded after enforcement:
  <code>{_esc(enforcement['rulesets_after_enforcement'])}</code>. Required status
  context recorded: <code>{_esc(enforcement['required_context'])}</code>.</p>

  <h3>Residual gaps recorded in the enforcement record</h3>
  <ul>
{chr(10).join(gap_items)}
  </ul>

  <h3>What the pinned admission-readiness record states</h3>
  <p><code>{_esc(READINESS_PATH)}</code> carries a <code>branch_protection</code>
  field quoted verbatim below (recorded measurement:
  <code>{_esc(readiness_view['measured_on'])}</code>). {readiness_note}</p>
  <table>
    <tr><th>Branch</th><th>admission-readiness branch_protection value</th></tr>
{_readiness_rows(readiness_view, branches)}
  </table>

  <h2>Outstanding gates</h2>
  <ul>
{_list(facts['outstanding'])}
  </ul>

  <h2>Open issues</h2>
{issues_block}  <h2>Reproduce this site</h2>
  <p>From an OAIF checkout at this exact commit, with only the standard library:</p>
  <pre><code>python -m governance.build_status_site --commit {revision} --output build/status-site</code></pre>
  <p>Commit-derived content is byte-identical across rebuilds of this commit. The
  labelled live issue snapshot above is the one section that is not; its fetch
  timestamp, returned count, requested limit, truncation state and digest are
  recorded with it.</p>
  <p>Published via <code>.github/workflows/publish-status-site.yml</code>
  (workflow_dispatch on <code>main</code>). Publication is refused unless the
  committed records support every declaration on this page.</p>
</body>
</html>
"""


def digest_issues(issues):
    """SHA-256 over the canonical form of an embedded issue snapshot."""
    canonical = json.dumps(
        [{"number": issue["number"], "title": issue["title"]} for issue in issues],
        sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_issue_snapshot(path, as_of=None, limit=None):
    """Load a live open-issue snapshot together with its mandatory provenance.

    Provenance is required, not inferred: a snapshot that cannot state when it was
    fetched and against what limit is refused, because embedding it silently would
    make the published page non-reproducible without saying so.
    """
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, list):
        records, declared_as_of, declared_limit = raw, as_of, limit
    elif isinstance(raw, dict) and isinstance(raw.get("issues"), list):
        records = raw["issues"]
        declared_as_of = raw.get("as_of", as_of)
        declared_limit = raw.get("requested_limit", limit)
    else:
        raise ValueError("issue snapshot must be an array or an object with an issues array")
    require(
        isinstance(declared_as_of, str) and AS_OF_RE.fullmatch(declared_as_of) is not None,
        "issue snapshot must carry an as_of UTC timestamp (YYYY-MM-DDTHH:MM:SSZ), "
        "from the snapshot file or --issues-as-of")
    require(isinstance(declared_limit, int) and not isinstance(declared_limit, bool)
            and declared_limit >= 1,
            "issue snapshot must declare the requested limit (positive integer), "
            "from the snapshot file or --issues-limit")
    issues = []
    for item in records:
        require(isinstance(item, dict) and isinstance(item.get("number"), int)
                and not isinstance(item["number"], bool)
                and isinstance(item.get("title"), str),
                "each issue needs an integer number and a string title")
        issues.append({"number": item["number"], "title": item["title"]})
    issues.sort(key=lambda issue: issue["number"])
    return {
        "schema": ISSUE_SNAPSHOT_SCHEMA,
        "commit_derived": False,
        "deterministic_for_commit": False,
        "as_of": declared_as_of,
        "requested_limit": declared_limit,
        "returned_count": len(issues),
        "truncated": len(issues) >= declared_limit,
        "sha256": digest_issues(issues),
        "issues": issues,
    }


SNAPSHOT_FIELDS = ("schema", "commit_derived", "deterministic_for_commit", "as_of",
                   "requested_limit", "returned_count", "truncated", "sha256")


def verify_site(repo, revision, site_dir, snapshot_path=None):
    """Re-derive the record-bound expectations and check a rendered site.

    Returns a list of problems; an empty list means every published declaration
    and every quoted governance value agrees with the committed records at
    ``revision``. ``snapshot_path``, when given, is the snapshot file the site was
    built from, so its embedded provenance can be recomputed independently.
    """
    site_dir = Path(site_dir)
    try:
        page = (site_dir / "index.html").read_text(encoding="utf-8")
    except OSError as error:
        return [f"rendered page unreadable: {error}"]
    try:
        published = json.loads((site_dir / "status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [f"status.json unreadable: {error}"]
    problems = []
    if published.get("revision") != revision:
        problems.append("status.json revision differs from the verified commit")

    embedded = published.get("issues")
    issues = None
    if snapshot_path is not None:
        issues = load_issue_snapshot(snapshot_path)
        embedded = issues
        if published.get("issues") != issues:
            problems.append(
                "embedded issue snapshot does not recompute from the snapshot file "
                "the site was built from")
    facts = collect(repo, revision, issues=issues)

    for gate in facts["negative_gates"]:
        recorded = next(
            (g for g in published.get("negative_gates", []) if g.get("field") == gate["field"]),
            None)
        if recorded is None:
            problems.append(f"status.json omits gate {gate['record']}#{gate['field']}")
        elif recorded.get("value") != gate["value"]:
            problems.append(
                f"status.json value for {gate['field']} is {recorded.get('value')!r}, "
                f"the record says {gate['value']!r}")
        if gate["unmet"] and _esc(f"{gate['field']}={_as_json(gate['value'])}") not in page:
            problems.append(
                f"page omits the open gate {gate['record']}#{gate['field']}="
                f"{_as_json(gate['value'])}")

    for statement, claim in facts["declarations"].items():
        present = statement in page
        if present and not claim["supported"]:
            evidence = "; ".join(
                f"{item['field']}={_as_json(item['value'])} in {item['record']}"
                for item in claim["evidence"])
            problems.append(
                f"page states '{statement}', which the committed records no longer "
                f"support ({evidence})")
        if claim["supported"] and not present:
            problems.append(
                f"the records support '{statement}' but the page omits the declaration")

    view = facts["branch_protection_enforcement"]
    if published.get("branch_protection_enforcement") != view:
        problems.append(
            "status.json branch_protection_enforcement differs from the committed "
            "enforcement record")
    for token in _recorded_quoted_values(view):
        if _esc(token) not in page:
            problems.append(f"page does not quote the recorded value {token}")
    if view["readback_at"] != NOT_RECORDED and view["readback_at"] not in page:
        problems.append("page omits the recorded readback date of the enforcement record")
    if view["record_status"] not in page:
        problems.append("page omits the recorded status of the enforcement record")
    for effect in view["deviation_effects"]:
        if _esc(effect) not in page:
            problems.append("page omits a recorded residual gap from the enforcement record")

    readiness_view = facts["branch_protection_readiness"]
    if published.get("branch_protection_readiness") != readiness_view:
        problems.append(
            "status.json branch_protection_readiness differs from the committed "
            "readiness record")
    for name, value in sorted(readiness_view["values"].items()):
        if name in view["branches"] and _esc(_as_json(value)) not in page:
            problems.append(
                f"page omits the admission-readiness branch_protection[{name}] value")

    if embedded is None:
        if "LIVE SNAPSHOT" in page:
            problems.append("page labels a live snapshot that status.json does not carry")
        return problems
    for field in SNAPSHOT_FIELDS:
        if field not in embedded:
            problems.append(f"embedded issue snapshot lacks {field}")
    if embedded.get("commit_derived") is not False \
            or embedded.get("deterministic_for_commit") is not False:
        problems.append("embedded issue snapshot must be labelled as not commit-derived")
    if embedded.get("returned_count") != len(embedded.get("issues", [])):
        problems.append("embedded issue snapshot count does not match its contents")
    if embedded.get("truncated") != (
            embedded.get("returned_count", 0) >= embedded.get("requested_limit", 0)):
        problems.append("embedded issue snapshot truncation flag does not match its limit")
    if embedded.get("sha256") != digest_issues(embedded.get("issues", [])):
        problems.append("embedded issue snapshot digest does not recompute")
    if embedded.get("truncated") and "TRUNCATED" not in page:
        problems.append("truncated issue snapshot is not labelled as truncated")
    if "LIVE SNAPSHOT" not in page:
        problems.append("embedded live issue snapshot is not labelled as non-deterministic")
    for field in ("as_of", "requested_limit", "sha256"):
        if str(embedded.get(field)) not in page:
            problems.append(f"page omits the issue snapshot {field} provenance")
    return problems


def build(repo, revision, output, issues=None):
    """Write index.html and status.json deterministically into output."""
    facts = collect(repo, revision, issues=issues)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "index.html").write_text(render(facts), encoding="utf-8", newline="\n")
    (output / "status.json").write_text(
        json.dumps(facts, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True, help="exact 40-hex source commit")
    parser.add_argument("--output", default=None, help="output directory")
    parser.add_argument("--verify", default=None, metavar="SITE_DIR",
                        help="check a rendered site against the committed records "
                             "without writing anything")
    parser.add_argument("--issues-json", default=None,
                        help="open-issue snapshot (JSON array, or an object with an "
                             "issues array plus as_of and requested_limit)")
    parser.add_argument("--issues-as-of", default=None,
                        help="UTC fetch timestamp of a bare-array snapshot")
    parser.add_argument("--issues-limit", type=int, default=None,
                        help="requested limit of a bare-array snapshot")
    args = parser.parse_args(argv)
    require(bool(args.output) != bool(args.verify),
            "exactly one of --output or --verify is required")
    issues = (load_issue_snapshot(args.issues_json, as_of=args.issues_as_of,
                                  limit=args.issues_limit)
              if args.issues_json else None)
    if args.verify:
        problems = verify_site(ROOT, args.commit, args.verify,
                               snapshot_path=args.issues_json)
        for problem in problems:
            print(f"STATUS-SITE HONESTY GATE: {problem}")
        if problems:
            raise SystemExit(
                f"refusing publication: {len(problems)} published statement(s) are not "
                "supported by the committed records at this revision")
        print("Status-site honesty gate passed: every published declaration and every "
              "quoted governance value is supported by the committed records.")
        return 0
    build(ROOT, args.commit, args.output, issues=issues)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
