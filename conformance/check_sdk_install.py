# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Build and consume the local review C SDK from an isolated install prefix."""
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(args, cwd):
    subprocess.run(args,cwd=cwd,check=True,timeout=90)


def verify_consumer_tests(build, root):
    command = ["ctest", "--test-dir", str(build), "-C", "Release"]
    inventory = subprocess.run(command + ["--show-only=json-v1"], cwd=root,
                               check=True, capture_output=True, text=True, timeout=90)
    tests = json.loads(inventory.stdout)["tests"]
    names = sorted(test["name"] for test in tests)
    if names != ["c_consumer", "cpp_consumer"]:
        raise RuntimeError(f"Installed consumer test inventory differs: {names}")
    # CTest 3.20 can return success when a discovered test is disabled or skipped.
    # Require explicit per-test pass results without raising the minimum CMake version.
    result = subprocess.run(command + ["--output-on-failure", "--no-tests=error"],
                            cwd=root, capture_output=True, text=True, timeout=90,
                            env={**os.environ, "LC_ALL": "C"})
    print(result.stdout, end="")
    print(result.stderr, end="")
    result.check_returncode()
    passed = re.findall(r"^\s*\d+/\d+\s+Test\s+#\d+:\s+(\S+)\s+\.+\s+Passed\s+[0-9.]+\s+sec\s*$",
                        result.stdout, re.MULTILINE)
    if sorted(passed) != names:
        raise RuntimeError(f"Installed consumer tests did not all pass: {passed}")


def main():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        build, prefix, consumer = root/"build", root/"prefix", root/"consumer"
        run(["cmake","-S",str(ROOT),"-B",str(build),"-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_INSTALL_LIBDIR=lib",
             "-DCMAKE_INSTALL_INCLUDEDIR=include"],root)
        run(["cmake","--build",str(build),"--config","Release"],root)
        run(["cmake","--install",str(build),"--config","Release","--prefix",str(prefix)],root)
        # Move the installation before discovery to test relocatability.
        relocated = root/"relocated"
        prefix.rename(relocated)
        prefix = relocated
        config = prefix/"lib"/"cmake"/"OAIFReview"
        if not (config/"OAIFReviewConfig.cmake").is_file():
            raise RuntimeError("installed package configuration missing")
        shutil.copytree(ROOT/"examples/native/sdk_consumer",consumer)
        run(["cmake","-S",str(consumer),"-B",str(root/"consumer-build"),
             "-DCMAKE_BUILD_TYPE=Release",f"-DOAIFReview_DIR={config}",
             "-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF","-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF"],root)
        run(["cmake","--build",str(root/"consumer-build"),"--config","Release"],root)
        verify_consumer_tests(root/"consumer-build", root)
        # Optional unknown components must be explicitly unavailable, even
        # when the caller's prior discovery variables contain a stale value.
        optional = root/"optional-component"
        optional.mkdir()
        (optional/"CMakeLists.txt").write_text(
            "cmake_minimum_required(VERSION 3.20)\n"
            "project(OptionalComponent LANGUAGES C)\n"
            "set(OAIFReview_not_a_component_FOUND TRUE)\n"
            "find_package(OAIFReview CONFIG REQUIRED COMPONENTS numeric OPTIONAL_COMPONENTS not_a_component)\n"
            "if(NOT OAIFReview_numeric_FOUND OR OAIFReview_not_a_component_FOUND)\n"
            "  message(FATAL_ERROR \"component result incorrect\")\n"
            "endif()\n",
            encoding="utf-8", newline="")
        run(["cmake","-S",str(optional),"-B",str(root/"optional-build"),
             f"-DOAIFReview_DIR={config}", "-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF",
             "-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF"],root)
        # A required unknown component must not be reported as available.
        missing = root/"missing-component"
        missing.mkdir()
        (missing/"CMakeLists.txt").write_text(
            "cmake_minimum_required(VERSION 3.20)\n"
            "project(MissingComponent LANGUAGES C)\n"
            "set(OAIFReview_not_a_component_FOUND TRUE)\n"
            "find_package(OAIFReview CONFIG REQUIRED COMPONENTS not_a_component)\n",
            encoding="utf-8", newline="")
        refused = subprocess.run(["cmake","-S",str(missing),"-B",str(root/"missing-build"),
            f"-DOAIFReview_DIR={config}", "-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF",
            "-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF"], cwd=root,
            capture_output=True,text=True,timeout=90)
        if refused.returncode == 0 or "OAIFReview_FOUND" not in refused.stdout + refused.stderr:
            raise RuntimeError("unknown required component did not produce expected refusal")
    print("Installed review C and C++ consumer checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
