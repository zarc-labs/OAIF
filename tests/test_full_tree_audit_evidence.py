# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Recompute the issue #24 audit measurements from the live tree.

`governance/full-tree-audit-evidence-2026-12-17.json` records audit
measurements for issue #24. Nothing in that record may be asserted without
being recomputable here: every count, revision and classification is checked
against the working tree, the Git index and the actual Git object database.
The record admits nothing normative and upgrades no status label.
"""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "governance/full-tree-audit-evidence-2026-12-17.json"
LEDGER = ROOT / "governance/local-tree-disposition.json"
SPDX_TOKEN = "SPDX-License-Identifier"


def git(*args, quiet=False):
    extra = {"stderr": subprocess.DEVNULL} if quiet else {}
    return subprocess.check_output(["git", "-C", str(ROOT), *args], **extra)


def is_ancestor(ancestor, descendant):
    try:
        subprocess.check_call(["git", "-C", str(ROOT), "merge-base",
                               "--is-ancestor", ancestor, descendant],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        return False
    return True


def tracked_files():
    raw = git("ls-files", "-z")
    return {p.decode("utf-8", errors="surrogateescape") for p in raw.split(b"\0") if p}


def revision_exists(revision):
    try:
        git("cat-file", "-e", revision + "^{commit}", quiet=True)
    except subprocess.CalledProcessError:
        return False
    return True


def tracked_count_at(revision):
    raw = git("ls-tree", "-r", "--name-only", "-z", revision)
    return len([p for p in raw.split(b"\0") if p])


def spdx_paths_at(revision):
    raw = git("grep", "-l", SPDX_TOKEN, revision, "--")
    paths = set()
    for line in raw.decode("utf-8", errors="surrogateescape").splitlines():
        if not line:
            continue
        _, _, path = line.partition(":")
        paths.add(path)
    return paths


def triage_group(path):
    if path.startswith("tests/native/"):
        return "NATIVE_EVALUATORS"
    if path.startswith("tests/") and path.endswith(".py"):
        return "TEST_MODULES"
    if path.startswith("docs/") or path.startswith("requirements/draft-increment-01/"):
        return "DATED_REVIEW_RECORDS"
    return "CONTRACT_AND_MODEL_ARTIFACTS"


def validate_evidence(evidence, ledger, tracked):
    """Return the list of inconsistencies between the record and the live tree."""
    errors = []
    if not isinstance(evidence, dict):
        return ["evidence must be an object"]

    if evidence.get("schema") != "oaif.full-tree-audit-evidence/1":
        errors.append("unexpected evidence schema")
    if evidence.get("status") != "REVIEW_ONLY_NON_NORMATIVE_EVIDENCE":
        errors.append("evidence record must remain review-only")
    if evidence.get("normative_admission") is not False:
        errors.append("evidence record must not admit anything normative")

    ledger_block = evidence.get("disposition_ledger") or {}
    if ledger_block.get("path") != "governance/local-tree-disposition.json":
        errors.append("disposition ledger path mismatch")

    # The baseline pointer must still resolve to a real commit holding exactly
    # the recorded number of tracked files. This is what proves the ledger's
    # baseline metadata is a historical pointer rather than a stale value.
    baseline = ledger_block.get("baseline_commit")
    if not isinstance(baseline, str) or len(baseline) != 40:
        errors.append("baseline commit must be a full Git revision")
    elif not revision_exists(baseline):
        errors.append(f"baseline commit does not resolve: {baseline}")
    else:
        actual = tracked_count_at(baseline)
        recorded = ledger_block.get("baseline_tracked_file_count")
        if actual != recorded:
            errors.append(f"baseline tracked file count {actual} does not match recorded {recorded}")
        if ledger.get("baseline_commit") != baseline:
            errors.append("ledger baseline_commit differs from the recorded baseline")
        if ledger.get("baseline_tracked_file_count") != recorded:
            errors.append("ledger baseline_tracked_file_count differs from the recorded baseline")

    first = ledger_block.get("baseline_reconciliation", {}).get("ledger_first_commit")
    if not isinstance(first, str) or not revision_exists(first):
        errors.append(f"ledger first commit does not resolve: {first}")
    else:
        reconciliation = ledger_block["baseline_reconciliation"]
        if tracked_count_at(first) != reconciliation.get("ledger_first_commit_tracked_file_count"):
            errors.append("ledger first commit tracked file count does not match the record")
        first_entries = json.loads(git("show", f"{first}:governance/local-tree-disposition.json"))
        if len(first_entries["entries"]) != reconciliation.get("ledger_first_commit_entry_count"):
            errors.append("ledger first commit entry count does not match the record")

    # Coverage: the ledger must still classify every tracked path, and the
    # recorded distribution must still be the real distribution.
    entries = ledger.get("entries")
    if not isinstance(entries, list):
        return errors + ["ledger entries must be a list"]
    counted = {}
    for entry in entries:
        counted[entry["disposition"]] = counted.get(entry["disposition"], 0) + 1
    coverage = ledger_block.get("current_coverage") or {}
    if len(entries) != coverage.get("ledger_entry_count"):
        errors.append("ledger entry count does not match the record")
    if len(tracked) != coverage.get("tracked_file_count"):
        errors.append("tracked file count does not match the record")
    if len(entries) != len(tracked):
        errors.append("ledger does not cover every tracked path exactly once")
    if counted != coverage.get("disposition_counts"):
        errors.append("recorded disposition distribution does not match the ledger")

    # The audit-start counts are historical and must still hold at that revision.
    start = evidence.get("audit_start_revision")
    if revision_exists(start):
        start_ledger = json.loads(git("show", f"{start}:governance/local-tree-disposition.json"))
        if len(start_ledger["entries"]) != coverage.get("ledger_entry_count_at_audit_start"):
            errors.append("ledger entry count at the audit start revision does not match the record")
        if tracked_count_at(start) != coverage.get("tracked_file_count_at_audit_start"):
            errors.append("tracked file count at the audit start revision does not match the record")

    # The status label must not have been quietly upgraded.
    upgrade = ledger_block.get("status_upgrade") or {}
    if upgrade.get("upgraded") is not False:
        errors.append("the record must not claim a status upgrade")
    if ledger.get("status") != ledger_block.get("status"):
        errors.append("ledger status differs from the recorded status")
    if ledger.get("status") != upgrade.get("target_status"):
        errors.append("recorded target status differs from the ledger status")
    if ledger.get("normative_admission") is not False:
        errors.append("ledger must not admit anything normative")

    # SPDX rollout metrics: the recorded post-rollout count is a floor that
    # must not regress, and the four pre-rollout files must still be headered.
    rollout = evidence.get("licensing_rollout") or {}
    after_revision = rollout.get("spdx_after_revision")
    if not revision_exists(after_revision):
        errors.append(f"SPDX after revision does not resolve: {after_revision}")
    else:
        after_paths = spdx_paths_at(after_revision)
        recorded_after = rollout.get("spdx_tracked_files_after")
        if len(after_paths) != recorded_after:
            errors.append(
                f"SPDX file count at {after_revision} is {len(after_paths)}, recorded {recorded_after}")
    before_revision = rollout.get("spdx_before_revision")
    if not revision_exists(before_revision):
        errors.append(f"SPDX before revision does not resolve: {before_revision}")
    else:
        before_paths = spdx_paths_at(before_revision)
        if len(before_paths) != rollout.get("spdx_tracked_files_before"):
            errors.append("SPDX file count at the pre-rollout revision does not match the record")
        if sorted(before_paths) != sorted(rollout.get("spdx_before_paths", [])):
            errors.append("recorded pre-rollout SPDX paths do not match the pre-rollout revision")
    if not revision_exists(rollout.get("merged_revision")):
        errors.append("rollout merge revision does not resolve")
    elif not is_ancestor(rollout["rollout_commit"], rollout["merged_revision"]):
        errors.append("rollout commit is not an ancestor of the recorded merge revision")
    if not revision_exists(rollout.get("rollout_commit")):
        errors.append("rollout commit does not resolve")
    live_spdx = {p for p in tracked
                 if (ROOT / p).is_file()
                 and SPDX_TOKEN in (ROOT / p).read_text(encoding="utf-8", errors="ignore")}
    if len(live_spdx) < rollout.get("spdx_tracked_files_after", 0):
        errors.append("live SPDX header coverage has regressed below the recorded floor")

    # COMPLETE triage: the recorded grouping rule must reproduce exactly the
    # ledger's COMPLETE set, with no path left unclassified.
    triage = evidence.get("complete_entry_triage") or {}
    complete = sorted(e["path"] for e in entries if e["disposition"] == "COMPLETE")
    if triage.get("total_entries") != len(complete):
        errors.append("recorded COMPLETE entry total does not match the ledger")
    groups = {}
    for path in complete:
        groups.setdefault(triage_group(path), []).append(path)
    recorded_groups = {g["name"]: g["count"] for g in triage.get("groups", [])}
    if recorded_groups != {name: len(paths) for name, paths in groups.items()}:
        errors.append("recorded COMPLETE triage groups do not match the ledger")
    if sum(recorded_groups.values()) != len(complete):
        errors.append("COMPLETE triage group counts do not sum to the COMPLETE total")
    if triage.get("unfinished_authoring_work_found") != 0:
        errors.append("the triage must report only what it actually found")
    for path in complete:
        if path not in tracked:
            errors.append(f"COMPLETE entry is not a tracked path: {path}")

    for revision_key in ("audit_start_revision",):
        if not revision_exists(evidence.get(revision_key)):
            errors.append(f"{revision_key} does not resolve")

    verification = evidence.get("verification_at_audit_start") or {}
    if verification.get("revision") != evidence.get("audit_start_revision"):
        errors.append("verification revision differs from the audit start revision")
    if not verification.get("commands"):
        errors.append("verification must record at least one executed command")
    refusals = {row["command"]: row["exit_code"] for row in verification.get("commands", [])}
    for module in ("governance.draft_admission", "governance.release_readiness"):
        if not any(module in command and code == 2 for command, code in refusals.items()):
            errors.append(f"the record must show {module} --require-production refusing with exit 2")
    return errors


class FullTreeAuditEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        cls.ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
        cls.tracked = tracked_files()

    def test_record_is_consistent_with_the_live_tree(self):
        self.assertEqual(validate_evidence(self.evidence, self.ledger, self.tracked), [])

    def test_baseline_pointer_is_a_resolvable_historical_revision(self):
        block = self.evidence["disposition_ledger"]
        self.assertTrue(revision_exists(block["baseline_commit"]))
        self.assertEqual(
            tracked_count_at(block["baseline_commit"]),
            block["baseline_tracked_file_count"])
        # The ledger must not have been rewritten to point at the current tree.
        self.assertEqual(self.ledger["baseline_commit"], block["baseline_commit"])
        self.assertEqual(
            self.ledger["baseline_tracked_file_count"], block["baseline_tracked_file_count"])

    def test_status_label_is_not_upgraded(self):
        self.assertEqual(self.ledger["status"], "PROVISIONAL_DISPOSITION_NOT_FULL_AUDIT")
        self.assertFalse(self.evidence["disposition_ledger"]["status_upgrade"]["upgraded"])

    def test_complete_triage_reproduces_the_ledger_set(self):
        complete = {e["path"] for e in self.ledger["entries"]
                    if e["disposition"] == "COMPLETE"}
        self.assertEqual(len(complete),
                         self.evidence["complete_entry_triage"]["total_entries"])
        for path in complete:
            self.assertIn(path, self.tracked)

    def test_spdx_rollout_metric_has_not_regressed(self):
        floor = self.evidence["licensing_rollout"]["spdx_tracked_files_after"]
        live = len({p for p in self.tracked
                    if (ROOT / p).is_file()
                    and SPDX_TOKEN in (ROOT / p).read_text(encoding="utf-8", errors="ignore")})
        self.assertGreaterEqual(live, floor)

    def test_broken_records_are_reported(self):
        import copy
        good = copy.deepcopy(self.evidence)

        broken = copy.deepcopy(good)
        broken["disposition_ledger"]["baseline_tracked_file_count"] = 579
        self.assertIn(
            "baseline tracked file count 29 does not match recorded 579",
            validate_evidence(broken, self.ledger, self.tracked))

        broken = copy.deepcopy(good)
        broken["disposition_ledger"]["baseline_commit"] = "0" * 40
        self.assertTrue(any("does not resolve" in e
                            for e in validate_evidence(broken, self.ledger, self.tracked)))

        broken = copy.deepcopy(good)
        broken["normative_admission"] = True
        self.assertIn(
            "evidence record must not admit anything normative",
            validate_evidence(broken, self.ledger, self.tracked))

        broken = copy.deepcopy(good)
        broken["disposition_ledger"]["status_upgrade"]["upgraded"] = True
        self.assertIn("the record must not claim a status upgrade",
                      validate_evidence(broken, self.ledger, self.tracked))

        broken = copy.deepcopy(good)
        broken["disposition_ledger"]["current_coverage"]["disposition_counts"]["RETAIN"] += 1
        self.assertIn("recorded disposition distribution does not match the ledger",
                      validate_evidence(broken, self.ledger, self.tracked))

        broken = copy.deepcopy(good)
        broken["licensing_rollout"]["spdx_tracked_files_after"] = 1
        self.assertTrue(any("recorded 1" in e
                            for e in validate_evidence(broken, self.ledger, self.tracked)))

        broken = copy.deepcopy(good)
        broken["complete_entry_triage"]["groups"][0]["count"] += 1
        self.assertIn("recorded COMPLETE triage groups do not match the ledger",
                      validate_evidence(broken, self.ledger, self.tracked))

        broken = copy.deepcopy(good)
        broken["verification_at_audit_start"]["commands"] = [
            {"command": "python -m governance.draft_admission --require-production",
             "exit_code": 0}]
        self.assertTrue(any("refusing with exit 2" in e
                            for e in validate_evidence(broken, self.ledger, self.tracked)))

        self.assertTrue(validate_evidence(None, self.ledger, self.tracked))


if __name__ == "__main__":
    unittest.main()