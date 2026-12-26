"""OAIF-QA-017: the environment record must be re-derivable, not remembered.

The register found that eight restricted model projections are reference-only with native conformance
not assessed, and that this tree also carried an undated tool inventory that read as a present-tense
claim about any machine. Two things were wrong with that, and only one of them is fixable here.

The unfixable half stays open and is named as open: an admitted native toolchain pin set is an owner
decision recorded in ``requirements-verification.txt``, and external validator evidence for the eight
families is an artifact this repository does not hold. Nothing in this suite claims a compiler was run,
a schema was checked by an independent implementation, a version was pinned, or a model was admitted.
Every one of the eight stays restricted, ``native_tool_conformance`` stays ``NOT_ASSESSED``, and the
release record is untouched.

What is fixable is that the record became a measurement with provenance instead of prose, and that its
checkable limbs are re-derived at run time from files rather than restated:

* the revision and date the record cites must be a real commit this tree descends from, so a
  provenance line cannot be invented (``oaif/baseline.py`` uses the same plumbing for the same reason);
* every version the record quotes as an authority must equal the row the requirement file states, and
  every condition label must agree with the authority it quotes beside it;
* the profile table must name exactly the set ``oaif.profile_registry`` declares, in its order, with
  each row's technology prose read from that registry and each fixture file present on disk;
* the plans and artifacts must carry the restriction token, and no emission site anywhere in ``oaif``
  may assign ``native_tool_conformance`` a value other than ``NOT_ASSESSED``;
* the location citations must resolve to lines that actually state the claim they are given for.

The measurement trap this design is built around: a hosted runner and a developer machine have
different environments, so a test asserting "protoc is absent" would be wrong somewhere and a green
run would prove nothing about the candidate. The census below is therefore *classified* by this suite
and never *decided* by it -- see
``test_er_presence_census_is_derived_data_and_names_no_host_verdict``, which asserts only that the
classification is total, closed and keyed by the record, and proves the classifier measures something
by running it over the pairs the record's own labels describe. Every host-dependent figure in the
record is a dated observation of one named host at one named revision.

Importing this module needs a git checkout for one test, exactly as ``tests/test_baseline.py`` and
``tests/test_freeze_integrity.py`` do; an archive extraction without ``.git`` errors there and that is
an artifact of the copy, never a candidate result.
"""
import ast
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from oaif.baseline import MANIFEST, _HEX40
from oaif.catalog import PROFILE_GROUPS, entries, summary
from oaif.contract import ROOT, load
from oaif import models

# Both spellings are tried: discovery puts tests/ on the path, `python -m unittest tests.<mod>`
# puts only the repository root there. Every child process this module starts is routed
# through this one bounded helper, so no probe can hang the campaign (OAIF-QA-020).
try:
    from probe_bounds import GIT_BOUND_SECONDS, run_bounded
except ImportError:
    from tests.probe_bounds import GIT_BOUND_SECONDS, run_bounded

# The pin reader and the installed-version reader are already owned elsewhere; a fourth copy of either
# would be exactly the second authority this lane is meant to remove.
try:
    from test_native_bindings import installed_version, requirement_pin
    from test_spec_claims import requirement_pins
except ImportError:
    from tests.test_native_bindings import installed_version, requirement_pin
    from tests.test_spec_claims import requirement_pins

VERIFICATION = ROOT / "governance" / "verification.md"
BINDINGS = ROOT / "bindings" / "README.md"
VERIFY_YML = ROOT / ".github" / "workflows" / "verify.yml"
PINS = ROOT / "requirements-verification.txt"
FIXTURES = ROOT / "examples" / "bindings" / "models"
CONTRACT = ROOT / "examples" / "bindings" / "observation.yaml"
SECTION = "### Environment record for the restricted model projections (OAIF-QA-017)"
SECTION_TITLE = "Environment record for the restricted model projections"
BLOCKERS = "### Observed local blockers for the remaining campaign"

CENSUS_HEADER = "Declared input"
MODEL_HEADER = "Model profile"

# The four condition tokens the record's own vocabulary defines. ``PRESENT`` alone is reserved for an
# input the repository declares no version authority for, which is why it is not interchangeable with
# the two _PIN readings.
ABSENT = "ABSENT"
OFF_PIN = "PRESENT_OFF_PIN"
ON_PIN = "PRESENT_ON_PIN"
UNPINNED = "PRESENT"
CONDITIONS = (ABSENT, OFF_PIN, ON_PIN, UNPINNED)
PINNED_CONDITIONS = (ABSENT, OFF_PIN, ON_PIN)

# Authority kinds, read off the record's own wording rather than guessed from the input name.
PIN_ROW = "REQUIREMENT_PIN"
NO_PIN = "NO_REQUIREMENT_PIN"
WORKFLOW = "WORKFLOW_INPUT"
NO_PIN_MARKER = "no requirement row"

# The three procedures the census's derivation column is allowed to name. A row that invents a fourth
# makes the record unre-derivable, which is the defect this lane is closing.
PATH_PROBE = "PATH lookup"
METADATA_PROBE = "installed distribution metadata"
INTERPRETER_PROBE = "the interpreter that ran the suite reports its own version"
# A PATH probe answers presence, not a version, so it reaches the classifier as a marker that can only
# ever read PRESENT or ABSENT -- an unpinned tool has no authority to agree or disagree with.
PRESENCE_MARKER = "present"

SCOPE_TOKEN = "ONE_MEMBER_MODEL_REVIEW_ONLY"
PROJECTION_TOKEN = "EXACT_RESTRICTED_PROJECTION"
CONFORMANCE_KEY = "native_tool_conformance"
NOT_ASSESSED = "NOT_ASSESSED"

PIN_LINE = re.compile(r"\A([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s;#]+)\Z")
PIN_QUOTE = re.compile(r"(?<![A-Za-z0-9._-])([A-Za-z0-9][A-Za-z0-9._-]*)==([0-9][A-Za-z0-9.]*)")
MEASURED = re.compile(r"\((\d+(?:\.\d+)*(?:[A-Za-z0-9.+-]*))\)")
ISO_DATE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")
ROW_COUNT = re.compile(r"\((\d+) such rows at this revision")
INCLUDE_LINE = re.compile(r"include on its line (\d+)")
WORKFLOW_ROW = re.compile(r"\Aworkflow python-version (\S+)")
TOTALS = re.compile(r"classified (\d+) of the (\d+) requirement rows `ABSENT`, (\d+) "
                    r"`PRESENT_OFF_PIN` \(the \w+ `PRESENT_OFF_PIN` requirement rows named above "
                    r"plus ([^)]*)\) and (\d+) `PRESENT_ON_PIN`")
EXTRA_NAMES = re.compile(r",\s*|\s+and\s+")
FILE_CITATION = re.compile(r"`((?:bindings|governance|specification|oaif|examples|tests)/[\w./-]+?"
                           r"\.(?:md|py|json|txt)):(\d{1,4})(?:-(\d{1,4}))?")

# What each corrected citation in the record is offered as evidence for. The tokens are the record's own
# claims about those lines, so a citation that drifts away from the sentence it points at contradicts a
# statement the record makes, and a reworded paragraph invalidates the pointer rather than the prose.
CITATION_CLAIMS = {
    ("bindings/README.md", 58, 58): ("examples/bindings/models", "not run"),
    ("bindings/README.md", 45, 45): ("exact model projection", "not a native toolchain qualification"),
    ("oaif/models.py", 274, 276): (PROJECTION_TOKEN, CONFORMANCE_KEY, NOT_ASSESSED),
    ("oaif/models.py", 143, 143): (SCOPE_TOKEN,),
    ("oaif/dds_types.py", 41, 41): (CONFORMANCE_KEY, NOT_ASSESSED),
    # Moved 316 -> 325 on 2026-12-25 with the wave-6 freeze-verifier edit that inserted nine lines
    # above it; measured rather than offset, because the claim is a single line and the gate reads the
    # window at this revision: `git show 9cc97965:oaif/baseline.py | sed -n '316p'` and
    # `sed -n '325p'` of the committed file both land on the `release_eligibility: "BLOCKED"` row.
    ("oaif/baseline.py", 325, 325): ("release_eligibility", '"BLOCKED"'),
}
# The model table is checked against the registry instead of against a fixed phrase, below.
MODEL_TABLE_CITATION = ("bindings/README.md", 47, 56)
# The mis-attribution this lane corrects: cited by the register for the projection claim, and in fact
# rows of the native table. It stays in the record as a dated statement of what the register said, and
# the negative control below is what would have caught it the first time.
MIS_CITATION = ("bindings/README.md", 65, 68)
NATIVE_ROWS = ("mpi_openmpi_u32", "mcp_resource_u32", "onnx_cpu_identity_u32", "canfd_linux_abi_u32")


def normalize(name):
    """The key form ``test_spec_claims.requirement_pins`` uses, so both sides of a match agree."""
    return name.lower().replace("_", "-")


def section_text():
    """The environment record alone: its heading, its body, and the line the heading sits on.

    Bounded at the next heading of any level on purpose. A reader that took the section "to the end of
    the file" would silently start classifying rows added beneath it later, which is how an inventory
    grows a row nobody reviewed.
    """
    text = VERIFICATION.read_text(encoding="utf-8")
    if SECTION not in text:
        raise AssertionError("governance/verification.md no longer holds the environment record; the "
                             "dated census this suite re-derives has been removed or reworded")
    at = text.index(SECTION)
    rest = text[at + len(SECTION):]
    stop = min((position for marker in ("\n## ", "\n### ", "\n#### ")
                if (position := rest.find(marker)) >= 0), default=len(rest))
    bounded = text[at:at + len(SECTION) + stop]
    return bounded, bounded[len(SECTION):], text.count("\n", 0, at) + 1


def markdown_rows(text, first_header_cell):
    """The data rows of the table whose header starts with ``first_header_cell``, as cell lists.

    The header is matched exactly once: two tables in one document with the same opening cell would
    make a row set ambiguous, and an ambiguous reader silently reads the wrong half of the record.
    """
    lines = text.splitlines()
    found = [i for i, line in enumerate(lines)
             if line.startswith("|")
             and [c.strip() for c in line.strip().strip("|").split("|")][0] == first_header_cell]
    if len(found) != 1:
        raise AssertionError(f"{first_header_cell!r} heads {len(found)} tables in the record; a table "
                             "reader cannot tell which half of the census a row belongs to")
    rows = []
    for line in lines[found[0] + 2:]:
        if not line.startswith("|"):
            break
        rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    if not rows:
        raise AssertionError(f"the {first_header_cell!r} table has no rows, so it records nothing")
    return rows


def census():
    """The record's tool census as ``(input, authority, condition, derivation)`` per row."""
    text, _, _ = section_text()
    return [(cells[0].strip("`"), cells[1], cells[2], cells[3])
            for cells in markdown_rows(text, CENSUS_HEADER)]


def condition_cell(cell):
    """Split a condition cell into its token and its quoted measured version, if any."""
    match = MEASURED.search(cell)
    return cell.split()[0], (match.group(1) if match else None)


def authority_kind(authority_cell):
    """Which file owns the version this row is allowed to quote, read off the row's own wording."""
    if WORKFLOW_ROW.match(authority_cell):
        return WORKFLOW
    if NO_PIN_MARKER in authority_cell:
        return NO_PIN
    quoted = PIN_QUOTE.findall(authority_cell)
    if len(quoted) == 1:
        return PIN_ROW
    raise AssertionError(f"authority cell {authority_cell!r} quotes {len(quoted)} requirement pins; "
                         "a row has exactly one version authority, none, or the workflow input")


def authority_version(authority):
    """The version the row's own authority states, from the file that states it."""
    kind = authority_kind(authority)
    if kind == WORKFLOW:
        return workflow_input("python-version")
    if kind == NO_PIN:
        return None
    return PIN_QUOTE.findall(authority)[0][1]


def classify(pinned, observed):
    """The condition a (authority, observed) pair earns. Total, closed and host-independent.

    This is the derivation the census's "How that condition was derived" cell names: two version
    strings, or None for the authority where the repository declares no version at all, and one token
    out. Kept as a pure function so the suite can prove the classification discriminates: a function
    that returned the same token for every input would satisfy any record.
    """
    if pinned is None:
        return UNPINNED if observed is not None else ABSENT
    if observed is None:
        return ABSENT
    return ON_PIN if observed == pinned else OFF_PIN


def git(*args):
    """Read-only git plumbing, the same calls ``oaif/baseline.py`` uses for the same question."""
    return run_bounded(["git", *args], cwd=ROOT, capture_output=True, text=True,
                       bound=GIT_BOUND_SECONDS)


def verification_pin_rows():
    """The ``name==version`` rows of ``requirements-verification.txt`` only, in file order."""
    rows = []
    for line in PINS.read_text(encoding="utf-8").splitlines():
        match = PIN_LINE.match(line.strip())
        if match:
            rows.append(match.groups())
    return rows


def workflow_input(name):
    """The value the consolidated job hands an actions input, read from the workflow that runs it."""
    match = re.search(rf"^\s*{re.escape(name)}:\s*'([^']+)'", VERIFY_YML.read_text(encoding="utf-8"),
                      re.M)
    if not match:
        raise AssertionError(f".github/workflows/verify.yml no longer declares {name!r}; the record "
                             "cannot cite an authority the job does not set")
    return match.group(1)


def model_table():
    """The record's restricted-projection table as (profile, technology, catalog id, artifact, state)."""
    text, _, _ = section_text()
    return [(cells[0].strip("`"), cells[1], cells[2].strip("`"), cells[3].strip("`"), cells[4])
            for cells in markdown_rows(text, MODEL_HEADER)]


def cited_locations(text):
    """Every (path, start, end) file:line citation a record states, in the form it writes them."""
    return {(match.group(1), int(match.group(2)), int(match.group(3) or match.group(2)))
            for match in FILE_CITATION.finditer(text)}


class EnvironmentRecord(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.text, self.body, self.first_line = section_text()
        self.pins = requirement_pins()

    def test_er_record_binds_each_measurement_to_a_revision_and_date(self):
        """The record says when and against what it was measured, and names a real commit.

        The finding this lane answers is a present-tense inventory with no provenance, so the first
        limb is that the replacement cannot be anonymous: it names an ISO date and a 40-hex revision,
        and each revision it names is a commit object this tree descends from. The control is the same
        reader applied to a well-formed hash that exists nowhere in this lineage -- the check is the
        ancestry, not the shape of the string.
        """
        self.assertIn("Recorded 20", self.body,
                      "the environment record no longer opens with the date it was measured on")
        self.assertTrue(ISO_DATE.findall(self.body), "no ISO date in the environment record")
        against = re.search(r"Recorded \d{4}-\d{2}-\d{2} against revision `([0-9a-f]{40})`", self.body)
        self.assertIsNotNone(against, "the record does not name the revision it measured, so the "
                             "inventory has become a present-tense claim again")
        named = set(_HEX40.findall(self.body))
        self.assertIn(against.group(1), named)
        head = git("rev-parse", "HEAD")
        self.assertEqual(head.returncode, 0,
                         "no readable HEAD, so the record's revisions cannot be placed in this lineage")
        for revision in sorted(named | {"0" * 40}):
            with self.subTest(revision=revision):
                known = git("cat-file", "-e", revision + "^{commit}").returncode == 0
                ancestor = git("merge-base", "--is-ancestor", revision, "HEAD").returncode == 0
                if revision == "0" * 40:
                    self.assertFalse(known and ancestor,
                                     "a hash that resolves nowhere in this repository read as an "
                                     "in-lineage revision; the ancestry test proves nothing")
                    continue
                self.assertTrue(known, f"the record cites {revision}, which this repository has no such "
                                "commit for; a provenance line must name a revision the reader can "
                                "resolve")
                self.assertTrue(ancestor, f"the record cites {revision} as the state it measured, which "
                                "does not descend to this tree; either name a revision of this lineage "
                                "or date it as a record of another one")
        # The stale inventory keeps its figures and loses its tense: the section that still carries it
        # must now say which revision it measured, or the new record would be a second orphan claim.
        blockers = VERIFICATION.read_text(encoding="utf-8")
        at = blockers.index(BLOCKERS)
        paragraph = blockers[at:blockers.index("\n- ", at)]
        self.assertRegex(paragraph, r"20\d{2}-\d{2}-\d{2}",
                         f"VERIFICATION:{self.first_line}: the blockers section states an environment "
                         "inventory again without saying when it was taken")
        self.assertIn(SECTION_TITLE, paragraph,
                      "the blockers inventory no longer points at the dated record that re-measures it")

    def test_er_census_authorities_are_the_requirement_file_and_nothing_else(self):
        """Each census row names one authority, and that authority is the row the file states.

        The version quoted in the record is compared with the installer's file, never with a second
        copy of itself: re-pinning ``flatbuffers`` without moving the record turns this red, and so does
        a row that quietly claims ``no requirement row`` for a distribution the file does pin.
        """
        rows = census()
        self.assertGreaterEqual(len(rows), 10,
                                f"the census table holds {len(rows)} rows; the record was rewritten "
                                "below the size of the inventory it corrects")
        pinned_rows = 0
        for name, authority, condition, _ in rows:
            with self.subTest(input=name):
                kind = authority_kind(authority)
                if kind == NO_PIN:
                    self.assertNotIn(normalize(name), self.pins,
                                     f"{name} is recorded as having no requirement row, but a "
                                     "requirement file pins it; the record must state the pin instead")
                    self.assertIsNone(requirement_pin(name),
                                      f"{name} claims no requirement row, yet requirement_pin resolves "
                                      f"{requirement_pin(name)}")
                    continue
                if kind == WORKFLOW:
                    quoted = WORKFLOW_ROW.match(authority).group(1)
                    self.assertEqual(quoted, workflow_input("python-version"),
                                     "the record quotes the consolidated job at python-version "
                                     f"{quoted}, but .github/workflows/verify.yml sets "
                                     f"{workflow_input('python-version')}")
                    continue
                pinned_rows += 1
                quoted_name, quoted_version = PIN_QUOTE.findall(authority)[0]
                self.assertEqual(normalize(quoted_name), normalize(name),
                                 f"the {name} row quotes {quoted_name}=={quoted_version}: a row's "
                                 "version authority must be that input's own requirement row")
                self.assertIn(normalize(quoted_name), self.pins,
                              f"the {name} row quotes {quoted_name}=={quoted_version}, which no "
                              "requirement file pins")
                self.assertEqual(quoted_version, self.pins[normalize(quoted_name)],
                                 f"the record states {quoted_name}=={quoted_version} but "
                                 "requirements-verification.txt pins "
                                 f"{quoted_name}=={self.pins[normalize(quoted_name)]}; the prose and "
                                 "the pin move as one change or not at all")
        self.assertGreaterEqual(pinned_rows, 5,
                                f"only {pinned_rows} census rows carry a requirement authority; the "
                                "check has been reworded out of the table")

    def test_er_census_conditions_agree_with_the_versions_they_quote(self):
        """The three conflated conditions are separated, and each row's label fits its own figures.

        ``ABSENT`` carries no measured version, ``PRESENT`` is reserved for an input with no version
        authority, and an _PIN label must quote a version that disagrees with the authority (off-pin)
        or matches it (on-pin). This is the arithmetic that makes the record self-describing: a row
        left behind by a re-pin contradicts itself here even when the quoted authority still matches,
        and the whole-file totals sentence has to sum to the pin file and to the rows below it.
        """
        rows = census()
        seen = {ABSENT: 0, OFF_PIN: 0, ON_PIN: 0, UNPINNED: 0}
        labelled = []
        for name, authority, condition, _ in rows:
            with self.subTest(input=name):
                token, measured = condition_cell(condition)
                self.assertIn(token, CONDITIONS,
                              f"{name} states the condition {condition!r}, outside the record's own "
                              f"vocabulary {list(CONDITIONS)}")
                seen[token] += 1
                kind = authority_kind(authority)
                labelled.append((kind, token))
                if kind == NO_PIN:
                    self.assertIn(token, (ABSENT, UNPINNED),
                                  f"{name} has no version authority, so it can report presence or "
                                  "absence but never an on-pin or off-pin reading")
                    self.assertIsNone(measured,
                                      f"{name} quotes a measured version against no authority; the "
                                      "version it reports has nothing to be compared with")
                    continue
                self.assertIn(token, PINNED_CONDITIONS,
                              f"{name} has a version authority, so a bare {token} hides whether the "
                              "pinned version was reached")
                if token == ABSENT:
                    self.assertIsNone(measured,
                                      f"{name} is {ABSENT} yet quotes {measured}: an absent input "
                                      "reports nothing")
                    continue
                self.assertIsNotNone(measured, f"{name} is {token} with no measured version, so the "
                                     "label asserts a comparison the record does not show")
                stated = authority_version(authority)
                if token == ON_PIN:
                    self.assertEqual(measured, stated,
                                     f"{name} reads {measured} against the authority's "
                                     f"{stated} but is labelled {ON_PIN}")
                else:
                    self.assertNotEqual(measured, stated,
                                        f"{name} is labelled {OFF_PIN} while quoting the authority's "
                                        f"own version {stated}; either it is on-pin or the "
                                        "figure is stale")
        self.assertGreaterEqual(seen[OFF_PIN], 1, f"the census classifies nothing {OFF_PIN}: "
                                f"{seen}; the divergence this record exists to separate has been "
                                "rewritten back into an absence")
        self.assertGreaterEqual(seen[UNPINNED], 1, f"the census classifies nothing {UNPINNED}: {seen}; "
                                "the distinction between an unpinned tool and a pinned one is gone")
        # A relabelled row can still be internally consistent: rewriting `PRESENT_OFF_PIN (1.31.1)` as
        # plain ABSENT satisfies every per-row check above, and collapsing a divergence into an absence
        # is the exact defect this record was written to stop. So the totals sentence is read as
        # arithmetic over the table and over the pin file, not as a second prose figure.
        flat = " ".join(self.body.split())
        totals = TOTALS.search(flat)
        self.assertIsNotNone(totals, "the record no longer states the whole-file totals beside the "
                             "table, so the per-row labels have nothing to be summed against")
        absent, rows_of, off, extras, on = totals.groups()
        extra_names = [normalize(cell.strip().strip("`")) for cell in EXTRA_NAMES.split(extras)
                       if cell.strip()]
        self.assertEqual(int(rows_of), len(verification_pin_rows()),
                         f"the record totals {rows_of} requirement rows; the pin file states "
                         f"{len(verification_pin_rows())}")
        self.assertEqual(int(absent) + int(off) + int(on), int(rows_of),
                         "the record's three condition totals no longer sum to the rows they divide; "
                         "one of them was edited without the others")
        table_off_pin = sum(1 for kind, token in labelled if kind == PIN_ROW and token == OFF_PIN)
        self.assertEqual(int(off), table_off_pin + len(extra_names),
                         f"the table shows {table_off_pin} off-pin requirement rows and the totals "
                         f"sentence names {len(extra_names)} more, but states {off} in all; a row whose "
                         "condition was reworded breaks this before any reader notices the absence it "
                         "invented")
        self.assertEqual(len(extra_names), len(set(extra_names)),
                         f"the totals sentence names an off-pin input twice: {extra_names}")
        table_names = {normalize(name) for name, _, _, _ in census()}
        for extra in extra_names:
            with self.subTest(extra=extra):
                self.assertIn(extra, self.pins,
                              f"the record's off-pin totals name {extra}, which no requirement file "
                              "pins, so the sentence claims a divergence with no authority for it")
                self.assertNotIn(extra, table_names,
                                 f"{extra} is both a table row and an unlisted total; the two halves "
                                 "of the sentence would count it twice")

    def test_er_presence_census_is_derived_data_and_names_no_host_verdict(self):
        """The census is a computation over the record's names, and it decides nothing about a host.

        Each row's "How that condition was derived" cell names a procedure, and this suite runs the one
        it names, so the census is re-derived rather than remembered. What is asserted is that the
        derivation column names something runnable, that a PATH probe is never offered as a version
        comparison, that the classification is total, closed and keyed by the record -- and nothing
        about the result, which belongs to whichever machine runs this. The controls at the end are the
        live part: a classifier that returned one token for everything would pass every other check.
        """
        rows = [(name, authority, _, derivation) for name, authority, _, derivation in census()]
        declared = [normalize(name) for name, _, _, _ in rows]
        self.assertEqual(len(declared), len(set(declared)),
                         f"the census names an input twice: "
                         f"{sorted({n for n in declared if declared.count(n) > 1})}")
        classified = {}
        for name, authority, _, derivation in rows:
            with self.subTest(input=name):
                kind = authority_kind(authority)
                observed = self.probe(name, derivation)
                if PATH_PROBE in derivation:
                    self.assertEqual(kind, NO_PIN,
                                     f"{name} is read off PATH, which resolves no version; the row "
                                     "cannot also quote a requirement authority to compare with")
                pinned = (workflow_input("python-version") if kind == WORKFLOW
                          else (None if kind == NO_PIN else requirement_pin(name)))
                if kind == NO_PIN:
                    self.assertIsNone(pinned, f"{name} is declared to have no requirement row, yet the "
                                      "requirement files state one; the record and the pin file disagree")
                else:
                    self.assertIsNotNone(pinned, f"{name} has an authority in the record that the "
                                     "requirement file or the workflow no longer states")
                classified[normalize(name)] = classify(pinned, observed)
        self.assertEqual(set(classified), set(declared),
                         "the census stopped classifying every input the record declares")
        self.assertTrue(set(classified.values()) <= set(CONDITIONS),
                        f"the classifier produced {sorted(set(classified.values()))}, outside the "
                        f"declared vocabulary {list(CONDITIONS)}")
        # Controls: the pairs the record's own labels describe must answer three different ways, and an
        # input with no authority must never earn a _PIN reading. Without these, a constant function
        # satisfies every assertion above.
        self.assertEqual(classify("1.2.3", None), ABSENT)
        self.assertEqual(classify("1.2.3", "1.2.4"), OFF_PIN)
        self.assertEqual(classify("1.2.3", "1.2.3"), ON_PIN)
        self.assertEqual(classify(None, "9.9.9"), UNPINNED)
        self.assertEqual(classify(None, None), ABSENT)

    def test_er_model_table_names_the_declared_restricted_set(self):
        """The record's eight rows are the registry's eight rows, in order, with their own technology.

        The profile names, their technology prose, their catalog entries and their fixture file names
        are read from ``oaif.profile_registry``, ``oaif.catalog`` and the directory the record points
        at. A ninth row, a renamed technology or a reworded fixture is a record that no longer describes
        the tree, which is the failure this whole lane is about.
        """
        table = model_table()
        declared = list(models.PROFILES)
        self.assertEqual([row[0] for row in table], declared,
                         "the record's profile list is not oaif.profile_registry.MODEL_SLICES in its "
                         f"declared order {declared}; the table restates the registry, it does not "
                         "shadow it")
        self.assertEqual([row[0] for row in table], sorted(PROFILE_GROUPS["MODEL"], key=declared.index))
        by_profile = {e["profile"]: e for e in entries() if e["profile"]}
        for profile, technology, catalog_id, artifact, conformance in table:
            with self.subTest(profile=profile):
                self.assertEqual(technology, models.PROFILES[profile][1],
                                 f"{profile} is described in the record as {technology!r} but the "
                                 f"registry declares {models.PROFILES[profile][1]!r}")
                self.assertEqual(conformance, NOT_ASSESSED,
                                 f"{profile} is recorded as {conformance}; this lane asserts no "
                                 "native conformance result")
                row = by_profile[profile]
                self.assertEqual(row["id"], catalog_id,
                                 f"the record attributes {profile} to catalog entry {catalog_id}, "
                                 f"which is {row['id']}")
                self.assertEqual(row["state"], "EXECUTABLE_SLICE")
                self.assertEqual(row["qualification_state"], "NOT_ASSESSED_BY_REFERENCE_TOOL",
                                 f"{row['id']} no longer reports its own qualification as unassessed, "
                                 "so the record needs re-reading before it is repeated")
                self.assertTrue((FIXTURES / artifact).is_file(),
                                f"the record names {artifact} under examples/bindings/models and no "
                                "such file is in the tree")

    def test_er_fixture_pairs_carry_the_restriction_token_and_stay_restricted(self):
        """Eight plan/artifact pairs, each carrying the review-only scope, each still unassessed.

        Both sides are read from the fixtures rather than from the registry: a plan that lost its scope
        token, a pair with no partner, and a stray ninth pair all change this result. The assessment is
        the real call, so the status and the conformance token are the ones the checker emits.
        """
        contract = load(CONTRACT)
        pairs = {}
        for path in sorted(FIXTURES.iterdir()):
            if path.name.endswith(".plan.json"):
                pairs[path.name[: -len(".plan.json")]] = path
        self.assertEqual(sorted(pairs), sorted(models.PROFILES),
                         "the checked-in plan set is not the eight declared projections, so the record "
                         f"and the fixtures name different sets: {sorted(pairs)}")
        self.assertEqual(len(list(FIXTURES.iterdir())), 2 * len(models.PROFILES),
                         "examples/bindings/models stopped holding exactly one artifact per plan; the "
                         "record counts pairs and must be re-read")
        for profile, plan_path in sorted(pairs.items()):
            with self.subTest(profile=profile):
                plan = load(plan_path)
                self.assertEqual(plan["scope"], SCOPE_TOKEN,
                                 f"{plan_path.name} no longer carries {SCOPE_TOKEN}; a plan that drops "
                                 "the review-only scope is an admission claim")
                self.assertEqual(plan["profile"], profile)
                artifacts = [f for f in FIXTURES.glob(profile + ".*") if f != plan_path]
                self.assertEqual(len(artifacts), 1,
                                 f"{profile} has {len(artifacts)} artifact files beside its plan")
                result = models.assert_exact_projection(contract, plan,
                                                        artifacts[0].read_text(encoding="utf-8"))
                self.assertEqual(result["status"], PROJECTION_TOKEN)
                self.assertEqual(result[CONFORMANCE_KEY], NOT_ASSESSED,
                                 f"{profile} now assesses native conformance as "
                                 f"{result[CONFORMANCE_KEY]!r}; no external validator ran, so the "
                                 "record and the code must both keep saying so")
        report = summary()
        self.assertEqual(report["model_slices"], len(models.PROFILES),
                         "the catalog stopped deriving eight model slices from the registry")
        self.assertEqual(report["fully_qualified"], 0,
                         "the catalog now counts a qualified binding; the record's restricted claim "
                         "and every gate must be re-read together")
        self.assertEqual(report["completion"], "BLOCKED")
        self.assertEqual(json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))["counts"]
                         ["model_slices"], len(models.PROFILES),
                         "the freeze record and the registry disagree on the restricted set")

    def test_er_no_emission_or_record_claims_assessed_native_conformance(self):
        """Every ``native_tool_conformance`` the tree writes is NOT_ASSESSED, in code and in prose.

        The scan is over the emission sites, not the strings a reviewer might have edited: a dict key
        assigned any other constant anywhere in ``oaif`` turns this red, and so does a decision-record
        token introduced beside the key. The positive control is the count of sites the scan finds --
        an empty scan would make every assertion below vacuous, which is exactly the way a conformance
        claim gets smuggled in.
        """
        emitted = []
        for path in sorted((ROOT / "oaif").glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if not isinstance(node, ast.Dict):
                    continue
                for key, value in zip(node.keys, node.values):
                    if isinstance(key, ast.Constant) and key.value == CONFORMANCE_KEY:
                        self.assertIsInstance(value, ast.Constant,
                                              f"{path.name} binds {CONFORMANCE_KEY} to a computed "
                                              "value, which no record can be checked against")
                        emitted.append((path.name, key.lineno, value.value))
        self.assertGreaterEqual(len(emitted), 2,
                                f"the scan found {len(emitted)} {CONFORMANCE_KEY} emission sites; the "
                                "projections this record describes emit more, so it is measuring "
                                "nothing")
        self.assertEqual(sorted({name for name, _, _ in emitted}), ["dds_types.py", "models.py"],
                         f"an unexpected module now emits {CONFORMANCE_KEY}: {sorted(emitted)}; the "
                         "environment record names its emission sites and must be extended in the same "
                         "change")
        for name, line, value in emitted:
            with self.subTest(site=f"{name}:{line}"):
                self.assertEqual(value, NOT_ASSESSED,
                                 f"oaif/{name}:{line} emits {CONFORMANCE_KEY}: {value!r}; nothing in "
                                 "this candidate has external validator evidence to justify any other "
                                 "value")
        prose = []
        for path in sorted((ROOT / "governance").glob("*.md")) + [BINDINGS]:
            for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if CONFORMANCE_KEY in line and NOT_ASSESSED not in line:
                    prose.append(f"{path.relative_to(ROOT)}:{line_no}")
        self.assertEqual(prose, [],
                         f"{prose} state {CONFORMANCE_KEY} without {NOT_ASSESSED} on the same line, "
                         "which reads as a conformance claim this lane does not hold")
        for path in [VERIFICATION, BINDINGS] + sorted((ROOT / "governance").glob("*.md")):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("QUALIFIED_BY_DECISION_RECORD", text,
                             f"{path.relative_to(ROOT)} records a native qualification decision that no "
                             "external tool produced")
        gates = json.loads((ROOT / "governance" / "release-gates.json").read_text(encoding="utf-8"))
        self.assertEqual(gates["gates"]["external_binding_qualification"], "NOT_RUN",
                         "the external binding qualification gate moved; this lane produced no "
                         "external evidence that could justify it")
        # Re-aimed 2026-12-26. This asserted the literal `NOT_GRANTED` while owner decision G-4 of
        # 2026-12-23 stood, and the claim it carried was about the lane rather than the string: no
        # value in the gate record is this lane's to take. The owner reversed G-4's no-tag clause on
        # 2026-12-26 (governance/owner-decisions-2026-12-26.md), so `GRANTED` is the tree's state now
        # and a literal here would only age. What stays enforced is the lane's own limit: an
        # affirmative grant has to be an owner act backed by a record in this tree, which is the one
        # shape an agent-authored approval cannot take. `tests/test_release_gates.py` refuses the
        # pairing wholesale; this is the lane-local restatement, and both must move together.
        self.assertIn(gates["gates"]["release_authorization"], ("GRANTED", "NOT_GRANTED"),
                      "release_authorization carries a value neither this lane nor the gate record "
                      "has ever stated, so the field changed shape and this record's prose about it "
                      "needs re-measuring")
        if gates["gates"]["release_authorization"] == "GRANTED":
            entry = gates["decisions"]["release_authorization"]
            self.assertNotIn("agent", entry["actor"].lower(),
                             "the release gate reads GRANTED on an agent-authored decision; nothing "
                             "emitted from this repository approves its own release")
            self.assertTrue(entry["record"].startswith("governance/"),
                            "the release decision points outside the tree it claims to bind")
            self.assertTrue((ROOT / entry["record"]).is_file(),
                            "the release decision names a record that is not in the checkout")
        self.assertEqual(gates["status"], "FROZEN_REVIEW_CANDIDATE")

    def test_er_cited_locations_resolve_to_the_lines_they_are_given_for(self):
        """A citation in the record must land on the line that states the claim.

        The register pointed at ``bindings/README.md:65-68`` for the projection statement and those
        lines are native-profile table rows. That is not a typo to be fixed once, it is a class of
        defect, so each citation this record states is resolved and matched against a token the cited
        window has to carry, and the wrong range is kept as the negative control: read at this revision
        it names rows of a different table and states none of the projection claims.
        """
        citations = cited_locations(self.text)
        self.assertGreaterEqual(len(citations), 5,
                                f"the record carries {len(citations)} file:line citations; a record "
                                "that stopped pointing at the tree cannot be checked this way")
        for (rel, start, end), tokens in CITATION_CLAIMS.items():
            with self.subTest(citation=f"{rel}:{start}"):
                self.assertIn((rel, start, end), citations,
                              f"the record no longer cites {rel}:{start}-{end} for the claim it still "
                              "makes, so the pointer and the prose have separated")
                window = self.window(rel, start, end)
                self.assertTrue(all(token in window for token in tokens),
                                f"{rel}:{start}-{end} does not state the claim the record cites it for: "
                                f"missing {sorted(t for t in tokens if t not in window)} out of "
                                f"{list(tokens)}")
        rel, start, end = MODEL_TABLE_CITATION
        self.assertIn((rel, start, end), citations,
                      "the record no longer points at the binding register's model table")
        window = self.window(rel, start, end)
        for profile in models.PROFILES:
            self.assertIn(profile, window,
                          f"{rel}:{start}-{end} is cited as the register's model table but no longer "
                          f"lists {profile}, which the registry declares")
        rel, start, end = MIS_CITATION
        self.assertIn((rel, start, end), citations,
                      "the record no longer names the range the register mis-attributed, so the "
                      "correction has lost the thing it corrects")
        window = self.window(rel, start, end)
        for profile in NATIVE_ROWS:
            self.assertIn(profile, window,
                          f"{rel}:{start}-{end} no longer holds {profile}; the mis-attribution this "
                          "record documents has moved and needs re-measuring")
        for token in ("examples/bindings/models", SCOPE_TOKEN, PROJECTION_TOKEN):
            self.assertNotIn(token, window,
                             f"{rel}:{start}-{end} now states {token}, so the register's original "
                             "location was right after all and this correction is stale")
        for rel, start, end in sorted(citations - set(CITATION_CLAIMS)):
            with self.subTest(extra=f"{rel}:{start}"):
                self.assertTrue((ROOT / rel).is_file(), f"the record cites {rel}, not in this tree")
                self.assertLessEqual(end, len((ROOT / rel).read_text(encoding="utf-8").splitlines()),
                                     f"{rel}:{start}-{end} is past the end of that file")

    def probe(self, name, derivation):
        """Run the procedure a derivation cell names and report what this host answers, or None.

        Deliberately unasserted. The value belongs to the machine running the suite, so it is handed to
        ``classify`` only to prove the census is a computation rather than a transcription, and is never
        compared with the condition cell the record states for its own named host.
        """
        if derivation.startswith(INTERPRETER_PROBE):
            return "%d.%d.%d" % sys.version_info[:3]
        if derivation.startswith(PATH_PROBE):
            return PRESENCE_MARKER if shutil.which(name) else None
        if derivation.startswith(METADATA_PROBE):
            return installed_version(name)
        raise AssertionError(f"the {name} row gives the derivation {derivation!r}; the census stays "
                             "re-derivable only while each row names a procedure this suite can run, "
                             "which is one of the PATH lookup, the installed distribution metadata and "
                             "the running interpreter readings")

    def window(self, rel, start, end):
        """The exact lines a citation points at, refusing a range that ran off the end of the file."""
        path = ROOT / rel
        self.assertTrue(path.is_file(), f"the record cites {rel}, which is not in this tree")
        lines = path.read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(end, len(lines),
                             f"{rel}:{start}-{end} is past the end of that file ({len(lines)} lines); "
                             "the citation drifted from the file it points at")
        self.assertLessEqual(start, end, f"{rel}:{start}-{end} counts backwards")
        return "\n".join(lines[start - 1:end])

    def test_er_pin_file_figures_match_the_file_they_describe(self):
        """The two figures the record quotes about the pin file are counts of that file.

        "70 ``name==version`` rows" and "the ``-r`` include on line 29" are statements about
        ``requirements-verification.txt``, and the file is the owner's to change. Both are re-read here,
        with a control that the row reader sees a real row and refuses an option line, so an empty scan
        cannot be read as an absent pin.
        """
        rows = verification_pin_rows()
        self.assertGreater(len(rows), 50,
                           f"the reader found {len(rows)} pins in {PINS.name}; the anchored form no "
                           "longer matches how that file is written")
        self.assertIsNone(PIN_LINE.match("-r requirements.txt"),
                          "the row reader counts an option line as a pin, which is how an inventory "
                          "over-reports coverage by one")
        self.assertIsNotNone(PIN_LINE.match("flatbuffers==25.2.10"),
                             "the row reader no longer matches a plain pin, so it measures nothing")
        stated = ROW_COUNT.search(self.body)
        self.assertIsNotNone(stated, "the record stopped stating how many pin rows it read")
        self.assertEqual(int(stated.group(1)), len(rows),
                         f"the record quotes {stated.group(1)} pin rows; {PINS.name} states "
                         f"{len(rows)}. Either move the prose with the file or stop quoting the "
                         "file's size")
        include = INCLUDE_LINE.search(self.body)
        self.assertIsNotNone(include, "the record no longer names the include line it counts around")
        lines = PINS.read_text(encoding="utf-8").splitlines()
        at = int(include.group(1)) - 1
        self.assertEqual(lines[at].strip(), "-r requirements.txt",
                         f"{PINS.name} line {include.group(1)} is {lines[at]!r}, not the include the "
                         "record describes")
        positions = [n for n, line in enumerate(lines, 1) if line.strip().startswith("-r ")]
        self.assertEqual(positions, [at + 1],
                         f"{PINS.name} has its includes at {positions}, so the record's single line "
                         "citation names one of several")
        unclassified = [line for line in lines if line.strip() and not line.strip().startswith(("#", "-"))
                        and not PIN_LINE.match(line.strip())]
        self.assertEqual(unclassified, [],
                         f"{PINS.name} states {unclassified}, which is neither a comment, an option nor "
                         "a name==version row; the record counts rows this reader cannot classify")


if __name__ == "__main__":
    unittest.main()
