"""Gate the committed OEM interface evaluation register.

The register at research/oem-interface-evaluation-2026-12-20/ is the record mission section 9
demands: one entry per named organization plus the region families and the package-index evidence
the predecessor placeholder claimed, every field value inside a closed vocabulary, and the
REGIONAL-OEM row it replaces preserved verbatim. These checks read the committed bytes and the
builder's own validator: the declared family format and mission source, the record census against
the register's own totals, the rebuild equality between the committed document and what the
builder's measured table derives, the refusal paths for a record that drifts outside a vocabulary
or overstates a read, an edition, a rights position or a bound slice, the verbatim preservation of
the placeholder's measured scope, and the eighteen catalog rows that replace it.

A pass here says the register says what it says and refuses what it must refuse. It vouches for no
OEM interface, no rights clearance, no license and no qualification, because the register itself
claims none: its rights vocabulary holds no value that means cleared, and every row it authorizes
stays planned, unqualified and without a recorded slice.
"""
import copy
import importlib.util
import json
import unittest
from pathlib import Path

from oaif import catalog as catalog_module, register as register_module, sdk as sdk_module

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
REGISTER_PATH = ROOT / "research" / "oem-interface-evaluation-2026-12-20" \
    / "oem-interface-evaluation.json"
BUILDER_PATH = REGISTER_PATH.parent / "build_oem_interface_evaluation.py"
CATALOG_PATH = ROOT / "bindings" / "catalog.json"
# The mission document's filename names the mission that authored it, not the candidate version
# this branch carries, so the path is read from the product's own declaration rather than composed
# from the authority. Composing it from ``__version__`` would demand renaming a historical artifact
# on every bump: 30 tracked files cite that filename, 21 of them digest-pinned TCK cases and the
# kit register. Two product modules declare it independently and nothing tied them together, so
# their agreement is asserted here as well.
MISSION_DOC = register_module.MISSION_DOC
MISSION_PATH = ROOT / MISSION_DOC

FAMILY_FORMAT = "oaif.oem-interface-evaluation/2026-12-20"
ASSESSMENT_DATE = "2026-12-20"
PREDECESSOR_ID = "REGIONAL-OEM"
# The audited census of the register as measured on the assessment date: 106 organizations named
# in mission section 9, six region families the placeholder claimed and no organization covers,
# and the package-index scan kept as its own evidence record. A register that grows or shrinks
# fails here first, so the count is re-derived deliberately and never silently.
AUDITED_RECORDS = 113
AUDITED_ORGANIZATIONS = 106
AUDITED_REGION_FAMILIES = 6
AUDITED_EVIDENCE_RECORDS = 1
AUDITED_CATALOG_ROWS = 18
# The twelve regions the predecessor placeholder claimed, in the order it listed them.
PREDECESSOR_REGIONS = ["Africa", "Latin America", "Middle East", "Oceania", "Europe",
                       "North America", "China", "Japan", "South Korea", "India",
                       "Southeast Asia", "global"]
# The measured scope figures the placeholder row recorded; the split may restructure the row but
# may not lose the measurements that made it honest.
MEASURED_SCOPE_TOKENS = ("970,681", "50,179,957", "118 brand-token projects",
                         "tesla-protocol 6.3.2", "Apache-2.0", "27 releases")
HONESTY_PHRASES = ("no rights-cleared artifact was obtained or assessed",
                   "asserts no worldwide absence",
                   "publisher authorisation as unassessed")
SECTION_9_FIELDS = ("organization", "technology_or_platform", "exact_version",
                    "public_authoritative_source", "relevant_interface_semantics",
                    "existing_oaif_coverage", "missing_oaif_coverage", "implementation_approach",
                    "verification_approach", "rights_and_licensing_constraints",
                    "actual_qualification_state")
VERSION_SENTINELS = ("NOT_ESTABLISHED", "NO_EDITION_NAMED_ON_FETCHED_PAGE",
                     "SOURCE_NOT_ACCESSIBLE_THIS_SESSION")
# The first word of every replacement row's qualification column: an outstanding action, never a
# completed one.
QUALIFICATION_VERBS = ("Obtain", "Identify", "Record", "Re-run")


def load_register():
    """The committed register, read as bytes so a carriage return is a failure and not a style."""
    raw = REGISTER_PATH.read_bytes()
    assert b"\r" not in raw, "the register must not carry carriage returns"
    return json.loads(raw)


def load_builder():
    """The builder module, loaded from its file so the gate reads the same code the register was built by."""
    spec = importlib.util.spec_from_file_location("build_oem_interface_evaluation", BUILDER_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OemInterfaceEvaluation(unittest.TestCase):
    def setUp(self):
        self.register = load_register()
        self.builder = load_builder()

    def organizations(self):
        return [e for e in self.register["entries"] if e["record_kind"] == "ORGANIZATION"]

    def readable_organization(self):
        """One organization whose source this session read, as the tamper baseline."""
        for entry in self.register["entries"]:
            if entry["record_kind"] == "ORGANIZATION" \
                    and entry["assessment_state"] == "PUBLIC_SOURCE_READ_THIS_SESSION":
                return entry
        self.fail("the register carries no organization read this session; the tamper "
                  "baseline is gone")

    def test_the_register_declares_its_family_format_and_mission_source(self):
        self.assertEqual(self.register["format"], FAMILY_FORMAT)
        self.assertEqual(self.register["family_identity"], FAMILY_FORMAT)
        self.assertEqual(self.register["assessment_date"], ASSESSMENT_DATE)
        self.assertEqual(self.register["status"], "MEASURED_INTERFACE_EVALUATION")
        self.assertEqual(self.register["mission_source"], MISSION_DOC + " sections 5 and 9")
        self.assertEqual(register_module.MISSION_DOC, sdk_module.MISSION_DOC,
                         "two product modules declare the mission document independently; if they "
                         "drift, the register names one path while the SDK reads another")
        self.assertTrue(MISSION_PATH.is_file(), f"missing {MISSION_PATH}")
        self.assertEqual(self.register["section_9_fields"], list(SECTION_9_FIELDS),
                         "the register must answer the eleven fields in the mission's order")

    def test_the_register_record_census_matches_its_own_totals(self):
        entries = self.register["entries"]
        totals = self.register["totals"]
        self.assertEqual(len(entries), AUDITED_RECORDS,
                         "the record census moved; re-derive it against the mission roster or "
                         "restore the dropped records")
        self.assertEqual(totals["records"], len(entries))
        kinds = {kind: len([e for e in entries if e["record_kind"] == kind])
                 for kind in self.register["vocabularies"]["record_kind"]}
        self.assertEqual(kinds, {"ORGANIZATION": AUDITED_ORGANIZATIONS,
                                 "REGION_FAMILY": AUDITED_REGION_FAMILIES,
                                 "EVIDENCE_RECORD": AUDITED_EVIDENCE_RECORDS})
        self.assertEqual(totals["organizations"], kinds["ORGANIZATION"])
        self.assertEqual(totals["region_family_records"], kinds["REGION_FAMILY"])
        self.assertEqual(totals["evidence_records"], kinds["EVIDENCE_RECORD"])
        ids = [e["record_id"] for e in entries]
        self.assertEqual(len(ids), len(set(ids)), "two records share one record_id")
        by_state = totals["organizations_by_assessment_state"]
        self.assertEqual(sum(by_state.values()), AUDITED_ORGANIZATIONS)
        for entry in self.organizations():
            self.assertEqual(by_state[entry["assessment_state"]],
                             len([e for e in self.organizations()
                                  if e["assessment_state"] == entry["assessment_state"]]))
        row_ids = {row["id"] for row in self.register["catalog_rows"]}
        self.assertEqual(len(self.register["catalog_rows"]), AUDITED_CATALOG_ROWS)
        self.assertEqual(row_ids, {e["catalog_row"] for e in entries},
                         "a catalog row is claimed by no record or a record cites no row")

    def test_the_committed_register_equals_the_builder_output(self):
        document = self.builder.build()
        self.assertEqual(document, self.register,
                         "the committed register is not what the builder's measured table "
                         "derives; regenerate it or restore the committed bytes")
        text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
        self.assertEqual(REGISTER_PATH.read_bytes(), text.encode("utf-8"),
                         "the committed bytes are not the serialization the builder writes")

    def test_every_record_carries_the_eleven_section_nine_fields(self):
        for entry in self.register["entries"]:
            with self.subTest(record=entry["record_id"]):
                fields = entry["section_9_fields"]
                self.assertEqual(sorted(fields), sorted(SECTION_9_FIELDS),
                                 "the record omits or invents a section 9 field")
                self.assertIn(entry["record_kind"],
                              self.register["vocabularies"]["record_kind"])
                self.assertIn(entry["mission_group"],
                              self.register["vocabularies"]["mission_group"])
                source = fields["public_authoritative_source"]
                for key in ("url", "http_status", "bytes_retrieved", "fetched"):
                    self.assertIn(key, source)

    def test_every_field_value_stays_inside_the_declared_vocabularies(self):
        vocab = self.register["vocabularies"]
        for entry in self.register["entries"]:
            with self.subTest(record=entry["record_id"]):
                fields = entry["section_9_fields"]
                self.assertIn(entry["assessment_state"], vocab["assessment_state"])
                self.assertIn(fields["relevant_interface_semantics"]["state"],
                              vocab["relevant_interface_semantics"])
                version = fields["exact_version"]
                self.assertTrue(version in VERSION_SENTINELS
                                or self.builder.EDITION_TOKEN.fullmatch(version),
                                f"{entry['record_id']} version {version!r} is neither a "
                                "sentinel nor an edition token")
                for token in fields["existing_oaif_coverage"]:
                    self.assertIn(token.split(":", 1)[0], vocab["existing_oaif_coverage"])
                for token in fields["missing_oaif_coverage"]:
                    self.assertIn(token, vocab["missing_oaif_coverage"])
                for field, key in (("implementation_approach", "implementation_approach"),
                                   ("verification_approach", "verification_approach"),
                                   ("rights_and_licensing_constraints",
                                    "rights_and_licensing_constraints"),
                                   ("actual_qualification_state", "actual_qualification_state")):
                    self.assertIn(fields[field]["state"], vocab[key])
        # The builder's own vocabularies and the register's must be one vocabulary.
        self.assertEqual(sorted(vocab["assessment_state"]),
                         sorted(self.builder.ASSESSMENT_STATES))
        self.assertEqual(sorted(vocab["rights_and_licensing_constraints"]),
                         sorted(self.builder.RIGHTS_STATES))

    def test_a_record_that_drifts_outside_the_vocabularies_is_refused(self):
        builder, vocab = self.builder, self.register["vocabularies"]
        # The positive control: the validator accepts the committed records as they stand.
        for entry in self.register["entries"]:
            builder.validate_entry(entry, vocab)
        base = self.readable_organization()
        tampered_cases = {
            "assessment_state outside the vocabulary":
                lambda e: e.update(assessment_state="SOURCE_READ_AND_APPROVED"),
            "semantics state outside the vocabulary":
                lambda e: e["section_9_fields"]["relevant_interface_semantics"].update(
                    state="FULLY_COMPATIBLE"),
            "rights state outside the vocabulary":
                lambda e: e["section_9_fields"]["rights_and_licensing_constraints"].update(
                    state="RIGHTS_CLEARED_BY_PUBLISHER"),
            "version that is neither sentinel nor edition token":
                lambda e: e["section_9_fields"].update(exact_version="latest"),
        }
        for label, mutate in tampered_cases.items():
            with self.subTest(case=label):
                record = copy.deepcopy(base)
                mutate(record)
                with self.assertRaises(builder.BuildError):
                    builder.validate_entry(record, vocab)

    def test_an_unearned_edition_rights_or_slice_claim_is_refused(self):
        builder, vocab = self.builder, self.register["vocabularies"]
        cases = {
            "a source recorded unread beside an assessment that says it was read":
                lambda e: (e.update(assessment_state="PUBLIC_SOURCE_READ_THIS_SESSION"),
                           e["section_9_fields"]["relevant_interface_semantics"].update(
                               state="SOURCE_NOT_ACCESSIBLE_THIS_SESSION")),
            "an edition named while no document was readable":
                lambda e: (e.update(assessment_state="SOURCE_UNREACHABLE_THIS_SESSION"),
                           e["section_9_fields"].update(exact_version="9.9.9")),
            "a source read claimed beside a non-200 measurement":
                lambda e: e["section_9_fields"]["public_authoritative_source"].update(
                    http_status=404, bytes_retrieved=0),
            "a slice bound the coverage field does not name":
                lambda e: e["section_9_fields"]["actual_qualification_state"].update(
                    state="NOT_QUALIFIED_SLICE_BOUND"),
        }
        for label, mutate in cases.items():
            with self.subTest(case=label):
                record = copy.deepcopy(self.readable_organization())
                mutate(record)
                with self.assertRaises(builder.BuildError):
                    builder.validate_entry(record, vocab)

    def test_the_predecessor_placeholder_survives_verbatim(self):
        kept = self.register["predecessor_record"]
        self.assertEqual(kept["id"], PREDECESSOR_ID)
        self.assertEqual(kept["name"], "Regional and proprietary OEM / supplier APIs")
        self.assertEqual(kept["layer"], "automotive_model")
        self.assertEqual(kept["regions"], PREDECESSOR_REGIONS,
                         "the placeholder's twelve regions must survive in the order it listed "
                         "them; the split may not drop one")
        self.assertEqual(kept["state"], "PLANNED_NOT_TESTED")
        self.assertEqual(kept["evidence_basis"], "NO_SLICE_RECORDED")
        self.assertIsNone(kept["profile"])
        self.assertIsNone(kept["profile_version"])
        self.assertEqual(kept["qualification_state"], "NOT_ASSESSED_BY_REFERENCE_TOOL")
        self.assertIsNone(kept["exercise_kind"])
        self.assertIn("publisher authorization", kept["qualification"])
        for token in MEASURED_SCOPE_TOKENS:
            self.assertIn(token, kept["scope"],
                          f"the placeholder's measured scope lost {token!r}")
        for phrase in HONESTY_PHRASES:
            self.assertIn(phrase, kept["scope"],
                          f"the placeholder's honesty stance lost {phrase!r}")

    def test_no_entry_claims_access_rights_or_qualification(self):
        vocab = self.register["vocabularies"]
        for entry in self.register["entries"]:
            with self.subTest(record=entry["record_id"]):
                fields = entry["section_9_fields"]
                rights = fields["rights_and_licensing_constraints"]["state"]
                self.assertIn(rights, vocab["rights_and_licensing_constraints"])
                self.assertFalse(rights.endswith("GRANTED"),
                                 "a rights value the vocabulary cannot honestly hold")
                self.assertTrue(fields["actual_qualification_state"]["state"].startswith("NOT_QUALIFIED"))
                # An executable-slice token is admissible only where an existing catalog target
                # already carries one; the register authorizes no new slice of its own.
                linked = {target for group in self.builder.LINKED_TARGETS.values()
                          for target in group}
                for token in fields["existing_oaif_coverage"]:
                    if token.startswith("EXECUTABLE_SLICE_BOUND:"):
                        self.assertIn(token.split(":", 1)[1], linked,
                                      "a record binds an executable slice that no existing "
                                      "catalog target carries")
        self.assertIn("asserts no access to a proprietary interface",
                      self.register["family_statement"])
        for row in self.register["catalog_rows"]:
            self.assertIn("no row here claims access to a proprietary interface", row["scope"])

    def test_the_catalog_carries_the_family_rows_and_drops_the_placeholder(self):
        rows = catalog_module.entries()
        by_id = {row["id"]: row for row in rows}
        self.assertNotIn(PREDECESSOR_ID, by_id,
                         "the placeholder must be replaced, not kept beside its successors")
        family_ids = [row["id"] for row in self.register["catalog_rows"]]
        for row in self.register["catalog_rows"]:
            with self.subTest(row=row["id"]):
                self.assertIn(row["id"], by_id, "the register authorizes a row the catalog lacks")
                self.assertEqual(by_id[row["id"]], row,
                                 "the catalog row drifted from the register that authorizes it")
        self.assertEqual(len(family_ids), len(set(family_ids)))
        covered = {region for row in rows if row["id"].startswith("OEMIF-")
                   for region in row["regions"]}
        self.assertEqual(set(PREDECESSOR_REGIONS) - covered, set(),
                         "a region the placeholder claimed appears in no replacement row")
        self.assertEqual(self.register["totals"]["predecessor_regions_preserved"],
                         self.register["totals"]["predecessor_regions"])

    def test_every_family_row_keeps_its_planned_unqualified_state(self):
        for row in self.register["catalog_rows"]:
            with self.subTest(row=row["id"]):
                self.assertEqual(row["state"], "PLANNED_NOT_TESTED")
                self.assertEqual(row["evidence_basis"], "NO_SLICE_RECORDED")
                self.assertIsNone(row["profile"])
                self.assertIsNone(row["profile_version"])
                self.assertIsNone(row["exercise_kind"])
                self.assertEqual(row["qualification_state"], "NOT_ASSESSED_BY_REFERENCE_TOOL")
                self.assertTrue(row["scope"].startswith(
                    "No executable OAIF binding qualified in this candidate."))
                self.assertIn(FAMILY_FORMAT, row["scope"])
                self.assertIn(row["id"], row["scope"])
                self.assertTrue(row["qualification"].startswith(QUALIFICATION_VERBS),
                                "the qualification column must state an outstanding action")
                self.assertLessEqual(len(row["scope"]), 4096,
                                     "the catalog schema bounds a scope field at 4096 characters")

    def test_the_mission_groups_and_predecessor_regions_are_all_covered(self):
        vocab = self.register["vocabularies"]
        groups = {e["mission_group"] for e in self.register["entries"]}
        for group in vocab["mission_group"]:
            self.assertIn(group, groups, f"mission group {group!r} has no record")
        regions = {region for e in self.register["entries"] for region in e["regions"]}
        self.assertEqual(set(PREDECESSOR_REGIONS) - regions, set(),
                         "the register lost a region the placeholder claimed")
        self.assertEqual(self.register["totals"]["predecessor_regions"], len(PREDECESSOR_REGIONS))
        for entry in self.register["entries"]:
            if entry["record_kind"] == "ORGANIZATION":
                self.assertTrue(entry["section_9_fields"]["public_authoritative_source"]["url"]
                                .startswith("https://"),
                                f"{entry['record_id']} names no publisher source")


if __name__ == "__main__":
    unittest.main()