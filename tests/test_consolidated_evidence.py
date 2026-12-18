# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Validate pinned candidate evidence index without claiming verification closure."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "requirements/draft-increment-01"


class ConsolidatedEvidenceTests(unittest.TestCase):
    def test_pinned_index(self):
        def read(name):
            return json.loads((BASE / name).read_text(encoding="utf-8"))
        q = read("candidates.json")
        a = read("alignment.json")
        e = read("review-evidence-index.json")
        self.assertEqual(e["status"], "REVIEW_ONLY")
        self.assertIs(e["normative_admission"], False)
        rows = {r["requirement"]: r for r in e["rows"]}
        self.assertEqual(len(rows), len(e["rows"]))
        self.assertEqual(set(rows), {r["id"] for r in q["records"]})
        aligned = {r["requirement"]: r for r in a["rows"]}
        allowed = {"PARTIAL_REVIEW_ARTIFACT", "RESEARCH_LEAD_ONLY",
                   "EXTERNAL_OR_APPROVAL_GATE", "NO_SPECIFIC_DESIGN_LINK_YET"}
        for r in q["records"]:
            row = rows[r["id"]]
            self.assertEqual(row["target"], r["target"])
            self.assertEqual(row["acceptance"], r["acceptance"])
            self.assertEqual(row["method"], r["method"])
            self.assertEqual(row["needs"], aligned[r["id"]]["needs"])
            self.assertEqual(row["clause"], aligned[r["id"]]["clause"])
            self.assertEqual(row["evidence_state"], "NOT_VERIFIED")
            self.assertIn(row["disposition"], allowed)
            self.assertTrue(row["remaining"].strip())
            self.assertEqual(bool(row["related_design"]),
                             row["disposition"] != "NO_SPECIFIC_DESIGN_LINK_YET")

    def test_source_pins(self):
        e = json.loads((BASE / "review-evidence-index.json").read_text(encoding="utf-8"))
        # Shallow CI checkout can lack the historical commit. Compare against
        # exact tracked current blob IDs instead; changed inputs require review.
        raw = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-s", "-z"])
        tracked = {}
        for record in raw.split(b"\0"):
            if record:
                metadata, path = record.split(b"\t", 1)
                mode, blob, stage = metadata.split()
                self.assertEqual(stage, b"0")
                tracked[path.decode("utf-8")] = blob.decode("ascii")
        for row in e["rows"]:
            for link in row["related_design"] + row["related_tests"]:
                path = link["path"]
                historical = link["git_blob"]
                current = tracked.get(path)
                # The owner-approved licensing transition changed one policy test,
                # not the historical review evidence. Reproduce the original pin
                # and require the exact reviewed successor; all other drift fails.
                if (path, historical) == (
                    "tests/test_admission_readiness.py",
                    "314245f3ed1ff612898e0dd508f15dc8f69f2ef7",
                ):
                    original = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        "850356c156905d2126c035e68649ca52864d4c2b:" + path,
                    ]).decode().strip()
                    self.assertEqual(original, historical)
                    # Reviewed successor 06a2fab (licensing transition), then
                    # the portability fix wave added explicit UTF-8 fixture
                    # reads (encoding="utf-8"), moving the blob to 03afc02.
                    self.assertEqual(current, "03afc0266b9dba049e112d5493bcd2e92761e7fa", path)
                elif (path, historical) in {
                    ("conformance/run_review.py", "c25431193bf8891032fabb46a953357368beef73"),
                    ("tests/test_review_conformance_runner.py", "fa9a150d6bf4751b3c7a52bc04dc365399c58bdf"),
                }:
                    # Reviewed successor chain: run_review.py moved from
                    # 8a918dd to 2b3e0a2 in the portability fix wave (explicit
                    # UTF-8 read + LF-canonical report write), then to 57c1fca
                    # with review-archive member path validation, then to
                    # e306cda when the standards wave (f334a15, issues
                    # #56-#59) routed the numeric-semantics/observation-stream profile tests, then to
                    # c1a69bd when the 2026-12-18 codename cutover renamed those
                    # three review-check labels and their test modules to the
                    # semantic names; the runner
                    # test was not touched by the later waves and keeps its
                    # successor.
                    successors = {
                        "conformance/run_review.py": "c1a69bd495477ee915774cd825e2310f19fc9661",
                        "tests/test_review_conformance_runner.py": "d80c659d99327d45f4145f9029fd035e85d8bd85",
                    }
                    original = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        "67da48a4ca62af040bc648d9ef1f45707ae31ab1:" + path,
                    ]).decode().strip()
                    self.assertEqual(original, historical)
                    self.assertEqual(current, successors[path], path)
                elif (path, historical) == (
                    "tests/test_counter_sdk_review.py",
                    "4a2463bdc6f602c3a91b4c43925436936fc253a4",
                ):
                    # TR-23/OR-1: the owner-approved fix-all wave replaced the
                    # hardcoded "cc"/"c++" invocations with shutil.which
                    # fallback resolution plus compiler attribution logging.
                    # The frozen historical records keep the prior pin; require
                    # the exact reviewed successor. All other drift fails.
                    original = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        "7462eaa4623240b73a10ec2c73c9f0f8e3ca835f:" + path,
                    ]).decode().strip()
                    self.assertEqual(original, historical)
                    self.assertEqual(current, "fbec1cd9de14dd79b27f597e8d8d157a0255a1a9", path)
                elif (path, historical) == (
                    "governance/specification-governance.md",
                    "bc2ca2651c17f9b68de5eb6dfb3790eace666c37",
                ):
                    # Commit 7329f2f (PR #121, ZL-ZR-GH-1231-C3) aligned this
                    # governance summary with the approved licensing amendment
                    # without updating its consolidated pin. The frozen historical
                    # records keep the prior pin; require the exact reviewed
                    # successor introduced by that commit. All other drift fails.
                    original = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        "73d355b2482d28bbabbd282f162abfd85e93f979:" + path,
                    ]).decode().strip()
                    self.assertEqual(original, historical)
                    self.assertEqual(current, "fbac72b76775f5001e6be798458d446cb5586ff7", path)
                elif (path, historical) == (
                    "governance/build_review_bundle.py",
                    "f82f95a23ce908780bbf8abaa590aa63fb467f1a",
                ):
                    # Reviewed successor: the 2026-12-17 governance
                    # consolidation moved the shared Git-object reader and the
                    # shared SPDX/provenance helpers into this standard-library
                    # module. The frozen historical records keep the prior pin;
                    # require the exact reviewed successor. All other drift fails.
                    original = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        "bb01890fac5b10384158c224f760002de542f15c:" + path,
                    ]).decode().strip()
                    self.assertEqual(original, historical)
                    self.assertEqual(current, "c6c4d1bdf7bce54d46dae37c6ee4d91c061a857a", path)
                elif (path, historical) == (
                    "registry/draft-interfaces.json",
                    "b731276bbab208cf0e4a131fec168ba4137e5f83",
                ):
                    # Reviewed successor: the standards wave (f334a15,
                    # issues #56-#59) registered the numeric-semantics/observation-stream draft interfaces
                    # and qualified the interop profiles, extending this
                    # registry, and the 2026-12-18 codename cutover then rewrote
                    # its three specification paths and py-d0x labels to the
                    # semantic names. The frozen historical records keep the prior
                    # pin; require the exact reviewed successor. All other
                    # drift fails.
                    original = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        "d5e841f82bcedac9b63a7b71b7390f444e53927f:" + path,
                    ]).decode().strip()
                    self.assertEqual(original, historical)
                    self.assertEqual(current, "48b0bc01da7c6d476d94313a153f0bda3d1d82e2", path)
                elif (path, historical) in {
                    ("metamodel/review-01/contracts.json",
                     "96aa20285eb5967fa40b0737b11e592ed03d7037"),
                    ("tests/test_review_metamodel.py",
                     "0621714e898a7d627c0f2227c68568ade2ffad85"),
                }:
                    # Reviewed successor: issue #57 completed the review
                    # metamodel mapping for the D03/D04 identities that the
                    # standards wave registered, adding the three missing
                    # semantic contract rows plus a per-row evidence_commit
                    # provenance gate and its tests. Both inputs keep their
                    # historical pin at this index's own recorded source
                    # revision; require the exact reviewed successor. The
                    # 2026-12-18 codename cutover then repointed the three live
                    # specification paths in contracts.json to the semantic file
                    # names, moving its successor past 70fcf2a, and made the
                    # evidence-revision gate resolve a renamed specification
                    # through the cutover decision record, moving the test
                    # successor past 025ff6d. All other drift fails.
                    successors = {
                        "metamodel/review-01/contracts.json":
                            "d815bf9bdc7b8ed0da5590c3039e09d050cd9df6",
                        "tests/test_review_metamodel.py":
                            "facfda445d2c4a1f5dd88a83235007a6c16cbe43",
                    }
                    original = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        "4dfb6a0ea656cb14a9e8b64513091668fa4e6652:" + path,
                    ]).decode().strip()
                    self.assertEqual(original, historical)
                    self.assertEqual(current, successors[path], path)
                elif (path, historical) == (
                    "governance/production-qualification.md",
                    "4222d550c0fe429fed6c8578f0d47b181a65ce2b",
                ):
                    # Reviewed successor: the 2026-12-18 citation-truthfulness fix
                    # corrected two untrue statements in this qualification record.
                    # It told the reader to preserve a `pre-1.0.0` tag, but the
                    # estate-wide tag purge of 2026-12-18 removed that tag, and
                    # because deleting a tag deletes its GitHub Release the
                    # prerelease listing went with it; the record was then rewritten
                    # to state that no version tag and no GitHub Release exist and to
                    # cite the commit 088d70c2e30953c09c46e988a8ce422d35174402 instead,
                    # and the matching version/history gate row no longer instructs
                    # retaining a prerelease that cannot be fetched. That successor
                    # was itself overtaken by the 2026-12-18 governance-reality
                    # reconciliation wave: the absolute "no tag at all" wording had
                    # gone stale again (measured 2026-12-18: 11 `archive/2026-12-18/**`
                    # refs remain on the remote while `git ls-remote --tags` yields no
                    # version tag and no GitHub Release), the branch-policy observation
                    # still asserted protected=false against a protection the same
                    # repository now records as applied, and the version/history gate row
                    # was restated to PARTIALLY APPLIED - NOT INDEPENDENT. The historical
                    # pin still holds at this index's own source revision; require the
                    # exact reviewed successor. All other drift fails.
                    original = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        "4dfb6a0ea656cb14a9e8b64513091668fa4e6652:" + path,
                    ]).decode().strip()
                    self.assertEqual(original, historical)
                    self.assertEqual(current, "35fa8fa1479b12203c6d13feb6b73799e84f4837", path)
                elif (path, historical) == (
                    "governance/maintenance-review-model.json",
                    "b990f6991a89b959c59a901e5d1ee81ac93d7b63",
                ):
                    # Reviewed successor: the 2026-12-18 governance-reality
                    # reconciliation wave re-measured the two channels this model
                    # documents. GitHub private vulnerability reporting is disabled
                    # (`gh api repos/zarc-labs/OAIF/private-vulnerability-reporting`
                    # -> {"enabled": false}), so the confidential channel the model
                    # described as available is NOT_ACHIEVABLE_AS_DOCUMENTED until an
                    # administrator enables it; issues are enabled and the repository
                    # health percentage was re-read; and two limitations record that
                    # the sole-member maintainer team cannot supply an independent
                    # reviewer and that the "OAIF maintainers" steward label routes to
                    # nobody while CODEOWNERS reports 27 Unknown-owner errors. No
                    # channel was removed and no capability was claimed that is not
                    # measured. The historical pin holds at the commit this wave
                    # branched from; require the exact reviewed successor. All other
                    # drift fails.
                    original = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        "ec01cf3d0096f680360e07fe974ad17ef9d1705a:" + path,
                    ]).decode().strip()
                    self.assertEqual(original, historical)
                    self.assertEqual(current, "183e42d5bbab580dfb24f7d2aa637875fcc14533", path)
                else:
                    self.assertEqual(current, historical, path)
