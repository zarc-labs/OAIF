"""The AIS-140 reference slice exercised through its own pinned third-party parser, not an OAIF codec.

Missing SDKs fail the campaign; nothing here skips.
"""
import unittest
from tools import native
from oaif.contract import ROOT, load, InvalidContract

DOC = load(ROOT / "examples/bindings/observation.yaml")
VALUES = ("0", "1", "305419896", "4294967295")


class TestNativeAis140Packet(unittest.TestCase):
    def p(self, profile):
        return native.plan(DOC, "count", profile)

    def test_native_ais140_packet(self):
        p = self.p("ais140_packet_u32")
        for v in VALUES:
            with self.subTest(v=v):
                self.assertEqual(native.ais140_packet_u32(DOC, p, v)["value"], v)
        with self.assertRaises(InvalidContract):
            native.ais140_packet_u32(DOC, p, "4294967296")
        with self.assertRaises(InvalidContract):
            native.ais140_packet_u32(DOC, p, "-1")


if __name__ == "__main__":
    unittest.main()
