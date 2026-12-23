"""The ASAM OpenSCENARIO slice driven through the pinned scenariogeneration model.

Every claim lives in the exchange itself; a differing pin fails the campaign
rather than skipping, and the authored document is measured, not assumed.
"""
import unittest
from tools import native
from oaif.contract import ROOT, load, InvalidContract

DOC = load(ROOT / "examples/bindings/observation.yaml")
VALUES = ("0", "1", "305419896", "4294967295")


class NativeOpenscenario(unittest.TestCase):
    def p(self, profile):
        return native.plan(DOC, "count", profile)

    def test_native_openscenario(self):
        p = self.p("openscenario_u32")
        for v in VALUES:
            with self.subTest(v=v):
                self.assertEqual(native.openscenario_u32(DOC, p, v)["value"], v)

    def test_native_openscenario_bounds(self):
        p = self.p("openscenario_u32")
        for bad in ("4294967296", "-1"):
            with self.subTest(v=bad):
                with self.assertRaises(InvalidContract):
                    native.openscenario_u32(DOC, p, bad)


if __name__ == "__main__":
    unittest.main()
