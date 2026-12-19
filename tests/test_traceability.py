"""Anti-drift gate for the candidate requirements trace in specification/requirements.md.

Every defined test function must be cited by at least one OAIF2 obligation row, every
cited token must name a real test function, and every obligation OAIF2-001..OAIF2-047
must cite at least one defined test function. Citations are function names, not file
names. A red run here means evidence drifted from the document, never that a gate may
be treated as approved; approval requires a real decision record outside CI.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIREMENTS = ROOT / "specification" / "requirements.md"
TESTS_DIR = ROOT / "tests"
OBLIGATION_IDS = [f"OAIF2-{n:03d}" for n in range(1, 48)]
ROW = re.compile(r"^\|\s*(OAIF2-\d{3})\s*\|")
TOKEN = re.compile(r"test_[A-Za-z0-9_]+")
DEF = re.compile(r"^\s*def\s+(test_[A-Za-z0-9_]+)\s*\(")


def defined_functions():
    """Map every defined test function name to the files that define it."""
    found = {}
    for path in sorted(TESTS_DIR.glob("test_*.py")):
        for name in DEF.findall(path.read_text(encoding="utf-8")):
            found.setdefault(name, []).append(path.name)
    return found


def obligation_rows():
    """Return (id -> cited test tokens, id -> row count) from requirements.md."""
    rows = {}
    counts = {}
    for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        match = ROW.match(line)
        if match:
            rows.setdefault(match.group(1), []).extend(TOKEN.findall(line))
            counts[match.group(1)] = counts.get(match.group(1), 0) + 1
    return rows, counts


class Traceability(unittest.TestCase):
    def setUp(self):
        self.assertTrue(REQUIREMENTS.is_file(), f"missing {REQUIREMENTS}")
        self.defined = defined_functions()
        self.rows, self.counts = obligation_rows()

    def test_all_defined_test_functions_are_cited(self):
        cited = {token for tokens in self.rows.values() for token in tokens}
        duplicates = {n: fs for n, fs in self.defined.items() if len(fs) > 1}
        self.assertEqual(duplicates, {}, "test function names must be unique across tests/*.py")
        self.assertTrue(self.defined, "no test functions discovered")
        self.assertEqual(sorted(set(self.defined) - cited), [],
                         "defined test functions cited by no OAIF2 obligation row")

    def test_all_cited_tokens_are_defined(self):
        cited = {token for tokens in self.rows.values() for token in tokens}
        self.assertTrue(cited, "no test tokens cited")
        self.assertEqual(sorted(cited - set(self.defined)), [],
                         "cited tokens name no defined test function (cite function names, not file stems)")

    def test_every_obligation_cites_at_least_one_test(self):
        for oid in OBLIGATION_IDS:
            with self.subTest(obligation=oid):
                cited = set(self.rows.get(oid, [])) & set(self.defined)
                self.assertTrue(cited, f"{oid} cites no defined test function")

    def test_obligation_ids_are_complete(self):
        self.assertEqual(sorted(self.counts), sorted(OBLIGATION_IDS),
                         "requirements.md must contain rows for exactly OAIF2-001..OAIF2-047")
        for oid, count in self.counts.items():
            with self.subTest(obligation=oid):
                self.assertEqual(count, 1, f"{oid} appears in more than one table row")
        for oid, tokens in self.rows.items():
            with self.subTest(obligation=oid):
                self.assertEqual(len(tokens), len(set(tokens)), f"{oid} repeats a cited token")


if __name__ == "__main__":
    unittest.main()
