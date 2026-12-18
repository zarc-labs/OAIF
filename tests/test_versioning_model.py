# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""metamodel-core versioning policy review model checks; review-only, no admission."""
import json
from pathlib import Path
import re
import subprocess
import unittest

from metamodel.versioning_model import (
    admit_sequence, classify, compare, compatible, parse)

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "metamodel/versioning-review-01"
OPS = {"compare": compare, "classify": classify, "compatible": compatible,
       "admit_sequence": admit_sequence}


class D02VersioningModelTests(unittest.TestCase):
    def setUp(self):
        self.model = json.loads((BASE / "model.json").read_text(encoding="utf-8"))
        self.fixture = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))

    def run_case(self, row):
        op = OPS[row["op"]]
        return op(row["input"]) if row["op"] == "admit_sequence" else op(*row["input"])

    def test_python_vectors(self):
        rows = self.fixture["cases"]
        self.assertEqual(len({r["id"] for r in rows}), len(rows))
        for row in rows:
            with self.subTest(id=row["id"]):
                self.assertEqual(self.run_case(row), row["expected"])

    def test_node_vectors(self):
        run = subprocess.run(
            ["node", str(ROOT / "metamodel/check_versioning_review.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(run.stdout), {"cases": self.model["case_count"]})

    def test_conformance_validator(self):
        run = subprocess.run(
            ["node", str(ROOT / "conformance/check_versioning_review.mjs")],
            cwd=ROOT, check=True, capture_output=True, text=True, timeout=30)
        report = json.loads(run.stdout)
        self.assertEqual(report["status"], "PASS")
        self.assertIs(report["normative_admission"], False)
        self.assertEqual(report["scope"], "REVIEW_ONLY")

    def test_review_scope_and_pins(self):
        self.assertEqual(self.model["status"], "REVIEW_ONLY")
        self.assertIs(self.model["normative_admission"], False)
        self.assertEqual(self.model["evidence_state"], "NOT_VERIFIED")
        self.assertIs(self.fixture["normative_admission"], False)
        self.assertEqual(self.model["case_count"], len(self.fixture["cases"]))
        idl = json.loads((ROOT / "idl/draft-versioning-policy-v1.json")
                         .read_text(encoding="utf-8"))
        self.assertEqual(idl["format"], "oaif.versioning-policy-review/1")
        self.assertIs(idl["normative_admission"], False)

    def test_python_negative_cases(self):
        self.assertEqual(parse("1.00.0"), None)
        self.assertEqual(parse("1.0.0-rc1"), None)
        self.assertEqual(parse(None), None)
        self.assertEqual(compare("1.0.0", None), "INVALID")
        self.assertEqual(classify(None, None), "INVALID")
        self.assertEqual(compatible("2.0.0", "1.9.9"), "INCOMPATIBLE")
        self.assertEqual(admit_sequence("1.0.0"), {"status": "INVALID"})
        self.assertEqual(admit_sequence(["1.0.0"] * 65), {"status": "INVALID"})
        self.assertEqual(admit_sequence(["9999999999.0.0", "10000000000.0.0"]),
                         {"status": "INVALID"})

    def test_classification_table(self):
        self.assertEqual(classify("0.0.0", "0.0.1"), "COMPATIBLE_PATCH")
        self.assertEqual(classify("0.0.0", "0.1.0"), "COMPATIBLE_MINOR")
        self.assertEqual(classify("0.1.0", "1.0.0"), "BREAKING_MAJOR")
        self.assertEqual(classify("1.2.3", "1.2.4"), "COMPATIBLE_PATCH")
        self.assertEqual(classify("1.2.3", "2.0.0"), "BREAKING_MAJOR")
        self.assertEqual(classify("1.2.3", "1.2.3"), "UNCHANGED")
        self.assertEqual(classify("1.2.3", "1.2.2"), "NON_MONOTONIC")


# --- the single version domain (OAIF-M04) ------------------------------------
# Reviewing this tree found two contradictory version domains: the versioning
# policy model accepted components above 65535 while every other evaluator
# rejected them. `idl/version-domain-v1.json` now records the one domain and
# lists every module that enforces it. The class below proves the record and the
# sources still agree.
#
# It deliberately does NOT import or execute any evaluator. Each module's bound
# and digit rule are read out of its own source text, so the check stays cheap,
# needs no Node, and cannot be satisfied by a module that raises the bound while
# still passing its own vectors.

# The version-component idiom `(0|[1-9][0-9]{0,N})`. It cannot match the
# unrelated identifier quantifier `[A-Za-z0-9._-]{0,63}`, so the digit scan
# stays scoped to real version grammars.
DOMAIN_GRAMMAR = re.compile(r"\(\s*0\s*\|\s*\[1-9\]\s*\[0-9\]\s*\{0,(\d+)\s*\}")
NAMED_BOUND = re.compile(r"\bMAX_COMPONENT\s*=\s*(\d+)")
NAMED_DIGITS = re.compile(r"\bMAX_COMPONENT_DIGITS\s*=\s*(\d+)")
# Any version-component quantifier wider than five digits, in any spelling.
WIDE_COMPONENT = re.compile(r"\[1-9\]\[0-9\]\{0,(?:[5-9]|\d{2,})\}")
# A five or six digit numeric comparison is a component bound candidate. The
# identifier-length quantifier 63 is not one, and neither is an underscored
# literal such as the 1_000_000 ppm drift ceiling.
BOUND_COMPARISON = re.compile(r"(?:<=|>=|>)\s*(\d{5,6})\b")
DOMAIN_RECORD = "idl/version-domain-v1.json"


class VersionDomainConsistencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.domain = json.loads((ROOT / DOMAIN_RECORD).read_text(encoding="utf-8"))

    def test_record_is_review_only(self):
        self.assertEqual(self.domain["format"], "oaif.version-domain/1")
        self.assertEqual(self.domain["status"], "REVIEW_ONLY")
        self.assertIs(self.domain["normative_admission"], False)

    def test_declared_domain_matches_the_owner_decision(self):
        component = self.domain["component_domain"]
        self.assertEqual([component["minimum"], component["maximum"]], [0, 65535])
        self.assertEqual(component["max_decimal_digits"], 5)
        self.assertEqual(component["leading_zeros"], "forbidden")
        self.assertEqual(component["malformed_handling"],
                         "INVALID, never coerced, never truncated, never silently renormalized")

    def test_the_two_shapes_are_named_and_distinct(self):
        families = {f["id"]: f for f in self.domain["contract_families"]}
        self.assertEqual(set(families), {"revision_triple", "endpoint_revision_pair"})
        self.assertEqual(families["revision_triple"]["arity"], 3)
        self.assertEqual(families["endpoint_revision_pair"]["arity"], 2)
        for family in families.values():
            text = family["revision_selection_tie_break"].lower()
            self.assertIn("numeric", text,
                          f"{family['id']} states no numeric revision tie-break")
            self.assertNotIn("lexicographic", text.split(".")[0],
                             f"{family['id']} revision ordering is still textual")

    def test_every_enforcing_module_declares_the_recorded_bound(self):
        inventory = self.domain["enforcement_inventory"]
        self.assertGreaterEqual(len(inventory), 12,
                                "the enforcement inventory stopped covering the tree")
        styles = set()
        for row in inventory:
            with self.subTest(module=row["path"]):
                path = ROOT / row["path"]
                self.assertTrue(path.is_file(), f"{row['path']} no longer exists")
                styles.add(row["bound_declaration"])
                if path.suffix == ".json":
                    self.assertEqual(row["bound_declaration"], "declared-grammar")
                    grammar = json.loads(path.read_text(encoding="utf-8"))["grammar"]
                    self.assertEqual(grammar["version"].count("{0,4}"), 3,
                                     "the declared grammar is no longer five digits per component")
                    self.assertEqual(grammar["max_component"], row["expected_max_component"])
                    self.assertEqual(grammar["max_component_digits"], row["expected_max_digits"])
                    self.assertEqual(grammar["component_range"],
                                     [0, row["expected_max_component"]])
                    continue
                source = path.read_text(encoding="utf-8")
                named = [int(n) for n in NAMED_BOUND.findall(source)]
                compared = {int(n) for n in BOUND_COMPARISON.findall(source)}
                bound = row["expected_max_component"]
                if row["bound_declaration"] == "named-constant":
                    # (1) the greppable module-level constant carries the bound
                    self.assertTrue(named,
                                    f"{row['path']} lost its module-level MAX_COMPONENT")
                    self.assertEqual(set(named), {bound},
                                     f"{row['path']} names a bound other than {bound}: "
                                     f"{sorted(set(named))}")
                elif row["bound_declaration"] == "inline-literal":
                    # The module states the bound inline instead of naming it. That
                    # is accepted, but nothing else may be compared against.
                    self.assertIn(str(bound), source,
                                  f"{row['path']} no longer states the {bound} component bound")
                    self.assertEqual(compared - {bound}, set(),
                                     f"{row['path']} compares components against a foreign "
                                     f"bound {sorted(compared - {bound})}")
                    self.assertEqual(set(named) - {bound}, set(),
                                     f"{row['path']} names a contradicting MAX_COMPONENT")
                else:
                    self.fail(f"{row['path']} declares an unknown bound style "
                              f"{row['bound_declaration']!r}")
                # (2) no version-component grammar wider than five digits survives
                self.assertEqual(WIDE_COMPONENT.findall(source), [],
                                 f"{row['path']} still carries a wide version grammar")
                # (3) the digit rule agrees with the record
                if row["expected_max_digits"] is None:
                    continue
                quantifiers = {int(n) for n in DOMAIN_GRAMMAR.findall(source)}
                digits = {int(n) for n in NAMED_DIGITS.findall(source)}
                self.assertTrue(quantifiers or digits,
                                f"{row['path']} states no component digit rule")
                if quantifiers:
                    self.assertEqual(quantifiers, {row["expected_max_digits"] - 1},
                                     f"{row['path']} grammar admits "
                                     f"{max(quantifiers) + 1} digits, the record says "
                                     f"{row['expected_max_digits']}")
                if digits:
                    self.assertEqual(digits, {row["expected_max_digits"]},
                                     f"{row['path']} MAX_COMPONENT_DIGITS drifted")
        self.assertEqual(styles, {"named-constant", "inline-literal", "declared-grammar"},
                         "the inventory stopped covering both declaration styles")

    def test_named_constant_and_literal_bound_never_disagree(self):
        # A module may declare the bound twice: once as the greppable constant
        # and once inline in the comparison. Both must say the same thing.
        for row in self.domain["enforcement_inventory"]:
            path = ROOT / row["path"]
            if path.suffix == ".json":
                continue
            with self.subTest(module=row["path"]):
                source = path.read_text(encoding="utf-8")
                for value in NAMED_BOUND.findall(source):
                    self.assertEqual(int(value), row["expected_max_component"])

    def test_idl_grammar_equals_the_python_module_grammar(self):
        idl = json.loads((ROOT / "idl/draft-versioning-policy-v1.json")
                         .read_text(encoding="utf-8"))
        python = (ROOT / "metamodel/versioning_model.py").read_text(encoding="utf-8")
        javascript = (ROOT / "metamodel/versioning_model.mjs").read_text(encoding="utf-8")
        declared = idl["grammar"]["version"].replace("\\.", ".")
        for source, label in ((python, "python"), (javascript, "javascript")):
            found = DOMAIN_GRAMMAR.findall(source)
            self.assertEqual(len(found), 3, f"{label} grammar lost a component")
            self.assertEqual(max(int(n) for n in found), 4, f"{label} digit rule drifted")
        self.assertIn("(0|[1-9][0-9]{0,4})", declared)

    def test_recorded_pre_fix_contradiction_is_reproducible(self):
        # The decision block cites a measured contradiction. Confirm the inputs
        # it names are still the ones that proved it, and that the narrowed
        # model now rejects all three rather than silently dropping the case.
        rows = {row[0]: row for row in
                self.domain["decision"]["measured_pre_fix_contradiction"]["rows"]}
        for value in ("1.0.70000", "1.0.65536", "9999999999.0.0"):
            with self.subTest(value=value):
                self.assertIn(value, rows)
                self.assertEqual(parse(value), None,
                                 f"{value} is still accepted, so the domains diverge again")
                self.assertEqual(compare(value, "1.0.0"), "INVALID")
                self.assertEqual(classify(value, "1.0.0"), "INVALID")
        # In-domain values must be untouched by the narrowing.
        self.assertEqual(parse("65535.65535.65535"), (65535, 65535, 65535))
        self.assertEqual(parse("0.0.0"), (0, 0, 0))

    def test_malformed_examples_in_the_idl_are_actually_malformed(self):
        idl = json.loads((ROOT / "idl/draft-versioning-policy-v1.json")
                         .read_text(encoding="utf-8"))
        for value in idl["examples"]["malformed"]:
            with self.subTest(value=value):
                self.assertEqual(parse(value), None)

    def test_clauses_carry_the_enforced_compatibility_rules(self):
        # OAIF-M05: the compatibility contract must state every rule the two
        # evaluators enforce. Check the clauses exist and name their sites.
        by_id = {c["id"]: c["text"] for c in self.domain["clauses"]}
        for clause in ("OAIF-CL-VDM-001", "OAIF-CL-VDM-002", "OAIF-CL-VDM-003",
                       "OAIF-CL-VDM-004", "OAIF-CL-VDM-005", "OAIF-CL-VDM-006",
                       "OAIF-CL-VDM-007", "OAIF-CL-VDM-008", "OAIF-CL-VDM-009",
                       "OAIF-CL-VDM-010", "OAIF-CL-VDM-011"):
            self.assertIn(clause, by_id, f"{clause} disappeared from the version domain")
            self.assertTrue(by_id[clause].strip())
        self.assertIn("NOT lexicographic", by_id["OAIF-CL-VDM-007"])
        self.assertIn("stateful.py", by_id["OAIF-CL-VDM-005"])
        self.assertIn("stateful.mjs", by_id["OAIF-CL-VDM-005"])


# --- cross-evaluator parity for the single version domain --------------------
# The static class above reads each module's bound out of its own source text.
# That catches a widened literal, but it cannot show that the Python and the
# JavaScript grammar are the SAME grammar, nor that the literal agrees with the
# constant in the file beside it. Two failure modes remain open without it:
#
#   * someone edits `metamodel/versioning_model.py`'s regex and not the `.mjs`
#     one, so the two languages admit different strings;
#   * someone edits a module's MAX_COMPONENT_DIGITS and leaves the regex
#     quantifier behind, so the constant describes a grammar the module does not
#     accept.
#
# Both are closed here, and the expected domain is derived from
# ``idl/version-domain-v1.json`` rather than restated in this file: the contract
# is the source of truth, so editing the contract moves the gate and editing a
# module without the contract fails it. The enforcing modules are enumerated from
# the contract's own enforcement_inventory plus a sweep of the tree, never from a
# hardcoded pair list.

IDIOM = re.compile(r"\(\s*0\s*\|\s*\[1-9\]\s*\[0-9\]\s*(?:\{0,(\d+)\}|\*)\s*\)")
DOT_SEPARATOR = re.compile(r"\\\.")
# Word-boundary on purpose: MAX_COMPONENT_DIGITS must not count as a mention of
# the numeric bound, so a module that declares the constant and never compares
# against it drops below the count of two asserted below.
APPLICATION = re.compile(r"\bMAX_COMPONENT\b")
# A module that states the bound inline instead of naming it. Five or six digits
# only, so the 64-character identifier quantifier and small limits stay out.
INLINE_BOUND = re.compile(r"(?:<=|>=|>|,)\s*(\d{5,6})\b")
SCAN_SUFFIXES = {".py", ".mjs", ".js", ".json"}
PRUNED = {".git", "node_modules", "build", "dist", "__pycache__", ".venv"}
PARITY_RUNNER = "metamodel/check_version_domain_parity.mjs"


def grammar_sites(root=ROOT):
    """Every file whose source text carries a dotted version-component grammar.

    A line qualifies when it repeats the component idiom across a dot separator.
    Unbounded spellings `(0|[1-9][0-9]*)` qualify too, so a newly widened grammar
    shows up here instead of only in the drift assertions.
    """
    sites = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in SCAN_SUFFIXES:
            continue
        if PRUNED & set(path.relative_to(root).parts):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        relative = path.relative_to(root).as_posix()
        widths, unbounded = set(), False
        for line in text.splitlines():
            found = IDIOM.findall(line)
            if not found or not (len(found) > 1 or DOT_SEPARATOR.search(line)):
                continue
            for width in found:
                if width == "":
                    unbounded = True
                else:
                    widths.add(int(width))
        if widths or unbounded:
            sites[relative] = {"widths": widths, "unbounded": unbounded}
    return sites


def skeleton(text):
    """Collapse a grammar to its component-and-separator shape.

    `(0|[1-9][0-9]{0,4})\\.(...)\\.(...)` and the same pattern anchored for
    JavaScript, or double-escaped inside a JSON string, all reduce to the same
    string, so a Python literal, a JavaScript literal and a declared grammar can
    be compared directly while any real difference in the component rule or the
    component count survives the reduction.
    """
    collapsed = re.sub(r"[\s\"'/`\\^$]", "", text)
    return IDIOM.sub("C", collapsed)


def expanded(skel):
    """`C(.C){2}` -> `C.C.C`, so both canonical spellings compare as one shape."""
    return re.sub(r"\(\.C\)\{(\d+)\}", lambda m: ".C" * int(m.group(1)), skel)


def grammar_slice(line):
    """The grammar substring of a source line, from first component to group end."""
    found = list(IDIOM.finditer(line))
    if not found:
        return None
    end = found[-1].end()
    repetition = re.match(r"\)*\{(\d+)\}", line[end:])
    if repetition:
        end += repetition.end()
    return line[found[0].start():end]


def jsonify(value):
    if isinstance(value, tuple):
        return [jsonify(item) for item in value]
    if isinstance(value, list):
        return [jsonify(item) for item in value]
    if isinstance(value, dict):
        return {key: jsonify(item) for key, item in value.items()}
    return value


class VersionDomainParityTests(unittest.TestCase):
    """The record, every grammar literal, both languages: one domain."""

    @classmethod
    def setUpClass(cls):
        cls.domain = json.loads((ROOT / DOMAIN_RECORD).read_text(encoding="utf-8"))
        component = cls.domain["component_domain"]
        cls.bound = component["maximum"]
        cls.digits = component["max_decimal_digits"]
        cls.minimum = component["minimum"]
        cls.canonical = component["canonical_component_grammar"]
        cls.forms = {name: text for name, text in
                     component["canonical_revision_triple_forms"].items() if name != "note"}
        cls.inventory = {row["path"]: row for row in cls.domain["enforcement_inventory"]}
        cls.exemptions = {row["path"]: row for row in cls.domain["divergent_sites"]}
        cls.skeletons = {skeleton(text) for text in cls.forms.values()}
        cls.shape = max(expanded(sk) for sk in cls.skeletons)
        cls.sites = grammar_sites()

    # --- the record itself ----------------------------------------------------
    def test_component_domain_is_self_consistent(self):
        widths = {int(n) for n in IDIOM.findall(self.canonical)}
        self.assertEqual(widths, {self.digits - 1},
                         "the canonical component grammar no longer matches max_decimal_digits")
        self.assertEqual(len(str(self.bound)), self.digits,
                         "the numeric bound and the declared digit width disagree")
        self.assertLessEqual(self.bound, 10 ** self.digits - 1,
                             "the bound is wider than the grammar admits")
        self.assertGreaterEqual(self.bound, 10 ** (self.digits - 1),
                                "the declared width is wider than the bound requires")
        self.assertEqual(self.minimum, 0)
        arity = {f["id"]: f["arity"] for f in self.domain["contract_families"]}
        shapes = {expanded(skel) for skel in self.skeletons}
        self.assertEqual(len(shapes), 1,
                         f"the canonical triple spellings describe different shapes: {shapes}")
        shape = shapes.pop()
        self.assertEqual(shape.count("C"), arity["revision_triple"],
                         f"the canonical grammar is not an arity-{arity['revision_triple']} triple: {shape}")
        self.assertEqual(shape.count("."), arity["revision_triple"] - 1)
        for name, text in self.forms.items():
            self.assertIn(skeleton(text), self.skeletons, f"canonical form {name} is unregistered")

    def test_inventory_rows_restate_the_component_domain(self):
        # Without this, a row could be edited to a new bound and the per-module
        # assertions would chase it while the declared domain said otherwise.
        arities = {f["id"]: f["arity"] for f in self.domain["contract_families"]}
        for path, row in self.inventory.items():
            with self.subTest(module=path):
                self.assertEqual(row["expected_max_component"], self.bound,
                                 f"{path} row disagrees with component_domain.maximum")
                self.assertIn(row["shape"], arities)
                if row["shape"] == "revision_triple":
                    self.assertEqual(arities[row["shape"]], 3)
                    self.assertEqual(row["expected_max_digits"], self.digits,
                                     f"{path} row disagrees with max_decimal_digits")
                else:
                    self.assertIsNone(row["expected_max_digits"],
                                      "a pair shape claims a digit rule it does not enforce")
        self.assertGreaterEqual(len(self.inventory), 15)

    # --- the tree matches the record -----------------------------------------
    def test_sweep_finds_no_unregistered_grammar_site(self):
        self.assertGreaterEqual(len(self.sites), 15,
                                "the grammar sweep stopped finding the known sites")
        for path, site in sorted(self.sites.items()):
            if path == DOMAIN_RECORD:
                continue  # the record quotes the grammar it defines
            with self.subTest(module=path):
                if path not in self.inventory:
                    self.assertIn(path, self.exemptions,
                                  f"{path} carries a version grammar but is in neither the "
                                  f"enforcement inventory nor divergent_sites")
                    continue
                self.assertFalse(site["unbounded"],
                                 f"{path} was widened to an unbounded component grammar")
                self.assertEqual(site["widths"], {self.digits - 1},
                                 f"{path} carries a component width the record does not admit")

    def test_exempted_sites_stay_documented_and_narrow_is_not_silent(self):
        for path, row in self.exemptions.items():
            with self.subTest(module=path):
                self.assertTrue(row["finding"].strip())
                self.assertIn(row["classification"],
                              {"REPORTED_NOT_FIXED", "OUT_OF_DOMAIN",
                               "NOT_A_VERSION_SITE", "NOT_AN_EVALUATOR"})
                self.assertTrue(row["why_not_fixed_here"].strip())
        # An exemption whose path disappears is stale debt, and a site that was
        # repaired must be moved into the inventory instead.
        for path in self.exemptions:
            target = ROOT / path
            if target.is_file() and path in self.sites and path in self.inventory:
                self.fail(f"{path} is both exempted and registered")

    # --- literal versus constant, inside each module -------------------------
    def test_every_grammar_literal_equals_the_canonical_form(self):
        # Every registered module that writes the grammar at all must write the
        # canonical one. This is what makes the retained literal safe instead of
        # a second hand-written truth: the literal is compared to the record.
        checked = 0
        for path in self.inventory:
            target = ROOT / path
            if not target.is_file() or path == DOMAIN_RECORD:
                continue
            text = target.read_text(encoding="utf-8")
            for line in text.splitlines():
                slice_ = grammar_slice(line)
                if slice_ is None or not (len(IDIOM.findall(line)) > 1
                                          or DOT_SEPARATOR.search(line)):
                    continue
                with self.subTest(module=path, grammar=slice_[:70]):
                    self.assertEqual(expanded(skeleton(slice_)), self.shape,
                                     f"{path} states a triple grammar that is not the canonical "
                                     f"spelling recorded in {DOMAIN_RECORD}")
                    checked += 1
        self.assertGreaterEqual(checked, 12, "the literal comparison went vacuous")

    def test_literal_and_named_constant_agree_within_each_module(self):
        for path, row in self.inventory.items():
            target = ROOT / path
            if not target.is_file() or path.endswith(".json"):
                continue
            with self.subTest(module=path):
                text = target.read_text(encoding="utf-8")
                widths = {int(n) for n in IDIOM.findall(text) if n}
                declared_digits = {int(n) for n in NAMED_DIGITS.findall(text)}
                declared_bound = {int(n) for n in NAMED_BOUND.findall(text)}
                if declared_bound:
                    self.assertEqual(declared_bound, {self.bound},
                                     f"{path} names a MAX_COMPONENT the record does not state")
                    self.assertGreaterEqual(len(APPLICATION.findall(text)), 2,
                                            f"{path} declares MAX_COMPONENT and never applies it")
                if declared_digits:
                    self.assertEqual(declared_digits, {self.digits},
                                     f"{path} names a MAX_COMPONENT_DIGITS the record does not state")
                if widths:
                    self.assertEqual(widths, {self.digits - 1},
                                     f"{path} grammar is {max(widths) + 1} digits wide, "
                                     f"the record says {self.digits}")
                    # The grammar is a literal on purpose, so the only bridge
                    # between it and the constant is this joint assertion.
                    if declared_digits:
                        self.assertEqual(max(widths) + 1, declared_digits.pop())

    # --- python against javascript, on the same inputs -----------------------
    def test_python_and_javascript_siblings_derive_the_same_domain(self):
        # Modules come in language pairs. Each pair must declare one domain, not
        # two: the digit rule and the numeric bound are read out of both sources
        # and compared, whatever form each language uses to state them.
        pairs = {}
        for path in self.inventory:
            target = ROOT / path
            if not target.is_file() or path.endswith(".json"):
                continue
            stem = (target.parent / target.stem).as_posix()
            pairs.setdefault(stem, {})[target.suffix] = path
        paired = 0
        for stem, languages in sorted(pairs.items()):
            if set(languages) != {".py", ".mjs"}:
                continue
            paired += 1
            facts = {suffix: self.domain_facts(ROOT / languages[suffix]) for suffix in languages}
            with self.subTest(module=stem):
                self.assertEqual(facts[".py"][0], facts[".mjs"][0],
                                 f"{stem}: the two languages state different numeric bounds "
                                 f"({facts['.py'][0]} vs {facts['.mjs'][0]})")
                self.assertEqual(facts[".py"][1], facts[".mjs"][1],
                                 f"{stem}: the two languages state different digit rules "
                                 f"({facts['.py'][1]} vs {facts['.mjs'][1]})")
                for suffix, (bound, digits) in facts.items():
                    self.assertEqual(bound, self.bound, f"{languages[suffix]} bound drifted")
                    if digits is not None:
                        self.assertEqual(digits, self.digits, f"{languages[suffix]} digits drifted")
        self.assertGreaterEqual(paired, 5, "the language-pair sweep went vacuous")

    def domain_facts(self, path):
        """(numeric bound, digit width) as one module states them, or None."""
        text = path.read_text(encoding="utf-8")
        bounds = {int(n) for n in NAMED_BOUND.findall(text)}
        if not bounds:
            bounds = {int(n) for n in INLINE_BOUND.findall(text)}
        widths = {int(n) + 1 for n in IDIOM.findall(text) if n}
        digits = {int(n) for n in NAMED_DIGITS.findall(text)}
        stated = widths | digits
        if len(bounds) > 1 or len(stated) > 1:
            return ("contradictory", "contradictory")
        return (next(iter(bounds)) if bounds else None,
                next(iter(stated)) if stated else None)

    def admitted(self, value):
        parts = value.split(".")
        return (len(parts) == 3 and all(part.isdigit() and 1 <= len(part) <= self.digits
                                        and (part == "0" or part[0] != "0")
                                        and self.minimum <= int(part) <= self.bound
                                        for part in parts))

    def test_python_and_javascript_admit_identically(self):
        run = subprocess.run(["node", str(ROOT / PARITY_RUNNER)], cwd=ROOT,
                             check=True, capture_output=True, text=True, timeout=60)
        report = json.loads(run.stdout)
        self.assertEqual(report["normative_admission"], False)
        self.assertEqual(report["max_component"], self.bound)
        self.assertEqual(report["max_component_digits"], self.digits)
        self.assertGreaterEqual(len(report["probes"]), 8)
        self.assertGreaterEqual(len(report["cases"]), 30)
        for value, verdicts in sorted(report["probes"].items()):
            with self.subTest(value=value):
                expected = self.admitted(value)
                js = json.loads(verdicts["parse"])
                py = parse(value)
                self.assertEqual(js is not None, expected,
                                 f"the JavaScript evaluator admits {value} against the record")
                self.assertEqual(list(py) if py is not None else None, js,
                                 f"python and javascript disagree on {value}")
                self.assertEqual(json.loads(verdicts["grammar"]), expected,
                                 f"the contract-derived probe predicate disagrees for {value}")
                self.assertEqual(compare(value, "1.0.0"), json.loads(verdicts["compare"]),
                                 f"{value}: compare diverges between the two evaluators")
                self.assertEqual(classify(value, "1.0.0"), json.loads(verdicts["classify"]),
                                 f"{value}: classify diverges between the two evaluators")

    def test_python_and_javascript_agree_on_every_registered_case(self):
        # The behavioural half: the JavaScript verdicts must equal the Python
        # verdicts case by case, independently of the recorded expectations. Two
        # evaluators that each match `expected` could still disagree with each
        # other on a case `expected` was written from only one of them.
        run = subprocess.run(["node", str(ROOT / PARITY_RUNNER)], cwd=ROOT,
                             check=True, capture_output=True, text=True, timeout=60)
        report = json.loads(run.stdout)
        fixture = json.loads((BASE / "vectors.json").read_text(encoding="utf-8"))
        rows = {row["id"]: row for row in fixture["cases"]}
        self.assertEqual(sorted(rows), sorted(report["cases"]),
                         "the two languages are not running the same case set")
        for case_id, js_raw in sorted(report["cases"].items()):
            with self.subTest(case=case_id):
                row = rows[case_id]
                py = self.evaluate(row)
                self.assertEqual(jsonify(py), json.loads(js_raw),
                                 f"{case_id}: python and javascript diverge")
                self.assertEqual(json.loads(js_raw), jsonify(row["expected"]),
                                 f"{case_id}: javascript diverges from the recorded expectation")
        domain_rows = {row["id"]: row for row in
                       json.loads((ROOT / "test-vectors/d08-version-compat-v1.json")
                                  .read_text(encoding="utf-8"))["version_domain_boundary_cases"]}
        self.assertEqual(sorted(domain_rows), sorted(report["domain_cases"]))
        for case_id, verdicts in sorted(report["domain_cases"].items()):
            with self.subTest(domain_case=case_id):
                revision = domain_rows[case_id]["revision"]
                js = json.loads(verdicts["parse"])
                py = parse(revision)
                self.assertEqual(list(py) if py is not None else None, js)
                self.assertEqual(js is not None, self.admitted(revision),
                                 f"{case_id} disagrees with the contract-derived domain")
                # The recorded expectation is the policy-model verdict, so the
                # JavaScript evaluator must reproduce it too, not only Python.
                self.assertEqual(js, domain_rows[case_id]["expected"][0],
                                 f"{case_id}: javascript disagrees with the recorded domain case")
                self.assertEqual(json.loads(verdicts["compare"]), compare(revision, "1.0.0"),
                                 f"{revision}: compare diverges between the two evaluators")
                self.assertEqual(json.loads(verdicts["classify"]), classify(revision, "1.0.0"),
                                 f"{revision}: classify diverges between the two evaluators")

    @staticmethod
    def evaluate(row):
        op = OPS[row["op"]]
        result = op(row["input"]) if row["op"] == "admit_sequence" else op(*row["input"])
        return list(result) if isinstance(result, tuple) else result


if __name__ == "__main__":
    unittest.main()