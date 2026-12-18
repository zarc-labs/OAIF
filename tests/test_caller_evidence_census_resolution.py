# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Resolution behaviour of the record-type caller-evidence census generator.

``governance/record-type-caller-evidence-2026-12-17.json`` binds two different
downstream commits, one per repository, because the two downstream repositories
do not share a tip. A single shared ``--ref`` therefore cannot re-derive a
recorded snapshot. These tests exercise the per-repository resolution that makes
such a snapshot re-verifiable, against throwaway Git repositories created inside
the test. Nothing here reads or writes a sibling product checkout, and no
committed evidence artifact is modified.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]

from governance import caller_evidence_census as census  # noqa: E402

ARTIFACT = ROOT / "governance/record-type-caller-evidence-2026-12-17.json"
HEX40 = re.compile(r"^[0-9a-f]{40}$")
IDENTITY = {"GIT_AUTHOR_NAME": "oaif-test", "GIT_AUTHOR_EMAIL": "oaif-test@example.invalid",
            "GIT_COMMITTER_NAME": "oaif-test", "GIT_COMMITTER_EMAIL": "oaif-test@example.invalid"}
IDENTITY_ENV = dict(os.environ, **IDENTITY)


def run_git(repository, *args, env=None):
    return subprocess.check_output(["git", "-C", str(repository), *args],
                                   stderr=subprocess.DEVNULL, env=env)


def make_repository(directory, token, revisions=2):
    """Create a throwaway repository whose history has `revisions` commits."""
    directory.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, **IDENTITY)
    run_git(directory, "init", "-q", "-b", "main", env=env)
    commits = []
    for index in range(revisions):
        (directory / "payload.txt").write_text(f"revision {index} carries {token}\n",
                                               encoding="utf-8")
        run_git(directory, "add", "-A", env=env)
        subprocess.check_call(["git", "-C", str(directory), "-c", "commit.gpgsign=false",
                               "commit", "-q", "-m", f"revision {index}"],
                              env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        commits.append(run_git(directory, "rev-parse", "HEAD", env=env).decode().strip())
    return commits


class CallerEvidenceResolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="oaif-caller-evidence-")
        cls.root = Path(cls.temporary.name)
        cls.zarc_dir = cls.root / "zarc"
        cls.studio_dir = cls.root / "studio"
        cls.zarc_commits = make_repository(cls.zarc_dir, "synthetic.one-to-many-delivery")
        cls.studio_commits = make_repository(cls.studio_dir, "synthetic.one-to-many-delivery")

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def repositories(self):
        return {"zarc-labs/ZARC": self.zarc_dir, "zarc-labs/ZARC-Studio": self.studio_dir}

    def test_each_repository_is_resolved_at_its_own_revision(self):
        zarc = self.zarc_commits[-1]
        studio = self.studio_commits[0]
        report = census.build(self.repositories(),
                              {"zarc-labs/ZARC": zarc, "zarc-labs/ZARC-Studio": studio})
        self.assertEqual(report["sources"]["zarc-labs/ZARC"]["commit"], zarc)
        self.assertEqual(report["sources"]["zarc-labs/ZARC-Studio"]["commit"], studio)
        self.assertNotEqual(zarc, studio)
        # The revision actually resolved is recorded, not an assumed shared ref.
        self.assertEqual(report["sources"]["zarc-labs/ZARC"]["ref"], zarc)
        self.assertEqual(report["sources"]["zarc-labs/ZARC-Studio"]["ref"], studio)
        for row in report["sources"].values():
            self.assertTrue(HEX40.match(row["tree"]))
            self.assertGreater(row["blob_count"], 0)

    def test_a_shared_ref_still_resolves_both_checkouts(self):
        # A clone shares its commit identity, so one ref resolves both checkouts.
        # This is the pre-existing --ref behaviour and must not regress.
        mirror = self.root / "zarc-mirror"
        run_git(self.zarc_dir, "clone", "-q", str(self.zarc_dir), str(mirror), env=IDENTITY_ENV)
        shared = run_git(self.zarc_dir, "rev-parse", "HEAD", env=IDENTITY_ENV).decode().strip()
        report = census.build({"zarc-labs/ZARC": self.zarc_dir, "zarc-labs/ZARC-Studio": mirror},
                              {"zarc-labs/ZARC": shared, "zarc-labs/ZARC-Studio": shared})
        self.assertEqual(report["sources"]["zarc-labs/ZARC"]["commit"], shared)
        self.assertEqual(report["sources"]["zarc-labs/ZARC-Studio"]["commit"], shared)
        self.assertEqual(report["sources"]["zarc-labs/ZARC"]["ref"], shared)

    def test_an_unresolvable_revision_is_refused(self):
        with self.assertRaises(subprocess.CalledProcessError):
            census.build(self.repositories(),
                         {"zarc-labs/ZARC": "0" * 40, "zarc-labs/ZARC-Studio": self.studio_commits[-1]})

    def test_mismatched_repository_and_revision_inputs_are_refused(self):
        with self.assertRaises(ValueError):
            census.build(self.repositories(), {"zarc-labs/ZARC": self.zarc_commits[-1]})
        with self.assertRaises(ValueError):
            census.build({"zarc-labs/ZARC": self.zarc_dir},
                         {"zarc-labs/ZARC": self.zarc_commits[-1],
                          "zarc-labs/ZARC-Studio": self.studio_commits[-1]})

    def test_literal_matches_are_found_in_the_resolved_revision(self):
        needle = "synthetic.one-to-many-delivery"
        found = census.literal_matches(self.zarc_dir, self.zarc_commits[-1], needle)
        self.assertIn("payload.txt", found)
        self.assertTrue(all(isinstance(line, int) and line > 0
                            for lines in found.values() for line in lines))
        self.assertEqual(census.literal_matches(self.zarc_dir, self.zarc_commits[-1],
                                                "oaif.no-such-record-type"), {})

    def run_cli(self, argv):
        with mock.patch.object(sys, "argv", ["caller_evidence_census", *argv]):
            with mock.patch.object(sys.stdout, "write"):
                try:
                    census.main()
                except SystemExit as exit_:
                    return exit_.code
        return 0

    def base_argv(self, extra=()):
        return ["--zarc", str(self.zarc_dir), "--studio", str(self.studio_dir), *extra]

    def test_cli_refuses_a_partial_commit_identity(self):
        for flag in ("--zarc-commit", "--studio-commit"):
            with self.subTest(flag=flag):
                code = self.run_cli(self.base_argv([flag, "abc123"]))
                self.assertEqual(code, 1)

    def test_cli_accepts_a_full_commit_identity_per_repository(self):
        target = self.root / "cli-output.json"
        code = self.run_cli(self.base_argv([
            "--zarc-commit", self.zarc_commits[-1],
            "--studio-commit", self.studio_commits[0],
            "--output", str(target)]))
        self.assertEqual(code, 0)
        report = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(report["schema"], census.SCHEMA)
        self.assertIs(report["normative_admission"], False)
        self.assertEqual(report["status"], "REVIEW_INPUT_ONLY")
        self.assertEqual(report["sources"]["zarc-labs/ZARC"]["commit"], self.zarc_commits[-1])
        self.assertEqual(report["sources"]["zarc-labs/ZARC-Studio"]["commit"],
                         self.studio_commits[0])

    def test_cli_refuses_a_commit_absent_from_the_checkout(self):
        code = self.run_cli(self.base_argv(["--zarc-commit", "0" * 40]))
        self.assertEqual(code, 1)

    def test_recorded_snapshot_binds_two_different_commits(self):
        artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
        sources = artifact["sources"]
        self.assertEqual(set(sources), {"zarc-labs/ZARC", "zarc-labs/ZARC-Studio"})
        for row in sources.values():
            self.assertTrue(HEX40.match(row["commit"]))
        # This is precisely why a single shared --ref cannot re-derive it.
        self.assertNotEqual(sources["zarc-labs/ZARC"]["commit"],
                            sources["zarc-labs/ZARC-Studio"]["commit"])
        self.assertEqual(artifact["summary"]["record_types"], len(artifact["records"]))


if __name__ == "__main__":
    unittest.main()