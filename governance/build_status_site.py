# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Build a deterministic, honest public status site for OAIF.

The site is derived exclusively from committed repository artifacts at one
exact Git revision: the project policy decision, the admission readiness
record, the draft interface registry, and the committed file inventory. It
makes no claim beyond what those records state. Every section either cites a
committed artifact or declares the corresponding capability as not
implemented, not qualified, or not run. No capability is invented.

Usage:
    python -m governance.build_status_site --commit <40-hex> --output <dir>
    [--issues-json <file>]

The output is deterministic for a given commit and issue snapshot: building
twice produces byte-identical files. With --issues-json, an open-issue
snapshot (a JSON array of {"number": int, "title": str} objects) fetched at
publish time is embedded; without it, the site states that issue tracking
lives in the repository issue tracker and is not embedded.
"""

import argparse
import html
import json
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


def _committed_json(repo, revision, path):
    return json.loads(committed_bytes(repo, revision, path))


def _committed_paths(repo, revision, prefix, suffix):
    return sorted(
        path for _, kind, _, path in tree_entries(repo, revision)
        if kind == "blob" and path.startswith(prefix) and path.endswith(suffix)
    )


def collect(repo, revision, issues=None):
    """Gather every fact the site states, from committed artifacts only."""
    require_commit(repo, revision)
    policy = _committed_json(repo, revision, POLICY_PATH)
    readiness = _committed_json(repo, revision, READINESS_PATH)
    registry = _committed_json(repo, revision, REGISTRY_PATH)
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


def render(facts):
    """Render index.html deterministically from the collected facts."""
    execution = facts["execution"]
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
        rows = "\n".join(
            f"      <tr><td>#{_esc(issue['number'])}</td>"
            f"<td>{_esc(issue['title'])}</td></tr>"
            for issue in sorted(facts["issues"], key=lambda i: i["number"])
        )
        issues_block = (
            "    <p>Open issues snapshotted at publish time "
            "(the live tracker is authoritative):</p>\n"
            "    <table>\n      <tr><th>Issue</th><th>Title</th></tr>\n"
            f"{rows}\n    </table>\n"
        )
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
  <p class="notice"><strong>Status:</strong> project direction approved
  (<code>{_esc(facts['policy_status'])}</code>, {_esc(facts['policy_date'])});
  no normative specification or production release is approved. This site is
  generated deterministically from committed repository artifacts at
  <code>{_esc(facts['revision'])}</code> and states no capability beyond
  those records.</p>

  <h2>What exists (review-only)</h2>
  <ul>
    <li><strong>Draft interface registry</strong> — {len(facts['registry_entries'])}
    draft entries, registry status
    <code>{_esc(facts['registry_status'])}</code>, normative admission
    <code>{str(facts['registry_normative_admission']).upper()}</code>.</li>
    <li><strong>Draft specification documents</strong> —
    {len(facts['specifications'])} committed under <code>specifications/</code>.</li>
    <li><strong>Test vectors</strong> — {len(facts['vectors'])} committed under
    <code>test-vectors/</code>.</li>
    <li><strong>Standalone conformance review checks</strong> —
    {len(facts['python_checks'])} Python and {len(facts['node_checks'])} Node
    review programs under <code>conformance/</code>, executed by the
    standalone review verification workflow.</li>
    <li><strong>Standalone verification suite</strong> —
    {len(facts['tests'])} test modules under <code>tests/</code>
    (<code>.github/workflows/standalone-review.yml</code>).</li>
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

  <h2>What is NOT implemented or NOT operational</h2>
  <ul>
    <li>No normative specification admission
    (<code>normative_admission: {_esc(execution['normative_admission'])}</code>).</li>
    <li>No production qualification
    (<code>production_qualified: {_esc(execution['production_qualified'])}</code>)
    and no authorized publication for any specific revision
    (<code>publication_authorized_for_specific_revision:
    {_esc(execution['publication_authorized_for_specific_revision'])}</code>).</li>
    <li>No approved runtime, SDK release, signed artifacts, or certification.
    The production readiness preflight
    (<code>governance.release_readiness --require-production</code>) refuses
    publication while these gates are open.</li>
    <li>No consumer authority change: current contract authority remains
    <code>{_esc(facts['current_authority'])}</code>.</li>
  </ul>

  <h2>Outstanding gates</h2>
  <ul>
{_list(facts['outstanding'])}
  </ul>

  <h2>Open issues</h2>
{issues_block}
  <h2>Reproduce this site</h2>
  <p>From an OAIF checkout at this exact commit, with only the standard
  library:</p>
  <pre><code>python -m governance.build_status_site --commit {_esc(facts['revision'])} --output build/status-site</code></pre>
  <p>Published via
  <code>.github/workflows/publish-status-site.yml</code> (workflow_dispatch
  on <code>main</code>). Branch protection for the required verification is
  recorded as <code>{_esc(facts['branch_protection']['main'])}</code> for
  <code>main</code>; enforcement depends on repository administrator
  settings.</p>
</body>
</html>
"""


def build(repo, revision, output, issues=None):
    """Write index.html (and facts.json) deterministically into output."""
    facts = collect(repo, revision, issues=issues)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "index.html").write_text(render(facts), encoding="utf-8", newline="\n")
    (output / "status.json").write_text(
        json.dumps(facts, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    return output


def load_issue_snapshot(path):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    require(isinstance(raw, list), "issue snapshot must be a JSON array")
    issues = []
    for item in raw:
        require(isinstance(item, dict) and isinstance(item.get("number"), int)
                and isinstance(item.get("title"), str),
                "each issue needs an integer number and a string title")
        issues.append({"number": item["number"], "title": item["title"]})
    return issues


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True, help="exact 40-hex source commit")
    parser.add_argument("--output", required=True, help="output directory")
    parser.add_argument("--issues-json", default=None,
                        help="optional open-issue snapshot (JSON array)")
    args = parser.parse_args(argv)
    issues = load_issue_snapshot(args.issues_json) if args.issues_json else None
    build(ROOT, args.commit, args.output, issues=issues)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())