"""The ROCM binding-layer slice driven through the pinned rocm-bindings-hip distribution.

The exchange asserts against the installed layer itself; a differing pin fails the campaign
rather than skipping, and the absent ROCm runtime is recorded as a refusal, never as an
interoperability claim.
"""
import unittest
from tools import native
from oaif.contract import ROOT, load, InvalidContract

DOC = load(ROOT / "examples/bindings/observation.yaml")
VALUES = ("0", "1", "305419896", "4294967295")


class TestNativeRocmHostBindings(unittest.TestCase):
    def p(self, profile):
        return native.plan(DOC, "count", profile)

    def test_native_rocm_host_bindings(self):
        p = self.p("rocm_host_bindings_u32")
        for v in VALUES:
            with self.subTest(v=v):
                self.assertEqual(native.rocm_host_bindings_u32(DOC, p, v)["value"], v)

    def test_native_rocm_host_bindings_bounds(self):
        p = self.p("rocm_host_bindings_u32")
        for bad in ("4294967296", "-1"):
            with self.subTest(v=bad):
                with self.assertRaises(InvalidContract):
                    native.rocm_host_bindings_u32(DOC, p, bad)


if __name__ == "__main__":
    unittest.main()
