# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Verify the public status site generator stays deterministic and honest.

The assertions here deliberately avoid restating governance values. Where a
published value must be checked, it is re-read from the committed record (or from
a deliberately patched one) and compared against the rendered output, so the test
proves the generator reads its records rather than proving that generator and
test repeat the same literal. The honesty gate is tested in both directions: it
must pass a site the records support and refuse a site whose records changed
underneath it or whose page drifted from them.
"""

from contextlib import contextmanager
import copy
import json
from pathlib import Path
import tempfile
import unittest

from governance import build_status_site as site
from governance.build_review_bundle import git

POLICY = "governance/project-policy-decision.json"
READINESS = "governance/admission-readiness.json"
REGISTRY = "registry/draft-interfaces.json"
ENFORCEMENT = "governance/branch-protection-enforcement.json"
UNAPPROVED = "no normative specification or production release is approved"
NEGATIVE_SECTION = "NOT implemented or NOT operational"


def token(field, value):
    """The exact ``field=value`` page token the generator quotes from a record."""
    return site._esc(f"{field}={json.dumps(value, sort_keys=True, separators=(',', ':'))}")


@contextmanager
def patched_records(transforms):
    """Serve the committed records through in-memory edits, then restore the reads."""
    original = site._committed_json

    def read(repo, revision, path):
        data = copy.deepcopy(original(repo, revision, path))
        edit = transforms.get(path)
        if edit is not None:
            edit(data)
        return data

    site._committed_json = read
    try:
        yield
    finally:
        site._committed_json = original


class StatusSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.revision = git(site.ROOT, "rev-parse", "HEAD").decode().strip()

    def record(self, path):
        return json.loads(site.committed_bytes(site.ROOT, self.revision, path))

    def tempdir(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        return directory.name

    def build_and_read(self, directory, issues=None):
        site.build(site.ROOT, self.revision, directory, issues=issues)
        return ((Path(directory) / "index.html").read_text(encoding="utf-8"),
                json.loads((Path(directory) / "status.json").read_text(encoding="utf-8")))

    def write_snapshot(self, directory, issues, as_of="2026-12-19T00:00:00Z", limit=200):
        path = Path(directory) / "issues.json"
        path.write_text(json.dumps({
            "schema": site.ISSUE_SNAPSHOT_SCHEMA,
            "as_of": as_of,
            "requested_limit": limit,
            "issues": issues,
        }), encoding="utf-8")
        return path

    def test_deterministic_rebuild_from_committed_artifacts(self):
        facts = site.collect(site.ROOT, self.revision)
        first, second = self.tempdir(), self.tempdir()
        site.build(site.ROOT, self.revision, first)
        site.build(site.ROOT, self.revision, second)
        self.assertEqual((Path(first) / "index.html").read_bytes(),
                         (Path(second) / "index.html").read_bytes())
        self.assertEqual((Path(first) / "status.json").read_bytes(),
                         (Path(second) / "status.json").read_bytes())
        page, embedded = self.build_and_read(self.tempdir())
        self.assertEqual(embedded["revision"], self.revision)
        self.assertEqual(page.count(self.revision) >= 2, True)
        self.assertTrue(facts["registry_entries"])
        for entry in facts["registry_entries"]:
            self.assertEqual(entry["status"], "DRAFT")
            self.assertIn(entry["id"], page)
        self.assertFalse(facts["registry_normative_admission"])
        # The test-module inventory must be a real match, not an empty glob.
        self.assertTrue(facts["tests"])
        for path in facts["tests"]:
            self.assertTrue(path.startswith("tests/test_") and path.endswith(".py"))
        self.assertIn(facts["contract_sha256"], page)
        self.assertIn(facts["current_authority"], page)
        self.assertEqual(set(facts["record_sources"].values()),
                         {POLICY, READINESS, REGISTRY, ENFORCEMENT})
        for name, path in facts["record_sources"].items():
            self.assertIn(path, page, f"{name} record path is not credited on the page")

    def test_declarations_are_derived_from_record_values(self):
        policy, readiness, registry = (self.record(POLICY), self.record(READINESS),
                                      self.record(REGISTRY))
        gates = site.negative_gates(policy, readiness, registry)
        self.assertEqual(len(gates), 5)
        claims = site.declarations(policy, readiness, registry, gates)
        self.assertEqual(claims[UNAPPROVED]["supported"], all(g["unmet"] for g in gates))
        self.assertEqual(claims[NEGATIVE_SECTION]["supported"],
                         any(g["unmet"] for g in gates))
        for gate in gates:
            self.assertIsInstance(gate["unmet"], bool)
            self.assertEqual(gate["state"], site.NOT_ACHIEVED if gate["unmet"]
                             else site.ACHIEVED)
        page, embedded = self.build_and_read(self.tempdir())
        # The two sentences the workflow greps for track the record values exactly,
        # in both directions, which is what makes the retained greps falsifiable.
        self.assertEqual(UNAPPROVED in page, all(g["unmet"] for g in gates))
        self.assertEqual(NEGATIVE_SECTION in page, any(g["unmet"] for g in gates))
        self.assertEqual(
            [{"field": g["field"], "value": g["value"]} for g in embedded["negative_gates"]],
            [{"field": g["field"], "value": g["value"]} for g in gates])
        for gate in gates:
            if gate["unmet"]:
                # An open gate is quoted as a token, so it cannot be dropped silently.
                self.assertIn(token(gate["field"], gate["value"]), page)
            else:
                self.assertNotIn(token(gate["field"], gate["value"]), page)

    def test_branch_protection_values_come_from_the_enforcement_record(self):
        enforcement = self.record(ENFORCEMENT)
        applied = enforcement["enforcement_applied"]
        page, embedded = self.build_and_read(self.tempdir())
        view = embedded["branch_protection_enforcement"]
        # Quoted, not restated: the record's own scalars and dates appear verbatim.
        self.assertEqual(view["record_status"], enforcement["status"])
        self.assertIn(enforcement["status"], page)
        self.assertEqual(view["readback_at"], applied["readback_at"])
        self.assertIn(applied["readback_at"], page)
        self.assertEqual(view["rulesets_after_enforcement"],
                         applied["rulesets_after_enforcement"])
        self.assertEqual(view["required_context"], enforcement["workflow_enforcement_present"]
                         ["recommended_required_context"])
        self.assertIn(applied["branches"][0], page)
        self.assertEqual(set(view["unapplied_policy_elements"]),
                         {element["element"] for element in
                          enforcement["approved_policy_elements"]
                          if element["applied"] is False})
        for branch, values in applied["readback"].items():
            self.assertEqual(view["branches"][branch]["values"], values)
            self.assertEqual(view["branches"][branch]["source"],
                             "enforcement_applied.readback")
            for field, value in values.items():
                self.assertIn(token(field, value), page)
        # The deviation the record itself documents is published, not smoothed over.
        self.assertTrue(view["deviation_effects"])
        for effect in view["deviation_effects"]:
            self.assertIn(site._esc(effect), page)

    def test_changing_the_enforcement_record_changes_the_published_state(self):
        sentinel = "2099-01-01T00:00:00Z"
        readback_before = self.record(ENFORCEMENT)["enforcement_applied"]["readback"]

        def edit(data):
            data["status"] = "TEST_ONLY_ENFORCEMENT_STATE"
            applied = data["enforcement_applied"]
            applied["readback_at"] = sentinel
            for values in applied["readback"].values():
                values["enforce_admins"] = True
                values.pop("required_conversation_resolution", None)
                values["required_signatures"] = True

        original = self.build_and_read(self.tempdir())[0]
        if readback_before["main"].get("enforce_admins") is False:
            self.assertIn("enforce_admins=false", original)
        if "required_signatures" not in readback_before["main"]:
            self.assertIn("<code>required_signatures</code> is NOT RECORDED", original)
        with patched_records({ENFORCEMENT: edit}):
            page, embedded = self.build_and_read(self.tempdir())
        view = embedded["branch_protection_enforcement"]
        self.assertEqual(view["record_status"], "TEST_ONLY_ENFORCEMENT_STATE")
        self.assertIn("TEST_ONLY_ENFORCEMENT_STATE", page)
        self.assertIn(sentinel, page)
        self.assertTrue(view["branches"]["main"]["values"]["enforce_admins"])
        self.assertNotIn("enforce_admins=false", page)
        self.assertIn("enforce_admins=true", page)
        # A field the refreshed record carries stops being listed as unrecorded, and a
        # field it drops is published as absent instead of being invented.
        self.assertEqual(view["branches"]["main"]["not_recorded"], [])
        self.assertNotIn("<code>required_signatures</code> is NOT RECORDED", page)
        self.assertNotIn("required_conversation_resolution",
                         view["branches"]["main"]["values"])
        self.assertNotEqual(page, original)

    def test_admission_readiness_protection_is_quoted_not_hardcoded(self):
        recorded = self.record(READINESS)["branch_protection"]
        page, embedded = self.build_and_read(self.tempdir())
        self.assertEqual(embedded["branch_protection_readiness"]["values"], recorded)
        for branch in embedded["branch_protection_enforcement"]["branches"]:
            # The readiness table quotes the record value, escaped, not a copy of it.
            self.assertIn(site._esc(json.dumps(recorded[branch])), page)

        def edit(data):
            data["branch_protection"] = {"main": "TEST_ONLY_MAIN_STATE",
                                         "pre-main": "TEST_ONLY_PRE_MAIN_STATE",
                                         "measured_on": "2099-02-02"}

        with patched_records({READINESS: edit}):
            page, embedded = self.build_and_read(self.tempdir())
        self.assertIn("TEST_ONLY_MAIN_STATE", page)
        self.assertIn("TEST_ONLY_PRE_MAIN_STATE", page)
        self.assertIn("2099-02-02", page)
        self.assertNotIn("ADMINISTRATION REQUIRED", page)
        self.assertEqual(embedded["branch_protection_readiness"]["measured_on"],
                         "2099-02-02")

    def test_honesty_gate_refuses_a_record_change_under_the_page(self):
        directory = self.tempdir()
        site.build(site.ROOT, self.revision, directory)
        self.assertEqual([], site.verify_site(site.ROOT, self.revision, directory))

        def edit(data):
            data["execution"]["production_qualified"] = True

        # A record that now approves production must make the already-rendered page
        # refuse publication rather than publish a stale reassurance.
        with patched_records({POLICY: edit}):
            problems = site.verify_site(site.ROOT, self.revision, directory)
        self.assertTrue(problems)
        self.assertTrue(any(UNAPPROVED in problem for problem in problems), problems)
        self.assertTrue(any("production_qualified" in problem for problem in problems))
        # The same record state renders a fresh page that passes, with the negative
        # declaration withheld instead of silently kept.
        with patched_records({POLICY: edit}):
            rebuilt = self.tempdir()
            site.build(site.ROOT, self.revision, rebuilt)
            self.assertEqual([], site.verify_site(site.ROOT, self.revision, rebuilt))
            fresh = (Path(rebuilt) / "index.html").read_text(encoding="utf-8")
        self.assertNotIn(UNAPPROVED, fresh)
        self.assertIn("no longer support the", fresh)
        self.assertIn("production_qualified=true", fresh)

    def test_gate_sentences_vanish_when_the_records_approve_everything(self):
        # The publish workflow keeps two greps for these sentences. They must be
        # absent, not merely quoted-to-be-withdrawn, once the records stop supporting
        # them; otherwise the gate stays a tautology.
        def approve_policy(data):
            data["execution"]["normative_admission"] = True
            data["execution"]["production_qualified"] = True
            data["execution"]["publication_authorized_for_specific_revision"] = True

        def approve_readiness(data):
            data["normative_admission"] = True

        def approve_registry(data):
            data["normative_admission"] = True

        transforms = {POLICY: approve_policy, READINESS: approve_readiness,
                      REGISTRY: approve_registry}
        with patched_records(transforms):
            directory = self.tempdir()
            page, _ = self.build_and_read(directory)
            self.assertEqual([], site.verify_site(site.ROOT, self.revision, directory))
        self.assertNotIn(UNAPPROVED, page)
        self.assertNotIn(NEGATIVE_SECTION, page)
        self.assertIn("Recorded gate states", page)
        # A page that approves everything still cannot be built from a literal: the
        # enforcement values stay quoted from their own record.
        self.assertIn(self.record(ENFORCEMENT)["enforcement_applied"]["readback_at"], page)

    def test_honesty_gate_refuses_page_drift(self):
        built = self.tempdir()
        site.build(site.ROOT, self.revision, built)
        page = (Path(built) / "index.html").read_text(encoding="utf-8")
        status = (Path(built) / "status.json").read_text(encoding="utf-8")
        recorded_at = self.record(ENFORCEMENT)["enforcement_applied"]["readback_at"]

        def tampered(mutate):
            directory = self.tempdir()
            (Path(directory) / "status.json").write_text(status, encoding="utf-8")
            (Path(directory) / "index.html").write_text(
                mutate(page), encoding="utf-8")
            return directory

        # A hardcoded date replacing the quoted one is drift the gate must catch.
        problems = site.verify_site(site.ROOT, self.revision,
                                    tampered(lambda p: p.replace(recorded_at,
                                                                 "1970-01-01T00:00:00Z")))
        self.assertTrue(any("readback" in problem for problem in problems), problems)

        # Dropping a declaration the records still support is also a refusal.
        problems = site.verify_site(site.ROOT, self.revision,
                                    tampered(lambda p: p.replace(UNAPPROVED,
                                                                 "everything approved", 1)))
        self.assertTrue(any("omits the declaration" in problem for problem in problems))

        # A quoted governance value replaced by a convenient literal is refused too.
        problems = site.verify_site(site.ROOT, self.revision,
                                    tampered(lambda p: p.replace(
                                        "enforce_admins=false", "enforce_admins=true")
                                        if "enforce_admins=false" in p else
                                        p.replace("enforce_admins=true",
                                                  "enforce_admins=false")))
        self.assertTrue(any("does not quote the recorded value" in problem
                            for problem in problems), problems)

    def test_issue_snapshot_provenance_truncation_and_digest(self):
        issues = [{"number": 3, "title": "third"}, {"number": 1, "title": "first & <b>"}]
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_snapshot(directory, issues, limit=3)
            snapshot = site.load_issue_snapshot(path)
            self.assertEqual([1, 3], [issue["number"] for issue in snapshot["issues"]])
            self.assertEqual(snapshot["as_of"], "2026-12-19T00:00:00Z")
            self.assertEqual(snapshot["requested_limit"], 3)
            self.assertEqual(snapshot["returned_count"], 2)
            self.assertFalse(snapshot["truncated"])
            self.assertFalse(snapshot["commit_derived"])
            self.assertFalse(snapshot["deterministic_for_commit"])
            self.assertEqual(snapshot["sha256"], site.digest_issues(snapshot["issues"]))
            page_dir = Path(directory) / "site"
            site.build(site.ROOT, self.revision, page_dir, issues=snapshot)
            page, embedded = self.build_and_read(page_dir, issues=snapshot)
            self.assertIn("LIVE SNAPSHOT", page)
            self.assertIn("2026-12-19T00:00:00Z", page)
            self.assertIn(snapshot["sha256"], page)
            self.assertIn("first &amp; &lt;b&gt;", page)
            self.assertNotIn("TRUNCATED", page)
            self.assertEqual(embedded["issues"], snapshot)
            self.assertEqual([], site.verify_site(site.ROOT, self.revision, page_dir,
                                                 snapshot_path=path))
            # A second build of the same snapshot is byte-identical: the live part is
            # reproducible from its recorded provenance even though it is not
            # reproducible from the commit alone.
            repeat = Path(directory) / "repeat"
            site.build(site.ROOT, self.revision, repeat, issues=snapshot)
            self.assertEqual((page_dir / "index.html").read_bytes(),
                             (repeat / "index.html").read_bytes())

            # Exactly at the requested limit the list is incomplete and must say so.
            short = site.load_issue_snapshot(
                self.write_snapshot(directory, issues, as_of="2026-12-19T01:02:03Z",
                                    limit=2))
            self.assertTrue(short["truncated"])
            cut_dir = Path(directory) / "truncated"
            site.build(site.ROOT, self.revision, cut_dir, issues=short)
            cut_page = (cut_dir / "index.html").read_text(encoding="utf-8")
            self.assertIn("TRUNCATED", cut_page)
            self.assertIn("LIVE SNAPSHOT", cut_page)

            # Tampered embedded provenance is refused.
            facts = json.loads((cut_dir / "status.json").read_text(encoding="utf-8"))
            facts["issues"]["truncated"] = False
            facts["issues"]["sha256"] = "0" * 64
            (cut_dir / "status.json").write_text(
                json.dumps(facts, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            problems = site.verify_site(site.ROOT, self.revision, cut_dir)
            self.assertTrue(any("digest does not recompute" in problem
                                for problem in problems), problems)
            self.assertTrue(any("truncation" in problem for problem in problems))

    def test_issue_snapshot_without_provenance_is_refused(self):
        issues = [{"number": 1, "title": "first"}]
        with tempfile.TemporaryDirectory() as directory:
            bare = Path(directory) / "bare.json"
            bare.write_text(json.dumps(issues), encoding="utf-8")
            with self.assertRaises(ValueError):
                site.load_issue_snapshot(bare)
            with self.assertRaises(ValueError):
                site.load_issue_snapshot(bare, as_of="19 December 2026")
            with self.assertRaises(ValueError):
                site.load_issue_snapshot(bare, as_of="2026-12-19T00:00:00Z")
            loaded = site.load_issue_snapshot(bare, as_of="2026-12-19T00:00:00Z", limit=200)
            self.assertEqual(1, len(loaded["issues"]))
            self.assertTrue(loaded["as_of"])
            partial = Path(directory) / "partial.json"
            partial.write_text(json.dumps({"as_of": "2026-12-19T00:00:00Z",
                                          "issues": issues}), encoding="utf-8")
            with self.assertRaises(ValueError):
                site.load_issue_snapshot(partial)
            for payload in (json.dumps({"number": 1}), json.dumps("nope"),
                            json.dumps([{"number": "1", "title": "x"}]),
                            json.dumps([{"number": True, "title": "x"}])):
                bad = Path(directory) / "bad.json"
                bad.write_text(payload, encoding="utf-8")
                with self.assertRaises(ValueError):
                    site.load_issue_snapshot(bad, as_of="2026-12-19T00:00:00Z", limit=5)

    def test_without_issue_snapshot_site_points_to_live_tracker(self):
        page, embedded = self.build_and_read(self.tempdir())
        self.assertIn("github.com/zarc-labs/OAIF/issues", page)
        self.assertNotIn("snapshotted at publish time", page)
        self.assertNotIn("LIVE SNAPSHOT", page)
        self.assertIsNone(embedded["issues"])

    def test_cli_verify_mode_and_argument_guard(self):
        directory = self.tempdir()
        site.build(site.ROOT, self.revision, directory)
        self.assertEqual(0, site.main(["--commit", self.revision, "--verify", directory]))
        with self.assertRaises(ValueError):
            site.main(["--commit", self.revision, "--output", directory,
                       "--verify", directory])
        with self.assertRaises(ValueError):
            site.main(["--commit", self.revision])
        source = Path(directory) / "index.html"
        source.write_text(source.read_text(encoding="utf-8").replace(
            UNAPPROVED, "everything approved", 1), encoding="utf-8")
        with self.assertRaises(SystemExit):
            site.main(["--commit", self.revision, "--verify", directory])

    def test_reject_non_commit_revision(self):
        with self.assertRaises(ValueError):
            site.collect(site.ROOT, "not-a-revision")


if __name__ == "__main__":
    unittest.main()
