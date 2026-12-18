# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""model-metadata CMake gate: the root project configures, builds and passes the model-metadata
native semantic test with the new generated-metadata target. Review-only.
"""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipIf(shutil.which("cmake") is None, "cmake unavailable")
@unittest.skipIf(shutil.which("ninja") is None, "ninja unavailable")
class D07CMakeBuildTests(unittest.TestCase):
    def test_configure_build_and_ctest(self):
        with tempfile.TemporaryDirectory() as directory:
            build = Path(directory) / "build"
            configure = subprocess.run(
                ["cmake", "-S", str(ROOT), "-B", str(build), "-G", "Ninja",
                 "-DCMAKE_BUILD_TYPE=Release"],
                cwd=directory, capture_output=True, text=True, timeout=180)
            self.assertEqual(configure.returncode, 0, configure.stderr)
            built = subprocess.run(["cmake", "--build", str(build)],
                                   cwd=directory, capture_output=True, text=True,
                                   timeout=300)
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            inventory = subprocess.run(
                ["ctest", "--test-dir", str(build), "-N", "--show-only=json-v1"],
                cwd=directory, capture_output=True, text=True, timeout=60)
            self.assertEqual(inventory.returncode, 0, inventory.stderr)
            names = sorted(test["name"] for test in json.loads(inventory.stdout)["tests"])
            self.assertIn("model_metadata_test", names)
            tested = subprocess.run(
                ["ctest", "--test-dir", str(build), "-R", "model_metadata_test",
                 "--output-on-failure", "--no-tests=error"],
                cwd=directory, capture_output=True, text=True, timeout=120)
            self.assertEqual(tested.returncode, 0, tested.stdout + tested.stderr)
            self.assertIn("100% tests passed", tested.stdout)


if __name__ == "__main__":
    unittest.main()