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
import re
import unittest
from unittest import mock

from oaif import __version__ as AUTHORITY
from oaif import models, register
from oaif.contract import InvalidContract, ROOT, load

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

        This is the specific inflation the register could otherwise lend itself to. 30 planned
        targets sit in the same table as 73 executable slices, and a count that treated the catalog
        as uniform would report 103 implemented technologies.
        """
        catalog = load(CATALOG)["entries"]
        planned = {f"TARGET-{e['id']}" for e in catalog if e["state"] != "EXECUTABLE_SLICE"}
        self.assertEqual(len(planned), 30)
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
        """Section 20: an external blocker is not a successful implementation."""
        requirement_rows = authority_counts()["requirement"]
        blocked = tamper("requirement", external_blockers=["PHYSICAL_HARDWARE_REQUIRED"])
        with self.subTest(case="excluded from the tallies"):
            self.assertEqual(blocked["counts"]["rows_with_blockers"], requirement_rows)
            self.assertEqual(blocked["counts"]["implemented"],
                             self.record["counts"]["implemented"] - requirement_rows)
            self.assertEqual(blocked["counts"]["external_blockers"]["PHYSICAL_HARDWARE_REQUIRED"],
                             requirement_rows)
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
            forged = json.loads(RECORD.read_bytes().decode("utf-8"))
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

    def test_coverage_dispositions_stay_unreviewed_until_recorded(self):
        """Section 10: every coverage row needs a disposition, and none is adopted yet.

        The register must keep reporting the coverage obligations as outstanding while the coverage
        file marks them PROPOSED_REVIEW_ONLY. The day a disposition is adopted, this is the gate
        that has to change with the evidence for it, never ahead of it.
        """
        with COVERAGE.open(encoding="utf-8", newline="") as handle:
            statuses = {row["id"]: row["status"] for row in csv.DictReader(handle)}
        self.assertEqual(len(statuses), authority_counts()["research_obligation"])
        for row in rows_of(self.record, "research_obligation"):
            with self.subTest(row=row["id"]):
                self.assertTrue(row["acceptance_criteria"].strip(),
                                f"{row['id']} carries no acceptance evidence from the CSV")
                self.assertTrue(row["requirement_reference"],
                                f"{row['id']} maps to no obligation it could satisfy")
                if statuses[row["id"]] == "PROPOSED_REVIEW_ONLY":
                    self.assertEqual(row["implementation_status"], "NOT_IMPLEMENTED")
                    self.assertEqual(row["verification_status"], "NOT_RUN")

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


if __name__ == "__main__":
    unittest.main()
