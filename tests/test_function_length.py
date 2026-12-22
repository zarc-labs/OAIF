"""QA-003 durable gate: no over-long function in the four modules the finding names.

OAIF-QA-003 is a maintainability finding: a function whose body is longer than the
reader can hold at once is where a review stops checking statements and starts
checking the shape of the code. This lane extracts four such functions in
`oaif/__main__.py`, `oaif/composition.py`, `oaif/interop.py` and `oaif/wire.py`
into named helpers without reshaping any value; this module keeps that result from
rotting by gating the source text itself rather than the behaviour.

The ceiling is measured, not invented. Census taken on 2026-12-20 with this same AST
rule (`end_lineno - lineno + 1` over every `ast.FunctionDef`/`ast.AsyncFunctionDef`
reachable in the four declared files, CPython 3.14.10), at the head of this lane:

    91 function definitions, max 87, p99 80, p90 38, median 12
    longest five:
        oaif/composition.py  accumulate_obligations    87   (not touched by this lane)
        oaif/composition.py  validate_composition      80   (not touched by this lane)
        oaif/composition.py  check_seam_declarations   79   (not touched by this lane)
        oaif/__main__.py     main                      76   (151 before this lane)
        oaif/interop.py      _offer_candidate          70   (extracted by this lane)

The same census at the base revision `7fe902161` was: 66 definitions, max 151, with
four over 80 -- `main` 151, `match_offers` 129, `check_seam` 105, `decode` 89.

`MAX_FUNCTION_LINES = 90` is the smallest multiple of ten strictly above the measured
maximum, so the gate bites at the first function that grows past the worst thing in
these files at that census, and it does not require this lane to restructure three functions it
was not asked to touch. Raising it further is a change to this census and must be
argued with a new one.

Re-measured 2026-12-22 at 39b6931298fab1b97776254d23f3fc291a7804f3 with the same AST rule:
101 definitions, max 90, p99 84, p90 38, median 11, four over 80 -- `validate_composition`
90, `check_accumulated_profiles` 84, `accumulate_obligations` 82, `main` 82. The ceiling now
equals the measured maximum instead of sitting above it, so one more line in
`validate_composition` is what turns this gate red. That is a durable ceiling working as
intended, so it is recorded here rather than relieved by raising the constant.
"""

import ast
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MAX_FUNCTION_LINES = 90

#: The files OAIF-QA-003 scopes. `test_long_function_scope_matches_the_requirement`
#: fails if this list and the list cited in specification/requirements.md diverge, so
#: the gate cannot be narrowed by quietly deleting an entry here.
LONG_FUNCTION_SCOPE = (
    "oaif/__main__.py",
    "oaif/composition.py",
    "oaif/interop.py",
    "oaif/wire.py",
)

#: The evidence cell that records this obligation, and the marker inside it that
#: introduces the scope. Kept explicit so the parse below has one anchor to find.
REQUIREMENT_ID = "OAIF2-001"
SCOPE_MARKER = "Function-length scope"

ROW = re.compile(r"^\|\s*(OAIF2-(?:\d{3}))\s*\|(?P<rest>.*)$", re.M)
SCOPED_PATH = re.compile(r"`(oaif/[A-Za-z0-9_]+\.py)`")


def function_lengths(relative_path):
    """(name, line span) for every function definition in a source file."""
    absolute = os.path.join(REPO, relative_path.replace("/", os.sep))
    with open(absolute, "r", encoding="utf-8", newline="") as stream:
        tree = ast.parse(stream.read())
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append((node.name, node.end_lineno - node.lineno + 1))
    return out


def requirement_evidence_cell(requirement_id):
    """The evidence cell of one OAIF2 row, verbatim."""
    path = os.path.join(REPO, "specification", "requirements.md")
    with open(path, "r", encoding="utf-8", newline="") as stream:
        text = stream.read()
    for match in ROW.finditer(text):
        if match.group(1) == requirement_id:
            return match.group("rest")
    raise AssertionError("no %s row in specification/requirements.md" % requirement_id)


class FunctionLengthGate(unittest.TestCase):
    def test_function_length_ceiling_holds_in_the_declared_files(self):
        """Every function in the scoped files stays at or below the measured ceiling.

        Assertion shape is a CEILING: an over-long function turns this red, a shorter
        one never does. Scope is non-empty and every file is checked, so a file that
        fails to parse surfaces here rather than silently contributing zero functions.
        """
        self.assertTrue(LONG_FUNCTION_SCOPE, "declared scope is empty")
        offenders, measured = [], 0
        for relative in LONG_FUNCTION_SCOPE:
            absolute = os.path.join(REPO, relative.replace("/", os.sep))
            self.assertTrue(os.path.isfile(absolute), "declared scope file missing: " + relative)
            for name, lines in function_lengths(relative):
                measured += 1
                if lines > MAX_FUNCTION_LINES:
                    offenders.append("%s::%s is %d lines" % (relative, name, lines))
        self.assertGreater(measured, 40,
                           "census found only %d definitions; the scope stopped matching real source"
                           % measured)
        self.assertEqual([], offenders,
                         "functions over the measured %d-line ceiling (OAIF-QA-003)"
                         % MAX_FUNCTION_LINES)

    def test_long_function_scope_matches_the_requirement(self):
        """The declared file list is the one the requirement cites, so the gate cannot narrow.

        Assertion shape is EXACT SET EQUALITY in both directions: dropping a file from
        `LONG_FUNCTION_SCOPE` goes red, and so does adding one the requirement does not
        name. The independent anchor is the evidence cell of the OAIF2 row, not this file.
        """
        cell = requirement_evidence_cell(REQUIREMENT_ID)
        position = cell.find(SCOPE_MARKER)
        self.assertNotEqual(-1, position,
                            "%s evidence cell does not state the %r scope"
                            % (REQUIREMENT_ID, SCOPE_MARKER))
        cited = SCOPED_PATH.findall(cell[position:])
        self.assertEqual(sorted(set(LONG_FUNCTION_SCOPE)), sorted(set(cited)),
                         "LONG_FUNCTION_SCOPE diverges from the files cited under %s %s"
                         % (REQUIREMENT_ID, SCOPE_MARKER))
        self.assertEqual(len(cited), len(set(cited)),
                         "the cited scope names a file more than once")


if __name__ == "__main__":
    unittest.main()
