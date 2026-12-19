import unittest
import subprocess
import sys
import json
import re
from jsonschema import Draft202012Validator
from oaif.catalog import ALL_PROFILES, entries, summary, unqualified_entries
from oaif.contract import read_local_schema
from oaif.contract import ROOT,load
from oaif.wire import PROFILES,PROFILE_VERSION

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
                  "next_qualification_action", "publisher"}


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
        self.assertEqual(counts, {"remaining": 30, "implementation_backlog": 30,
                                  "qualification_backlog": 103, "executable_and_unqualified": 73})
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

    def test_completion_gate_and_schemas(self):
        for name in ("wire-plan.schema.json","model-plan.schema.json","native-plan.schema.json","binding-catalog.schema.json"):
            Draft202012Validator.check_schema(read_local_schema(name))
        r=summary()
        self.assertEqual(r["completion"],"BLOCKED")
        self.assertEqual(r["fully_qualified"],0)
        self.assertEqual(r["executable_slices"],len(ALL_PROFILES))
        self.assertEqual(len(summary(include_remaining=True)["remaining"]),r["planned_not_tested"])
        cmd=[sys.executable,"-m","oaif","binding-catalog","--require-complete"]
        run=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=10)
        self.assertEqual(run.returncode,2,run.stderr)
        self.assertEqual(json.loads(run.stdout)["completion"],"BLOCKED")
