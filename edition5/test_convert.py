import unittest

from convert import collection, definition
from observations import exact, accept
from wire import encode, unpack


class Conversion(unittest.TestCase):
    def test_collection(self):
        modules = collection()["modules"]
        self.assertEqual(len(modules), 25)
        profiles = [m["observations"] for m in modules.values()]
        self.assertEqual(sum(len(p["members"]) for p in profiles), 410)
        self.assertEqual(sum(len(p["definitions"]) for p in profiles), 869)

    def test_numbers(self):
        self.assertEqual(exact("18446744073709551615", "uint64"), 2**64 - 1)
        for text in ["18446744073709551616", "1/2", "-1", "01"]:
            with self.assertRaises(ValueError):
                exact(text, "uint64")
        with self.assertRaises(ValueError):
            exact("2/4", "rational")

    def test_optional(self):
        profile = {"members": {"sample": {"payload": "R"}}, "definitions": {
            "R": {"kind": "record", "required": {"time": "uint64"}, "optional": {"text": "T"}},
            "T": {"kind": "utf8", "limit": 2}}}
        accept(profile, "sample", {"time": "0"})
        accept(profile, "sample", {"time": "0", "text": "ab"})
        for value in [{}, {"time": "0", "text": None}, {"time": "0", "text": "\u20ac"}]:
            with self.assertRaises(ValueError):
                accept(profile, "sample", value)

    def test_unmapped_constraints(self):
        with self.assertRaises(ValueError):
            definition({"form": "text", "limit": 12, "min_length": 2})

    def test_envelope(self):
        raw = encode("CLOUDEVENTS", "example", "reading", "1/2", "id")
        self.assertEqual(unpack("CLOUDEVENTS", raw)["value"], "1/2")
        with self.assertRaises(ValueError):
            unpack("CLOUDEVENTS", raw.replace(b"/oaif/example", b"/oaif/other"))
