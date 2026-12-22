"""Run all OAIF 4.0.0 collection checks in the documented order."""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent

# Each suite runs in its own interpreter; the source checker and study suite
# can use a separate reference checkout for exported collection development.
CHECKS = (
    ("layout and versions", "test_layout.py", (), False),
    ("portable contract declarations", "dialect4/check_contracts.py", (), False),
    ("source collection", "validate.py", (), True),
    ("source study reference fixture", "test_fixtures/source_study/test_study.py", (), True),
    ("catalogue", "test_authoring.py", (), False),
    ("projection regeneration", "dialect4/generate_collection.py", ("--check",), False),
    ("portable conformance corpus", "dialect4/generate_conformance.py", ("--check",), False),
    ("independent dialect", "dialect4/test_dialect4.py", (), False),
    ("independent behavior", "dialect4/test_behavior.py", (), False),
    ("engineering identifier equivalence", "dialect4/test_engineering.py", (), False),
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oaif-root", type=Path, default=HERE.parent,
                        help="pinned OAIF 3.0.0 source-validator checkout; defaults to the repository root for exported development trees")
    parser.add_argument("--portable", action="store_true",
                        help="run the seven checks independent of the legacy validator")
    args = parser.parse_args()
    root = args.oaif_root.resolve()
    selected = tuple(check for check in CHECKS if not (args.portable and check[3]))
    for label, script, options, needs_root in selected:
        command = [sys.executable, "-B", str(HERE / script), *options]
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
