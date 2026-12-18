# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Gate the IETF Trust notice on any file that reproduces RFC keyword text (OAIF-S13).

``specifications/draft-common-vocabulary.md`` reproduced the RFC 2119 / RFC 8179 keyword
meanings near-verbatim, with attribution but with no rights notice: ``IETF Trust``,
``Legal Provisions`` and ``Simplified BSD`` all measured 0 hits tree-wide, while the same
sweep found ``RFC 2119`` in README.md, CHANGELOG.md and ``specifications/README.md``. The
repository had copied another organization's normative text without recording whose terms
the copy is made under.

This gate makes that omission structurally impossible going forward: the reproduction rule
is re-executed over the tracked prose corpus on every run, and every matched surface must
carry all three notice markers. A surface that genuinely cannot carry the notice -- a
byte-frozen file, for instance -- has to be declared in the register with a recorded blocker
and an owner action, and that declaration list may only shrink.

The gate records the notice and keeps the rights question open. It asserts no clearance:
nothing here states that reproducing RFC text under Apache-2.0 is permitted, and the register
holds ``rights_clearance: NOT_RECORDED`` precisely because that judgement belongs to the owner
with external counsel. Standard library only; the only thing executed is ``git``.
"""
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = "governance/rfc-keyword-rights-review.json"


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(ROOT), *args])


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def tracked_text_files(review):
    """Prose blobs from the index, minus the prefixes the register excludes on purpose.

    ``tests/`` is excluded because this module plants a notice-free keyword definition to
    prove the detector fires; a test fixture is not a distributed reproduction of normative
    text. Both the suffix set and the exclusion list come from the register, so widening the
    exemption is a reviewable edit there rather than an edit to this gate.
    """
    suffixes = tuple(review["sweep_suffixes"])
    excluded = tuple(review["sweep_excluded_prefixes"])
    out = {}
    for record in git("ls-files", "-s", "-z").split(b"\0"):
        if not record:
            continue
        metadata, path = record.split(b"\t", 1)
        posix = path.decode("utf-8", "surrogateescape").replace("\\", "/")
        if not posix.endswith(suffixes) or posix.startswith(excluded):
            continue
        out[posix] = git("cat-file", "blob", metadata.split()[1].decode("ascii")) \
            .decode("utf-8", "replace")
    return out


def reproduction_rule(review):
    rule = review["reproduction_detection_rule"]
    flags = re.MULTILINE if "MULTILINE" in rule["flags"] else 0
    return re.compile(rule["pattern"], flags), int(rule["min_matches"])


def reproducing_surfaces(files, review):
    """Every corpus file that defines RFC keywords rather than merely naming the RFC."""
    pattern, minimum = reproduction_rule(review)
    return {path: len(pattern.findall(text)) for path, text in sorted(files.items())
            if len(pattern.findall(text)) >= minimum}


def missing_markers(text, markers):
    return [marker for marker in markers if marker not in text]


def validate(review, files):
    """Return every way the rights record and the tree disagree."""
    errors = []
    if review["schema"] != "oaif.rfc-keyword-rights-review/1":
        errors.append("unexpected schema")
    if review.get("normative_admission") is not False:
        errors.append("the rights review must not claim normative admission")
    if review.get("rights_clearance") != "NOT_RECORDED":
        errors.append("rights_clearance must stay NOT_RECORDED; clearance is an owner item")
    if review.get("legal_opinion_recorded") is not False:
        errors.append("the record must not present itself as a legal opinion")
    markers = review["notice_markers"]
    if len(markers) < 3:
        errors.append("the marker set is too small to be the IETF Trust citation")
    if "RECORDED_NOT_CLEARED" != review.get("notice_text_status"):
        errors.append("the notice must stay labelled recorded-but-not-cleared")
    surfaces = reproducing_surfaces(files, review)
    if not surfaces:
        errors.append("the reproduction sweep matched no file; the gate would be vacuous")
    blocked = {entry["path"]: entry for entry in review["unblockable_surfaces"]}
    for path, hits in sorted(surfaces.items()):
        absent = missing_markers(files[path], markers)
        if not absent:
            continue
        if path not in blocked:
            errors.append(f"{path} reproduces RFC keyword text {hits}x without the notice "
                          f"(missing: {', '.join(absent)}) and is not declared as debt")
            continue
        entry = blocked[path]
        for field in ("blocker", "owner_action"):
            if not entry.get(field, "").strip():
                errors.append(f"declared blocked surface {path} has no {field}")
    for path, entry in sorted(blocked.items()):
        if path not in surfaces:
            errors.append("declared blocked surface " + path + " no longer reproduces RFC "
                          "keyword text; delete the debt entry")
        elif not missing_markers(files[path], markers):
            errors.append("declared blocked surface " + path + " now carries the notice; "
                          "delete the debt entry so the list only shrinks")
    for surface in review["surfaces"]:
        path = surface["path"]
        if path not in files:
            errors.append("recorded surface is not a tracked prose file: " + path)
        elif missing_markers(files[path], markers):
            errors.append("recorded surface lacks the notice it claims to carry: " + path)
        elif path not in surfaces and not surface.get("reproduces", "").strip():
            errors.append("recorded surface neither reproduces RFC text nor says what it "
                          "reproduces: " + path)
    recorded = int(review["reproduction_detection_rule"]["measured_surface_count_at_authoring"])
    if len(surfaces) < recorded:
        errors.append(f"only {len(surfaces)} surfaces reproduce RFC keyword text against "
                      f"{recorded} recorded: the matcher or the corpus scope regressed")
    return errors


class RfcKeywordRightsNoticeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.review = load(REVIEW)
        cls.files = tracked_text_files(cls.review)
        cls.surfaces = reproducing_surfaces(cls.files, cls.review)
        cls.errors = validate(cls.review, cls.files)

    def test_the_reproducing_surface_is_the_one_the_defect_named(self):
        self.assertIn("specifications/draft-common-vocabulary.md", self.surfaces,
                      "the OAIF-S13 surface is no longer detected: " + str(sorted(self.surfaces)))
        self.assertGreaterEqual(self.surfaces["specifications/draft-common-vocabulary.md"], 3,
                                "fewer keyword definitions matched than the defect measured")

    def test_every_reproducing_surface_carries_the_notice(self):
        self.assertEqual(self.errors, [], "RFC rights record defects:\n" + "\n".join(self.errors))

    def test_the_notice_states_the_trust_the_bcp_and_the_provisions_location(self):
        text = self.files["specifications/draft-common-vocabulary.md"]
        for marker in self.review["notice_markers"]:
            self.assertIn(marker, text)
        self.assertIn("Simplified BSD", text)
        self.assertIn("not a rights clearance", text.lower())
        self.assertIn("no ietf endorsement", text.lower())

    def test_the_record_keeps_the_clearance_open(self):
        position = self.review["rights_position"]
        self.assertGreaterEqual(len(position["not_recorded"]), 2,
                                "the open rights question must stay enumerated, not prose")
        self.assertIn("owner", position["clearance_owner"].lower())
        self.assertNotIn("cleared", json.dumps(position).lower())
        self.assertEqual(self.review["unblockable_surfaces"], [],
                         "no surface needed a blocker at authoring; an entry here is new debt")

    def test_positive_control_a_notice_free_reproduction_is_detected(self):
        planted = ("## Keywords\n\n"
                   "- **MUST**: absolute requirement\n"
                   "- **SHOULD**: there may be reasons to deviate\n"
                   "- **MAY**: optional\n")
        corpus = dict(self.files, **{"specifications/planted-keyword-draft.md": planted})
        self.assertIn("specifications/planted-keyword-draft.md",
                      reproducing_surfaces(corpus, self.review))
        self.assertIn("specifications/planted-keyword-draft.md reproduces RFC keyword text 3x "
                      "without the notice (missing: IETF Trust, BCP 78, "
                      "trustee.ietf.org/license-info) and is not declared as debt",
                      "\n".join(validate(self.review, corpus)))
        # Naming the RFC without defining its keywords is not a reproduction.
        naming = dict(self.files,
                      **{"specifications/planted-mention-only.md":
                         "This draft uses the keywords from RFC 2119 and RFC 8179.\n"})
        self.assertNotIn("specifications/planted-mention-only.md",
                         reproducing_surfaces(naming, self.review))

    def test_the_gap_the_defect_measured_is_now_closed_in_the_tree(self):
        joined = "\n".join(self.files.values())
        for marker in self.review["notice_markers"]:
            self.assertIn(marker, joined,
                          "the tree-wide prose sweep for " + marker + " is still empty")
        self.assertIn("Simplified BSD", joined)


if __name__ == "__main__":
    unittest.main()
