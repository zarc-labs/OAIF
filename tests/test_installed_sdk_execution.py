# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Verify installed-consumer execution cannot pass with skipped or disabled cases."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from conformance.check_sdk_install import verify_consumer_tests


class InstalledSDKExecutionTests(unittest.TestCase):
    def test_ctest_execution_outcomes(self):
        for mode in ("normal", "disabled", "skip", "failed", "missing", "extra"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                build = root / "build"
                fixture = (
                    "cmake_minimum_required(VERSION 3.20)\n"
                    "project(ConsumerExecution NONE)\n"
                    "enable_testing()\n"
                    "add_test(NAME c_consumer COMMAND ${CMAKE_COMMAND} -E true)\n"
                )
                if mode != "missing":
                    outcome = "false" if mode == "failed" else "true"
                    fixture += "add_test(NAME cpp_consumer COMMAND ${CMAKE_COMMAND} -E " + outcome + ")\n"
                if mode == "extra":
                    fixture += "add_test(NAME other COMMAND ${CMAKE_COMMAND} -E true)\n"
                if mode == "disabled":
                    fixture += "set_tests_properties(cpp_consumer PROPERTIES DISABLED TRUE)\n"
                if mode == "skip":
                    fixture += "set_tests_properties(cpp_consumer PROPERTIES SKIP_RETURN_CODE 0)\n"
                (root / "CMakeLists.txt").write_text(fixture, encoding="utf-8")
                subprocess.run(["cmake", "-S", str(root), "-B", str(build)],
                               check=True, capture_output=True, timeout=90)
                if mode == "normal":
                    verify_consumer_tests(build, root)
                elif mode == "failed":
                    with self.assertRaises(subprocess.CalledProcessError):
                        verify_consumer_tests(build, root)
                elif mode in ("missing", "extra"):
                    with self.assertRaisesRegex(RuntimeError, "test inventory differs"):
                        verify_consumer_tests(build, root)
                else:
                    with self.assertRaisesRegex(RuntimeError, "tests did not all pass"):
                        verify_consumer_tests(build, root)
