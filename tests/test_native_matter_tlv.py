"""Binding slices exercised through each technology's own SDK, not an OAIF codec.

Missing SDKs fail the campaign; nothing here skips.
"""
import unittest
from tools import native
from oaif.contract import ROOT, load, InvalidContract

DOC = load(ROOT / "examples/bindings/observation.yaml")
VALUES = ("0", "1", "305419896", "4294967295")
WIDENING = ("0", "255", "256", "65535", "65536", "4294967295")


class TestNativeMatterTlv(unittest.TestCase):
    def p(self, profile):
        return native.plan(DOC, "count", profile)

    def test_native_matter_tlv(self):
        p = self.p("matter_tlv_u32")
        for v in VALUES:
            with self.subTest(v=v):
                self.assertEqual(native.matter_tlv_u32(DOC, p, v)["value"], v)
        for v in WIDENING:
            with self.subTest(v=v):
                self.assertEqual(native.matter_tlv_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.matter_tlv_u32(DOC, p, "4294967296")
        with self.assertRaises(InvalidContract):
            native.matter_tlv_u32(DOC, p, "-1")

    def test_native_matter_tlv_plan_profile(self):
        self.assertEqual(self.p("matter_tlv_u32")["profile"], "matter_tlv_u32")
        with self.assertRaises(InvalidContract):
            native.plan(DOC, "count", "matter_tlv_u31")


if __name__ == "__main__":
    unittest.main()
