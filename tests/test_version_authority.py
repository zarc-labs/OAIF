"""Single version authority gate for the OAIF candidate.

Three authorities are declared in ``oaif/__init__.py`` and this module is what keeps them apart.
``__version__`` is the **release** category: the candidate being packaged, frozen and announced.
``GRAMMAR_IDENTITY`` is the **normative grammar** category: the dialect carried by every
``oaif[.<kind>]/<identity>`` format token, by each schema ``$id`` major segment and by each
``profile_version`` the reference implementation emits. ``INTERFACE_GRAMMAR_IDENTITY`` is the
**compatibility grammar** category, opened by owner decision G-1 of 2026-12-23: the bare identity the
interface document grammar speaks now that the dialect record language is the sole claimant to the
normative one. A patch release moves the first and must not move the second or the third, so each
assertion below names the category its site owes rather than comparing everything to one constant. The
split is what makes a 4.0.1 release a re-pin of release records instead of a rewrite of 199
grammar-bearing files; a deliberate grammar change is still drift, because every grammar-category
assertion reads the grammar constant and a content token that disagrees with it is reported.

The root ``VERSION`` file is the authoring-side source of the release literal; the packaged literal is
generated from it by ``tools/version_sync.py`` and cannot be read at runtime, because a root file
rides in neither the sdist nor the wheel this repository's gates permit. The tool's own refusal to
rewrite a historical identifier is gated here, so "do not indiscriminately replace identifiers in
historical records" is enforced rather than trusted.

Values are read from the files at test time; no expected version literal is duplicated here, so the
gate reports drift instead of restating it. This is an internal consistency check only. A pass is not
a release approval, an independent review or a qualification result.
"""
import ast
import contextlib
import importlib.util
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

import oaif
from oaif import models, wire
from tools import native
from oaif.contract import ROOT, load

# The release category, read from the packaged authority rather than restated here. Only a site that
# describes the candidate itself owes this value: the gate record's candidate_version, the freeze
# record's file name, the packaged metadata.
AUTHORITY = oaif.__version__
# The release major is not read here on purpose: no grammar-category site owes it, and a name for it
# in this module is one more place a release checklist has to remember.
# The interface grammar category. Every identity token in the oaif namespace, every schema ``$id``
# major segment and every profile identity owes this value, and none of them owes AUTHORITY: that
# is the whole content of the split, and the assertions below are where it is enforced.
GRAMMAR = oaif.GRAMMAR_IDENTITY
GRAMMAR_MAJOR = oaif.GRAMMAR_MAJOR
# The compatibility grammar category, the third one owner decision G-1 of 2026-12-23 opened. It is a
# written historical figure, not a derived one, so it belongs in the same ratchet as the other two: a
# test that spells it in a compared string is a second place a grammar change has to remember.
INTERFACE = oaif.INTERFACE_GRAMMAR_IDENTITY
# The only published schemas permitted to carry the compatibility identity, and the pointer each one
# carries it at. Kept as a declared set rather than inferred from the tree, so a schema that reached
# for oaif/3.0.0 on its own is a finding instead of a new member of a census that bounds itself.
COMPATIBILITY_IDENTITY_SITES = {
    "interface.schema.json": (INTERFACE,),
}

# Authoring-side release authority, and the generator that carries it into the package. Both are read
# from disk so a gate failure names the file a release has to edit.
VERSION_FILE = ROOT / "VERSION"
SYNC_TOOL = ROOT / "tools" / "version_sync.py"

# Identity token: oaif, optionally .<kind>, then /<version>. Anchored on the surrounding
# quote so prose such as "format: oaif/4.0.0." cannot contribute a trailing delimiter.
# One identity site seen from the source rather than from the emitted bytes: the version
# segment is either written out or is an interpolation. The identity cascade turned every
# emitted form into the second shape, which a quoted-literal regex cannot see at all.
IDENTITY_SLOT = re.compile(r"(oaif(?:\.[a-z][a-z0-9-]*)?/)([0-9][0-9.]*|\{[^{}]+\})")
# The only names a derived grammar identity may read. Anything else lets a module bind the grammar
# to a value the package never declared -- and binding it to ``__version__`` is precisely the coupling
# this split removes: a grammar token that reads the release moves on a patch release.
# ``INTERFACE_GRAMMAR_IDENTITY`` is in the bare form only, and ``BARE_AUTHORITY_NAMES`` is what carries
# it: owner decision G-1 gave the compatibility identity to the *bare* token ``oaif/<identity>``, so an
# ``oaif.<kind>/<identity>`` qualified token composed from it would put a compatibility figure onto a
# satellite record the compatibility grammar does not own. The gate splits the two shapes accordingly.
AUTHORITY_NAMES = frozenset({"GRAMMAR_IDENTITY", "PROFILE_VERSION"})
BARE_AUTHORITY_NAMES = AUTHORITY_NAMES | {"INTERFACE_GRAMMAR_IDENTITY"}
# The release-category bindings, listed so a grammar site that reaches for one is a finding rather
# than an unclassified name. ``__version__`` may appear in a module, but not inside an identity token.
RELEASE_NAMES = frozenset({"__version__"})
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
# composed from the category it gates -- so the suite holds no second place a release must remember.
# The remainder below is a census of the quoted strings that still spell a full version figure, and the
# only permitted entries are deliberate negative probes: literals chosen to be WRONG, which must not be
# derived from either authority or they would stop refusing anything. The census covers both
# categories, so a probe is found whether it spells the release or the grammar.
VERSION_LITERAL = re.compile("|".join(re.escape(value)
                                      for value in sorted({AUTHORITY, GRAMMAR, INTERFACE},
                                                           key=len, reverse=True)))
VERSION_PROBES = {
    # Four malformed identities (a lookalike prefix, a hyphen, a wrong case, an empty kind) the
    # checker must refuse, so none of them may be composed from the identity it is refusing.
    "test_composition_semantics.py": 4,
    # Two contract versions picked to DISAGREE with the fixture's own declared version. They are
    # arbitrary tokens, not the candidate: the example contract they refuse says 1.0.0.
    "test_interop_records.py": 2,
    # The scratch tree in test_sync_refuses_historical_identifiers is built to HOLD a v3.0.0 and a
    # v1.0.0 so the generator's refusal to rewrite them can be observed. Deriving either from an
    # authority would make the fixture describe the candidate rather than history.
    "test_version_authority.py": 2,
    # The retired lane directory of owner decision G-2 is literally named collection-4.0.0, and
    # test_fbw_ignored_residue_is_named_not_passed_over builds that shape in a temporary tree so the
    # residue census can be shown naming it. Deriving the name from an authority would make the
    # fixture track a release bump instead of recording the lane that was retired, which is the same
    # reason test_sync_refuses_historical_identifiers above holds its own v3.0.0. (PRD-149, 2026-12-24.)
    "test_baseline.py": 3,
    # test_gate_fires_on_an_unremarked_mismatch is the negative control of the mission-title gate: it
    # holds the real recorded pair -- H1 "OAIF 2.0.0" against the file name oaif-3.0.0-... -- because
    # PRD-147 measured that exact mismatch on governance/missions/oaif-3.0.0-global-sdv-mission.md. The
    # pair is chosen to DISAGREE with each other and with the candidate, so neither half may be
    # composed from an authority; the control would then describe the candidate rather than the finding.
    # (PRD-147, 2026-12-24.)
    "test_record_locators.py": 3,
}


def docstring_nodes(tree):
    """id() of every string that opens a module, class or function body."""
    documented = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr) \
                and isinstance(body[0].value, ast.Constant) \
                and isinstance(body[0].value.value, str):
            documented.add(id(body[0].value))
    return documented


def version_literals(path):
    """Quoted strings in a test module that spell the full candidate version, docstrings excluded.

    Prose may name a release; a string constant that a checker compares against is a second
    authority, so only value positions are censused.
    """
    tree = ast.parse(path.read_text(encoding="utf-8"))
    documentation = docstring_nodes(tree)
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and id(node) not in documentation and VERSION_LITERAL.search(node.value):
            found.append(node.value)
    return found


def restatements():
    """file -> the quoted version spellings it holds, for every module under tests/."""
    return {path.name: tuple(version_literals(path)) for path in sorted(TESTS_DIR.glob("*.py"))}


# ``IDENTITY_SLOT`` carries one optional kind segment, so ``oaif.collection.summary/4.0.0`` is outside
# what it reads. Measured, not assumed: widening the shared pattern would move the census that gates
# the identities ``oaif/`` emits, and this file's ratchet is over ``tests/``, so the lane-wide form is
# kept local and the shipped-package gates keep the pattern they were written and pinned against.
NESTED_IDENTITY_SLOT = re.compile(r"(oaif(?:\.[a-z][a-z0-9-]*)*/)([0-9][0-9.]*|\{[^{}]+\})")

# A binding counts as a version authority read only if the expression names one of the package's own
# declared values, whether written bare, imported, or reached as an attribute of another module.
AUTHORITY_READ = re.compile(
    r"^(?:[A-Za-z_][A-Za-z0-9_]*\.)?(GRAMMAR_IDENTITY|GRAMMAR_MAJOR|PROFILE_VERSION"
    r"|INTERFACE_GRAMMAR_IDENTITY|__version__|AUTHORITY_VERSION)$")


def authority_bound_names(source):
    """Top-level names a module shows it reads from a declared version authority.

    ``from oaif import __version__ as CANDIDATE_VERSION`` and ``GRAMMAR = oaif.GRAMMAR_IDENTITY`` both
    qualify; a name bound to anything else -- a file read, a computed string, a lane's own constant --
    does not, which is the point: the census below accepts an identity composed from a name only when
    this function can say where that name's value comes from.
    """
    bound = set()
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign):
            if AUTHORITY_READ.match(ast.unparse(node.value)):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        bound.add(target.id)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                read = alias.name if isinstance(node, ast.ImportFrom) else alias.asname or alias.name
                if isinstance(node, ast.ImportFrom) and node.module:
                    read = f"{node.module}.{alias.name}"
                if AUTHORITY_READ.match(read) or AUTHORITY_READ.match(alias.asname or ""):
                    bound.add(alias.asname or alias.name)
    return bound


def composed_identities(source):
    """Module-level constants that write an ``oaif`` identity through an interpolated name.

    ``identity_expressions`` renders an f-string slot and a concatenation of constants, so a bare name
    on the right of a ``+`` disappears from it -- which is how ``"oaif.digest-index/" + X`` reaches a
    committed file ungated. This renders that shape, and it reads only top-level bindings: inside a
    test body an f-string over a loop variable is ordinary test data, while a module-level constant is
    where a second authority would live. The caller resolves each name against
    ``authority_bound_names``, so a constant naming a read the module cannot show is a finding.
    """
    found = []

    def render(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.JoinedStr):
            return "".join(value.value if isinstance(value, ast.Constant)
                           else "{" + ast.unparse(value.value) + "}" for value in node.values)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left, right = render(node.left), render(node.right)
            if left is None and isinstance(node.left, ast.Name):
                left = "{" + node.left.id + "}"
            if right is None and isinstance(node.right, ast.Name):
                right = "{" + node.right.id + "}"
            return left + right if left is not None and right is not None else None
        if isinstance(node, ast.Name):
            return "{" + node.id + "}"
        return None

    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        else:
            continue
        if node.value is None or not targets or not isinstance(targets[0], ast.Name):
            continue
        text = render(node.value)
        if text is None:
            continue
        for prefix, slot in NESTED_IDENTITY_SLOT.findall(text):
            if not slot.startswith("{"):
                continue
            expression = slot[1:-1]
            try:
                body = ast.parse(expression, mode="eval")
            except SyntaxError:
                found.append((targets[0].id, prefix + slot, []))
                continue
            names = sorted(n.id for n in ast.walk(body) if isinstance(n, ast.Name))
            found.append((targets[0].id, prefix + slot, names))
    return found



def identity_expressions(source):
    """Every oaif-namespace identity a module source writes, as (identity, slot, form, names).

    ``form`` is ``"literal"`` when the version segment is written into the source and
    ``"derived"`` when it comes from an interpolation or an added expression, in which case
    ``slot`` is the expression text and ``names`` the identifiers it reads. Rendering walks the
    syntax tree so an f-string, a concatenation and a plain constant are all three visible.
    Docstrings are skipped for the reason ``version_literals`` gives: prose may name a release,
    only a value a checker compares is a second authority.
    """
    tree = ast.parse(source)
    documented = docstring_nodes(tree)

    def render(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.JoinedStr):
            return "".join(
                value.value if isinstance(value, ast.Constant)
                else "{" + ast.unparse(value.value) + "}"
                for value in node.values
            )
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left, right = render(node.left), render(node.right)
            return left + right if left is not None and right is not None else None
        return None

    found, seen = [], set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and id(node) in documented:
            continue
        text = render(node)
        if text is None or text in seen:
            continue
        seen.add(text)
        for prefix, slot in IDENTITY_SLOT.findall(text):
            if not slot.startswith("{"):
                found.append((prefix + slot, slot, "literal", frozenset()))
                continue
            expression = slot[1:-1]
            try:
                body = ast.parse(expression, mode="eval")
            except SyntaxError:
                found.append((prefix + slot, expression, "derived", frozenset()))
                continue
            names = frozenset(n.id for n in ast.walk(body) if isinstance(n, ast.Name))
            found.append((prefix + slot, expression, "derived", names))
    return found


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


def sync_module():
    """The release-literal generator, loaded from its file so the gate exercises the real writer.

    ``tools/`` is authoring-side and ships in no distribution, so a test cannot import it by module
    name the way it imports ``oaif``. Loading it by path means the refusal below is measured against
    the code a release actually runs rather than against a copy of its logic.
    """
    spec = importlib.util.spec_from_file_location("oaif_version_sync", SYNC_TOOL)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def module_bindings(source):
    """``name -> literal value`` for every string assignment at the top level of a module source.

    Used to read what ``oaif/__init__.py`` declares without importing a second copy of it, which is
    how a simulated release bump is inspected: the rewritten source is parsed, not executed.
    """
    found = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    found[target.id] = node.value.value
    return found


def next_patch(version):
    """The patch successor of a dotted version, computed so no test spells a release literal."""
    major, minor, patch = (int(part) for part in version.split("."))
    return f"{major}.{minor}.{patch + 1}"


class VersionAuthority(unittest.TestCase):
    def test_authority_is_declared_exactly_once(self):
        """Release category: only oaif/__init__.py may bind __version__, so there is one authority.

        The grammar category has its own single-declaration gate below, so this census stays about the
        release literal the packaging reads and does not silently absorb the second constant.
        """
        declarers = [
            path.relative_to(ROOT).as_posix()
            for path in sorted((ROOT / "oaif").glob("*.py"))
            if re.search(r"(?m)^__version__\s*=", path.read_text(encoding="utf-8"))
        ]
        self.assertEqual(declarers, ["oaif/__init__.py"])
        self.assertRegex(AUTHORITY, r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")

    def test_release_gate_record_matches_authority(self):
        """Gate record: ``candidate_version`` owes the release, ``format`` owes the grammar.

        These two lines used to read one constant. A candidate is a release, so ``candidate_version``
        tracks ``__version__``; ``oaif.release-gates/<major>`` is an identity token in the OAIF
        namespace, so it tracks the grammar major and survives a patch release unchanged.
        """
        gates = load(ROOT / "governance" / "release-gates.json")
        self.assertEqual(gates["candidate_version"], AUTHORITY)
        # The gate record uses the bare major identity form, as schemas/profiles.json does.
        self.assertEqual(gates["format"], "oaif.release-gates/" + GRAMMAR_MAJOR)

    def test_schema_id_major_segment_matches_authority(self):
        """Schema ``$id`` major segment: grammar category, read as the grammar's bare major."""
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
                self.assertEqual(declared_major, GRAMMAR_MAJOR, schema_id)
                self.assertEqual(segments[-1], path.name)

    def test_every_format_constant_matches_authority(self):
        """Grammar category: each declared format const carries the grammar identity, or its bare major.

        A ``format`` value is what the checker accepts or refuses an artifact on, so it moves when the
        grammar moves and not when a release is announced.

        Owner decision G-1 of 2026-12-23 added one permitted exception and closed it the same day:
        ``interface.schema.json`` is a compatibility grammar, so its const carries
        ``INTERFACE_GRAMMAR_IDENTITY`` rather than the normative figure. The exception is a declared
        path-to-value pair in ``COMPATIBILITY_IDENTITY_SITES``, never a widened comparison, so a second
        schema reaching for the compatibility token fails the same gate and the compatibility schema
        reaching for any other value fails it too.
        """
        checked = 0
        for path in sorted(SCHEMA_DIR.glob("*.json")):
            with self.subTest(schema=path.name):
                permitted = (GRAMMAR, GRAMMAR_MAJOR) + COMPATIBILITY_IDENTITY_SITES.get(path.name, ())
                document = load(path)
                constants = format_constants(document)
                if constants:
                    checked += len(constants)
                for value in constants:
                    version = value.rsplit("/", 1)[1]
                    self.assertIn(version, permitted, value)
                    if path.name not in COMPATIBILITY_IDENTITY_SITES:
                        self.assertNotEqual(version, INTERFACE,
                                            f"{path.name} carries the compatibility identity, which "
                                            "owner decision G-1 confined to the interface grammar")
                for value in identity_strings(document):
                    self.assertIn(value.rsplit("/", 1)[1], permitted, value)
        self.assertGreater(checked, 0, "no format constant found to gate")
        # The exception is proven live: the compatibility schema really does carry the figure the
        # normative ones may not, so the branch above is a distinction the tree exercises rather than
        # an allowance written for a case that never arrives.
        compat = format_constants(load(SCHEMA_DIR / "interface.schema.json"))
        self.assertIn(INTERFACE, [value.rsplit("/", 1)[1] for value in compat])
        others = [name for name in COMPATIBILITY_IDENTITY_SITES if name != "interface.schema.json"]
        self.assertEqual(others, [], "a second compatibility site arrived without a recorded decision")

    def test_schema_profile_version_constraints_match_authority(self):
        """Profile category: a schema that pins profile_version pins it to the grammar, never a legacy value."""
        checked = 0
        for path in sorted(SCHEMA_DIR.glob("*.json")):
            with self.subTest(schema=path.name):
                for value in profile_version_constraints(load(path)):
                    self.assertEqual(value, GRAMMAR, path.name)
                    checked += 1
        self.assertGreater(checked, 0, "no profile_version constraint found to gate")

    def test_emitted_profile_version_is_the_authority(self):
        """Profile category: every reference plan for every profile kind emits the grammar identity.

        The profile a slice conforms to is a property of the grammar it speaks, so a patch release that
        changes no grammar must change no emitted ``profile_version``.
        """
        contract = load(CONTRACT_EXAMPLE)
        emitted = 0
        for profile in wire.PROFILES:
            member = "observed" if wire.PROFILES[profile][0] == "event" else "count"
            with self.subTest(kind="WIRE", profile=profile):
                plan = wire.plan(contract, member, profile)
                self.assertEqual(plan["profile_version"], GRAMMAR)
                self.assertEqual(plan["format"], "oaif.wire-plan/" + GRAMMAR)
                emitted += 1
        for profile, (kind, _) in models.PROFILES.items():
            member = "count" if kind == "property" else "observed"
            with self.subTest(kind="MODEL", profile=profile):
                plan = models.plan(contract, member, profile)
                self.assertEqual(plan["profile_version"], GRAMMAR)
                self.assertEqual(plan["format"], "oaif.model-plan/" + GRAMMAR)
                emitted += 1
        for profile in native.PROFILES:
            with self.subTest(kind="NATIVE", profile=profile):
                plan = native.plan(contract, "count", profile)
                self.assertEqual(plan["profile_version"], GRAMMAR)
                self.assertEqual(plan["format"], "oaif.native-plan/" + GRAMMAR)
                emitted += 1
        self.assertEqual(emitted, len(wire.PROFILES) + len(models.PROFILES) + len(native.PROFILES))
        self.assertGreater(emitted, 0)

    def test_slice_module_constants_are_derived_not_redeclared(self):
        """Profile category: the plan modules bind the profile identity from the grammar, not a literal.

        The binding in ``oaif/wire.py`` is the seam the whole split hangs on. Deriving
        ``PROFILE_VERSION`` from ``GRAMMAR_IDENTITY`` is what makes an emitted identity survive a
        release bump; deriving it from ``__version__`` there would re-couple the categories and put
        every grammar-bearing file back on the release checklist.
        """
        self.assertEqual(wire.PROFILE_VERSION, GRAMMAR)
        self.assertEqual(models.PROFILE_VERSION, GRAMMAR)
        self.assertEqual(native.PROFILE_VERSION, GRAMMAR)
        # models and native import the binding; only wire.py may derive it from the package above.
        self.assertRegex(
            (ROOT / "oaif" / "wire.py").read_text(encoding="utf-8"),
            r"(?m)^from \. import GRAMMAR_IDENTITY as PROFILE_VERSION$",
        )
        # Since owner decision G-3 landed the native lane outside the package, the pair is spelled as
        # paths rather than as names under one root: oaif/native.py is not in this tree and a loop that
        # composed it would raise FileNotFoundError rather than report a missing identity site.
        for rel in ("oaif/models.py", "tools/native.py"):
            source = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("PROFILE_VERSION", source)
            # The hazard this guards is a plan module hard-coding the identity it is meant to
            # derive, so the check reads identity sites rather than quoted substrings. A bare
            # substring test also fired on oaif/models.py's AsyncAPI document version, which is
            # an external standard number that merely happens to read like the candidate; that
            # value now has its own name, ASYNCAPI_SPEC_VERSION, and is refused here if it is
            # ever bound to a version authority, because an external revision must not move on
            # either a release bump or a grammar change.
            expressions = identity_expressions(source)
            self.assertTrue(expressions, f"{rel} writes no oaif identity to gate")
            for value, _slot, form, _names in expressions:
                self.assertEqual(form, "derived", f"{rel} hard-codes the identity {value}")
        self.assertNotIn('"asyncapi":"', (ROOT / "oaif" / "models.py").read_text(encoding="utf-8"))
        self.assertIn(models.ASYNCAPI_SPEC_VERSION, models.PROFILES["asyncapi_event_u32"][1])

    def test_emitted_format_literals_in_code_match_authority(self):
        """Grammar category: every identity the checker writes carries the grammar identity.

        Rewritten 2026-12-20, not relaxed. The previous form scanned the source text for a
        quoted ``oaif.<kind>/<digits>`` token, and the identity cascade replaced every such
        token with an f-string, so the scan returned nothing and the only surviving assertion
        was the positive control below. A probe that cannot see the shape the implementation
        now emits is not a gate.

        Re-categorised with the version split: a derived slot may read only a name the package declares
        as the grammar identity, so an identity that follows a release is reported as coupling instead
        of passing because the two figures happen to be equal on the day the split lands.
        """
        found = 0
        for path in sorted((ROOT / "oaif").glob("*.py")):
            expressions = identity_expressions(path.read_text(encoding="utf-8"))
            for value, slot, form, names in expressions:
                with self.subTest(identity=value, module=path.name, form=form):
                    if form == "literal":
                        self.assertIn(slot, (GRAMMAR, GRAMMAR_MAJOR), value)
                    else:
                        self.assertTrue(names, f"{value} interpolates no readable expression")
                        coupled = names & RELEASE_NAMES
                        self.assertFalse(
                            coupled,
                            f"{value} is composed from {sorted(coupled)}, which is the release "
                            "category; an identity token reads the grammar identity",
                        )
                        self.assertFalse(
                            coupled,
                            f"{value} is composed from {sorted(coupled)}, which is the release "
                            "category; an identity token reads the grammar identity",
                        )
                        # Owner decision G-1: the compatibility identity is claimed by the bare token
                        # only. A qualified oaif.<kind>/ identity names a satellite record of the
                        # normative grammar, so composing one from the compatibility figure would put
                        # a historical label on a live surface.
                        permitted = (BARE_AUTHORITY_NAMES if value.startswith("oaif/{")
                                     else AUTHORITY_NAMES)
                        self.assertFalse(
                            names - permitted,
                            f"{value} is derived from {sorted(names - permitted)}, which the package "
                            "does not declare as the "
                            + ("grammar identity a bare token may read"
                               if value.startswith("oaif/{")
                               else "normative grammar identity a qualified token may read"),
                        )
                    found += 1
        self.assertGreater(found, 0, "no emitted format identity found to gate")

    def test_derived_identity_sites_are_not_zero(self):
        """Positive control for the rewritten gate: the derived form is really what ships.

        Without this, a future edit back to literals would leave
        test_emitted_format_literals_in_code_match_authority counting only literals and the
        derived branch would go unexercised, which is the failure mode that hid this gap.

        Read over both boundary roots since owner decision G-3 moved the native lane out of the
        package on 2026-12-23: ``native.py`` is in the carrier list below precisely so this census
        cannot go green by losing the destination, the same reason ``BOUNDARY_ROOTS`` exists in
        ``tests/test_release_gates.py:111``. The list is keyed on file names, so the guard is that no
        name is shared between the roots -- asserted before the dict is built.
        """
        sources = [path for root in (ROOT / "oaif", ROOT / "tools") for path in sorted(root.glob("*.py"))]
        names = [path.name for path in sources]
        self.assertEqual(len(names), len(set(names)),
                         "a module name exists under both boundary roots, so a carrier list keyed on "
                         "file names can no longer say which one it cleared")
        derived = {
            path.name: [e for e in identity_expressions(path.read_text(encoding="utf-8"))
                        if e[2] == "derived"]
            for path in sources
        }
        carriers = sorted(name for name, rows in derived.items() if rows)
        self.assertTrue(carriers, "no module in either boundary root derives an identity from the grammar authority")
        for name in ("wire.py", "models.py", "native.py", "artifacts.py", "payload.py",
                     "baseline.py", "digest_index.py", "qualification.py", "register.py"):
            self.assertIn(name, carriers, f"{name} no longer derives its emitted identity")
        self.assertTrue(any((ROOT / "tools" / n).is_file() for n in carriers),
                        "the destination root carries no identity site at all, which means the census "
                        "above walked only the package again")

    def test_checked_in_artifacts_carry_the_authority(self):
        """Grammar category: catalog rows and stored plan artifacts must not lag the implementation."""
        catalog = load(ROOT / "bindings" / "catalog.json")
        self.assertEqual(catalog["format"], "oaif.binding-catalog/" + GRAMMAR)
        executable = [e for e in catalog["entries"] if e["state"] == "EXECUTABLE_SLICE"]
        self.assertEqual(len(executable), len(wire.PROFILES) + len(models.PROFILES) + len(native.PROFILES))
        for entry in executable:
            with self.subTest(entry=entry["id"]):
                self.assertEqual(entry["profile_version"], GRAMMAR)
        for entry in catalog["entries"]:
            if entry["state"] != "EXECUTABLE_SLICE":
                self.assertIsNone(entry["profile_version"])
        plans = sorted((ROOT / "examples").rglob("*.plan.json"))
        self.assertTrue(plans)
        for path in plans:
            with self.subTest(artifact=path.relative_to(ROOT).as_posix()):
                plan = load(path)
                self.assertEqual(plan["profile_version"], GRAMMAR)
                self.assertEqual(plan["format"].rsplit("/", 1)[1], GRAMMAR)

    def test_no_emitted_artifact_carries_legacy_identity(self):
        """No OAIF-namespace identity in the candidate's own surface is a 1.x one."""
        self.assertNotEqual(GRAMMAR_MAJOR, "1")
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

        Extended 2026-12-23, the day owner decision F-6 folded the collection's five unittest suites
        into ``tests/`` and this gate named them. The allowlist is not what answered: ``VERSION_PROBES``
        still holds exactly the two modules it held before the fold, and the restatements were removed
        instead of accepted, by composing every lane identity from ``oaif.GRAMMAR_IDENTITY`` in
        ``tests/collection_lane.py``. The composed-identity limb below is what keeps that answer from
        being an escape hatch.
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

        # The other half of the ratchet, added the same day owner decision F-6 folded five
        # collection-scope suites in. ``version_literals`` reads quoted strings and nothing else, so an
        # identity assembled from a name passes it -- and the fold's fix for the failures above was
        # exactly such an identity, in ``tests/collection_lane.py``. A gate that cannot see the shape a
        # change now emits is not a gate, which is the reason ``test_emitted_format_literals_in_code_match_authority``
        # was rewritten rather than relaxed. So each module-level identity in ``tests/`` must interpolate
        # a name this file can show reads a declared authority; a name bound to a lane's own constant is
        # a second authority with better camouflage.
        composed = {}
        for path in sorted(TESTS_DIR.glob("*.py")):
            source = path.read_text(encoding="utf-8")
            bound = authority_bound_names(source)
            unbound = [(const, identity, names) for const, identity, names
                       in composed_identities(source) if [n for n in names if n not in bound]]
            if unbound:
                composed[path.name] = unbound
        self.assertEqual(composed, {}, "test modules compose an identity from a name the module does "
                                       "not bind to a version authority: "
                                       + "; ".join(f"{n}: {rows}" for n, rows in sorted(composed.items())))
        # Controls: the census above is proven to see both shapes it claims to refuse, so an inert walk
        # cannot be reported as a clean suite.
        camouflaged = 'OTHER = "lane-default"\nTOKEN = f"oaif.collection.summary/{OTHER}"\n'
        self.assertEqual(authority_bound_names(camouflaged), set(),
                         "the authority reader accepts a binding that names no package authority")
        self.assertEqual([(c, i, n) for c, i, n in composed_identities(camouflaged)
                          if [x for x in n if x not in authority_bound_names(camouflaged)]],
                         [("TOKEN", "oaif.collection.summary/{OTHER}", ["OTHER"])],
                         "a composed identity from an unauthenticated name escapes the census")
        concatenated = ('from oaif import __version__ as CANDIDATE_VERSION\n'
                        'DIGEST = "oaif.digest-index/" + CANDIDATE_VERSION\n')
        self.assertEqual([(c, i, n) for c, i, n in composed_identities(concatenated)
                          if [x for x in n if x not in authority_bound_names(concatenated)]], [],
                         "the concatenation form is invisible, so a constant written that way is "
                         "ungated rather than clean")
        self.assertEqual(composed_identities('X = f"oaif.collection/{AUTHORITY}"\n'),
                         [("X", "oaif.collection/{AUTHORITY}", ["AUTHORITY"])],
                         "a name no module binds is reported, not skipped")

    def test_root_scripts_read_the_release_authority(self):
        """A tracked script at the repository root owes the same single authority as the package.

        Every census above reads ``oaif/``, ``tools/`` or ``tests/``, so the one tracked file at the
        root sat outside all three while docs/versioning.md promises that "the version-authority suite
        counts the declaration sites and refuses a second one". The audit row this closes pointed at
        that script's ``VERSION = "1.0.0"`` as a second release literal; measured here, it is not one:
        ``VERSION_LITERAL`` spells the release, the normative grammar and the compatibility figures,
        and the root script holds none of them in a value position. The constant stamps the extension
        version of a generated record -- the category ``oaif/extensions.py`` validates a record's
        ``version`` under -- while the same record's specification pin stamps ``RELEASE_VERSION``.

        So what is refused here is the shape that genuinely rots on a bump: a root script that carries
        a release figure it did not read from the package, that re-declares an authority name of its
        own, or that binds no authority at all and so keeps a stale figure silently.
        """
        from oaif.baseline import tracked_paths
        tracked = set(tracked_paths())
        scripts = [path for path in sorted(ROOT.glob("*.py")) if path.name in tracked]
        # Positive controls, both halves: an empty census and an inert literal reader both report a
        # clean root, so the absence below is only evidence once each has been shown to fire.
        self.assertTrue(scripts, "no tracked script sits at the repository root, so this census reads "
                                 "nothing; retire it in the same change that moves or removes the file")
        control = 'VERSION = "%s"\n' % AUTHORITY
        self.assertEqual(len([node for node in ast.walk(ast.parse(control))
                              if isinstance(node, ast.Constant) and isinstance(node.value, str)
                              and VERSION_LITERAL.search(node.value)]), 1,
                         "the release-literal reader finds no spelling, so the census below is vacuous")
        self.assertEqual(authority_bound_names(control), set(),
                         "a typed release figure would be accepted as a binding to the authority")
        for path in scripts:
            source = path.read_text(encoding="utf-8")
            with self.subTest(script=path.name):
                spelled = version_literals(path)
                self.assertEqual(spelled, [],
                                 f"{path.name} restates a release, grammar or compatibility figure in a "
                                 "value position instead of reading it from oaif/__init__.py: "
                                 f"{sorted(set(spelled))}")
                redeclared = set(module_bindings(source)) & {"__version__", "GRAMMAR_IDENTITY",
                                                             "GRAMMAR_MAJOR",
                                                             "INTERFACE_GRAMMAR_IDENTITY"}
                self.assertEqual(redeclared, set(),
                                 f"{path.name} declares a second copy of a package authority name: "
                                 f"{sorted(redeclared)}")
                self.assertTrue(authority_bound_names(source),
                                f"{path.name} binds no name from a declared version authority, so a "
                                "bump leaves whatever figures it writes silently behind it")

    def test_legacy_refusal_probe_is_still_present(self):
        """The contract suite must keep refusing a legacy format; do not let it be dropped."""
        text = (ROOT / "tests" / "test_contract.py").read_text(encoding="utf-8")
        self.assertIn('"oaif/1.0.0"', text)

    def test_version_file_is_the_release_authority(self):
        """Release category: the root VERSION file and the packaged literal agree, or the release stops.

        ``VERSION`` is the authoring-side source the release category is written from and
        ``oaif/__init__.py`` is the packaged authority the build reads, because a root file cannot ride
        in a distribution this repository's gates permit. Two written values therefore exist for one
        category, and this is the gate that keeps them from diverging: the tool's own agreement check
        is run against the real tree, read-only.
        """
        self.assertTrue(VERSION_FILE.is_file(),
                        f"{VERSION_FILE} is absent; the release category has no authoring-side source")
        lines = [line for line in VERSION_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(lines), 1, f"VERSION must carry one version line, found {len(lines)}")
        declared = lines[0].strip()
        self.assertRegex(declared, r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
        self.assertEqual(declared, AUTHORITY,
                         f"VERSION declares {declared!r} while the packaged authority binds "
                         f"{AUTHORITY!r}; run python tools/version_sync.py")
        tool = sync_module()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(tool.main(["--root", str(ROOT), "--check"]), 0,
                             "the generator reports drift that the agreement assertion above did not")

    def test_version_sync_refuses_to_reuse_prior_candidate_gate_evidence(self):
        tool = sync_module()
        bumped = next_patch(AUTHORITY)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "oaif").mkdir()
            (root / "governance").mkdir()
            (root / "VERSION").write_text(bumped + "\n", encoding="utf-8")
            package = root / "oaif" / "__init__.py"
            package.write_text(f'__version__ = "{bumped}"\n', encoding="utf-8")
            gate = root / "governance" / "release-gates.json"
            original = json.dumps({"candidate_version": AUTHORITY, "gates": {"release_authorization": "GRANTED"}})
            gate.write_text(original, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(tool.main(["--root", str(root), "--check"]), 1)
            self.assertEqual(gate.read_text(encoding="utf-8"), original)
            self.assertIn(bumped, package.read_text(encoding="utf-8"))

    def test_a_release_bump_keeps_grammar_identity(self):
        """A patch release moves the release literal and nothing else, which is the whole point of the split.

        The bump is simulated, not performed: the generator's rewrite of ``oaif/__init__.py`` is applied
        in memory and the result is parsed. What has to hold is that the successor figure reaches
        ``__version__`` alone, that the grammar constant and its derived major survive character for
        character, and that the two categories are therefore distinguishable in the rewritten module --
        a release the grammar did not make.
        """
        tool = sync_module()
        source = (ROOT / "oaif" / "__init__.py").read_text(encoding="utf-8")
        bumped = next_patch(AUTHORITY)
        self.assertNotEqual(bumped, GRAMMAR,
                            "the simulated bump equals the grammar identity, so this control cannot "
                            "tell the two categories apart")
        rewritten = tool.rewrite_package_literal(source, bumped)
        before, after = module_bindings(source), module_bindings(rewritten)
        self.assertEqual(after["__version__"], bumped)
        self.assertEqual({name: value for name, value in after.items() if name != "__version__"},
                         {name: value for name, value in before.items() if name != "__version__"},
                         "a release bump moved a declaration other than the release literal")
        # One line differs, and it is the release binding: a rewrite that swept the file would have
        # taken the grammar declaration with it, which is the failure the tool exists to prevent.
        differing = [(old, new) for old, new in zip(source.splitlines(), rewritten.splitlines())
                     if old != new]
        self.assertEqual(len(differing), 1, f"a release bump rewrote {len(differing)} lines")
        self.assertTrue(differing[0][0].startswith("__version__ ="),
                        f"a release bump rewrote {differing[0][0]!r}, not the release binding")
        rest = "\n".join(line for line in rewritten.splitlines()
                         if not line.startswith("__version__ ="))
        self.assertNotIn(bumped, rest, "the successor release figure landed outside the binding")

    def test_sync_refuses_historical_identifiers(self):
        """The generator is proven to write one line, on a tree whose other sites spell the old release.

        Requirement 7 of the owner's directive forbids indiscriminately replacing identifiers in
        historical records, and the grammar category must not move with a release either. Asserting that
        would be prose without a run, so a scratch tree is built -- an authority file at the outgoing
        figure, a grammar token, a ``research/`` derivation note, a dated ``governance/`` record naming
        the freeze file, and prose in ``docs/`` -- the generator is run over it, and every byte outside
        the release binding must come back unchanged. The printed report is gated too: a site is only
        safe if the tool says why it kept it.
        """
        tool = sync_module()
        outgoing = GRAMMAR
        bumped = next_patch(AUTHORITY)
        fixtures = {
            "oaif/__init__.py": ('"""Scratch authority."""\n'
                                 f'__version__ = "{outgoing}"\n'
                                 f'GRAMMAR_IDENTITY = "{outgoing}"\n'),
            "oaif/grammar.py": f'FORMAT = "oaif.value/{outgoing}"\n',
            "research/derivation.md": f"The {outgoing} campaign also cites v3.0.0 and oaif/{outgoing}.\n",
            "governance/freeze-note.md": f"Frozen by baseline-{outgoing}.json, first tagged v1.0.0.\n",
            "docs/versioning.md": f"Release {outgoing} is described in this document.\n",
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for rel, text in fixtures.items():
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
            (root / "VERSION").write_text(bumped + "\n", encoding="utf-8")
            before = {rel: (root / rel).read_bytes() for rel in fixtures}
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                self.assertEqual(tool.main(["--root", str(root)]), 0)
            report = buffer.getvalue()
            self.assertEqual((root / "VERSION").read_text(encoding="utf-8"), bumped + "\n",
                             "the authoring-side release authority was rewritten by its own generator")
            authority = module_bindings((root / "oaif" / "__init__.py").read_text(encoding="utf-8"))
            self.assertEqual(authority["__version__"], bumped)
            self.assertEqual(authority["GRAMMAR_IDENTITY"], outgoing,
                             "a release bump moved the interface grammar identity")
            for rel in ("oaif/grammar.py", "research/derivation.md", "governance/freeze-note.md",
                        "docs/versioning.md"):
                self.assertEqual((root / rel).read_bytes(), before[rel],
                                 f"the generator rewrote {rel}, which is not an authority site")
            self.assertIn("v3.0.0", (root / "research" / "derivation.md").read_text(encoding="utf-8"))
            self.assertIn("v1.0.0", (root / "governance" / "freeze-note.md").read_text(encoding="utf-8"))
            self.assertIn(f"baseline-{outgoing}.json",
                          (root / "governance" / "freeze-note.md").read_text(encoding="utf-8"))
            self.assertIn(f'FORMAT = "oaif.value/{outgoing}"',
                          (root / "oaif" / "grammar.py").read_text(encoding="utf-8"))
            changed = [line for line in report.splitlines() if line.startswith("changed ")]
            self.assertEqual([line for line in changed if "oaif/__init__.py" in line], changed,
                             f"the generator reported rewriting {changed}, not the one authority site")
            kept = [line for line in report.splitlines() if line.startswith("kept ")]
            for rel in ("research/derivation.md", "governance/freeze-note.md", "docs/versioning.md",
                        "oaif/grammar.py"):
                named = [line for line in kept if rel in line]
                self.assertTrue(named, f"the generator wrote nothing to {rel} but never reported it")
            self.assertIn("oaif.GRAMMAR_IDENTITY", report)
            self.assertIn("dated records of a past decision", report)
            self.assertIn("derivation input", report)
            self.assertIn("prose names a release", report)

    def test_grammar_identity_declared_once(self):
        """Grammar category: one module declares the identity, and no profile binding reads the release.

        The release category has the same census in test_authority_is_declared_exactly_once. Two
        declarations of one category is what makes a bump need widespread editing again, so the count is
        gated rather than recommended.
        """
        declarers = [
            path.relative_to(ROOT).as_posix()
            for path in sorted((ROOT / "oaif").glob("*.py"))
            if re.search(r"(?m)^GRAMMAR_IDENTITY\s*=", path.read_text(encoding="utf-8"))
        ]
        self.assertEqual(declarers, ["oaif/__init__.py"])
        declared = module_bindings((ROOT / "oaif" / "__init__.py").read_text(encoding="utf-8"))
        self.assertEqual(declared["GRAMMAR_IDENTITY"], GRAMMAR)
        self.assertRegex(GRAMMAR, r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
        self.assertEqual(GRAMMAR_MAJOR, GRAMMAR.split(".")[0])
        # Every module that binds the profile name must bind it from the grammar, so a release bump
        # cannot move an emitted profile_version by construction rather than by convention.
        binders = {}
        for path in sorted((ROOT / "oaif").glob("*.py")):
            sources = re.findall(r"(?m)^from \. import (\w+) as PROFILE_VERSION$",
                                 path.read_text(encoding="utf-8"))
            if sources:
                binders[path.name] = sorted(set(sources))
        self.assertEqual(binders, {"profile_registry.py": ["GRAMMAR_IDENTITY"],
                                   "register.py": ["GRAMMAR_IDENTITY"],
                                   "wire.py": ["GRAMMAR_IDENTITY"]},
                         "the profile identity is bound from something other than the grammar identity")

    def test_compatibility_identity_declared_once(self):
        """Compatibility category: one module declares the historical identity and it moves with neither.

        G-1's whole point is that two grammars now have two identities. A second declaration site, or a
        derivation from either live authority, would put the compatibility token back under the release
        or grammar checklist -- which is the coupling the split exists to remove. Both refusals are
        proved against a written near-miss first, so an inert reader cannot be reported as a clean
        census.
        """
        declarers = [
            path.relative_to(ROOT).as_posix()
            for path in sorted((ROOT / "oaif").glob("*.py"))
            if re.search(r"(?m)^INTERFACE_GRAMMAR_IDENTITY\s*=", path.read_text(encoding="utf-8"))
        ]
        self.assertEqual(declarers, ["oaif/__init__.py"])
        declared = module_bindings((ROOT / "oaif" / "__init__.py").read_text(encoding="utf-8"))
        self.assertEqual(declared["INTERFACE_GRAMMAR_IDENTITY"], INTERFACE)
        self.assertRegex(INTERFACE, r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
        self.assertNotEqual(INTERFACE, GRAMMAR,
                            "the compatibility identity equals the normative one, so G-1 did not land")
        # The binding is written, not derived: a name on the right of the equals sign would move with
        # the authority it reads, and this figure is a historical label on already-published bytes.
        binding = [node for node in ast.parse((ROOT / "oaif" / "__init__.py").read_text(encoding="utf-8")).body
                   if isinstance(node, ast.Assign)
                   and any(getattr(t, "id", None) == "INTERFACE_GRAMMAR_IDENTITY" for t in node.targets)]
        self.assertEqual(len(binding), 1)
        self.assertIsInstance(binding[0].value, ast.Constant,
                              "the compatibility identity is derived from a name, so a grammar or "
                              "release bump moves it; G-1 fixed it as a historical figure")
        # Controls: the reader sees a second declaration, and it sees a derivation.
        second = 'GRAMMAR_IDENTITY = "9.9.9"\nINTERFACE_GRAMMAR_IDENTITY = "9.9.8"\n'
        self.assertEqual(len(re.findall(r"(?m)^INTERFACE_GRAMMAR_IDENTITY\s*=", second)), 1,
                         "the declaration reader is inert, so the census above is vacuous")
        derived = 'INTERFACE_GRAMMAR_IDENTITY = GRAMMAR_IDENTITY.split(".")[0] + ".0.0"\n'
        node = ast.parse(derived).body[0]
        self.assertNotIsInstance(node.value, ast.Constant,
                                "the derivation test cannot tell a written literal from a computed one")

    def test_qualified_tokens_never_read_the_compatibility_identity(self):
        """G-1 confined the compatibility figure to the bare ``oaif/`` token, and the census can see it.

        ``test_emitted_format_literals_in_code_match_authority`` applies the same rule to the shipped
        modules. This proves the rule can fail, because a permitted-name set that admits everything and a
        set that admits the right things are indistinguishable without a planted violation.
        """
        qualified = 'FORMAT = f"oaif.sdk/{INTERFACE_GRAMMAR_IDENTITY}"\n'
        bare = 'FORMAT = f"oaif/{INTERFACE_GRAMMAR_IDENTITY}"\n'
        for source, label, expect_clean in ((qualified, "qualified", False), (bare, "bare", True)):
            rows = identity_expressions(source)
            self.assertEqual(len(rows), 1, f"the identity reader saw nothing in the {label} control")
            value, _slot, form, names = rows[0]
            self.assertEqual(form, "derived", f"the {label} control did not read as a derived identity")
            permitted = BARE_AUTHORITY_NAMES if value.startswith("oaif/{") else AUTHORITY_NAMES
            self.assertEqual(bool(names - permitted), not expect_clean,
                             f"a {label} identity composed from the compatibility figure is not "
                             "classified the way the gate classifies it")

    def test_grammar_drift_control_is_live(self):
        """Positive control for the split: a deliberate grammar change is still seen as drift.

        Making a release bump cheap creates one risk -- a grammar change nobody notices. The assertions
        above read the identity from ``oaif.GRAMMAR_IDENTITY`` rather than restating it, so a token that
        disagrees must be reportable. This proves the reader and the comparison are live by handing the
        reader a document at the grammar's patch successor and showing it disagrees with the tree, then
        showing the tree really carries the declared figure.
        """
        moved = next_patch(GRAMMAR)
        self.assertNotEqual(moved, GRAMMAR)
        document = {"format": "oaif.value/" + moved, "profile_version": moved}
        found = identity_strings(document)
        self.assertEqual(found, ["oaif.value/" + moved],
                         "the identity reader does not see the token the grammar gate compares")
        self.assertEqual(profile_version_constraints({"properties": {"profile_version":
                                                                    {"const": moved}}}), [moved])
        self.assertEqual([value for value in found if value.rsplit("/", 1)[1] == GRAMMAR], [],
                         "a perturbed identity was accepted as the declared one, so the gate is vacuous")
        live = {value.rsplit("/", 1)[1]
                for path in sorted(SCHEMA_DIR.glob("*.json"))
                for value in format_constants(load(path))}
        self.assertIn(GRAMMAR, live, "the schemas no longer carry the declared grammar identity, so the "
                                     "control above is comparing against an empty census")
        self.assertNotIn(moved, live, "a grammar figure nobody declared is already in the schemas")


if __name__ == "__main__":
    unittest.main()
