"""Review-only isolated SDK generation, build, install and source consumers."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SDK = ROOT / "sdk/review-counter"

# OR-1 (TR-23/O2): fixed-order compiler fallback so the test does not fail on
# machines where a single hardcoded compiler name is absent.
C_COMPILER_CANDIDATES = ("cc", "gcc", "clang")
CXX_COMPILER_CANDIDATES = ("c++", "g++", "clang++")


def resolve_compiler(candidates):
    """Return the first candidate executable found on PATH, or None."""
    for name in candidates:
        found = shutil.which(name)
        if found:
            return found
    return None


def compiler_version_line(compiler):
    """First line of `compiler --version`, for honest attribution in logs."""
    try:
        proc = subprocess.run([compiler, "--version"], capture_output=True,
                              text=True, timeout=30)
        return (proc.stdout or proc.stderr or "").strip().splitlines()[0]
    except (OSError, subprocess.SubprocessError, IndexError):
        return "<version probe unavailable>"


class CounterSDKReviewTests(unittest.TestCase):
    def test_generation(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C077 (see conformance/verification_disposition.py).
        subprocess.run(["node", str(ROOT / "generators/check_counter_review.mjs"), "--check"],
                       cwd=ROOT, check=True, timeout=30)

    def test_installed_native_consumers(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C027 (see conformance/verification_disposition.py).
        c_compiler = resolve_compiler(C_COMPILER_CANDIDATES)
        cxx_compiler = resolve_compiler(CXX_COMPILER_CANDIDATES)
        if c_compiler is None and cxx_compiler is None:
            self.skipTest("no C/C++ compiler found (tried "
                          + ", ".join(C_COMPILER_CANDIDATES + CXX_COMPILER_CANDIDATES) + ")")
        # Observable record of which compiler produced this evidence (OR-1).
        self.resolved_compilers = {"c": c_compiler, "c++": cxx_compiler}
        print("[OR-1] resolved C compiler:   " +
              (c_compiler + " (" + compiler_version_line(c_compiler) + ")")
              if c_compiler else "[OR-1] resolved C compiler:   none", flush=True)
        print("[OR-1] resolved C++ compiler: " +
              (cxx_compiler + " (" + compiler_version_line(cxx_compiler) + ")")
              if cxx_compiler else "[OR-1] resolved C++ compiler: none", flush=True)
        with tempfile.TemporaryDirectory() as d:
            build, prefix = Path(d)/"build", Path(d)/"prefix"
            def run(args):
                subprocess.run(args, cwd=d, check=True, timeout=90)
            run(["cmake", "-S", str(SDK), "-B", str(build), "-DCMAKE_BUILD_TYPE=Release",
                 "-DCMAKE_INSTALL_LIBDIR=lib", "-DCMAKE_INSTALL_INCLUDEDIR=include"])
            run(["cmake", "--build", str(build), "--config", "Release"])
            run(["cmake", "--install", str(build), "--config", "Release", "--prefix", str(prefix)])
            # The installed static archive keeps the target name; the extension
            # depends on the platform toolchain (lib*.a on Unix toolchains,
            # *.lib on MSVC-style generators). Exactly one archive must exist.
            archives = sorted((prefix / "lib").glob("*oaif_counter_review*"))
            self.assertEqual(len(archives), 1,
                             "expected exactly one installed static archive in "
                             + str(prefix / "lib") + ", got " + str(archives))
            library = archives[0]
            print("[OR-1] linking against installed archive: " + str(library), flush=True)
            for compiler, standard, language in ((c_compiler, "c11", "c"),
                                                 (cxx_compiler, "c++11", "c++")):
                exe = Path(d)/("consumer-"+language)
                if compiler is None:
                    # Explicit, non-silent skip notice for the missing language.
                    print("[OR-1] skipped language " + language + ": no compiler among "
                          + ", ".join(CXX_COMPILER_CANDIDATES if language == "c++"
                                      else C_COMPILER_CANDIDATES), flush=True)
                    continue
                run([compiler, "-std="+standard, "-Wall", "-Wextra", "-Werror",
                     "-I"+str(prefix/"include"), "-x", language, str(SDK/"consumer.c"),
                     "-x", "none", str(library), "-o", str(exe)])
                run([str(exe)])
