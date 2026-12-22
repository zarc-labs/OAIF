"""The capability matrix's structural gate, exercised with matched refusals.

``specification/semantics.md`` section 11 names this module as the enforcement
behind ``governance/capability-matrix.json``, and ``oaif/semantics.check_matrix``
implements every refusal the matrix can earn. Before this file existed the
checker had no caller anywhere in ``tests/``, so the sentence was true about the
function and false about the gate: a matrix row could cite a deleted test, carry
a state above the repository's self-claim ceiling, or name a location that is
not in the tree, and nothing in the suite would notice. Each refusal listed in
that docstring is mirrored here by a tamper on a deep copy, and each tamper is
preceded by the assertion that the unmutated copy passes, so a mutation that
stops biting turns this suite red instead of passing silently.

Limits, stated rather than implied. This module checks the matrix's
self-description. It does not qualify an implementation, run a target, record a
reviewer or an approval date, or certify compliance: the matrix itself is capped
at ``PARTIALLY_IMPLEMENTED`` and ``PARTIALLY_VERIFIED`` by
``oaif.semantics.MATRIX_STATES`` and ``MATRIX_VERIFICATIONS``, and this gate
enforces that cap rather than raising it. ``known_tests`` is read from the
``def test_`` names committed under ``tests/``, so an evidence token that stops
existing is a finding here; no test name is invented to satisfy a row, and a row
that loses its evidence is made to say so.
"""

from __future__ import annotations

import ast
import copy
import json
import re
import unittest

try:
    from probe_bounds import GIT_BOUND_SECONDS, check_output_bounded
except ImportError:  # pragma: no cover - the repo-root import form
    from tests.probe_bounds import GIT_BOUND_SECONDS, check_output_bounded

from oaif import __version__, register, semantics as S
from oaif.contract import ROOT, InvalidContract

MATRIX_PATH = ROOT / "governance" / "capability-matrix.json"
REGISTER_PATH = ROOT / "governance" / "completion-register.json"
TESTS_DIR = ROOT / "tests"


def matrix_document():
    return json.loads(MATRIX_PATH.read_text(encoding="utf-8"))


def expected_format():
    """The format string carries the candidate identity, so it is derived, not literal."""
    return f"oaif.capability-matrix/{__version__}"


def committed_test_names():
    """Every ``def test_`` name under ``tests/test_*.py``, the same discovery ``unittest`` runs."""
    names = set()
    for module in sorted(TESTS_DIR.glob("test_*.py")):
        try:
            tree = ast.parse(module.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                names.add(node.name)
    return names


def tracked_paths():
    """The index inventory, so an untracked scratch file cannot satisfy a location."""
    out = check_output_bounded(["git", "ls-files", "-z"], cwd=str(ROOT), bound=GIT_BOUND_SECONDS)
    return {rel for rel in out.decode("utf-8", "surrogateescape").split("\0") if rel}


_CAP_ID = re.compile(r"CAP-[A-Z0-9]+(?:_[A-Z0-9]+)*")


def section_six_ids():
    """The capability ids the completion register tracks, which the matrix must cover exactly."""
    return sorted(set(_CAP_ID.findall(REGISTER_PATH.read_text(encoding="utf-8"))))


class MatrixHarness(unittest.TestCase):
    """Shared inputs, plus the control that says a tamper is able to bite."""

    def setUp(self):
        self.matrix = matrix_document()
        self.known_tests = committed_test_names()
        self.tree = tracked_paths()
        self.domains = register.DOMAINS
        self.defaults = dict(expected_format=expected_format(),
                             known_tests=self.known_tests,
                             tree_files=self.tree,
                             domains=self.domains)

    def check(self, matrix, **overrides):
        args = dict(self.defaults)
        args.update(overrides)
        return S.check_matrix(matrix, **args)

    def refuses(self, mutate, **kwargs):
        """Assert the pristine copy passes, then that this exact mutation is refused."""
        clean = matrix_document()
        self.check(clean, **kwargs)
        tampered = copy.deepcopy(clean)
        mutate(tampered)
        with self.assertRaises(InvalidContract):
            self.check(tampered, **kwargs)


class CapabilityMatrixGate(MatrixHarness):
    def test_committed_matrix_passes(self):
        states = self.check(self.matrix)
        self.assertTrue(states, "an empty matrix credits nothing and hides everything")
        self.assertEqual(set(states), set(self.matrix["capabilities"]))

    def test_checker_returns_the_per_id_state_pairs(self):
        states = self.check(self.matrix)
        for cid, pair in states.items():
            row = self.matrix["capabilities"][cid]
            self.assertEqual(pair, (row["implementation_status"], row["verification_status"]))

    def test_format_carries_the_candidate_identity(self):
        self.assertEqual(self.matrix["format"], expected_format())
        self.refuses(lambda m: m.update(format="oaif.capability-matrix/0.0.0"))

    def test_document_is_an_object_with_two_keys(self):
        self.refuses(lambda m: m.update(extra="x"))

    def test_ids_obey_the_cap_slug_grammar(self):
        self.refuses(lambda m: m["capabilities"].update({"not-a-cap-id": copy.deepcopy(
            m["capabilities"][sorted(m["capabilities"])[0]])}))

    def test_matrix_covers_the_register_census_exactly(self):
        # The census is compared, never hardcoded: a row added or dropped on one side only is
        # the disagreement this test exists to notice.
        ids = section_six_ids()
        self.assertTrue(ids, "the completion register names no capability ids at all")
        self.assertEqual(ids, sorted(self.matrix["capabilities"]),
                         "the matrix and the completion register disagree about which capabilities exist")
        self.refuses(lambda m: m["capabilities"].pop(sorted(m["capabilities"])[0]),
                     expected_ids=ids)

    def test_entry_fields_are_a_closed_set(self):
        first = sorted(self.matrix["capabilities"])[0]

        def drop(row):
            del row["capabilities"][first]["limitations"]
        self.refuses(drop)

    def test_states_stay_below_the_self_claim_ceiling(self):
        first = sorted(self.matrix["capabilities"])[0]
        for field, vocabulary in (("implementation_status", S.MATRIX_STATES),
                                  ("verification_status", S.MATRIX_VERIFICATIONS)):
            above = "SOFTWARE_VERIFIED"
            self.assertNotIn(above, vocabulary, "the ceiling moved, so this tamper no longer bites")
            self.refuses(lambda row, f=field: row["capabilities"][first].update({f: above}))

    def test_domain_vocabulary_is_the_register_s(self):
        first = sorted(self.matrix["capabilities"])[0]
        self.assertIn(self.matrix["capabilities"][first]["domain"], self.domains)
        self.refuses(lambda row: row["capabilities"][first].update(domain="Unlisted Domain"))

    def test_family_table_names_exactly_the_four(self):
        first = sorted(self.matrix["capabilities"])[0]
        self.refuses(lambda row: row["capabilities"][first]["families"].pop(S.MATRIX_FAMILIES[0]))

    def test_dispositions_are_one_of_the_five(self):
        first = sorted(self.matrix["capabilities"])[0]
        self.refuses(lambda row: row["capabilities"][first]["families"].update(
            {S.MATRIX_FAMILIES[0]: "MAGIC"}))

    def test_not_implemented_row_may_not_execute_a_family(self):
        target = next(cid for cid, row in self.matrix["capabilities"].items()
                      if any(d in S._EXECUTED for d in row["families"].values()))

        def flip(row):
            row["capabilities"][target]["implementation_status"] = "NOT_IMPLEMENTED"
        self.refuses(flip)

    def test_outstanding_row_names_its_next_action(self):
        target = next(cid for cid, row in self.matrix["capabilities"].items()
                      if row["implementation_status"] in S._OUTSTANDING)

        def blank(row):
            row["capabilities"][target]["next_action"] = "   "
        self.refuses(blank)

    def test_claimed_capability_carries_evidence(self):
        target = next(cid for cid, row in self.matrix["capabilities"].items()
                      if row["implementation_status"] != "NOT_IMPLEMENTED")

        def strip(row):
            row["capabilities"][target]["evidence"] = []
        self.refuses(strip)

    def test_verification_claim_carries_evidence(self):
        target = next(cid for cid, row in self.matrix["capabilities"].items()
                      if row["verification_status"] != "NOT_RUN")

        def strip(row):
            row["capabilities"][target]["evidence"] = []
        self.refuses(strip)

    def test_limitations_may_not_be_blank(self):
        first = sorted(self.matrix["capabilities"])[0]
        self.refuses(lambda row: row["capabilities"][first].update(limitations=" "))

    def test_cited_test_tokens_exist_in_the_suite(self):
        cited = set()
        for row in self.matrix["capabilities"].values():
            cited.update(t for t in row["evidence"] if S._TEST_TOKEN.fullmatch(t))
        self.assertTrue(cited, "no matrix row cites a test, so this gate cannot bite")
        self.assertEqual(cited - self.known_tests, set(),
                         "the matrix cites a test name no committed test defines")
        ghost = "test_this_name_is_not_defined_anywhere"
        target = sorted(self.matrix["capabilities"])[0]
        self.refuses(lambda row: row["capabilities"][target]["evidence"].append(ghost))

    def test_cited_paths_and_locations_are_tracked_files(self):
        paths = set()
        for row in self.matrix["capabilities"].values():
            paths.update(c for c in row["evidence"] if "/" in c and "#" not in c)
            paths.update(row["locations"])
        self.assertTrue(paths, "no matrix row names a file, so this gate cannot bite")
        self.assertEqual(paths - self.tree, set(),
                         "the matrix names a path that is not in the tree")
        target = sorted(self.matrix["capabilities"])[0]
        self.refuses(lambda row: row["capabilities"][target]["locations"].append(
            "oaif/a_file_that_does_not_exist.py"))

    def test_locations_are_a_non_empty_list(self):
        first = sorted(self.matrix["capabilities"])[0]
        self.refuses(lambda row: row["capabilities"][first].update(locations=[]))

    def test_matrix_rows_share_the_document_object_type(self):
        self.refuses(lambda row: row.__setitem__("capabilities", [1, 2, 3]))


if __name__ == "__main__":
    unittest.main()
