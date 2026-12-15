"""Review-only isolated SDK generation, build, install and source consumers."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from conformance.check_sdk_install import verify_consumer_tests

ROOT = Path(__file__).resolve().parents[1]
SDK = ROOT / "sdk/review-counter"


class CounterSDKReviewTests(unittest.TestCase):
    def test_generation(self):
        subprocess.run(["node", str(ROOT / "generators/check_counter_review.mjs"), "--check"],
                       cwd=ROOT, check=True, timeout=30)

    def test_installed_native_consumers(self):
        with tempfile.TemporaryDirectory() as d:
            build, prefix = Path(d)/"build", Path(d)/"prefix"
            def run(args):
                subprocess.run(args, cwd=d, check=True, timeout=90)
            run(["cmake", "-S", str(SDK), "-B", str(build), "-DCMAKE_BUILD_TYPE=Release",
                 "-DCMAKE_INSTALL_LIBDIR=lib", "-DCMAKE_INSTALL_INCLUDEDIR=include"])
            run(["cmake", "--build", str(build), "--config", "Release"])
            run(["cmake", "--install", str(build), "--config", "Release", "--prefix", str(prefix)])
            for compiler, standard, language in (("cc", "c11", "c"), ("c++", "c++11", "c++")):
                exe = Path(d)/("consumer-"+language)
                run([compiler, "-std="+standard, "-Wall", "-Wextra", "-Werror",
                     "-I"+str(prefix/"include"), "-x", language, str(SDK/"consumer.c"),
                     "-x", "none", str(prefix/"lib/liboaif_counter_review.a"), "-o", str(exe)])
                run([str(exe)])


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
