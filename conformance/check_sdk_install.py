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

# Each leg is bounded. The root review project is the expensive one: it now
# registers the whole native CTest surface (three libraries plus the model-metadata,
# numeric-example and numeric-semantics evaluator programs) and the review build is
# exercised on a Windows runner too, where the default multi-config generator
# compiles those targets one process at a time. The bound stays finite on purpose:
# a hung configure must fail the leg, not the job.
ROOT_LEG_TIMEOUT = 300
CONSUMER_LEG_TIMEOUT = 90


def run(args, cwd, timeout=CONSUMER_LEG_TIMEOUT):
    subprocess.run(args,cwd=cwd,check=True,timeout=timeout)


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
             "-DCMAKE_INSTALL_INCLUDEDIR=include"],root,ROOT_LEG_TIMEOUT)
        run(["cmake","--build",str(build),"--config","Release"],root,ROOT_LEG_TIMEOUT)
        run(["cmake","--install",str(build),"--config","Release","--prefix",str(prefix)],root,ROOT_LEG_TIMEOUT)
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
        # OAIF-B01: the advertised model-metadata component must resolve under the
        # name the root project exports, set its _FOUND variable, and yield a target
        # that compiles, links and runs against the installed header.
        component = root/"component"
        component.mkdir()
        (component/"CMakeLists.txt").write_text(
            "cmake_minimum_required(VERSION 3.20)\n"
            "project(ComponentConsumer LANGUAGES C)\n"
            "enable_testing()\n"
            "find_package(OAIFReview CONFIG REQUIRED COMPONENTS model_metadata)\n"
            "if(NOT OAIFReview_model_metadata_FOUND)\n"
            "  message(FATAL_ERROR \"model_metadata component not reported as found\")\n"
            "endif()\n"
            "add_executable(component_check component_check.c)\n"
            "target_link_libraries(component_check PRIVATE OAIFReview::model_metadata)\n"
            "add_test(NAME component_check COMMAND component_check)\n",
            encoding="utf-8", newline="")
        (component/"component_check.c").write_text(
            '#include "oaif/model_metadata/model_metadata.h"\n'
            "#include <string.h>\n"
            "int main(void) {\n"
            "    if (oaif_model_metadata_model_count() != 6u) return 1;\n"
            "    if (strcmp(oaif_model_metadata_unit_scale_denominator(45u),"
            " \"1000000\") != 0) return 2;\n"
            "    if (oaif_model_metadata_unit_id(46u) != NULL) return 3;\n"
            "    return 0;\n"
            "}\n", encoding="utf-8", newline="")
        run(["cmake","-S",str(component),"-B",str(root/"component-build"),
             "-DCMAKE_BUILD_TYPE=Release",f"-DOAIFReview_DIR={config}",
             "-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF",
             "-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF"],root)
        run(["cmake","--build",str(root/"component-build"),"--config","Release"],root)
        run(["ctest","--test-dir",str(root/"component-build"),"-C","Release",
             "--output-on-failure","--no-tests=error"],root)
        # The retired campaign codename is not a component and must not resolve:
        # governance/codename-cutover-decision-2026-12-18.json renamed the public
        # CMake surface to model_metadata and publishes no alias.
        retired = root/"retired-component"
        retired.mkdir()
        (retired/"CMakeLists.txt").write_text(
            "cmake_minimum_required(VERSION 3.20)\n"
            "project(RetiredComponent LANGUAGES NONE)\n"
            "find_package(OAIFReview CONFIG REQUIRED COMPONENTS d07_model_metadata)\n",
            encoding="utf-8", newline="")
        stale = subprocess.run(["cmake","-S",str(retired),"-B",str(root/"retired-build"),
            f"-DOAIFReview_DIR={config}", "-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF",
            "-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF"], cwd=root,
            capture_output=True,text=True,timeout=90)
        if stale.returncode == 0:
            raise RuntimeError("retired codename component still resolves as required")
    print("Installed review C and C++ consumer checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
