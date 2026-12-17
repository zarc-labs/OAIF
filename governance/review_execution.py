# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Validate reported review execution consistently; this does not authenticate a report."""
from conformance.run_review import COMMANDS, verify_execution

TOOL_NAMES = {"node", "cc", "c++"}
STATUSES = {"PASS", "FAIL", "NOT_COMPLETED"}


def validate_report(report, revision, hashes, coverage):
    """Return per-contract reported outcomes, refusing incomplete or inconsistent evidence."""
    if (report.get("schema") != "oaif.draft-conformance-report/2"
            or report.get("source_commit") != revision
            or report.get("execution_source") != "EXACT_COMMIT_ARCHIVE"
            or report.get("fixture_and_specification_sha256") != hashes
            or report.get("contracts") != sorted(coverage)
            or report.get("scope") != "REVIEW_ONLY"
            or report.get("normative_admission") is not False
            or report.get("tracked_worktree_dirty") is not False
            or report.get("independent_qualification") != "NOT RUN"):
        raise ValueError("conformance report revision or scope mismatch")
    actual_coverage = report["coverage"]
    if set(actual_coverage) != set(coverage):
        raise ValueError("conformance contract coverage mismatch")
    expected_names = {check for row in coverage.values() for check in row["checks"]}
    if expected_names != set(COMMANDS):
        raise ValueError("unrecognized or omitted review check")
    counts = {key: len(row["vectors"]) for key, row in coverage.items()}

    def collect(rows, names, verify):
        if not isinstance(rows, list) or len(rows) != len(names):
            raise ValueError("incomplete execution results")
        outcomes = {}
        for row in rows:
            name, status = row["name"], row["status"]
            if name not in names or name in outcomes or status not in STATUSES:
                raise ValueError("invalid or duplicate execution result")
            if status == "PASS":
                if type(row.get("exit_code")) is not int or row["exit_code"] != 0:
                    raise ValueError("passing result has no successful exit")
                if not all(isinstance(row.get(k), str) for k in ("stdout", "stderr")):
                    raise ValueError("missing execution output")
                if verify:
                    checked = verify_execution(dict(row), counts)
                    if checked["status"] != "PASS":
                        raise ValueError("missing expected execution evidence")
                    if "tests_executed" in checked and checked["tests_executed"] != row.get("tests_executed"):
                        raise ValueError("test count mismatch")
            outcomes[name] = status
        return outcomes

    results = collect(report["results"], expected_names, True)
    tool_results = collect(report["environment"]["tools"], TOOL_NAMES, False)
    verification = {}
    for identifier, row in coverage.items():
        actual = actual_coverage[identifier]
        if any(actual.get(key) != row[key] for key in ("revision", "vectors", "checks", "independent_review")):
            raise ValueError("conformance row identity mismatch")
        expected = "PASS" if all(results[check] == "PASS" for check in row["checks"]) else "FAIL"
        if actual.get("status") != expected:
            raise ValueError("conformance row outcome mismatch")
        verification[identifier] = expected
    expected_status = "PASS" if all(s == "PASS" for s in (*results.values(), *tool_results.values())) else "FAIL"
    if report.get("status") != expected_status:
        raise ValueError("overall conformance outcome mismatch")
    return verification
