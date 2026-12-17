# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only installed CTest inventory regression."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from conformance.check_sdk_install import verify_consumer_tests


class InstalledSDKInventoryTests(unittest.TestCase):
    def test_installed_consumer_inventory(self):
        for names in (("c_consumer", "cpp_consumer"), (), ("c_consumer",),
                      ("c_consumer", "cpp_consumer", "other")):
            with self.subTest(names=names), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                build = root / "build"
                (root / "CMakeLists.txt").write_text(
                    "cmake_minimum_required(VERSION 3.20)\n"
                    "project(ConsumerInventory NONE)\n"
                    "enable_testing()\n" + "".join(
                        f"add_test(NAME {name} COMMAND ${{CMAKE_COMMAND}} -E true)\n"
                        for name in names), encoding="utf-8")
                subprocess.run(["cmake", "-S", str(root), "-B", str(build)],
                               check=True, capture_output=True, timeout=90)
                if names == ("c_consumer", "cpp_consumer"):
                    verify_consumer_tests(build, root)
                else:
                    with self.assertRaisesRegex(RuntimeError, "test inventory differs"):
                        verify_consumer_tests(build, root)
