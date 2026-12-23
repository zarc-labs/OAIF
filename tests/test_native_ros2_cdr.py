"""The ROS 2 CDR slice driven through the pinned rosbags codec and typestore.

The exchange asserts against the installed library itself; a differing pin fails the campaign
rather than skipping, and no ROS graph, transport or participant is contacted.
"""
import unittest
from tools import native
from oaif.contract import ROOT, load, InvalidContract

DOC = load(ROOT / "examples/bindings/observation.yaml")
VALUES = ("0", "1", "305419896", "4294967295")


class TestNativeRos2Cdr(unittest.TestCase):
    def p(self, profile):
        return native.plan(DOC, "count", profile)

    def test_native_ros2_cdr(self):
        p = self.p("ros2_cdr_u32")
        for v in VALUES:
            with self.subTest(v=v):
                self.assertEqual(native.ros2_cdr_u32(DOC, p, v)["value"], v)

    def test_native_ros2_cdr_bounds(self):
        p = self.p("ros2_cdr_u32")
        for bad in ("4294967296", "-1"):
            with self.subTest(v=bad):
                with self.assertRaises(InvalidContract):
                    native.ros2_cdr_u32(DOC, p, bad)


if __name__ == "__main__":
    unittest.main()
