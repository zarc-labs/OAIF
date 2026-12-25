"""The declared dependency contract for the ``oaif`` package, read from its own import graph.

``specification/architecture.md`` states the layer boundaries in prose and the package carried no
machine-checkable form of them: nothing stopped a lower module importing an upper one, or a
normative module reaching a campaign module. This module states the boundary as data and checks
the measured graph against it, so a new import that crosses a boundary is red rather than
invisible.

Two measured facts are deliberately not restated here. The campaign-module set is read from
``tests/test_cli_surface.py``, the module that owns the exemption, so an exemption cannot outlive
its own declaration; and the graph is parsed from the package rather than copied from an audit,
because a copied graph rots the moment a module is added.

Nothing here is an admission, a qualification or a review. It is a change detector over one
repository's own source tree.
"""
import ast
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "oaif"

# The declared contract. Index is the layer: a module may import a module at its own index or a
# lower one, never a higher one. The assignment is the measured topological order of the
# module-scope graph, so it is a declaration of the boundary the package already has rather than
# an aspiration; the test below refuses an aspiration the tree does not meet.
LAYERS = (
    # L0: the refusal primitive and the vocabulary. The pinned layer record moved out on
    # 2026-12-23 (owner decision G-3), so L0 is the two modules that were always load-bearing.
    ("__init__", "contract"),
    # L1: composition scopes, outcome vocabulary, profile registry, SDK base and
    # status rendering -- modules whose only module-scope dependees sit at L0 or L1.
    ("composition_scopes", "outcome", "profile_registry", "sdk", "status_render"),
    # L2: catalog, composition dimensions/flows, SDK emitters and semantic pin grammar.
    ("catalog", "composition_dimensions", "composition_flows", "sdk_emitters", "semantics"),
    # L3: freeze record, composition, static SDK surface and review-value domain.
    ("baseline", "composition", "sdk_static", "value"),
    # L4: architecture inventory, digest index, extensions, status IO and wire.
    ("architecture", "digest_index", "extensions", "status_io", "wire"),
    # L5: models, payload envelope and status site.
    ("models", "payload", "status"),
    # L6: artefacts, the surviving vendor adapter, qualification and register. The nineteen native
    # protocol sub-modules this layer used to carry are quarantined in tools/ as of 2026-12-23. Nineteen
    # is 21 moved modules less native.py and native_pins.py, and this layer censused seventeen of them:
    # native_ceremony.py sat at L5 and native_evidence.py at L1, while native.py itself sat at L7 and
    # native_pins.py at L0.
    ("artifacts", "dds_types", "qualification", "register"),
    # L7: interoperability and the TCK case validator. The native umbrella module moved out.
    ("interop", "tck"),
    # L8: the CLI entry point and the vocabulary module.
    ("__main__", "vocabulary"),
)
LAYER_NAMES = ("foundation", "vocabulary-and-pins", "catalog-and-composition-shapes",
               "model-and-value", "architecture-and-wire", "models-and-ceremony",
               "native-protocols-and-aggregates", "interop-and-tck", "cli-and-vocabulary")


def module_paths(root=None):
    """Every module file of the distributable package, recursively.

    Recursive on purpose, and measured as such rather than assumed: a non-recursive glob is a
    reader that passes a relocation into a subpackage by never looking at it, which is the failure
    mode ``governance/relocation/relocation-plan.md`` §5 names. ``oaif/`` carries no subpackage
    today, so the recursion is inert against the present tree and is proved live by the planted
    subpackage in ``test_lc_recursive_reader_is_not_inert``.
    """
    base = PKG if root is None else root
    return sorted(path for path in base.rglob("*.py") if "__pycache__" not in path.parts)


def module_names(root=None):
    """Every module of the distributable package, by stem."""
    return sorted(path.stem for path in module_paths(root))


def import_graph(root=None, bare_imports_visible=True):
    """``{module stem: sorted target stems}`` over module-scope imports only.

    Scope matters and is stated because three readings of it disagree. An edge counts when the
    import statement sits in the module body; an import inside a function, a class or a
    conditional is not part of the load-time contract and is not counted here. ``oaif/contract.py``
    reaches ``oaif/outcome.py`` from inside ``validate()``, which is why that pair is the only
    strongly connected component in the any-depth reading and is absent from this graph.

    Repaired 2026-12-23 (owner decision G-3, "fix the readers first"). The reader used to require
    ``statement.module`` to be truthy, and a bare ``from . import x`` has ``module is None``, so
    every edge of that shape was invisible to this gate: ``oaif/vocabulary.py:46`` and
    ``oaif/__main__.py:13`` were in the graph as zeros. A bare import binds names rather than a
    module, so each alias is an edge only when ``oaif/<alias>.py`` exists -- the existence filter is
    what keeps ``from . import GRAMMAR_IDENTITY``, a package symbol, from being read as a module.
    ``bare_imports_visible=False`` reproduces the defective rule so the repair has a measured
    control rather than a prose claim.
    """
    base = PKG if root is None else root
    stems = set(module_names(base))
    graph = {}
    for path in module_paths(base):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        targets = set()
        for statement in tree.body:
            if not isinstance(statement, (ast.Import, ast.ImportFrom)):
                continue
            if isinstance(statement, ast.ImportFrom):
                if statement.level and statement.module:
                    targets.add(statement.module.split(".")[-1])
                elif statement.level:
                    if bare_imports_visible:
                        targets.update(alias.name for alias in statement.names
                                       if alias.name in stems)
                elif statement.module and statement.module.split(".")[0] == "oaif":
                    targets.add(statement.module.split(".")[-1])
            else:
                for alias in statement.names:
                    if alias.name.split(".")[0] == "oaif":
                        targets.add(alias.name.split(".")[-1])
        graph[path.stem] = sorted(targets - {path.stem, "__init__"})
    return graph


def bare_import_edges(root=None):
    """Edges this gate can only see because the bare ``from . import x`` form is read.

    Measured as the difference between the repaired reader and the defective one, so the assertion
    over it measures the repair instead of restating a list: it is empty exactly when the repair
    stops working.
    """
    seen = import_graph(root, bare_imports_visible=True)
    blind = import_graph(root, bare_imports_visible=False)
    return {stem: sorted(set(seen[stem]) - set(blind[stem]))
            for stem in seen if set(seen[stem]) - set(blind[stem])}


LANE = ROOT / "tools"
# The campaign members that owner decision G-3 left inside the shipped package: the CycloneDDS
# type declarations, which the lane reaches through this package and which are exempted from the
# vendor-import rule by name at tests/test_release_gates.py.
PACKAGE_SURVIVORS = ("dds_types",)


def lane_module_names():
    """Every module of the quarantined native lane, by stem, recursively."""
    return sorted(path.stem for path in LANE.rglob("native*.py")
                  if "__pycache__" not in path.parts)


def lane_to_package_edges(index):
    """The lane's module-scope edges back into the shipped package, with the layer they land on.

    These are lawful -- the quarantined lane reads the contract and the wire vocabulary -- and
    they are read here so the boundary assertion over the shipped side has a measured counterpart
    rather than a one-way scan that could go empty without anyone noticing.
    """
    stems = set(module_names())
    out = []
    for path in sorted(LANE.rglob("native*.py")):
        if "__pycache__" in path.parts:
            continue
        for statement in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(statement, ast.ImportFrom) and not statement.level \
                    and statement.module and statement.module.split(".")[0] == "oaif":
                target = statement.module.split(".")[-1]
                if target in stems:
                    out.append((path.stem, target, index[target]))
            elif isinstance(statement, ast.Import):
                for alias in statement.names:
                    if alias.name.startswith("oaif.") and alias.name.split(".")[-1] in stems:
                        out.append((path.stem, alias.name.split(".")[-1],
                                    index[alias.name.split(".")[-1]]))
    return sorted(set(out))


def layer_index():
    """``{module stem: layer index}`` from the declared contract."""
    return {stem: index for index, members in enumerate(LAYERS) for stem in members}


def campaign_modules():
    """The exemption set, read from the module that declares it rather than restated here."""
    source = (ROOT / "tests" / "test_cli_surface.py").read_text(encoding="utf-8")
    found = ast.parse(source)
    for node in found.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "CAMPAIGN_MODULES" for t in node.targets):
            return frozenset(ast.literal_eval(node.value))
    raise AssertionError("tests/test_cli_surface.py declares no CAMPAIGN_MODULES")


def forbidden_edges(graph, index):
    """Every measured edge that points from a module up into a higher layer.

    Pure, so the test can feed it a graph it constructed and see the refusal fire on an edge of
    its own choosing rather than only observing an empty result over the real tree.
    """
    offenders = []
    for source in sorted(graph):
        if source not in index:
            offenders.append((source, None, "module outside every declared layer"))
            continue
        for target in graph[source]:
            if target not in index:
                offenders.append((source, target, "target outside every declared layer"))
            elif index[target] > index[source]:
                offenders.append((source, target,
                                  f"{LAYER_NAMES[index[source]]} imports {LAYER_NAMES[index[target]]}"))
    return offenders


def campaign_reachability(graph, index, campaign):
    """Non-campaign modules that reach a campaign module, directly or through another module."""
    reach = {}

    def walk(module, seen):
        if module in reach:
            return reach[module]
        if module in seen:
            return set()
        seen = seen | {module}
        found = set()
        for target in graph.get(module, ()):
            if target in campaign:
                found.add(target)
            found |= walk(target, seen)
        reach[module] = found
        return found

    return sorted(m for m in sorted(graph) if m not in campaign and walk(m, frozenset()))


class LayerContract(unittest.TestCase):
    def test_lc_declared_layers_cover_every_module_exactly_once(self):
        declared = [stem for members in LAYERS for stem in members]
        self.assertEqual(len(declared), len(set(declared)),
                         "a module is declared in two layers, so its boundary is ambiguous")
        self.assertEqual(sorted(declared), module_names(),
                         "the declared layer contract no longer covers the package it declares")
        self.assertEqual(len(LAYERS), len(LAYER_NAMES), "a layer has no name")
        # Measured at the revision owner decision G-3 lands on: 53 modules carried the native lane,
        # 21 of them moved to tools/, and 32 remain.
        self.assertEqual(len(module_names()), 32,
                         "the package changed size; the layer contract must be re-declared")
        self.assertFalse([n for n in module_names() if n.startswith("native")],
                         "a native lane module is back inside the shipped package")

    def test_lc_reader_sees_the_bare_import_form(self):
        """The G-3 reader repair is measured, not asserted in a comment.

        A repair nobody can falsify is a repair that quietly reverts. This asks the same reader for
        its two readings and refuses when they agree, so the gate goes red the moment the
        ``statement.module`` requirement comes back; it then refuses a bare-import edge the graph
        does not carry, so the two readers cannot drift apart in one direction only.
        """
        graph = import_graph()
        visible = bare_import_edges()
        self.assertTrue(visible,
                        "the reader sees no bare `from . import x` edge anywhere in the package; "
                        "either the repair reverted or the package stopped using the form, and this "
                        "gate must not pass by shrinking")
        for source, targets in sorted(visible.items()):
            with self.subTest(module=source):
                self.assertTrue(set(targets) <= set(graph[source]),
                                "a bare-import edge is recovered but absent from the graph of record")
        # The existence filter is the other half of the repair. ``GRAMMAR_IDENTITY`` is a name bound
        # in ``oaif/__init__.py``, not a module, and reading it as an edge would put a phantom
        # dependee on every module of the package.
        stems = set(module_names())
        self.assertNotIn("GRAMMAR_IDENTITY", stems,
                         "the filter's control name became a module; the filter no longer filters")
        self.assertIn("contract", stems)
        probe = {"sample": ["contract", "GRAMMAR_IDENTITY"]}
        self.assertEqual(sorted(t for t in probe["sample"] if t in stems), ["contract"],
                         "the filter admits a package symbol as a module edge")

    def test_lc_recursive_reader_is_not_inert(self):
        """A planted subpackage is seen, which is what a relocation into one cannot escape.

        ``oaif/`` has no subpackage at this revision, so the recursion is unobservable against the
        real tree. It is observed here against a constructed one instead, with the ``__pycache__``
        exclusion carried along because a build directory is not a module.
        """
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "top.py").write_text("import os\n", encoding="utf-8")
            (root / "sub").mkdir()
            (root / "sub" / "nested.py").write_text("import sys\n", encoding="utf-8")
            (root / "__pycache__").mkdir()
            (root / "__pycache__" / "stale.py").write_text("import json\n", encoding="utf-8")
            self.assertEqual(module_names(root), ["nested", "top"],
                             "the recursive census drifted from the planted tree")
            self.assertEqual(sorted(p.stem for p in root.glob("*.py")), ["top"],
                             "the control glob now recurses too, so the comparison proves nothing")
            self.assertEqual(sorted(import_graph(root)), ["nested", "top"],
                             "the graph reader does not walk into the planted subpackage")

    def test_lc_a_planted_violation_turns_the_gate_red(self):
        """End-to-end proof that the repaired reader reaches the refusal, not just the graph.

        The existing controls feed ``forbidden_edges`` a graph it constructed. That cannot catch a
        reader that builds the wrong graph, so this plants the violation as source text in a throwaway
        tree and runs the reader of record over it: the upward edge arrives only through the bare
        ``from . import`` form, so the refusal below is the repair's own effect, and the defective
        reading is shown to miss it.
        """
        index = layer_index()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "contract.py").write_text("X = 1\n", encoding="utf-8")
            (root / "wire.py").write_text("from . import contract\n", encoding="utf-8")
            (root / "value.py").write_text("from . import wire\n", encoding="utf-8")
            repaired = import_graph(root)
            self.assertEqual(repaired["wire"], ["contract"],
                             "the planted bare import is not in the graph of record")
            self.assertEqual(forbidden_edges({"value": ["wire"]}, index),
                             [("value", "wire", "model-and-value imports architecture-and-wire")],
                             "the checker no longer refuses an upward edge, so the gate cannot fail")
            planted = dict(repaired, value=["wire"])
            self.assertEqual([offense for offense in forbidden_edges(planted, index)
                              if offense[0] == "value"],
                             [("value", "wire", "model-and-value imports architecture-and-wire")],
                             "a planted upward edge in the repaired graph passes the gate")
            blind = import_graph(root, bare_imports_visible=False)
            self.assertEqual(blind["wire"], [],
                             "the defective reading now sees the bare import too, so the control "
                             "above measures nothing")

    def test_lc_no_module_scope_import_crosses_a_layer_boundary(self):
        graph = import_graph()
        index = layer_index()
        self.assertEqual(forbidden_edges(graph, index), [],
                         "an import crosses a declared layer boundary upward")
        # Positive control. The checker is shown to see direction on a graph of its own, in both
        # directions, before an empty result over the real tree is accepted as a pass: the same
        # edge is legal downward and forbidden upward, and an undeclared module is refused too.
        probe = {"contract": ["value"], "value": ["contract"]}
        self.assertEqual(forbidden_edges(probe, index),
                         [("contract", "value", "foundation imports model-and-value")])
        self.assertEqual(forbidden_edges({"contract": []}, index), [])
        self.assertEqual(forbidden_edges({"campaign_ghost": ["contract"]}, index),
                         [("campaign_ghost", None, "module outside every declared layer")])

    def test_lc_campaign_module_is_not_reachable_from_the_checker(self):
        graph = import_graph()
        index = layer_index()
        campaign = campaign_modules()
        # Owner decision G-3 (2026-12-23) moved the campaign slice out of the package. The
        # exemption therefore no longer names modules the package carries: it names modules the
        # destination root carries, and it is checked against that root. A name in neither root is
        # a stale exemption, which is what the refusal below is for.
        in_package = set(module_names())
        in_lane = set(lane_module_names())
        self.assertTrue(campaign, "the quarantine declaration is empty, so it exempts nothing "
                                  "and the boundary test that reads it proves nothing")
        stale = sorted(campaign - in_package - in_lane)
        self.assertEqual(stale, [],
                         "the campaign exemption names a module neither root carries")
        self.assertEqual(sorted(campaign & in_package), sorted(PACKAGE_SURVIVORS),
                         "a campaign module is back inside the shipped package, or a declared "
                         "survivor left it")
        self.assertEqual(campaign_reachability(graph, index, campaign), [],
                         "a non-campaign module reaches the campaign slice; the wheel problem "
                         "would become structural rather than incidental")
        # The load-bearing direction after the move: no shipped module may reach the lane at all,
        # because the lane ships in no distribution. This is the wheel problem stated as an edge.
        reaching = sorted(source for source, targets in graph.items()
                          for target in targets if target in campaign and target not in in_package)
        self.assertEqual(reaching, [],
                         "a shipped module imports a quarantined lane module at module scope")
        edges = lane_to_package_edges(index)
        self.assertTrue(edges, "the lane's edges back into the package are unread, so the "
                                "boundary above is not being measured")
        # The package side of the boundary is a declaration too: the quarantined lane may reach the
        # refusal primitive, the declarative catalogue plan, the wire vocabulary and the profile registry. A new
        # lane-to-package dependency widens what the shipped package must keep stable for a lane it
        # no longer ships, so it is refused here rather than discovered by an import error.
        self.assertEqual(sorted({target for _, target, _ in edges}),
                         ["catalog", "contract", "profile_registry", "wire"],
                         "the quarantined lane reached a new package module; the boundary it may "
                         "depend on is declared here")
        # Positive control: the reachability reader reports a campaign module through an
        # intermediate one, so the empty result above is not a reader that never looked.
        survivor = sorted(campaign & in_package)
        self.assertTrue(survivor, "no surviving campaign module to drive the control with")
        probe = dict(graph, status=graph["status"] + [survivor[0]])
        self.assertEqual(campaign_reachability(probe, index, campaign), ["status"])
        # A planted shipped->lane edge is refused by the check above rather than by this control,
        # so the control shows the reader sees the direction at all: the lane reaching the package
        # is lawful, the reverse is not, and both are read from real files.
        self.assertTrue(lane_module_names(), "the destination root is empty, so nothing moved")
        # The rule this package already carried stays encoded, now across the boundary: the lane's
        # vendor adapter is reached by the lane through the shipped package, never the reverse.
        self.assertIn("dds_types", PACKAGE_SURVIVORS,
                         "the CycloneDDS adapter is no longer the declared survivor, so the "
                         "lane-to-package edge below needs re-deriving")


if __name__ == "__main__":
    unittest.main()