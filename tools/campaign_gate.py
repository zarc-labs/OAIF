#!/usr/bin/env python3
"""Refuse a coverage report whose campaign exited non-zero, so a red run cannot read as green.

Why this tool exists
--------------------
``.github/workflows/coverage-report.yml`` measures the consolidated campaign with

    status=0
    coverage run --branch --source=oaif ... -m unittest discover -s tests 2>&1 \\
      | tee "$OAIF_COVERAGE/campaign.log.raw" || status=${PIPESTATUS[0]}
    echo "OAIF_CAMPAIGN_STATUS=$status" >> "$GITHUB_ENV"

and its assembler step then writes that captured value into exactly one field of the published
record -- ``campaign_exit_status`` (line 201 of that file). Nothing reads the field back. The
capture is deliberate and correct: the job is advisory, the campaign can be red on a host class that
lacks a vendor SDK, and a measurement of a partly red campaign is still a measurement. The defect is
downstream of the capture, and it is visible in the tree without any host's run history: the only two
committed occurrences of the status are the capture and the write-back --

    grep -rn campaign_exit_status .github/workflows/coverage-report.yml
    119:  echo "OAIF_CAMPAIGN_STATUS=$status" >> "$GITHUB_ENV"
    201:  "campaign_exit_status": int(os.environ.get("OAIF_CAMPAIGN_STATUS", "-1")),

-- so no committed consumer can turn a non-zero value into a refusal. The 2026-12-24 audit (row
O2-017) measured the consequence on run 51619560439 at ``36dcbb215``: an artifact whose
``campaign_exit_status`` was ``1`` on a run whose conclusion was ``success``. A reader of the check
therefore cannot tell a complete run from a partial one by the colour of the check; only by opening
the artifact.

What this tool adds is the missing consumer: it reads the published record and answers the one
question the record currently leaves unanswered -- *did the campaign that produced this measurement
exit zero?* -- with a process exit status a workflow step can propagate into its conclusion.

Exit statuses
-------------
    0  every report named on the command line carries campaign_exit_status == 0
    1  at least one report carries a non-zero campaign status (the red campaign)
    2  at least one report is unusable as evidence: unreadable bytes, a non-object document, a
       missing field, a non-integer or boolean value, or a negative sentinel

``2`` is separated from ``1`` on purpose. A record that does not carry the field at all is not a
report of a green campaign, and reading it as one would be the same class of error this gate exists
to close: the workflow's own default is ``-1`` for "the status was never captured", which is an
absence of evidence rather than a passing measurement.

Nothing here lowers a threshold or excuses a failure. There is no line- or branch-percentage floor in
this repository (the report states ``baseline_thresholds: NOT_AGREED`` and setting one is an owner
decision), so this gate reads no percentage and refuses nothing on one.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

#: The field the campaign status is captured into. Kept as a named constant so the drift guard in
#: ``tests/test_campaign_gate.py`` can prove the producer still writes the name this consumer reads.
STATUS_FIELD = "campaign_exit_status"

#: The report shape this gate was written against. A different format that happens to carry a field
#: of the same name is not the evidence described in the module docstring, so it is refused.
REPORT_FORMAT = "oaif.coverage-report/1"

EXIT_GREEN = 0
EXIT_RED = 1
EXIT_UNUSABLE = 2


class UnusableReport(ValueError):
    """A report that cannot answer the question, as distinct from a report that answers "red"."""


def campaign_status(document: dict[str, Any], *, field: str = STATUS_FIELD) -> int:
    """The exit status the measured campaign returned, refusing a document that does not state it.

    ``bool`` is rejected although it subclasses ``int``: ``True`` would otherwise read as the
    integer ``1`` and be reported as a campaign that exited 1, which is a different claim from the
    one a boolean in a status field would ever carry.
    """
    if not isinstance(document, dict):
        raise UnusableReport(f"expected a JSON object, found {type(document).__name__}")
    if field not in document:
        raise UnusableReport(f"no {field!r} field: the record does not state what the campaign "
                             "returned, so it cannot be read as a green measurement")
    declared = document.get("format")
    if declared is not None and declared != REPORT_FORMAT:
        raise UnusableReport(f"format={declared!r} is not {REPORT_FORMAT!r}: this gate refuses a "
                             "document that merely carries a field of the same name")
    value = document[field]
    if isinstance(value, bool) or not isinstance(value, int):
        raise UnusableReport(f"{field}={value!r} is not an integer exit status")
    if value < 0:
        raise UnusableReport(f"{field}={value} is a sentinel, not a measured exit status "
                             "(the producer's own default for "
                             "\"the campaign never ran or its status was not captured\")")
    return value


def summarise(path: Path, document: dict[str, Any], *, field: str = STATUS_FIELD) -> str:
    """One human-readable line naming the commit, the run and the campaign status."""
    detail = []
    for key in ("commit", "run_id", "event_commit"):
        if isinstance(document.get(key), str) and document[key]:
            detail.append(f"{key}={document[key]}")
    measured = document.get("measured")
    if isinstance(measured, dict) and isinstance(measured.get("line_percent"), (int, float)):
        detail.append(f"line_percent={measured['line_percent']}")
    return (f"{path.name}: campaign_exit_status={document.get(field)}"
            + (" [" + ", ".join(detail) + "]" if detail else ""))


def load(path: Path, *, field: str = STATUS_FIELD) -> tuple[int, str]:
    """Read one report file and return (exit contribution, message). Never raises for a bad file."""
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        return EXIT_UNUSABLE, f"{path}: report not readable ({exc.strerror})"
    try:
        document = json.loads(raw)
    except ValueError as exc:
        return EXIT_UNUSABLE, f"{path}: report is not JSON ({exc})"
    try:
        status = campaign_status(document, field=field)
    except UnusableReport as exc:
        return EXIT_UNUSABLE, f"{path}: refused ({exc})"
    if status:
        return EXIT_RED, ("RED " + summarise(path, document, field=field)
                          + ": the campaign this measurement was taken from did not exit cleanly")
    return EXIT_GREEN, "PASS " + summarise(path, document, field=field)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", type=Path, nargs="+",
                        help="a coverage-report.json (or any object carrying the status field)")
    parser.add_argument("--field", default=STATUS_FIELD,
                        help=f"the status field to read (default: {STATUS_FIELD})")
    args = parser.parse_args(argv)
    worst = EXIT_GREEN
    for path in args.report:
        code, message = load(path, field=args.field)
        print(f"OAIF campaign gate: {message}", flush=True)
        worst = max(worst, code)
    if worst == EXIT_GREEN:
        print(f"OAIF campaign gate: {len(args.report)} report(s) state a campaign that exited 0",
              flush=True)
    return worst


if __name__ == "__main__":
    sys.exit(main())
