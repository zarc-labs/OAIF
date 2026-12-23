"""Import one module by path with the repository root deliberately absent from ``sys.path``.

Owner decision F-6 (2026-12-23) folded the collection's unittest suites into ``tests/``, and
``collection-4.0.0/run_checks.py`` spawns them as ``python <path>``. Script execution puts the script's
own directory -- ``tests/`` -- on ``sys.path[0]`` and never the repository root, while ``unittest
discover`` from the root puts the root there. A module-scope package import that satisfies only the
second form passes the required consolidated job and fails the collection workflow, which is scoped to
the ``4.0.0`` branch and so is not among the required checks. ``tests/test_layout.py`` runs this probe
against each suite the harness names so that asymmetry is caught in the required job.

The target is executed under a name other than ``__main__``, so a suite's own ``unittest.main()`` guard
keeps this probe to imports and module-scope bindings rather than running its tests.

This is a fixture, not a test: it defines no ``test_`` function and imports only the standard library, so
no portable matrix cell reaches anything beyond ``requirements.txt`` through it.
"""
import importlib.util
import sys


def main() -> int:
    target = sys.argv[1]
    spec = importlib.util.spec_from_file_location("oaif_path_import_probe", target)
    if spec is None or spec.loader is None:
        print(f"probe: no import spec for {target}", file=sys.stderr)
        return 2
    sys.argv = [target]
    spec.loader.exec_module(importlib.util.module_from_spec(spec))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
