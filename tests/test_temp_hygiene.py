"""Every temporary directory the scanned roots create is paired with a removal.

``oaif/`` and ``tools/`` create scratch directories for native slices that compile a schema or write
a document to disk. A site without a paired removal leaks on every run of the verification campaign,
which is the shape audit finding RC-110 describes. This gate reads the tree's own syntax rather than
a record, so it fails when the cleanup is deleted, not when a document forgets to mention it.

Both roots are scanned. Owner decision G-3 (2026-12-23) quarantined the native lane out of the
shipped package into tools/, and while this reader walked ``oaif/`` alone it measured ZERO sites:
the gate that exists to catch a leak was looking only where the leakers no longer live. The census
below is pinned to the sites both roots carry so a future narrowing of the scan is a refusal.
"""

from __future__ import annotations

import ast
import pathlib
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
SCAN_ROOTS = ("oaif", "tools")

MAKERS = {"mkdtemp", "mkstemp", "NamedTemporaryFile", "TemporaryDirectory", "TemporaryFile"}
# Measured 2026-12-23 over oaif/ and tools/ by the reader above: every site belongs to the lane that
# owner decision G-3 quarantined. Pinned as a census, so losing a site is a refusal rather than a
# smaller pass.
EXPECTED_NATIVE_TEMP_SITES = (
    "tools/native_accelerator.py:111", "tools/native_bus.py:99", "tools/native_column.py:68",
    "tools/native_column.py:143", "tools/native_column.py:165",
    "tools/native_description.py:357", "tools/native_osi.py:104", "tools/native_rpc.py:76",
    "tools/native_scenario.py:225", "tools/native_serialization.py:75",
    "tools/native_transport.py:55",
)
CLEANERS = {"rmtree", "unlink", "close", "cleanup", "register", "remove"}


def temp_sites():
    """(module, lineno, factory, enclosing-function-name-or-None) for each scratch-creating call."""
    sites = []
    for path in sorted(p for root in SCAN_ROOTS for p in (REPO / root).rglob("*.py")):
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
            sites.append((path.relative_to(REPO).as_posix(), node.lineno, name,
                          owner.name if owner else None))
    return sites


def cleanup_calls(path, function):
    """Names of cleanup-like calls inside the scope that created the directory."""
    tree = ast.parse((REPO / path).read_text(encoding="utf-8"), filename=path)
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
        # G-3b (2026-12-23): the pair named here lives in the quarantined lane, so the filter follows
        # it into tools/. The pin is the whole census, not the two idioms: measured 2026-12-23 over
        # both scanned roots, the native lane carries exactly 11 scratch sites and the shipped
        # package carries none. A scan that stopped seeing one of them would otherwise report the
        # same green as a tree with no leaks at all.
        native_sites = {f"{p}:{ln}": fn for p, ln, _f, fn in temp_sites()
                        if p.startswith(("oaif/native", "tools/native"))}
        self.assertEqual(sorted(native_sites), sorted(EXPECTED_NATIVE_TEMP_SITES),
                         f"the scratch-site census moved; it is pinned at {len(EXPECTED_NATIVE_TEMP_SITES)} "
                         "sites so this gate cannot go green by losing one: "
                         f"{sorted(native_sites)}")
        self.assertEqual([s for s in temp_sites() if s[0].startswith("oaif/")], [],
                         "the shipped package carries a scratch site again; the census pin above "
                         "records that it carried none when owner decision G-3 landed")
        sites = native_sites
        by_function = {fn for fn in sites.values()}
        self.assertIn("_openscenario_exchange", by_function,
                      f"the OpenSCENARIO exchange is no longer a scratch site: {sorted(sites)}")
        self.assertIn("_capnp_observations", by_function,
                      f"the Cap'n Proto compile is no longer a scratch site: {sorted(sites)}")
        atexit_site = cleanup_calls("tools/native_serialization.py", "_capnp_observations")
        self.assertTrue(any("atexit" in c for c in atexit_site),
                        f"_capnp_observations no longer registers an exit hook: {sorted(atexit_site)}")
        scenario_site = cleanup_calls("tools/native_scenario.py", "_openscenario_exchange")
        self.assertIn("shutil.rmtree", scenario_site,
                      f"_openscenario_exchange no longer removes its directory: {sorted(scenario_site)}")


if __name__ == "__main__":
    unittest.main()
