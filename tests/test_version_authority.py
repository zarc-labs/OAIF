"""Single version authority gate for the OAIF candidate.

``oaif/__init__.py`` is the one declared source of the candidate version. Every other
identity in the repository -- the release-gate record, the schema ``$id`` major segment,
every ``format`` constant, and every ``profile_version`` the reference implementation
emits -- MUST agree with it. Values are read from the files at test time; no expected
version literal is duplicated here, so the gate reports drift instead of restating it.

This is an internal consistency check only. A pass is not a release approval, an
independent review or a qualification result.
"""
import ast
import re
import unittest

import oaif
from oaif import models, native, wire
from oaif.contract import ROOT, load

# The single declared authority, read from the package rather than restated here.
AUTHORITY = oaif.__version__
MAJOR = AUTHORITY.split(".")[0]

# Identity token: oaif, optionally .<kind>, then /<version>. Anchored on the surrounding
# quote so prose such as "format: oaif/3.0.0." cannot contribute a trailing delimiter.
OAIF_IDENTITY = re.compile(r'"(oaif(?:\.[a-z][a-z0-9-]*)?/([0-9][0-9.]*))"')
# A 1.x OAIF identity. The negative lookahead keeps 10.x and 1.0.0-alpha style tokens out
# of the decision path; only a leading major version of 1 is treated as legacy.
LEGACY_IDENTITY = re.compile(r"oaif(?:\.[a-z][a-z0-9-]*)?/1(?![0-9])")
LEGACY_SCHEMA_ID = re.compile(r"/schemas/1/")
LEGACY_WIT_PACKAGE = re.compile(r"package\s+oaif:[A-Za-z0-9_-]+@1(?![0-9])")

SCHEMA_DIR = ROOT / "schemas"
CONTRACT_EXAMPLE = ROOT / "examples" / "bindings" / "observation.yaml"
TESTS_DIR = ROOT / "tests"
# Trees whose contents are produced or declared by this candidate. tests/ is deliberately
# absent: tests/test_contract.py must keep a legacy "oaif/1.0.0" format value to prove that
# such input is refused, and rewriting that probe would remove the guard it exists to test.
IDENTITY_TREES = ("oaif", "schemas", "bindings", "examples", "governance")

# Audit item T1. A test that needs an identity reads it from the surface that declares it -- a
# schema ``format`` const, a module constant such as oaif.artifacts.REVIEW_VALUE_FORMAT, or a value
# composed from AUTHORITY -- so the suite holds no second place a release must remember. The
# remainder below is a census of the quoted strings that still spell the full version, and the only
# permitted entries are deliberate negative probes: literals chosen to be WRONG, which must not be
# derived from the authority or they would stop refusing anything.
VERSION_LITERAL = re.compile(re.escape(AUTHORITY))
VERSION_PROBES = {
    # Four malformed identities (a lookalike prefix, a hyphen, a wrong case, an empty kind) the
    # checker must refuse, so none of them may be composed from the identity it is refusing.
    "test_composition_semantics.py": 4,
    # Two contract versions picked to DISAGREE with the fixture's own declared version. They are
    # arbitrary tokens, not the candidate: the example contract they refuse says 1.0.0.
    "test_interop_records.py": 2,
}


def version_literals(path):
    """Quoted strings in a test module that spell the full candidate version, docstrings excluded.

    Prose may name a release; a string constant that a checker compares against is a second
    authority, so only value positions are censused.
    """
    tree = ast.parse(path.read_text(encoding="utf-8"))
    documentation = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr) \
                and isinstance(body[0].value, ast.Constant) \
                and isinstance(body[0].value.value, str):
            documentation.add(id(body[0].value))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and id(node) not in documentation and VERSION_LITERAL.search(node.value):
            found.append(node.value)
    return found


def restatements():
    """file -> the quoted version spellings it holds, for every module under tests/."""
    return {path.name: tuple(version_literals(path)) for path in sorted(TESTS_DIR.glob("*.py"))}



def identity_strings(document):
    """Every oaif-namespace identity string declared anywhere inside a parsed document."""
    found = []
    if isinstance(document, dict):
        for value in document.values():
            found.extend(identity_strings(value))
    elif isinstance(document, list):
        for value in document:
            found.extend(identity_strings(value))
    elif isinstance(document, str):
        if re.fullmatch(r"oaif(?:\.[a-z][a-z0-9-]*)?/[0-9][0-9.]*", document):
            found.append(document)
    return found


def format_constants(document):
    """The declared const value for each ``format`` property in a JSON schema."""
    found = []
    if isinstance(document, dict):
        properties = document.get("properties")
        if isinstance(properties, dict) and isinstance(properties.get("format"), dict):
            for keyword in ("const", "enum"):
                value = properties["format"].get(keyword)
                candidates = value if isinstance(value, list) else [value]
                found.extend(v for v in candidates if isinstance(v, str))
        for value in document.values():
            found.extend(format_constants(value))
    elif isinstance(document, list):
        for value in document:
            found.extend(format_constants(value))
    return found


def profile_version_constraints(document):
    """Every declared const/enum value that constrains a ``profile_version`` field."""
    found = []
    if isinstance(document, dict):
        properties = document.get("properties")
        if isinstance(properties, dict) and isinstance(properties.get("profile_version"), dict):
            for keyword in ("const", "enum"):
                value = properties["profile_version"].get(keyword)
                candidates = value if isinstance(value, list) else [value]
                found.extend(v for v in candidates if v is not None)
        for value in document.values():
            found.extend(profile_version_constraints(value))
    elif isinstance(document, list):
        for value in document:
            found.extend(profile_version_constraints(value))
    return found


def source_files():
    for tree in IDENTITY_TREES:
        for path in sorted((ROOT / tree).rglob("*")):
            if path.is_file() and path.suffix in (".py", ".json", ".yaml", ".yml", ".wit"):
                yield path


class VersionAuthority(unittest.TestCase):
    def test_authority_is_declared_exactly_once(self):
        """Only oaif/__init__.py may bind __version__, so there is one authority."""
        declarers = [
            path.relative_to(ROOT).as_posix()
            for path in sorted((ROOT / "oaif").glob("*.py"))
            if re.search(r"(?m)^__version__\s*=", path.read_text(encoding="utf-8"))
        ]
        self.assertEqual(declarers, ["oaif/__init__.py"])
        self.assertRegex(AUTHORITY, r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")

    def test_release_gate_record_matches_authority(self):
        gates = load(ROOT / "governance" / "release-gates.json")
        self.assertEqual(gates["candidate_version"], AUTHORITY)
        # The gate record uses the bare major identity form, as schemas/profiles.json does.
        self.assertEqual(gates["format"], "oaif.release-gates/" + MAJOR)

    def test_schema_id_major_segment_matches_authority(self):
        schemas = sorted(SCHEMA_DIR.glob("*.json"))
        self.assertTrue(schemas)
        for path in schemas:
            with self.subTest(schema=path.name):
                document = load(path)
                schema_id = document.get("$id")
                if schema_id is None:
                    # A document without an address still must not claim another major.
                    continue
                self.assertNotRegex(schema_id, LEGACY_SCHEMA_ID)
                segments = schema_id.split("/")
                self.assertIn("schemas", segments)
                declared_major = segments[segments.index("schemas") + 1]
                self.assertEqual(declared_major, MAJOR, schema_id)
                self.assertEqual(segments[-1], path.name)

    def test_every_format_constant_matches_authority(self):
        """Each declared format const carries the candidate version, or its bare major."""
        checked = 0
        for path in sorted(SCHEMA_DIR.glob("*.json")):
            with self.subTest(schema=path.name):
                document = load(path)
                constants = format_constants(document)
                if constants:
                    checked += len(constants)
                for value in constants:
                    version = value.rsplit("/", 1)[1]
                    self.assertIn(version, (AUTHORITY, MAJOR), value)
                for value in identity_strings(document):
                    self.assertIn(value.rsplit("/", 1)[1], (AUTHORITY, MAJOR), value)
        self.assertGreater(checked, 0, "no format constant found to gate")

    def test_schema_profile_version_constraints_match_authority(self):
        """A schema that pins profile_version pins it to the authority, never a legacy value."""
        checked = 0
        for path in sorted(SCHEMA_DIR.glob("*.json")):
            with self.subTest(schema=path.name):
                for value in profile_version_constraints(load(path)):
                    self.assertEqual(value, AUTHORITY, path.name)
                    checked += 1
        self.assertGreater(checked, 0, "no profile_version constraint found to gate")

    def test_emitted_profile_version_is_the_authority(self):
        """Every reference plan for every profile kind emits the authority identity."""
        contract = load(CONTRACT_EXAMPLE)
        emitted = 0
        for profile in wire.PROFILES:
            member = "observed" if wire.PROFILES[profile][0] == "event" else "count"
            with self.subTest(kind="WIRE", profile=profile):
                plan = wire.plan(contract, member, profile)
                self.assertEqual(plan["profile_version"], AUTHORITY)
                self.assertEqual(plan["format"], "oaif.wire-plan/" + AUTHORITY)
                emitted += 1
        for profile, (kind, _) in models.PROFILES.items():
            member = "count" if kind == "property" else "observed"
            with self.subTest(kind="MODEL", profile=profile):
                plan = models.plan(contract, member, profile)
                self.assertEqual(plan["profile_version"], AUTHORITY)
                self.assertEqual(plan["format"], "oaif.model-plan/" + AUTHORITY)
                emitted += 1
        for profile in native.PROFILES:
            with self.subTest(kind="NATIVE", profile=profile):
                plan = native.plan(contract, "count", profile)
                self.assertEqual(plan["profile_version"], AUTHORITY)
                self.assertEqual(plan["format"], "oaif.native-plan/" + AUTHORITY)
                emitted += 1
        self.assertEqual(emitted, len(wire.PROFILES) + len(models.PROFILES) + len(native.PROFILES))
        self.assertGreater(emitted, 0)

    def test_slice_module_constants_are_derived_not_redeclared(self):
        """The plan modules bind the profile identity from the authority, never a literal."""
        self.assertEqual(wire.PROFILE_VERSION, AUTHORITY)
        self.assertEqual(models.PROFILE_VERSION, AUTHORITY)
        self.assertEqual(native.PROFILE_VERSION, AUTHORITY)
        # models and native import the binding; only wire.py may derive it from the package.
        self.assertRegex(
            (ROOT / "oaif" / "wire.py").read_text(encoding="utf-8"),
            r"(?m)^from \. import __version__ as PROFILE_VERSION$",
        )
        for name in ("models.py", "native.py"):
            source = (ROOT / "oaif" / name).read_text(encoding="utf-8")
            self.assertIn("PROFILE_VERSION", source)
            self.assertNotIn('"' + AUTHORITY + '"', source)

    def test_emitted_format_literals_in_code_match_authority(self):
        """Every quoted oaif-namespace identity written by the checker is the candidate one."""
        found = 0
        for path in sorted((ROOT / "oaif").glob("*.py")):
            source = path.read_text(encoding="utf-8")
            for value, version in OAIF_IDENTITY.findall(source):
                with self.subTest(identity=value, module=path.name):
                    self.assertIn(version, (AUTHORITY, MAJOR), value)
                    found += 1
        self.assertGreater(found, 0, "no emitted format identity literal found to gate")

    def test_checked_in_artifacts_carry_the_authority(self):
        """Catalog rows and stored plan artifacts must not lag the implementation."""
        catalog = load(ROOT / "bindings" / "catalog.json")
        self.assertEqual(catalog["format"], "oaif.binding-catalog/" + AUTHORITY)
        executable = [e for e in catalog["entries"] if e["state"] == "EXECUTABLE_SLICE"]
        self.assertEqual(len(executable), len(wire.PROFILES) + len(models.PROFILES) + len(native.PROFILES))
        for entry in executable:
            with self.subTest(entry=entry["id"]):
                self.assertEqual(entry["profile_version"], AUTHORITY)
        for entry in catalog["entries"]:
            if entry["state"] != "EXECUTABLE_SLICE":
                self.assertIsNone(entry["profile_version"])
        plans = sorted((ROOT / "examples").rglob("*.plan.json"))
        self.assertTrue(plans)
        for path in plans:
            with self.subTest(artifact=path.relative_to(ROOT).as_posix()):
                plan = load(path)
                self.assertEqual(plan["profile_version"], AUTHORITY)
                self.assertEqual(plan["format"].rsplit("/", 1)[1], AUTHORITY)

    def test_no_emitted_artifact_carries_legacy_identity(self):
        """No OAIF-namespace identity in the candidate's own surface is a 1.x one."""
        self.assertNotEqual(MAJOR, "1")
        offenders = []
        for path in source_files():
            text = path.read_text(encoding="utf-8", errors="strict")
            for pattern in (LEGACY_IDENTITY, LEGACY_SCHEMA_ID, LEGACY_WIT_PACKAGE):
                for match in pattern.finditer(text):
                    offenders.append(
                        "%s:%s: %s"
                        % (path.relative_to(ROOT).as_posix(), text[: match.start()].count("\n") + 1, match.group(0))
                    )
        self.assertEqual(offenders, [], "legacy OAIF 1.x identity found:\n" + "\n".join(offenders))

    def test_the_suite_carries_no_second_version_authority(self):
        """No test module spells the candidate version in a compared string except as a probe.

        This is the ratchet the audit item asks for. The ceiling is deliberately a hand-kept
        allowlist rather than a value measured from the same files it bounds: a limit derived from
        the census it is meant to constrain can never be exceeded, so it would report a clean
        suite however many restatements arrived.
        """
        # Positive control: the reader is proven to see a spelling before its absence is reported,
        # so an inert AST walk cannot be mistaken for a clean census.
        control = 'x = "oaif/' + AUTHORITY + '"\n'
        self.assertEqual(len([n for n in ast.walk(ast.parse(control))
                              if isinstance(n, ast.Constant) and isinstance(n.value, str)
                              and VERSION_LITERAL.search(n.value)]), 1,
                         "the version-literal reader finds nothing, so the census below is vacuous")
        found = {name: values for name, values in restatements().items() if values}
        stray = {name: values for name, values in found.items() if name not in VERSION_PROBES}
        self.assertEqual(stray, {}, "test modules restate the candidate version instead of reading "
                                    "it from the surface that declares it: "
                                    + "; ".join(f"{n}: {v}" for n, v in sorted(stray.items())))
        for name, probes in VERSION_PROBES.items():
            with self.subTest(module=name):
                self.assertEqual(len(found.get(name, ())), probes,
                                 f"{name} no longer holds exactly {probes} allowlisted negative "
                                 "probes; drop the allowlist entry in the change that drops a probe")

    def test_legacy_refusal_probe_is_still_present(self):
        """The contract suite must keep refusing a legacy format; do not let it be dropped."""
        text = (ROOT / "tests" / "test_contract.py").read_text(encoding="utf-8")
        self.assertIn('"oaif/1.0.0"', text)


if __name__ == "__main__":
    unittest.main()
