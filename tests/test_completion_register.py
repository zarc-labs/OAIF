"""Anti-inflation gate for the master completion register.

Mission section 20 requires one machine-readable authoritative register with fifteen named fields
per record, and section 22 requires the dashboard's numbers to be derived from it rather than typed
beside it. Those two sentences are why this module exists. The failure it exists to prevent is a
register that reads as progress because it was written by hand: numbers that stay green while the
repository behind them changes, and external blockers recorded as achievements.

So most of what follows is tamper-driven. Each refusal is shown firing against a forged overlay
handed to the builder in memory, because an absence check that passes on a document nobody tried
to falsify proves nothing about the check. The counting rules are compared with the authorities
they derive from -- ``specification/requirements.md``, ``bindings/catalog.json``, the research
coverage register, the saved mission directive, ``governance/release-gates.json`` and the test tree
-- recomputed here independently, so a figure cannot be pinned to whatever the last run printed.

Reporting only. Nothing here admits a release, qualifies a binding or assesses a runtime;
``governance/release-gates.json`` holds those decisions and the register cannot edit it.
"""
import csv
import json
import collections
import re
import unittest
from unittest import mock

from oaif import __version__ as AUTHORITY
from oaif import catalog, digest_index, models, register, semantics, tck
from oaif.contract import MAX_BYTES, InvalidContract, ROOT, load

REQUIREMENTS = ROOT / "specification" / "requirements.md"
CATALOG = ROOT / "bindings" / "catalog.json"
COVERAGE = ROOT / "research" / "global-sdv-coverage-2026-12-18" / "coverage-obligations.csv"
GATES = ROOT / "governance" / "release-gates.json"
# Read from the module that owns it, so the register and this check cannot each keep a copy of a
# filename: tests/test_version_authority.py refuses a test module that spells the candidate version
# into a path, and the mission document's name carries it.
MISSION = ROOT / register.MISSION_DOC
RECORD = ROOT / "governance" / "completion-register.json"
DASHBOARD = ROOT / "governance" / "completion-dashboard.md"
PLAN = ROOT / register.PLAN_DOC
OVERLAY = ROOT / "governance" / "register-overlay.json"
CELL = re.compile(r"^\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|"
                  r"\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|")
FINDING = re.compile(r"^(OAIF-\d{3}):\s*$", re.M)
BULLET = re.compile(r"^- (.+)$", re.M)


def committed_overlay() -> dict:
    return json.loads(OVERLAY.read_bytes().decode("utf-8"))


def tamper(cls: str, **fields) -> dict:
    """Rebuild with one class's default rewritten, in memory only.

    The patched document still passes through ``register.validate_overlay``, which is the point: a
    forgery that bypassed the validation it is meant to trip would make every refusal below a test
    of the mock rather than of the gate.
    """
    overlay = committed_overlay()
    overlay.setdefault("records", {}).setdefault(cls, {}).setdefault("_default", {}).update(fields)
    with mock.patch.object(register, "overlay_document", return_value=overlay):
        return register.build()


def rows_of(record: dict, cls: str) -> list:
    return [row for row in record["rows"] if row["record_class"] == cls]


def mission_section(number: int) -> str:
    text = MISSION.read_text(encoding="utf-8")
    head = re.search(rf"^## {number}\. .*$", text, re.M)
    following = re.search(r"^## \d+\. ", text[head.end():], re.M)
    end = head.end() + (following.start() if following else len(text) - head.end())
    return text[head.end():end]


def authority_counts() -> dict:
    """Each class's row count, recounted from the files that state it.

    Deliberately not ``register.derived_rows``: an expectation that calls the code under test would
    agree with it whatever the code did.
    """
    catalog = load(CATALOG)["entries"]
    with COVERAGE.open(encoding="utf-8", newline="") as handle:
        obligations = list(csv.DictReader(handle))
    return {
        "requirement": len(re.findall(r"^\|\s*(OAIF2-\d{3})\s*\|",
                                      REQUIREMENTS.read_text(encoding="utf-8"), re.M)),
        "research_obligation": len(obligations),
        "technology_target": len(catalog),
        "binding": sum(1 for e in catalog if e["state"] == "EXECUTABLE_SLICE"),
        "language_sdk": len(BULLET.findall(mission_section(11).split("Support:")[0])),
        "interface_capability": len(BULLET.findall(mission_section(6))),
        "review_finding": len(FINDING.findall(mission_section(4))),
        "verification_activity": len(BULLET.findall(mission_section(18))),
        "qualification_obligation": len(load(GATES)["gates"]),
    }


class CompletionRegisterTests(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        # One build for the read-only assertions; each tamper test builds its own.
        self.record = register.build()

    def test_register_identity_follows_the_version_authority(self):
        """The register's format derives from the version authority, never from a literal."""
        self.assertEqual(self.record["format"], f"oaif.completion-register/{AUTHORITY}")
        self.assertEqual(self.record["profile_version"], AUTHORITY)
        source = (ROOT / "oaif" / "register.py").read_text(encoding="utf-8")
        self.assertIn('FORMAT = f"oaif.completion-register/{PROFILE_VERSION}"', source)
        self.assertNotIn(f'"oaif.completion-register/{AUTHORITY}"', source)
        self.assertEqual(register.RECORD_DOC, "governance/completion-register.json")

    def test_every_mandated_field_and_class_is_present(self):
        """Section 20's fifteen fields and nine record classes, on every row."""
        self.assertEqual(self.record["fields"], list(register.FIELDS))
        self.assertEqual(self.record["record_classes"], list(register.RECORD_CLASSES))
        for row in self.record["rows"]:
            with self.subTest(row=row["id"]):
                self.assertFalse(set(register.FIELDS) - set(row),
                                 f"{row['id']} lacks {sorted(set(register.FIELDS) - set(row))}")
                self.assertIn(row["record_class"], register.RECORD_CLASSES)
                # A next action is required of outstanding work, not of finished work; requiring it
                # everywhere would push the register to invent one for a closed obligation.
                outstanding = row["implementation_status"] in ("NOT_IMPLEMENTED",
                                                               "PARTIALLY_IMPLEMENTED")
                if outstanding or row["external_blockers"]:
                    self.assertTrue(row["next_action"].strip(),
                                    f"{row['id']} is unfinished and names no next action")
                for field in ("id", "title", "source", "implementation_status",
                              "integration_status", "verification_status",
                              "qualification_status", "acceptance_criteria"):
                    self.assertTrue(str(row[field]).strip(), f"{row['id']}.{field} is empty")
                # A next action and a citation are required of outstanding work and of claimed
                # work, not of a row nobody has started; demanding evidence from an obligation with
                # no implementation yet would push the register to invent a pointer.
                claimed = row["implementation_status"] != "NOT_IMPLEMENTED"
                if claimed:
                    self.assertTrue(row["evidence"], f"{row['id']} claims progress with no evidence")

    def test_register_size_is_measured_not_remembered(self):
        """Each class has exactly as many rows as the authority generating it declares.

        The expectation is recounted from those files in this test, so a new requirement, catalog
        entry, coverage obligation or mission bullet must arrive together with its register row.
        """
        expected = authority_counts()
        actual = {cls: len(rows_of(self.record, cls)) for cls in register.RECORD_CLASSES}
        self.assertEqual(actual, expected,
                         "the register no longer mirrors the authorities it derives from")
        self.assertEqual(self.record["counts"]["total"], sum(expected.values()))

    def test_planned_targets_are_never_counted_as_implemented(self):
        """Mission section 5: an untested catalog entry is not an implementation.

        This is the specific inflation the register could otherwise lend itself to. 47 planned
        targets sit in the same table as 73 executable slices, and a count that treated the catalog
        as uniform would report 120 implemented technologies.
        """
        catalog = load(CATALOG)["entries"]
        planned = {f"TARGET-{e['id']}" for e in catalog if e["state"] != "EXECUTABLE_SLICE"}
        self.assertEqual(len(planned), 47)
        for row in rows_of(self.record, "technology_target"):
            with self.subTest(row=row["id"]):
                if row["id"] in planned:
                    self.assertEqual(row["implementation_status"], "NOT_IMPLEMENTED")
                    self.assertEqual(row["verification_status"], "NOT_RUN")
                    self.assertTrue(row["next_action"].strip())
                else:
                    self.assertNotEqual(row["implementation_status"], "NOT_IMPLEMENTED")

    def test_no_row_reaches_a_completion_state_by_being_unmapped(self):
        """The default is the lowest true state, so silence cannot read as success.

        With every overlay disposition removed, each row must fall back to what its own derived
        evidence supports. A row defaulting to IMPLEMENTED with no artifact behind it is exactly
        the optimistic document section 21 warns against.
        """
        stripped = {"format": "oaif.register-overlay/0",
                    "records": {cls: {"_default": {}} for cls in register.RECORD_CLASSES}}
        with mock.patch.object(register, "overlay_document", return_value=stripped):
            bare = register.build()
        self.assertEqual(len(bare["rows"]), self.record["counts"]["total"])
        for row in bare["rows"]:
            with self.subTest(row=row["id"]):
                self.assertIn(row["implementation_status"],
                              ("NOT_IMPLEMENTED", "PARTIALLY_IMPLEMENTED", "IMPLEMENTED"))
                self.assertNotEqual(row["integration_status"], "INTEGRATED",
                                    f"{row['id']} integrates itself with no overlay claim")
                self.assertNotEqual(row["verification_status"], "SOFTWARE_VERIFIED")
                self.assertEqual(row["evidence_level"], "")
        self.assertEqual(bare["counts"]["integrated"], 0)
        self.assertEqual(bare["counts"]["software_verified"], 0)

    def test_a_row_naming_a_blocker_is_excluded_from_every_count(self):
        """Section 20: an external blocker is not a successful implementation.

        Asserted as a delta, not as an absolute. The register derives blockers from the coverage
        dispositions now, so 46 research rows already name one on an untouched tree; a test that
        read "no row names a blocker" as its baseline would fail for the right reason and be
        "fixed" into asserting nothing.
        """
        requirement_rows = authority_counts()["requirement"]
        base = self.record["counts"]
        free_implemented = [r for r in self.record["rows"] if r["record_class"] == "requirement"
                            and not r["external_blockers"]
                            and r["implementation_status"] in register.IMPLEMENTED_SET]
        blocked = tamper("requirement", external_blockers=["PHYSICAL_HARDWARE_REQUIRED"])
        with self.subTest(case="excluded from the tallies"):
            self.assertEqual(blocked["counts"]["rows_with_blockers"],
                             base["rows_with_blockers"] + requirement_rows)
            self.assertEqual(blocked["counts"]["implemented"],
                             base["implemented"] - len(free_implemented))
            self.assertEqual(
                blocked["counts"]["external_blockers"]["PHYSICAL_HARDWARE_REQUIRED"],
                base["external_blockers"]["PHYSICAL_HARDWARE_REQUIRED"] + requirement_rows)
            self.assertTrue(free_implemented,
                            "no requirement row counts as implemented, so the exclusion above is "
                            "vacuous and this gate no longer tests what it names")
        with self.subTest(case="refused while also claiming completion"):
            with self.assertRaises(InvalidContract) as caught:
                tamper("requirement", external_blockers=["PHYSICAL_HARDWARE_REQUIRED"],
                       implementation_status="INTEGRATED")
            self.assertIn("external blocker is not a successful implementation",
                          str(caught.exception))
        with self.subTest(case="refused while also qualified"):
            with self.assertRaises(InvalidContract) as caught:
                tamper("qualification_obligation", external_blockers=["PHYSICAL_HARDWARE_REQUIRED"],
                       qualification_status="QUALIFIED")
            self.assertIn("qualified while naming", str(caught.exception))

    def test_register_refuses_a_self_granted_independent_verification(self):
        """Nothing in this repository can certify its own independent verification."""
        with self.assertRaises(InvalidContract) as caught:
            tamper("binding", verification_status="INDEPENDENTLY_VERIFIED")
        self.assertIn("no authority to grant it", str(caught.exception))

    def test_register_refuses_an_unattributed_external_evidence_rung(self):
        """A rung above the third belongs to a party outside this repository."""
        with self.assertRaises(InvalidContract) as caught:
            tamper("binding", evidence_level="INDEPENDENT_IMPLEMENTATION_VERIFIED")
        self.assertIn("without naming who reached it", str(caught.exception))
        named = tamper("binding", evidence_level="INDEPENDENT_IMPLEMENTATION_VERIFIED",
                       evidence_provenance="An independent implementation, named and dated")
        self.assertTrue(all(row["evidence_provenance"] == "An independent implementation, named and dated"
                            for row in rows_of(named, "binding")))

    def test_register_refuses_a_forged_vocabulary(self):
        """States, blockers, domains and field names outside the mandated sets are refused."""
        cases = [
            ("requirement", {"implementation_status": "MOSTLY_DONE"}, "outside the state vocabulary"),
            ("requirement", {"integration_status": "DONE"}, "outside"),
            ("requirement", {"qualification_status": "SHIPPED"}, "outside"),
            ("requirement", {"external_blockers": ["BUSY_THIS_QUARTER"]}, "outside the section 20"),
            ("requirement", {"domain": "Whatever"}, "does not render"),
            ("requirement", {"owner_note": "fine now"}, "fields outside section 20"),
        ]
        for cls, fields, reason in cases:
            with self.subTest(case=reason):
                with self.assertRaises(InvalidContract) as caught:
                    tamper(cls, **fields)
                self.assertIn(reason, str(caught.exception))

    def test_register_refuses_an_evidence_pointer_that_leaves_the_tree(self):
        """A citation must resolve, or the register is a list of claims about nothing."""
        with self.subTest(case="undefined test"):
            with self.assertRaises(InvalidContract) as caught:
                tamper("binding", evidence=["test_this_was_never_written"])
            self.assertIn("no test module defines", str(caught.exception))
        with self.subTest(case="absent file"):
            with self.assertRaises(InvalidContract) as caught:
                tamper("binding", evidence=["oaif/this_module_does_not_exist.py"])
            self.assertIn("is not in the tree", str(caught.exception))
        with self.subTest(case="absent implementation"):
            with self.assertRaises(InvalidContract) as caught:
                tamper("binding", implementation_location=["oaif/absent.py"])
            self.assertIn("is not in the tree", str(caught.exception))

    def test_overlay_cannot_redefine_an_authority(self):
        """Identity, title and source stay derived, so the register has one definition of each."""
        for field, value in (("title", "Everything done"), ("source", "my_memory.json"),
                             ("record_class", "requirement")):
            with self.subTest(field=field):
                with self.assertRaises(InvalidContract) as caught:
                    tamper("requirement", **{field: value})
                self.assertIn(field, str(caught.exception))
        with self.subTest(case="a class the mission never named"):
            overlay = committed_overlay()
            overlay["records"]["marketing"] = {"_default": {}}
            with mock.patch.object(register, "overlay_document", return_value=overlay):
                with self.assertRaises(InvalidContract) as caught:
                    register.build()
            self.assertIn("outside section 20", str(caught.exception))
        with self.subTest(case="a class left silent"):
            overlay = committed_overlay()
            del overlay["records"]["binding"]
            with mock.patch.object(register, "overlay_document", return_value=overlay):
                with self.assertRaises(InvalidContract) as caught:
                    register.build()
            self.assertIn("explicit _default", str(caught.exception))

    def test_overlay_dispositions_cannot_orphan_a_removed_requirement(self):
        """A disposition for a row nothing derives is a claim attached to no obligation."""
        overlay = committed_overlay()
        overlay["records"]["requirement"]["OAIF2-999"] = {"implementation_status": "IMPLEMENTED"}
        with mock.patch.object(register, "overlay_document", return_value=overlay):
            with self.assertRaises(InvalidContract) as caught:
                register.build()
        self.assertIn("no longer", str(caught.exception))

    def test_register_refuses_a_derivation_map_that_stopped_pointing(self):
        """A hand-written domain map must track the ids it indexes.

        LAYER_DOMAIN, TARGET_DOMAIN, REQUIREMENT_DOMAIN and GSDV_DOMAIN key off generated ids. If
        one drifts, the affected row silently moves to its default domain, which reads as a
        completed migration rather than as a mapping that lost its target.
        """
        catalog = load(CATALOG)["entries"]
        for case, attribute, value, reason in (
            ("layer", "LAYER_DOMAIN", {k: v for k, v in register.LAYER_DOMAIN.items()
                                       if k != "industrial"}, "no dashboard domain"),
            ("target", "TARGET_DOMAIN", dict(register.TARGET_DOMAIN,
                                             NOT_A_TARGET="Automotive platforms"),
             "catalog ids that do not exist"),
            ("requirement", "REQUIREMENT_DOMAIN", dict(register.REQUIREMENT_DOMAIN,
                                                       **{"OAIF2-999": "AI"}),
             "requirement ids that requirements.md does not define"),
            ("csv tag", "GSDV_DOMAIN", {k: v for k, v in register.GSDV_DOMAIN.items()
                                        if k != "core"}, "no dashboard domain"),
            ("exercise table", "LOOP_EXERCISE", {"models.NOPE": "models.plan("},
             "which this module cannot read"),
            ("exercise call", "LOOP_EXERCISE", {"models.PROFILES": "models.nosuchprojection("},
             "which no committed test module does"),
        ):
            with self.subTest(case=case):
                with mock.patch.object(register, attribute, value):
                    with self.assertRaises(InvalidContract) as caught:
                        register.build()
                self.assertIn(reason, str(caught.exception))
        with self.subTest(case="a projection table the catalog never registered"):
            with mock.patch.dict(models.PROFILES, {"not_a_catalog_profile": ("property", "text",
                                                                            False, "drift")}):
                with self.assertRaises(InvalidContract) as caught:
                    register.build()
            self.assertIn("the catalog does not register", str(caught.exception))
        with self.subTest(case="a catalog layer the map never learned"):
            widened = dict(register.LAYER_DOMAIN)
            del widened["robotics"]
            with mock.patch.object(register, "LAYER_DOMAIN", widened):
                with self.assertRaises(InvalidContract) as caught:
                    register.build()
            self.assertIn("no dashboard domain", str(caught.exception))

    def test_dashboard_numbers_are_the_register_counts(self):
        """Section 22: the dashboard is a rendering, so its cells must equal the register."""
        text = DASHBOARD.read_text(encoding="utf-8")
        rendered = {}
        for line in text.splitlines():
            hit = CELL.match(line)
            if hit and hit.group(1).strip() in register.DOMAINS:
                rendered[hit.group(1).strip()] = [int(x) for x in hit.groups()[1:]]
        self.assertEqual(sorted(rendered), sorted(register.DOMAINS),
                         "the dashboard renders a different domain set than the register defines")
        for domain, cells in rendered.items():
            source = self.record["by_domain"][domain]
            with self.subTest(domain=domain):
                self.assertEqual(cells, [source["total_applicable"], source["implemented"],
                                         source["integrated"], source["software_verified"],
                                         source["independently_verified"],
                                         source["hardware_qualified"], source["external_blockers"],
                                         source["remaining"]])
        self.assertNotIn("TBD", text)

    def test_no_dashboard_domain_is_empty(self):
        """An empty domain reads as nothing outstanding, which is the opposite of true.

        Section 22 lets the domain list grow; this stops it from growing into columns nothing maps
        to, which would hide obligations instead of reporting them.
        """
        vacant = [d for d in register.DOMAINS
                  if not any(r["domain"] == d for r in self.record["rows"])]
        self.assertEqual(vacant, [], f"no obligation maps to {vacant}")
        self.assertEqual(sorted({c for c in register.RECORD_CLASSES
                                 if not any(r["record_class"] == c for r in self.record["rows"])}), [])

    def test_register_commits_and_round_trips_without_drift(self):
        """The committed register and dashboard equal what the tree derives right now."""
        self.assertTrue(RECORD.is_file(), f"{register.RECORD_DOC} was never generated")
        record = register.verify()
        self.assertEqual(json.loads(RECORD.read_bytes().decode("utf-8"))["counts"], record["counts"])
        self.assertEqual(RECORD.read_bytes(), register.serialise(record))
        self.assertEqual(DASHBOARD.read_text(encoding="utf-8"), register.dashboard(record))

    def test_drifted_register_is_refused(self):
        """Positive control for the check above: the gate sees a hand-edited number."""
        with self.subTest(case="forged counts in the committed file"):
            forged = register.hydrate(json.loads(RECORD.read_bytes().decode("utf-8")))
            forged["counts"]["implemented"] += 40
            self.assertNotEqual(register.serialise(forged), RECORD.read_bytes(),
                                "rewriting a count left the file unchanged, so the comparison "
                                "below is inert")
            with mock.patch.object(register, "build", return_value=forged):
                with self.assertRaises(InvalidContract) as caught:
                    register.verify()
            self.assertIn("has drifted", str(caught.exception))
        with self.subTest(case="register never generated"):
            with mock.patch.object(register, "RECORD_DOC", "governance/absent-register.json"):
                with self.assertRaises(InvalidContract) as caught:
                    register.verify()
            self.assertIn("is not committed", str(caught.exception))
        with self.subTest(case="write refused over uncommitted tracked changes"):
            with mock.patch.object(register.subprocess, "run",
                                   return_value=mock.Mock(stdout=" M specification/core.md\n")):
                with self.assertRaises(InvalidContract) as caught:
                    register.write()
            self.assertIn("uncommitted tracked", str(caught.exception))

    def test_evidence_ladder_stays_independent_of_completion_states(self):
        """Section 18: never promote evidence automatically between the seven rungs.

        A row can sit at a high implementation state with no declared rung, which is what keeps the
        ladder a report about who verified something rather than a restatement of whether it was
        built. If the two columns ever became a bijection, the ladder would be decoration.
        """
        levels = self.record["counts"]["evidence_levels"]
        self.assertEqual(sum(levels.values()), self.record["counts"]["total"])
        self.assertEqual(list(levels)[:len(register.EVIDENCE_LEVELS)], list(register.EVIDENCE_LEVELS))
        self.assertGreater(levels["UNDECLARED"], 0,
                           "every row now carries a rung, so the ladder stopped being a choice")
        self.assertEqual(levels["INDEPENDENT_IMPLEMENTATION_VERIFIED"], 0)
        self.assertEqual(levels["PHYSICAL_HARDWARE_QUALIFIED"], 0)
        self.assertEqual(levels["INDEPENDENTLY_APPROVED"], 0)

    def test_technology_domains_come_from_the_catalog(self):
        """Target domains are the catalog's own layers, so a renamed layer cannot mislabel work."""
        catalog = load(CATALOG)["entries"]
        self.assertEqual({e["layer"] for e in catalog}, set(register.LAYER_DOMAIN))
        self.assertTrue(set(register.TARGET_DOMAIN) <= {e["id"] for e in catalog})
        for row in rows_of(self.record, "technology_target"):
            entry = next(e for e in catalog if e["id"] == row["technology_target"])
            expected = register.TARGET_DOMAIN.get(entry["id"], register.LAYER_DOMAIN[entry["layer"]])
            with self.subTest(row=row["id"]):
                self.assertEqual(row["domain"], expected)

    def test_coverage_dispositions_are_recorded_and_carry_their_consequences(self):
        """Section 10: every coverage row carries a recorded disposition, and the register reads it.

        Mission section 10 was satisfied on 2026-12-20, so this gate moved with the evidence rather
        than ahead of it: it now refuses a row that lost its disposition, a verb outside the
        vocabulary, a rejection without a reason, a deferral that names nobody, and the blockers a
        disposition brackets, which must reach the row that counts against completion.
        """
        with COVERAGE.open(encoding="utf-8", newline="") as handle:
            statuses = {row["id"]: row["status"] for row in csv.DictReader(handle)}
        self.assertEqual(len(statuses), authority_counts()["research_obligation"])
        rows = {row["id"]: row for row in rows_of(self.record, "research_obligation")}
        self.assertEqual(sorted(rows), sorted(statuses))
        disposed = set()
        for gid, row in rows.items():
            with self.subTest(row=gid):
                self.assertTrue(row["acceptance_criteria"].strip(),
                                f"{gid} carries no acceptance evidence from the CSV")
                self.assertTrue(row["requirement_reference"],
                                f"{gid} maps to no obligation it could satisfy")
                verb, blockers, _ = register.disposition(statuses[gid], gid)
                self.assertEqual(row["disposition"], verb)
                self.assertEqual(row["external_blockers"], sorted(blockers))
                self.assertEqual(row["next_action"], register.DISPOSITION_ACTION[verb])
                self.assertIn(f"{register.DISPOSITIONS_DOC}#{gid}", row["evidence"])
                # A disposition is a judgement about what to do, never a claim that it was done.
                self.assertEqual(row["implementation_status"], "NOT_IMPLEMENTED")
                self.assertEqual(row["verification_status"], "NOT_RUN")
                disposed.add(verb)
        self.assertEqual(disposed, set(register.DISPOSITIONS),
                         "the coverage register no longer exercises every recorded disposition, so "
                         "the mapping from verb to next action is partly untested")
        # Pinned, not derived from the same loop: the agent that recorded these dispositions left its
        # own census in dispositions.md section 6, and a register that silently reclassified a row
        # would otherwise keep passing while the written record became false.
        census = collections.Counter(row["disposition"] for row in rows.values())
        self.assertEqual(
            dict(census),
            {"MAPPED_TO_EXISTING": 5, "REFINE_EXISTING": 31, "NEW_REQUIREMENT": 21,
             "REJECTED_JUSTIFIED": 1, "DEFERRED_NEEDS_EVIDENCE": 22},
            "the disposition census in research/global-sdv-coverage-2026-12-18/dispositions.md "
            "section 6 no longer matches the register")
        self.assertEqual(
            [row["id"] for row in rows.values()
             if row["disposition"] == "MAPPED_TO_EXISTING" and row["external_blockers"]],
            [], "a row already covered by an existing obligation names nothing owed outside the repo")
        victim = rows[sorted(rows)[0]]
        original = statuses[victim["id"]]
        pristine = register.coverage_obligations()

        def with_status(status):
            """A copy of the real register whose one victim row lost, or faked, its disposition."""
            tampered = [dict(row) for row in pristine]
            hit = 0
            for row in tampered:
                if row["id"].strip() == victim["id"]:
                    row["status"] = status
                    hit += 1
            self.assertEqual(hit, 1, f"{victim['id']} is not exactly one coverage row")
            return tampered

        for case, status, expected in (
            ("positive control", original, ""),
            ("undispositioned", "PROPOSED_REVIEW_ONLY", "still reads PROPOSED_REVIEW_ONLY"),
            ("invented verb", "RECORDED_MOSTLY_FINE", "the coverage register uses"),
            ("empty token", "RECORDED_REFINE_EXISTING[]", "empty token"),
            ("unknown token", "RECORDED_REFINE_EXISTING[SOMETHING_ELSE]",
             "neither a section 21 blocker nor a recorded rejection reason"),
            ("reasonless rejection", "RECORDED_REJECTED_JUSTIFIED", "rejected without a reason"),
            ("ownerless deferral", "RECORDED_DEFERRED_NEEDS_EVIDENCE",
             "defers to evidence while naming nothing"),
        ):
            with self.subTest(case=case):
                # return_value, not side_effect: a list passed as side_effect makes the mock yield
                # one row per call, so the second build would iterate a dict's keys and the refusal
                # below would fire for the wrong reason.
                with mock.patch.object(register, "coverage_obligations",
                                       return_value=with_status(status)):
                    if not expected:
                        register.build()
                        continue
                    with self.assertRaises(InvalidContract) as caught:
                        register.build()
                self.assertIn(expected, str(caught.exception))
        mutated = with_status("RECORDED_MAPPED_TO_EXISTING")
        self.assertEqual([a["id"] for a, b in zip(pristine, mutated) if a != b], [victim["id"]],
                         "the substitution was not surgical, so a refusal below could be another "
                         "row's rather than the tampered one")

    def test_binding_rows_carry_their_own_exercise_evidence(self):
        """A binding is only as verified as the modules that actually reach its profile.

        Two readings are pinned here because only one of them is obvious. A module that spells a
        profile id is easy to credit; a module that plans every member of a table by iterating it is
        easy to miss, and a register that missed it would report an exercised slice as a gap. The
        second half is measured, not assumed: with the loop rule removed, exactly one catalog
        profile reads as unexercised, and with it restored that profile names the module that walks
        the table holding it.

        The profile is counted, never spelled. This module is part of the tree the census walks, so
        a profile id written here would become the exercise evidence the assertion looks for.
        """
        exercising = register.profile_tests(register.test_sources())
        self.assertEqual(sorted(exercising),
                         sorted(e["profile"] for e in load(CATALOG)["entries"] if e["profile"]))
        with mock.patch.object(register, "LOOP_EXERCISE", {}):
            naming_only = register.profile_tests(register.test_sources())
        unnamed = sorted(profile for profile, hits in naming_only.items() if not hits)
        self.assertEqual(len(unnamed), 1,
                         f"more than one profile is reached only through a table loop: {unnamed}")
        self.assertTrue(exercising[unnamed[0]],
                        "the loop rule did not credit the module that iterates the table")
        credited = exercising[unnamed[0]]
        self.assertEqual(len(credited), 1, f"the loop-credited profile has {len(credited)} modules")
        walker = (ROOT / credited[0]).read_text(encoding="utf-8")
        self.assertIn(register.LOOP_EXERCISE["models.PROFILES"], walker,
                      "the credited module never calls the projection the loop variable feeds")
        unexercised = sorted(profile for profile, hits in exercising.items() if not hits)
        self.assertEqual(unexercised, [],
                         f"a binding reports as exercised with no module reaching it: {unexercised}")
        for row in rows_of(self.record, "binding"):
            profile = row["id"].removeprefix("BINDING-")
            with self.subTest(row=row["id"]):
                self.assertEqual([e for e in row["evidence"] if e.startswith("tests/")],
                                 exercising[profile])
                self.assertEqual(row["verification_status"],
                                 "PARTIALLY_VERIFIED" if exercising[profile] else "NOT_RUN")
        # The per-binding exception the overlay once carried existed for the gap this measurement
        # retracted, so an overlay that still named one would be asserting a finding it cannot show.
        self.assertEqual({key for key in committed_overlay()["records"]["binding"]
                          if key != "_default"}, set())

    def test_register_summary_is_a_work_list_not_a_tally(self):
        """The CLI's default view must show outstanding rows and refuse an unknown filter."""
        outstanding = register.summary(self.record)
        self.assertLess(len(outstanding), self.record["counts"]["total"])
        self.assertEqual(len(register.summary(self.record, outstanding_only=False)),
                         self.record["counts"]["total"])
        self.assertTrue(all("NOT_IMPLEMENTED" in line or "PARTIALLY_IMPLEMENTED" in line
                            for line in outstanding))
        robotics = [r for r in self.record["rows"] if r["domain"] == "Robotics"]
        self.assertEqual(len(register.summary(self.record, domain="Robotics")),
                         sum(1 for r in robotics if r["implementation_status"] in
                             ("NOT_IMPLEMENTED", "PARTIALLY_IMPLEMENTED")),
                         "the domain filter does not agree with the rows in that domain")
        self.assertEqual(len(register.summary(self.record, status="NOT_IMPLEMENTED")),
                         self.record["counts"]["implementation_status"]["NOT_IMPLEMENTED"])
        for bad in ("Nope", "ALMOST"):
            with self.subTest(filter=bad):
                with self.assertRaises(InvalidContract):
                    register.summary(self.record, domain=bad)
        with self.assertRaises(InvalidContract):
            register.summary(self.record, status="ALMOST")

    def test_gate_reports_every_acceptance_criterion(self):
        """Section 21's bullet list IS the gate's key set, and the counts are its own rows.

        The criteria are counted from the mission text rather than from this module: an added
        twelfth bullet has to fail here until the gate grows one, because a gate that quietly
        dropped a criterion would keep reporting the remaining ten as the whole of it.
        """
        self.assertEqual(len(BULLET.findall(mission_section(21))),
                         len(register.ACCEPTANCE_CRITERIA),
                         "the acceptance gate no longer has one key per section 21 bullet")
        for row in self.record["rows"]:
            gate = row["acceptance_gate"]
            with self.subTest(row=row["id"]):
                self.assertEqual(list(gate["criteria"]), list(register.ACCEPTANCE_CRITERIA))
                for verdict in gate["criteria"].values():
                    self.assertTrue(verdict.startswith(register.GATE_VERDICTS), verdict)
                self.assertEqual(gate["open"], sorted(
                    key for key, verdict in gate["criteria"].items()
                    if not verdict.startswith(("SATISFIED", "NOT_APPLICABLE"))))
                self.assertEqual(gate["ready"], (
                    row["implementation_status"] != "NOT_IMPLEMENTED" and not gate["open"]),
                    "a row with nothing implemented reported itself acceptance-ready")
        tally = {criterion: {verdict: sum(1 for r in self.record["rows"]
                                          if r["acceptance_gate"]["criteria"][criterion]
                                          .split(":")[0] == verdict)
                             for verdict in register.GATE_VERDICTS}
                 for criterion in register.ACCEPTANCE_CRITERIA}
        self.assertEqual(tally, self.record["counts"]["acceptance_criteria"],
                         "the published gate tally does not count the rows it claims to")

    def test_gate_semantics_follow_the_normative_core_clause(self):
        """A requirement's semantics are the clause ``core.md`` states, not the row that names it."""
        bare = [row for row in self.record["rows"] if row["record_class"] == "requirement"
                and all(not part.startswith("specification/")
                        or part.startswith(register.REQUIREMENTS_DOC)
                        for part in [row["source"], *row["evidence"],
                                     *row["implementation_location"]])]
        self.assertTrue(bare, "every requirement row now cites a normative document, so the "
                              "clause check below is no longer the thing being tested")
        victim = bare[0]
        self.assertEqual(victim["acceptance_gate"]["criteria"]["semantics_specified"], "SATISFIED")
        with mock.patch.object(register, "CLAUSE_HEAD",
                               re.compile(r"^- (OAIF9-\d{3}) [^\n]*\n", re.M)):
            rebuilt = register.build()
        moved = next(row for row in rebuilt["rows"] if row["id"] == victim["id"])
        self.assertTrue(
            moved["acceptance_gate"]["criteria"]["semantics_specified"].startswith("NOT_SATISFIED"),
            "hiding every clause from the gate left semantics satisfied, so the criterion reads "
            "something other than the normative core")

    def test_gate_semantics_apply_only_to_a_row_that_claims_an_implementation(self):
        """Section 21 asks for the applicable criteria: a row with nothing built has no behaviour to
        specify, so the criteria about behaviour read NOT_APPLICABLE and never contribute a pass."""
        unclaimed = [row for row in self.record["rows"]
                     if row["implementation_status"] == "NOT_IMPLEMENTED"]
        self.assertTrue(unclaimed, "every row claims an implementation, so this rule has gone inert")
        for row in unclaimed:
            with self.subTest(row=row["id"]):
                for criterion in ("semantics_specified", "implementation_exists",
                                  "integration_established", "normal_behavior_verified",
                                  "evidence_reproducible"):
                    self.assertEqual(row["acceptance_gate"]["criteria"][criterion], "NOT_APPLICABLE")
                self.assertFalse(row["acceptance_gate"]["ready"],
                                 "an unimplemented row was reported acceptance-ready")
        gap = [row for row in self.record["rows"]
               if row["acceptance_gate"]["criteria"]["semantics_specified"]
               .startswith("NOT_SATISFIED")]
        self.assertTrue(gap, "the criterion can no longer fail, so it reports nothing")
        self.assertEqual([row["id"] for row in gap
                          if row["implementation_status"] == "NOT_IMPLEMENTED"], [],
                         "a row that claims nothing was counted against the semantics criterion")

    def test_gate_integration_is_import_reach_not_a_claim(self):
        """Integration follows the import graph, and an authored status must follow it back."""
        claimed = [row for row in self.record["rows"]
                   if row["integration_status"] in ("INTEGRATED", "INTEROPERABILITY_VERIFIED")]
        self.assertTrue(claimed)
        for row in claimed:
            with self.subTest(row=row["id"]):
                self.assertEqual(row["acceptance_gate"]["criteria"]["integration_established"],
                                 "SATISFIED")
                self.assertTrue(row["acceptance_gate"]["package_reach"])
        blind = {rel: [] for rel in register.test_sources()}
        with mock.patch.object(register, "package_reach", return_value=blind):
            with self.assertRaises(InvalidContract) as caught:
                register.build()
        self.assertIn("claims INTEGRATED while integration is NOT_SATISFIED", str(caught.exception))

    def test_the_register_graph_sees_both_sides_of_the_boundary(self):
        """The register credits an implementation where it lives, and owner decision G-3 moved the
        native lane to tools/ on 2026-12-23. A graph rooted only at the package kept walking after the
        move and reported an empty result, which is the failure shape this method exists to refuse: it
        cost 181 implementation pointers the day it was written -- 290 native and reached-through paths
        gone, 109 repointed -- and register-verify returned 0 over the shrunken artifact."""
        paths = register.module_paths()
        lane = sorted(rel for rel in paths.values() if rel.startswith("tools/"))
        self.assertTrue(lane, "the import graph names no module outside the shipped package, so a "
                              "quarantined lane is invisible to the register and every obligation "
                              "reached through it silently reports nothing")
        leaves = [rel.rpartition("/")[2] for rel in paths.values()]
        self.assertEqual(len(leaves), len(set(leaves)),
                         "one module name exists under both boundary roots, so a graph keyed on the "
                         "dotted name cannot say which file an import executes")
        reached = register.package_reach()
        readers = sorted(rel for rel, mods in reached.items() if "tools/native.py" in mods)
        self.assertTrue(readers, "no committed test module reaches the quarantined lane, which means "
                                 "either the native suite left the tree or the graph stopped at oaif/")
        package_only = [rel for rel in paths.values() if rel.startswith("oaif/")]
        self.assertTrue(package_only, "the graph no longer names the shipped package at all")
        # The widening stays bounded, and the bound is measured against the tree rather than against
        # this function's own filter: every tracked module under either root is creditable, and every
        # tracked module outside them is not. A graph that credited everything would report a reach it
        # cannot prove, and a graph that silently dropped one root would report an empty one.
        graph = set(paths.values())
        tracked = register.tracked_files()
        outside = sorted(rel for rel in tracked if rel.endswith(".py") and rel not in graph)
        self.assertTrue(outside, "positive control failed: every tracked Python file is creditable, so "
                                 "the two roots name nothing and a third root would go unnoticed")
        strays = sorted(rel for rel in outside if rel.startswith(("oaif/", "tools/")))
        self.assertEqual(strays, [], "a module the boundary owns is absent from the graph: " + ", ".join(strays))
        # The widening has to reach the published artifact, not only the helper that computes it.
        rows = self.record["rows"]
        credited = sorted(row["id"] for row in rows
                          if any(loc.startswith("tools/") for loc in row["implementation_location"]))
        self.assertTrue(credited, "the published register credits no row with a location in the "
                                  "quarantined lane, which is exactly what a graph rooted at oaif/ alone "
                                  "produced on the day owner decision G-3 landed")
        stale = sorted(row["id"] for row in rows
                       if any(loc.startswith("oaif/native") for loc in row["implementation_location"]))
        self.assertEqual(stale, [], "the register points a row at a module the quarantine moved: " + ", ".join(stale))

    def test_gate_leaves_documentation_review_unassessed(self):
        """Section 24's review is a person reading code against prose; no checker casts that vote."""
        verdicts = {row["acceptance_gate"]["criteria"]["documentation_matches_implementation"]
                    for row in self.record["rows"]}
        self.assertEqual(len(verdicts), 1)
        verdict = verdicts.pop()
        self.assertTrue(verdict.startswith("NOT_ASSESSED"), verdict)
        self.assertIn("section 24", verdict)
        self.assertEqual(self.record["counts"]["gate_ready"], 0)
        self.assertFalse([row for row in self.record["rows"] if row["acceptance_gate"]["ready"]],
                         "a row reports itself ready while the review limb is unassessed")

    def test_qualification_plan_names_every_open_dependency(self):
        """Section 23's deliverable 20 is per row or it is a paragraph of intent."""
        open_rows = [row for row in self.record["rows"]
                     if row["acceptance_gate"]["criteria"]
                     ["dependencies_and_rights_documented"].startswith("NOT_SATISFIED")]
        self.assertTrue(open_rows, "every determination is recorded, so this check has gone inert")
        plan = register.external_plan(self.record)
        named = set(re.findall(r"^\| `([^`]+)` \|", plan, re.M))
        self.assertEqual(sorted({row["id"] for row in open_rows} - named), [])
        self.assertTrue(all(row["id"] in named
                            for row in rows_of(self.record, "qualification_obligation")),
                        "a release gate is missing from the plan an owner acts on")
        self.assertIn("No row names an external blocker." if
                      not self.record["counts"]["rows_with_blockers"] else
                      "External blockers named by a row", plan)
        # Positive control that the plan tracks the tree: recording the three determinations
        # empties the awaiting table rather than leaving its rows behind as prose.
        recorded = {name: "recorded" for name in register.DETERMINATIONS}
        with mock.patch.object(register, "determinations", return_value=recorded):
            widened = register.external_plan(register.build())
        self.assertIn("Every row's dependencies and rights are documented", widened)
        self.assertEqual(sorted(row["id"] for row in open_rows
                                if row["id"] in set(re.findall(r"^\| `([^`]+)` \|", widened, re.M))),
                         [])

    def test_qualification_plan_drift_is_refused(self):
        """The plan is a rendering, so an edited copy is drift and a missing one is an absence."""
        self.assertTrue(PLAN.is_file(), f"{register.PLAN_DOC} was never generated")
        self.assertEqual(PLAN.read_text(encoding="utf-8"), register.external_plan(self.record))
        with self.subTest(case="hand-edited plan"):
            with mock.patch.object(register, "external_plan", return_value="# forged\n"):
                with self.assertRaises(InvalidContract) as caught:
                    register.verify()
            self.assertIn("external-qualification-plan.md has drifted", str(caught.exception))
        with self.subTest(case="plan never generated"):
            with mock.patch.object(register, "PLAN_DOC", "governance/absent-plan.md"):
                with self.assertRaises(InvalidContract) as caught:
                    register.verify()
            self.assertIn("is not committed", str(caught.exception))


class PublishedEncoding(unittest.TestCase):
    """The committed register states each shared sentence once, and still says everything.

    The register is one document, and the publisher reads a document whole or refuses it: a file past
    ``MAX_BYTES`` never reaches the site (``oaif/status.py:read_published``), which is where a register
    that repeats section 21's criteria verbatim in every row ends up. Compaction is the repair, and the
    hazard it creates is a file that decodes into something other than what it states, so every case
    here either proves the two forms agree or proves an unresolvable reference is refused. A derived
    row is never trusted to be citable: the counts tables are read in the order the authorities list
    them, because the canonical encoding the freeze digests sorts keys and an order taken from the file
    would silently reorder every published table.
    """

    def setUp(self):
        self.record = register.build()
        self.committed = json.loads(register.serialise(self.record).decode("utf-8"))

    def test_committed_register_expands_to_the_register_it_derives(self):
        self.assertIn("shared", self.committed, "the committed register interning nothing")
        self.assertEqual(register.hydrate(self.committed), self.record)
        self.assertEqual(register.serialise(register.hydrate(self.committed)),
                         register.serialise(self.record))

    def test_every_shared_value_is_cited_and_per_row_claims_stay_inline(self):
        """No orphan entry in the shared table, and no row's own evidence folded into a template."""
        cited = collections.Counter()
        for row in self.committed["rows"]:
            values = [row.get(field) for field in register.SHARED_FIELDS]
            values.append(row["acceptance_gate"]["criteria"])
            values.extend(row["acceptance_gate"].get(field) for field in register.SHARED_GATE_FIELDS)
            cited.update(value for value in values
                         if isinstance(value, str) and value.startswith(register.REFERENCE_PREFIX))
        for name, items in self.committed["shared"].items():
            self.assertLess(len(items), len(self.committed["rows"]),
                            f"{name} was interned without repeating")
            for index in range(len(items)):
                reference = f"{register.REFERENCE_PREFIX}{name}/{index}"
                self.assertTrue(cited[reference], f"{reference} is published and cited by no row")
        # ``evidence`` is the row's own pointer, never a template: rows citing one shared evidence
        # list would be a register that stopped measuring per row.
        self.assertNotIn("evidence", self.committed["shared"])
        distinct = {json.dumps(row["evidence"], sort_keys=True) for row in self.committed["rows"]}
        self.assertGreater(len(distinct), 1, "every row cites the same evidence list")

    def test_a_shared_reference_that_does_not_resolve_is_refused(self):
        cases = (
            ("past the end of the table", lambda row: row.update(source="shared:source/99999")),
            ("names a different field", lambda row: row.update(
                source=row["acceptance_criteria"])),
            ("names no table at all", lambda row: row.update(next_action="shared:no_such/0")),
        )
        for label, mutate in cases:
            with self.subTest(case=label):
                forged = json.loads(register.serialise(self.record).decode("utf-8"))
                mutate(forged["rows"][0])
                self.assertNotEqual(forged, self.committed,
                                    "the forgery changed nothing the encoder can see")
                with self.assertRaises(InvalidContract) as caught:
                    register.hydrate(forged)
                self.assertIn("names no", str(caught.exception))
        with self.subTest(case="a shared entry that holds a second reference"):
            forged = json.loads(register.serialise(self.record).decode("utf-8"))
            name = sorted(forged["shared"])[0]
            forged["shared"][name][0] = f"{register.REFERENCE_PREFIX}{name}/1"
            with self.assertRaises(InvalidContract) as caught:
                register.hydrate(forged)
            self.assertIn("one hop", str(caught.exception))
        with self.subTest(case="a shared entry no row cites"):
            forged = json.loads(register.serialise(self.record).decode("utf-8"))
            forged["shared"]["source"].append("an entry nobody cites")
            with self.assertRaises(InvalidContract) as caught:
                register.hydrate(forged)
            self.assertIn("no row cites", str(caught.exception))

    def test_a_row_spelling_the_reference_form_is_refused_at_build(self):
        """An overlay cannot write a value the encoder would read back as a pointer."""
        for field, poison in (("known_limitations", "shared:source/0"),
                              ("remaining_dependencies", ["shared:source/0"])):
            with self.subTest(field=field):
                forged = tamper("requirement", **{field: poison})
                with self.assertRaises(InvalidContract) as caught:
                    register.serialise(forged)
                self.assertIn("reads as a shared reference", str(caught.exception))

    def test_dashboard_tables_follow_the_authority_order(self):
        """Rendering the committed file returns the rendering the register produced, row for row."""
        self.assertEqual(register.dashboard(self.committed), register.dashboard(self.record))
        self.assertEqual(register.external_plan(self.committed),
                         register.external_plan(self.record))
        self.assertEqual(register.summary(self.committed), register.summary(self.record))
        rendered = [match.group(1) for match in
                    (CELL.match(line) for line in register.dashboard(self.committed).splitlines())
                    if match]
        self.assertEqual(rendered, list(register.DOMAINS),
                         "the domain table came out in the file's key order, not the mission's")

    def test_counts_table_outside_its_authority_is_refused(self):
        """A rendering that lost or invented a state is a table that stopped measuring."""
        for label, mutate in (
                ("omits a domain", lambda doc: doc["by_domain"].pop(register.DOMAINS[0])),
                ("invents a domain", lambda doc: doc["by_domain"].__setitem__("Whatever", {})),
                ("invents a verdict", lambda doc: doc["counts"]["acceptance_criteria"]
                    .__setitem__("MOSTLY", {})),
        ):
            with self.subTest(case=label):
                broken = json.loads(json.dumps(self.record))
                mutate(broken)
                with self.assertRaises(InvalidContract) as caught:
                    register.dashboard(broken)
                self.assertIn("outside the authority", str(caught.exception))

    def test_register_fits_the_bound_the_publisher_applies(self):
        """The size the site needs, measured now, and proof the gate behind it can fail."""
        size = len(register.serialise(self.record))
        self.assertLessEqual(size, register.PUBLICATION_LIMIT,
                             f"the register encodes to {size} bytes")
        self.assertLess(register.PUBLICATION_LIMIT, MAX_BYTES,
                        "the internal limit no longer sits below the publisher's bound")
        inflated = register.build()
        for index, row in enumerate(inflated["rows"]):
            row["known_limitations"] = f"{row['known_limitations']} (row {index:04d} " + "x" * 900
        self.assertEqual(len({r["known_limitations"] for r in inflated["rows"]}),
                         len(inflated["rows"]), "the inflation probe shares values, so it cannot "
                                                "defeat the interning it means to defeat")
        with self.assertRaises(InvalidContract) as caught:
            register.serialise(inflated)
        self.assertIn("byte limit", str(caught.exception))


class SharedVocabularyAuthority(unittest.TestCase):
    """One declaration per shared token: a vocabulary restated in two modules diverges silently."""

    def test_shared_vocabularies_have_one_authority_per_token(self):
        """The register binds its vocabulary objects to the semantics declaration, not copies."""
        self.assertIs(register.FAMILY_DISPOSITIONS, semantics.FAMILY_DISPOSITIONS,
                      "oaif/register.py restates the disposition vocabulary instead of naming the "
                      "declaration in oaif/semantics.py, so editing one half diverges unnoticed")
        self.assertIs(register.FAMILIES, semantics.MATRIX_FAMILIES,
                      "oaif/register.py restates the family tuple instead of naming the declaration")
        self.assertEqual(len(set(semantics.FAMILY_DISPOSITIONS)), len(semantics.FAMILY_DISPOSITIONS),
                         "the shared disposition vocabulary holds a duplicate member")
        # tuple(t) hands back t itself, so the witness has to build a distinct object the way a
        # restatement does: fresh literals, same members.
        restated = ("FAITHFUL", "CONDITIONAL", "LOSSY", "REFUSED", "UNEXERCISED")
        self.assertEqual(restated, semantics.FAMILY_DISPOSITIONS,
                         "the witness no longer restates the declared members, so it tests nothing")
        self.assertIsNot(register.FAMILY_DISPOSITIONS, restated,
                         "an identity probe that cannot tell a restatement from the declaration "
                         "would accept the duplication this gate exists to refuse")

    def test_the_unassessed_token_is_not_bound_to_two_names(self):
        """The catalog's token says which tool did not assess it; the bare name means one value."""
        self.assertEqual(catalog.NOT_ASSESSED_BY_REFERENCE_TOOL, "NOT_ASSESSED_BY_REFERENCE_TOOL",
                         "the catalog constant no longer names the token it emits")
        self.assertFalse(hasattr(catalog, "NOT_ASSESSED"),
                         "oaif/catalog.py binds NOT_ASSESSED to a value the rest of the tree does not "
                         "mean by that name; the constant is named for its value")
        self.assertEqual({digest_index.NOT_ASSESSED, tck.NOT_ASSESSED}, {"NOT_ASSESSED"},
                         "two modules share the name NOT_ASSESSED for two different tokens")
        self.assertNotEqual(catalog.NOT_ASSESSED_BY_REFERENCE_TOOL, digest_index.NOT_ASSESSED,
                         "the two tokens are identical, so the distinct names would be noise")


if __name__ == "__main__":
    unittest.main()
