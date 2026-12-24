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
    "oaif/__init__.py:25": '__version__ = "4.0.0"',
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


if __name__ == "__main__":
    unittest.main()
