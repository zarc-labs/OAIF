"""Site 7 test module for the TSN 802.1 priority-tag / 802.1AB discovery-frame slice.

Modelled on tests/test_native_stack_bindings.py (same DOC, VALUES, self.p(...) shape).
Add to that file or keep as its own module: new test files need no registration.
"""
import unittest

from oaif import native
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
        with self.assertRaises(InvalidContract):
            native.tsn_8021q_frame_u32(DOC, p, "4294967296")


if __name__ == "__main__":
    unittest.main()
