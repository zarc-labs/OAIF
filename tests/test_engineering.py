"""Prove the OAIF 4.0.0 identifier-syntax vocabulary against the measured source patterns,
and prove uniqueness enforcement in the independent dialect.

The source patterns are recorded in the committed vocabulary and pinned there by source
schema blob SHA; this module proves the class language against that recorded text. It is
not a soundness proof of the recording itself - see the vocabulary's own limitations.

Folded into the discovery root on 2026-12-23 by owner decision F-6, recorded in
`governance/owner-decisions-2026-12-22.md`, so that the required consolidated verdict executes this
suite instead of leaving it to the collection-scoped workflow. The dialect directory is put on
`sys.path` only for the imports below and restored afterwards, as in `tests/test_dialect4.py`: a
bare `sdk` or `conformance` left importable from the collection would shadow the repository's own
tree of that name for every later module in the same process.
"""
from __future__ import annotations

import itertools
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from collection_lane import DIALECT_DIR, REVISION, SYNTAX_CLASSES_FORMAT
# Both spellings are tried: discovery puts tests/ on the path, `python -m unittest tests.<mod>`
# puts only the repository root there. The git probe below is bounded (OAIF-QA-020), and it goes
# through the shared runner so a stall names the command instead of surfacing as a bare
# ``TimeoutExpired`` with no attribution.
try:
    from probe_bounds import GIT_BOUND_SECONDS, run_bounded
except ImportError:
    from tests.probe_bounds import GIT_BOUND_SECONDS, run_bounded

ROOT = Path(__file__).resolve().parent.parent
DIALECT = DIALECT_DIR
_PATH_BEFORE = list(sys.path)
sys.path.insert(0, str(DIALECT))
import model
from conformance import _unique_elements
from model import (ModelError, Contract, read_json, syntax_alphabet, syntax_matches,
                   syntax_outside_alphabet, syntax_sample, syntax_vocabulary)
from sdk import javascript_sdk
sys.path[:] = _PATH_BEFORE

HERE = DIALECT
SEED = 20261222
WITNESSES_PER_CLASS = 700
CONSTRUCTED_PER_CLASS = 700
UNIQUE_COLLECTIONS = ("InterfaceIdCollection", "FactIdCollection", "DependencyReferenceCollection",
                      "SensitivityCollection", "UnconstrainedTextCollection", "RequiredTextCollection")


def pool():
    characters = set()
    for name in syntax_vocabulary()["alphabet_vocabulary"]:
        characters.update(syntax_alphabet(name))
    for definition in syntax_vocabulary()["classes"].values():
        for part in definition["parts"]:
            if "literal" in part:
                characters.update(part["literal"])
            elif "segmented" in part:
                characters.update(part["segmented"]["separator"])
    return sorted(characters) + ["!", " ", ".", "-", "_"]


def construct(class_name, rng):
    out = []
    for part in syntax_vocabulary()["classes"][class_name]["parts"]:
        if "literal" in part:
            out.append(part["literal"])
        elif "alphabet" in part:
            characters = syntax_alphabet(part["alphabet"])
            count = rng.randint(part["min"], min(part["max"], part["min"] + 6))
            out.append("".join(rng.choice(characters) for _ in range(count)))
        else:
            spec = part["segmented"]
            characters = syntax_alphabet(spec["alphabet"])
            count = rng.randint(spec["count_min"], spec["count_min"] + 2)
            out.append(spec["separator"].join(
                "".join(rng.choice(characters) for _ in range(rng.randint(spec["min"], spec["min"] + 4)))
                for _ in range(count)))
    return "".join(out)


def mutate(value, rng, characters):
    if not value:
        return value
    index = rng.randrange(len(value))
    choice = rng.randrange(3)
    if choice == 0:
        return value[:index] + rng.choice(characters) + value[index + 1:]
    if choice == 1:
        return value[:index] + value[index + 1:]
    return value[:index] + rng.choice(characters) + value[index:]


def witnesses(class_name, rng, characters):
    for _ in range(WITNESSES_PER_CLASS):
        yield "".join(rng.choice(characters) for _ in range(rng.randint(0, 96)))
    for _ in range(CONSTRUCTED_PER_CLASS):
        value = construct(class_name, rng)
        yield value
        for _ in range(3):
            yield mutate(value, rng, characters)


class SyntaxVocabularyTests(unittest.TestCase):
    def setUp(self):
        self.vocabulary = syntax_vocabulary()
        self.classes = self.vocabulary["classes"]

    def test_vocabulary_shape(self):
        self.assertEqual(self.vocabulary["format"], SYNTAX_CLASSES_FORMAT)
        self.assertEqual(self.vocabulary["revision"], REVISION)
        self.assertEqual(len(self.classes), 26)
        self.assertEqual(len(self.vocabulary["alphabet_vocabulary"]), 9)
        for name, definition in self.classes.items():
            with self.subTest(name=name):
                self.assertTrue(definition["source_patterns"], "class with no measured source pattern")
                self.assertTrue(definition["source_locations"], "class with no measured source location")
                self.assertTrue(definition["parts"], "class with no parts")

    def test_every_recorded_pattern_maps_to_exactly_one_class(self):
        recorded = set()
        for name, definition in self.classes.items():
            for pattern in definition["source_patterns"]:
                self.assertNotIn(pattern, recorded, f"{pattern} mapped to two classes")
                recorded.add(pattern)
        self.assertEqual(len(recorded), 26)

    def test_soundness_class_never_admits_a_refused_value(self):
        rng = random.Random(SEED)
        characters = pool()
        unsound = []
        checked = 0
        for class_name, definition in sorted(self.classes.items()):
            regexes = [re.compile(pattern) for pattern in definition["source_patterns"]]
            for value in witnesses(class_name, rng, characters):
                checked += 1
                if not syntax_matches(class_name, value):
                    continue
                for regex in regexes:
                    if regex.fullmatch(value) is None:
                        unsound.append((class_name, regex.pattern, value))
            if len(unsound) > 8:
                break
        self.assertEqual(unsound, [], f"{len(unsound)} unsound accepts")
        self.assertGreater(checked, 80000, "soundness comparison ran on too few witnesses")

    def test_completeness_within_declared_caps(self):
        rng = random.Random(SEED + 1)
        incomplete = []
        checked = 0
        for class_name, definition in sorted(self.classes.items()):
            regex = re.compile(definition["source_patterns"][0])
            for _ in range(CONSTRUCTED_PER_CLASS):
                value = construct(class_name, rng)
                checked += 1
                if regex.fullmatch(value) is None:
                    incomplete.append((class_name, regex.pattern, value))
            if len(incomplete) > 8:
                break
        self.assertEqual(incomplete, [], f"{len(incomplete)} constructed witnesses refused by the source")
        self.assertGreater(checked, 10000)

    def test_perturbation_control_the_instrument_can_fail(self):
        original = model._vocabulary
        mutated = json.loads(json.dumps(original))
        for part in mutated["classes"]["workspace_id"]["parts"]:
            if "alphabet" in part:
                part["alphabet"] = "path_segment"
        model._vocabulary = mutated
        model._parts.clear()
        try:
            probe = "WS-a.b"
            self.assertTrue(syntax_matches("workspace_id", probe),
                            "a widened alphabet must be admitted, so the control can fail")
            self.assertIsNone(re.compile("^WS-[A-Z0-9-]+$").fullmatch(probe),
                              "the source pattern must refuse the widened value")
        finally:
            model._vocabulary = original
            model._parts.clear()
        self.assertFalse(syntax_matches("workspace_id", "WS-a.b"), "the control must not leak")

    def test_narrowing_is_disclosed_not_hidden(self):
        definition = self.classes["workspace_id"]
        regex = re.compile(definition["source_patterns"][0])
        over = "WS-" + "A" * 1025
        self.assertIsNotNone(regex.fullmatch(over), "the unbounded source accepts the over-bound value")
        self.assertFalse(syntax_matches("workspace_id", over),
                         "the class refuses it; this is the declared narrowing, not an equivalence")
        self.assertTrue(syntax_matches("workspace_id", "WS-" + "A" * 1024))

    def test_exhaustive_small_classes(self):
        digits = syntax_alphabet("digit")
        self.assertEqual(len(list(itertools.product(digits, repeat=3))), 1000)
        for class_name, prefix, pattern in (("component_id", "CMP-", "^CMP-[0-9]{3}$"),
                                            ("interface_id", "INT-", "^INT-[0-9]{3}$")):
            regex = re.compile(pattern)
            self.assertEqual(self.classes[class_name]["source_patterns"], [pattern])
            disagreements = 0
            for combination in itertools.product(digits, repeat=3):
                value = prefix + "".join(combination)
                if (regex.fullmatch(value) is not None) != syntax_matches(class_name, value):
                    disagreements += 1
            self.assertEqual(disagreements, 0, f"{class_name} disagrees with the source pattern")

    def test_negative_witness_is_class_specific(self):
        for class_name in sorted(self.classes):
            with self.subTest(class_name=class_name):
                character = syntax_outside_alphabet(class_name)
                forbidden = set()
                for part in self.classes[class_name]["parts"]:
                    if "literal" in part:
                        forbidden.update(part["literal"])
                    elif "alphabet" in part:
                        forbidden.update(syntax_alphabet(part["alphabet"]))
                    else:
                        forbidden.update(syntax_alphabet(part["segmented"]["alphabet"]))
                self.assertNotIn(character, forbidden)
                self.assertFalse(syntax_matches(class_name, character))

    def test_segmented_paths_refuse_a_trailing_separator(self):
        for value in ("A/", "a/b/", "/", "A//B", "A/B/"):
            self.assertFalse(syntax_matches("workspace_path", value), f"{value!r} must be refused")
        for value in ("A", "A/B", "a.b-c_d/e.f"):
            self.assertTrue(syntax_matches("workspace_path", value), f"{value!r} must be admitted")

    def test_shortest_witness_satisfies_every_class(self):
        for class_name in sorted(self.classes):
            with self.subTest(class_name=class_name):
                value = syntax_sample(class_name)
                self.assertTrue(syntax_matches(class_name, value), f"{class_name} sample refused")
                for pattern in self.classes[class_name]["source_patterns"]:
                    self.assertIsNotNone(re.compile(pattern).fullmatch(value),
                                         f"{class_name} sample refused by {pattern}")


class UniquenessTests(unittest.TestCase):
    def setUp(self):
        self.contract = Contract(read_json(HERE / "engineering-contract.json"))
        self.types = self.contract.declaration()["types"]

    def test_unique_list_refuses_a_repeated_element(self):
        for name in UNIQUE_COLLECTIONS:
            with self.subTest(name=name):
                self.assertIs(self.types[name]["unique"], True)
                values = _unique_elements(self.contract, self.types[name]["element"], 2)
                self.assertEqual(len(set(values)), 2, "the distinct witnesses are not distinct")
                self.contract.value(name, values)
                with self.assertRaises(ModelError) as caught:
                    self.contract.value(name, [values[0], values[0]])
                self.assertEqual(str(caught.exception), "duplicate list element")

    def test_uniqueness_is_not_imposed_where_the_source_does_not_declare_it(self):
        self.assertNotIn("unique", self.types["EngineeringNote"])
        self.assertEqual(self.types["EngineeringNote"]["form"], "text")

    def test_fixed_length_array_does_not_carry_uniqueness(self):
        for name, spec in self.types.items():
            if spec["form"] == "array":
                self.assertNotIn("unique", spec, "a fixed-length array must not claim uniqueness")

    def test_unknown_syntax_class_is_refused(self):
        declaration = self.contract.declaration()
        declaration["types"]["WorkspaceId"]["syntax"] = "workspace_identifiers"
        with self.assertRaises(ModelError):
            Contract(declaration)

    def test_syntax_key_is_refused_on_other_forms(self):
        declaration = self.contract.declaration()
        declaration["types"]["Sensitivity"]["syntax"] = "role_name"
        with self.assertRaises(ModelError):
            Contract(declaration)

    def test_unique_key_is_refused_on_a_text_form(self):
        declaration = self.contract.declaration()
        declaration["types"]["WorkspaceId"]["unique"] = True
        with self.assertRaises(ModelError):
            Contract(declaration)


class MappingTests(unittest.TestCase):
    def setUp(self):
        self.mapping = read_json(HERE / "engineering-document-mapping.json")
        self.vocabulary = syntax_vocabulary()

    def test_census_is_recomputed_not_asserted(self):
        documents = self.mapping["documents"]
        fields = [entry for document in documents.values() for entry in document["fields"].values()]
        census = self.mapping["census"]
        patterns = {entry["source_constraints"]["pattern"] for entry in fields
                    if "pattern" in entry["source_constraints"]}
        self.assertEqual(census["documents"], len(documents))
        self.assertEqual(census["field_paths"], len(fields))
        self.assertEqual(census["distinct_patterns"], len(patterns))
        self.assertEqual(patterns, {p for d in self.vocabulary["classes"].values() for p in d["source_patterns"]})
        self.assertEqual(census["unique_items_fields"], sum(1 for f in fields if f["unique"]))
        self.assertEqual(census["unbounded_text_fields"],
                         sum(1 for f in fields if "minLength" in f["source_constraints"]
                             and "maxLength" not in f["source_constraints"]))
        self.assertEqual(census["unbounded_list_fields"],
                         sum(1 for f in fields if "minItems" in f["source_constraints"]
                             and "maxItems" not in f["source_constraints"]))

    def test_every_pattern_bearing_field_resolves_to_a_class(self):
        found = set()
        located = 0
        for name, document in self.mapping["documents"].items():
            for path, field in document["fields"].items():
                pattern = field["source_constraints"].get("pattern")
                if pattern is None:
                    self.assertIsNone(field["syntax_class"], f"{name}:{path} declares no pattern but a class")
                    continue
                located += 1
                found.add(pattern)
                self.assertIsNotNone(field["syntax_class"], f"{name}:{path} has an unmapped pattern")
                self.assertEqual(field["syntax_disposition"], "PRESERVED")
                self.assertIn(pattern, self.vocabulary["classes"][field["syntax_class"]]["source_patterns"])
        self.assertGreater(located, 0)
        self.assertEqual(found, {p for d in self.vocabulary["classes"].values() for p in d["source_patterns"]})

    def test_source_identity_is_pinned(self):
        # Twelve rows here publish `byte_identical: true` beside a `zarc_blob` and a `studio_blob`, and
        # an OAIF checkout cannot compute any of those three: `collection/generate_engineering.py`
        # measured them against two repositories this tree does not ship, which is why
        # `governance/contract-only-scope.md` calls the generator "not part of the portable lane".
        # The assertion that stood here read the flag out of the file and required it to be true, so it
        # passed on a row whose two recorded blobs differed -- self-attestation, not a gate. Everything
        # checkable inside this tree is now checked: the flag is recomputed from the pair it describes,
        # both halves are git-object shaped, the row set equals the mapped-document set in both
        # directions, the date the artifact publishes is the date the generator states and is not later
        # than the revision that ships it, and the generator still derives the flag from
        # `zarc_blob == studio_blob` instead of restating it. The external leg is opt-in, because a
        # release gate that changes when another repository commits is not a gate: set OAIF_ZARC_ROOT
        # and OAIF_STUDIO_ROOT to the two checkouts and every row is re-measured from the fetched bytes
        # through the generator's own `blob()`. Absent them, the dated tie above is the whole claim.
        authority = self.mapping["source_authority"]
        tool = ROOT / "collection" / "generate_engineering.py"
        self.assertIn('"byte_identical": zarc_blob == studio_blob', tool.read_text(encoding="utf-8"),
                      "collection/generate_engineering.py no longer derives the identity flag from the "
                      "two blobs it computes, so the published rows assert a relationship nothing produces")
        spec = spec_from_file_location("engineering_generator_probe", tool)
        generator = module_from_spec(spec)
        spec.loader.exec_module(generator)
        self.assertEqual(authority["measured_at"], generator.MEASURED_AT,
                         "the mapping and its generator disagree on when the identity pair was measured, "
                         "so neither record can be quoted as the measurement")
        self.assertRegex(authority["measured_at"], r"^\d{4}-\d{2}-\d{2}$",
                         f"source_authority.measured_at {authority['measured_at']!r} is not an ISO date, "
                         "so a reader cannot tell how old the identity claim is")
        head = run_bounded(["git", "-C", str(ROOT), "log", "-1", "--format=%cI"],
                           bound=GIT_BOUND_SECONDS, capture_output=True, text=True)
        if head.returncode == 0 and head.stdout.strip():
            self.assertLessEqual(authority["measured_at"], head.stdout.strip()[:10],
                                 f"source_authority.measured_at {authority['measured_at']} postdates the "
                                 f"revision that publishes it ({head.stdout.strip()[:10]}), so the record "
                                 "claims a measurement that has not happened yet")
        self.assertEqual(sorted(authority["repositories"]),
                         sorted(["zarc-labs/ZARC", "zarc-labs/ZARC-Studio"]),
                         "source_authority.repositories no longer names the two upstream trees the blob "
                         "pairs come from, so the claim has no stated source")
        names = set(self.mapping["documents"])
        self.assertEqual(set(authority["schemas"]), names,
                         "the identity rows and the mapped documents are not the same twelve files, so a "
                         "document ships without a pinned source or a pin describes nothing")
        # The same twelve rows ship twice, once per generated artifact, and nothing compared the copies
        # before: a reader of `syntax-classes.json` and a reader of the mapping were able to be reading
        # two different claims about the same upstream bytes.
        self.assertEqual(self.vocabulary["provenance"]["schemas"], authority["schemas"],
                         "the two generated artifacts publish different copies of the identity rows, so "
                         "the mapping and the vocabulary no longer make the same claim about the source")
        self.assertEqual(self.vocabulary["provenance"]["measured_at"], authority["measured_at"],
                         "the vocabulary and the mapping date the same identity measurement differently")
        roots = [os.environ.get(name) for name in ("OAIF_ZARC_ROOT", "OAIF_STUDIO_ROOT")]
        live = all(roots) and all(Path(root).is_dir() for root in roots)
        re_measured = 0
        for name, document in self.mapping["documents"].items():
            with self.subTest(name=name):
                identity = authority["schemas"][name]
                self.assertEqual(document["$id"], identity["$id"])
                for field in ("zarc_blob", "studio_blob"):
                    self.assertRegex(identity[field], r"^[0-9a-f]{40}$",
                                     f"{name}.{field} is not a 40-character lower-case hex object id, so it "
                                     "names no git blob and the row's identity claim is filler")
                self.assertIs(identity["byte_identical"], identity["zarc_blob"] == identity["studio_blob"],
                              f"{name}: the byte_identical flag disagrees with the blob pair the same row "
                              "publishes; the flag is a statement about those two ids and nothing else")
                if live:
                    pair = (generator.blob(Path(roots[0]), generator.SCHEMA_DIR / f"{name}.schema.json"),
                            generator.blob(Path(roots[1]), generator.STUDIO_DIR / f"{name}.schema.json"))
                    self.assertEqual(pair, (identity["zarc_blob"], identity["studio_blob"]),
                                     f"{name}: the recorded pair does not match the bytes under "
                                     "OAIF_ZARC_ROOT / OAIF_STUDIO_ROOT, so the mapping is stale against "
                                     "the upstream it claims to mirror")
                    re_measured += 1
        self.assertEqual(re_measured, len(names) if live else 0,
                         "the cross-repo leg reported a row count that does not match whether the two "
                         "upstream roots were reachable, so the suite cannot say what it verified")

    def test_the_mapping_check_refuses_a_planted_drift(self):
        """PRD-032 positive control: the generator's ``--check`` mode really refuses a changed mirror.

        The register's row is that the drift mode exists and no leg invokes it. Wiring it into
        `collection/run_checks.py` only matters if the mode can fail, and that cannot be shown by a grep.
        This needs no upstream checkout: it synthesizes a schema pair that exercises every pattern the
        vocabulary claims to measure, generates the two artifacts from it in a scratch directory, then
        runs `--check` twice -- once clean, which must exit 0, and once with one planted byte inside a
        recorded `zarc_blob`, which must come back non-zero naming the artifact. So the control runs
        wherever the suite runs, and it fails loudly rather than skipping if the generator's invariants
        change under it. The committed artifacts are never touched: the scratch copy of the script writes
        beside itself, and `HERE` resolves to the temporary directory.

        The separate claim that the COMMITTED mirror reproduces from the real upstream trees is measured
        by `test_source_identity_is_pinned` when `OAIF_ZARC_ROOT` / `OAIF_STUDIO_ROOT` name checkouts, and
        it is recorded as NOT RUN when they do not.
        """
        tool = ROOT / "collection" / "generate_engineering.py"
        spec = spec_from_file_location("engineering_drift_probe", tool)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)
        generator = module
        patterns = sorted(generator.PATTERN_TO_CLASS)
        self.assertGreater(len(patterns), 1,
                           "the vocabulary claims a single source pattern, so this control measures nothing")
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw) / "collection"
            (work / "dialect4").mkdir(parents=True)
            shutil.copyfile(tool, work / "generate_engineering.py")
            zarc = Path(raw) / "zarc"
            studio = Path(raw) / "studio"
            (zarc / generator.SCHEMA_DIR).mkdir(parents=True, exist_ok=True)
            (studio / generator.STUDIO_DIR).mkdir(parents=True, exist_ok=True)
            (zarc / generator.SCHEMA_DIR / "registry.json").write_text("{}\n", encoding="utf-8")
            for index, document in enumerate(("synthetic-alpha", "synthetic-beta")):
                properties = {}
                for number, pattern in enumerate(patterns):
                    if number % 2 != index:
                        continue
                    properties[f"field_{number}"] = {
                        "type": "string",
                        "pattern": pattern,
                        "minLength": 1,
                        "maxLength": generator.LONG,
                    }
                self.assertTrue(properties, f"no source pattern landed in {document}")
                payload = json.dumps({"$id": f"https://example.invalid/{document}/1.0.0",
                                      "title": document, "type": "object",
                                      "required": sorted(properties), "properties": properties},
                                     indent=2, sort_keys=True) + "\n"
                for directory in (zarc / generator.SCHEMA_DIR, studio / generator.STUDIO_DIR):
                    (directory / f"{document}.schema.json").write_text(payload, encoding="utf-8")
            argv = [sys.executable, "-B", str(work / "generate_engineering.py"),
                    "--zarc-root", str(zarc), "--studio-root", str(studio)]
            write = subprocess.run(argv, capture_output=True, text=True, cwd=str(ROOT), timeout=600)
            self.assertEqual(write.returncode, 0,
                             f"the generator refused to build the synthetic mirror, so the control below "
                             f"is unreachable: {write.stdout[-400:]}{write.stderr[-400:]}")
            clean = subprocess.run([*argv, "--check"], capture_output=True, text=True,
                                   cwd=str(ROOT), timeout=600)
            self.assertEqual(clean.returncode, 0,
                             f"the check refused a freshly generated, unchanged artifact pair: "
                             f"{clean.stdout[-400:]}{clean.stderr[-400:]}")
            target = work / "dialect4" / "engineering-document-mapping.json"
            payload = target.read_bytes()
            anchor = b'"zarc_blob": "'
            self.assertIn(anchor, payload, "the generated mapping carries no recorded zarc blob to perturb")
            at = payload.rindex(anchor) + len(anchor) + 3
            planted = payload[:at] + (b"0" if payload[at:at + 1] != b"0" else b"1") + payload[at + 1:]
            self.assertNotEqual(planted, payload, "the planted byte was a no-op, so this control is vacuous")
            target.write_bytes(planted)
            drifted = subprocess.run([*argv, "--check"], capture_output=True, text=True,
                                     cwd=str(ROOT), timeout=600)
            self.assertNotEqual(drifted.returncode, 0,
                                "the check accepted a mapping whose recorded source blob was changed "
                                "under it, so the leg wired into the harness cannot fail")
            self.assertIn("mapping drift: dialect4/engineering-document-mapping.json",
                          drifted.stderr + drifted.stdout,
                          f"the check refused for an unrelated reason: {drifted.stderr[-400:]}")

    def test_agreed_bounds_are_open_not_invented(self):
        self.assertEqual(self.mapping["disposition_vocabulary"]["OPEN"],
                         "an owner, standards or domain decision is required before a mapping can be fixed")
        self.assertTrue(self.vocabulary["narrowing_policy"]["agreed_upper_bounds"].startswith("OPEN"))
        open_fields = sum(1 for document in self.mapping["documents"].values()
                          for field in document["fields"].values() if field["agreed_bound"] == "OPEN")
        self.assertGreater(open_fields, 0, "no field records an open bound")


HARNESS = """import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const sdk = await import(pathToFileURL(process.argv[2]).href);
const lines = readFileSync(process.argv[3], 'utf-8').split('\\n').filter(Boolean);
let bad = 0;
for (const line of lines) {
  const c = JSON.parse(line);
  let accepted = true;
  try { sdk.validateObservation(c.interaction, c.value); } catch { accepted = false; }
  if (accepted !== (c.expected === 'accept')) { bad++; console.log('MISMATCH ' + c.interaction + ' expected=' + c.expected); }
}
console.log('MISMATCHES=' + bad);
"""


class EcmascriptMirrorTests(unittest.TestCase):
    def test_mirror_agrees_with_the_python_checker_on_every_corpus_case(self):
        node = shutil.which("node")
        self.assertIsNotNone(node, "the ECMAScript mirror gate requires Node, already pinned by the repository workflow")
        contract = Contract(read_json(HERE / "engineering-contract.json"))
        corpus = HERE / "engineering-conformance-corpus.jsonl"
        self.assertTrue(corpus.is_file(), "generate the engineering corpus before running this gate")
        with tempfile.TemporaryDirectory() as temporary:
            module = Path(temporary) / "sdk.mjs"
            module.write_text(javascript_sdk(contract), encoding="utf-8")
            harness = Path(temporary) / "harness.mjs"
            harness.write_text(HARNESS, encoding="utf-8")
            result = subprocess.run([node, str(harness), str(module), str(corpus)],
                                    capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "MISMATCHES=0",
                         "the ECMAScript mirror disagrees with the Python checker")


if __name__ == "__main__":
    unittest.main(verbosity=2)