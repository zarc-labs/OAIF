"""The Franca IDL slice driven through the pinned franca-idl parser.

The exchange asserts against the installed parser itself; a differing pin fails the campaign
rather than skipping, and no generated binding or transport is involved.
"""
import unittest
from tools import native
from oaif.contract import ROOT, load, InvalidContract

DOC = load(ROOT / "examples/bindings/observation.yaml")
VALUES = ("0", "1", "305419896", "4294967295")


class TestNativeFrancaIdl(unittest.TestCase):
    def p(self, profile):
        return native.plan(DOC, "count", profile)

    def test_native_franca_idl(self):
        p = self.p("franca_idl_u32")
        for v in VALUES:
            with self.subTest(v=v):
                self.assertEqual(native.franca_idl_u32(DOC, p, v)["value"], v)

    def test_native_franca_idl_bounds(self):
        p = self.p("franca_idl_u32")
        for bad in ("4294967296", "-1"):
            with self.subTest(v=bad):
                with self.assertRaises(InvalidContract):
                    native.franca_idl_u32(DOC, p, bad)


if __name__ == "__main__":
    unittest.main()
