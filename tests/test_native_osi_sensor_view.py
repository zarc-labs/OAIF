"""The OSI-shaped slice driven through the pinned protobuf runtime and compiler.

The schema is repository-authored, not the published ASAM OSI schema; a differing pin fails
the campaign rather than skipping, and no simulator, peer or socket is involved.
"""
import unittest
from tools import native
from oaif.contract import ROOT, load, InvalidContract

DOC = load(ROOT / "examples/bindings/observation.yaml")
VALUES = ("0", "1", "305419896", "4294967295")


class TestNativeOsiSensorView(unittest.TestCase):
    def p(self, profile):
        return native.plan(DOC, "count", profile)

    def test_native_osi_sensor_view(self):
        p = self.p("osi_sensor_view_u32")
        for v in VALUES:
            with self.subTest(v=v):
                self.assertEqual(native.osi_sensor_view_u32(DOC, p, v)["value"], v)

    def test_native_osi_sensor_view_bounds(self):
        p = self.p("osi_sensor_view_u32")
        for bad in ("4294967296", "-1"):
            with self.subTest(v=bad):
                with self.assertRaises(InvalidContract):
                    native.osi_sensor_view_u32(DOC, p, bad)


if __name__ == "__main__":
    unittest.main()
