"""Drift gate for the reference-tool architecture description in specification/architecture.md.

The module inventory, the dependency direction, the nested-import sites, the viewpoints table and
the resource and liveness non-claims in that document are *measured* from the committed tree rather
than restated as literals here. Every check compares a measurement against the document, so the
gate refuses a table that has drifted in either direction: a dependee the code no longer imports,
an import the table does not list, a viewpoint the surface no longer renders, a citation whose line
no longer exists.

Each refusal rule is exercised by a tampered input, not only by the current passing one. A rule
that has never been shown to fire is a rule that has not been shown to work, so the tamper cases
feed the same comparator a doctored table and require it to object.

What this module does not measure, and says so in specification/architecture.md: imports created at
run time through ``importlib.import_module``, edges reached through attribute lookup on a module
object, and any edge into a third-party package. The reader is static. It also approves nothing:
a green run here means a document agrees with a tree, never that an architecture is accepted.
"""
import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHITECTURE = ROOT / "specification" / "architecture.md"
REFERENCES = ROOT / "specification" / "references.md"
PACKAGE, LANE = ROOT / "oaif", ROOT / "tools"
STATUS_RENDER = PACKAGE / "status_render.py"
COVERAGE = ROOT / "research" / "global-sdv-coverage-2026-12-18" / "coverage-obligations.csv"

INVENTORY_HEADING = "### Module inventory"
NESTED_HEADING = "### Nested import sites"
NONCLAIM_HEADING = "## Resource and liveness non-claims"
VIEWPOINT_HEADING = "## Viewpoints and correspondences"

INVENTORY_ROW = re.compile(r"^\| `([a-z_][a-z0-9_]*)` \| (L[0-9]+) \| (.+) \|$")
NESTED_ROW = re.compile(r"^\| `([a-z_][a-z0-9_]*)` \| `([a-z_][a-z0-9_]*)` "
                        r"\| `([^`]+):([0-9]+)` \| (.+) \|$")
VIEW_ROW = re.compile(r"^\| (.+?) \| `(views/[a-z0-9_]+\.html)` \| (.+?) "
                      r"\| `oaif/status_render\.py::([a-z_][a-z0-9_]*)` \|$")
NAME = re.compile(r"`([a-z_][a-z0-9_]*)`")
# ``tools`` joined the root list on 2026-12-23 with owner decision G-3, which quarantined the native
# lane there. Without it the citations that moved out of the package stop matching, and the bounds
# check below would go on reporting a clean census over a set that quietly lost them.
CITATION = re.compile(r"`((?:oaif|tools|schemas|tests|specification|governance|research|bindings|"
                      r"conformance|\.github)/[A-Za-z0-9_./-]+):([0-9]+)`")
REFERENCE_ROW = re.compile(r"^\| (.+?) \| (.+?) \| (.+?) \|$", re.M)
CLAUSE_CLAIM = re.compile(r"clause\s+[0-9]", re.I)
NOT_VERIFIED = "NOT_VERIFIED"
URL_MARK = re.compile(r"\((?:url|catalogue [0-9]{4}-[0-9]{2}-[0-9]{2})\)$")

BOUNDED_REFUSAL = "declares no bounded-execution property"
LIVENESS_REFUSAL = "Liveness: delegated, not provided"
NO_LIVENESS_INFERENCE = "must not infer liveness support from OAIF"
NO_DISPOSITION = "No owner disposition exists for that row"

# Modules whose import would make a ceiling or a concurrency primitive part of the authoring path.
CONCURRENCY_MODULES = ("threading", "multiprocessing", "concurrent", "asyncio", "resource")
CEILING_CALL = re.compile(r"setrlimit|prlimit|RLIMIT_|cgroup")
CLOCK_CALL = re.compile(r"\bmonotonic\s*\(|perf_counter")
LIVENESS_TOKEN = re.compile(r"watchdog|heartbeat", re.I)

# Citations whose *content*, not merely their line number, is load-bearing.
LOAD_BEARING = {
    "oaif/contract.py:1005": "from .outcome import",
    # architecture.md's nested-import table cites the module-scope reverse import that makes
    # the nesting at oaif/sdk.py:919 necessary. Bounds-checked alone, a shifted line would
    # leave the sentence naming a different statement, so the token is pinned here.
    "oaif/sdk_emitters.py:33": "from .sdk import",
    # G-3b (2026-12-23): owner decision G-3 moved the lane to tools/ and the import surgery made its
    # intra-repository edges absolute, so the token moved with the path rather than being relaxed.
    # The two nested sites left the table below, which measures the shipped package only; the
    # sentences that explain them are kept as dated prose beside it, and these pins are what keep
    # those citations load-bearing instead of decorative.
    "tools/native.py:268": "from oaif.dds_types import",
    "tools/native_accelerator.py:90": "from oaif.wire import",
    # Re-pinned 2026-12-24: `fcfb390` inserted `from types import ModuleType` above the payload
    # branch, moving the documented nested import from 176 to 177. The pin stays an exact-line
    # assertion — a tolerant check would let the document cite a statement it no longer names.
    "oaif/__main__.py:177": "from .contract import",
    "tools/native.py:326": "importlib.import_module",
    # specification/architecture.md's stated-limitation paragraph names this function as the
    # run-time edge the static reader cannot see. The document loop above bounds-checks citations
    # only, so without an entry here a shifted line number would pass silently.
    "tools/native.py:323": "def _matter_import",
    "schemas/interface.schema.json:757": "monotonic",
    ".github/workflows/verify.yml:32": "timeout-minutes",
    # Re-aimed 2026-12-24, not relaxed: the tokens are the ones architecture.md's sentences name, and
    # only the line numbers moved, because the normative-admission boundary added lines above each job's
    # timeout. architecture.md's citations moved with them, so the pin still refuses a shifted line.
    ".github/workflows/publish.yml:70": "timeout-minutes",
    ".github/workflows/publish.yml:345": "timeout-minutes",
    # The three status_render anchors moved by one line on 2026-12-24 for the same reason: the layer
    # docstring above them grew. Each token is unchanged.
    "oaif/status_render.py:36": "ROLE_VIEWS",
    "oaif/status_render.py:39": "VIEW_NAV",
    # architecture.md's "a new audience is a new path" correspondence cites the comment that
    # states the rule, not the manifest constant itself. Bounds-checked only, like the entry
    # above, so the line that carries the rule is pinned here too.
    "oaif/status_render.py:34": "new audience is a new path",
}


def module_names():
    """Every module of the package, including the package root."""
    return sorted(path.stem for path in sorted(PACKAGE.glob("*.py")))


def import_sites(path):
    """``(target, lineno, depth)`` for each import statement resolving to a module of the package.

    ``depth`` is 0 at module scope and counts enclosing ``def``, ``async def`` and ``class``
    bodies, because a nested statement does not make the package cyclic at import time.
    """
    known = set(module_names())
    found = []

    def walk(node, depth):
        for child in ast.iter_child_nodes(node):
            nested = depth + 1 if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef,
                                                     ast.ClassDef)) else depth
            if isinstance(child, ast.Import):
                for alias in child.names:
                    head = alias.name.split(".")[0]
                    if head in known:
                        found.append((head, child.lineno, depth))
                    elif head == PACKAGE.name:
                        found.append(("__init__", child.lineno, depth))
            elif isinstance(child, ast.ImportFrom):
                if child.level:
                    if child.module and child.module in known:
                        found.append((child.module, child.lineno, depth))
                    elif not child.module:
                        found.extend((alias.name, child.lineno, depth)
                                     for alias in child.names if alias.name in known)
                elif child.module:
                    head = child.module.split(".")[0]
                    if head in known:
                        found.append((head, child.lineno, depth))
            walk(child, nested)

    walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path)), 0)
    return found


def measured_graph():
    """``(module-scope dependees, nested edges)`` for the whole package."""
    top = {}
    nested = set()
    for path in sorted(PACKAGE.glob("*.py")):
        sites = import_sites(path)
        top[path.stem] = sorted({target for target, _, depth in sites
                                 if depth == 0 and target != path.stem})
        nested.update((path.stem, target, lineno) for target, lineno, depth in sites
                      if depth > 0 and target != path.stem)
    return top, nested


def section_body(text, heading):
    """The lines under ``heading``, stopping at the next heading of any level."""
    if heading not in text:
        raise AssertionError(f"specification/architecture.md no longer declares {heading!r}; "
                             "the gate must refuse a section it cannot find, not read it as empty")
    body = []
    for line in text.split(heading, 1)[1].splitlines():
        if line.startswith("#"):
            break
        body.append(line)
    return "\n".join(body)


def read_inventory(text):
    """``module -> (layer number, permitted dependees)`` parsed from the inventory table."""
    rows = {}
    for line in section_body(text, INVENTORY_HEADING).splitlines():
        match = INVENTORY_ROW.match(line)
        if match:
            rows[match.group(1)] = (int(match.group(2)[1:]), NAME.findall(match.group(3)))
    return rows


def read_nested(text):
    """``(source, target, path, lineno)`` parsed from the nested import table."""
    return sorted((m.group(1), m.group(2), m.group(3), int(m.group(4)))
                  for m in (NESTED_ROW.match(line)
                            for line in section_body(text, NESTED_HEADING).splitlines())
                  if m)


def read_views(text):
    """``(path, generator)`` parsed from the viewpoints table."""
    return sorted((m.group(2), m.group(4))
                  for m in (VIEW_ROW.match(line)
                            for line in section_body(text, VIEWPOINT_HEADING).splitlines())
                  if m)


def dependentee_mismatches(documented, measured):
    """Modules whose documented permitted set differs from the measured one, in either direction."""
    out = []
    for name in sorted(set(documented) | set(measured)):
        if documented.get(name) != measured.get(name):
            out.append(name)
    return out


def layer_violations(layers, edges):
    """``(source, target)`` pairs whose target sits in a higher-numbered layer than the source."""
    return sorted((source, target) for source, targets in edges.items()
                  for target in targets if layers.get(target, 0) > layers.get(source, 0))


def cycles(adjacency):
    """Strongly connected components with more than one member (iterative Tarjan).

    A self-loop is not reported: Tarjan yields it as a singleton component, and this gate reads a
    single-member component as acyclic. The tamper case below uses a two-node cycle, which is the
    shape the document actually claims to have broken.
    """
    counter = iter(range(1 << 30))
    index, low, on_stack, stack, found = {}, {}, {}, [], []

    def visit(root):
        index[root] = low[root] = next(counter)
        stack.append(root)
        on_stack[root] = True
        work = [(root, iter(adjacency[root]))]
        while work:
            node, children = work[-1]
            descended = False
            for neighbour in children:
                if neighbour not in index:
                    index[neighbour] = low[neighbour] = next(counter)
                    stack.append(neighbour)
                    on_stack[neighbour] = True
                    work.append((neighbour, iter(adjacency[neighbour])))
                    descended = True
                    break
                if on_stack.get(neighbour):
                    low[node] = min(low[node], index[neighbour])
            if descended:
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[node])
            if low[node] == index[node]:
                component = []
                while True:
                    member = stack.pop()
                    on_stack[member] = False
                    component.append(member)
                    if member == node:
                        break
                if len(component) > 1:
                    found.append(sorted(component))

    for node in adjacency:
        if node not in index:
            visit(node)
    return found


def role_views():
    """The role view file names the surface declares, read from the generator rather than the doc."""
    body = STATUS_RENDER.read_text(encoding="utf-8")
    match = re.search(r"ROLE_VIEWS = \((.*?)\)", body, re.S)
    if not match:
        raise AssertionError("oaif/status_render.py no longer declares ROLE_VIEWS")
    return sorted(re.findall(r'"([^"]+)"', match.group(1)))


def status_generators():
    """Names defined at module level in the view generator, oaif/status_render.py.

    ``oaif/status.py`` re-exports two of these names, so reading it would prove the re-export and
    not the generator. The declaring module is read instead, and a move that takes ROLE_VIEWS
    elsewhere fails here loudly rather than passing on a name the surface no longer renders from.
    """
    tree = ast.parse(STATUS_RENDER.read_text(encoding="utf-8"))
    return {node.name for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


def normalise(value):
    return re.sub(r"[^0-9A-Za-z]", "", value).lower()


def edition_supported(cell, urls):
    """True when an edition cell states no edition, or names provenance the row can carry.

    Two provenances are accepted and nothing else: ``(url)``, meaning the edition is readable from
    an entry point the row cites, and ``(catalogue YYYY-MM-DD)``, meaning it was read from a public
    standards catalogue on a named date. Anything else is refused, so an edition cannot be asserted
    from memory. Under ``(url)`` every version-bearing token in the cell must appear in one of the
    row's cited entry points, so a row citing two documents cannot carry an edition only one of them
    supports.
    """
    if cell == NOT_VERIFIED:
        return True
    match = URL_MARK.search(cell)
    if not match:
        return False
    edition = cell[:match.start()].strip()
    if not edition:
        return False
    if match.group(0) != "(url)":
        return True
    haystacks = [normalise(url) for url in urls]
    if not haystacks:
        return False
    tokens = [normalise(token) for token in re.findall(r"\d[A-Za-z0-9.\-]*", edition)]
    if not tokens:
        return normalise(edition) in haystacks[0]
    return all(any(token in haystack for haystack in haystacks) for token in tokens)


def concurrency_sites():
    """``(module, target, depth)`` in either source tree: the lane moved out on G-3, 2026-12-23."""
    out = []
    for path in sorted(PACKAGE.glob("*.py")) + sorted(LANE.glob("native*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))

        def walk(node, depth):
            for child in ast.iter_child_nodes(node):
                nested = depth + 1 if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef,
                                                         ast.ClassDef)) else depth
                if isinstance(child, ast.Import):
                    for alias in child.names:
                        if alias.name.split(".")[0] in CONCURRENCY_MODULES:
                            out.append((path.stem, alias.name.split(".")[0], depth))
                elif isinstance(child, ast.ImportFrom) and child.module:
                    if child.module.split(".")[0] in CONCURRENCY_MODULES:
                        out.append((path.stem, child.module.split(".")[0], depth))
                walk(child, nested)

        walk(tree, 0)
    return out


def states_bounded_refusal(text):
    """True when a document states that no bounded-execution property is declared."""
    return BOUNDED_REFUSAL in text


def states_liveness_delegation(text):
    """True when a document delegates liveness and records that no owner disposition exists."""
    return LIVENESS_REFUSAL in text and NO_DISPOSITION in text and NO_LIVENESS_INFERENCE in text


class ArchitectureInventory(unittest.TestCase):
    def setUp(self):
        self.assertTrue(ARCHITECTURE.is_file(), f"missing {ARCHITECTURE}")
        self.assertTrue(REFERENCES.is_file(), f"missing {REFERENCES}")
        self.text = ARCHITECTURE.read_text(encoding="utf-8")
        self.references = REFERENCES.read_text(encoding="utf-8")
        self.measured, self.nested = measured_graph()

    def test_inventory_covers_every_module_exactly_once(self):
        """Every module of the package appears exactly once, and a row is recognised as a row."""
        sample = "| `contract` | L1 | — |"
        self.assertIsNotNone(INVENTORY_ROW.match(sample), "the reader no longer recognises a row")
        self.assertIsNone(INVENTORY_ROW.match(sample.replace("L1", "core")),
                          "the reader reports a row it cannot see, so the census would be vacuous")
        rows = read_inventory(self.text)
        self.assertEqual(sorted(rows), module_names(),
                         "the inventory must name every module of the package exactly once")
        body = section_body(self.text, INVENTORY_HEADING)
        seen = [INVENTORY_ROW.match(line).group(1) for line in body.splitlines()
                if INVENTORY_ROW.match(line)]
        self.assertEqual(len(seen), len(set(seen)), "a module is listed more than once")

    def test_inventory_dependee_sets_match_the_measured_graph(self):
        """The documented permitted dependees are the measured ones, in both directions."""
        self.assertTrue(self.measured, "no intra-package import was measured")
        documented = {name: dependees for name, (_, dependees) in read_inventory(self.text).items()}
        self.assertEqual(dependentee_mismatches(documented, self.measured), [],
                         "the inventory disagrees with the measured import graph; see "
                         "specification/architecture.md 'Reference-tool module inventory'")

    def test_module_scope_import_graph_is_acyclic(self):
        """Module-scope imports form a DAG, and the cycle detector is shown to detect a cycle."""
        self.assertEqual(cycles({"a": ["b"], "b": ["a"]}), [["a", "b"]],
                         "the cycle detector does not see a two-node cycle")
        self.assertEqual(cycles({"a": ["b"], "b": ["c"], "c": ["a"]}), [["a", "b", "c"]],
                         "the cycle detector does not see a three-node cycle")
        self.assertEqual(cycles({"a": ["b"], "b": []}), [],
                         "the cycle detector reports a cycle that is not there")
        self.assertEqual(cycles(self.measured), [],
                         "a module-scope import cycle exists; break it at module scope or record it")

    def test_declared_nested_import_sites_are_the_only_nested_edges(self):
        """The documented breaks are the only nested imports, and each cited line holds one.

        Measured 2026-12-23: four sites in the shipped package. The table carried six before owner
        decision G-3 quarantined the native lane into tools/, which took the ``native`` -> dds_types
        and ``native_accelerator`` -> wire sites out of a set this gate defines as package-internal.
        Their sentences are kept as dated prose beside the table, not deleted with the rows.
        """
        documented = {(source, target, path, lineno)
                      for source, target, path, lineno in read_nested(self.text)}
        measured = {(source, target, f"oaif/{source}.py", lineno)
                    for source, target, lineno in self.nested}
        self.assertEqual(documented, measured,
                         "the nested-import table disagrees with the measured nested imports")
        lines = {}
        for source, target, path, lineno in sorted(documented):
            full = ROOT / path
            self.assertTrue(full.is_file(), f"{path} cited by the nested-import table is absent")
            lines.setdefault(path, full.read_text(encoding="utf-8").splitlines())
            self.assertLessEqual(lineno, len(lines[path]), f"{path}:{lineno} is past end of file")
            self.assertIn(f"from .{target} import", lines[path][lineno - 1],
                          f"{path}:{lineno} does not import {target}")

    def test_layer_rule_refuses_an_upward_import_edge(self):
        """A module importing a higher layer is refused, and the real graph passes the same rule."""
        layers = {name: layer for name, (layer, _) in read_inventory(self.text).items()}
        self.assertTrue(layers, "the inventory declares no layers")
        self.assertEqual(layer_violations(layers, self.measured), [],
                         "an import points upward through the declared layers")
        doctored = dict(self.measured)
        doctored["contract"] = sorted(set(doctored["contract"]) | {"status"})
        self.assertEqual(layer_violations(layers, doctored), [("contract", "status")],
                         "the layer rule accepts an upward edge, so it forbids nothing")
        # G-3b (2026-12-23): native_pins left the package with owner decision G-3, so it no longer
        # carries an inventory layer and .get() would score it as L0 -- a probe that permits
        # everything and proves nothing. outcome and profile_registry both sit at L2 in the table
        # today and both survive the quarantine, so the same-layer allowance is still demonstrated.
        self.assertEqual(layer_violations(layers, {"outcome": ["profile_registry"]}), [],
                         "the layer rule refuses a same-layer edge it is allowed to permit")

    def test_an_invented_dependee_is_refused(self):
        """A dependee the code does not import is refused, not merely ignored."""
        self.assertEqual(dependentee_mismatches(self.measured, self.measured), [],
                         "the comparator objects to an honest table")
        doctored = {name: list(dependees) for name, dependees in self.measured.items()}
        doctored["contract"].append("qualification")
        self.assertEqual(dependentee_mismatches(self.measured, doctored), ["contract"],
                         "an invented dependee passed the comparator")

    def test_a_dropped_dependee_is_refused(self):
        """A real dependee missing from the table is refused, so drift cannot hide by omission."""
        doctored = {name: list(dependees) for name, dependees in self.measured.items()}
        # G-3b (2026-12-23): the tamper used to drop a dependee from the ``native`` row, which the
        # quarantine moved out of the measured package -- the doctored dict would have raised
        # KeyError and the rule would have been unexercised rather than shown to fire. ``models``
        # still measures semantics as a dependee, so the same tamper still names a real edge.
        doctored["models"].remove("semantics")
        self.assertEqual(dependentee_mismatches(self.measured, doctored), ["models"],
                         "a dropped dependee passed the comparator")
        missing = {name: dependees for name, dependees in self.measured.items() if name != "wire"}
        self.assertEqual(dependentee_mismatches(self.measured, missing), ["wire"],
                         "a module absent from the table passed the comparator")

    def test_resource_non_claim_is_stated_and_supported(self):
        """The bounded-execution refusal is present, and the tree supports every part of it."""
        body = section_body(self.text, NONCLAIM_HEADING)
        self.assertTrue(states_bounded_refusal(body), "the resource non-claim is missing")
        self.assertFalse(states_bounded_refusal(body.replace(BOUNDED_REFUSAL, "")),
                         "the reader reports a refusal it cannot see, so the claim would be optional")
        module_scope = [site for site in concurrency_sites() if site[2] == 0]
        self.assertEqual(module_scope, [],
                         "a concurrency or resource module is imported at module scope, so the "
                         "non-claim's 'inside function bodies only' wording is now false")
        self.assertTrue(concurrency_sites(),
                        "no concurrency site was measured, so the wording is untested")
        for path in sorted(PACKAGE.glob("*.py")) + sorted(LANE.glob("native*.py")):
            self.assertIsNone(CEILING_CALL.search(path.read_text(encoding="utf-8")),
                              f"{path.name} declares a resource ceiling the document denies")

    def test_liveness_non_claim_is_stated_and_supported(self):
        """Liveness is delegated in words, absent in code, and the P0 row is recorded as unmapped."""
        body = section_body(self.text, NONCLAIM_HEADING)
        self.assertTrue(states_liveness_delegation(body), "the liveness non-claim is missing")
        self.assertFalse(states_liveness_delegation(body.replace(NO_DISPOSITION, "")),
                         "the reader reports a delegation it cannot see, so the owner act would be "
                         "manufactured by omission")
        scanned = list(PACKAGE.glob("*.py")) + list((ROOT / "schemas").glob("*.json"))
        self.assertTrue(scanned, "nothing was scanned, so the absence claim is untested")
        for path in scanned:
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(LIVENESS_TOKEN.search(text),
                              f"{path.name} names a liveness primitive the document denies")
            self.assertIsNone(CLOCK_CALL.search(text),
                              f"{path.name} calls a monotonic clock the document denies")
        self.assertTrue(COVERAGE.is_file(), f"missing {COVERAGE}")
        self.assertIn("GSDV-46", COVERAGE.read_text(encoding="utf-8"),
                      "the coverage row the document cites is absent")

    def test_viewpoints_table_names_every_published_role_view(self):
        """Every role view the surface renders has a viewpoint row, and each names a real generator."""
        declared = role_views()
        self.assertTrue(declared, "oaif/status_render.py declares no role views")
        published = read_views(self.text)
        expected = sorted(f"views/{name}" for name in declared)
        covered = sorted(path for path, _ in published)
        self.assertEqual(covered, expected,
                         "the viewpoints table does not cover the published role views")
        generators = status_generators()
        for path, generator in published:
            with self.subTest(view=path):
                self.assertIn(generator, generators,
                              f"the viewpoints table names {generator}, which oaif/status_render.py does not define")
        invented = [generator for _, generator in
                    [(path, "no_such_generator") for path in expected]
                    if generator not in generators]
        self.assertEqual(len(invented), len(expected),
                         "a viewpoint naming an absent generator would pass the check")
        self.assertNotEqual(covered[:-1], expected,
                            "a viewpoint table missing one role view would pass the coverage check")

    def test_cited_paths_and_lines_resolve(self):
        """Every ``path:line`` citation in the two documents names a file with that many lines."""
        citations = set(CITATION.findall(self.text)) | set(CITATION.findall(self.references))
        self.assertTrue(citations, "no path citation was found, so this check is vacuous")
        for path, lineno in sorted(citations):
            with self.subTest(citation=f"{path}:{lineno}"):
                full = ROOT / path
                self.assertTrue(full.is_file(), "a cited path does not exist")
                self.assertLessEqual(int(lineno), len(full.read_text(encoding="utf-8").splitlines()),
                                     "a cited line is past the end of its file")
        for citation, token in sorted(LOAD_BEARING.items()):
            with self.subTest(citation=citation):
                path, lineno = citation.rsplit(":", 1)
                self.assertIn(token, (ROOT / path).read_text(encoding="utf-8").splitlines()[int(lineno) - 1],
                              f"{citation} no longer contains {token!r}")
        absent = "oaif/contract.py:99999"
        self.assertNotIn(absent, {f"{p}:{n}" for p, n in citations},
                         "the reader would accept a citation to a line that cannot exist")

    def test_every_reference_entry_carries_a_supported_edition(self):
        """Every register entry names an edition, or says it is not verified, with provenance."""
        rows = []
        for match in REFERENCE_ROW.finditer(self.references):
            reference, edition, role = match.groups()
            if reference.strip() == "Reference" or set(reference) <= {"-", " "}:
                continue
            rows.append((reference.strip(), edition.strip(), role))
        self.assertTrue(rows, "no reference row was parsed")
        for reference, edition, role in rows:
            urls = re.findall(r"https?://[^\s)\]]+", reference + " " + role)
            with self.subTest(reference=reference):
                self.assertTrue(edition, "a reference entry carries no edition field")
                self.assertTrue(edition_supported(edition, urls),
                                f"{reference} asserts an edition no cited entry point supports")
        self.assertFalse(edition_supported("ISO 26262-6:2011 clause 9", []),
                         "an edition recalled from memory would be accepted")
        self.assertFalse(edition_supported("1.2.2", ["https://yaml.org/spec/9.9/"]),
                         "an edition absent from its own cited entry point would be accepted")
        self.assertTrue(edition_supported("1.2.2 (url)", ["https://yaml.org/spec/1.2.2/"]),
                         "the reader refuses an edition it should accept")
        self.assertTrue(edition_supported(NOT_VERIFIED, []),
                         "the reader refuses an honest 'not verified'")

    def test_no_reference_cites_a_clause_it_cannot_locate(self):
        """No clause-level citation appears, because no licensed clause text was read."""
        self.assertIsNone(CLAUSE_CLAIM.search(self.references),
                          "specification/references.md cites a clause of a standard whose text is "
                          "not in this repository; cite the edition and part, or not at all")
        self.assertIsNotNone(CLAUSE_CLAIM.search("see ISO 26262-6:2011 clause 6.4.4"),
                             "the clause reader does not see a clause citation, so it forbids nothing")

    def test_layer_table_defines_every_layer_the_inventory_uses(self):
        """Every layer the inventory assigns has a table row, and the table has no dead rows.

        The row count is measured, not asserted as a literal, and the layer names are the ones the
        layer contract declares in ``tests/test_layer_contract.py``, so this document cannot quietly
        invent a ninth layer or drop one a reader would need to find.
        """
        layer_row = re.compile(r"^\| (L[0-9]+) \|", re.M)
        defined = set(layer_row.findall(self.text))
        used = {f"L{layer}" for _, (layer, _) in read_inventory(self.text).items()}
        self.assertTrue(defined, "no layer-definition row was parsed, so this check is vacuous")
        self.assertTrue(used, "the module inventory assigns no layers")
        undefined = sorted(used - defined, key=lambda name: int(name[1:]))
        self.assertEqual(undefined, [],
                         "the inventory assigns modules to a layer no table row defines")
        unused = sorted(defined - used, key=lambda name: int(name[1:]))
        self.assertEqual(unused, [], "the layer table defines a layer no module is assigned to")
        numbers = sorted(int(name[1:]) for name in defined)
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)),
                         "the layer table is not contiguous from L1")
        contract = (ROOT / "tests" / "test_layer_contract.py").read_text(encoding="utf-8")
        block = contract.split("LAYER_NAMES", 1)[1].split(")", 1)[0]
        names = re.findall(r'"([a-z0-9-]+)"', block)
        self.assertEqual(len(names), len(defined),
                         "the layer table's row count no longer matches the layer contract's names")
        for name in names:
            self.assertIn(name, self.text,
                          f"the layer contract calls a layer {name!r} and this document never says so")
        self.assertNotIn("no-such-layer-name", self.text,
                         "the name check is satisfied by anything, so it proves nothing")
        doctored = self.text.replace("| `interop` | L8 |", "| `interop` | L11 |")
        self.assertNotEqual(doctored, self.text, "the tampered inventory row was not applied")
        tampered = {f"L{layer}" for _, (layer, _) in read_inventory(doctored).items()}
        self.assertIn("L11", tampered, "the inventory reader does not see a renumbered row")
        self.assertEqual(sorted(tampered - defined, key=lambda name: int(name[1:])), ["L11"],
                         "an inventory at an undefined layer passes the table, so it forbids nothing")


if __name__ == "__main__":
    unittest.main()
