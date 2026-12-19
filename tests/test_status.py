"""The published status record and Pages surface must be derived state asserting no approval."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from posixpath import dirname, join, normpath

import yaml

from oaif import __version__, status
from oaif.catalog import ALL_PROFILES, PROFILE_GROUPS
from oaif.catalog import summary as catalog_summary
from oaif.contract import ROOT, InvalidContract, canonical

COMMIT = "0123456789abcdef0123456789abcdef01234567"
LINK_RX = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
RECORD_SHAPE = ("bindings", "candidate_state", "candidate_version", "commit",
                "document_citations", "format", "gates", "oaif_version", "profiles",
                "published", "statements", "this_record")
# A published record may report a status the repository already carries. It must never
# state a governance outcome that no human or body has decided.
CLAIMS = {"APPROVED", "APPROVE", "GRANTED", "ACCEPTED", "ACCEPT", "CERTIFIED", "CERTIFY",
          "QUALIFIED", "CONFORMANT", "COMPLIANT", "REVIEWED", "AUTHORIZED", "AUTHORISED",
          "ADMITTED", "ADOPTED", "PASSED", "SUCCESSFUL", "RELEASED", "SHIPPED", "YES", "OK"}
SECRET_SHAPES = (b"-----BEGIN", b"ghp_", b"github_pat_", b"gho_", b"xox", b"Authorization: Bearer")


def string_values(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from string_values(value)
    elif isinstance(node, list):
        for value in node:
            yield from string_values(value)


class StatusRecordChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.files = status.build(COMMIT)
        cls.gates = json.loads((ROOT / "governance" / "release-gates.json").read_text(encoding="utf-8"))
        cls.paths = {item["path"]: item for item in cls.record["published"]["files"]}

    def test_record_is_derived_from_committed_state(self):
        self.assertEqual(self.record["oaif_version"], __version__)
        self.assertEqual(self.record["candidate_version"], self.gates["candidate_version"])
        self.assertEqual(self.record["candidate_state"], self.gates["status"])
        self.assertEqual(self.record["gates"], self.gates["gates"])
        self.assertEqual(self.record["commit"], COMMIT)
        self.assertEqual(self.record["format"], status.SITE_FORMAT)

    def test_profile_and_catalog_counts_match_the_checker(self):
        profiles = self.record["profiles"]
        self.assertEqual(profiles["group_counts"], {k: len(v) for k, v in PROFILE_GROUPS.items()})
        self.assertEqual(profiles["groups"], {k: sorted(v) for k, v in PROFILE_GROUPS.items()})
        self.assertEqual(profiles["total"], len(ALL_PROFILES))
        self.assertEqual(sum(profiles["group_counts"].values()), len(ALL_PROFILES))
        summary = catalog_summary()
        for key in ("catalog_entries", "executable_slices", "planned_not_tested",
                    "fully_qualified", "completion", "qualification"):
            self.assertEqual(self.record["bindings"][key], summary[key])
        self.assertEqual(self.record["bindings"]["unqualified_entries"], len(summary["unqualified_ids"]))

    def test_unresolved_gate_values_pass_through_verbatim(self):
        source = self.gates["gates"]
        open_values = sorted({value for value in source.values() if value.startswith("NOT_")})
        payload = json.dumps(self.record, sort_keys=True)
        for value in open_values:
            with self.subTest(gate=value):
                self.assertIn(f'"{value}"', payload)
        self.assertEqual(sorted({value for value in self.record["gates"].values() if value.startswith("NOT_")}),
                         open_values, "the published record must not hide an unresolved gate")
        for key, value in source.items():
            self.assertEqual(self.record["gates"][key], value)

    def test_no_recorded_field_asserts_approval_or_acceptance(self):
        # Anything this generator states itself must read as an unresolved candidate state.
        # Governance values are only ever a verbatim copy of the committed gate record, so a
        # future decision belongs to that record and is never invented, softened or implied here.
        derived = {key: value for key, value in self.record.items()
                   if key not in ("gates", "candidate_state", "candidate_version")}
        for value in string_values(derived):
            with self.subTest(value=value[:70]):
                self.assertNotIn(value.strip().upper(), CLAIMS)
        self.assertEqual(self.record["gates"], self.gates["gates"])
        self.assertEqual(self.record["candidate_state"], self.gates["status"])
        self.assertEqual(self.record["this_record"]["human_decision"], "NONE_RECORDED")
        self.assertEqual(self.record["this_record"]["records_no"], list(status.NOT_ASSERTED))
        self.assertEqual(self.record["this_record"]["verification_verdict"], "NOT_EVALUATED_BY_THIS_RECORD")

    def test_declared_schema_identities_are_backed_by_published_paths(self):
        base = status.PAGES_BASE_URL + "/"
        declared = {}
        for name in sorted(os.listdir(ROOT / "schemas")):
            if not name.endswith(".json"):
                continue
            artifact_id = json.loads((ROOT / "schemas" / name).read_text(encoding="utf-8")).get("$id")
            if isinstance(artifact_id, str) and artifact_id:
                declared[name] = artifact_id
        self.assertTrue(declared)
        for name, artifact_id in declared.items():
            with self.subTest(schema=name):
                self.assertTrue(artifact_id.startswith(base), artifact_id)
                raw = (ROOT / "schemas" / name).read_bytes()
                item = self.paths[artifact_id[len(base):]]
                self.assertEqual(item["source"], f"schemas/{name}")
                self.assertEqual(item["canonical_id"], artifact_id)
                self.assertEqual(item["sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(item["bytes"], len(raw))
                self.assertIn((item["path"], raw), self.files)
        self.assertEqual(len(declared), len(self.record["published"]["canonical_schema_ids"]))
        self.assertEqual(set(declared.values()), set(self.record["published"]["canonical_schema_ids"]))
        self.assertEqual([name for name in os.listdir(ROOT / "schemas") if (ROOT / "schemas" / name).is_dir()],
                         [], "every canonical identity path must be generated, not copied from the tree")

    def test_surface_publishes_the_specification_and_nothing_secret_shaped(self):
        self.assertTrue(all((ROOT / item["source"]).is_file() for item in self.record["published"]["files"]))
        blobs = dict(self.files)
        for item in self.record["published"]["files"]:
            parts = item["path"].split("/")
            self.assertFalse(item["path"].startswith("/"))
            self.assertNotIn("..", parts)
            self.assertFalse([part for part in parts if part.startswith(".")])
            raw = blobs[item["path"]]
            self.assertEqual(item["sha256"], hashlib.sha256(raw).hexdigest())
            for shape in SECRET_SHAPES:
                self.assertNotIn(shape, raw)
        spec = {item["source"] for item in self.record["published"]["files"]
                if item["source"].startswith("specification/")}
        self.assertEqual(spec, {f"specification/{n}" for n in sorted(os.listdir(ROOT / "specification"))})

    def test_every_published_document_citation_is_published_or_recorded(self):
        sources = {item["source"] for item in self.record["published"]["files"]}
        recorded = {(c["cited_from"], c["citation"]) for c in self.record["document_citations"]["not_published"]}
        for item in self.record["published"]["files"]:
            if not item["source"].endswith(".md"):
                continue
            text = (ROOT / item["source"]).read_text(encoding="utf-8")
            for target in LINK_RX.findall(text):
                if "://" in target or target.startswith(("#", "/", "mailto:", "data:")):
                    continue
                bare = target.split("#", 1)[0].split("?", 1)[0]
                if not bare:
                    continue
                rel = normpath(join(dirname(item["path"]), bare))
                if rel.startswith(".."):
                    continue
                if (item["path"], rel) in recorded:
                    continue
                self.assertIn(rel, sources, f"{item['source']}: cited {rel} is neither published nor recorded")

    def test_record_shape_and_serialisation_are_stable(self):
        self.assertEqual(tuple(sorted(self.record)), RECORD_SHAPE)
        self.assertEqual(sorted(self.record["published"]),
                         ["base_url", "canonical_schema_ids", "file_count", "files", "status_path", "total_bytes"])
        for item in self.record["published"]["files"]:
            self.assertTrue({"bytes", "path", "sha256", "source"} <= set(item))
            self.assertEqual(set(item) - {"canonical_id"}, {"bytes", "path", "sha256", "source"})
        self.assertEqual(self.record["published"]["file_count"], len(self.record["published"]["files"]))
        self.assertEqual(self.record["published"]["status_path"], "status.json")
        again, files = status.build(COMMIT)
        self.assertEqual(canonical(again), canonical(self.record))
        self.assertEqual(files, self.files)
        self.assertEqual(files[-1][0], "status.json")
        payload = files[-1][1]
        self.assertTrue(payload.endswith(b"\n") and not payload.endswith(b"\n\n"))
        self.assertEqual(json.loads(payload.decode("utf-8")), self.record)
        self.assertEqual(payload, canonical(self.record) + b"\n")

    def test_refuses_a_revision_that_is_not_an_object_id(self):
        for bad in ("", "abc123", COMMIT.upper(), COMMIT[:-1], "g" * 40, None, 12):
            with self.subTest(commit=bad):
                with self.assertRaises(InvalidContract):
                    status.build(bad)

    def test_site_writes_are_exact_and_refuse_anything_else(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "site"
            status.write_site(site, self.files)
            self.assertEqual(status.verify_site(site, self.record, self.files), len(self.files))
            (site / "status.json").write_bytes(b"{}")
            with self.assertRaises(InvalidContract):
                status.verify_site(site, self.record, self.files)
            (site / "status.json").write_bytes(canonical(self.record) + b"\n")
            (site / "extra.txt").write_bytes(b"x")
            with self.assertRaises(InvalidContract):
                status.verify_site(site, self.record, self.files)
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "site"
            site.mkdir()
            (site / "leftover").write_bytes(b"x")
            with self.assertRaises(InvalidContract):
                status.write_site(site, self.files)
        with self.assertRaises(InvalidContract):
            status.write_site(ROOT / "_site", self.files)
        self.assertFalse((ROOT / "_site").exists())


class StatusCliChecks(unittest.TestCase):
    """The workflow calls this module directly; the CLI form is the published mechanism."""

    def run_cli(self, *args, **kwargs):
        return subprocess.run([sys.executable, "-m", "oaif.status", *args], cwd=ROOT,
                              capture_output=True, text=True, timeout=180, **kwargs)

    def test_cli_builds_checks_and_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = str(Path(tmp) / "site")
            built = self.run_cli("--commit", COMMIT, "--site", site)
            self.assertEqual(built.returncode, 0, built.stderr)
            self.assertIn("OAIF surface built", built.stdout)
            checked = self.run_cli("--commit", COMMIT, "--check-site", site)
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertIn("OAIF surface verified", checked.stdout)
            self.assertTrue(Path(site, "status.json").is_file())
            self.assertTrue(Path(site, "schemas", "2", "interface.schema.json").is_file())
            (Path(site) / "status.json").write_text("{}", encoding="utf-8")
            drifted = self.run_cli("--commit", COMMIT, "--check-site", site)
            self.assertEqual(drifted.returncode, 2)
            self.assertIn("refused", drifted.stderr)
        printed = self.run_cli("--commit", COMMIT)
        self.assertEqual(printed.returncode, 0, printed.stderr)
        emitted = json.loads(printed.stdout)
        self.assertEqual(emitted["commit"], COMMIT)
        self.assertEqual(emitted["oaif_version"], __version__)
        self.assertEqual(emitted["gates"], json.loads(
            (ROOT / "governance" / "release-gates.json").read_text(encoding="utf-8"))["gates"])
        bad = self.run_cli("--commit", "not-a-revision")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("refused", bad.stderr)


class PublishWorkflowChecks(unittest.TestCase):
    """The publishing workflow must stay the only route to the published surface."""

    @classmethod
    def setUpClass(cls):
        cls.workflow = yaml.safe_load((ROOT / ".github" / "workflows" / "publish.yml").read_text(encoding="utf-8"))
        cls.verify = yaml.safe_load((ROOT / ".github" / "workflows" / "verify.yml").read_text(encoding="utf-8"))

    @staticmethod
    def triggers(workflow):
        # YAML 1.1 resolves the bare key `on` to boolean True; both spellings are accepted.
        return workflow["on"] if "on" in workflow else workflow[True]

    def test_required_verdict_job_is_untouched(self):
        self.assertEqual([job["name"] for job in self.verify["jobs"].values()],
                         ["Required consolidated verification verdict"])

    def test_triggers_permissions_and_concurrency(self):
        events = self.triggers(self.workflow)
        self.assertEqual(sorted(str(key) for key in events), ["push", "workflow_dispatch"])
        self.assertEqual(events["push"]["branches"], ["main"])
        self.assertEqual(self.workflow["permissions"],
                         {"contents": "read", "id-token": "write", "pages": "write"})
        self.assertTrue(self.workflow["concurrency"]["group"].endswith("${{ github.ref }}"))
        self.assertIs(self.workflow["concurrency"]["cancel-in-progress"], False)

    def test_build_and_deploy_use_the_generator_and_the_pages_actions(self):
        jobs = self.workflow["jobs"]
        self.assertEqual(sorted(jobs), ["build", "deploy"])
        run = " ".join(step.get("run", "") for step in jobs["build"]["steps"])
        self.assertIn("python -m oaif.status", run)
        self.assertIn("--check-site", run)
        uses = [step["uses"] for job in jobs.values() for step in job["steps"] if "uses" in step]
        self.assertTrue([use for use in uses if use.startswith("actions/upload-pages-artifact@")])
        self.assertTrue([use for use in uses if use.startswith("actions/deploy-pages@")])
        for use in uses:
            self.assertRegex(use.split("@", 1)[1], r"\A[0-9a-f]{40}\Z")
        self.assertEqual(jobs["deploy"]["environment"]["name"], "github-pages")
        self.assertEqual(jobs["deploy"]["needs"], "build")
        for job in jobs.values():
            self.assertEqual(job["if"], "github.ref == 'refs/heads/main'")
        self.assertTrue([step for step in jobs["build"]["steps"]
                         if "persist-credentials: false" in yaml.safe_dump(step)])

    def test_exactly_one_uploaded_surface_and_it_is_not_the_repository(self):
        uploads = [step["with"]["path"] for job in self.workflow["jobs"].values()
                   for step in job["steps"] if step.get("uses", "").startswith("actions/upload-pages-artifact")]
        self.assertEqual(len(uploads), 1)
        self.assertNotIn(uploads[0], (".", "./", "", "schemas", "specification"))
        self.assertIn("SITE", uploads[0].upper())


if __name__ == "__main__":
    unittest.main()
