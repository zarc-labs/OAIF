"""Every temporary directory the package creates is paired with a removal.

`oaif/` creates scratch directories for native slices that compile a schema or write a document to
disk. A site without a paired removal leaks on every run of the verification campaign, which is the
shape audit finding RC-110 describes. This gate reads the package's own syntax tree rather than a
record, so it fails when the cleanup is deleted, not when a document forgets to mention it.
"""

from __future__ import annotations

import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent / "oaif"

MAKERS = {"mkdtemp", "mkstemp", "NamedTemporaryFile", "TemporaryDirectory", "TemporaryFile"}
CLEANERS = {"rmtree", "unlink", "close", "cleanup", "register", "remove"}


def temp_sites():
    """(module, lineno, factory, enclosing-function-name-or-None) for each scratch-creating call."""
    sites = []
    for path in sorted(ROOT.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else (
                func.id if isinstance(func, ast.Name) else None)
            if name not in MAKERS:
                continue
            owner = None
            for scope in ast.walk(tree):
                if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                        and scope.lineno <= node.lineno <= scope.end_lineno \
                        and (owner is None or scope.lineno > owner.lineno):
                    owner = scope
            sites.append((path.relative_to(ROOT.parent).as_posix(), node.lineno, name,
                          owner.name if owner else None))
    return sites


def cleanup_calls(path, function):
    """Names of cleanup-like calls inside the scope that created the directory."""
    tree = ast.parse((ROOT.parent / path).read_text(encoding="utf-8"), filename=path)
    scope = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == function:
            scope = node
    if scope is None:
        scope = tree
    found = set()
    for node in ast.walk(scope):
        if isinstance(node, ast.Call):
            target = node.func
            if isinstance(target, ast.Attribute):
                found.add(f"{getattr(target.value, 'id', '')}.{target.attr}")
            elif isinstance(target, ast.Name):
                found.add(target.id)
    return found


class TempHygiene(unittest.TestCase):
    def test_every_temp_directory_site_is_paired(self):
        sites = [s for s in temp_sites() if s[2] in {"mkdtemp", "TemporaryDirectory"}]
        self.assertTrue(sites, "the scan found no scratch-directory site, so it inspects nothing")
        for path, lineno, factory, function in sites:
            with self.subTest(site=f"{path}:{lineno}"):
                self.assertIsNotNone(
                    function,
                    f"{path}:{lineno} creates a scratch directory at module scope, where no "
                    "function exit or interpreter-exit hook can pair it")
                cleaners = cleanup_calls(path, function)
                paired = {c for c in cleaners if any(k in c for k in CLEANERS)}
                self.assertTrue(
                    paired or factory == "TemporaryDirectory",
                    f"{path}:{lineno} calls tempfile.{factory}() inside {function}() and nothing in "
                    f"that function removes what it created; cleanup calls seen: {sorted(cleaners) or 'none'}")

    def test_the_pairements_are_the_two_idioms_the_package_uses(self):
        """Each site states which mechanism pairs it, so a third mechanism is noticed, not assumed.

        The scenario slice cleans at function return because nothing outlives the call. The Cap'n
        Proto slice cleans at interpreter exit because the compiled schema's file IDs are cached for
        the process, so an earlier removal would break a later call from the same process.
        """
        sites = {f"{p}:{ln}": fn for p, ln, _f, fn in temp_sites() if p.startswith("oaif/native")}
        by_function = {fn for fn in sites.values()}
        self.assertIn("_openscenario_exchange", by_function,
                      f"the OpenSCENARIO exchange is no longer a scratch site: {sorted(sites)}")
        self.assertIn("_capnp_observations", by_function,
                      f"the Cap'n Proto compile is no longer a scratch site: {sorted(sites)}")
        atexit_site = cleanup_calls("oaif/native_serialization.py", "_capnp_observations")
        self.assertTrue(any("atexit" in c for c in atexit_site),
                        f"_capnp_observations no longer registers an exit hook: {sorted(atexit_site)}")
        scenario_site = cleanup_calls("oaif/native_scenario.py", "_openscenario_exchange")
        self.assertIn("shutil.rmtree", scenario_site,
                      f"_openscenario_exchange no longer removes its directory: {sorted(scenario_site)}")


if __name__ == "__main__":
    unittest.main()
