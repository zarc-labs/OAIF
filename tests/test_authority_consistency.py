# SPDX-License-Identifier: Apache-2.0
"""Assert the CURRENT contract-authority state is stated consistently (OAIF-S07).

The 2026-12-16 review raised OAIF-S07 as a HIGH finding because
``metamodel/review-01/contracts.json`` says "ZARC remains current product contract
authority" in every one of its 16 ``authority`` blocks while
``governance/admission-readiness.json`` says the same thing in
``current_authority``. Wave 1 adjudicated that pairing as honest rather than
defective: decision record 001 grades the claim "Honest" and record 003 explicitly
excludes any transfer of contract authority, and the standing owner direction is to
preserve ZARC's authority until the recorded gates and the consumer cutover are
fulfilled. So this module does NOT change the authority statement and does not test
a future state -- it pins the present one, so that a later edit which quietly
promotes OAIF to authority reddens here instead of shipping.

Two halves:

* the affirmative side -- every machine-readable authority field in the tree names
  ``zarc-labs/ZARC``, with a positive control per sweep so an empty scan cannot pass;
* the negative side -- no tracked text asserts that authority moved, a contract was
  admitted, rights were cleared or a cutover completed.

A third half belongs here from OAIF-I09: ``.github/workflows/release-staging.yml`` is
checked to stay structurally unable to publish, tag, attach or sign while it reports the
release-act authorization context, and the two deliberate refusal assertions it carries
(``--require-publication`` and ``--require-production`` exiting 2) are pinned so a later
edit cannot quietly soften the gate.

The negative half deliberately scans prose as well as data, because the residual
OAIF-S07 risk in this tree is unqualified wording (for example decision OAIF-095's
"Single canonical semantic authority" and the two senses of "cutover"), not a
contradicting machine field. The list of forbidden assertions is kept narrow and
each entry is a claim of completed transfer; negations of those same words are the
correct content of this repository and are not matched.
"""
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZARC = "zarc-labs/ZARC"
DECLARATION_FILE = "tests/test_authority_consistency.py"
TEXT_SUFFIXES = (".md", ".json", ".py", ".yml", ".yaml", ".txt", ".c", ".h", ".mjs", ".toml")
# A completed transfer is what may not be claimed. Each of these is zero-hit today;
# the count is asserted below so an accidental edit that adds one is caught.
FORBIDDEN_CLAIMS = [
    "OAIF is the current contract authority",
    "current contract authority is OAIF",
    "contract authority has transferred",
    "authority has transferred to OAIF",
    "transfers to OAIF",
    "OAIF supersedes ZARC",
    "supersedes the ZARC contract",
    "is now the contract authority",
    "cutover is complete",
    "cutover complete",
    "consumer cutover has occurred",
    "rights are cleared",
    "publication authorized for",
]
AUTHORITY_FIELDS = ("authority", "current_authority", "contract_authority")


def strict_object(pairs):
    seen = set()
    for key, _ in pairs:
        if key in seen:
            raise ValueError("duplicate JSON key: " + key)
        seen.add(key)
    return dict(pairs)


def git(*args):
    return subprocess.run(["git", "--no-replace-objects", "-C", str(ROOT)] + list(args),
                          capture_output=True, text=True).stdout.split("\n")


def load(rel):
    return json.loads((ROOT / rel).read_bytes(), object_pairs_hook=strict_object)


def text_files():
    # The module that declares the forbidden phrases cannot also be swept by them: every literal
    # appears verbatim in FORBIDDEN_CLAIMS below, so including this file makes the negative half
    # unsatisfiable rather than strict. The exclusion is one path and is bounded by
    # test_the_self_exclusion_stays_confined_to_the_declaration.
    return [p for p in git("ls-files")
            if p and p.endswith(TEXT_SUFFIXES) and p != DECLARATION_FILE]


class AuthorityConsistencyTests(unittest.TestCase):
    def test_admission_register_keeps_authority_with_zarc(self):
        doc = load("governance/admission-readiness.json")
        self.assertEqual(doc["schema"], "oaif.admission-readiness/1")
        self.assertEqual(doc["current_authority"], ZARC)
        self.assertIs(doc["normative_admission"], False)
        decisions = doc["decisions"]
        self.assertEqual(len(decisions), 8)
        for name, value in sorted(decisions.items()):
            self.assertEqual(value, {"state": "NOT RECORDED", "evidence": None},
                             "admission decision %s is no longer the recorded NOT RECORDED state"
                             % name)

    def test_every_declared_authority_field_names_zarc(self):
        found = []
        for rel in sorted(p for p in git("ls-files", "governance") if p.endswith(".json")):
            doc = load(rel)
            if not isinstance(doc, dict):
                continue
            for field in AUTHORITY_FIELDS:
                if field in doc and isinstance(doc[field], str):
                    found.append((rel, field, doc[field]))
        policy = load("governance/project-policy-decision.json")["execution"]
        self.assertIn("current_contract_authority", policy)
        found.append(("governance/project-policy-decision.json", "execution.current_contract_authority",
                      policy["current_contract_authority"]))
        self.assertGreaterEqual(len(found), 7,
                                "the authority-field sweep found too few fields to mean anything")
        self.assertEqual([row for row in found if row[2] != ZARC], [],
                         "a register states a contract authority other than " + ZARC)
        self.assertIs(policy["normative_admission"], False)
        self.assertIs(policy["production_qualified"], False)
        self.assertIs(policy["publication_authorized_for_specific_revision"], False)

    def test_metamodel_authority_blocks_all_state_the_current_position(self):
        document = load("metamodel/review-01/contracts.json")
        blocks = []

        def walk(node):
            if isinstance(node, dict):
                for key, value in node.items():
                    if key == "authority" and isinstance(value, dict):
                        blocks.append(value)
                    else:
                        walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)

        walk(document)
        self.assertEqual(len(blocks), 16, "the review-01 model carries %d authority blocks"
                         % len(blocks))
        for block in blocks:
            self.assertEqual(block["state"], "REFERENCED")
            detail = block["detail"]
            self.assertIn("ZARC remains current product contract authority", detail)
            self.assertNotIn("OAIF", detail.split("ZARC")[0],
                             "an authority detail asserts OAIF ahead of ZARC: " + detail)
        # Measured correction to the finding text: 14 of the 16 use the "Review-only draft"
        # stem; the other two read "Review specification only ... Validity does not confer
        # authority." Both forms carry the same authority position.
        stem = "Review-only draft; ZARC remains current product contract authority."
        self.assertEqual(sum(1 for block in blocks if block["detail"] == stem), 14)

    def test_no_tracked_text_claims_a_completed_authority_transfer(self):
        files = text_files()
        self.assertGreater(len(files), 500, "the prose sweep must see the tracked tree")
        hits = []
        affirmations = 0
        for rel in files:
            low = (ROOT / rel).read_text(encoding="utf-8", errors="replace").lower()
            for claim in FORBIDDEN_CLAIMS:
                if claim.lower() in low:
                    hits.append((rel, claim))
            affirmations += low.count(ZARC.lower())
        self.assertEqual(hits, [], "text asserts a transfer that no record supports: %r" % hits[:5])
        # Positive control: the same sweep must be able to see the standing position.
        self.assertGreater(affirmations, 100,
                           "the sweep found almost no reference to the current authority, "
                           "so its scan is not working")

    def test_the_self_exclusion_stays_confined_to_the_declaration(self):
        # Positive control for the one-path exclusion in text_files(): the sweep cannot see this
        # module, so prove the phrases it hides are the declaration itself and nothing else in
        # the code. An assertion, comment-in-code or message that states the transfer happened
        # would be invisible to the negative half; here it reddens. The module docstring is
        # exempt because it names the risk the sweep guards against, and substring matching
        # would otherwise flag prose that only describes that risk.
        text = (ROOT / DECLARATION_FILE).read_text(encoding="utf-8", errors="replace")
        docstring_end = text.index('"""', text.index('"""') + 3) + 3
        begin = text.index("FORBIDDEN_CLAIMS = [")
        end = text.index("AUTHORITY_FIELDS", begin)
        declared = text[begin:end]
        code = text[docstring_end:begin] + text[end:]
        self.assertIn(DECLARATION_FILE, git("ls-files"), "the declaration file is not tracked")
        self.assertNotIn(DECLARATION_FILE, text_files(), "the exclusion stopped applying")
        for claim in FORBIDDEN_CLAIMS:
            self.assertEqual(declared.count(claim), 1,
                             "%r is not declared exactly once in FORBIDDEN_CLAIMS" % claim)
            self.assertNotIn(claim, code,
                             "%r occurs in this module outside the declaration block, so the "
                             "exclusion hides more than the phrase list" % claim)
        self.assertGreater(len(text_files()), 500,
                           "the bounded exclusion emptied the prose sweep")

    def test_release_scope_and_consumption_records_stay_blocked(self):
        scope = load("governance/semantic-release-scope-review.json")
        self.assertEqual(scope["authority"], ZARC)
        self.assertEqual(scope["status"], "REVIEW_ONLY_BLOCKED")
        self.assertIs(scope["normative_admission"], False)
        self.assertIs(scope["production_publication_authorized"], False)
        pins = load("governance/consumption-pin-manifest.json")
        self.assertEqual(pins["authority"], ZARC)
        self.assertIs(pins["normative_admission"], False)
        steps = " ".join(pins["required_consumer_steps"])
        self.assertIn("Retain product authority", steps,
                      "the consumer steps no longer require ZARC to retain authority")

    def test_authority_index_agrees_with_the_machine_records(self):
        index = load("governance/authority-index.json")
        self.assertEqual(index["current_contract_authority"], ZARC)
        self.assertIs(index["normative_admission"], False)
        self.assertEqual([e["path"] for e in index["registers"]
                          if "publication_authorization" in e["authoritative_for"]], [],
                         "the index made a register authoritative for publication")
        self.assertIn("decision-records", index["publication_authorization_held_by"])

    def test_publication_still_refuses_in_tooling(self):
        # Deliberate refusal, asserted as the current state. governance/publication_checklist.py
        # returns 2 unconditionally under --require-publication and
        # governance/release_readiness.py raises unless all eight admission decisions stay
        # NOT RECORDED. A complete staged set is needed to reach the exit-2 path, which is CI's
        # job; here the refusal must hold for any incomplete input and the guards must exist.
        refused = subprocess.run(
            ["python", "-m", "governance.publication_checklist", "--commit", "HEAD",
             "--directory", "no-such-staged-dir", "--require-publication"],
            cwd=str(ROOT), capture_output=True, text=True)
        self.assertNotEqual(refused.returncode, 0,
                            "publication_checklist --require-publication must never succeed")
        source = (ROOT / "governance/publication_checklist.py").read_text(encoding="utf-8")
        self.assertRegex(source.replace("\r\n", "\n"),
                         r"if args\.require_publication:\n\s+return 2")
        readiness = (ROOT / "governance/release_readiness.py").read_text(encoding="utf-8")
        self.assertIn('"state": "NOT RECORDED", "evidence": None', readiness,
                      "the NOT RECORDED guard in release_readiness was removed")

    def test_release_staging_remains_unable_to_publish(self):
        """The staging workflow may report authorization context but never hold power."""
        try:
            import yaml
        except ImportError:  # pragma: no cover - CI installs PyYAML
            self.skipTest("PyYAML is not installed in this interpreter")
        rel = ".github/workflows/release-staging.yml"
        document = yaml.safe_load((ROOT / rel).read_text(encoding="utf-8"))
        self.assertEqual(document["permissions"], {"contents": "read"},
                         "staging must keep read-only permissions")
        trigger = document.get("on", document.get(True))
        self.assertEqual(list(trigger), ["workflow_dispatch"],
                         "staging must stay dispatch-only")
        self.assertNotIn("pull_request", trigger)
        self.assertNotIn("push", trigger)
        text = (ROOT / rel).read_text(encoding="utf-8")
        for capability in ("contents: write", "actions/create-release", "gh release",
                           "git tag", "cosign", "sigstore", "attest-build-provenance"):
            self.assertNotIn(capability, text, "staging gained a publishing capability: " + capability)
        # The refusal assertions are the gate; they must not be softened.
        self.assertIn("--require-publication", text)
        self.assertIn("--require-production", text)
        self.assertEqual(text.count('test "$?" -eq 2'), 2,
                         "a deliberate refusal assertion was removed from staging")
        # OAIF-I09: the run reports the release-act records it read, into the staged set.
        self.assertIn("oaif.release-staging-authorization-context/1", text)
        self.assertIn("2026-12-18-003-release-act-authorization.md", text)
        self.assertIn("2026-12-18-004-release-act-execution.md", text)
        self.assertIn("authorization-context.json", text)
        self.assertIn('"publication_authorized_by_this_run": False', text)


if __name__ == "__main__":
    unittest.main()
