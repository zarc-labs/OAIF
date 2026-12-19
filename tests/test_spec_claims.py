"""Specification prose numbers must equal the values the code derives.

``specification/future-interoperability.md`` states how many binding slices the
candidate exercises. Every merged binding changes those numbers, and until now nothing
checked them: the same sentence read "twelve", then "nineteen", then "twenty-five"
native API/ABI slices across three revisions, each hand-updated and none gated.

This suite parses the prose at test time and compares each derivable claim with
``oaif.catalog.PROFILE_GROUPS`` / ``ALL_PROFILES`` and the binding catalog, and requires the
freeze record in ``governance/baseline-2.0.0.json`` to state the same numbers, so prose, code
and the owner's freeze cannot each be true on their own. On failure it names the file, the line
and both values. Measurement trap that the parser guards
against: a pattern like ``[a-z]+ native API/ABI slices`` matches "five" inside
"twenty-five", so number tokens are read with the hyphenated form first and a number
word preceding the token is rejected instead of silently mis-read.

Not every number in that file is a measurement and they are deliberately not derived
here: the technology crosswalk is a design feasibility review (many named families have
no catalog row and must not be asserted as implemented), the numbered decision procedure
is normative guidance, and the "next qualification campaign should implement at least ..."
sentence is a recommendation about future work.

``DocumentationTrace`` extends the same reader to the three documents FREEZE-06 found
drifting: the derived current snapshot in ``governance/verification.md``, the current
numbers in ``bindings/README.md`` (including the profile tables, which listed forty of the
fifty native profiles while the prose said forty) and the status counts in ``README.md``.
A historical campaign ledger is allowed to state a different number, but only from a
paragraph that names the date, revision or hosted run it measured, so a stale current
claim and a preserved historical record cannot be confused for one another.
"""
import ast
import json
import re
import unittest

from oaif.catalog import ALL_PROFILES, PROFILE_GROUPS, entries, summary
from oaif.contract import ROOT
from oaif.qualification import CAMPAIGNS

SPEC = ROOT / "specification" / "future-interoperability.md"
GATES = ROOT / "governance" / "release-gates.json"
INTERFACE_SCHEMA = ROOT / "schemas" / "interface.schema.json"
QUALIFICATION_SCHEMA = ROOT / "schemas" / "qualification.schema.json"
WIRE_SUITE = ROOT / "tests" / "test_wire_interop.py"
BASELINE = ROOT / "governance" / "baseline-2.0.0.json"
VERIFICATION = ROOT / "governance" / "verification.md"
BINDINGS_DOC = ROOT / "bindings" / "README.md"
ROOT_DOC = ROOT / "README.md"
SNAPSHOT_HEADING = "## Current derived snapshot"

# A paragraph may state a superseded count only if it says when that count was true.
DATED = re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b[0-9a-f]{7,40}\b|\b\d{9,}\b")

ONES = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
        "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
        "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
        "eighty": 80, "ninety": 90}
NUMBER_WORDS = dict(ONES, **TENS, hundred=100)

# Hyphenated compounds come first: leftmost-earliest matching then reads "twenty-five"
# rather than backing up to the "five" inside it.
NUMBER = r"(?:\d{1,4}|[a-z]+-[a-z]+|[a-z]+)"

# Each code group must be claimed in the prose with its own count, and no group may be
# claimed that the registry does not have.
GROUP_CLAIMS = {"WIRE": "wire profiles across", "MODEL": "native-syntax model projections",
                "NATIVE": "native API/ABI slices"}

# Completion language that must not describe a gate the release record says is unmet.
GATE_PHRASES = {
    "normative_admission": [r"normative\w* admission", r"admitted as normative", r"specification\w* approved"],
    "rights_clearance": [r"rights?\w* clear\w*", r"licen[cs]e clear\w*", r"clearance granted"],
    "independent_review": [r"independent\w* review\w*", r"independently reviewed", r"independent assessment"],
    "independent_implementations": [r"independent\w* implementation\w*"],
    "external_binding_qualification": [r"independently qualified", r"externally qualified", r"qualified binding\w*"],
    "hardware_and_runtime_qualification": [r"hardware qualif\w*", r"runtime qualif\w*"],
    "production_qualification": [r"production\w* qualif\w*", r"production[- ]ready"],
    "release_authorization": [r"release authoriz\w*", r"authoriz\w+ for release", r"release approval"],
    "consumer_cutover": [r"consumer cutover", r"cutover authoriz\w*"],
    "global_binding_completion": [r"completion gate", r"catalog completion", r"globally complete"],
}
COMPLETION_LANGUAGE = r"\b(complete|completed|finishe\w*|done|passed|approv\w*|grant\w*|authoriz\w*" \
                      r"|satisfie\w*|achieve\w*|verifie\w*|qualifie\w*|closed)\b"
NEGATION = r"\b(no|not|never|without|until|cannot|can't|refus\w*|remain\w*|only|non|lack\w*)\b"

UNEXECUTED = "PLANNED_NOT_TESTED"


def markdown_section(path, heading):
    """Return (text, first line number) for one level-2 section of a markdown document.

    Region matching matters: the same count tail appears in the derived snapshot and again in
    the dated ledger below it, and only the snapshot may be compared with the live catalog. The
    returned text is the section alone, so a caller cannot mistake a figure in an earlier
    paragraph for one the section states.
    """
    text = path.read_text(encoding="utf-8")
    at = text.index(heading)
    end = text[at + len(heading):].find("\n## ")
    body = text[at:] if end < 0 else text[at:at + len(heading) + end]
    return body, text.count("\n", 0, at) + 1


def markdown_column(text, header_cell, column=0):
    """Return one column of the markdown table whose header starts with ``header_cell``."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == header_cell:
            rows = []
            for row in lines[index + 2:]:
                if not row.startswith("|"):
                    break
                rows.append([c.strip() for c in row.strip().strip("|").split("|")][column])
            return rows
    return None


def claim_units(text, first_line):
    """Yield (line number, unit) for prose paragraphs, with a markdown table split row by row.

    Row granularity matters for the verification ledger: it is one blank-line block whose rows
    each carry their own revision and run, and a date in row three must not excuse row nine.
    """
    blocks = []
    start = 0
    for match in re.finditer(r"\n\s*\n", text):
        blocks.append((start, text[start:match.start()]))
        start = match.end()
    if start < len(text):
        blocks.append((start, text[start:]))
    for offset, block in blocks:
        base = first_line + text.count("\n", 0, offset)
        lines = block.splitlines()
        if any(line.startswith("|") for line in lines):
            for index, line in enumerate(lines):
                if line.startswith("|"):
                    yield base + index, line
        else:
            yield base, block


def invariant(condition, message):
    """Check a derivation precondition in a way ``python -O`` cannot compile away.

    These helpers compute the numbers the prose gates compare against. A bare ``assert`` vanishes
    under ``-O`` (or ``PYTHONOPTIMIZE``), and a silently unchecked derivation would let a gate read
    a value that no longer means what its name says — a green run over a broken measurement.
    """
    if not condition:
        raise AssertionError(message)


def planned_rows():
    """Catalog rows the reference checker declares but does not execute.

    ``oaif.catalog.entries`` cross-checks only the executable subset, so the planned half is
    checked here: such a row must carry no executable registry field, must not shadow an
    executable technology and must state its own scope, next action and public reference.
    """
    rows = entries()
    executable = [e for e in rows if e["state"] == "EXECUTABLE_SLICE"]
    executable_ids = {e["id"] for e in executable}
    planned = [e for e in rows if e["state"] == UNEXECUTED]
    invariant(len(executable) + len(planned) == len(rows), "catalog state partition mismatch")
    for e in planned:
        invariant(not (e["profile"] or e["profile_version"] or e["exercise_kind"]),
                  f"{e['id']} is {UNEXECUTED} but carries executable registry fields")
        invariant(e["id"] not in executable_ids,
                  f"{e['id']} appears as both planned and executable")
        invariant(e["scope"] and e["qualification"] and e["reference"].startswith("https://"),
                  f"{e['id']} is missing scope, next qualification action or reference")
    return planned


def derived_surface():
    """Every count the specification prose is allowed to state, computed from the code."""
    report = summary()
    groups = {kind: len(members) for kind, members in PROFILE_GROUPS.items()}
    for kind, count in groups.items():
        invariant(report.get(kind.lower() + "_slices") == count,
                  f"summary() omits or misstates the {kind} group ({count})")
    invariant(sum(groups.values()) == len(ALL_PROFILES),
              "profile groups overlap or omit entries")
    invariant(report["executable_slices"] == len(ALL_PROFILES),
              "executable count disagrees with registry")
    planned = planned_rows()
    invariant(len(planned) == report["planned_not_tested"], "planned row count mismatch")
    invariant(report["catalog_entries"] == len(planned) + len(ALL_PROFILES),
              "catalog total mismatch")
    partitions = summary(include_remaining=True)
    for name in ("remaining", "implementation_backlog", "qualification_backlog"):
        invariant(name in partitions,
                  f"summary(include_remaining=True) no longer publishes {name}")
    invariant(partitions["backlog_partition_counts"]["qualification_backlog"]
              == report["catalog_entries"],
              "the qualification backlog stopped covering every catalogued target")
    return {"groups": groups, "executable": len(ALL_PROFILES), "planned": len(planned),
            "catalog_entries": report["catalog_entries"], "completion": report["completion"],
            "fully_qualified": report["fully_qualified"], "qualification": report["qualification"],
            "implementation_backlog": len(partitions["implementation_backlog"]),
            "qualification_backlog": len(partitions["qualification_backlog"]),
            "unqualified_executable": partitions["backlog_partition_counts"]["executable_and_unqualified"]}


TEST_DEF = re.compile(r"^\s*def\s+(test_[A-Za-z0-9_]+)\s*\(", re.M)


def suite_method_count() -> int:
    """The number of test methods ``python -m unittest discover -s tests`` collects.

    The suite publishes this figure in ``governance/verification.md`` and in
    ``governance/baseline-2.0.0.json``, so it is derived here rather than hand-kept: discovery
    collects one method per ``def test_``, subtests do not add to it, and ``tests/peers`` is not a
    package, so its helper modules are never collected.
    """
    return sum(len(TEST_DEF.findall(path.read_text(encoding="utf-8")))
               for path in sorted((ROOT / "tests").glob("test_*.py")))


class ProseGates(unittest.TestCase):
    """Number-claim readers bound to whichever document region a test names.

    ``SpecClaims`` reads the normative interoperability review; ``DocumentationTrace`` reads the
    root README, the binding program README and the verification ledger. Passing the region
    explicitly is the point: the same count tail appears in a dated historical ledger and in the
    derived current snapshot, and only the snapshot may be compared with the live catalog.
    """

    def parse_number(self, token, where, label, derived):
        """Return the integer a prose number token asserts."""
        if re.fullmatch(r"\d{1,4}", token):
            return int(token)
        parts = [p for p in token.lower().split("-") if p]
        if any(p not in NUMBER_WORDS for p in parts) or len(parts) != len(set(parts)):
            self.fail(f"{where}: the {label} claim is the unparseable number word {token!r}; "
                      f"write it as digits or a supported compound so it can be compared with "
                      f"the derived value {derived}")
        value = 0
        for part in parts:
            word = NUMBER_WORDS[part]
            value = value * word if word == 100 and value else value + word
        return value

    def number_pattern(self, tail):
        """Compile the ``<number> <tail>`` matcher; tails may wrap across source lines."""
        return re.compile(r"(?<![A-Za-z0-9-])(" + NUMBER + r")\s+" + r"\s+".join(
            re.escape(word) for word in tail.split()), re.IGNORECASE)

    def region_claim(self, tail, derived, label, text, first_line, path, occurrences=1):
        """Assert the number before ``tail`` in ``text`` equals ``derived``.

        ``occurrences`` defaults to one so a count stated twice cannot drift apart; documents
        that legitimately restate a current figure pass the number of places instead, and every
        place is still required to equal the derived value.
        """
        where = lambda match: f"{path.relative_to(ROOT)}:" \
                              f"{first_line + text.count(chr(10), 0, match.start())}"
        hits = list(self.number_pattern(tail).finditer(text))
        if not hits:
            self.fail(f"{path.relative_to(ROOT)}: no {label} claim found before {tail!r}. The derived "
                      f"value is {derived}; if the sentence was reworded, restore the claim with the "
                      f"correct number rather than dropping this check.")
        if len(hits) != occurrences:
            self.fail(f"{path.relative_to(ROOT)}:{[where(m) for m in hits]}: the {label} claim appears "
                      f"{len(hits)} times; keep exactly {occurrences} so a single edit cannot leave a "
                      f"stale copy, or raise the expected count in tests/test_spec_claims.py if the "
                      f"figure is deliberately restated (derived value {derived}).")
        stated = None
        for match in hits:
            before = text[:match.start()].split()
            if before and before[-1].lower() in NUMBER_WORDS:
                self.fail(f"{where(match)}: the {label} claim {before[-1]} {match.group(1)} "
                          f"is a multi-word number the parser cannot read; use digits or a hyphenated "
                          f"form (expected {derived}).")
            value = self.parse_number(match.group(1), where(match), label, derived)
            if value != derived:
                self.fail(f"{where(match)}: prose {label} claim is {value} ({match.group(1)!r}) "
                          f"but the code derives {derived}. Fix the prose, not the registry, unless "
                          "this change intended to move the count; a figure that records an earlier "
                          "revision belongs in a paragraph naming that revision, date or run.")
            stated = value
        return stated

    def stale_counts_are_labelled(self, path, claims):
        """Every catalog count that disagrees with the catalog must name its date, revision or run."""
        text = path.read_text(encoding="utf-8")
        snapshot = ""
        if path == VERIFICATION and SNAPSHOT_HEADING in text:
            snapshot, _ = markdown_section(path, SNAPSHOT_HEADING)
        for line_no, unit in claim_units(text, 1):
            for tail, derived in claims:
                for match in self.number_pattern(tail).finditer(unit):
                    stated = self.parse_number(match.group(1), f"{path.relative_to(ROOT)}:{line_no}",
                                               f"{tail} count", derived)
                    if stated == derived:
                        continue
                    if DATED.search(unit):
                        continue
                    self.fail(f"{path.relative_to(ROOT)}:{line_no}: prose states {stated} {tail} but "
                              f"the catalog derives {derived}, and the paragraph, table row or sentence "
                              f"does not say which revision, date or hosted run it measured: "
                              f"{unit[:200]!r}. Either bring the figure up to date or label it as a "
                              "dated historical record.")


class SpecClaims(ProseGates):
    """Prose claim gates for the interoperability review."""

    def setUp(self):
        self.text = SPEC.read_text(encoding="utf-8")
        self.lines = self.text.splitlines()
        self.surface = derived_surface()
        self.gates = json.loads(GATES.read_text(encoding="utf-8"))

    def read_number(self, token, line_no, label, derived):
        """Return the integer a prose number token asserts in the interoperability review."""
        return self.parse_number(token, f"{SPEC.relative_to(ROOT)}:{line_no}", label, derived)

    def claim(self, tail, derived, label):
        """Return the number immediately preceding ``tail``, exactly once in the file."""
        pattern = re.compile(f"(?<![A-Za-z0-9-])({NUMBER})\\s+{re.escape(tail)}", re.IGNORECASE)
        hits = []
        for index, line in enumerate(self.lines, 1):
            for match in pattern.finditer(line):
                hits.append((index, match))
        if not hits:
            self.fail(f"{SPEC.relative_to(ROOT)}: no {label} claim found before {tail!r}. The derived "
                      f"value is {derived}; if the sentence was reworded, restore the claim with the "
                      f"correct number rather than dropping this check.")
        if len(hits) > 1:
            self.fail(f"{SPEC.relative_to(ROOT)}:{[n for n, _ in hits]}: the {label} claim appears "
                      f"{len(hits)} times; keep exactly one so a single edit cannot leave a stale copy.")
        line_no, match = hits[0]
        before = self.lines[line_no - 1][:match.start(1)].split()
        if before and before[-1].lower() in NUMBER_WORDS:
            self.fail(f"{SPEC.relative_to(ROOT)}:{line_no}: the {label} claim {before[-1]} {match.group(1)} "
                      f"is a multi-word number the parser cannot read; use digits or a hyphenated form "
                      f"(expected {derived}).")
        stated = self.read_number(match.group(1), line_no, label, derived)
        if stated != derived:
            self.fail(f"{SPEC.relative_to(ROOT)}:{line_no}: prose {label} claim is {stated} "
                      f"({match.group(1)!r}) but the code derives {derived}. Fix the prose, not the "
                      f"registry, unless this change intended to move the count.")
        return stated

    def status_claim(self, lead, expected, label):
        """Return the machine status token the prose states after ``lead``, exactly once."""
        pattern = re.compile(re.escape(lead) + r"\s+([A-Z][A-Z_]*[A-Z]|[A-Z])\b")
        hits = [(index, match) for index, line in enumerate(self.lines, 1) for match in pattern.finditer(line)]
        if len(hits) != 1:
            self.fail(f"{SPEC.relative_to(ROOT)}: the {label} claim ({lead!r} + status) was found "
                      f"{len(hits)} times; state it exactly once as {lead} {expected}")
        line_no, match = hits[0]
        if match.group(1) != expected:
            self.fail(f"{SPEC.relative_to(ROOT)}:{line_no}: prose says the {label} is {match.group(1)} "
                      f"but governance/release-gates.json records {expected}")
        return match.group(1)

    def test_group_claims_match_the_profile_registry(self):
        self.assertEqual(set(GROUP_CLAIMS), set(PROFILE_GROUPS),
                         f"prose claims groups {sorted(GROUP_CLAIMS)} but PROFILE_GROUPS has "
                         f"{sorted(PROFILE_GROUPS)}; add or remove the claim tail for the group")
        for kind, tail in GROUP_CLAIMS.items():
            with self.subTest(kind=kind):
                self.claim(tail, len(PROFILE_GROUPS[kind]), f"{kind} group")
        self.claim("explicitly scoped uint32 binding profiles", len(ALL_PROFILES), "executable total")
        self.assertEqual(self.surface["executable"], len(ALL_PROFILES))
        claimed = sum(len(PROFILE_GROUPS[k]) for k in GROUP_CLAIMS)
        self.assertEqual(claimed, len(ALL_PROFILES),
                         f"the group counts the prose claims sum to {claimed} but ALL_PROFILES has "
                         f"{len(ALL_PROFILES)} executable profiles")
        self.assertEqual(claimed, sum(self.surface["groups"].values()))

    def test_catalog_totals_and_planned_wording(self):
        self.claim("technology targets in total", self.surface["catalog_entries"], "catalog total")
        self.claim("are recorded as planned", self.surface["planned"], "planned-not-tested total")
        self.assertEqual(self.surface["executable"] + self.surface["planned"],
                         self.surface["catalog_entries"],
                         f"{self.surface['executable']} executable + {self.surface['planned']} planned "
                         f"must equal {self.surface['catalog_entries']} catalog entries")
        # Three-way agreement: prose, catalog code and the freeze record must state one number.
        if BASELINE.exists():
            frozen = json.loads(BASELINE.read_text(encoding="utf-8"))["counts"]
            self.assertEqual(frozen["catalog_entries"], self.surface["catalog_entries"],
                             f"governance/baseline-2.0.0.json records {frozen['catalog_entries']} catalog "
                             f"entries, the prose claims {self.surface['catalog_entries']} and the "
                             f"catalog derives {self.surface['catalog_entries']}")
            self.assertEqual(frozen["executable_slices"], self.surface["executable"])
            self.assertEqual(frozen["planned_not_tested"], self.surface["planned"])
            for kind, count in self.surface["groups"].items():
                self.assertEqual(frozen[kind.lower() + "_slices"], count,
                                 f"the freeze record and PROFILE_GROUPS disagree on {kind}: "
                                 f"{frozen[kind.lower() + '_slices']} vs {count}; the prose cannot be true "
                                 "against both")
        # The planned rows must stay described as not executable, and must stay unmeasured.
        self.assertIn("planned and not yet executable", self.text,
                      f"{SPEC.relative_to(ROOT)}: {self.surface['planned']} catalog rows are "
                      "PLANNED_NOT_TESTED; the prose must say they are planned and not yet executable")
        self.assertEqual(self.surface["fully_qualified"], 0,
                         "the catalog reports qualified bindings; the prose hedges must be revisited")
        self.assertEqual(self.surface["qualification"], "NOT_ASSESSED_BY_REFERENCE_TOOL")
        for entry in planned_rows():
            with self.subTest(entry=entry["id"]):
                self.assertIsNone(entry["profile"],
                                  f"{entry['id']} is PLANNED_NOT_TESTED yet names executable profile "
                                  f"{entry['profile']!r}; the prose cannot call it a planned target")
                self.assertIsNone(entry["profile_version"])
                self.assertIsNone(entry["exercise_kind"])
                self.assertEqual(entry["state"], UNEXECUTED)
        self.assertEqual(len(planned_rows()), self.surface["planned"])

    def test_core_kind_and_campaign_claims(self):
        schema = json.loads(INTERFACE_SCHEMA.read_text(encoding="utf-8"))
        kinds = [branch["properties"]["kind"]["const"] for branch in schema["$defs"]["member"]["oneOf"]]
        self.claim("core kinds", len(kinds), "core member kinds")
        self.assertEqual(len(set(kinds)), len(kinds), f"interface schema repeats a core kind: {kinds}")
        self.claim("evidence campaigns", len(CAMPAIGNS), "qualification campaigns")
        campaign_schema = json.loads(QUALIFICATION_SCHEMA.read_text(encoding="utf-8"))["properties"]["campaigns"]
        self.assertEqual(set(campaign_schema["properties"]), set(CAMPAIGNS),
                         "the campaign schema and oaif.qualification.CAMPAIGNS disagree, so the "
                         f"prose count {len(CAMPAIGNS)} has two different sources")

    def test_localhost_exchange_claim_matches_the_wire_suite(self):
        """The prose exchanges are the actual loopback cases in the wire suite.

        Native-stack loopback tests live in tests/test_native_stack_bindings.py and are a
        separate claim; the sentence here is scoped to the wire campaign.
        """
        tree = ast.parse(WIRE_SUITE.read_text(encoding="utf-8"))
        loopbacks = [node.name for node in ast.walk(tree)
                     if isinstance(node, ast.FunctionDef) and "loopback" in node.name and "actual" in node.name]
        self.assertEqual(len(loopbacks), len(set(loopbacks)), f"duplicate loopback test names: {loopbacks}")
        self.claim("actual localhost exchanges", len(loopbacks), "localhost exchange")

    def test_prose_does_not_describe_an_unmet_gate_as_finished(self):
        unmet = {k: v for k, v in self.gates["gates"].items() if v.startswith("NOT_") or v == "BLOCKED"}
        self.assertTrue(unmet, "every release gate is met; the truthfulness gate is dead code and must be reworked")
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", self.text) if s.strip()]
        for gate, phrases in GATE_PHRASES.items():
            if gate not in unmet:
                continue
            for phrase in phrases:
                for line_no, sentence in self.numbered_sentences(sentences):
                    if not re.search(phrase, sentence, re.I):
                        continue
                    if re.search(NEGATION, sentence, re.I):
                        continue
                    if not re.search(COMPLETION_LANGUAGE, sentence, re.I):
                        continue
                    self.fail(f"{SPEC.relative_to(ROOT)}:{line_no}: prose presents {gate} "
                              f"(release-gates status {unmet[gate]!r}) as finished: {sentence[:200]!r}")

    def test_unmet_gates_are_stated_outright(self):
        # governance/release-gates.json is the record this suite reads for gate state and the
        # candidate version. oaif/__init__.py is the single declared version authority and
        # tests/test_version_authority.py already binds the gate record to it; this gate only
        # extends that chain into the prose, so it deliberately does not restate a version.
        gates = self.gates["gates"]
        self.assertEqual(gates["global_binding_completion"], summary()["completion"],
                         "release-gates.json and oaif.catalog disagree on the completion gate, so the "
                         "prose cannot state one truth")
        self.status_claim("completion gate returns", gates["global_binding_completion"],
                          "catalog completion gate")
        candidate = self.gates["candidate_version"]
        self.assertRegex(candidate, r"^\d+\.\d+\.\d+$", f"candidate_version {candidate!r} is not a release version")
        hedge = re.search(r"no single listed technology has an independently qualified "
                          r"OAIF (\d+\.\d+\.\d+) binding", self.text)
        if gates["external_binding_qualification"].startswith("NOT_"):
            self.assertIsNotNone(hedge, f"{SPEC.relative_to(ROOT)}: external_binding_qualification is "
                                 f"{gates['external_binding_qualification']!r}; the prose must still state that "
                                 "no listed technology has an independently qualified binding")
            self.assertEqual(hedge.group(1), candidate,
                             f"{SPEC.relative_to(ROOT)}: the qualification hedge names OAIF {hedge.group(1)} "
                             f"but release-gates.json candidate_version is {candidate}")
        else:
            self.assertIsNone(hedge, f"external_binding_qualification is no longer unmet; the "
                            "no-qualified-binding sentence is stale and must be revised")

    def test_profiles_named_as_executed_exist_in_the_catalog(self):
        named = set(re.findall(r"\b[a-z][a-z0-9_]*_u32\b", self.text))
        unknown = sorted(named - set(ALL_PROFILES))
        self.assertEqual(unknown, [], f"{SPEC.relative_to(ROOT)} names profile(s) {unknown} that are not in "
                         "oaif.catalog.ALL_PROFILES, so the prose claims an executed profile the "
                         "reference checker does not have")

    def test_verification_ledger_counts_are_dated_or_current(self):
        # governance/verification.md states that this file fails when its snapshot prose and the
        # catalog derivation disagree. That sentence was true of the helper and false of the suite
        # until this call existed, so the check is now the one the document describes: a count in
        # that file either equals the derived value or names the revision, date or run it measured.
        claims = [("representative technology targets", self.surface["catalog_entries"]),
                  ("executable reference slices", self.surface["executable"]),
                  ("planned/not-tested targets", self.surface["planned"]),
                  ("catalog entries are fully qualified", self.surface["fully_qualified"])]
        self.stale_counts_are_labelled(VERIFICATION, claims)

    def numbered_sentences(self, sentences):
        """Yield (first line number, sentence) for prose sentences in the spec file."""
        cursor = 0
        for sentence in sentences:
            start = self.text.index(sentence, cursor)
            cursor = start + len(sentence)
            yield self.text.count("\n", 0, start) + 1, sentence


class DocumentationTrace(ProseGates):
    """Current-state summaries in the three documents FREEZE-06 found drifting.

    Each claims the live catalog, so each is compared with the same derivation the CLI prints. A
    dated historical ledger may keep the figure it measured; a present-tense section may not.
    """

    def setUp(self):
        self.surface = derived_surface()
        self.methods = suite_method_count()

    def number_pattern(self, tail):
        """Digits only: a current-state summary states a measured count, never a number word.

        The looser pattern the normative review uses reads the "oaif" in "oaif wire" as a number
        token, which these documents say nothing about.
        """
        return re.compile(r"(?<![A-Za-z0-9._-])(\d{1,4})\s+" + r"\s+".join(
            re.escape(word) for word in tail.split()))

    def test_verification_snapshot_states_the_derived_counts(self):
        text, first = markdown_section(VERIFICATION, SNAPSHOT_HEADING)
        claims = [("representative technology targets", self.surface["catalog_entries"],
                   "catalog total"),
                  ("executable reference slices", self.surface["executable"], "executable total"),
                  ("wire", self.surface["groups"]["WIRE"], "wire group"),
                  ("restricted model", self.surface["groups"]["MODEL"], "model group"),
                  ("native API/ABI", self.surface["groups"]["NATIVE"], "native group"),
                  ("planned/not-tested targets", self.surface["planned"], "planned total"),
                  ("catalog entries are fully qualified", self.surface["fully_qualified"],
                   "fully qualified"),
                  ("test methods", self.methods, "consolidated suite"),
                  ("targets in the implementation backlog", self.surface["implementation_backlog"],
                   "implementation backlog"),
                  ("targets in the qualification backlog", self.surface["qualification_backlog"],
                   "qualification backlog")]
        for tail, derived, label in claims:
            with self.subTest(claim=label):
                self.region_claim(tail, derived, label, text, first, VERIFICATION)
        stated = re.findall(r"completion gate stays\s+([A-Z][A-Z_]*)", text)
        self.assertEqual(stated, [self.surface["completion"]],
                         f"{VERIFICATION.relative_to(ROOT)}:{first}: the snapshot must state the completion "
                         f"gate exactly once as the derived {self.surface['completion']}")

    def test_root_readme_states_the_derived_counts(self):
        text = ROOT_DOC.read_text(encoding="utf-8")
        claims = [("technology targets", self.surface["catalog_entries"], "catalog total", 2),
                  ("executable reference slices", self.surface["executable"], "executable total", 2),
                  ("wire", self.surface["groups"]["WIRE"], "wire group", 1),
                  ("restricted model", self.surface["groups"]["MODEL"], "model group", 1),
                  ("native API/ABI", self.surface["groups"]["NATIVE"], "native group", 1)]
        for tail, derived, label, times in claims:
            with self.subTest(claim=label):
                self.region_claim(tail, derived, label, text, 1, ROOT_DOC, occurrences=times)

    def test_binding_program_readme_states_the_derived_counts(self):
        text = BINDINGS_DOC.read_text(encoding="utf-8")
        claims = [("technology targets", self.surface["catalog_entries"], "catalog total"),
                  ("executable reference slices", self.surface["executable"], "executable total"),
                  ("planned/not-tested targets", self.surface["planned"], "planned total")]
        for tail, derived, label in claims:
            with self.subTest(claim=label):
                self.region_claim(tail, derived, label, text, 1, BINDINGS_DOC)
        for tail, derived, label, times in (
                ("planned targets that have no executable slice yet", self.surface["implementation_backlog"],
                 "implementation backlog", 1),
                ("catalogued targets whose evidence still needs approval",
                 self.surface["qualification_backlog"], "qualification backlog", 1),
                ("executable slices", self.surface["executable"], "executable total", 1)):
            with self.subTest(claim=label):
                self.region_claim(tail, derived, label, text, 1, BINDINGS_DOC, occurrences=times)

    def test_binding_program_register_lists_every_profile(self):
        """The three profile tables are the published surface of the registry, row by row."""
        text = BINDINGS_DOC.read_text(encoding="utf-8")
        for header, kind in (("Profile ID", "WIRE"), ("Model profile", "MODEL"),
                             ("Native profile", "NATIVE")):
            with self.subTest(kind=kind):
                listed = markdown_column(text, header)
                self.assertIsNotNone(listed, f"no table headed {header!r} in the binding register")
                self.assertEqual(sorted(listed), sorted(PROFILE_GROUPS[kind]),
                                 f"the {kind} table lists {len(listed)} profiles but the registry "
                                 f"derives {len(PROFILE_GROUPS[kind])}")
                self.assertEqual(len(listed), len(set(listed)), f"the {kind} table repeats a profile")


if __name__ == "__main__":
    unittest.main()
