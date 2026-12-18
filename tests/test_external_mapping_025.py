# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""SELF-CONSISTENCY check for the increment-025 mapping review: NOT independent verification.

What these tests do prove
    That ``research/increment-025/mapping-review.json`` agrees with
    ``research/increment-024/alternatives.json``, the candidate requirement register and its
    own recorded pins: no dropped or duplicated alternative, no requirement id that does not
    exist, no access level the prior register never recorded, no row whose posture string
    was silently upgraded, and no copied external artifact. A refactor that loses a matrix
    row, mis-joins a name or version, or invents a requirement id fails here.

What these tests deliberately do NOT prove
    They are not an independent review. Every ``rights == "NOT_CLEARED"`` and
    ``equivalence == "NOT_ESTABLISHED"`` assertion checks that the same author-maintained
    register still records the posture it was written with; the expected value is a fixed
    string, so the assertion is a regression tripwire on the register, not evidence that a
    second party assessed equivalence or rights. Reading this file green as "externally
    mapped and cleared" is a misuse of it.

Why independence is not available in-repo
    Independence needs a reviewer who is not an author. ``CODEOWNERS`` routes every governed
    path to a single team, so the author set and the eligible-reviewer set coincide
    arithmetically; ``test_independent_review_is_not_claimed_or_faked`` asserts the register
    never claims otherwise. ``governance/release_readiness.py`` keeps all eight admission
    decisions at NOT RECORDED, and external mapping verification stays gated on a reviewer
    outside the authoring team plus publisher-side rights review -- neither of which this
    repository can manufacture.
"""
import json
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
P = "requirements/draft-increment-01/"
MAPPING = "research/increment-025/mapping-review.json"
ALTERNATIVES = "research/increment-024/alternatives.json"

CHECK_KIND = "SELF_CONSISTENCY_NOT_INDEPENDENT_VERIFICATION"
# The frozen posture strings. They record what the register asserts about itself; they are
# not findings produced by an independent assessor.
UNREVIEWED_POSTURE = {"rights": "NOT_CLEARED", "equivalence": "NOT_ESTABLISHED",
                      "missing_interface": "NOT_ESTABLISHED",
                      "planned_verification_state": "PLANNED_NOT_EXECUTED"}
# Keys whose presence would turn a self-consistency record into an independence claim.
INDEPENDENCE_CLAIM_KEYS = {"reviewer", "reviewers", "approved_by", "approval", "approver",
                           "sign_off", "signed_off_by", "independent_review",
                           "independent_reviewer", "attestation", "certified_by"}
DETAIL_ACCESS_VOCABULARY = {"VERSION_OVERVIEW", "VERSION_INDEX", "SPECIFICATION_SECTION"}
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def key_tree(document, prefix=""):
    """Every dotted key path a document carries, for the no-independence-claim sweep."""
    found = set()
    stack = [(document, prefix)]
    while stack:
        node, path = stack.pop()
        if isinstance(node, dict):
            for key, value in node.items():
                here = path + "." + key if path else key
                found.add(here)
                stack.append((value, here))
        elif isinstance(node, list):
            for value in node:
                stack.append((value, path + "[]"))
    return found


def leaf_strings(document):
    out = []
    stack = [document]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
        elif isinstance(node, str):
            out.append(node)
    return out


class ExternalMapping025SelfConsistencyTests(unittest.TestCase):
    """Checks register agreement only; see the module docstring for the explicit limit."""

    def test_matrix_is_self_consistent_with_the_alternatives_register(self):
        m = read(MAPPING)
        a = read(ALTERNATIVES)
        q = {r["id"] for r in read(P + "candidates.json")["records"]}
        self.assertEqual(m["status"], "REVIEW_ONLY")
        self.assertIs(m["normative_admission"], False)
        known = {r["id"]: r for r in a["sources"]}
        self.assertEqual(len(m["matrix"]), len(known))
        self.assertEqual({r["alternative"] for r in m["matrix"]}, set(known))
        listed = [r["alternative"] for r in m["matrix"]]
        self.assertEqual(len(listed), len(set(listed)),
                         "a duplicated alternative makes the coverage count in this register"
                         " meaningless; " + CHECK_KIND)
        for row in m["matrix"]:
            prior = known[row["alternative"]]
            # Structural joins against the prior register: these fail on a mis-joined,
            # renamed or re-scoped row instead of only re-reading a constant.
            self.assertEqual(row["name"], prior["name"], row["alternative"])
            self.assertEqual(row["requirements"], prior["requirements"],
                             "%s: matrix requirement list no longer matches the 024 register; this"
                             " is a self-consistency equality, not a review finding"
                             % row["alternative"])
            self.assertEqual(row["version_lead"], prior["version_observed"],
                             "%s: 025 cites a version the 024 screening never recorded"
                             % row["alternative"])
            self.assertIn(row["prior_access"], {s["access"] for s in a["sources"]},
                          "%s: 025 claims an access level absent from 024" % row["alternative"])
            self.assertTrue(set(row["requirements"]) <= q,
                            "%s: matrix cites a requirement id that is not a candidate"
                            % row["alternative"])
            self.assertEqual(row["requirements"], sorted(set(row["requirements"])),
                             "%s: requirement list is unsorted or duplicated" % row["alternative"])
            self.assertTrue(row["next"].strip(), row["alternative"])
            self.assertEqual(row["rights"], UNREVIEWED_POSTURE["rights"],
                             "rights posture changed without a rights assessment; a cleared value"
                             " here would be an unearned claim, not a verified fact")
            self.assertEqual(row["equivalence"], UNREVIEWED_POSTURE["equivalence"],
                             "equivalence posture is a self-declared string, not a finding")
            self.assertEqual(row["missing_interface"], UNREVIEWED_POSTURE["missing_interface"],
                             "missing-interface posture is a self-declared string, not a finding")
        self.assertEqual(len(m["details"]), 6)
        self.assertEqual(len({r["id"] for r in m["details"]}), 6)
        alternatives_in_matrix = set(listed)
        for row in m["details"]:
            self.assertIn(row["alternative"], known)
            self.assertIn(row["alternative"], alternatives_in_matrix,
                          "a detailed review row exists for an alternative the matrix omits")
            self.assertLessEqual(set(row["requirements"]), q)
            self.assertEqual(row["requirements"], sorted(set(row["requirements"])))
            self.assertIn(row["access"], DETAIL_ACCESS_VOCABULARY,
                          "detail access level is outside the recorded vocabulary")
            self.assertTrue(row["url"].startswith("https://"), row["id"])
            self.assertTrue(row["section"].strip(), row["id"])
            self.assertTrue(row["observed"].strip() and row["mapping"].strip(), row["id"])
            self.assertEqual(row["planned_verification"]["state"],
                             UNREVIEWED_POSTURE["planned_verification_state"],
                             "verification was recorded as planned; a changed value must mean"
                             " executed verification evidence exists, which this register holds none")
            self.assertEqual(row["equivalence"], UNREVIEWED_POSTURE["equivalence"])
            self.assertEqual(row["rights"], UNREVIEWED_POSTURE["rights"])
        self.assertEqual(len({r["planned_verification"]["id"] for r in m["details"]}),
                         len(m["details"]), "duplicate verification plan identity")
        for r in m["rights_observations"]:
            self.assertIn(r["alternative"], alternatives_in_matrix)
            self.assertTrue(r["observed"].strip() and r["limitation"].strip())
            self.assertEqual(r["status"], UNREVIEWED_POSTURE["rights"],
                             "a cleared rights observation would assert a rights assessment this"
                             " repository has not performed")
        self.assertEqual(len({(r["alternative"], r["section"]) for r in m["rights_observations"]}),
                         len(m["rights_observations"]), "duplicate rights observation")

    def test_proposal_wiring_and_source_pins(self):
        m = read(MAPPING)
        q = {r["id"]: r for r in read(P + "candidates.json")["records"]}
        prior = read(P + "source-backed-refinement-023.json")["proposals"]
        details = {r["id"]: r for r in m["details"]}
        self.assertEqual(m["prior_proposal_count"], len(prior))
        self.assertEqual(m["combined_proposal_count"], len(prior) + len(m["new_proposals"]))
        self.assertEqual(len(m["new_proposals"]), 3)
        seen = {r["requirement"] for r in prior}
        proposal_ids = [r["proposal_id"] for r in m["new_proposals"]]
        self.assertEqual(len(proposal_ids), len(set(proposal_ids)), "duplicate proposal identity")
        for row in m["new_proposals"]:
            r = q[row["requirement"]]
            self.assertNotIn(r["id"], seen)
            seen.add(r["id"])
            self.assertEqual(row["original_statement"], r["statement"])
            self.assertEqual(row["original_acceptance"], r["acceptance"])
            self.assertEqual(row["target"], r["target"])
            self.assertEqual(row["status"], "PROPOSED_CHANGE_REVIEW_REQUIRED",
                             "a proposal is a wording change awaiting review, not an accepted"
                             " requirement edit")
            self.assertEqual(row["evidence_state"], "NOT_VERIFIED")
            self.assertTrue(row["proposed_statement"].strip())
            self.assertTrue(row["mapping_sources"], "a proposal without a mapping source is unsourced")
            for ref in row["mapping_sources"]:
                self.assertIn(ref, details, "proposal cites a mapping detail row that does not exist")
                self.assertIn(r["id"], details[ref]["requirements"])
        for pin in m["sources"]:
            self.assertRegex(pin["path"], r"^[A-Za-z0-9._/-]+$")
            self.assertRegex(pin["git_blob"], HEX40.pattern)
            actual = subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", ":" + pin["path"]]
            ).decode().strip()
            self.assertEqual(actual, pin["git_blob"],
                             "%s: the mapping review pins a source it no longer describes"
                             % pin["path"])

    def test_independent_review_is_not_claimed_or_faked(self):
        """The register may not smuggle in an approval, reviewer or clearance it cannot show."""
        m = read(MAPPING)
        claimed = sorted(key for key in key_tree(m)
                         if key.split(".")[-1].split("[]")[-1] in INDEPENDENCE_CLAIM_KEYS)
        self.assertEqual(claimed, [],
                         "the mapping register carries independence-claiming field(s) "
                         + ", ".join(claimed) + "; this increment records self-consistency only")
        forbidden = re.compile(
            r"\b(rights cleared|cleared for (?:reuse|redistribution)|independently (?:verified"
            r"|reviewed)|certified|approved for (?:admission|release)|normative(?:ly)? admitted)\b",
            re.IGNORECASE)
        hits = sorted({text for text in leaf_strings(m) if forbidden.search(text)})
        self.assertEqual(hits, [],
                         "mapping prose asserts an external determination: " + "; ".join(hits)[:300])
        self.assertIs(m["normative_admission"], False)
        self.assertEqual(m["status"], "REVIEW_ONLY")

    def test_independence_dependency_is_recorded_as_externally_gated(self):
        """Owner-team arithmetic decides whether an independent reviewer even exists."""
        owners = set()
        for line in (ROOT / "CODEOWNERS").read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line:
                owners.update(token for token in line.split() if token.startswith("@"))
        self.assertTrue(owners, "CODEOWNERS declares no owning team to measure")
        review_rows = read(MAPPING)["details"]
        recorded = {r["id"] for row in review_rows for r in [row]
                    if any(k in row for k in INDEPENDENCE_CLAIM_KEYS)}
        self.assertEqual(recorded, set())
        if len(owners) < 2:
            self.assertEqual(
                len(owners), 1,
                "expected exactly one owner team while independence stays externally gated")
            # With a single owner team the author set and reviewer set coincide, so no test in
            # this repository can demonstrate independence. The dependency is recorded here and
            # closes only outside the repository: a reviewer from a second owner team plus a
            # publisher-side rights assessment.
            self.assertEqual(read(MAPPING)["prior_ci"]["conclusion"], "success",
                             "the recorded CI run is a self-executed build, which is exactly why"
                             " it cannot stand in for independent review")


if __name__ == "__main__":
    unittest.main()
