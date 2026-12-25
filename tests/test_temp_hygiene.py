"""Every temporary directory the scanned roots create is paired with a removal.

``oaif/`` and ``tools/`` create scratch directories for native slices that compile a schema or write
a document to disk. A site without a paired removal leaks on every run of the verification campaign,
which is the shape audit finding RC-110 describes. This gate reads the tree's own syntax rather than
a record, so it fails when the cleanup is deleted, not when a document forgets to mention it.

Both roots are scanned. Owner decision G-3 (2026-12-23) quarantined the native lane out of the
shipped package into tools/, and while this reader walked ``oaif/`` alone it measured ZERO sites:
the gate that exists to catch a leak was looking only where the leakers no longer live. The census
below is pinned to the sites both roots carry so a future narrowing of the scan is a refusal.

The file carries a second contract for the same reason: the properties ``.editorconfig`` states for
the tree were measured once by hand and never asserted, so nothing refused a breach. Both contracts
read the working syntax or the committed bytes rather than a record, so each fails when the property
is lost rather than when a document forgets to mention it.
"""

from __future__ import annotations

import ast
import pathlib
import subprocess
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




# ---------------------------------------------------------------------------
# The whitespace properties .editorconfig states, measured against the tracked tree.
#
# ``.editorconfig`` opens by recording what the tree looks like -- "byte-order marks 0", "tab-indented
# lines 0, in any tracked file of any type", "trailing whitespace 0 lines, with the carriage return
# stripped before the test" -- and then says plainly that nothing enforces any of it: "pyproject.toml
# configures no formatter and no test asserts a whitespace property". That disclaimer was the finding
# (2026-12-24 audit row O2-018): the repository stated a style it never re-measured, and no lint or
# format step ran on any route a push could start. This class makes the sentence in front of it true
# by measuring it, over the census the freeze record uses -- tracked paths only, so a locally built
# ``__pycache__`` or an editor cache directory is neither counted here nor able to reach the site.
#
# Nothing below invents a rule. Each assertion is one the committed ``[*]`` section already states,
# and the last one fails the day the document and this gate stop describing each other.
# ---------------------------------------------------------------------------

CENSUS_BOUND_SECONDS = 30

#: Paths a locally-run formatter or test runner may leave behind. They are probed as residue, not
#: declared as tools: the audit found ``.ruff_cache`` and ``.pytest_cache`` in the working tree of a
#: repository that named neither, and what the working tree holds is a claim about the derivation.
CACHE_RESIDUE = (
    ".ruff_cache/check.toml",
    ".pytest_cache/v/cache/lastfailed",
    ".mypy_cache/missing",
    "collection/__pycache__/qualification.cpython-314.pyc",
    "oaif/__pycache__/__init__.cpython-314.pyc",
)

_CENSUS_CACHE = {}


def tracked_paths():
    """Every path git tracks at this revision, repository-relative and POSIX-separated."""
    census = subprocess.run(
        ["git", "ls-files", "-z"], cwd=str(REPO), capture_output=True, timeout=CENSUS_BOUND_SECONDS
    )
    if census.returncode:
        raise AssertionError(
            f"git ls-files exited {census.returncode}: "
            f"{census.stderr.decode('utf-8', 'replace')[:200]}"
        )
    return sorted(p for p in census.stdout.decode("utf-8", "surrogateescape").split("\0") if p)


def style_census():
    """Walk the tracked tree once and report every breach of the properties ``.editorconfig`` states."""
    if "paths" not in _CENSUS_CACHE:
        paths = tracked_paths()
        byte_order_marks = []
        tab_indentation = []
        trailing_whitespace = []
        undecodable = []
        for rel in paths:
            try:
                raw = (REPO / rel).read_bytes()
            except OSError as error:
                raise AssertionError(f"tracked path cannot be read: {rel} ({error})") from error
            if raw[:3] == b"\xef\xbb\xbf":
                byte_order_marks.append(rel)
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                undecodable.append(rel)
                continue
            for number, line in enumerate(text.split("\n"), 1):
                if line.endswith("\r"):
                    line = line[:-1]
                if line.startswith("\t"):
                    tab_indentation.append(rel)
                if line != line.rstrip(" \t"):
                    trailing_whitespace.append(f"{rel}:{number}")
                if tab_indentation and trailing_whitespace:
                    break
        _CENSUS_CACHE["paths"] = paths
        _CENSUS_CACHE["byte_order_marks"] = byte_order_marks
        _CENSUS_CACHE["tab_indentation"] = sorted(set(tab_indentation))
        _CENSUS_CACHE["trailing_whitespace"] = trailing_whitespace
        _CENSUS_CACHE["undecodable"] = undecodable
    return _CENSUS_CACHE


class TreeStyleContract(unittest.TestCase):
    """The tree holds the four properties the committed ``.editorconfig`` declares for it."""

    def census(self):
        report = style_census()
        self.assertEqual(report["paths"], tracked_paths())
        self.assertGreater(len(report["paths"]), 100,
                           "the tracked census must describe a nontrivial contract repository")
        return report

    def test_st_no_tracked_file_carries_a_byte_order_mark(self):
        """``charset = utf-8`` without a mark: the freeze record digests bytes, and a mark is bytes."""
        self.assertEqual(self.census()["byte_order_marks"], [],
                         "tracked files begin with a UTF-8 byte-order mark")

    def test_st_no_tracked_line_is_tab_indented(self):
        """``indent_style = space``, measured across every tracked file of every type."""
        self.assertEqual(self.census()["tab_indentation"], [],
                         "tracked files are indented with a tab")

    def test_st_no_tracked_line_carries_trailing_whitespace(self):
        """``trim_trailing_whitespace = true``, read the way the document states it: strip CR first."""
        self.assertEqual(self.census()["trailing_whitespace"], [],
                         "tracked lines carry trailing whitespace")

    def test_st_every_tracked_file_decodes_as_utf_8(self):
        """The charset rule means nothing if the committed bytes are another encoding; refuse those."""
        self.assertEqual(self.census()["undecodable"], [],
                         "tracked files are not UTF-8 text and cannot be reviewed as prose")

    def test_st_tool_residue_cannot_join_the_frozen_inventory(self):
        """An ignored cache stays out of ``git status``, so it cannot reach the census or the site."""
        probe = subprocess.run(
            ["git", "check-ignore", "--stdin"], cwd=str(REPO),
            input="\n".join(CACHE_RESIDUE).encode("utf-8"), capture_output=True,
            timeout=CENSUS_BOUND_SECONDS,
        )
        self.assertIn(probe.returncode, (0, 1),
                      f"git check-ignore failed: {probe.stderr.decode('utf-8', 'replace')[:200]}")
        ignored = set(probe.stdout.decode("utf-8", "replace").split("\n"))
        self.assertEqual(sorted(set(CACHE_RESIDUE) - ignored), [],
                         "a tool-cache path is no longer ignored, so a host-built residue would enter "
                         "`git status`, then the tracked census, and read as candidate content")
        tracked = set(self.census()["paths"])
        self.assertEqual(sorted(tracked & set(CACHE_RESIDUE)), [],
                         "a compiled or cached artifact is tracked inside the frozen inventory")

    def test_st_editorconfig_names_the_gate_that_holds_its_properties(self):
        """Document and gate are one change: the claim has to stay attached to the measurement."""
        text = (REPO / ".editorconfig").read_text(encoding="utf-8")
        self.assertIn("charset = utf-8", text)
        self.assertIn("indent_style = space", text)
        self.assertIn("trim_trailing_whitespace = true", text)
        self.assertIn("tests/test_temp_hygiene.py", text,
                      ".editorconfig no longer names the module asserting the properties it states, so "
                      "the document has drifted from the gate that holds them")
        self.assertNotIn("no test asserts a whitespace property", text,
                         "the header still disclaims the assertion this class makes")

if __name__ == "__main__":
    unittest.main()
