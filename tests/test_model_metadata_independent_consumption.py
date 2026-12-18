# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""model-metadata independent consumption: run the SDK consumer examples from a COPY of
the tree outside the repository checkout (same evidence style as CI's
outside-checkout verification). Review-only; no normative admission.
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _copy_tree(destination):
    shutil.copytree(ROOT, destination,
                    ignore=shutil.ignore_patterns(".git", "__pycache__", "build"))
    return destination


@unittest.skipIf(shutil.which("node") is None, "node unavailable")
class D07IndependentConsumptionTests(unittest.TestCase):
    def test_all_consumer_examples_run_from_outside_checkout_copy(self):
        compiler = (shutil.which("cc") or shutil.which("gcc") or shutil.which("clang"))
        if compiler is None:
            self.skipTest("no C compiler available")
        with tempfile.TemporaryDirectory() as directory:
            copied = _copy_tree(Path(directory) / "oaif-copy")
            examples = copied / "sdk" / "consumer-examples"
            python_result = subprocess.run(
                [sys.executable, str(examples / "consume_model_metadata.py")],
                cwd=copied, capture_output=True, text=True, timeout=60)
            self.assertEqual(python_result.returncode, 0, python_result.stderr)
            self.assertIn("model-metadata Python consumer OK", python_result.stdout)
            js_result = subprocess.run(
                ["node", str(examples / "consume_model_metadata.mjs")],
                cwd=copied, capture_output=True, text=True, timeout=60)
            self.assertEqual(js_result.returncode, 0, js_result.stderr)
            self.assertIn("model-metadata JavaScript consumer OK", js_result.stdout)
            exe = Path(directory) / "d07_outside_consumer"
            subprocess.run([compiler, "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-pedantic", "-I", str(copied / "bindings/c/include"),
                            str(examples / "model_metadata_consumer.c"),
                            str(copied / "bindings/c/model_metadata.c"),
                            "-o", str(exe)], check=True, timeout=120)
            c_result = subprocess.run([str(exe)], capture_output=True, text=True,
                                      timeout=30)
            self.assertEqual(c_result.returncode, 0, c_result.stdout + c_result.stderr)
            self.assertIn("model-metadata C consumer OK", c_result.stdout)
            # The copy must still regenerate byte-identical artifacts (determinism
            # outside the checkout).
            regen = subprocess.run(
                [sys.executable, "-m", "generators.model_metadata", "--check"],
                cwd=copied, capture_output=True, text=True, timeout=60)
            self.assertEqual(regen.returncode, 0, regen.stderr)


if __name__ == "__main__":
    unittest.main()