"""Evidence-retention gates for OAIF-QA-037: the record must equal the workflow, byte for claim.

``governance/evidence-retention.md`` states what the consolidated verdict run retains, where, for
how long, and what is not retained; ``.github/workflows/verify.yml`` is the hosted instruction that
allegedly does it. The risk this suite pins is cross-file incoherence: a retention record that names
an artifact no workflow step produces, promises a window the upload step does not set, claims a
provenance value the freeze record does not hold, or -- the failure this finding actually recorded --
requests a retention the workflow's own permission grant cannot deliver.

Every assertion here is local: a YAML parse plus structural comparison of committed text. Nothing
in this module has executed on a hosted runner, nothing here proves any upload ever succeeded, and
no assertion infers an approval, a review or a release decision; ``release_eligibility`` stays
``BLOCKED`` in the freeze record, which this suite reads rather than restates.
"""
import json
import re
import unittest
from pathlib import Path

import yaml

from oaif.baseline import MANIFEST

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / ".github" / "workflows" / "verify.yml"
RECORD = ROOT / "governance" / "evidence-retention.md"
# Read the manifest path from the module that declares it: tests/test_version_authority.py forbids a test
# module restating the candidate version, which would make this file a second authority for it.
BASELINE = ROOT / MANIFEST

PUBLISH_STEP = "Publish the durable verification evidence"
ARCHIVE_STEP = "Archive the retention contract with the evidence"
PRODUCES_SECTION = "## What the consolidated verdict run produces"
OUTLIVES_SECTION = "## What outlives the artifact window, in the source tree"
NOT_RETAINED_SECTION = "## What is NOT retained"
# Top-level tracked directories: a backticked token whose first segment is one of these is a
# repository-path claim the tree must be able to show.
TOP_DIRS = {".github", "bindings", "conformance", "examples", "governance", "oaif", "research",
            "schemas", "specification", "tests"}
# Scopes the verdict job has no reason to hold; their presence would widen the grant beyond the
# single artifact-upload limb that needs it.
FORBIDDEN_SCOPES = ("checks", "deployments", "discussions", "issues", "packages", "pull-requests",
                    "security-events", "statuses")


def workflow_document():
    return yaml.safe_load(VERIFY.read_text(encoding="utf-8"))


def job_steps():
    return workflow_document()["jobs"]["verify"]["steps"]


def named_step(name):
    hits = [step for step in job_steps() if step.get("name") == name]
    if len(hits) != 1:
        raise AssertionError(f"verify.yml carries {len(hits)} steps named {name!r}, expected exactly 1")
    return hits[0]


def record_text():
    return RECORD.read_text(encoding="utf-8")


def record_section(heading):
    text = record_text()
    if heading not in text:
        raise AssertionError(f"the retention record lost its section {heading!r}")
    body = text.split(heading, 1)[1]
    nxt = body.find("\n## ")
    return body if nxt == -1 else body[:nxt]


def artifact_rows():
    """The {retained file -> producing step name} map the record's table asserts."""
    rows = {}
    for line in record_section(PRODUCES_SECTION).splitlines():
        cells = [cell.strip() for cell in line.split("|")]
        if len(cells) >= 5 and cells[1].startswith("`") and cells[1].endswith("`"):
            artifact = cells[1].strip("`")
            if artifact in rows and rows[artifact] != cells[2]:
                raise AssertionError(f"the record names {artifact!r} produced by two steps")
            rows[artifact] = cells[2]
    return rows


def required_set():
    """The bundle members the assemble step's own manifest refuses to publish without."""
    body = named_step("Assemble the durable verification evidence")["run"]
    block = re.search(r"required = \[([^\]]+)\]", body, re.S)
    if block is None:
        raise AssertionError("the assemble step no longer declares a required evidence set")
    return set(re.findall(r'"([^"]+)"', block.group(1)))


class EvidenceRetention(unittest.TestCase):
    def test_verdict_job_keeps_one_guarded_upload_and_an_always_run_archive(self):
        """The publish limb is one pinned guarded upload, and the contract rides in beside it."""
        steps = job_steps()
        uploads = [step for step in steps
                   if step.get("uses", "").startswith("actions/upload-artifact@")]
        self.assertEqual(len(uploads), 1, "the evidence route must stay one upload, not several")
        upload = uploads[0]
        self.assertEqual(upload.get("name"), PUBLISH_STEP)
        self.assertRegex(upload["uses"].split("@", 1)[1], r"\A[0-9a-f]{40}\Z",
                         "the archive action must be pinned to a commit, never a mutable tag")
        self.assertEqual(upload["if"], "always()",
                         "a red campaign is exactly when the retained evidence is needed")
        options = upload["with"]
        self.assertIsInstance(options["retention-days"], int)
        self.assertTrue(1 <= options["retention-days"] <= 90,
                        "the retention window must be explicit and inside the documented ceiling")
        self.assertEqual(options["if-no-files-found"], "error",
                         "an empty evidence bundle has to fail the run, not warn")
        self.assertIn("runner.temp", options["path"])
        archive = named_step(ARCHIVE_STEP)
        self.assertEqual(archive["if"], "always()",
                         "the retention contract must survive a failed leg like the bundle does")
        self.assertIn('cp governance/evidence-retention.md "$OAIF_EVIDENCE/evidence-retention.md"',
                      archive["run"], "the archive step no longer copies the record into the bundle")
        self.assertIn('test -s "$OAIF_EVIDENCE/evidence-retention.md"', archive["run"],
                      "the archive step no longer refuses a bundle without its contract")
        self.assertLess(steps.index(archive), steps.index(upload),
                        "the contract must be in the directory before the directory is uploaded")

    def test_record_artifact_rows_resolve_to_workflow_steps(self):
        """Every retained file the record names is written, somewhere, by a step that exists."""
        rows = artifact_rows()
        expected = required_set() | {"unittest-discover.log.raw", "evidence-manifest.json",
                                     "evidence-retention.md"}
        self.assertEqual(set(rows), expected,
                         "the record's retained set and the workflow's bundle members disagree")
        step_names = [step.get("name") for step in job_steps()]
        for artifact, producer in sorted(rows.items()):
            with self.subTest(artifact=artifact):
                self.assertIn(producer, step_names,
                              f"the record names step {producer!r}, which verify.yml does not carry")
                self.assertIn(artifact, named_step(producer)["run"],
                              f"step {producer!r} never writes {artifact!r}")

    def test_record_retention_terms_match_the_workflow_grant(self):
        """Window, artifact name and permission grant: the record promises, the workflow delivers."""
        upload = named_step(PUBLISH_STEP)
        record = record_text()
        claimed_name = re.search(r"- Artifact name: `([^`]+)`", record)
        self.assertIsNotNone(claimed_name, "the record no longer states the artifact name")
        self.assertEqual(claimed_name.group(1), upload["with"]["name"],
                         "the record names an artifact the upload step does not publish")
        claimed_days = re.search(r"Retention window: (\d+) days", record)
        self.assertIsNotNone(claimed_days, "the record no longer states the retention window")
        self.assertEqual(int(claimed_days.group(1)), upload["with"]["retention-days"],
                         "the record's window and the upload step's retention-days disagree")
        self.assertIn(f"retention-days: {claimed_days.group(1)}", VERIFY.read_text(encoding="utf-8"))
        permissions = workflow_document()["permissions"]
        self.assertEqual(permissions.get("actions"), "write",
                         "the upload limb asks for retention the grant cannot deliver (OAIF-QA-037)")
        self.assertEqual(permissions.get("contents"), "read")
        for scope in FORBIDDEN_SCOPES:
            self.assertNotIn(scope, permissions,
                             f"the verdict job holds a write scope no step needs: {scope}")
        self.assertIsNone(workflow_document()["jobs"]["verify"].get("permissions"),
                          "a job-level block would silently override the pinned workflow grant")
        self.assertIn("`actions: write`", record,
                      "the record no longer names the grant the archive limb depends on")

    def test_record_provenance_rows_equal_the_freeze_record(self):
        """The retained-after-expiry claims are exactly the fields the freeze record carries."""
        fields = {}
        for line in record_section(OUTLIVES_SECTION).splitlines():
            cells = [cell.strip() for cell in line.split("|")]
            if len(cells) >= 4 and cells[1].startswith("`") and cells[1].endswith("`"):
                fields[cells[1].strip("`")] = cells[2]
        frozen = json.loads(BASELINE.read_text(encoding="utf-8"))
        for field in ("last_settled_verdict_run", "last_settled_verdict_tests",
                      "last_settled_verdict_revision"):
            with self.subTest(field=field):
                self.assertIn(field, fields, f"the record stopped citing {field}")
                self.assertEqual(fields[field], "See freeze manifest",
                                 f"the record duplicated {field} instead of deferring to its authority")
                self.assertIn(field, frozen)
                if field.endswith("revision"):
                    self.assertRegex(frozen[field], r"^[0-9a-f]{40}$")
                else:
                    self.assertIs(type(frozen[field]), int)
                    self.assertGreater(frozen[field], 0)
        self.assertEqual(set(fields), {"last_settled_verdict_run", "last_settled_verdict_tests",
                                       "last_settled_verdict_revision"},
                         "the record claims a freeze field it does not quote from the record")
        # Negative control: a run id adjacent to the settled one is absent, so the equality above
        # is a real lookup against the freeze record and not a substring accident.
        self.assertNotIn("50559998391", record_section(OUTLIVES_SECTION))

    def test_record_states_the_not_retained_half_and_the_host_limit(self):
        """The honest half is mandatory prose: expiry is asserted, approval never is."""
        section = record_section(NOT_RETAINED_SECTION)
        self.assertIn("pip-freeze.txt", section,
                      "the record stopped naming the resolved environment as expiring evidence")
        for phrase in ("Nothing mirrors them", "there is no bucket, external"):
            self.assertIn(phrase, section,
                          f"the not-retained section no longer states {phrase!r}")
        self.assertIn("This campaign never executed", record_text(),
                      "the record lost the statement that no hosted runner produced these claims")
        record = record_text()
        self.assertIn("release_eligibility", record)
        self.assertIn("BLOCKED", record,
                      "the record stopped deferring eligibility to the freeze record")
        self.assertIn("not an approval", record_text().lower())

    def test_record_names_only_paths_and_urls_the_tree_can_show(self):
        """No invented store: every path claim resolves in the tree, every URL stays on this repo."""
        record = record_text()
        checked = []
        for token in re.findall(r"`([^`\n]+)`", record):
            first = token.split("/", 1)[0]
            if first in TOP_DIRS:
                with self.subTest(path=token):
                    checked.append(token)
                    self.assertTrue((ROOT / token).is_file(),
                                    f"the record cites {token!r}, which this tree does not carry")
        self.assertGreaterEqual(len(checked), 3, "the path scan above inspected nothing real")
        urls = re.findall(r"\w[\w+.-]*://\S+", record)
        self.assertGreaterEqual(len(urls), 1, "the record is expected to link the settled run once")
        for url in urls:
            with self.subTest(url=url):
                self.assertTrue(url.startswith("https://github.com/zarc-labs/OAIF"),
                                f"the record points at an endpoint outside this repository: {url}")
        for invented in ("s3://", "gs://", "azure"):
            self.assertNotIn(invented, record.lower(),
                             "the record names an external store the repository does not operate")


if __name__ == "__main__":
    unittest.main()
