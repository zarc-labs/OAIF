# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Validate pinned candidate evidence index without claiming verification closure."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "requirements/draft-increment-01"

# REVIEWED_SUCCESSORS_BEGIN
# Reviewed successor set for the 2026-12-18 remediation waves. Each entry
# reproduces the frozen historical blob at the review index's own
# source_commit and then requires that exact successor blob, so the gate is
# narrowed by an enumerated set rather than loosened: any other drift still
# falls through to the catch-all in test_source_pins.
#
# Reason for this set: the verification-bundle disposition work added a
# one-line marker comment above each cited executing case in these test
# modules (the form "Verification-bundle disposition binding: executing case
# for OAIF-REQ-CNNN"), and the version-domain unification added the
# CompatibilityClauseTests cases to tests/test_stateful_profiles.py. Both
# change test bytes without changing any reviewed expectation, so each pin is
# carried forward explicitly instead of being silently re-pinned.
REVIEWED_SUCCESSORS = {
    # Owner-approved anchor refresh (issue zarc-labs/OAIF#204, decision record 006):
    # governance/admission-readiness.json branch_protection was corrected from the
    # pre-enforcement "ADMINISTRATION REQUIRED" to the measured state, with the
    # enforce_admins limit stated in the record itself. Only that one object changed;
    # the eight NOT RECORDED decisions, the candidate/contract identity and
    # normative_admission are byte-identical to the reviewed input. The historical pin
    # holds at the index's own source_commit.
    ('governance/admission-readiness.json',
     '3ad1c0c34bca155f97ead4cb216c41d5fdcebff5'): 'f247fc028a424c97dcf0f7a9d49638d3ed2861d1',
    # Research-provenance wave (finding OAIF-C14): governance/requirements-engineering-execution.md
    # gained the measured research-coverage section -- the 47 screened source records with their
    # review levels, the single-pass convenience-sample method and its limits, and the review-level
    # vocabulary. The change is additive prose that narrows an over-claim ("Survey OEMs and tiers"
    # is now stated as a survey frame, not achieved coverage); no requirement, decision or admission
    # statement was altered. The historical pin holds at the index's own source_commit.
    ('governance/requirements-engineering-execution.md',
     '8190f2ebd5406b85037876589c424138dae2ca1f'): '8033ad7b62283f69a6222003519cf82cd2d79424',
    ('tests/test_behavior_review.py',
     '1189f62b520b3e0db7582d96394d53226bc7444b'): '7eaa1816fb9ab82a46bd00a2553e51c6be66fa60',
    ('tests/test_candidate_alignment.py',
     '517b702077189ec6661c75e44903eb14f00ba225'): 'e0a17b5658a1878d095b1175bcbe532a080647da',
    ('tests/test_candidate_requirements_increment.py',
     '5e4e96cce4f8ffcf5557e16b06e10e4eaed1a470'): '7f31ca3fe7dc9cea3019a77e3f062a84a87fa2b0',
    ('tests/test_communication_review.py',
     '75f0a9b8687a91faaddfc1900de7f775acfb9ceb'): '31b88bacef1cfaef782d8170b96916b10b4b43a7',
    ('tests/test_compatibility_review.py',
     '5d46fb210dc896f57d287dd5eabd5abd27a71045'): 'bcdcb02b4b8b5cf0cb0befab27490b8de43ab382',
    ('tests/test_counter_sdk_review.py',
     '4a2463bdc6f602c3a91b4c43925436936fc253a4'): '61babfabf0d893a49e640c8d9b385cb789781db9',
    ('tests/test_draft_profile_bundle.py',
     'cc5e7408d2c489f1a858b3a48f45f63505b38cd5'): 'b7e8a6bc0020146fc0689636995cb83666411c82',
    ('tests/test_governed_service_profile.py',
     '37244da1be1162ad2b2751ac25ee0f19250e0b38'): '4e2f7e2d386e38cf2101c4757c2bf2f31f9d87c4',
    ('tests/test_measurement_diagnostic_profiles.py',
     'f14226b97cf55c4127761797daae16477a225cc1'): '76d16e590a7d3ab4bbb8832c186b9663863a2a9a',
    ('tests/test_observation_envelope_profile.py',
     'c1252543a5abde8ca7314ec2ff0d6190f36b29e0'): '0e256eef77b5d909d6935d9b5e2a475e04533dec',
    ('tests/test_outcome_review.py',
     'b136676c4d66e966a37f37995ad97609772243d9'): 'f6417c4d373f43f0d74dfa632251d04d43d7f333',
    ('tests/test_quantity_review.py',
     'de24a36b568e87baf9098749e24bb2b1dfa5ea01'): '17cae8934cc4d0f59e831f0c0e71080742bb1664',
    ('tests/test_representation_review.py',
     'ee8467bf53c9e2731401c1ebf67896c7c67180d9'): '5bf0e8fc585f5a68ec6fda199edf58c915ed367d',
    ('tests/test_review_bundle.py',
     'e60cc2a71f1be59a9550e26566a6c594ecf35a87'): 'ddd33bcffb87d65e99df2c6decd847697681873c',
    ('tests/test_review_conformance_runner.py',
     'fa9a150d6bf4751b3c7a52bc04dc365399c58bdf'): '55503bddd9d32025de11941c907924b7a9054081',
    ('tests/test_review_metamodel.py',
     '0621714e898a7d627c0f2227c68568ade2ffad85'): 'bbd47b76112c85f7ba6a5b437d793fc5c5c1979a',
    ('tests/test_stateful_profiles.py',
     'c1775a82506725e1b4ed99c31a00ac575fac782a'): '2a180ac6d65413f9881cd0d77ef94e187e8e255f',
}
# REVIEWED_SUCCESSORS_END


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
        index_source = e["source_commit"]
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
                reviewed = REVIEWED_SUCCESSORS.get((path, historical))
                if reviewed is not None:
                    reproduced = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        f"{index_source}:{path}",
                    ]).decode().strip()
                    self.assertEqual(reproduced, historical, path)
                    self.assertEqual(current, reviewed, path)
                    continue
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
                    # reads (encoding="utf-8"), moving the blob to 03afc02,
                    # then the owner-approved branch_protection anchor refresh
                    # (issue zarc-labs/OAIF#204, decision record 006) replaced
                    # the exact-dictionary assertion with the measured read-back
                    # plus the workflow-name coupling, moving it to 6e784c8.
                    self.assertEqual(current, "6e784c81239b13a7927157cd60ddc01e892067b0", path)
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
                    # was restated to PARTIALLY APPLIED - NOT INDEPENDENT. The successor
                    # moved again the same day when the owner authorized the release act
                    # for an engineering / conformance candidate version: the line that
                    # told a maintainer to expect no version tag and stated that a 1.0.0
                    # tag was "not authorized here" now scopes that authorization (no
                    # admission, clearance, conformance certification or production claim)
                    # while keeping the measured tag and release counts. It moved again
                    # the same day when that authorized act was executed: the release-act
                    # wave cut annotated tag v1.0.0 (tag object 3ddcf005) at
                    # 234a1cda7b0d42c626701588124e78bac6c4bc66 and published GitHub Release
                    # 488208468 with seven unsigned draft artifacts, so the line that still
                    # asserted in the present tense that no version tag and no GitHub Release
                    # is published was restated to the re-measured post-release census (1
                    # release, 12 API tags of which 11 are archive rescue refs), pointed at
                    # decision records 003 and 004 for authorization and execution evidence,
                    # kept NOT QUALIFIED / NOT AUTHORIZED FOR PRODUCTION RELEASE, and added
                    # the never-re-target-a-published-tag rule to the version/history gate
                    # row. It moved a third time the same day on a release-surface
                    # re-measurement: the bullet and the gate row stated the platform's
                    # `prerelease` flag as current, and `gh api
                    # repos/zarc-labs/OAIF/releases/488208468` at 2026-12-18T22:21Z gives
                    # `prerelease: false` with `updated_at: 2026-12-18T20:51:04Z`, the
                    # instant the flag was cleared after records 004 and 005 measured it
                    # set. Both now carry the act-time value and the re-measured value, name
                    # the 7 assets by their measured state `uploaded`, and say that the flag
                    # is a GitHub listing label rather than an assurance state; the evidence
                    # records keep their own snapshots and record 005 carries a dated
                    # addendum. The historical pin still holds at this index's own source revision;
                    # require the exact reviewed successor. All other drift fails.
                    original = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        "4dfb6a0ea656cb14a9e8b64513091668fa4e6652:" + path,
                    ]).decode().strip()
                    self.assertEqual(original, historical)
                    self.assertEqual(current, "199fb15c363119e838c359b3fc70cafbb04c251c", path)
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
