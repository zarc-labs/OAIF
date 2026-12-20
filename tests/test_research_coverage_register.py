"""Gate the global-SDV coverage register against the requirement register it cites.

The research directory publishes a de-facto clause register: every row of
``coverage-obligations.csv`` names requirement IDs. Before this gate those IDs
resolved to nothing in the tree and no test read the file, so the column could
drift silently while still looking like traceability. This suite makes the link
mechanical: a cited ID must exist, an absent counterpart must be said out loud,
and the counts the directory's own README publishes must match the rows.

It asserts resolvability only. It does not claim any row is satisfied, mapped
correctly in substance, approved or verified; the README records the links as
topical trace leads and this file keeps that disclosure present.
"""
import csv
import re
import unittest

from oaif.contract import ROOT

RESEARCH = ROOT / "research" / "global-sdv-coverage-2026-12-18"
CSV_PATH = RESEARCH / "coverage-obligations.csv"
README_PATH = RESEARCH / "README.md"
REQUIREMENTS_PATH = ROOT / "specification" / "requirements.md"

# The sentinel the register uses for a row the current requirement set has no
# counterpart for. Unmapped is a stated outcome, not a gap hidden behind a blank.
UNMAPPED = "UNMAPPED"
COLUMN = "related_candidate_requirements"
ID_FIELD = re.compile(r"^OAIF2-\d{3}$")


def _rows():
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _register_ids():
    """Every requirement ID the current register actually defines."""
    text = REQUIREMENTS_PATH.read_text(encoding="utf-8")
    return set(re.findall(r"\bOAIF2-\d{3}\b", text))


class ResearchCoverageRegister(unittest.TestCase):
    def test_obligation_row_count_matches_the_readme_claim(self):
        """The README publishes exact counts for this file; the file must agree."""
        rows = _rows()
        readme = README_PATH.read_text(encoding="utf-8")
        claim = re.search(
            r"contains (\d+) review proposals \((\d+) NEW, (\d+) EXTEND, (\d+) MAP, "
            r"(\d+) RECONCILE; (\d+) P0\)", readme)
        self.assertIsNotNone(claim, "the README no longer states the row counts this gate checks")
        total, new, extend, map_, reconcile, p0 = (int(g) for g in claim.groups())
        self.assertEqual(len(rows), total, "row count moved away from the README's claim")
        dispositions = {}
        for row in rows:
            dispositions[row["proposed_disposition"]] = \
                dispositions.get(row["proposed_disposition"], 0) + 1
        self.assertEqual(dispositions.get("NEW", 0), new)
        self.assertEqual(dispositions.get("EXTEND", 0), extend)
        self.assertEqual(dispositions.get("MAP", 0), map_)
        self.assertEqual(dispositions.get("RECONCILE", 0), reconcile)
        self.assertEqual(sum(dispositions.values()), total,
                         "a row carries a disposition the README does not enumerate")
        self.assertEqual(sum(1 for r in rows if r["priority"] == "P0"), p0)
        stated = re.search(r"the explicit `UNMAPPED` sentinel where the current register carries "
                           r"no counterpart row \((\d+) of \d+\)", readme)
        self.assertIsNotNone(stated, "the README stopped stating how many rows are unmapped")
        self.assertEqual(sum(1 for r in rows if r[COLUMN].strip() == UNMAPPED), int(stated.group(1)))

    def test_every_requirement_link_resolves_or_is_unmapped(self):
        """No row may cite an identifier the current register does not define."""
        ids = _register_ids()
        self.assertGreater(len(ids), 60, "the requirement register did not load as expected")
        unmapped = 0
        for row in _rows():
            with self.subTest(row=row["id"]):
                value = row[COLUMN].strip()
                self.assertTrue(value, "an empty link reads as traceability without naming anything")
                for token in value.split(";"):
                    token = token.strip()
                    if token == UNMAPPED:
                        continue
                    self.assertRegex(token, ID_FIELD)
                    self.assertIn(token, ids,
                                  f"{row['id']} cites {token}, which requirements.md does not define")
                    self.assertNotIn("OAIF-REQ-", token)
            if row[COLUMN].strip() == UNMAPPED:
                unmapped += 1
        self.assertGreater(unmapped, 0,
                           "every row mapped: an absent counterpart is now being hidden")

    def test_readme_pre_declares_figures_are_not_current_tree_counts(self):
        """The disclosure that this record measures an older baseline must not be deleted.

        Its status literal is asserted as two halves because the record changed on 2026-12-20 without
        changing what it is: the dispositions are recorded, and they are still not normative. A test
        that pinned only the old phrase would have had to be edited to keep passing, which is how a
        disclosure disappears.
        """
        readme = README_PATH.read_text(encoding="utf-8")
        self.assertIn("they are not counts of the tree that now carries this file", readme)
        self.assertIn("Status: NON-NORMATIVE / REVIEW ONLY for normativity", readme)
        self.assertIn("DISPOSITIONED for engineering follow-up", readme)
        self.assertIn("admits no requirement", readme,
                      "the README no longer says a recorded disposition is not a normative admission")
        self.assertIn("re-derived by topical correspondence", readme,
                      "the README no longer says how the cited IDs were linked")


if __name__ == "__main__":
    unittest.main()
