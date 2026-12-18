# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle cross-language execution aggregator (standalone, review-only).

Aggregates execution evidence from the existing Python, JavaScript and C11
review evaluators over the SHARED pinned draft vectors. This aggregator
references those vectors and evaluators; it never duplicates or re-declares
them, and it is deliberately registry-free (registration in
``conformance/run_review.py`` / ``governance/draft_registry.py`` is an
integration item because those files are pinned/forbidden).

Execution binding (finding OAIF-C05)
------------------------------------
Aggregated results are only attributable if a reader can tell WHICH source they
ran against. The aggregator therefore extracts an exact ``git archive`` of
``HEAD`` into a temporary directory and executes every check there (the pattern
``conformance/run_review.py`` uses), refuses a dirty tracked tree instead of
reporting on it, and records ``source_commit``, ``source_tree`` and the sha256 of
every referenced vector fixture on every check record. Nothing is executed
against the mutable working tree.

Missing toolchains are reported honestly as NOT_RUN, never as PASS.

A summary of PASS is the *cross-language claim*. It is withheld (status
``NOT_CLAIMED`` with the reasons listed in ``blockers`` and
``cross_language_claim: REFUSED: ...``) unless every selected check executed with
exit code 0, the checkout yields an exact 40-hex ``source_commit`` and
``source_tree``, the tracked tree is clean, and every referenced vector fixture
has a recorded digest. An empty selection claims nothing at all.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT = 180
HEX40 = re.compile(r"[0-9a-f]{40}")
# Toolchain binaries each check requires on PATH before execution.
TOOLS = {"native-numeric": ("cc",)}
# Python modules each check imports inside the clean review environment
# (PYTHONNOUSERSITE=1). A missing dependency is recorded as NOT_RUN naming
# the dependency, per the Programme D common rules; never as PASS.
DEPENDENCIES = {"py-observation": ("jsonschema",)}


def fixture(path, root=ROOT):
    return json.loads((Path(root) / path).read_text(encoding="utf-8"))


def sha256_file(path, root=ROOT):
    """Digest of one fixture as it exists in the tree the checks execute against."""
    return hashlib.sha256((Path(root) / path).read_bytes()).hexdigest()


def git(repository, *arguments):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(repository),
                                    *arguments], text=True).strip()


def revision_binding(root=ROOT):
    """Return (commit, tree, dirty) for the checkout, or (None, None, None) outside Git."""
    try:
        commit = git(root, "rev-parse", "HEAD")
        tree = git(root, "rev-parse", "HEAD^{tree}")
        dirty = bool(git(root, "status", "--porcelain", "--untracked-files=no"))
    except (OSError, subprocess.CalledProcessError):
        return None, None, None
    return commit, tree, dirty


def extract(commit, root=ROOT):
    """Extract the exact committed tree into a temporary directory."""
    archive = subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(root), "archive",
         "--format=zip", commit])
    target = Path(tempfile.mkdtemp(prefix="oaif-crosslang-"))
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        for member in zipped.infolist():
            name = member.filename
            if (not name or name.startswith("/") or "\\" in name
                    or ".." in Path(name).parts):
                raise ValueError("unsafe cross-language archive member")
        zipped.extractall(target)
    return target


def golden_total(root=ROOT):
    total = 0
    for path in sorted((Path(root) / "test-vectors").glob("d08-golden-*.json")):
        total += len(fixture(f"test-vectors/{path.name}", root)["vectors"])
    return total


def observation_ids(root=ROOT):
    vectors = fixture("test-vectors/draft-observation-v1.json", root)["vectors"]
    return len({vector["id"] for vector in vectors})


def stateful_sections(root=ROOT):
    document = fixture("test-vectors/draft-stateful-v1.json", root)
    return {name: len(document[name])
            for name in ("clock", "sequence", "service", "compatibility")}


def binary32_count(root=ROOT):
    return len(fixture("test-vectors/draft-binary32-v1.json", root)["vectors"])


def numeric_count(root=ROOT):
    return len(fixture("test-vectors/draft-numeric-v1.json", root)["vectors"])


def envelope_count(root=ROOT):
    return len(fixture("test-vectors/draft-envelope-json-v1.json", root)["vectors"])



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


def expected_marker_value(kind, root=ROOT):
    if kind == "binary32":
        return binary32_count(root)
    if kind == "numeric":
        return numeric_count(root)
    if kind == "envelope":
        return envelope_count(root)
    if kind == "observation-ids":
        return observation_ids(root)
    if kind in ("clock", "sequence", "service", "compatibility"):
        return stateful_sections(root)[kind]
    return None


def verify(name, result, root=ROOT):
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
            count = expected_marker_value(kind, root)
            if count is None and name == "d08-golden":
                match = re.search(re.escape(prefix) + r"([0-9]+) of ([0-9]+)", output)
                valid = match is not None and match.group(1) == match.group(2) \
                    and int(match.group(2)) == golden_total(root)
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


def not_run(name, language, sources, detail, binding):
    """An honest NOT_RUN record: attributed, digest-bound, never a pass."""
    return {"name": name, "language": language, "status": "NOT_RUN",
            "detail": detail, "vector_sources": sources, "executed": False,
            "exit_code": None, "evidence": {}, **binding}


def run_check(name, root, binding):
    """Execute one check inside the extracted exact-commit tree."""
    language, command, sources, _markers = CHECKS[name]
    for tool in TOOLS.get(name, ()):
        if shutil.which(tool) is None:
            return not_run(name, language, sources,
                           f"toolchain unavailable: {tool} not on PATH", binding)
    missing = missing_dependencies(DEPENDENCIES.get(name, ()))
    if missing:
        return not_run(name, language, sources,
                       "missing dependency in clean review environment: "
                       + ", ".join(missing), binding)
    for source in sources:
        if not (Path(root) / source).is_file():
            return not_run(name, language, sources,
                           f"missing shared vector source: {source}", binding)
    env = clean_env()
    try:
        completed = subprocess.run(command, cwd=root, env=env,
                                   capture_output=True, text=True, timeout=TIMEOUT)
        result = {"name": name, "language": language,
                  "status": "PASS" if completed.returncode == 0 else "FAIL",
                  "exit_code": completed.returncode, "executed": True,
                  "vector_sources": sources, **binding}
        if completed.returncode != 0:
            result["detail"] = f"exit code {completed.returncode}"
    except FileNotFoundError as error:
        return not_run(name, language, sources, f"toolchain unavailable: {error}", binding)
    except subprocess.TimeoutExpired:
        return not_run(name, language, sources, "timeout", binding)
    result["stdout"] = completed.stdout or ""
    result["stderr"] = completed.stderr or ""
    result = verify(name, result, root)
    result["stdout_tail"] = "\n".join(result.pop("stdout").splitlines()[-3:])
    result.pop("stderr", None)
    return result


def aggregate(only=None, root=ROOT):
    """Run the selected checks against an exact committed tree with digests recorded."""
    names = sorted(only) if only is not None else sorted(CHECKS)
    commit, tree, dirty = revision_binding(root)
    binding = {"source_commit": commit, "source_tree": tree,
               "tracked_worktree_dirty": dirty,
               "execution_source": "EXACT_COMMIT_ARCHIVE" if names else "NO_CHECKS_SELECTED",
               "fixture_sha256": {}}
    if not names:
        results = []
    elif commit is None:
        results = [not_run(name, CHECKS[name][0], CHECKS[name][2],
                           "no Git revision available: results would be unattributable",
                           binding) for name in names]
    elif dirty:
        # A dirty tracked tree means the bytes a reviewer hashes are not the bytes
        # that ran. Refuse, exactly as conformance/run_review.py does.
        results = [not_run(name, CHECKS[name][0], CHECKS[name][2],
                           "tracked worktree is dirty: refusing to attribute results to "
                           f"{commit[:7]}", binding) for name in names]
    else:
        archive = extract(commit, root)
        try:
            binding = dict(binding, fixture_sha256={
                source: sha256_file(source, archive)
                for name in names for source in CHECKS[name][2]
                if (archive / source).is_file()})
            results = [run_check(name, archive, binding) for name in names]
        finally:
            shutil.rmtree(archive, ignore_errors=True)
    statuses = {result["status"] for result in results}
    # A cross-language claim needs three things at once: an executed clean run per
    # check, an exact revision those runs are attributed to, and the digests of the
    # fixtures they consumed. Anything less is reported, never claimed.
    blockers = []
    if not names:
        blockers.append("no checks selected: an empty selection aggregates no evidence")
    if "FAIL" in statuses:
        summary = "FAIL"
    elif "NOT_RUN" in statuses:
        summary = "INCOMPLETE"
        blockers.append("one or more checks were NOT_RUN: no cross-language agreement observed")
    else:
        unexecuted = sorted(row["name"] for row in results
                            if row.get("executed") is not True
                            or not isinstance(row.get("exit_code"), int)
                            or row["exit_code"] != 0)
        if unexecuted:
            blockers.append(f"checks without a clean exit code: {unexecuted}")
        if not (isinstance(commit, str) and HEX40.fullmatch(commit or "")):
            blockers.append("no exact 40-hex source_commit: results are unattributable")
        if not (isinstance(tree, str) and HEX40.fullmatch(tree or "")):
            blockers.append("no exact 40-hex source_tree: the checked bytes are unproven")
        if dirty:
            blockers.append("tracked worktree is dirty: results are not attributable")
        unbound = sorted(row["name"] for row in results
                         if row["status"] == "PASS"
                         and not set(row.get("vector_sources", []))
                         <= set(binding["fixture_sha256"]))
        if unbound:
            blockers.append(f"checks whose fixtures carry no digest: {unbound}")
        if not binding["fixture_sha256"]:
            blockers.append("no fixture digests recorded")
        summary = "PASS" if not blockers else "NOT_CLAIMED"
    claimed = bool(commit) and bool(tree)
    return {"schema": "oaif.d08-crosslang-report/1", "status": "REVIEW_ONLY",
            "normative_admission": False, "independent_qualification": "NOT RUN",
            "vector_policy": "SHARED_PINNED_VECTORS_REFERENCED_NOT_DUPLICATED",
            "source_commit": commit, "source_tree": tree,
            "tracked_worktree_dirty": dirty,
            "execution_source": binding["execution_source"],
            "fixture_sha256": binding["fixture_sha256"],
            "attribution": ("EXACT_COMMIT_AND_FIXTURE_DIGESTS" if claimed and not dirty
                            else "UNATTRIBUTED_NO_GIT_REVISION" if not claimed
                            else "REFUSED_DIRTY_TRACKED_WORKTREE"),
            "checks_selected": len(names), "checks_executed": sum(
                1 for row in results if row.get("executed") is True),
            "cross_language_claim": (
                "CLAIMED_AGAINST_" + commit[:12] if summary == "PASS"
                else "REFUSED: " + "; ".join(blockers)),
            "blockers": blockers,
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
    commit = report.get("source_commit") or "unknown"
    print(f"execution attribution: commit {commit[:7]} tree "
          f"{(report.get('source_tree') or 'unknown')[:7]} "
          f"({report['attribution']}; {len(report['fixture_sha256'])} fixture digests)")
    print(f"verification-bundle cross-language aggregation: {report['status_summary']}")
    if args.output:
        args.output.write_text(raw, encoding="utf-8", newline="")
    else:
        sys.stdout.write(raw)
    return {"PASS": 0, "FAIL": 1}.get(report["status_summary"], 2)


if __name__ == "__main__":
    raise SystemExit(main())