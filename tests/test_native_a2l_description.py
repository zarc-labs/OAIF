"""The ASAM A2L description slice driven through the pinned a2lmodel parser.

Every claim lives in the exchange itself; a differing pin fails the campaign
rather than skipping, and the model's lossy write-back is asserted, not excused.
"""
import unittest
from tools import native
from oaif.contract import ROOT, load, InvalidContract

DOC = load(ROOT / "examples/bindings/observation.yaml")
VALUES = ("0", "1", "305419896", "4294967295")


class NativeA2lDescription(unittest.TestCase):
    def p(self, profile):
        return native.plan(DOC, "count", profile)

    def test_native_a2l_description(self):
        p = self.p("a2l_description_u32")
        for v in VALUES:
            with self.subTest(v=v):
                self.assertEqual(native.a2l_description_u32(DOC, p, v)["value"], v)

    def test_native_a2l_description_bounds(self):
        p = self.p("a2l_description_u32")
        for bad in ("4294967296", "-1"):
            with self.subTest(v=bad):
                with self.assertRaises(InvalidContract):
                    native.a2l_description_u32(DOC, p, bad)


if __name__ == "__main__":
    unittest.main()
