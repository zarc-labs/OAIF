"""Positive and negative review metamodel metadata checks."""
from copy import deepcopy
import unittest

from metamodel.validate_review import BASE, ROOT, read, validate, validate_types


class ReviewMetamodelTests(unittest.TestCase):
    def setUp(self):
        self.model = read(BASE / "contracts.json")
        self.coverage = read(BASE / "coverage.json")
        self.registry = read(ROOT / "registry/draft-interfaces.json")
        self.candidates = read(ROOT / "requirements/draft-increment-01/candidates.json")
        self.types = read(BASE / "types.json")

    def check(self, model=None, coverage=None):
        validate(model if model is not None else self.model,
                 coverage if coverage is not None else self.coverage,
                 self.registry, self.candidates)

    def test_valid(self):
        self.check()
        validate_types(self.types)

    def test_missing_attribute(self):
        del self.model["contracts"][0]["attributes"]["scope"]
        with self.assertRaises(ValueError):
            self.check()

    def test_missing_rationale(self):
        self.model["contracts"][0]["attributes"]["recovery"]["detail"] = ""
        with self.assertRaises(ValueError):
            self.check()

    def test_false_admission(self):
        self.model["normative_admission"] = True
        with self.assertRaises(ValueError):
            self.check()

    def test_unknown_requirement(self):
        self.model["contracts"][0]["requirements"] = ["unknown"]
        with self.assertRaises(ValueError):
            self.check()

    def test_false_coverage(self):
        self.coverage["entries"][0]["disposition"] = "WORKED_METADATA_EXAMPLE"
        with self.assertRaises(ValueError):
            self.check()

    def test_missing_coverage(self):
        self.coverage["entries"].pop()
        with self.assertRaises(ValueError):
            self.check()

    def test_reversed_integer_bounds(self):
        self.types["types"][0]["lower"] = "2147483648"
        with self.assertRaises(ValueError):
            validate_types(self.types)

    def test_noncanonical_integer_bound(self):
        self.types["types"][0]["lower"] = "-0"
        with self.assertRaises(ValueError):
            validate_types(self.types)

    def test_zero_scale_denominator(self):
        self.types["units"][0]["scale"]["denominator"] = "0"
        with self.assertRaises(ValueError):
            validate_types(self.types)

    def test_dimension_mismatch(self):
        self.types["quantities"][0]["declared_unit"] = "example.unit.ms"
        with self.assertRaises(ValueError):
            validate_types(self.types)

    def test_lost_clock_cannot_have_time_fields(self):
        self.types["clock_variants"][-1]["required"] = ["timestamp_ms"]
        with self.assertRaises(ValueError):
            validate_types(self.types)
