# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2026 ZARC Labs
"""Coverage gate for the research-source provenance register.

What this proves: every screened source in ``research/increment-0N`` has exactly one
provenance record, that record validates against
``research/source-provenance-schema-v1.json``, and the recorded coverage counts and
monotonic floors still describe the register. A NOT_RECORDED value is an acknowledged
gap, so the gate counts *fields recorded*, and separately counts *values actually
declared* (licence or access restriction != NOT_RECORDED).

What this does not prove: that any source is rights-cleared, licence-compatible or
independently reviewed, or that a NOT_RECORDED field is unknowable. It is a
record-completeness check over OAIF's own files, not an assessment of the sources.
"""
import csv
import io
import json
from pathlib import Path
import re
import unittest

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
PROVENANCE = "research/source-provenance.json"
SCHEMA = "research/source-provenance-schema-v1.json"
NEW_FIELDS = ("licence", "retrieval_date", "access_restriction", "verification_state")
SENTINEL = "NOT_RECORDED"
DATE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def source_csv_rows():
    """The increment-01 register rows, read from the file's own bytes.

    ``newline`` is passed to ``io.StringIO``, not to ``Path.read_text``: the latter only
    gained the argument in Python 3.13, while the hash-pinned verification interpreter
    this repository gates on is 3.12. Reading bytes and decoding here also keeps the CSV's
    recorded line endings intact for the parser instead of normalising them first.
    """
    raw = (ROOT / "research/increment-01/sources.csv").read_bytes().decode("utf-8")
    return csv.reader(io.StringIO(raw, newline=""))


def register_inventory():
    """Every (increment, source_id, url) the research registers actually hold."""
    found = []
    csv_rows = list(source_csv_rows())
    header = csv_rows[0]
    for row in (r for r in csv_rows[1:] if r):
        record = dict(zip(header, row))
        found.append(("increment-01", record["id"], record["url"], record))
    for increment in ("increment-02", "increment-03", "increment-04"):
        path = "research/%s/sources.json" % increment
        document = read(path)
        for source in document["sources"]:
            found.append((increment, source["id"], source["url"], source))
    return found


class ResearchSourceProvenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.register = read(PROVENANCE)
        cls.schema = read(SCHEMA)
        cls.records = cls.register["sources"]
        cls.inventory = register_inventory()

    def test_register_declares_itself_review_evidence_only(self):
        self.assertEqual(self.register["status"], "REVIEW_ONLY")
        self.assertIs(self.register["normative_admission"], False)
        self.assertTrue(self.register["authority_note"].strip())
        self.assertTrue(self.register["acknowledged_gaps"],
                        "a provenance register that claims no gaps contradicts its own counts")

    def test_schema_is_valid_and_every_record_conforms(self):
        Draft202012Validator.check_schema(self.schema)
        validator = Draft202012Validator(self.schema)
        self.assertEqual(len(self.records), self.register["coverage"]["source_record_count"])
        for record in self.records:
            with self.subTest(source=record["source_id"]):
                validator.validate(record)

    def test_schema_refuses_a_fabricated_or_malformed_provenance_value(self):
        validator = Draft202012Validator(self.schema)
        base = dict(self.records[0], increment="increment-02",
                    in_place_record_fields=list(NEW_FIELDS),
                    new_provenance_fields_in_place=list(NEW_FIELDS))
        for label, mutate in (
            ("invented licence without assessment", lambda r: r.update(licence="APACHE-2.0")),
            ("fabricated retrieval date", lambda r: r.update(retrieval_date="2030-01-01T00:00Z")),
            ("dropped access restriction", lambda r: r.pop("access_restriction")),
            ("source id outside the register namespace", lambda r: r.update(source_id="SRC-9")),
            ("non-https citation", lambda r: r.update(url="http://example.invalid/page")),
        ):
            record = dict(base)
            mutate(record)
            with self.subTest(case=label):
                self.assertFalse(validator.is_valid(record),
                                 "the schema accepted " + label)

    def test_every_screened_source_has_exactly_one_provenance_record(self):
        keyed = [(r["increment"], r["source_id"]) for r in self.records]
        self.assertEqual(len(keyed), len(set(keyed)), "duplicate provenance record")
        self.assertEqual(set(keyed), {(i, s) for i, s, _, _ in self.inventory},
                         "the provenance register and the research source registers disagree; "
                         "a source was added, renamed or removed without updating provenance")

    def test_provenance_urls_and_values_match_the_source_registers(self):
        by_key = {(r["increment"], r["source_id"]): r for r in self.records}
        for increment, source_id, url, raw in self.inventory:
            record = by_key[(increment, source_id)]
            with self.subTest(source=source_id):
                self.assertEqual(record["url"], url)
                self.assertEqual(record["licence"], raw.get("licence", SENTINEL))
                self.assertEqual(record["access_restriction"],
                                 raw.get("access_restriction", SENTINEL))
                if "retrieval_date" in raw:
                    self.assertEqual(record["retrieval_date"], raw["retrieval_date"])
                if "verification_state" in raw:
                    self.assertEqual(record["verification_state"], raw["verification_state"])
                if increment == "increment-04":
                    self.assertEqual(record["retrieval_date"], raw["access_date"])
                if increment == "increment-01":
                    self.assertEqual(record["retrieval_date"], raw["accessed"])
                    self.assertEqual(record["verification_state"], raw["review_level"])

    def test_in_place_extension_covers_the_unpinned_registers(self):
        """increment-02 carries the fields itself; increment-01 carries the two new CSV columns."""
        for source in read("research/increment-02/sources.json")["sources"]:
            with self.subTest(source=source["id"]):
                for field in NEW_FIELDS:
                    self.assertIn(field, source,
                                  "increment-02 record lost its in-place provenance field")
        header = next(source_csv_rows())
        for field in ("licence", "access_restriction"):
            self.assertIn(field, header, "increment-01 CSV dropped its " + field + " column")
        blocked = [r["increment"] for r in self.register["registers"] if not r["in_place_extension"]]
        self.assertEqual(blocked, ["increment-03", "increment-04"])
        for row in self.register["registers"]:
            if not row["in_place_extension"]:
                self.assertIn("test_consolidated_evidence", row["blocking_gate"],
                              "a pin-blocked register must name the gate that blocks it")

    def test_recorded_coverage_equals_the_measured_register(self):
        measured = {
            "source_record_count": len(self.records),
            "licence_field_count": sum(1 for r in self.records if "licence" in r),
            "declared_licence_count": sum(1 for r in self.records
                                          if r["licence"] != SENTINEL),
            "access_restriction_field_count": sum(1 for r in self.records
                                                  if "access_restriction" in r),
            "declared_access_restriction_count": sum(1 for r in self.records
                                                     if r["access_restriction"] != SENTINEL),
            "retrieval_date_field_count": sum(
                1 for r in self.records if DATE.match(r["retrieval_date"])),
            "per_source_retrieval_date_count": sum(
                1 for r in self.records if r["retrieval_date_basis"] == "PER_SOURCE_REGISTERED_VALUE"),
            "register_level_retrieval_date_count": sum(
                1 for r in self.records
                if r["retrieval_date_basis"] == "REGISTER_LEVEL_DATE_FIELD"),
            "verification_state_field_count": sum(1 for r in self.records
                                                  if "verification_state" in r),
            "in_place_extended_record_count": sum(
                1 for r in self.records if r["new_provenance_fields_in_place"]),
        }
        self.assertEqual(measured, self.register["coverage"])

    def test_coverage_floors_are_monotonic(self):
        """Recorded floors may only be met or exceeded, so coverage can grow but never regress."""
        coverage = self.register["coverage"]
        floors = self.register["measurement_floors"]
        self.assertTrue(floors, "no monotonic floor recorded")
        for key, floor in sorted(floors.items()):
            with self.subTest(metric=key):
                name = key[:-4]
                self.assertIn(name, coverage, "floor names an unmeasured metric: " + key)
                self.assertGreaterEqual(coverage[name], floor,
                                        "%s regressed below its recorded floor (%s < %s)"
                                        % (name, coverage[name], floor))

    def test_undisclosed_licence_posture_is_written_up_as_a_gap(self):
        """The register may only stay silent about a gap it actually records."""
        coverage = self.register["coverage"]
        gaps = " ".join(self.register["acknowledged_gaps"]).lower()
        if coverage["declared_licence_count"] < coverage["licence_field_count"]:
            self.assertIn("licence", gaps,
                          "unassessed licence fields must appear in acknowledged_gaps")
        if coverage["declared_access_restriction_count"] < coverage["access_restriction_field_count"]:
            self.assertIn("access-restriction", gaps,
                          "unassessed access_restriction fields must be written up as a gap")
        self.assertNotIn("rights cleared", gaps)
        self.assertNotIn("licence cleared", gaps)

    def test_registers_cover_every_increment_and_field_vocabulary_is_closed(self):
        increments = {r["increment"] for r in self.records}
        self.assertEqual(increments, {"increment-01", "increment-02", "increment-03", "increment-04"})
        vocabulary = self.register["field_vocabulary"]
        for field in ("licence", "access_restriction", "verification_state"):
            self.assertIn(SENTINEL, vocabulary[field],
                          "the vocabulary must name the explicit gap sentinel")
            for record in self.records:
                self.assertIn(record[field], vocabulary[field],
                              "%s is outside the recorded vocabulary for %s"
                              % (record[field], field))


if __name__ == "__main__":
    unittest.main()
