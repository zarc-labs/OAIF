"""Run all OAIF 4.0.0 collection checks in the documented order."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# Each suite runs in its own interpreter; the source checker and study suite
# can use a separate reference checkout for exported collection development.
# Owner decision F-6 (2026-12-23) moved the five unittest suites into `tests/` so that the required
# consolidated job runs them; the paths below are repository-relative, and the two legs that still
# read the pinned 3.0.0 source validator stay in this tree.
CHECKS = (
    ("layout and versions", "tests/test_layout.py", (), False),
    ("portable contract declarations", "collection/dialect4/check_contracts.py", (), False),
    ("source collection", "collection/validate.py", (), True),
    ("source study reference fixture", "collection/test_fixtures/source_study/test_study.py", (), True),
    ("catalogue", "tests/test_authoring.py", (), False),
    ("projection regeneration", "collection/dialect4/generate_collection.py", ("--check",), False),
    ("portable conformance corpus", "collection/dialect4/generate_conformance.py", ("--check",), False),
    ("independent dialect", "tests/test_dialect4.py", (), False),
    ("independent behavior", "tests/test_behavior.py", (), False),
    ("engineering identifier equivalence", "tests/test_engineering.py", (), False),
)

# PRD-032. ``collection/generate_engineering.py`` is the only writer of the two artifacts that carry the
# authority's mirror of twelve engineering-document schemas owned by ``zarc-labs/ZARC`` and
# ``zarc-labs/ZARC-Studio``, and it has had a byte-exact ``--check`` mode since it was written (its
# ``:295`` branch raises ``mapping drift: <target>``). Before this revision nothing in this repository
# invoked that mode: ``grep -rn generate_engineering`` over py/yml/md/json returned only documentation,
# the ``tests/test_layout.py`` name list and ``tests/test_engineering.py``, and the latter asserts the
# generator's own source text and an opt-in re-measure -- it never runs ``--check``. That is the defect
# this table closes, and the shape is not new here: two of the ten portable legs above are generator
# drift checks in exactly this mode, so the missing leg is a wiring omission rather than a design limit.
#
# What this leg can and cannot claim, stated so a passing run is not read as more than it is. It needs
# two checkouts this repository does not ship, so it is CONDITIONAL: when a root is absent this harness
# prints ``NOT RUN`` with the flag that would supply it, and never a pass. ``--require-cross-repo``
# turns an absent root into a refusal, which is what the CI leg uses so that a silently de-scoped run
# cannot publish a green verdict for the mirror. Measured at this revision against the two upstream
# trees on this host (ZARC ``27994bcd6``, ZARC-Studio ``0ae79303``, both committed after the
# ``measured_at`` of 2026-12-22): the leg exits 0 and reports
# ``schemas=12 field_paths=297 patterns=26 unique=25 unbounded_text=51 unbounded_list=29
# unconstrained=127``, i.e. the mirror is in sync today. That is a measurement of this date, not a
# standing property: the leg exists to notice the day it is not.
CROSS_REPO_CHECKS = (
    ("engineering mapping source re-measure", "collection/generate_engineering.py", ("--check",)),
)

# The two roots the generator needs, and the environment names that may carry them. ``tests/
# test_engineering.py`` already reads the same two names for its own opt-in external leg, so this adds
# no second convention.
CROSS_REPO_ROOTS = (
    ("--zarc-root", "OAIF_ZARC_ROOT", "collection/generate_engineering.py", "zarc-labs/ZARC"),
    ("--studio-root", "OAIF_STUDIO_ROOT", "collection/generate_engineering.py", "zarc-labs/ZARC-Studio"),
)


def resolve_root(explicit: str | None, env_name: str) -> Path | None:
    """A usable checkout directory from the flag or the environment, or ``None`` if neither names one."""
    candidate = explicit if explicit else os.environ.get(env_name)
    if not candidate:
        return None
    path = Path(candidate)
    return path if path.is_dir() else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oaif-root", type=Path, default=HERE.parent,
                        help="pinned OAIF 3.0.0 source-validator checkout; defaults to the repository root for exported development trees")
    parser.add_argument("--portable", action="store_true",
                        help="run the eight checks that need no legacy validator checkout")
    parser.add_argument("--zarc-root", default=None,
                        help="checkout of zarc-labs/ZARC holding interfaces/schemas/local-engineering; "
                             "falls back to $OAIF_ZARC_ROOT")
    parser.add_argument("--studio-root", default=None,
                        help="checkout of zarc-labs/ZARC-Studio holding contracts/zarc-interfaces/"
                             "local-engineering; falls back to $OAIF_STUDIO_ROOT")
    parser.add_argument("--cross-repo-only", action="store_true",
                        help="run only the legs that re-measure upstream checkouts, so their verdict is "
                             "a step of its own and cannot be confused with the portable lane")
    parser.add_argument("--require-cross-repo", action="store_true",
                        help="refuse (exit 1) when a cross-repo leg cannot run because a checkout is "
                             "absent, instead of reporting NOT RUN")
    args = parser.parse_args()
    root = args.oaif_root.resolve()

    roots = {"--zarc-root": resolve_root(args.zarc_root, "OAIF_ZARC_ROOT"),
             "--studio-root": resolve_root(args.studio_root, "OAIF_STUDIO_ROOT")}
    missing = [f"{flag} (${env}) for {repo}"
               for flag, env, _script, repo in CROSS_REPO_ROOTS if roots[flag] is None]

    ran = 0
    if not args.cross_repo_only:
        selected = tuple(check for check in CHECKS if not (args.portable and check[3]))
        for label, script, options, needs_root in selected:
            command = [sys.executable, "-B", str(ROOT / script), *options]
            if needs_root:
                command.extend(("--oaif-root", str(root)))
            print(f"OAIF 4.0.0: {label}", flush=True)
            result = subprocess.run(command, cwd=HERE.parent, check=False)
            if result.returncode:
                print(f"FAILED: {label} (exit {result.returncode})", file=sys.stderr)
                return result.returncode if result.returncode > 0 else 1
        print(f"OAIF 4.0.0: all {len(selected)} checks passed; no release qualification implied.")
        ran = len(selected)

    executed = 0
    not_run = 0
    for label, script, options in CROSS_REPO_CHECKS:
        if missing:
            not_run += 1
            print(f"OAIF 4.0.0: {label} NOT RUN (missing checkout: {'; '.join(missing)})", flush=True)
            continue
        command = [sys.executable, "-B", str(ROOT / script), *options,
                   "--zarc-root", str(roots["--zarc-root"]),
                   "--studio-root", str(roots["--studio-root"])]
        print(f"OAIF 4.0.0: {label}", flush=True)
        result = subprocess.run(command, cwd=HERE.parent, check=False)
        if result.returncode:
            print(f"FAILED: {label} (exit {result.returncode})", file=sys.stderr)
            return result.returncode if result.returncode > 0 else 1
        executed += 1

    scope = "cross-repo leg only" if args.cross_repo_only else f"{ran} portable-or-full checks"
    print(f"OAIF 4.0.0: summary -- {scope}; cross-repo legs run {executed}, not run {not_run}; "
          "no release qualification implied.", flush=True)
    if missing and args.require_cross_repo:
        print(f"REFUSED: --require-cross-repo was given and {not_run} cross-repo leg(s) could not run "
              f"because {'; '.join(missing)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
