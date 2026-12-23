"""The IEEE 802.1 priority-tag / 802.1AB discovery-frame slice on the pinned scapy models.

Every claim lives in the exchange itself: tag control information is split into priority,
drop-preferred and identifier and reassembled field for field, and no switch, queue, gating,
preemption or time-synchronisation behaviour is asserted.
"""
import unittest

from tools import native
from oaif.contract import ROOT, load, InvalidContract

DOC = load(ROOT / "examples/bindings/observation.yaml")
VALUES = ("0", "1", "305419896", "4294967295")


class TestNativeTsn(unittest.TestCase):
    def p(self, profile):
        return native.plan(DOC, "count", profile)

    def test_native_tsn_8021q_frame(self):
        p = self.p("tsn_8021q_frame_u32")
        for v in VALUES:
            with self.subTest(v=v):
                self.assertEqual(native.tsn_8021q_frame_u32(DOC, p, v)["value"], v)
        for bad in ("4294967296", "-1"):
            with self.subTest(v=bad):
                with self.assertRaises(InvalidContract):
                    native.tsn_8021q_frame_u32(DOC, p, bad)


if __name__ == "__main__":
    unittest.main()
