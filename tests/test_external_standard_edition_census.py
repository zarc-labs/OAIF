# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Gate the IEEE 754 edition census (OAIF-S12) against the live tree and the freeze pins.

Only IEEE 754-2008 was cited anywhere in this repository; ``754-2019`` produced 0 hits
tree-wide, and the 2019 edition supersedes 2008. The 2008 citation sits in
``specifications/draft-numeric-semantics.md``, the six ``test-vectors/d03-*.json`` fixtures
and ``conformance/check-numeric-semantics-vectors.mjs`` -- all of which are either
byte-frozen by ``governance/semantic-release-scope-review.json`` or outside this track's
edit scope, so the correction cannot be made in place. It is made in a non-frozen successor
document (``specifications/draft-floating-point-model.md``) and recorded per artifact here.

The gate is a census, not a checklist: the citation set is recomputed from the tracked tree
over ``census_scope`` every run, so an artifact that cites an edition without being recorded
fails, and a record naming an artifact that no longer cites either fails too. Freeze status
is re-derived from the release-scope register rather than trusted from the census, so the
census can never claim a frozen artifact is editable -- or claim to have edited one.
"""
import hashlib
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CENSUS = "governance/external-standard-edition-census.json"
SCOPE_REGISTER = "governance/semantic-release-scope-review.json"
EDITION = re.compile(r"754-(\d{4})")
CLAUSE = re.compile(r"\b5\.12\.13\b")


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(ROOT), *args])


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def tracked_files(prefixes):
    """Staged blob content for every tracked file under the census scope.

    Resolved through the index rather than HEAD, so the census describes exactly what a
    commit of this tree contains -- the same convention
    ``tests/test_local_tree_disposition_semantics.py`` uses.
    """
    out = {}
    for record in git("ls-files", "-s", "-z").split(b"\0"):
        if not record:
            continue
        metadata, path = record.split(b"\t", 1)
        stage_blob = metadata.split()[1].decode("ascii")
        posix = path.decode("utf-8", "surrogateescape").replace("\\", "/")
        if posix.split("/", 1)[0] in prefixes:
            out[posix] = git("cat-file", "blob", stage_blob)
    return out


def census_of(files):
    """path -> (editions cited, clause forms cited), recomputed from the tree."""
    measured = {}
    for path, data in sorted(files.items()):
        text = data.decode("utf-8", "replace")
        editions = sorted({"754-" + m for m in EDITION.findall(text)})
        clauses = sorted(set(CLAUSE.findall(text)))
        if editions or clauses:
            measured[path] = (editions, ["5.12.13"] if clauses else [])
    return measured


def frozen_paths(files):
    """Paths whose HEAD bytes still equal a release-scope register pin."""
    register = load(SCOPE_REGISTER)
    frozen = {}
    for artifact in register["artifacts"]:
        path = artifact["path"]
        if path in files and blob_sha(files[path]) == artifact["git_blob"]:
            frozen[path] = artifact["git_blob"]
    return frozen


def blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def validate(census, measured, frozen):
    """Return every way the recorded census can disagree with the tree."""
    errors = []
    if census["schema"] != "oaif.external-standard-edition-review/1":
        errors.append("unexpected census schema")
    if census.get("normative_admission") is not False:
        errors.append("the census must not claim normative admission")
    if census.get("compliance_claimed") is not False:
        errors.append("the census must not claim compliance with any IEEE 754 edition")
    current = census["editions"]["current"]["identifier"]
    historical = census["editions"]["historical"]["identifier"]
    if current != "IEEE Std 754-2019" or historical != "IEEE Std 754-2008":
        errors.append("edition identities drifted from the recorded supersession")
    if "NOT VERIFIED" not in census["clause_mapping"]["754-2019"]:
        errors.append("the 2019 clause mapping must keep stating that it is unverified")
    recorded = {row["path"] for row in census["artifacts"]}
    for path in sorted(recorded - set(measured)):
        errors.append(f"recorded artifact cites neither edition any more: {path}")
    for path in sorted(set(measured) - recorded):
        errors.append(f"artifact cites an IEEE 754 edition but is not recorded: {path}")
    for row in census["artifacts"]:
        path = row["path"]
        if path not in measured:
            continue
        editions, clauses = measured[path]
        for edition in row["editions_cited_at_authoring"]:
            if edition not in {"754-2008", "754-2019"}:
                errors.append(f"{path}: unknown edition {edition}")
        if not row["authored_against"].strip():
            errors.append(f"{path}: no edition recorded as the authoring basis")
        if not row["successor_action"].strip():
            errors.append(f"{path}: frozen-or-uneditable artifact without a successor action")
        if row.get("byte_frozen_at_authoring") and path not in frozen:
            errors.append(f"{path}: recorded as byte-frozen but no release-scope pin matches")
        if path in frozen and row["editable_by_this_wave"]:
            errors.append(f"{path}: claims editability while pinned byte-for-byte")
        if not row["editable_by_this_wave"] and not row["position"].strip():
            errors.append(f"{path}: uneditable row must state its position")
    return errors


class ExternalStandardEditionCensusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.census = load(CENSUS)
        cls.scope = tuple(cls.census["census_scope"])
        cls.files = tracked_files(cls.scope)
        cls.measured = census_of(cls.files)
        cls.frozen = frozen_paths(cls.files)
        cls.errors = validate(cls.census, cls.measured, cls.frozen)

    def test_census_scope_actually_finds_the_family(self):
        self.assertTrue(self.measured, "the census sweep found no IEEE 754 citation at all; "
                                       "the scope or the matcher is broken")
        self.assertIn("specifications/draft-numeric-semantics.md", self.measured,
                      "the frozen D03 draft stopped being detected: the matcher regressed")

    def test_census_agrees_with_the_tree(self):
        self.assertEqual(self.errors, [], "edition census defects:\n" + "\n".join(self.errors))

    def test_the_2019_edition_is_now_cited_by_a_live_non_frozen_document(self):
        citing = sorted(p for p, (editions, _) in self.measured.items() if "754-2019" in editions)
        self.assertTrue(citing, "no artifact in the census scope cites IEEE 754-2019; the "
                                 "OAIF-S12 fix did not land")
        live = [p for p in citing if p not in self.frozen]
        self.assertTrue(live, "754-2019 is cited only by byte-frozen artifacts, so the "
                              "citation is not reachable in a live document")
        self.assertIn("specifications/draft-floating-point-model.md", live)

    def test_frozen_artifacts_still_read_2008_and_are_declared_as_such(self):
        """The honest residue: freezing means the correction is deferred, not done."""
        frozen_2008 = sorted(p for p in self.frozen
                             if "754-2008" in self.measured.get(p, ([], []))[0])
        self.assertTrue(frozen_2008, "no pinned artifact cites 754-2008; the residue claim "
                                     "in this register would be false")
        for path in frozen_2008:
            row = next(r for r in self.census["artifacts"] if r["path"] == path)
            self.assertFalse(row["editable_by_this_wave"], path)
            self.assertIn("754-2008", row["authored_against"])
        self.assertTrue(any("d03" in row["path"] and "754-2019" not in row["editions_cited_at_authoring"]
                            for row in self.census["artifacts"]),
                        "the census no longer records any D03 artifact as 2008-only, so the "
                        "-v2 successor family this register asks for has no basis")

    def test_census_hands_the_executable_surface_to_the_numeric_oracle_track(self):
        owners = " ".join(row["successor_action"] for row in self.census["artifacts"])
        self.assertIn("numeric-oracle", owners)
        for row in self.census["artifacts"]:
            if row["path"].startswith(("conformance/", "test-vectors/")):
                self.assertFalse(row["editable_by_this_wave"],
                                 row["path"] + " is outside this track's edit scope")

    def test_positive_control_a_record_that_disagrees_with_the_tree_fails(self):
        broken = json.loads(json.dumps(self.census))
        broken["artifacts"][0]["path"] = "specifications/this_draft_does_not_exist.md"
        self.assertTrue(validate(broken, self.measured, self.frozen))
        silent = json.loads(json.dumps(self.census))
        for row in silent["artifacts"]:
            row["editions_cited_at_authoring"] = ["754-2019"]
        # Removing a recorded artifact that does cite 2008 must be caught by the census.
        dropped = json.loads(json.dumps(self.census))
        dropped["artifacts"] = [r for r in dropped["artifacts"]
                                if r["path"] != "specifications/draft-numeric-semantics.md"]
        self.assertIn("artifact cites an IEEE 754 edition but is not recorded: "
                      "specifications/draft-numeric-semantics.md",
                      validate(dropped, self.measured, self.frozen))
        lying = json.loads(json.dumps(self.census))
        for row in lying["artifacts"]:
            if row["path"] in self.frozen:
                row["editable_by_this_wave"] = True
        self.assertTrue(any("claims editability while pinned" in e
                            for e in validate(lying, self.measured, self.frozen)))


if __name__ == "__main__":
    unittest.main()
