"""Run all OAIF 4.0.0 collection checks in the documented order."""
from __future__ import annotations

import argparse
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
    ("portable contract declarations", "collection-4.0.0/dialect4/check_contracts.py", (), False),
    ("source collection", "collection-4.0.0/validate.py", (), True),
    ("source study reference fixture", "collection-4.0.0/test_fixtures/source_study/test_study.py", (), True),
    ("catalogue", "tests/test_authoring.py", (), False),
    ("projection regeneration", "collection-4.0.0/dialect4/generate_collection.py", ("--check",), False),
    ("portable conformance corpus", "collection-4.0.0/dialect4/generate_conformance.py", ("--check",), False),
    ("independent dialect", "tests/test_dialect4.py", (), False),
    ("independent behavior", "tests/test_behavior.py", (), False),
    ("engineering identifier equivalence", "tests/test_engineering.py", (), False),
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oaif-root", type=Path, default=HERE.parent,
                        help="pinned OAIF 3.0.0 source-validator checkout; defaults to the repository root for exported development trees")
    parser.add_argument("--portable", action="store_true",
                        help="run the eight checks that need no legacy validator checkout")
    args = parser.parse_args()
    root = args.oaif_root.resolve()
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
