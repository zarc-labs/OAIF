import unittest
import subprocess
import sys
import json
import ast
import re
from collections import Counter
from jsonschema import Draft202012Validator
from oaif.catalog import (ABSENCE_REFUTED, ALL_PROFILES, DEVICE_BASES, EVIDENCE_BASES,
                          NOT_ASSESSED_BY_REFERENCE_TOOL, QUALIFIED_BY_DECISION, QUALIFIED_STATES,
                          entries, evidence_counts, qualification_counts, summary,
                          unqualified_entries)
from oaif.contract import read_local_schema
from oaif.contract import ROOT,load
from oaif.wire import PROFILE_VERSION
# The slice modules and the leaf, for the boundary assertions in CatalogChecks below: the claim is
# that the catalogue reads the tables from the leaf and that each table keeps one home, which needs
# both sides of that binding in hand.
from oaif import models, profile_registry, wire
from tools import native

# A qualification entry is a next action, not a technology description. These three patterns are
# the failure modes the register actually showed: one generic sentence copied across the wire
# rows, SDK and licence facts parked where an action should be, and a stub shorter than the gap
# it is supposed to close.
LICENCE_VOCABULARY = re.compile(
    r"\b(MIT|Apache(?:-2\.0)?|GPL-\d[\w.]*|LGPL-[\d.]+|MPL-[\d.]+|BSD|EPL[\d.]*|SPDX)\b"
    r"|licen[cs]e|test-only", re.I)
ACTION_VERB = re.compile(
    r"\b(qualif\w*|broaden\w*|obtain\w*|add|implement\w*|validat\w*|verif\w*|exercis\w*|extend\w*"
    r"|pin|record\w*|address\w*|identify\w*|generat\w*|confirm\w*|assess\w*|run|build\w*|writ\w*"
    r"|re-?check\w*|publish\w*|adopt\w*|port\w*|carry|compar\w*|resolv\w*|complet\w*|support\w*"
    r"|expose\w*|declar\w*|enforc\w*|check\w*|measur\w*|import\w*|export\w*|connect\w*|configur\w*"
    r"|instal\w*|deriv\w*|split|merge|test\w*|cover\w*|re-?run|provide|develop|deploy|integrat\w*"
    r"|migrat\w*|replace|expand\w*|strengthen|harden|automat\w*)\b", re.I)
PLACEHOLDER = re.compile(
    r"^(tbd|todo|n/?a|none|null|pending|later|unknown|not applicable|see scope|see)\b", re.I)
MIN_ACTION_CHARS = 40
BACKLOG_FIELDS = {"id", "name", "layer", "state", "exercise_kind", "executable_slice",
                  "evidence_basis", "qualification_state",
                  "next_qualification_action", "publisher"}

# --- the absence-refutation cross-check -------------------------------------------------------
# A slice whose runtime-facing claim is the recorded refusal of a dependency the runner does NOT
# have proves that no device was reached; it does not exercise a device capability, and it turns red
# exactly where that runtime is installed. The register declares that basis per row. The scan below
# reads the shipped slice code instead of trusting the declaration, and the gate demands the two
# agree in both directions: an undeclared absence pin fails, and an absence label with no pinned
# refusal behind it fails too.
MISSING_DEPENDENCY = re.compile(
    r"No module named|cannot import name|cannot open shared object file|dlopen|DynamicLibNotFoundError")
# The native lane split into per-technology modules for 3.0.0, so the scan reads every one of them.
# Listing only the facade would shrink this gate to the slices that stay there while still reporting
# itself as covering the whole pinned surface.
#
# Anti-vacuity pin (lane G-3b, 2026-12-23). Owner decision G-3 quarantined the lane into tools/, and
# while the glob below named oaif/ it returned an EMPTY tuple: the absence-refutation scan walked two
# modules and the gate would have reported every native ABSENCE_REFUTED row as an unbacked label -- or
# as nothing at all -- while still printing a census. The set is therefore read from the destination
# root and pinned by cardinality before use, and slice_source() names the root each member lives in.
NATIVE_SLICE_MODULE_COUNT = 22
SLICE_MODULES = tuple(sorted(q.stem for q in (ROOT / "tools").glob("native*.py"))) + ("wire", "models")
if len(SLICE_MODULES) != NATIVE_SLICE_MODULE_COUNT + 2:
    raise RuntimeError(f"the slice census is {len(SLICE_MODULES)} modules, not the pinned "
                       f"{NATIVE_SLICE_MODULE_COUNT + 2}: {SLICE_MODULES}; the absence-refutation scan "
                       "below walks that set, so a mismatch means it measures nothing")


def slice_source(module):
    """The source text of one scanned module, from the root that carries it since G-3."""
    return (ROOT / ("tools" if module.startswith("native") else "oaif") / f"{module}.py").read_text(
        encoding="utf-8")


def _module_functions(tree):
    """Function name -> (node, direct callees), plus the module's own string constants.

    Also returns the profile literals a table dispatches to each function, since a ceremony table
    routes a slice to its exchange by key rather than by a call that names it.
    """
    funcs = {f.name: f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef)}
    callees = {name: {n.func.id for n in ast.walk(f)
                      if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
               for name, f in funcs.items()}
    consts = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    consts[target.id] = node.value.value
    tables = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and isinstance(key.value, str) \
                        and isinstance(value, ast.Name) and value.id in funcs:
                    tables.setdefault(value.id, set()).add(key.value)
    return funcs, callees, consts, tables


def _pins_absence(fn, consts):
    """True when this function records a refusal whose text is that of a missing dependency."""
    for node in ast.walk(fn):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and MISSING_DEPENDENCY.search(node.value):
            return True
        if isinstance(node, ast.Name) and node.id in consts \
                and MISSING_DEPENDENCY.search(consts[node.id]):
            return True
    return False


def absence_pinned_rows(rows):
    """Catalog IDs whose slice implementation pins a missing-dependency refusal.

    A pin is attributed to the row whose profile literal appears in the pinning function itself or
    in any transitive caller of it, which is how the CUDA and ROCm helper exchanges and the Matter
    probe block reach their public slice entry points.
    """
    by_profile = {e["profile"]: e["id"] for e in rows if e["profile"]}
    found = set()
    for module in SLICE_MODULES:
        funcs, callees, consts, tables = _module_functions(
            ast.parse(slice_source(module)))
        callers = {name: set() for name in funcs}
        for name, invoked in callees.items():
            for target in invoked & set(funcs):
                callers[target].add(name)
        for name, fn in funcs.items():
            if not _pins_absence(fn, consts):
                continue
            seen, queue = set(), [name]
            while queue:
                current = queue.pop()
                if current in seen:
                    continue
                seen.add(current)
                for literal in (n.value for n in ast.walk(funcs[current])
                                if isinstance(n, ast.Constant) and isinstance(n.value, str)):
                    if literal in by_profile:
                        found.add(by_profile[literal])
                queue.extend(callers[current] - seen)
            # A ceremony table routes by key, so the by-name caller walk above cannot see that
            # _matter_exchange is reached from matter_tlv_u32. Attribute a table-dispatched pin to
            # the row whose profile is its key, but only when some function body spells that literal,
            # which is the call site that actually reaches the exchange. An orphan table entry with no
            # slice naming its profile credits nothing.
            for literal in tables.get(name, ()):
                if literal in by_profile and any(
                        any(node.value == literal for node in ast.walk(body)
                            if isinstance(node, ast.Constant)) for body in funcs.values()):
                    found.add(by_profile[literal])
    return found


def _catalog_import_targets():
    """Every sibling module ``oaif/catalog.py`` binds, by the package name it resolves to.

    Read from the source rather than from the module object so an import hidden inside a function
    body counts too: the boundary this guards is about what the catalogue may reach, and a deferred
    import reaches it just the same.
    """
    tree = ast.parse((ROOT / "oaif" / "catalog.py").read_text(encoding="utf-8"))
    targets = set()
    for node in ast.walk(tree):
        # After owner decision G-3 the lane the catalogue must not reach lives outside the package, so
        # a reader that collects only package-relative and ``oaif.*`` bindings is blind to the one
        # route it would now take. ``tools.*`` bindings are collected under their dotted name.
        if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module == "tools":
            targets.update(f"tools.{alias.name}" for alias in node.names)
        elif isinstance(node, ast.Import) and any(
                alias.name == "tools" or alias.name.startswith("tools.") for alias in node.names):
            targets.update(".".join(alias.name.split(".")[1:]) or "tools"
                           for alias in node.names
                           if alias.name.split(".")[0] == "tools")
        elif isinstance(node, ast.ImportFrom) and node.level == 1:
            if node.module:
                targets.add(node.module.split(".")[0])
            else:
                # ``from . import wire`` binds the sibling under its own name.
                targets.update(alias.name for alias in node.names)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "oaif" or alias.name.startswith("oaif."):
                    rest = alias.name.split(".")[1:]
                    if rest:
                        targets.add(rest[0])
    return targets


# The three modules whose tables the catalogue used to import directly, and the probe that proves the
# registry leaf needs none of them. ``oaif/profile_registry.py`` is only a boundary if it loads while
# the execution modules are unreachable, so the probe refuses them through a meta-path finder instead
# of trusting an import order that a later edit could change.
#
# Owner decision G-3 (2026-12-23) quarantined the ``native`` lane out of the package into tools/, so
# the bare stem names no module of ``oaif/`` any more. It stays as the historical name of the
# boundary, and the destination's dotted name joins the set: the catalogue may not reach the lane in
# either spelling, and a refusal that names only a departed module forbids nothing. The reader below
# was widened over the same commit so that ``tools`` binding is actually measured rather than hoped.
_EXECUTION_MODULES = frozenset(("wire", "models", "native", "tools.native"))
# Owner decision G-3 (2026-12-23) moved the ``native`` lane out of the package into tools/, so the
# stem above matches no importable module of oaif/ any more. It stays as the historical name of the
# boundary and is joined by the destination root's own record: the catalog may not reach the lane in
# either spelling, and a guard that refuses only a departed module forbids nothing.
_LANE_ROOT_MODULES = frozenset(("tools.native", "tools.native_pins"))
_LEAF_ISOLATION_PROBE = '''
import json
import sys

BLOCKED = ("oaif.wire", "oaif.models", "oaif.catalog", "tools.native", "tools.native_pins")


class _RefuseExecutionModules:
    def find_spec(self, name, path=None, target=None):
        if name in BLOCKED:
            raise ImportError("oaif.profile_registry reached " + name)
        return None


sys.meta_path.insert(0, _RefuseExecutionModules())
import oaif.profile_registry as registry
print(json.dumps({
    "sizes": {kind: len(group) for kind, group in registry.PROFILE_GROUPS.items()},
    "all": [[name, kind] for name, kind in registry.ALL_PROFILES.items()],
    "version": registry.PROFILE_VERSION,
    "reached": sorted(name for name in BLOCKED if name in sys.modules),
}))
'''


def _leaf_without_execution_modules():
    """Load the registry leaf in a fresh interpreter that refuses the slice modules outright."""
    run = subprocess.run([sys.executable, "-c", _LEAF_ISOLATION_PROBE], cwd=ROOT,
                         capture_output=True, text=True, timeout=120)
    if run.returncode != 0:
        raise AssertionError("the registry leaf does not load without the slice modules:\n" + run.stderr)
    parsed = json.loads(run.stdout.strip())
    if not isinstance(parsed, dict):
        raise AssertionError("the leaf isolation probe returned no registry view")
    return parsed


class QualificationBacklog(unittest.TestCase):
    """The two backlog partitions ``oaif.catalog.summary`` publishes stay honest and separate.

    ``remaining`` historically listed only the rows with no executable slice, so a caller that
    read it as "work still outstanding" saw 30 of 103 unqualified entries. The split keeps that
    key and adds both named partitions; this suite pins the partition sizes and the rule that a
    qualification row carries a real next action rather than a repeated stub.
    """

    def setUp(self):
        self.rows = entries()
        self.report = summary(include_remaining=True)

    def test_remaining_keeps_its_meaning_and_the_partitions_are_added(self):
        planned = [e for e in self.rows if e["state"] == "PLANNED_NOT_TESTED"]
        executable = [e for e in self.rows if e["state"] == "EXECUTABLE_SLICE"]
        self.assertEqual(self.report["remaining"], self.report["implementation_backlog"],
                         "remaining changed meaning; the CLI dispatch and the published register "
                         "describe it as the targets with no executable slice")
        counts = self.report["backlog_partition_counts"]
        self.assertEqual(sorted(counts), sorted(("remaining", "implementation_backlog",
                                                 "qualification_backlog", "executable_and_unqualified")))
        self.assertEqual(counts["remaining"], len(planned))
        self.assertEqual(counts["implementation_backlog"], len(planned))
        self.assertEqual(counts["qualification_backlog"], len(self.rows))
        self.assertEqual(counts["executable_and_unqualified"], len(executable))
        # The audited current values: a merged slice moves them, and the derived prose snapshot in
        # governance/verification.md plus bindings/README.md moves with it or test_spec_claims fails.
        self.assertEqual(counts, {"remaining": 47, "implementation_backlog": 47,
                                  "qualification_backlog": 120, "executable_and_unqualified": 73})
        self.assertEqual(counts["implementation_backlog"] + counts["executable_and_unqualified"],
                         counts["qualification_backlog"])

    def test_partitions_select_the_expected_rows(self):
        unqualified = unqualified_entries(self.rows)
        self.assertEqual(len(unqualified), len(self.rows),
                         "a catalog state now records an approved qualification; the empty "
                         "QUALIFIED_STATES set, the prose and the release gate need re-reading")
        planned = [e["id"] for e in self.rows if e["state"] == "PLANNED_NOT_TESTED"]
        self.assertEqual([r["id"] for r in self.report["implementation_backlog"]], planned,
                         "the implementation backlog no longer follows the register's own order")
        self.assertEqual([r["id"] for r in self.report["qualification_backlog"]],
                         [e["id"] for e in unqualified],
                         "the qualification backlog no longer follows the register's own order")
        self.assertEqual(self.report["unqualified_ids"], sorted(e["id"] for e in unqualified))
        for name in ("remaining", "implementation_backlog", "qualification_backlog"):
            with self.subTest(partition=name):
                rows = self.report[name]
                self.assertEqual(len(rows), len({r["id"] for r in rows}),
                                 f"{name} repeats an entry")
                for r in rows:
                    self.assertEqual(sorted(r), sorted(BACKLOG_FIELDS),
                                     f"{name} rows changed shape; bindings/README.md and the CLI "
                                     "print the action fields this partition carries")
                    self.assertTrue(r["next_qualification_action"].strip())
                    self.assertTrue(r["publisher"].startswith("https://"))
                    self.assertEqual(r["executable_slice"], r["state"] == "EXECUTABLE_SLICE")
                    self.assertEqual(r["name"], {e["id"]: e["name"] for e in self.rows}[r["id"]])
        self.assertEqual([r["id"] for r in self.report["implementation_backlog"]
                          if r["executable_slice"]], [])
        self.assertEqual([r["id"] for r in self.report["remaining"] if r["executable_slice"]], [])

    def test_every_unqualified_entry_states_a_concrete_next_action(self):
        actions = []
        for e in self.rows:
            with self.subTest(entry=e["id"]):
                action = e["qualification"].strip()
                self.assertTrue(action, f"{e['id']} states no next qualification action")
                self.assertGreaterEqual(len(action), MIN_ACTION_CHARS,
                                        f"{e['id']} next action is shorter than the gap it names: "
                                        f"{action!r}")
                self.assertIsNone(PLACEHOLDER.search(action),
                                  f"{e['id']} next action starts with a placeholder: {action!r}")
                self.assertIsNone(LICENCE_VOCABULARY.search(action),
                                  f"{e['id']} parks a licence or test-only fact in the next action; "
                                  f"that belongs in scope, which is where the register records it: "
                                  f"{action!r}")
                items = [s for s in re.split(r"[,;]", action) if len(s.strip()) >= 3]
                self.assertTrue(ACTION_VERB.search(action) or len(items) >= 2,
                                f"{e['id']} names neither an action nor two concrete items to "
                                f"close: {action!r}")
                actions.append(action)
        self.assertEqual(len(actions), len(self.rows))
        repeated = sorted({a for a in actions if actions.count(a) > 1})
        self.assertEqual(repeated, [],
                         f"{len(repeated)} entries share one next action verbatim, which makes the "
                         f"qualification backlog a stub instead of a plan: {repeated[:3]}")

    def test_qualification_partition_survives_the_cli(self):
        cmd = [sys.executable, "-m", "oaif", "binding-catalog", "--remaining"]
        run = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        published = json.loads(run.stdout)
        self.assertEqual(published["backlog_partition_counts"],
                         self.report["backlog_partition_counts"])
        self.assertEqual(len(published["qualification_backlog"]),
                         self.report["backlog_partition_counts"]["qualification_backlog"])
        self.assertEqual(published["remaining"], published["implementation_backlog"])


class CatalogChecks(unittest.TestCase):
    def test_catalog_exact_executable_coverage(self):
        entries=load(ROOT/"bindings/catalog.json")["entries"]
        self.assertEqual(len({e["id"] for e in entries}),len(entries))
        self.assertEqual({e["profile"] for e in entries if e["state"]=="EXECUTABLE_SLICE"},set(ALL_PROFILES))
        self.assertEqual(len([e for e in entries if e["state"]=="EXECUTABLE_SLICE"]),len(ALL_PROFILES))
        for e in entries:
            with self.subTest(id=e["id"]):
                self.assertTrue(e["reference"].startswith("https://"))
                self.assertTrue(e["regions"] and e["scope"] and e["qualification"])
                if e["state"]=="EXECUTABLE_SLICE":
                    self.assertEqual(e["profile_version"],PROFILE_VERSION)
                    self.assertEqual(e["exercise_kind"],ALL_PROFILES[e["profile"]])
                else:
                    self.assertIsNone(e["exercise_kind"])
                    self.assertEqual(e["state"],"PLANNED_NOT_TESTED")
                    self.assertIsNone(e["profile"])
                    self.assertIsNone(e["profile_version"])
        # --- the dependency direction itself (OAIF-QA-007) --------------------------------------
        # Which modules the catalogue may read is part of the claim above, not a style preference:
        # the register is reported from registry tables, and this module runs no slice. Three separate
        # readings, because each breaks on its own -- this module's imports, the leaf loaded while the
        # slice modules are unreachable at all, and the single home the tables share.
        targets = _catalog_import_targets()
        self.assertEqual(sorted(targets & _EXECUTION_MODULES), [],
                         "oaif/catalog.py reaches a slice module again; the tables it reports against "
                         "live in the registry leaf oaif/profile_registry.py")
        self.assertIn("profile_registry", targets,
                      "oaif/catalog.py no longer reads the registry from the leaf")
        isolated = _leaf_without_execution_modules()
        self.assertEqual(isolated["reached"], [],
                         "the registry leaf pulled in a slice module it is meant to stand without")
        self.assertEqual(isolated["sizes"], {"WIRE": len(wire.PROFILES), "MODEL": len(models.PROFILES),
                                             "NATIVE": len(native.PROFILES)},
                         "the registry the leaf publishes on its own is not the registry the slices carry")
        self.assertEqual(isolated["all"], [[name, kind] for name, kind in ALL_PROFILES.items()],
                         "the flattened registry changes once the slice modules are out of the process; "
                         "the name order is published, so it is part of the agreement")
        self.assertEqual(isolated["version"], PROFILE_VERSION,
                         "the leaf no longer derives the candidate identity from the same authority")
        # One home per table. The slice modules keep the attribute names their callers and schema
        # cross-checks resolve, bound to this leaf's objects rather than to a second copy.
        self.assertIs(wire.PROFILES, profile_registry.WIRE_PROFILES)
        self.assertIs(models.PROFILES, profile_registry.MODEL_PROFILES)
        self.assertIs(native.PROFILES, profile_registry.NATIVE_PROFILES)
        # The tables still name what the schemas that enumerate them name, in the same order: this is
        # what the published vocabulary projections are built from, so the move has to preserve it.
        for schema, table in (("wire-plan.schema.json", profile_registry.WIRE_PROFILES),
                              ("model-plan.schema.json", profile_registry.MODEL_PROFILES),
                              ("native-plan.schema.json", profile_registry.NATIVE_PROFILES)):
            self.assertEqual(read_local_schema(schema)["properties"]["profile"]["enum"], list(table),
                             f"{schema} and the registry leaf no longer name the same profiles in order")

    def test_completion_gate_and_schemas(self):
        for name in ("wire-plan.schema.json","model-plan.schema.json","native-plan.schema.json","binding-catalog.schema.json"):
            Draft202012Validator.check_schema(read_local_schema(name))
        r=summary()
        derived=qualification_counts(entries())
        self.assertEqual(r["completion"],derived["completion"],
                         "the published completion gate no longer follows the register's own "
                         "qualification states")
        self.assertEqual(r["fully_qualified"],derived["fully_qualified"],
                         "fully_qualified stopped being the count of rows that record a decision-"
                         "backed qualification")
        self.assertEqual(r["qualification"],NOT_ASSESSED_BY_REFERENCE_TOOL,
                         "a row now records a qualification state the published register does not "
                         "name, so the aggregate label needs re-reading")
        self.assertEqual(r["executable_slices"],len(ALL_PROFILES))
        self.assertEqual(len(summary(include_remaining=True)["remaining"]),r["planned_not_tested"])
        cmd=[sys.executable,"-m","oaif","binding-catalog","--require-complete"]
        run=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=10)
        self.assertEqual(run.returncode,2,run.stderr)
        self.assertEqual(json.loads(run.stdout)["completion"],"BLOCKED")


class QualificationIsDerived(unittest.TestCase):
    """``fully_qualified`` is a measurement of the register, not a restated constant.

    The audited defect was a literal ``0`` beside an empty ``QUALIFIED_STATES`` set: no evidence
    could move the number and nothing could break it, so the gate read as a safety property while
    being unfalsifiable. These checks pin the derivation instead, and prove it can move in both
    directions by handing the derivation a register that differs from the authored one.
    """

    def test_fully_qualified_counts_rows_that_record_a_decision(self):
        rows = entries()
        census = qualification_counts(rows)
        self.assertEqual(census["fully_qualified"],
                         len([e for e in rows if e["qualification_state"] in QUALIFIED_STATES]))
        self.assertEqual(census["qualified_ids"],
                         sorted(e["id"] for e in rows
                                if e["qualification_state"] in QUALIFIED_STATES))
        # The measured value at this revision, stated as a measurement of the register: every row
        # records NOT_ASSESSED_BY_REFERENCE_TOOL, so nothing is qualified and the gate stays blocked.
        self.assertEqual({e["qualification_state"] for e in rows}, {NOT_ASSESSED_BY_REFERENCE_TOOL})
        self.assertEqual(census["fully_qualified"], 0)
        self.assertEqual(census["completion"], "BLOCKED")

    def test_recording_a_qualification_moves_the_number_and_completion_still_needs_every_row(self):
        rows = entries()
        moved = [dict(e) for e in rows]
        moved[0]["qualification_state"] = QUALIFIED_BY_DECISION
        moved[0]["qualification_decision"] = "OAIF-200-DEC-0001"
        census = qualification_counts(moved)
        self.assertEqual(census["fully_qualified"], 1,
                         "a row that records an approved qualification failed to move the count, "
                         "which is the tautology this gate exists to prevent")
        self.assertEqual(census["qualified_ids"], [moved[0]["id"]])
        self.assertEqual(census["completion"], "BLOCKED",
                         "one qualified target cannot lift the global completion gate")
        for row in moved:
            row["qualification_state"] = QUALIFIED_BY_DECISION
            row["qualification_decision"] = "OAIF-200-DEC-0001"
        self.assertEqual(qualification_counts(moved),
                         {"fully_qualified": len(moved),
                          "qualified_ids": sorted(e["id"] for e in moved),
                          "completion": "COMPLETE"},
                         "the gate refuses to rise even when every row carries a decision record, "
                         "which would make it a floor no evidence can reach")

    def test_unqualified_partition_reads_the_state_and_the_decision_together(self):
        rows = entries()
        self.assertEqual([e["id"] for e in unqualified_entries(rows)], [e["id"] for e in rows],
                         "a row now records a decision-backed qualification; the backlog, the prose "
                         "and the release gate need re-reading")
        claimed = [dict(e, qualification_state=QUALIFIED_BY_DECISION) for e in rows]
        self.assertEqual([e["id"] for e in unqualified_entries(claimed)], [e["id"] for e in rows],
                         "a claimed qualification without its decision identifier was counted as "
                         "approved")
        recorded = [dict(e, qualification_state=QUALIFIED_BY_DECISION,
                         qualification_decision="OAIF-200-DEC-0001") for e in rows]
        self.assertEqual(unqualified_entries(recorded), [],
                         "a decision record on every row still leaves the whole register in the "
                         "qualification backlog, which makes the gate unfalsifiable in the other "
                         "direction")

    def test_schema_refuses_a_claimed_qualification_without_its_decision(self):
        schema = read_local_schema("binding-catalog.schema.json")
        draft = load(ROOT / "bindings/catalog.json")
        authored = json.dumps(draft, sort_keys=True)
        slice_id = next(e["id"] for e in draft["entries"] if e["state"] == "EXECUTABLE_SLICE")
        planned_id = next(e["id"] for e in draft["entries"]
                          if e["state"] == "PLANNED_NOT_TESTED")

        def candidate(entry_id, **fields):
            doc = json.loads(authored)
            doc["entries"] = [dict(e, **fields) if e["id"] == entry_id else e
                              for e in doc["entries"]]
            return doc

        errors = Draft202012Validator(schema).iter_errors
        self.assertEqual(list(errors(json.loads(authored))), [],
                         "the authored register no longer validates against its own schema")
        cases = (
            ("executable row claiming a decision record",
             candidate(slice_id, qualification_state=QUALIFIED_BY_DECISION)),
            ("claim with an empty decision identifier",
             candidate(slice_id, qualification_state=QUALIFIED_BY_DECISION,
                       qualification_decision="")),
            ("planned row claiming a qualification",
             candidate(planned_id, qualification_state=QUALIFIED_BY_DECISION)),
            ("state outside the closed set",
             candidate(slice_id, qualification_state="SELF_DECLARED_QUALIFIED")),
            ("decision identifier beside an unqualified state",
             candidate(slice_id, qualification_decision="OAIF-200-DEC-0001")),
            ("evidence basis outside the closed set",
             candidate(slice_id, evidence_basis="PROBABLY_RAN_SOMETHING")),
            ("executable row with no evidence basis",
             candidate(slice_id, evidence_basis="NO_SLICE_RECORDED")),
            ("planned row with an exercised evidence basis",
             candidate(planned_id, evidence_basis="HOST_BINDING_ONLY")))
        for label, doc in cases:
            with self.subTest(case=label):
                self.assertTrue(list(errors(doc)), f"{label} was accepted by the register schema")


class EvidenceBasis(unittest.TestCase):
    """Each row states what its recorded proof establishes; the label is read back off the code.

    Two accelerator host-binding slices were shipped as ``EXECUTABLE_SLICE`` while their measured
    evidence is that no CUDA or ROCm runtime could be found: they pass only where the hardware is
    absent and turn red on qualified hardware. ``evidence_basis`` separates an exercised capability
    from an absence-refutation, and the gate below cross-checks the declaration against the refusal
    text the shipped slice code actually pins, so a label cannot be asserted away in either
    direction.
    """

    def setUp(self):
        self.rows = entries()
        self.report = summary()

    def test_every_executable_slice_declares_an_evidence_basis(self):
        executable = [e for e in self.rows if e["state"] == "EXECUTABLE_SLICE"]
        self.assertEqual(len(executable), len(ALL_PROFILES))
        for e in self.rows:
            with self.subTest(entry=e["id"]):
                self.assertIn(e["evidence_basis"], EVIDENCE_BASES)
                if e["state"] == "EXECUTABLE_SLICE":
                    self.assertNotEqual(e["evidence_basis"], "NO_SLICE_RECORDED")
                else:
                    self.assertEqual(e["evidence_basis"], "NO_SLICE_RECORDED")
        census = evidence_counts(self.rows)
        self.assertEqual(self.report["evidence_basis_counts"], census["evidence_basis_counts"])
        self.assertEqual(sum(census["evidence_basis_counts"].values()), len(self.rows),
                         "the evidence basis census stopped covering every catalogued target")
        self.assertEqual(census["evidence_basis_counts"],
                         {k: Counter(e["evidence_basis"] for e in self.rows).get(k, 0) for k in EVIDENCE_BASES})
        self.assertEqual(self.report["absence_refuted_slices"],
                         len([e for e in self.rows if e["evidence_basis"] == ABSENCE_REFUTED]))
        self.assertEqual(self.report["absence_refuted_ids"],
                         sorted(e["id"] for e in self.rows if e["evidence_basis"] == ABSENCE_REFUTED))
        self.assertEqual(self.report["device_exercised_slices"],
                         len([e for e in self.rows if e["evidence_basis"] in DEVICE_BASES]))

    def test_absence_label_agrees_both_ways_with_the_pinned_refusal(self):
        declared = {e["id"] for e in self.rows if e["evidence_basis"] == ABSENCE_REFUTED}
        pinned = absence_pinned_rows(self.rows)
        self.assertTrue(pinned,
                        "the scan found no missing-dependency refusal anywhere in the slice modules, "
                        "which means it is measuring nothing rather than the register being clean")
        self.assertEqual(declared - pinned, set(),
                         f"{sorted(declared - pinned)} declare an absence-refutation that the shipped "
                         "slice code does not pin, so the label is asserted rather than measured")
        self.assertEqual(pinned - declared, set(),
                         f"{sorted(pinned - declared)} pin a refusal whose text is that of a missing "
                         "dependency, so their proof is the absence of that runtime and the row must "
                         "say so instead of reading as an exercised capability")

    def test_no_row_claiming_a_device_exercise_is_proved_by_absence(self):
        pinned = absence_pinned_rows(self.rows)
        self.assertTrue(pinned, "the scan found nothing, so this gate would pass vacuously")

        def conflicts(rows):
            return sorted({e["id"] for e in rows if e["evidence_basis"] in DEVICE_BASES} & pinned)

        self.assertEqual(conflicts(self.rows), [],
                         "a row claims DEVICE_EXERCISED while its shipped code proves only that a "
                         "dependency was absent")
        for e in self.rows:
            if e["evidence_basis"] in DEVICE_BASES:
                with self.subTest(entry=e["id"]):
                    self.assertFalse(re.search(r"\bno (device|accelerator|adapter|hardware)\b",
                                               e["scope"], re.I),
                                     f"{e['id']} claims DEVICE_EXERCISED while its own scope states "
                                     "that no device was reached")
        # A live control on the control: relabel the three absence-pinned rows as device exercises
        # and the same predicate must report all three, so the empty result above is a measurement.
        forged = [dict(e, evidence_basis="DEVICE_EXERCISED") if e["id"] in pinned else dict(e)
                  for e in self.rows]
        self.assertEqual(conflicts(forged), sorted(pinned))
        self.assertEqual(self.report["device_exercised_slices"], 0,
                         "the register now claims a device exercise; each one needs a real qualified "
                         "environment and the prose in bindings/README.md restates this count")
        self.assertEqual(sorted(pinned), ["CUDA", "MATTER", "ROCM"])

    def test_absence_refuted_rows_state_their_environment_precondition_in_prose(self):
        for e in [r for r in self.rows if r["evidence_basis"] == ABSENCE_REFUTED]:
            with self.subTest(entry=e["id"]):
                self.assertTrue(
                    re.search(r"no \w[\w ]{0,40}(library|runtime|driver|installed|present)|"
                              r"absen\w+|refusals? (?:\w+ )*(?:is|are) the measurement",
                              e["scope"] + e["qualification"], re.I),
                    f"{e['id']} is labelled ABSENCE_REFUTED but neither its scope nor its next "
                    "action names the dependency whose absence the proof rests on")


if __name__ == "__main__":
    unittest.main()
