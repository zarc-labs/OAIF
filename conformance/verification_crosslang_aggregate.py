# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle cross-language execution aggregator (standalone, review-only).

Aggregates execution evidence from the existing Python, JavaScript and C11
review evaluators over the SHARED pinned draft vectors. This aggregator
references those vectors and evaluators; it never duplicates or re-declares
them, and it is deliberately registry-free (registration in
``conformance/run_review.py`` / ``governance/draft_registry.py`` is an
integration item because those files are pinned/forbidden).

Each check is executed from the exact working tree with a clean environment.
Missing toolchains are reported honestly as NOT_RUN, never as PASS.
"""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT = 180
# Toolchain binaries each check requires on PATH before execution.
TOOLS = {"native-numeric": ("cc",)}
# Python modules each check imports inside the clean review environment
# (PYTHONNOUSERSITE=1). A missing dependency is recorded as NOT_RUN naming
# the dependency, per the Programme D common rules; never as PASS.
DEPENDENCIES = {"py-observation": ("jsonschema",)}


def fixture(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def golden_total():
    total = 0
    for path in sorted((ROOT / "test-vectors").glob("d08-golden-*.json")):
        total += len(fixture(f"test-vectors/{path.name}")["vectors"])
    return total


def observation_ids():
    vectors = fixture("test-vectors/draft-observation-v1.json")["vectors"]
    return len({vector["id"] for vector in vectors})


def stateful_sections():
    document = fixture("test-vectors/draft-stateful-v1.json")
    return {name: len(document[name])
            for name in ("clock", "sequence", "service", "compatibility")}


def binary32_count():
    return len(fixture("test-vectors/draft-binary32-v1.json")["vectors"])


def numeric_count():
    return len(fixture("test-vectors/draft-numeric-v1.json")["vectors"])


def envelope_count():
    return len(fixture("test-vectors/draft-envelope-json-v1.json")["vectors"])


def python_check(name):
    return [sys.executable, "-B", "-m", "unittest", "discover",
            "-s", "tests", "-p", name, "-v"]


# name -> (language, command, vector source files referenced, marker specs)
# Marker specs: ("unittest",) requires "Ran N tests" with N > 0 and OK.
# ("line", prefix, expected) requires "<prefix><expected>" in the output.
CHECKS = {
    "py-observation": ("python", python_check("test_observation_profile.py"),
                       ["test-vectors/draft-observation-v1.json"], [("unittest",)]),
    "py-numeric": ("python", python_check("test_numeric_profile.py"),
                   ["test-vectors/draft-numeric-v1.json"], [("unittest",)]),
    "py-binary32": ("python", python_check("test_binary32_profile.py"),
                    ["test-vectors/draft-binary32-v1.json"], [("unittest",)]),
    "py-envelope": ("python", python_check("test_observation_envelope_profile.py"),
                    ["test-vectors/draft-observation-envelope-v1.json"], [("unittest",)]),
    "d08-golden": ("python", [sys.executable, "-B", "-m", "conformance.verification_golden_runner"],
                   ["test-vectors/d08-golden-observation-v1.json",
                    "test-vectors/d08-golden-numeric-v1.json",
                    "test-vectors/d08-golden-binary32-v1.json",
                    "test-vectors/d08-golden-envelope-v1.json"],
                   [("line", "verification-bundle golden vectors passed: ", None)]),
    "js-observation": ("javascript", ["node", "conformance/check-observations.mjs"],
                       ["test-vectors/draft-observation-v1.json"],
                       [("line", "JavaScript review vectors passed: ",
                         "observation-ids")]),
    "js-binary32": ("javascript", ["node", "conformance/check-binary32.mjs"],
                    ["test-vectors/draft-binary32-v1.json"],
                    [("line", "Binary32 JavaScript vectors passed: ", "binary32")]),
    "js-envelope": ("javascript", ["node", "conformance/check-envelope-json.mjs"],
                    ["test-vectors/draft-envelope-json-v1.json"],
                    [("line", "Envelope JSON canonical vectors passed: ", "envelope")]),
    "js-stateful": ("javascript", ["node", "conformance/check-stateful.mjs"],
                    ["test-vectors/draft-stateful-v1.json"],
                    [("line", f"JavaScript {name} stateful vectors passed: ", name)
                     for name in ("clock", "sequence", "service", "compatibility")]),
    "native-numeric": ("c11", [sys.executable, "-B", "-m", "conformance.check_numeric_native"],
                       ["test-vectors/draft-numeric-v1.json",
                        "test-vectors/draft-binary32-v1.json"],
                       [("line", "C11 binary32 review vectors passed: ", "binary32"),
                        ("line", "C11 numeric review vectors passed: ", "numeric")]),
}


def expected_marker_value(kind):
    if kind == "binary32":
        return binary32_count()
    if kind == "numeric":
        return numeric_count()
    if kind == "envelope":
        return envelope_count()
    if kind == "observation-ids":
        return observation_ids()
    if kind in ("clock", "sequence", "service", "compatibility"):
        return stateful_sections()[kind]
    return None


def verify(name, result):
    language, _command, _sources, markers = CHECKS[name]
    output = (result.get("stdout") or "") + "\n" + (result.get("stderr") or "")
    if result["status"] != "PASS":
        return result
    evidence = {}
    for spec in markers:
        if spec[0] == "unittest":
            counts = re.findall(r"^Ran ([0-9]+) tests? in [0-9.]+s$", output, re.MULTILINE)
            valid = (len(counts) == 1 and int(counts[0]) > 0
                     and re.search(r"^OK$", output, re.MULTILINE) is not None
                     and re.search(r"^FAILED(?:\s|\(|$)", output, re.MULTILINE) is None)
            evidence["tests_executed"] = int(counts[0]) if len(counts) == 1 else 0
            if not valid:
                result["status"] = "FAIL"
                result["detail"] = "unittest evidence missing"
                return result
        else:
            _kind, prefix, kind = spec
            count = expected_marker_value(kind)
            if count is None and name == "d08-golden":
                match = re.search(re.escape(prefix) + r"([0-9]+) of ([0-9]+)", output)
                valid = match is not None and match.group(1) == match.group(2) \
                    and int(match.group(2)) == golden_total()
                count = int(match.group(2)) if match else 0
            elif count is None:
                match = re.search(re.escape(prefix) + r"([0-9]+)", output)
                valid = match is not None and int(match.group(1)) > 0
                count = int(match.group(1)) if match else 0
            else:
                valid = re.search(re.escape(prefix) + str(count) + r"(?![0-9])",
                                  output) is not None
            if not valid:
                result["status"] = "FAIL"
                result["detail"] = f"expected execution evidence missing: {prefix}"
                return result
            evidence[prefix.strip()] = count
    result["evidence"] = evidence
    return result


def clean_env():
    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    env.update(PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1")
    return env


def missing_dependencies(modules):
    env = clean_env()
    missing = []
    for module in modules:
        probe = subprocess.run([sys.executable, "-B", "-c", f"import {module}"],
                               env=env, capture_output=True, text=True, timeout=30)
        if probe.returncode != 0:
            missing.append(module)
    return missing


def run_check(name, root=ROOT):
    language, command, sources, _markers = CHECKS[name]
    for tool in TOOLS.get(name, ()):
        if shutil.which(tool) is None:
            return {"name": name, "language": language, "status": "NOT_RUN",
                    "detail": f"toolchain unavailable: {tool} not on PATH",
                    "vector_sources": sources}
    missing = missing_dependencies(DEPENDENCIES.get(name, ()))
    if missing:
        return {"name": name, "language": language, "status": "NOT_RUN",
                "detail": "missing dependency in clean review environment: "
                          + ", ".join(missing),
                "vector_sources": sources}
    for source in sources:
        if not (root / source).is_file():
            return {"name": name, "language": language, "status": "NOT_RUN",
                    "detail": f"missing shared vector source: {source}",
                    "vector_sources": sources}
    env = clean_env()
    try:
        completed = subprocess.run(command, cwd=root, env=env,
                                   capture_output=True, text=True, timeout=TIMEOUT)
        result = {"name": name, "language": language,
                  "status": "PASS" if completed.returncode == 0 else "FAIL",
                  "exit_code": completed.returncode, "vector_sources": sources}
        if completed.returncode != 0:
            result["detail"] = f"exit code {completed.returncode}"
    except FileNotFoundError as error:
        return {"name": name, "language": language, "status": "NOT_RUN",
                "detail": f"toolchain unavailable: {error}", "vector_sources": sources}
    except subprocess.TimeoutExpired:
        return {"name": name, "language": language, "status": "NOT_RUN",
                "detail": "timeout", "vector_sources": sources}
    result["stdout"] = completed.stdout or ""
    result["stderr"] = completed.stderr or ""
    result = verify(name, result)
    result["stdout_tail"] = "\n".join(result.pop("stdout").splitlines()[-3:])
    result.pop("stderr", None)
    return result


def aggregate(only=None, root=ROOT):
    names = sorted(only) if only is not None else sorted(CHECKS)
    results = [run_check(name, root) for name in names]
    statuses = {result["status"] for result in results}
    if "FAIL" in statuses:
        summary = "FAIL"
    elif "NOT_RUN" in statuses:
        summary = "INCOMPLETE"
    else:
        summary = "PASS"
    return {"schema": "oaif.d08-crosslang-report/1", "status": "REVIEW_ONLY",
            "normative_admission": False, "independent_qualification": "NOT RUN",
            "vector_policy": "SHARED_PINNED_VECTORS_REFERENCED_NOT_DUPLICATED",
            "environment": {"python": sys.version, "platform": platform.platform()},
            "checks": results, "status_summary": summary}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="*", help="run a subset of checks")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    report = aggregate(args.only)
    raw = json.dumps(report, indent=2, sort_keys=True) + "\n"
    for row in report["checks"]:
        print(f"{row['name']}: {row['status']}"
              + (f" ({row.get('detail', '')})" if row["status"] != "PASS" else ""))
    print(f"verification-bundle cross-language aggregation: {report['status_summary']}")
    if args.output:
        args.output.write_text(raw, encoding="utf-8", newline="")
    else:
        sys.stdout.write(raw)
    return {"PASS": 0, "FAIL": 1}.get(report["status_summary"], 2)


if __name__ == "__main__":
    raise SystemExit(main())