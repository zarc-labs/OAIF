"""Evidence classes: what the suite proves by reading, and what it proves by running.

``governance/verification.md`` reports one census -- a count of test methods. A method census
cannot say whether a row of evidence is "the document says X" or "the code does X", and the two
fail differently: a static guard goes red when the text moves, a behavioural guard goes red when
the checker misbehaves. Reporting only the total merges them, so the record cannot be read for
either question.

This module derives the split rather than restating it, by reading each ``tests/test_*.py`` as a
syntax tree and classifying every defined test method into exactly one class:

* **behavioural** -- the method's body, transitively through helpers it calls, executes the
  repository: it references a name bound to an ``oaif`` import, imports ``oaif`` inside the body,
  or starts a subprocess. The claim it makes is about what the code does.
* **static** -- otherwise. The evidence is repository text, a syntax tree, a schema document or a
  git object. Static guards are legitimate change-detectors -- a rename, a missing entry point or
  an unpinned file is a real defect -- but they are not evidence that a checker works.

The classification is deliberately about the *transitive* body. A method that calls a module-level
helper which calls the checker is behavioural, and a method whose only assertion is a
``raise AssertionError`` inside a shared refusal helper is assertion-bearing. Counting either as
missing would report a suite weaker than the one that exists.

Nothing here is a verdict on any obligation. A green run says the evidence classes are counted
and separated; it does not say the obligations are satisfied.
"""
import ast
import re
import unittest
from pathlib import Path

# Both spellings are tried: discovery puts tests/ on the path, `python -m unittest tests.<mod>`
# puts only the repository root there. The classifier fixtures live outside this module because
# the traceability census reads tests/test_*.py as raw text and reads a `def test_` inside a
# string literal as a definition the loader can never collect.
try:
    from evidence_class_samples import (BEHAVIOURAL_SAMPLE, BOUNDED_PROBE_SAMPLE, DELEGATED_SAMPLE,
                                        EMPTY_SAMPLE, REFUSAL_SAMPLE, STATIC_SAMPLE)
except ImportError:
    from tests.evidence_class_samples import (BEHAVIOURAL_SAMPLE, BOUNDED_PROBE_SAMPLE,
                                              DELEGATED_SAMPLE, EMPTY_SAMPLE, REFUSAL_SAMPLE,
                                              STATIC_SAMPLE)

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
PACKAGE = ROOT / "oaif"
# The public surface this module polices spans two roots as of owner decision G-3 on 2026-12-23. The
# shipped package is one of them; the quarantined native lane under tools/ is the other. Widening the
# census rather than shrinking the table is the point: the lane left ``oaif/`` but none of its
# untested-public-function records left with it, and a census that followed only the wheel would have
# converted 2 stale keys into a silent claim that the helpers were named by a test. The same two-root
# shape is pinned as ``BOUNDARY_ROOTS`` in ``tests/test_release_gates.py:111``.
SURFACE_ROOTS = (PACKAGE, ROOT / "tools")
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

#: Names bound to an ``oaif`` import, and the methods whose body only reads the repository.
OAF = "oaif"

#: unittest assertions and the failure helper. ``fail`` is an assertion site because it stops the
#: method without evidence, exactly as an equality check does.
ASSERTIONS = {"assertRaises", "assertRaisesRegex", "assertEqual", "assertNotEqual", "assertIn",
              "assertNotIn", "assertTrue", "assertFalse", "assertIs", "assertIsNot",
              "assertIsNone", "assertIsNotNone", "assertListEqual", "assertTupleEqual",
              "assertDictEqual", "assertSetEqual", "assertRegex", "assertNotRegex",
              "assertGreater", "assertGreaterEqual", "assertLess", "assertLessEqual",
              "assertSequenceEqual", "assertCountEqual", "assertAlmostEqual",
              "assertMultiLineEqual", "fail"}

#: Assertion-free methods, each with the reason it carries no assertion of its own. This is the
#: marker: a method with no assertion site -- not in its own body and not in any helper it calls --
#: must appear here, so the census can never grow a silent member. The reason is a statement of
#: where the assertion actually lives, not an apology.
RECORDED_REASONS = {
    ("test_contract.py", "Positive.test_schemas"):
        "the assertion is the validator's own raise: jsonschema's check_schema raises "
        "SchemaError for a schema it cannot compile, so wrapping it in assertRaises would "
        "assert that a call which must not raise does not raise.",
    ("test_contract.py", "Positive.test_binding_example"):
        "the assertion is oaif.contract.validate_binding raising InvalidContract; the example "
        "is published precisely so the checker accepts it, and an expect-no-raise wrapper would "
        "restate the call.",
    ("test_value.py", "ValueTests.test_examples"):
        "the assertion is oaif.value.validate_value raising InvalidContract over the published "
        "value documents; the same reason as the binding example.",
}

#: Modules whose every test method is static, each with why. A wholly-static module is a
#: change-detector with no behavioural claim, which is a deliberate choice for a gate whose
#: subject is the repository's own text; it is recorded so the class split can be read.
RECORDED_STATIC_MODULES = {
    "test_architecture_inventory.py":
        "the subject is the reference-tool module inventory, the measured import graph and the "
        "published citations, all read as document text and syntax trees; there is no runtime "
        "behaviour to exercise.",
    "test_authoring.py":
        "folded in by owner decision F-6 on 2026-12-23. Its subject is the collection lane's own "
        "authoring helper -- ``authoring.py`` at the lane root, a directory named for the release the "
        "lane demonstrates -- which reads and re-summarises JSON documents using "
        "nothing outside the standard library; the module imports no name from the shipped package "
        "and starts no child process, so under this gate's vocabulary -- behavioural means reaches "
        "``oaif`` or runs a program -- every method is static. Recording it is a classification, not "
        "an exemption: the module does execute repository code, just the collection's rather than "
        "the checker's, and this gate does not count that as behaviour.",
    "test_contract_crosswalk.py":
        "the subject is two committed contract trees and the revision-pinned predecessor blobs they"
        "were derived from: every method compares ``ls-tree`` and ``cat-file`` output against document"
        "text, and the module neither imports the checker nor starts a program other than git, so under"
        " this gate's vocabulary -- behavioural means reaches ``oaif`` or runs a program -- it is static.",
    "test_evidence_classes.py":
        "the subject is this classifier: the evidence classes of the suite are read as syntax "
        "trees, so the module that counts the classes is itself counted as static. That is not an "
        "excuse for a gap, it is the classification applied to its own reader.",
    "test_evidence_retention.py":
        "the subject is the retention contract itself: the workflow YAML is parsed as a document, "
        "the record is read as prose and the freeze record's three provenance fields are read as "
        "JSON. The module imports no subprocess and invokes no checker CLI, so there is no runtime "
        "behaviour to exercise; it can only show that the contract and the workflow still agree.",
    "test_function_length.py":
        "the subject is the declared long-function scope: every scoped module is opened as text and "
        "parsed as a syntax tree to measure its function bodies, and the scope list is compared "
        "against the requirement register read the same way. The module imports no oaif name, runs "
        "no subprocess and invokes no checker CLI, so there is no runtime behaviour to exercise.",
    "test_identifier_stability.py":
        "the subject is the freeze record and the published identifier inventory, read through "
        "git; there is no runtime behaviour to exercise.",
    "test_layer_contract.py":
        "the subject is the import graph, read as syntax trees; executing an import would not "
        "show whether the declared layering holds.",
    "test_normative_status.py":
        "folded in on 2026-12-23. The subject is the classification register: its rows are read "
        "as JSON and rebuilt in memory through the derivation's pure rule table, while the "
        "tracked census comes from ``git ls-files``. The module imports no name from the shipped "
        "package and invokes no checker CLI, so under this gate's vocabulary -- behavioural means "
        "reaches ``oaif`` or runs a program -- every method is static. Recording it is a "
        "classification, not an exemption: it does start one child process, the same ``git`` read "
        "``test_identifier_stability.py`` is recorded for, and this gate does not count that as "
        "behaviour.",
    "test_record_locators.py":
        "added by PRD-306 with the citation gate it holds. The subject is the ``path:line`` citations"
        " the governance records carry: each record is read as text, the citation pattern is applied to"
        " it, and the cited target is opened and line-counted. The module runs no subprocess and invokes"
        " no checker CLI; the one shipped-package name it reads is ``oaif.__version__``, bound so the"
        " held-token table does not restate the release figure (tests/test_version_authority.py), and no"
        " method calls into the package -- so under this gate's vocabulary, behavioural means reaches"
        " ``oaif`` or runs a program, every method is static.",
    "test_review_census.py":
        "the expected values are committed objects only: the census blob read out of HEAD, the"
        " ``ls-tree`` inventory and the generator's own re-derivation. Stated plainly because this record"
        " depends on it: two controls write -- they run ``git init``, ``add``, ``commit`` and ``clone``"
        " inside a ``tempfile.TemporaryDirectory`` so that git really rewrites an LF blob on checkout."
        " ``starts_a_process`` exempts a git call by program name rather than by subcommand, so those"
        " controls fall in the static class by rule, not by argument; nothing here executes ``oaif``.",
    "test_temp_hygiene.py":
        "the subject is the shipped package's own syntax trees: each module is parsed to locate a "
        "scratch-creating call and the enclosing scope is re-parsed for the cleanup it references. "
        "Running the call would leak the directory being measured, so the pairing is asserted from "
        "the tree. The module imports no oaif name, runs no subprocess and invokes no checker CLI.",
    "test_traceability.py":
        "the subject is the obligation table and section 7 of core.md; the gate reads documents.",
}

#: Public functions of a module that no test names, each with why it is not claimed. The per
#: function list is derived by ``unreferenced_functions`` and handed to the verification record;
#: this table records the *modules*, so the record cannot go stale every time one function is
#: added, while still refusing a module nobody has considered. Keys are file names across
#: ``SURFACE_ROOTS`` -- the shipped package, and every module under tools/, which since owner
#: decision G-3 landed the native lane there on 2026-12-23 holds that lane and the two repository
#: tools alike.
NON_CLAIM_MODULES = {
    "__main__.py": "CLI-internal renderers reached through the command, never by direct call.",
    "baseline.py": "the freeze-target containment rule and the build-artifact refusal it shares "
                   "with every freeze call, reached through build, verify and write, never by "
                   "direct call.",
    "catalog.py": "a backlog row renderer whose output is asserted through the catalog command.",
    "composition.py": "facet and seam helpers whose behaviour is asserted through composition.",
    "contract.py": "private-by-spelling validators reachable only through the public checkers.",
    "digest_index.py": "artifact path and URI helpers exercised through the digest index command.",
    "extensions.py": "the hazard walk, the artifact and schema readers, the ten declared checks and the "
                     "decision view they feed -- exercised through admit, diagnose and verify_all, never by "
                     "direct call. The version, payload and report-render rules hang off assess and this "
                     "module's ``--check`` CLI, neither of which a test drives against an extension "
                     "register. No row here is ADMITTED, and no admission, approval or rights clearance is "
                     "claimed by any of these names.",
    "models.py": "restricted-model projection helpers exercised through the model projections.",
    "native.py": "a model identity helper reached through the native binding surface.",
    "native_accelerator.py": "the fixed ONNX identity graph the ``onnx_cpu`` slice writes for its peer, "
                             "reached only through that slice's plan-and-value ceremony, never by direct "
                             "call; the native test that runs it fails before the slice on a host without "
                             "the exported runtime root, a resolved library and a compiler. A "
                             "reference-implementation observation on the host is all either claims: no "
                             "accelerator, hardware, interoperability or independent result.",
    "qualification.py": "date and hash helpers exercised through the qualification report.",
    "register.py": "the readers the master register is derived from -- the tracked-file test, the "
                   "specification-pointer, defined-test and imported-name censuses, the module-path and "
                   "exercise tables, the capability-matrix reader, the slice-name rule and the record "
                   "deduplicator -- exercised through build, derived_rows, package_reach, profile_tests "
                   "and serialise that the completion-register test drives, never by direct call. What "
                   "they derive is a work list, not an admission: an unrecorded row reads "
                   "NOT_IMPLEMENTED/NOT_RUN and no helper here raises a disposition on its own.",
    # Two tools/ modules join the table on 2026-12-23 because ``public_functions`` now reads the
    # destination root as well as the package. Their keys name the file, not the root, which is safe
    # only while no name is shared between the two -- a condition ``public_functions`` refuses.
    "review_census.py": "the census generator's own plumbing -- the build-artifact refusal, the "
                        "ls-tree inventory and the LF line count -- reached through the ``build`` and "
                        "``render`` calls that ``tests/test_review_census.py`` drives against HEAD and "
                        "against a synthesized repository, never by direct call. Its anti-vacuity "
                        "controls run git inside a temporary directory; none of them executes "
                        "``oaif``.",
    "sdk.py": "the child-type and review-value-spelling helpers reached through ``resolve`` and "
              "``build_tree``, which the SDK test runs over every mission language and compares to the "
              "committed bytes; the all-language build, reached only through this module's own ``build`` "
              "CLI branch -- the entry point a manifest field names as a string and no test in this tree "
              "executes; and two names nothing in the tree calls at all, one projecting a table the "
              "language census test reads directly, one documenting a node bound the static C emitter "
              "never asks it for. None of the five is claimed as a compiled or executed SDK.",
    "sdk_emitters.py": "the declaration and round-trip emitters, and the two script-form programs the "
                       "dialect table hands to the round-trip dispatcher, exercised through the tree "
                       "build the SDK test regenerates byte for byte, never by direct call. The emitted "
                       "program is what the manifest pins; no claim here is that a generated tree "
                       "compiles, passes its own type checker, or agrees with a native implementation.",
    "sdk_static.py": "the C, C++ and Rust round-trip emitters, selected by dialect key from the static "
                     "table the round-trip dispatcher resolves, exercised through the tree build the SDK "
                     "test regenerates byte for byte, never by direct call. The scan the SDK test performs "
                     "restates the committed scanner's cursor walk in Python rather than compiling it, so "
                     "nothing here is claimed as a built or run static target.",
    "semantics.py": "the fixed-point fraction and token rules and the quaternion normalisation the "
                    "rotation rule reduces to, exercised through the named rules that call them, never "
                    "by direct call. Two more are recorded because nothing reaches them at all: the "
                    "out-of-reach accessor hands out a copy of a table the census test reads through the "
                    "module attribute, and the capability-matrix shape rule has no driver in this tree -- "
                    "``specification/semantics.md`` section 11 cites ``tests/test_capability_matrix.py``, "
                    "which the tree does not contain -- so the matrix shape is asserted nowhere and no "
                    "claim is made here that it is.",
    "status.py": "the status-site view builders; owned by another remediation lane and recorded "
                 "here as a deliberate non-claim rather than edited from this lane.",
    "status_io.py": "the publication census and repository-addressing helpers -- the directory "
                    "listings, the committed schema and gate-record readers, the publishable-file "
                    "test, the citation classifier and the output-directory guard -- exercised "
                    "through the status site build and verify the surface test drives, never by "
                    "direct call.",
    "status_render.py": "the page builders behind the role views that no test names directly, and "
                        "their shared shell and cell helpers, exercised through the built surface "
                        "the surface test writes and reads back, never by direct call.",
    "tck.py": "the kit-part, fixture and canonical-byte readers, the external-rung rule and the "
              "case-input selector reached through kit_file, check_fixtures, check_case, load_side, "
              "observation and execute; the eighteen case checks the named dispatch table hands to "
              "run_side; and the one-case entry the published ``python -m oaif.tck case`` command "
              "reaches, which the TCK test runs as a peer -- exercised through those, never by direct "
              "call. None of it buys a rung the module refuses: a report's ``rungs_reached`` stays a "
              "prefix of the first three evidence levels, the four external rungs stay listed as "
              "unreachable from inside this tree, and an activity naming a second implementation, a "
              "native target or an executing system stays ``activity_closed: false`` however both of "
              "its sides behaved.",
    "value.py": "numeric helpers exercised through the value checker.",
    "version_sync.py": "the release reader, the declared-identity reader and the text-file walk that "
                       "compose a sync plan -- reached through the ``main`` calls that "
                       "``tests/test_version_authority.py`` runs against the repository and against a "
                       "synthesized root, never by direct call. The tool rewrites the package literal; "
                       "no assertion here credits it with authority over ``VERSION``, which stays the "
                       "single source that row names.",
    "vocabulary.py": "pointer and token helpers exercised through the vocabulary surface.",
}

#: The canonical-encoding primitives the audit called out as unreferenced. These are named by
#: tests/test_wire_interop.py, so their absence from the non-claim set is a measured fact rather
#: than an intention: if a future edit drops the reference, the primitive silently becomes an
#: untested public capability and this gate says so.
CLAIMED_PRIMITIVES = ("varint", "cbor", "msgpack", "event_header", "declared_cap", "parse_json")


def call_target(node):
    """The bare name a call site targets, or ``None`` for a computed callee."""
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return None


def oaf_bindings(tree):
    """Names this module binds to an ``oaif`` import, by module or package import."""
    bound = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] == OAF:
                bound.update(alias.asname or alias.name for alias in node.names)
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] == OAF:
                    bound.add(alias.asname or alias.name)
    return bound


def defines_oaf(node):
    """True when this node itself imports ``oaif`` inside a body."""
    if isinstance(node, ast.ImportFrom) and node.module and node.module.split(".")[0] == OAF:
        return True
    return isinstance(node, ast.Import) and any(
        alias.name.split(".")[0] == OAF for alias in node.names)


def bounded_probe_helpers():
    """Names in ``tests/probe_bounds.py`` that hand work to a child process.

    The bounded runner exists so no suite calls ``subprocess`` directly, and the classifier keyed on
    the literal ``subprocess.`` attribute, so routing a probe through the helper hid it: the moved
    dialect suites read as wholly static after owner decision F-6 folded them in, which understates
    the behavioural class exactly as an unbounded call would overstate the wall clock. The names are
    read from the helper module rather than listed here, so a rename follows and a new wrapper is
    picked up without an edit.

    The rule is a fixed point over that module's own calls: a function that reaches ``subprocess``
    directly, plus any function that calls one. ``command_text`` is excluded by that test, because it
    formats an argv and starts nothing.
    """
    path = TESTS / "probe_bounds.py"
    if not path.is_file():
        raise AssertionError("the bounded runner is no longer where the classifier says it is")
    tree = ast.parse(path.read_text(encoding="utf-8"))
    bodies = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    starts = {name for name, node in bodies.items()
              for call in ast.walk(node)
              if isinstance(call, ast.Attribute)
              and isinstance(call.value, ast.Name) and call.value.id == "subprocess"}
    changed = True
    while changed:
        changed = False
        for name, node in bodies.items():
            if name in starts:
                continue
            if any(isinstance(call, ast.Name) and call.id in starts for call in ast.walk(node)):
                starts.add(name)
                changed = True
    if not starts:
        raise AssertionError("the bounded runner exposes no child-process entry point to classify")
    return starts


PROBE_HELPERS = bounded_probe_helpers()


def starts_a_process(node):
    """True when this node hands work to a program, and False for read-only git plumbing.

    ``subprocess.run([sys.executable, "-m", "oaif", ...])`` or a peer program is execution: the
    repository's behaviour runs. ``subprocess.run(["git", "show", ...])`` reads committed objects,
    which is evidence about text obtained by a helper rather than a behaviour of the package. The
    distinction is drawn on the literal first argument, so a computed command line counts as
    execution -- the conservative direction, since it can only overstate the behavioural class.
    A call that reaches the same child through ``tests/probe_bounds.py`` counts the same way as the
    direct call it replaced; the exemption and the conservatism travel with the route.
    """
    if not (isinstance(node, ast.Call) and node.args):
        return None
    func = node.func
    spelled = (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name)
               and func.value.id == "subprocess")
    if not (spelled or (isinstance(func, ast.Name) and func.id in PROBE_HELPERS)):
        return None
    first = node.args[0]
    if isinstance(first, (ast.List, ast.Tuple)):
        literals = [element.value for element in first.elts
                    if isinstance(element, ast.Constant) and isinstance(element.value, str)]
        if literals and literals[0] == "git":
            return False
    return True


def executes(node, bound):
    """True when this node runs repository code: an ``oaif`` name, an ``oaif`` import, or a process.

    A ``git`` invocation stays static, because reading a committed blob is evidence about text
    rather than a behaviour; see ``starts_a_process``.
    """
    if defines_oaf(node):
        return True
    if starts_a_process(node):
        return True
    if isinstance(node, ast.Name):
        return node.id in bound
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        return node.value.id in bound
    return False


def asserts(node):
    """True when this node is an assertion site: a bare assert, a unittest assertion, or a raise."""
    if isinstance(node, ast.Assert):
        return True
    if isinstance(node, ast.Call) and call_target(node) in ASSERTIONS:
        return True
    if isinstance(node, ast.Raise) and node.exc is not None:
        raised = node.exc.func if isinstance(node.exc, ast.Call) else node.exc
        return isinstance(raised, ast.Name) and raised.id == "AssertionError"
    return False


def helpers_of(tree):
    """``{callable name: FunctionDef}`` for module-level functions and every class method."""
    found = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            found[node.name] = node
        if isinstance(node, ast.ClassDef):
            for member in node.body:
                if isinstance(member, ast.FunctionDef):
                    found[f"{node.name}.{member.name}"] = member
    return found


def resolve(helper, owners, node, seen):
    """Add every helper this body calls to ``seen``, following module and ``self`` methods transitively."""
    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue
        func = child.func
        key = None
        if isinstance(func, ast.Name) and func.id in helper:
            key = func.id
        elif isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            if func.value.id == "self":
                for owner in owners:
                    if f"{owner}.{func.attr}" in helper:
                        key = f"{owner}.{func.attr}"
        if key and key not in seen:
            seen.add(key)
            resolve(helper, owners, helper[key], seen)


def reached(helper, owners, member):
    """The method body plus every helper body it reaches, transitively."""
    seen = set()
    resolve(helper, owners, member, seen)
    return [member] + [helper[name] for name in seen if name in helper]


def classify(tree):
    """``[(qualified name, class)]`` for every defined test method, class ``behavioural`` or ``static``.

    The class follows the transitive body, so a method that delegates its check to a helper is
    judged by what the helper does. A method is behavioural if any part of that body executes the
    repository; only a method whose every path reads text is static.
    """
    bound = oaf_bindings(tree)
    helper = helpers_of(tree)
    owners = [node.name for node in tree.body if isinstance(node, ast.ClassDef)]
    rows = []
    for owner in tree.body:
        if not isinstance(owner, ast.ClassDef):
            continue
        for member in owner.body:
            if not isinstance(member, ast.FunctionDef) or not member.name.startswith("test"):
                continue
            bodies = reached(helper, owners, member)
            rows.append((f"{owner.name}.{member.name}",
                         "behavioural" if any(executes(n, bound) for b in bodies
                                              for n in ast.walk(b)) else "static"))
    return rows


def assertion_sites(tree):
    """``[(qualified name, assertion-site count)]`` over the transitive body of each test method."""
    helper = helpers_of(tree)
    owners = [node.name for node in tree.body if isinstance(node, ast.ClassDef)]
    rows = []
    for owner in tree.body:
        if not isinstance(owner, ast.ClassDef):
            continue
        for member in owner.body:
            if not isinstance(member, ast.FunctionDef) or not member.name.startswith("test"):
                continue
            reached_bodies = reached(helper, owners, member)
            rows.append((f"{owner.name}.{member.name}",
                         sum(1 for b in reached_bodies for n in ast.walk(b) if asserts(n))))
    return rows


def public_functions():
    """``[(module file name, function name)]`` for every public callable the tree carries.

    Read over ``SURFACE_ROOTS``, which is the shipped package plus the quarantined lane since owner
    decision G-3. Module names are file names, not paths, because ``NON_CLAIM_MODULES`` keys on the
    file name; no name is shared between the two roots, which the duplicate check below refuses.
    """
    found = []
    seen = set()
    for root in SURFACE_ROOTS:
        for path in sorted(root.glob("*.py")):
            if path.name in seen:
                raise AssertionError(f"{path.name} is a public-surface module under two roots, so "
                                     "a table keyed on the file name cannot say which one it records")
            seen.add(path.name)
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in tree.body:
                if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
                    found.append((path.name, node.name))
                if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                    for member in node.body:
                        if isinstance(member, ast.FunctionDef) and not member.name.startswith("_"):
                            found.append((path.name, member.name))
    return found


def identifier_surface():
    """The identifier tokens that appear anywhere under ``tests/``, peers included."""
    tokens = set()
    for path in sorted(TESTS.rglob("*")):
        if path.suffix in (".py", ".mjs", ".js", ".json", ".yaml"):
            tokens.update(IDENTIFIER.findall(path.read_text(encoding="utf-8", errors="replace")))
    return tokens


def unreferenced_functions():
    """``[(module, function)]`` for public functions no test file names, in package order."""
    surface = identifier_surface()
    return [(module, name) for module, name in public_functions() if name not in surface]


class EvidenceClasses(unittest.TestCase):
    def test_ec_the_evidence_classes_are_counted_separately(self):
        """Every defined test method is classified once, and the two counts stay separate.

        The counts are derived, so this gate does not restate a total that another lane may change;
        what it pins is that the split is total, that both classes are non-empty, and that the
        classifier is shown to fire before its result is accepted.
        """
        classes = {}
        for path in sorted(TESTS.glob("test_*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            rows = classify(tree)
            self.assertTrue(rows, f"{path.name} defines no test method; the census would skip it")
            for name, klass in rows:
                self.assertNotIn(path.name, classes.setdefault(path.name, {}),
                                 f"{path.name}::{name} is defined twice")
                classes[path.name][name] = klass
        total = {name: klass for module in classes.values() for name, klass in module.items()}
        self.assertGreaterEqual(len(total), 100, "the census found an implausibly small suite")
        counts = {"behavioural": sum(1 for k in total.values() if k == "behavioural"),
                  "static": sum(1 for k in total.values() if k == "static")}
        self.assertEqual(sum(counts.values()), len(total), "a method landed in no class")
        for klass, count in sorted(counts.items()):
            self.assertGreater(count, 0, f"no {klass} test method exists; the split is meaningless")
        # Positive controls: the classifier is shown to call a method that runs the checker, a
        # method that only reads text, a method that reaches the checker through a helper, and a
        # probe that reaches its child through the bounded runner. The
        # last two are what stop the split from being a tautology: a reader that called everything
        # behavioural, or everything static, would still report a nonzero count in both classes.
        self.assertEqual(classify(ast.parse(BEHAVIOURAL_SAMPLE)),
                         [("Sample.test_calls_the_checker", "behavioural")])
        self.assertEqual(classify(ast.parse(STATIC_SAMPLE)),
                         [("Sample.test_reads_the_document", "static")])
        self.assertEqual(classify(ast.parse(DELEGATED_SAMPLE)),
                         [("Sample.test_via_a_helper", "behavioural")],
                         "a method that reaches the checker through a helper is not seen as "
                         "behavioural, so the transitive body is not being followed")
        self.assertEqual(classify(ast.parse(BOUNDED_PROBE_SAMPLE)),
                         [("Sample.test_hands_work_to_a_peer_program", "behavioural"),
                          ("Sample.test_reads_committed_objects", "static")],
                         "control: a probe that reaches its child through the bounded runner is not "
                         "classified, so the runner hides execution from the split -- and the "
                         "read-only git exemption must survive the same route")
        static_modules = sorted(module for module, methods in classes.items()
                                if all(k == "static" for k in methods.values()))
        self.assertEqual(sorted(set(static_modules) - set(RECORDED_STATIC_MODULES)), [],
                         "a wholly-static test module nobody has recorded; the class split then "
                         "understates how much of the suite reads text instead of running code")
        self.assertEqual(sorted(set(RECORDED_STATIC_MODULES) - set(static_modules)), [],
                         "a recorded wholly-static module now carries a behavioural claim; the "
                         "record is stale")

    def test_ec_assertion_free_methods_carry_a_recorded_reason(self):
        """No test method may be assertion-free without a reason on record.

        An assertion site is counted wherever the method's transitive body spells one, including a
        ``raise AssertionError`` inside a shared refusal helper: a helper that refuses is
        asserting, and counting it as silence would report a suite weaker than the one that
        exists. What is refused is a method with no such site anywhere and no recorded reason.
        """
        unrecorded, measured = set(), set()
        for path in sorted(TESTS.glob("test_*.py")):
            for name, sites in assertion_sites(ast.parse(path.read_text(encoding="utf-8"))):
                if sites:
                    continue
                measured.add((path.name, name))
                if (path.name, name) not in RECORDED_REASONS:
                    unrecorded.add((path.name, name))
        self.assertEqual(sorted(unrecorded), [],
                         "assertion-free test methods with no recorded reason: "
                         + ", ".join(f"{m}::{n}" for m, n in sorted(unrecorded)))
        self.assertEqual(sorted(set(RECORDED_REASONS) - measured), [],
                         "a recorded assertion-free method now asserts something; the reason is "
                         "stale and the census would keep excusing a method that no longer needs "
                         "to be excused")
        for reason in RECORDED_REASONS.values():
            self.assertGreater(len(reason.split()), 8,
                               "a recorded reason that does not say where the assertion lives")
        # Positive control: the census is shown to report an empty method and to stop reporting one
        # that asserts, before an empty unrecorded set is accepted as a pass.
        empty = assertion_sites(ast.parse(EMPTY_SAMPLE))
        self.assertEqual([(n, s) for n, s in empty if s == 0],
                         [("Sample.test_checks_nothing", 0)],
                         "the census no longer sees an assertion-free method, so the empty result "
                         "above is vacuous")
        refusal = assertion_sites(ast.parse(REFUSAL_SAMPLE))
        self.assertEqual([s for _, s in refusal], [1],
                         "a raise inside a refusal helper is not counted as an assertion site")

    def test_ec_public_surface_is_named_or_recorded_as_a_non_claim(self):
        """Every public capability is either named by a test or recorded as deliberately untested.

        The reference surface is the identifier tokens that appear under ``tests/``, including the
        independently-authored peer programs: a name a peer implements is a name a consumer resolves,
        and the audit measured it that way. The gate pins two things -- no public function may sit
        in a module nobody has considered, and the canonical-encoding primitives must stay named,
        because those were the audit's specific finding and their coverage is what backs the
        conformance corpus.
        """
        surface = identifier_surface()
        self.assertGreater(len(surface), 500, "the reference surface was read as empty")
        self.assertIn("validate_value", surface, "the reader cannot see a name it must see")
        # Positive control on coverage: a decoder the peer programs alone implement must be in the
        # surface, so a reader that censused only tests/*.py would be shown to be narrow rather
        # than quietly reporting a smaller surface than the audit measured.
        self.assertIn("readUInt32BE", surface,
                      "the reference surface omits the independently-authored peer programs, so "
                      "the unreferenced census overstates what the suite names")
        unclaimed = unreferenced_functions()
        modules = {module for module, _ in unclaimed}
        self.assertEqual(sorted(modules - set(NON_CLAIM_MODULES)), [],
                         "public functions in a module recorded as neither named nor a non-claim: "
                         + ", ".join(sorted(modules - set(NON_CLAIM_MODULES))))
        self.assertEqual(sorted(set(NON_CLAIM_MODULES) - modules), [],
                         "a module recorded as a non-claim now has every function named by a test; "
                         "the non-claim is stale")
        primitives = {name for name in CLAIMED_PRIMITIVES
                      if any(module == "wire.py" and function == name for module, function in unclaimed)}
        self.assertEqual(sorted(primitives), [],
                         "a canonical-encoding primitive is no longer named by any test; the "
                         "conformance corpus it backs is then unevidenced")
        self.assertTrue(unclaimed, "the package has no untested public function at all, so the "
                                   "non-claim table is measuring nothing")


if __name__ == "__main__":
    unittest.main()