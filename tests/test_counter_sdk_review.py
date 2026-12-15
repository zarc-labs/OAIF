"""Review-only isolated SDK generation, build, install and source consumers."""
from pathlib import Path
import subprocess
import tempfile
import unittest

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
