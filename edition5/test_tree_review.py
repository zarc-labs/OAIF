import unittest

from tree_review import inspect


class TreeReview(unittest.TestCase):
    def test_links(self):
        value = b"See [missing](gone.md), [present](ok.md) and `[example](fake.md)`."
        _, problems = inspect("doc/read.md", value, {"doc/ok.md"})
        self.assertEqual(problems, ["link review line 1 gone.md"])

    def test_duplicate(self):
        fixture = "tck/fixtures/TCK-INVALID_INPUTS/refusal/duplicate-key.json"
        value = b'{"a":1,"a":2}'
        self.assertIn("expected-duplicate-rejection", inspect(fixture, value, set())[0])
        with self.assertRaises(ValueError):
            inspect(fixture, b'{"a":1}', set())
        with self.assertRaisesRegex(ValueError, "E_DUPLICATE"):
            inspect("normal.json", value, set())
