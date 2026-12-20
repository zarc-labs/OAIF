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
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "oaif"

# The declared contract. Index is the layer: a module may import a module at its own index or a
# lower one, never a higher one. The assignment is the measured topological order of the
# module-scope graph, so it is a declaration of the boundary the package already has rather than
# an aspiration; the test below refuses an aspiration the tree does not meet.
LAYERS = (
    # L0: the refusal primitive, the vocabulary and the pinned layer record.
    ("__init__", "contract", "native_pins"),
    # L1: composition scopes, native evidence, outcome vocabulary, profile registry, SDK base and
    # status rendering -- modules whose only module-scope dependees sit at L0 or L1.
    ("composition_scopes", "native_evidence", "outcome", "profile_registry", "sdk", "status_render"),
    # L2: catalog, composition dimensions/flows, SDK emitters and semantic pin grammar.
    ("catalog", "composition_dimensions", "composition_flows", "sdk_emitters", "semantics"),
    # L3: freeze record, composition, static SDK surface and review-value domain.
    ("baseline", "composition", "sdk_static", "value"),
    # L4: architecture inventory, digest index, extensions, status IO and wire.
    ("architecture", "digest_index", "extensions", "status_io", "wire"),
    # L5: models, native ceremony, payload envelope and status site.
    ("models", "native_ceremony", "payload", "status"),
    # L6: artefacts, DDS types, every native protocol sub-module, qualification and register.
    ("artifacts", "dds_types", "native_abi", "native_accelerator", "native_bus", "native_column",
     "native_description", "native_device", "native_diagnostics", "native_industrial",
     "native_measurement", "native_middleware", "native_osi", "native_ros2", "native_rpc",
     "native_scenario", "native_serialization", "native_transport", "native_v2x", "qualification",
     "register"),
    # L7: interoperability, the native umbrella module and the TCK case validator.
    ("interop", "native", "tck"),
    # L8: the CLI entry point and the vocabulary module.
    ("__main__", "vocabulary"),
)
LAYER_NAMES = ("foundation", "vocabulary-and-pins", "catalog-and-composition-shapes",
               "model-and-value", "architecture-and-wire", "models-and-ceremony",
               "native-protocols-and-aggregates", "interop-and-tck", "cli-and-vocabulary")


def module_names():
    """Every module of the distributable package, by stem."""
    return sorted(path.stem for path in PKG.glob("*.py"))


def import_graph():
    """``{module stem: sorted target stems}`` over module-scope imports only.

    Scope matters and is stated because three readings of it disagree. An edge counts when the
    import statement sits in the module body; an import inside a function, a class or a
    conditional is not part of the load-time contract and is not counted here. ``oaif/contract.py``
    reaches ``oaif/outcome.py`` from inside ``validate()``, which is why that pair is the only
    strongly connected component in the any-depth reading and is absent from this graph.
    """
    graph = {}
    for path in sorted(PKG.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        targets = set()
        for statement in tree.body:
            if not isinstance(statement, (ast.Import, ast.ImportFrom)):
                continue
            if isinstance(statement, ast.ImportFrom):
                if statement.level and statement.module:
                    targets.add(statement.module.split(".")[-1])
                elif statement.module and statement.module.split(".")[0] == "oaif":
                    targets.add(statement.module.split(".")[-1])
            else:
                for alias in statement.names:
                    if alias.name.split(".")[0] == "oaif":
                        targets.add(alias.name.split(".")[-1])
        graph[path.stem] = sorted(targets - {path.stem, "__init__"})
    return graph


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
        self.assertEqual(len(module_names()), 53,
                         "the package changed size; the layer contract must be re-declared")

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
        self.assertTrue(campaign <= set(module_names()),
                        "the campaign exemption names a module the package does not carry")
        self.assertEqual(campaign_reachability(graph, index, campaign), [],
                         "a non-campaign module reaches the campaign slice; the wheel problem "
                         "would become structural rather than incidental")
        # Positive control: the reachability reader reports a campaign module through an
        # intermediate one, so the empty result above is not a reader that never looked.
        probe = dict(graph, status=graph["status"] + ["native"], native=["contract"])
        self.assertEqual(campaign_reachability(probe, index, campaign), ["status"])
        # The one encoded rule this package already carried stays encoded: the campaign slice's
        # vendor adapter is behind a function-local import, asserted here over the same graph.
        self.assertNotIn("dds_types", graph["native"],
                         "oaif.native imports dds_types at module scope; the vendor SDK would "
                         "become mandatory on the authoring path")


if __name__ == "__main__":
    unittest.main()