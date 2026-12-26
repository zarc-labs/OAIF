"""Line citations in the ownership and relocation records must hold the token they name.

Finding O1-026 (PRD-306) measured this: ``governance/ownership/register.json`` cited ``oaif/sdk.py:49``
for ``SOURCE_CONTRACT`` at a revision where that line holds ``ROUND_TRIP_CARRIER``, and ``oaif/sdk.py:879``
for the emitter's ``Do not edit`` line after that text moved to 884. Both had been true at the revision the
register measured, and nothing checked either, because no leg read a governance record for a ``path:line``
citation at all. A line number is a measurement; unheld, it decays on the first edit above it. ``oaif/sdk.py``
grew by 91 lines between the two revisions, and three of the four citations the module's own closing comment
enumerated had already moved out from under it.

Three rules, all read from the records rather than restated as literals here:

  * every citation names a path that exists at this revision, unless ``MOVED_TARGETS`` carries that path with
    the decision that moved it, so a citation to a file nobody relocated cannot pass;
  * every citation lands inside its file;
  * every citation listed in ``TOKEN_HOLDINGS`` contains the token its record says is there, and for the
    ``oaif/sdk.py`` family that table is exhaustive -- a new citation cannot join the corpus without a
    declared token, and a deleted one cannot leave a stale assertion behind.

The allowlist is the dated-record case, not an escape hatch: ``governance/relocation/relocation-plan.md``
cites ``oaif/native.py`` and ``oaif/native_accelerator.py`` as the *pre-move* shape of the hardware lane, which
owner decision G-3 quarantined into ``tools/`` on 2026-12-23. Those paths are correct precisely because the plan
describes the tree before the move. A citation whose path no longer exists *and* carries no such reason is the
defect this gate exists to catch.

Nothing here approves a record. A green run says the locators resolve, not that the ownership claims they
belong to are accepted.
"""

from __future__ import annotations

import pathlib
import re
import unittest

from oaif import __version__ as CANDIDATE_VERSION

REPO = pathlib.Path(__file__).resolve().parent.parent
RECORD_ROOTS = ("governance/ownership", "governance/relocation")
RECORD_FILES = ("CHANGELOG.md",)

ROOT_FILES = ("CHANGELOG.md", "README.md", "GOVERNANCE.md", "CONTRIBUTING.md", "VERSION", ".gitattributes",
              ".editorconfig")
_PATH_ALT = (r"(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]*\.(?:py|md|json|jsonl|yml|yaml|csv|toml|mjs|c|h|txt)"
             r"|" + r"|".join(re.escape(n) for n in ROOT_FILES))
CITATION = re.compile(r"(?<![\w/.-])(" + _PATH_ALT + r"):(\d+)")

# Paths a record may cite after they left the tree, with the decision that moved them.
MOVED_TARGETS = {
    "oaif/native.py": "quarantined out of the shipped package into tools/ by owner decision G-3 "
                      "(2026-12-23, commit 017cc5b); relocation-plan.md cites the pre-move lane",
    "oaif/native_accelerator.py": "quarantined with the same lane by owner decision G-3 (2026-12-23, "
                                  "commit 017cc5b); relocation-plan.md cites the pre-move lane",
}

# Each citation this corpus holds to a token. Keys are complete so a moved line fails the assertion
# rather than the coverage check, which only says the census changed.
TOKEN_HOLDINGS = {
    "oaif/sdk.py:54": "SOURCE_CONTRACT",
    "oaif/sdk.py:884": "Do not edit: manifest.json pins the digest",
    "oaif/sdk.py:1078": 'path.name != "__pycache__"',
    # CHANGELOG.md:26 says line 25 "reads __version__ = ..."; the figure is read from the packaged
    # authority that line binds rather than restated here, so this suite holds no second place a
    # release bump has to remember (tests/test_version_authority.py refuses such a restatement).
    "oaif/__init__.py:25": f'__version__ = "{CANDIDATE_VERSION}"',
}
# The family the census below is exhaustive over. oaif/__init__.py is held to a token where a record
# cites it, but its citations also carry dated baseline forms ("4.0.0 at the baseline", recorded as
# line 2), so requiring an exact match there would refuse a record for stating its own revision.
HELD_PATHS = ("oaif/sdk.py",)


def record_citations():
    """Every ``path:line`` citation in the ownership and relocation records, as (record, path, line)."""
    found = []
    sources = [REPO / n for n in RECORD_FILES]
    for root in RECORD_ROOTS:
        sources += sorted(p for p in (REPO / root).rglob("*")
                          if p.is_file() and p.suffix in (".md", ".json"))
    for record in sources:
        text = record.read_text(encoding="utf-8", errors="replace")
        for path, line in sorted(set(CITATION.findall(text))):
            found.append((record.relative_to(REPO).as_posix(), path, int(line)))
    return found


class RecordLineCitations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.citations = record_citations()

    def test_citation_census_is_not_vacuous(self):
        self.assertGreater(len(self.citations), 100,
                           f"the reader saw {len(self.citations)} citations, so this suite proves nothing")
        for source in list(RECORD_ROOTS) + list(RECORD_FILES):
            self.assertTrue(any(c[0].startswith(source) for c in self.citations),
                            f"{source} contributed no citation")

    def test_every_cited_path_resolves_or_is_an_allowed_pre_move_locator(self):
        seen = set()
        for record, path, _line in self.citations:
            with self.subTest(record=record, citation=f"{path}"):
                exists = (REPO / path).is_file()
                if not exists:
                    self.assertIn(path, MOVED_TARGETS,
                                  f"{record} cites {path}, which is neither tracked nor an allowlisted "
                                  "pre-move locator -- the citation is dead, not dated")
                seen.add(path)
        self.assertTrue(seen, "no path was resolved, so the allowlist below is untested")
        for path, reason in MOVED_TARGETS.items():
            self.assertTrue(reason, path)

    def test_every_cited_line_lands_inside_its_file(self):
        for record, path, line in self.citations:
            target = REPO / path
            if not target.is_file():
                continue
            with self.subTest(record=record, citation=f"{path}:{line}"):
                count = len(target.read_text(encoding="utf-8", errors="replace").splitlines())
                self.assertLessEqual(line, count, f"{path}:{line} is past the end of a {count}-line file")

    def test_held_citations_still_contain_their_token(self):
        for citation, token in sorted(TOKEN_HOLDINGS.items()):
            path, line = citation.rsplit(":", 1)
            with self.subTest(citation=citation):
                target = REPO / path
                self.assertTrue(target.is_file(), f"{path} no longer exists to hold {token!r}")
                body = target.read_text(encoding="utf-8", errors="replace").splitlines()
                self.assertIn(token, body[int(line) - 1], f"{citation} no longer contains {token!r}")

    def test_held_citation_table_covers_the_cited_family_exactly(self):
        # Scoped to the module this finding is about: a citation into oaif/sdk.py that nobody holds
        # to a token is how :49 and :879 survived a 91-line growth undetected.
        live = {f"{path}:{line}" for _record, path, line in self.citations if path in HELD_PATHS}
        self.assertEqual(live, {c for c in TOKEN_HOLDINGS if c.rsplit(":", 1)[0] in HELD_PATHS},
                         "the records changed the line citations this suite holds: added "
                         f"{sorted(live - set(TOKEN_HOLDINGS))}, dropped {sorted(set(TOKEN_HOLDINGS) - live)}")

    def test_reader_fires_on_a_dead_locator(self):
        # A gate that has never been shown to refuse is a gate that has not been shown to work.
        doctored = [("governance/relocation/x.md", "oaif/never_existed_module.py", 10),
                    ("governance/relocation/x.md", "oaif/sdk.py", 999_999)]
        missing = [case for case in doctored
                   if not (REPO / case[1]).is_file() and case[1] not in MOVED_TARGETS]
        self.assertEqual(missing, [doctored[0]],
                         "the allowlist test would let an unmoved missing path through")
        count = len((REPO / "oaif/sdk.py").read_text(encoding="utf-8").splitlines())
        self.assertGreater(doctored[1][2], count, "the range test above would no longer be a refusal")


MISSIONS = ("governance/missions",)
H1_VERSION = re.compile(r"^#\s+OAIF\s+(\d+\.\d+\.\d+)\b", re.MULTILINE)
NAME_VERSION = re.compile(r"^oaif-(\d+\.\d+\.\d+)-")
DATED_NOTE = re.compile(r"\*\*Dated (\d{4}-\d{2}-\d{2})[^*]*\*\*")


class MissionTitleVersion(unittest.TestCase):
    """A mission document's title version and its file-name version must be reconciled in the record.

    Finding O1-024 (PRD-147) is the mismatch itself: ``governance/missions/oaif-3.0.0-global-sdv-mission.md``
    titles itself ``OAIF 2.0.0`` while ``tck/kit.json`` cites that path as the 3.0.0 mission. The title is
    accurate at the revision the directive was recorded, so neither half may be rewritten -- see the dated note
    the mission carries and ``governance/authority-model.md:124``. What this gate can require is that the
    mismatch is *remarked*: a dated note inside the document, naming both version strings.
    """

    def test_each_mission_title_matches_its_name_or_carries_a_dated_reconciliation(self):
        checked = 0
        for root in MISSIONS:
            for doc in sorted((REPO / root).glob("*.md")):
                name = NAME_VERSION.match(doc.name)
                with self.subTest(document=f"{root}/{doc.name}"):
                    self.assertIsNotNone(name, "a mission file name carries no version to compare")
                    body = doc.read_text(encoding="utf-8")
                    heading = H1_VERSION.search(body)
                    self.assertIsNotNone(heading, "the mission H1 names no OAIF version to compare")
                    checked += 1
                    if heading.group(1) == name.group(1):
                        continue
                    notes = DATED_NOTE.findall(body)
                    self.assertTrue(notes,
                                    f"H1 says OAIF {heading.group(1)} and the file name says "
                                    f"{name.group(1)}, and nothing in the document reconciles them")
                    block = body[max(0, body.index(f"**Dated {notes[0]}") - 4):][:2000]
                    for version in (heading.group(1), name.group(1)):
                        self.assertIn(version, block,
                                      f"the dated note does not name {version}, so it cannot be read "
                                      "against either citation")

    def test_gate_fires_on_an_unremarked_mismatch(self):
        doctored = ("# OAIF 2.0.0 — SOME MISSION\n\n## 1. ROLE\n", "oaif-3.0.0-some-mission.md")
        heading, name = H1_VERSION.search(doctored[0]), NAME_VERSION.match(doctored[1])
        self.assertEqual((heading.group(1), name.group(1)), ("2.0.0", "3.0.0"))
        self.assertEqual(DATED_NOTE.findall(doctored[0]), [],
                         "the reader would accept a mission with no reconciliation")
        annotated = doctored[0].replace("\n## 1.", "\n> **Dated 2026-12-24 — note.** naming "
                                       "2.0.0 and 3.0.0\n\n## 1.", 1)
        self.assertEqual(DATED_NOTE.findall(annotated), ["2026-12-24"],
                         "the reader no longer recognises the note shape it requires")

    def test_mission_census_is_not_vacuous(self):
        documents = [p for root in MISSIONS for p in (REPO / root).glob("*.md")]
        self.assertGreaterEqual(len(documents), 1,
                                "no mission document was read, so the class above proves nothing")


NORMATIVE_ROOTS = ("conformance", "specification")
PATH_REF = re.compile(r"(?<![\w/.-])((?:conformance|specification|governance|docs|tests|oaif|research|schemas"
                      r"|tck|examples|collection|bindings|tools)/[A-Za-z0-9_.-]+\.(?:md|json|jsonl|csv|yml"
                      r"|yaml|txt|html|c|py))")
GLOB_MARKERS = ("*", "{", "}")


class NormativeReferenceIntegrity(unittest.TestCase):
    """Every repository path a normative-facing document names has to be in the repository.

    Finding O1-025 (PRD-148): ``conformance/clause.md`` and ``conformance/profiles.md`` both sent a reader to
    ``conformance/interop-programme.md``, a document that is not tracked here and was never written -- WP-13 is
    recorded PARTIAL for exactly that reason. Studio ships the analogous scan; this is the OAIF side of it, and
    it is a reference scan rather than a prose check, so it cannot be satisfied by rewording around a dead path.
    """

    def _references(self):
        found = []
        for root in NORMATIVE_ROOTS:
            for doc in sorted((REPO / root).rglob("*.md")):
                text = doc.read_text(encoding="utf-8", errors="replace")
                for match in PATH_REF.finditer(text):
                    path = match.group(1)
                    if any(m in path for m in GLOB_MARKERS):
                        continue
                    found.append((doc.relative_to(REPO).as_posix(), path, text[:match.start()].count("\n") + 1))
        return found

    def test_named_paths_all_resolve(self):
        references = self._references()
        self.assertGreater(len(references), 200,
                           f"the reader saw {len(references)} path references, so this scan proves nothing")
        broken = [(d, p, n) for d, p, n in references if not (REPO / p).exists()]
        self.assertEqual(broken, [], f"normative documents point at paths that are not here: {broken[:5]}")

    def test_the_scan_fires_on_a_dead_programme_document(self):
        doctored = ("see `conformance/interop-programme.md` for the programme", "conformance/clause.md")
        hits = PATH_REF.findall(doctored[0])
        self.assertEqual(hits, ["conformance/interop-programme.md"],
                         "the reader no longer recognises the reference the finding was about")
        self.assertFalse((REPO / hits[0]).exists(),
                         "the missing document reappeared, so the probe below is no longer a refusal")


if __name__ == "__main__":
    unittest.main()
