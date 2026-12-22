"""Record-key gates for OAIF-QA-040: a prose key claim must name an artifact that holds the key.

This finding was discovered by the integrator during lane acceptance; it is not one of the thirty-nine
audited findings. Two governance records asserted ``release_eligibility`` "in
`governance/baseline-4.0.0.json`". Read as JSON, the frozen manifest has no such top-level key and the
string appears nowhere in its payload; the same is true of `governance/release-gates.json`. The
disposition is emitted only by in-memory report builders -- `verify()` in `oaif/baseline.py` and
`assess()` in `oaif/qualification.py`. The claim was truthful about the disposition and false about its
location, and a reader who opened the freeze manifest to check the gate found no field to check.

Each gate below reads its expectation from the file that owns the value -- governance prose, the parsed
JSON artifacts, the manifest writer, and the two producer modules parsed with ``ast`` -- and compares it
with a sentence in a different place. Nothing here hand-keeps a key list, a line number, a count or a
status token, so editing prose cannot make a gate agree with itself.

Scope limits, stated plainly: these gates prove only that a named key exists where the prose says it
exists, that the manifest and its writer still agree on the key set, and that every producer of the
disposition sets the literal BLOCKED. Nothing here is an approval, a review, an attestation, a
qualification or a release decision and no assertion infers one; ``release_eligibility`` stays
``BLOCKED``, which this suite reads from the code rather than grants.
"""
import ast
import inspect
import json
import re
import unittest
from pathlib import Path

from oaif import baseline as baseline_module
from oaif.baseline import MANIFEST

ROOT = Path(__file__).resolve().parents[1]
GOVERNANCE = ROOT / "governance"
PACKAGE = ROOT / "oaif"
BASELINE_RECORD = ROOT / MANIFEST
DISPOSITION = "release_eligibility"
# A sentence of the shape "`KEY` in `PATH.json`" claims that the parsed payload of PATH holds KEY.
# `\s+` so a wrapped sentence still matches, and the match is taken against the raw text so the
# reported line number is the line the reader has to open.
KEY_LOCATION = re.compile(r"`([A-Za-z_][A-Za-z0-9_]*)`\s+in\s+`([A-Za-z0-9_./-]+\.json)`")
# A sentence of the shape "`FUNC()` in `oaif/PATH.py`" claims that this function of this module is the
# producer of the disposition. Same wrapped-line tolerance, same line-number property.
EMITTER_CLAIM = re.compile(r"`([A-Za-z_][A-Za-z0-9_]*)\(\)`\s+in\s+`(oaif/[A-Za-z0-9_./-]+\.py)`")
# How far an attribution sentence may run from the field it attributes before this gate stops reading.
WINDOW = 700
# The two negation spellings the records use for "this approves nothing".
NOT_APPROVAL = re.compile(r"not an approval|Nothing here is an approval")
# The manifest writer is read as an object, not as a name typed in here, so renaming or reshaping the
# builder is a change these gates notice rather than a constant they copy.
WRITER = getattr(baseline_module, "build")


def governance_markdown():
    """Every governance record, as (repository-relative path, text), read at run time."""
    return [(path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8"))
            for path in sorted(GOVERNANCE.rglob("*.md"))]


def json_artifacts():
    """Every tracked JSON artifact under governance/, as (relative path, parsed payload)."""
    out = []
    for path in sorted(GOVERNANCE.rglob("*.json")):
        out.append((path.relative_to(ROOT).as_posix(),
                    json.loads(path.read_text(encoding="utf-8"))))
    return out


def line_of(text, offset):
    """The 1-based line holding ``offset``, so a failure names a place a reader can open."""
    return text.count("\n", 0, offset) + 1


def payload_keys(payload):
    """Every mapping key reachable in a parsed JSON payload, nested included."""
    found = set()
    stack = [payload]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            for key, value in node.items():
                found.add(key)
                stack.append(value)
        elif isinstance(node, list):
            stack.extend(node)
    return found


def constants_for(node, key):
    """String literals assigned to ``key`` inside ``node`` by dict literal or by subscript store.

    Both shapes count because a report builder may build its dict in one step or in several; the gate
    is about the value the key carries, not about the spelling the module happens to use.
    """
    values = []
    for child in ast.walk(node):
        if isinstance(child, ast.Dict):
            for k, v in zip(child.keys, child.values):
                if isinstance(k, ast.Constant) and k.value == key and isinstance(v, ast.Constant):
                    if isinstance(v.value, str):
                        values.append(v.value)
        elif isinstance(child, ast.Assign):
            for target in child.targets:
                named = (isinstance(target, ast.Subscript) and isinstance(target.slice, ast.Constant)
                         and target.slice.value == key)
                if named and isinstance(child.value, ast.Constant) and isinstance(child.value.value, str):
                    values.append(child.value.value)
    return values


def functions_by_file():
    """Every function in the package as {relative path: {function name: ast node}}."""
    out = {}
    for path in sorted(PACKAGE.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        rel = path.relative_to(ROOT).as_posix()
        body = out.setdefault(rel, {})
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                body[node.name] = node
    return out


def disposition_emitters():
    """{(relative path, function name): literals that function gives the disposition key}."""
    out = {}
    for rel, functions in functions_by_file().items():
        for name, node in functions.items():
            values = constants_for(node, DISPOSITION)
            if values:
                out[(rel, name)] = sorted(set(values))
    return out


def writer_return_literal(key):
    """The string literal the manifest writer assigns ``key`` in the record it returns."""
    tree = ast.parse(inspect.getsource(WRITER))
    returned = [node for node in ast.walk(tree) if isinstance(node, ast.Return)]
    self_keys = [node.value for node in returned if isinstance(node.value, ast.Dict)]
    if len(self_keys) != 1:
        raise AssertionError(f"{WRITER.__name__} returns {len(self_keys)} dict literals; this gate "
                             "reads one manifest shape and cannot tell which to compare with")
    values = constants_for(self_keys[0], key)
    if len(values) != 1:
        raise AssertionError(f"the writer sets {key!r} {len(values)} times; expected exactly one value")
    return values[0]


def attribution_window(text):
    """The sentences that carry the disposition claim, and nothing else.

    A whole-record scan would sweep in unrelated "`func()` in `oaif/x.py`" prose and demand that each
    of those functions emit the disposition. The window starts at each ``release_eligibility`` mention
    and runs to the end of its sentence, which is where an attribution of that field has to sit.
    """
    spans = []
    quoted = f"`{DISPOSITION}`"
    start = text.find(quoted)
    while start != -1:
        end = min(len(text), start + len(quoted) + WINDOW)
        stop = text.find(". ", start, end)
        spans.append(text[start:end if stop == -1 else stop + 1])
        start = text.find(quoted, start + len(quoted))
    return spans


def claims(pattern, text):
    """[(group1, group2, line)] for every match of ``pattern`` in ``text``."""
    return [(m.group(1), m.group(2), line_of(text, m.start())) for m in pattern.finditer(text)]


class RecordKeyClaims(unittest.TestCase):
    """The prose, the manifest and the builders must agree about where the disposition lives."""

    def test_key_location_claims_in_governance_prose_resolve(self):
        """Every "`KEY` in `FILE.json`" sentence names a key that file's payload actually holds."""
        artifacts = dict(json_artifacts())
        unresolved = []
        checked = 0
        for rel, text in governance_markdown():
            for key, target, line in claims(KEY_LOCATION, text):
                checked += 1
                if target not in artifacts:
                    unresolved.append(f"{rel}:{line}: names `{target}`, which governance does not "
                                      f"publish as a parseable JSON artifact")
                    continue
                if key not in payload_keys(artifacts[target]):
                    unresolved.append(f"{rel}:{line}: `{key}` is not a key of the parsed {target}")
        self.assertEqual(unresolved, [],
                         "governance prose asserts a key at a location that does not hold it "
                         f"(checked {checked} key-location claims)")

    def test_key_location_matcher_reports_a_missing_key_and_passes_a_present_one(self):
        """Controls for the matcher above: it must fire on a bogus key and stay silent on a real one.

        A regex that matches nothing passes every assertion built on it, so the mechanism is tested
        against itself here: one sentence naming a key the payload lacks has to be reported, and one
        naming a key it holds must not be.
        """
        real = sorted(payload_keys(json.loads(BASELINE_RECORD.read_text(encoding="utf-8"))))
        if not real:
            self.fail("the freeze manifest parsed to no keys at all; the control below is meaningless")
        present = real[0]
        invented = "not_a_key_at_all_zzz"
        self.assertNotIn(invented, real, "the control fixture stopped being a bogus key")
        text = ("and `{bogus}` in `{file}` stays `BLOCKED`.\n"
                "and `{present}` in `{file}` stays `BLOCKED`.".format(
                    bogus=invented, present=present, file=MANIFEST))
        reported = claims(KEY_LOCATION, text)
        self.assertEqual(len(reported), 2, f"the matcher saw {len(reported)} of 2 control claims")
        keys = {key for key, _, _ in reported}
        self.assertEqual(keys, {invented, present})
        payload = json.loads(BASELINE_RECORD.read_text(encoding="utf-8"))
        self.assertNotIn(invented, payload_keys(payload),
                         "control failed: a bogus key was accepted as present")
        self.assertIn(present, payload_keys(payload),
                      "control failed: a real key was not found by payload_keys")

    def test_freeze_manifest_key_set_equals_the_writers_output(self):
        """The shipped manifest carries exactly the keys the writer builds, and not more."""
        manifest = json.loads(BASELINE_RECORD.read_text(encoding="utf-8"))
        returned = [node for node in ast.walk(ast.parse(inspect.getsource(WRITER)))
                    if isinstance(node, ast.Return) and isinstance(node.value, ast.Dict)]
        self.assertEqual(len(returned), 1, "the writer's manifest shape is no longer one dict literal")
        keys = [k.value for k in returned[0].value.keys if isinstance(k, ast.Constant)
                and isinstance(k.value, str)]
        self.assertEqual(len(keys), len(returned[0].value.keys),
                         "the writer's manifest literal has a non-string key")
        self.assertEqual(len(keys), len(set(keys)),
                         "the writer returns a duplicated manifest key; the shipped record cannot "
                         "match a shape that is not a set")
        self.assertEqual(set(manifest), set(keys),
                         f"the manifest keys {sorted(set(manifest) ^ set(keys))} drifted from the "
                         "key set the writer returns; re-pin with the writer or correct the writer")
        self.assertNotIn(DISPOSITION, manifest,
                         "the freeze manifest now holds the disposition key the records used to claim "
                         "it held; if that is real, the prose correction this lane landed is stale")

    def test_no_governance_json_artifact_carries_the_disposition_key(self):
        """The corrected prose depends on the manifest and the gates record not holding the key."""
        artifacts = json_artifacts()
        self.assertTrue(artifacts, "no JSON artifact under governance/ to check")
        for rel, payload in artifacts:
            with self.subTest(artifact=rel):
                self.assertNotIn(DISPOSITION, payload_keys(payload),
                                 f"{rel} gained the disposition key as a parsed key; the records that "
                                 "say it is absent are now false in the other direction")
                self.assertNotIn(DISPOSITION, json.dumps(payload),
                                 f"{rel} now contains {DISPOSITION} somewhere in its payload")

    def test_every_disposition_producer_sets_the_blocked_literal(self):
        """Whatever code emits the disposition emits the literal BLOCKED, never a granted token."""
        emitters = disposition_emitters()
        self.assertTrue(emitters, "no function in the package sets the disposition key any more; the "
                                  "records that attribute BLOCKED to a producer are unsupported")
        for (rel, name), values in sorted(emitters.items()):
            with self.subTest(producer=f"{rel}:{name}"):
                self.assertEqual(values, ["BLOCKED"],
                                 f"{rel}:{name} sets {DISPOSITION} to {values}; the disposition this "
                                 "programme records is BLOCKED and nothing here may grant otherwise")

    def test_prose_named_producers_emit_the_blocked_disposition(self):
        """Each producer the records name really exists and really sets BLOCKED -- and vice versa.

        The attribution is read from the prose, so deleting the key from a report builder, or adding a
        new builder without citing it in the record, breaks this gate in the direction that matters.
        """
        named = set()
        for _, text in governance_markdown():
            if DISPOSITION not in text:
                continue
            for span in attribution_window(text):
                for pair in _pairs(claims(EMITTER_CLAIM, span)):
                    named.add(pair)
        self.assertTrue(named, f"no governance record attributes {DISPOSITION} to a code producer")
        emitters = disposition_emitters()
        unmet = sorted(pair for pair in named
                       if emitters.get(pair) != ["BLOCKED"])
        self.assertEqual(unmet, [],
                         f"these prose-named producers do not emit {DISPOSITION} == BLOCKED: {unmet}; "
                         f"the package emits it in {sorted(emitters)}")
        uncited = sorted(pair for pair in emitters if pair not in named)
        self.assertEqual(uncited, [],
                         f"these producers emit {DISPOSITION} but no governance record names them, so "
                         f"a reader cannot find them: {uncited}")

    def test_records_state_the_manifest_disposition_field_and_its_derived_value(self):
        """Where the manifest does keep its disposition is `status`, at the value the writer sets."""
        stated = writer_return_literal("status")
        manifest = json.loads(BASELINE_RECORD.read_text(encoding="utf-8"))
        self.assertEqual(manifest.get("status"), stated,
                         "the shipped manifest status differs from the writer's literal; the records "
                         "quote the writer, so one of the two moved without the other")
        records = [(rel, text) for rel, text in governance_markdown() if DISPOSITION in text]
        self.assertTrue(records, "no governance record discusses the disposition any more")
        for rel, text in records:
            with self.subTest(record=rel):
                self.assertIn("`status`", text,
                              f"{rel} redirects the reader to the manifest but never names its field")
                self.assertIn(stated, text,
                              f"{rel} must state the manifest's own disposition value {stated!r}, "
                              "derived from the writer rather than typed in here")

    def test_corrected_records_keep_the_disposition_and_the_correction_clause(self):
        """The correction kept the substance: BLOCKED, no approval, and the retired location named."""
        for rel, text in governance_markdown():
            if DISPOSITION not in text:
                continue
            with self.subTest(record=rel):
                self.assertIn("BLOCKED", text, f"{rel} dropped the disposition it exists to state")
                self.assertTrue(NOT_APPROVAL.search(text),
                                f"{rel} no longer says plainly that it approves nothing")
                self.assertIn("no such key", text,
                              f"{rel} attributes the field to code without saying the manifest lacks it")
                self.assertIn("correction", text,
                              f"{rel} changed the claim without recording that it corrected itself; "
                              "these records correct in place, they do not silently drop claims")
                self.assertEqual([f"{rel}:{line}" for _, _, line in
                                  _retired(text)], [],
                                 f"{rel} asserts {DISPOSITION} at a JSON location again")


def _pairs(claims_found):
    """(target, name) from the tuples ``claims`` returns, dropping the line number."""
    return [(target, name) for name, target, _ in claims_found]


def _retired(text):
    """Key-location claims in ``text`` that name the disposition -- the retired spelling."""
    return [(key, target, line) for key, target, line in claims(KEY_LOCATION, text)
            if key == DISPOSITION]


if __name__ == "__main__":
    unittest.main()
