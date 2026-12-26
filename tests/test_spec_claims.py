"""Specification prose numbers must equal the values the code derives.

``specification/future-interoperability.md`` states how many binding slices the
candidate exercises. Every merged binding changes those numbers, and until now nothing
checked them: the same sentence read "twelve", then "nineteen", then "twenty-five"
native API/ABI slices across three revisions, each hand-updated and none gated.

This suite parses the prose at test time and compares each derivable claim with
``oaif.catalog.PROFILE_GROUPS`` / ``ALL_PROFILES`` and the binding catalog, and requires the
freeze record in ``governance/baseline-4.0.0.json`` to state the same numbers, so prose, code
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

from oaif.baseline import MANIFEST
from oaif.catalog import ALL_PROFILES, PROFILE_GROUPS, entries, summary
from oaif.contract import ROOT
from tools.native_pins import ARROW_C_SDK_INPUT, FMI3_SDK_INPUT, ONNXRUNTIME_SDK_INPUT
from oaif.qualification import CAMPAIGNS

SPEC = ROOT / "specification" / "future-interoperability.md"
GATES = ROOT / "governance" / "release-gates.json"
INTERFACE_SCHEMA = ROOT / "schemas" / "interface.schema.json"
QUALIFICATION_SCHEMA = ROOT / "schemas" / "qualification.schema.json"
WIRE_SUITE = ROOT / "tests" / "test_wire_interop.py"
BASELINE = ROOT / MANIFEST
VERIFICATION = ROOT / "governance" / "verification.md"
FREEZE_DOC = ROOT / "governance" / "design-freeze.md"
WORKFLOW = ROOT / ".github" / "workflows" / "verify.yml"
BINDINGS_DOC = ROOT / "bindings" / "README.md"
ROOT_DOC = ROOT / "README.md"
SNAPSHOT_HEADING = "## Current derived snapshot"

# The two files an installer reads. A version quoted in governance prose is a claim about one of
# these rows, so this is the only place the prose is allowed to be checked against.
REQUIREMENT_FILES = ("requirements.txt", "requirements-verification.txt")
PIN_ROW = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==(\S+)$")
PIN_QUOTE = re.compile(r"(?<![A-Za-z0-9._-])([A-Za-z0-9][A-Za-z0-9._-]*)==([0-9][A-Za-z0-9.]*)")
# A release tag written the way an upstream tag is written, with the Arrow form spelled out.
HEADER_TAG_CLAIM = re.compile(
    r"(?<![A-Za-z0-9.\-_])(v\d+\.\d+\.\d+|apache-arrow-\d+\.\d+\.\d+)(?![A-Za-z0-9.\-])")
PRODUCT_NEAR = re.compile(r"(?i)\b(onnx(?:runtime| runtime)?|arrow|fmi)\b")
RUN_LINK = re.compile(r"actions/runs/(\d+)")
FREEZE_CITATION = re.compile(r"[Tt]he freeze record (?:now )?cites (?:this run|`(\d{9,})`)")
RAN_TESTS = re.compile(r"Ran (\d+) tests")
ANY_TESTS = re.compile(r"(?<![A-Za-z0-9])(\d+) tests")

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
    ``governance/baseline-4.0.0.json``, so it is derived here rather than hand-kept: discovery
    collects one method per ``def test_``, subtests do not add to it, and ``tests/peers`` is not a
    package, so its helper modules are never collected.
    """
    return sum(len(TEST_DEF.findall(path.read_text(encoding="utf-8")))
               for path in sorted((ROOT / "tests").glob("test_*.py")))


def requirement_pins():
    """Every ``name==version`` row the two requirement files declare, keyed by normalised name.

    This is the authority for a version quoted in governance prose: the prose describes what an
    install resolves to, and only these rows say what is pinned. Comments are skipped because a
    comment names a version it is arguing about, not one the file pins.
    """
    pins = {}
    for name in REQUIREMENT_FILES:
        for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
            match = PIN_ROW.match(line.strip())
            if not match:
                continue
            key = match.group(1).lower().replace("_", "-")
            invariant(key not in pins or pins[key] == match.group(2),
                      f"{name} pins {key} at two different versions")
            pins[key] = match.group(2)
    invariant(len(pins) > 10, f"the requirement files yielded {len(pins)} pins; the reader is broken")
    return pins


HEADER_URL_RE = re.compile(r"raw\.githubusercontent\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/([^/'\"\s]+)/")
HEADER_URL_PRODUCTS = {"apache/arrow": "arrow", "modelica/fmi-standard": "fmi"}
HEADER_RECORD_SYMBOLS = {"arrow": "ARROW_C_SDK_INPUT", "fmi": "FMI3_SDK_INPUT",
                         "onnxruntime": "ONNXRUNTIME_SDK_INPUT"}


def flattened(text):
    """The file with quoting and line continuation removed.

    A URL is one value whether it is written on one YAML line or split across two, so a guard that
    scans the raw text would miss the second spelling. Measured: the single-line form of this reader
    passed an arm that put a release URL back into the workflow inside a folded literal.
    """
    return re.sub(r"[^A-Za-z0-9./_-]+", "", text)


def header_input_tags():
    """The header releases the consolidated job actually fetches, keyed by product name.

    ``tools/native_pins.py`` carries one record per product and the workflow builds its fetch list
    from those records at run time, so the record is the fetch site. The workflow is still read, in
    both directions: it must consult each record, and it must not resurrect an upstream tag of its
    own beside it. Governance prose quotes all three releases, so the prose is compared with that
    site rather than with itself.
    """
    caller = WORKFLOW.read_text(encoding="utf-8")
    invariant("uses: ./.github/actions/native-verification" in caller,
              "verify.yml must invoke the one shared native header intake")
    workflow = (ROOT / ".github/actions/native-verification/action.yml").read_text(encoding="utf-8")
    flat = flattened(caller + "\n" + workflow)
    for product, symbol in HEADER_RECORD_SYMBOLS.items():
        invariant(re.search(r"\b%s\b" % symbol, workflow),
                  f"shared native action no longer derives the {product} headers from {symbol}, so the record "
                  "this gate compares the prose against is not the record the job fetches from")
    inline = {}
    for match in HEADER_URL_RE.finditer(flat):
        product = HEADER_URL_PRODUCTS.get(f"{match.group(1)}/{match.group(2)}")
        if product is not None:
            inline[product] = match.group(3)
    invariant(not inline,
              f"verify.yml hardcodes its own header release for {sorted(inline)} while "
              "tools/native_pins.py also records it, so two places decide what the job fetches")
    tags = {}
    for product, record in (("arrow", ARROW_C_SDK_INPUT), ("fmi", FMI3_SDK_INPUT)):
        for name, header in sorted(record["headers"].items()):
            match = HEADER_URL_RE.search(header["url"])
            invariant(match is not None,
                      f"the {product} header {name} is not a raw GitHub release URL: {header['url']}")
            invariant(HEADER_URL_PRODUCTS.get(f"{match.group(1)}/{match.group(2)}") == product,
                      f"the {product} record fetches a header from "
                      f"{match.group(1)}/{match.group(2)}, not from its own upstream")
            invariant(product not in tags or tags[product] == match.group(3),
                      f"the {product} headers are fetched at two different tags: "
                      f"{tags.get(product)} and {match.group(3)}")
            invariant(record["revision"] == match.group(3),
                      f"the {product} record states revision {record['revision']!r} but fetches "
                      f"{name} from {match.group(3)!r}")
            tags[product] = match.group(3)
    onnx = ONNXRUNTIME_SDK_INPUT
    invariant(onnx["header_url"].count(f"/v{onnx['version']}/") >= 1,
              "the ONNX record's header URL does not name its own version")
    invariant('ort["header_url"]' in workflow and 'ort["header_name"]' in workflow,
              "verify.yml no longer reads the ONNX record's URL and header name, so the record is "
              "not the thing the job fetches from")
    tags["onnxruntime"] = f"v{onnx['version']}"
    invariant(set(tags) == {"arrow", "fmi", "onnxruntime"},
              f"the fetch site yields an unexpected header set: {sorted(tags)}")
    return tags


def header_tag_claims(text):
    """Every ``(line, product, tag)`` the record states as a fetched header release.

    A tag is attributed to the product whose name precedes it most closely, because one bullet
    lists all three headers; a tag with no product name near it is left alone rather than guessed
    at, which is why the caller also requires the ONNX claim to be present at all.
    """
    claims = []
    for line, unit in claim_units(text, 1):
        if not re.search(r"(?i)\bheaders?\b", unit):
            continue
        for match in HEADER_TAG_CLAIM.finditer(unit):
            nearby = PRODUCT_NEAR.findall(unit[max(0, match.start() - 90):match.start()])
            if not nearby:
                continue
            word = nearby[-1].lower().split()[0]
            claims.append((line, "onnxruntime" if word.startswith("onnx") else word, match.group(1)))
    return claims


def verification_ledger():
    """The recorded-runs table of ``governance/verification.md`` as data, keyed by hosted run.

    The ledger is the per-run record; the freeze summary compresses it. Reading it back as rows
    rather than as prose is what lets one be compared with the other.

    A table row that names a hosted run is now read or refused, never skipped. Until 2026-12-25
    this reader ``continue``d past any row that did not parse to four cells, so one literal pipe
    inside a quoted tool line turned a ledger row into an absence: the run it records read as
    unrecorded, which is the direction a fail-closed pointer rule must never fall in. The shape
    is ordinary rather than exotic -- it is what any paste of a pipe-delimited command output
    into an outcome cell produces, and this fold met it while writing the row for run 51735029645
    and for its sibling. The row was there, the reader had simply decided not to see it.
    ``oaif/baseline.py`` reads the same table with a different split and still found the
    revision, so the two readers disagreed about whether a run was recorded at all, and only the
    strict one said so. ``parse_ledger_rows`` holds the refusal; it is defined at the foot of
    this module so that the line numbers the dated records cite below keep naming this function.
    """
    return parse_ledger_rows(VERIFICATION.read_text(encoding="utf-8"),
                             "governance/verification.md")


def ledger_test_count(row):
    """The test count a single ledger row's own outcome cell asserts."""
    match = RAN_TESTS.search(row["outcome"]) or ANY_TESTS.search(row["outcome"])
    invariant(match is not None,
              f"{VERIFICATION.relative_to(ROOT)}:{row['line']}: a ledger row names no test count")
    return int(match.group(1))


def design_freeze_landing_rows():
    """The freeze summary's landed-revision table as ``(line, revision, runs cell, count cell)``."""
    rows = []
    for number, line in enumerate(FREEZE_DOC.read_text(encoding="utf-8").splitlines(), 1):
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if len(cells) == 3 and re.fullmatch(r"`[0-9a-f]{40}`", cells[0]):
            rows.append((number, cells[0].strip("`"), cells[1], cells[2]))
    invariant(len(rows) > 1, "the freeze summary table has no rows to read")
    return rows


def design_freeze_scope():
    """The freeze document's scope table as label -> ``(line, status cell)``."""
    table = {}
    for number, line in enumerate(FREEZE_DOC.read_text(encoding="utf-8").splitlines(), 1):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 2 and cells[0] and not set(cells[0]) <= {"-", " "}:
            table[cells[0]] = (number, cells[1])
    invariant(len(table) > 1, "the freeze scope table has no rows to read")
    return table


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
                             f"{MANIFEST} records {frozen['catalog_entries']} catalog "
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
                  ("native API/ABI", self.surface["groups"]["NATIVE"], "native group", 1),
                  # The backlog sentence is a present-tense claim about the live catalog and it was
                  # ungated: rewriting it to the superseded 103 left this suite green, which is how
                  # the same figure went stale in the binding program README. It is derived from the
                  # same partition ``python -m oaif binding-catalog --remaining`` prints.
                  ("targets remain in the qualification backlog", self.surface["qualification_backlog"],
                   "qualification backlog", 1)]
        for tail, derived, label, times in claims:
            with self.subTest(claim=label):
                self.region_claim(tail, derived, label, text, 1, ROOT_DOC, occurrences=times)

    def test_binding_program_readme_states_the_derived_counts(self):
        text = BINDINGS_DOC.read_text(encoding="utf-8")
        claims = [("technology targets", self.surface["catalog_entries"], "catalog total"),
                  ("executable reference slices", self.surface["executable"], "executable total"),
                  ("planned/not-tested targets", self.surface["planned"], "planned total"),
                  # ``oaif.qualification.template`` refuses any target that is not a catalog entry id,
                  # so the template census is exactly the catalog population: one template per entry.
                  # This sentence carried the superseded 103 with no check against it until now.
                  ("qualification templates", self.surface["catalog_entries"],
                   "qualification template census")]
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

    def test_verification_record_figures_are_derived_from_the_tree(self):
        """OAIF-QA-023/024: the figures the record asserts about this tree are measured, not kept.

        The ledger and the design freeze are prose, and prose has no compiler: pull request #281
        moved the ``mcp`` and ``onnxruntime`` rows and the quoted versions in the ledger stayed
        where they were, a later landing superseded the run the record says it cites, and the
        snapshot census sentence survived only because it happened to be current. Each check below
        therefore reads an expectation from the file that owns the value -- the requirement pins,
        the workflow's fetch step, ``tools/native_pins.py``, ``governance/baseline-4.0.0.json``,
        the catalog and the test-method census, and the per-run ledger -- and compares it with a
        sentence in a different file. No check here reads a literal back against itself, so editing
        the prose cannot make the gate agree with the prose by construction.
        """
        pins = requirement_pins()
        ledger = verification_ledger()
        record = json.loads(BASELINE.read_text(encoding="utf-8"))
        documents = {"verification.md": VERIFICATION, "design-freeze.md": FREEZE_DOC}

        quoted = 0
        for label, path in documents.items():
            for line, unit in claim_units(path.read_text(encoding="utf-8"), 1):
                for match in PIN_QUOTE.finditer(unit):
                    key = match.group(1).lower().replace("_", "-")
                    quoted += 1
                    with self.subTest(pin=f"{label}:{line} {key}"):
                        self.assertIn(key, pins, f"{label}:{line} quotes {match.group(0)!r} as a pin, "
                                    "but no requirement file has a row for that distribution; a "
                                    "version written into the record must come from "
                                    "requirements.txt or requirements-verification.txt")
                        self.assertEqual(match.group(2), pins[key],
                                         f"{label}:{line} quotes {key}=={match.group(2)} but "
                                         f"the requirement files pin {key}=={pins[key]}. Move the "
                                         "prose with the pin, in the same change, or stop quoting "
                                         "a pin the files do not carry.")
        self.assertGreaterEqual(quoted, 4, f"the record quotes {quoted} pins; the version claims "
                                "this gate exists to check have been reworded away")

        header_tags = header_input_tags()
        stated = header_tag_claims(VERIFICATION.read_text(encoding="utf-8"))
        self.assertTrue(any(product == "onnxruntime" for _, product, _ in stated),
                        "the record no longer names the ONNX Runtime header release beside the "
                        "word header, so there is nothing to compare with tools/native_pins.py")
        for line, product, tag in stated:
            with self.subTest(header=f"{product}:{line}"):
                self.assertIn(product, header_tags, f"verification.md:{line} attributes a header tag "
                                    f"to {product!r}, which the consolidated job does not fetch")
                self.assertEqual(tag, header_tags[product],
                                 f"verification.md:{line} names the {product} header at {tag} but "
                                 f"the tree fetches it at {header_tags[product]}; the prose and the "
                                 "fetch site are one migration, not two")
        self.assertEqual(pins["onnxruntime"], ONNXRUNTIME_SDK_INPUT["version"],
                         "the ONNX record in tools/native_pins.py and the requirement pin the CI "
                         "install reads disagree, so neither of them can attest to the prose")

        cited = record["last_settled_verdict_run"]
        with self.subTest(cited_verdict=cited):
            self.assertIn(cited, ledger, "the freeze record cites a run the per-run ledger does not "
                          "record, so the evidence it names cannot be read from this tree")
            row = ledger[cited]
            self.assertEqual(ledger_test_count(row), record["last_settled_verdict_tests"],
                             f"the freeze record cites {record['last_settled_verdict_tests']} tests "
                             f"but its own ledger row for run {cited} records the count "
                             f"{ledger_test_count(row)} at verification.md:{row['line']}")
            self.assertEqual(row["revision"], record["last_settled_verdict_revision"],
                             f"the ledger row for the cited run {cited} names a revision the freeze "
                             "record does not cite")

        citations = 0
        for line, unit in claim_units(VERIFICATION.read_text(encoding="utf-8"), 1):
            for match in FREEZE_CITATION.finditer(unit):
                link = RUN_LINK.search(unit)
                run = int(match.group(1) or (link and link.group(1)) or 0)
                citations += 1
                with self.subTest(citation=f"verification.md:{line}"):
                    self.assertNotEqual(run, 0, f"verification.md:{line} says the freeze record cites "
                                        "a run without naming one, so the sentence cannot be checked")
                    self.assertEqual(run, cited, f"verification.md:{line} states in the present tense "
                                     f"that the freeze record cites run {run}, but the record at "
                                     f"{MANIFEST} cites "
                                     f"{cited}. Date the sentence and name the revision it was true "
                                     "of; do not delete the observation it recorded.")
        self.assertGreaterEqual(citations, 1, "no present-tense citation of the freeze record remains "
                                "in the ledger, so this check has nothing to hold the record to")

        scope = design_freeze_scope()
        for label, derived in (("Representative binding targets", self.surface["catalog_entries"]),
                               ("Reference slices", self.surface["executable"]),
                               ("Targets without executable reference slices", self.surface["planned"]),
                               ("Independently fully qualified targets", self.surface["fully_qualified"])):
            with self.subTest(freeze_scope=label):
                line, cell = scope[label]
                stated_count = re.match(r"\d+", cell)
                self.assertIsNotNone(stated_count, f"design-freeze.md:{line}: {label!r} states no count")
                self.assertEqual(int(stated_count.group(0)), derived,
                                 f"design-freeze.md:{line} states {stated_count.group(0)} "
                                 f"for {label!r} but the catalog derives {derived}; the frozen "
                                 "surface and the live catalog disagree in prose")
        breakdown = dict((name.lower(), int(value)) for value, name in re.findall(
            r"(\d+)\s+(wire|model|native)", scope["Reference slices"][1]))
        for kind, derived in self.surface["groups"].items():
            with self.subTest(freeze_group=kind):
                self.assertEqual(breakdown.get(kind.lower()), derived,
                                 f"design-freeze.md:{scope['Reference slices'][0]} breaks the "
                                 f"reference slices into {breakdown} but the profile registry "
                                 f"derives {self.surface['groups']}")

        for line, revision, runs_cell, count_cell in design_freeze_landing_rows():
            named = [int(run) for run in re.findall(r"\b\d{9,}\b", runs_cell)]
            counts = {int(value) for value in re.findall(r"\d+", count_cell)}
            with self.subTest(freeze_row=line):
                self.assertTrue(named, f"design-freeze.md:{line} names no hosted run")
                self.assertTrue(counts, f"design-freeze.md:{line} names no test count")
            for run in named:
                with self.subTest(freeze_run=run):
                    self.assertIn(run, ledger, f"design-freeze.md:{line} cites run {run} as evidence "
                                    f"for {revision[:8]} but the per-run ledger in "
                                    "governance/verification.md records no such run; add the row you "
                                    "measured from that job's log, do not drop the summary")
                    self.assertEqual(ledger[run]["revision"], revision,
                                     f"design-freeze.md:{line} attributes run {run} to {revision} "
                                     f"but its ledger row records {ledger[run]['revision']}")
                    self.assertIn(ledger_test_count(ledger[run]), counts,
                                  f"design-freeze.md:{line} reports {sorted(counts)} tests for run "
                                  f"{run} while the ledger row reads "
                                  f"{ledger_test_count(ledger[run])} from that job's own log")


    def test_onnx_runtime_series_leaf_agrees_with_both_holders(self):
        """The package-side ONNX series leaf, the native record and the install pin are one release.

        Owner decision G-3 quarantined the native lane out of the package into tools/, which severed
        the load-time edge from ``oaif/profile_registry.py`` to ``tools/native_pins.py`` and left the
        same release stated by two holders: the leaf constant ``ONNXRUNTIME_SDK_SERIES`` and the
        record's ``ONNXRUNTIME_SDK_INPUT["version"]``. The leaf's provenance comment recorded that
        split as a gap deliberately left open, and named this method as the way to close it. It now
        closes it: the leaf constant must equal the first two components of the record version, and
        both must equal the series of the ``onnxruntime`` row that ``requirements-verification.txt``
        pins for the CI install. Three holders, one gate, so a release bump that touches two of the
        three cannot pass.

        Vacuity is the failure mode this method exists to avoid, so every input is required to be
        present and to have the shape the derivation assumes before any comparison is made: a reader
        that stops matching the requirement row, or a record version that loses its second component,
        fails here rather than passing over an empty set. The two comparisons below are unconditional
        asserts, not a loop over a derived collection, so there is no empty-collection path.
        """
        from oaif.profile_registry import ONNXRUNTIME_SDK_SERIES

        self.assertTrue(
            re.fullmatch(r"\d+\.\d+", ONNXRUNTIME_SDK_SERIES),
            f"tools/native_pins.py holds a full version and requirements-verification.txt pins one; "
            f"the leaf constant {ONNXRUNTIME_SDK_SERIES!r} is not a two-component series, so the "
            "comparison below would be between a series and something else")

        record_version = ONNXRUNTIME_SDK_INPUT["version"]
        record_parts = record_version.split(".")
        self.assertGreaterEqual(
            len(record_parts), 2,
            f"ONNXRUNTIME_SDK_INPUT['version'] is {record_version!r}, which has no second component, "
            "so the series the leaf is derived from cannot be read")
        series_from_record = ".".join(record_parts[:2])

        pins = requirement_pins()
        pinned_version = pins.get("onnxruntime")
        self.assertIsNotNone(
            pinned_version,
            "requirements-verification.txt no longer declares an onnxruntime==<version> row, so the "
            "install side of the claim has no holder and the prose that cites it attests to nothing")
        self.assertGreaterEqual(
            len(pinned_version.split(".")), 2,
            f"the onnxruntime requirement row pins {pinned_version!r}, which has no second component")
        series_from_requirement = ".".join(pinned_version.split(".")[:2])

        self.assertEqual(
            ONNXRUNTIME_SDK_SERIES, series_from_record,
            f"oaif/profile_registry.py publishes ONNXRUNTIME_SDK_SERIES "
            f"{ONNXRUNTIME_SDK_SERIES!r} while the quarantined native record "
            f"tools/native_pins.py names {record_version!r}; a profile description and the header "
            "fetch the qualification runs against would then name different releases, which is the "
            "two-holders-of-one-release defect class owner decision G-1 already recorded")
        self.assertEqual(
            ONNXRUNTIME_SDK_SERIES, series_from_requirement,
            f"oaif/profile_registry.py publishes ONNXRUNTIME_SDK_SERIES "
            f"{ONNXRUNTIME_SDK_SERIES!r} while requirements-verification.txt installs "
            f"onnxruntime=={pinned_version}; the CI job that compiles the slice installs a release "
            "the package description does not name")



def parse_ledger_rows(text, where):
    """Read a recorded-runs table into rows, refusing a row that names a run and will not parse.

    A line that opens a table row and contains no hosted run link is simply another table -- the
    ledger shares ``governance/verification.md`` with plenty of those, and they stay ignored. A line
    that opens a table row AND names a run is a ledger row, and one that does not parse to four
    cells is malformed rather than absent: it is the row a quoted tool line with a literal pipe in
    its outcome produces, which is how the fold of 2026-12-25 wrote a row that its own gates then
    reported as never recorded. Dropping it made the fail-closed rule fail open, in the direction of
    silence, against the input most likely to arrive by paste.
    """
    rows = {}
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("| ["):
            continue
        run = RUN_LINK.search(line)
        if not run:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        invariant(len(cells) == 4,
                  f"{where}:{number}: a ledger row for run {run.group(1)} parses to {len(cells)} "
                  "cells, not 4, so this reader would drop it and the run would read as unrecorded; "
                  "a literal pipe inside a quoted command splits a cell -- write the separator in "
                  "words, as the rows of this table already do")
        run_id = int(run.group(1))
        invariant(run_id not in rows, f"the ledger records run {run_id} twice")
        rows[run_id] = {"line": number, "revision": cells[1].strip("`"), "trigger": cells[2],
                        "outcome": cells[3]}
    invariant(len(rows) > 1, "the verification ledger has no rows to read")
    return rows


class LedgerReaderRefusals(ProseGates):
    """The parser of the per-run ledger is itself under test, because every pointer gate trusts it.

    Each case here is executed rather than reasoned about, and the malformed row is planted in a
    string rather than in the ledger: the committed table parses to four cells on every row today,
    so the strictness below cannot be demonstrated by editing a record and must not be demonstrated
    by asserting that nothing raised.
    """

    GOOD = ("| [51735029645](https://github.com/zarc-labs/OAIF/actions/runs/51735029645) | `4fb9b6b0`"
            " | push to `main` | Ran 1133 tests, OK |\n"
            "| [51734191017](https://github.com/zarc-labs/OAIF/actions/runs/51734191017) | `4fb9b6b0`"
            " | push to `pre-main` | Ran 1133 tests, OK |\n")

    def test_a_well_formed_pair_is_read_and_attributed(self):
        """The positive control: the strict reader still reads the rows the loose one read."""
        rows = parse_ledger_rows(self.GOOD, "probe")
        self.assertEqual(sorted(rows), [51734191017, 51735029645],
                         "the reader does not key rows by the hosted run it was asked to find")
        self.assertEqual(rows[51735029645]["line"], 1,
                         "a row without its line number cannot be attributed, only counted")
        self.assertEqual(rows[51735029645]["trigger"], "push to `main`")

    def test_a_run_row_with_a_literal_pipe_refuses_instead_of_vanishing(self):
        """The defect this fold met: one unescaped pipe made a recorded run read as unrecorded."""
        split = self.GOOD.replace("| Ran 1133 tests, OK |",
                                  '| "252 errors across 18 files | ceiling 248" |')
        self.assertEqual(len(parse_ledger_rows(self.GOOD, "probe")), 2,
                         "the control above must be the text the refusal below differs from by one cell")
        with self.assertRaises(AssertionError) as caught:
            parse_ledger_rows(split, "probe")
        message = str(caught.exception)
        self.assertIn("51735029645", message,
                      "a refusal that does not name the run leaves the reader hunting the table")
        self.assertIn("parses to 5 cells, not 4", message,
                      "the refusal must state the arity it wanted, not just that it disliked the row")
        self.assertIn("probe:1", message,
                      "a refusal without a line number cannot be acted on in a 1,600-line document")

    def test_a_table_row_without_a_run_link_stays_another_table(self):
        """The strictness is scoped to rows that name a run, or it would refuse the whole file."""
        mixed = ("| [native-quarantine-2026-12-23.md](relocation/native-quarantine-2026-12-23.md) | a | b"
                 " | c | d | e |\n") + self.GOOD
        rows = parse_ledger_rows(mixed, "probe")
        self.assertEqual(sorted(rows), [51734191017, 51735029645],
                         "a six-cell table row that names no run must not be read as a ledger row")

if __name__ == "__main__":
    unittest.main()
