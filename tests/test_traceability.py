"""Anti-drift gate for the candidate requirements trace in specification/requirements.md.

Every defined test function must be cited by at least one OAIF2 obligation row, every
cited token must name a real test function, obligation ids must form one contiguous
series starting at OAIF2-001 that matches the count in the closing prose, and every
row must cite at least one defined test function. Citations are function names, not
file names. A red run here means evidence drifted from the document, never that a
gate may be treated as approved; approval requires a real decision record outside CI.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIREMENTS = ROOT / "specification" / "requirements.md"
CORE = ROOT / "specification" / "core.md"
TESTS_DIR = ROOT / "tests"
ROW = re.compile(r"^\|\s*(OAIF2-(\d{3}))\s*\|", re.M)
TOKEN = re.compile(r"test_[A-Za-z0-9_]+")
DEF = re.compile(r"^\s*def\s+(test_[A-Za-z0-9_]+)\s*\(", re.M)
CLAIM = re.compile(r"These (\d+) candidate obligations")
# Section 7 of core.md restates every obligation identifier as an RFC 2119 clause. The heading is
# matched so the register cannot be detached from the document it claims to bind to.
REGISTER_HEADING = "## 7. Normative obligation register"
REGISTER_CLAUSE = re.compile(r"^- (OAIF2-\d{3}) [—-] (.+)$", re.M)
MODAL = re.compile(r"\bMUST NOT\b|\bMUST\b|\bMAY\b")
# The block every test module ends with, so a module can also be run as a script rather
# than only through a runner that already knows its file name.
MAIN_GUARD = 'if __name__ == "__main__":'


def defined_functions():
    """Map every defined test function name to the files that define it."""
    found = {}
    for path in sorted(TESTS_DIR.glob("test_*.py")):
        for name in DEF.findall(path.read_text(encoding="utf-8")):
            found.setdefault(name, []).append(path.name)
    return found


def has_guard(text):
    """True when a module body ends in the standalone entry point."""
    return MAIN_GUARD in text


def unguarded_modules():
    """Test modules that no longer carry the standalone entry point.

    Only tests/test_*.py is censused: tests/peers holds peer programs with their own entry points
    that discovery never collects, so a guard there would be decoration.
    """
    return sorted(path.name for path in TESTS_DIR.glob("test_*.py")
                  if not has_guard(path.read_text(encoding="utf-8")))


def obligation_rows():
    """Return (id -> cited test tokens, id -> row count, prose count) from requirements.md."""
    text = REQUIREMENTS.read_text(encoding="utf-8")
    rows = {}
    counts = {}
    for line in text.splitlines():
        match = ROW.match(line)
        if match:
            rows.setdefault(match.group(1), []).extend(TOKEN.findall(line))
            counts[match.group(1)] = counts.get(match.group(1), 0) + 1
    claim = CLAIM.search(text)
    return rows, counts, (int(claim.group(1)) if claim else None)


class Traceability(unittest.TestCase):
    def setUp(self):
        self.assertTrue(REQUIREMENTS.is_file(), f"missing {REQUIREMENTS}")
        self.assertTrue(CORE.is_file(), f"missing {CORE}")
        self.core = CORE.read_text(encoding="utf-8")
        self.defined = defined_functions()
        self.rows, self.counts, self.prose_count = obligation_rows()

    def register_clauses(self):
        """The section 7 clause map, refusing an absent heading rather than reading it as empty."""
        if REGISTER_HEADING not in self.core:
            raise AssertionError(f"specification/core.md no longer declares {REGISTER_HEADING!r}; "
                                 "the obligation register must stay joined to the trace table")
        body = self.core.split(REGISTER_HEADING, 1)[1]
        return {m[1]: m[2] for m in REGISTER_CLAUSE.finditer(body)}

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
        self.assertTrue(self.rows, "no obligation rows parsed")
        for oid in self.rows:
            with self.subTest(obligation=oid):
                cited = set(self.rows[oid]) & set(self.defined)
                self.assertTrue(cited, f"{oid} cites no defined test function")

    def test_obligation_ids_are_complete(self):
        highest = max(int(oid.removeprefix("OAIF2-")) for oid in self.counts)
        expected = [f"OAIF2-{n:03d}" for n in range(1, highest + 1)]
        self.assertEqual(sorted(self.counts), expected,
                         "obligation ids must be one contiguous series from OAIF2-001")
        self.assertEqual(self.prose_count, highest,
                         "the closing prose obligation count must match the table rows")
        for oid, count in self.counts.items():
            with self.subTest(obligation=oid):
                self.assertEqual(count, 1, f"{oid} appears in more than one table row")
        for oid, tokens in self.rows.items():
            with self.subTest(obligation=oid):
                self.assertEqual(len(tokens), len(set(tokens)), f"{oid} repeats a cited token")

    def test_no_obligation_rests_only_on_shared_fixtures(self):
        """Every obligation needs at least one piece of evidence written for it.

        A test cited by many rows is a sweep, not a demonstration: it would pass while the
        obligation it is cited for went unexercised. The threshold is derived from the table's
        own citation fan-in rather than from a hand-kept list of fixture names, so adding a
        shared sweep tightens the rule instead of letting it rot.
        """
        shared_ceiling = 2
        fan = {}
        for tokens in self.rows.values():
            for token in set(tokens) & set(self.defined):
                fan[token] = fan.get(token, 0) + 1
        self.assertTrue(fan, "no obligation cites a defined test function")
        thin = sorted(oid for oid, tokens in self.rows.items()
                      if not any(fan[t] <= shared_ceiling
                                 for t in set(tokens) & set(self.defined)))
        self.assertEqual(thin, [],
                         f"obligations cited only by tests each shared across more than "
                         f"{shared_ceiling} rows")

    def test_every_test_module_runs_standalone(self):
        """A module without an entry point runs only through a runner that names it.

        The audit item asked for nine guards to be added; this stops them silently going missing
        again. The check is a convention gate rather than a measurement of the thing it bounds, so
        an empty census is a verdict and not a tautology.
        """
        # Positive control: the reader is shown to see the guard in its own module, and to stop
        # seeing it when the spelling changes, before an empty census is accepted as a pass.
        sample = (TESTS_DIR / "test_digest_index.py").read_text(encoding="utf-8")
        self.assertTrue(has_guard(sample), "the reader no longer recognises a guarded module")
        self.assertFalse(has_guard(sample.replace(MAIN_GUARD, "if False:")),
                         "the reader reports a guard it cannot see, so the census would be vacuous")
        missing = unguarded_modules()
        self.assertEqual(missing, [], "test modules without a standalone entry point: "
                                      + ", ".join(missing))

    def test_register_clauses_carry_a_modal_verb(self):
        clauses = self.register_clauses()
        self.assertTrue(clauses, "section 7 parsed no obligation clauses")
        for oid, text in sorted(clauses.items()):
            with self.subTest(obligation=oid):
                self.assertTrue(MODAL.search(text),
                                f"{oid} states no MUST, MUST NOT or MAY obligation")

    def test_register_modal_vocabulary_is_closed(self):
        """Only the verbs section 1 declares may obligate a row, so a synonym cannot smuggle a
        second, ungoverned strength of requirement into the register."""
        clauses = self.register_clauses()
        stray = re.compile(r"\b(?:shall|should|will|cannot|can|must)\b")
        for oid, text in sorted(clauses.items()):
            with self.subTest(obligation=oid):
                self.assertIsNone(stray.search(text),
                                  f"{oid} uses a modal outside the declared vocabulary")

    def test_every_obligation_has_a_normative_clause(self):
        missing = sorted(set(self.counts) - set(self.register_clauses()))
        self.assertEqual(missing, [],
                         "obligation ids with no RFC 2119 clause in specification/core.md section 7")

    def test_every_normative_clause_names_a_declared_obligation(self):
        extra = sorted(set(self.register_clauses()) - set(self.counts))
        self.assertEqual(extra, [],
                         "section 7 obligates an identifier the trace table does not declare")


if __name__ == "__main__":
    unittest.main()
