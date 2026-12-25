"""The extension register generator is a script, and the register it writes is its own last word.

``build_records.py`` is the authoring-side generator for ``extensions/records/*.json`` and
``extensions/register.json``. Nothing else re-runs a root script, so this module is the drift gate: the
class at the foot of the file copies the tracked inventory into a temporary root, runs the generator
there and compares every artifact against the committed bytes (O2-015). Before that landed the header
said plainly that no gate re-ran it, and ``governance/contract-only-scope.md`` repeated the same claim;
both were corrected 2026-12-25 because a suite that only reads the artifacts a generator produced cannot
see the generator itself breaking. Two shapes were measured on 2026-12-23 and are pinned here: the module
used to write on import, and its refusal-repair branch used to write the whole register document over the
record file it had just patched. Both are invisible to ``verify_all``, which reads the bytes a correct run
leaves behind.

The gates read the generator's syntax tree rather than its output, so deleting either behaviour turns this
red. Each arm states the control that shows its reader is live, because a census that returns nothing for
the wrong reason reads as a pass.
"""

from __future__ import annotations

import ast
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

# OAIF-QA-020: every child process this suite starts goes through the one bounded runner. Both
# spellings are tried because discovery puts tests/ on the path and `python -m unittest tests.<mod>`
# puts only the repository root there.
try:
    from probe_bounds import run_bounded
except ImportError:
    from tests.probe_bounds import run_bounded

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = ROOT / "build_records.py"
MAIN_GUARD = 'if __name__ == "__main__":'


def write_calls(source):
    """(guarded, unguarded) ``write(...)`` line numbers, following which function bodies run at import.

    A write inside ``def main():`` is deferred only if ``main`` is reached from the entry point; a write
    inside a function the module body calls, or written in the body itself, runs the moment the file is
    imported. The guard test is therefore about reachability, not about indentation.
    """
    tree = ast.parse(source)
    funcs = {f.name: f for f in tree.body if isinstance(f, ast.FunctionDef)}

    def reached(node, seen):
        """The module's own functions a statement or function body can call into."""
        names = {c.func.id for c in ast.walk(node)
                 if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)}
        return {n for n in names & set(funcs) if n not in seen}

    def writes_in(node, seen=frozenset()):
        found = {c.lineno for c in ast.walk(node) if isinstance(c, ast.Call)
                 and isinstance(c.func, ast.Name) and c.func.id == "write"}
        for name in reached(node, seen):
            found |= writes_in(funcs[name], seen | {name})
        return found

    guarded, unguarded = set(), set()
    for stmt in tree.body:
        if is_main_guard(stmt):
            guarded |= writes_in(stmt)
        elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        else:
            unguarded |= writes_in(stmt)
    return guarded, unguarded


def is_main_guard(stmt):
    """The ``if __name__ == "__main__":`` block, read structurally.

    Comparing ``ast.unparse(node.test)`` against quoted text cannot work: the unparser chooses single
    quotes, so a reader written that way reports every guard as absent and the census passes on an
    unguarded file.
    """
    if not isinstance(stmt, ast.If) or not isinstance(stmt.test, ast.Compare):
        return False
    test = stmt.test
    return (isinstance(test.left, ast.Name) and test.left.id == "__name__"
            and len(test.comparators) == 1 and isinstance(test.comparators[0], ast.Constant)
            and test.comparators[0].value == "__main__"
            and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq))


def register_writes(source):
    """Every ``write(path, build_register())`` site as (lineno, the path expression's text).

    The repair branch's purpose is to re-publish the register after a record's digests move, so the
    artifact argument identifies the call and the path argument identifies what it clobbers.
    """
    found = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call) or not (isinstance(node.func, ast.Name)
                                                  and node.func.id == "write"):
            continue
        if len(node.args) != 2 or "build_register" not in ast.unparse(node.args[1]):
            continue
        found.append((node.lineno, ast.unparse(node.args[0])))
    return found


class ExtensionGenerator(unittest.TestCase):
    def setUp(self):
        self.source = GENERATOR.read_text(encoding="utf-8")

    def test_importing_the_generator_writes_nothing(self):
        """A module that writes on import makes every reader of it a build step.

        The census compares the bytes and the modification times of every file under ``extensions/``
        before and after an import-only subprocess. Bytes alone would not do: the generator is
        deterministic, so an import that re-ran the whole build would rewrite identical content and a
        content-only reader would report a clean tree while every artifact had just been re-published by
        a tool that only meant to look. Times are what a write leaves behind.

        The control proves the reader is not constant on either axis: a byte changed in one file has to
        change the digest census, and the mutation that re-enables the writes is caught by the times.
        """
        def census():
            digest, touched = hashlib.sha256(), {}
            for path in sorted((ROOT / "extensions").rglob("*")):
                if path.is_file():
                    rel = path.relative_to(ROOT).as_posix()
                    stat = path.stat()
                    digest.update(rel.encode("utf-8"))
                    digest.update(path.read_bytes())
                    touched[rel] = stat.st_mtime_ns
            return digest.hexdigest(), touched

        files = sorted(p for p in (ROOT / "extensions").rglob("*") if p.is_file())
        self.assertTrue(files, "no artifacts under extensions/, so the census reads nothing")
        before_digest, before_times = census()
        # Control: the digest half is sensitive to content, so an unchanged digest is a measurement.
        shifted = hashlib.sha256()
        for path in files:
            shifted.update(path.relative_to(ROOT).as_posix().encode("utf-8"))
            shifted.update(path.read_bytes() + b"\n")
        self.assertNotEqual(shifted.hexdigest(), before_digest,
                            "the digest census ignores file content, so it cannot fail")

        result = run_bounded(
            [sys.executable, "-c", "import build_records; print(build_records.VERSION)"],
            cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, f"import failed: {result.stderr[-400:]}")
        after_digest, after_times = census()
        self.assertEqual(after_digest, before_digest,
                         "importing build_records.py changed bytes under extensions/: the generator "
                         "writes at import time, so any tool that reads it as a module re-publishes "
                         "artifacts")
        self.assertEqual(sorted(after_times), sorted(before_times),
                         "importing build_records.py added or removed an artifact under extensions/")
        rewrote = sorted(rel for rel, ns in before_times.items() if after_times.get(rel) != ns)
        self.assertEqual(rewrote, [],
                         "importing build_records.py rewrote these artifacts even though their bytes "
                         f"are unchanged, so the module builds at import time: {rewrote[:4]}")

    def test_the_guard_is_what_defers_the_writes(self):
        """Every module-level write sits inside the entry point, and the entry point exists.

        The textual control shows the census sees a guard removed rather than trusting that an empty
        unguarded set means the file is clean.
        """
        guarded, unguarded = write_calls(self.source)
        self.assertIn(MAIN_GUARD, self.source, "the generator has no standalone entry point")
        self.assertEqual(sorted(unguarded), [],
                         f"write calls reach the module body at import time: {sorted(unguarded)}")
        self.assertTrue(guarded, "no write is reached from the entry point, so nothing is built")
        hoisted = self.source.replace(MAIN_GUARD, "if True:")
        moved, exposed = write_calls(hoisted)
        self.assertEqual(sorted(moved), [], "the reader still sees a guard where the file has none")
        self.assertTrue(exposed, "with the guard's condition removed the writes stay unreachable, so "
                                 "the census proves nothing about the guard")

    def test_the_refusal_repair_republishes_the_register(self):
        """The repair branch re-publishes the register; it must not write over the record it patched.

        ``written[key]`` already holds the patched record's digests, so the stale artifact after a patch
        is the register row. Writing ``build_register()`` to ``extensions/records/<key>.json`` replaces a
        record with a document of another shape entirely, and ``verify_all`` then refuses the record it
        no longer contains.
        """
        sites = register_writes(self.source)
        self.assertTrue(sites, "no write takes build_register(), so the register is never published "
                               "and this gate has nothing to check")
        for lineno, path in sites:
            with self.subTest(line=lineno):
                self.assertIn("extensions/register.json", path,
                              f"line {lineno} publishes the register document to {path!r}; a record "
                              "file must receive a record")
        # Control: the detector reads the clobbering shape it is written to refuse.
        planted = ('def main():\n'
                   '    write(ROOT / f"extensions/records/{key}.json", build_register())\n')
        sites = register_writes(planted)
        self.assertEqual(len(sites), 1,
                         "the detector cannot see the shape this gate exists to refuse")
        self.assertNotIn("extensions/register.json", sites[0][1],
                         "the detector reports the path it matched, so the assertion above could "
                         "not be read back")

    def test_the_criteria_pin_states_the_release_category(self):
        """The pinned criteria document is addressed by release, and the module shows where it reads it.

        ``oaif.GRAMMAR_IDENTITY`` and ``oaif.__version__`` answer different questions and agree only at a
        grammar boundary, so the value alone cannot tell the two apart: the binding is what is checked, and
        then that ``criteria_pin`` actually reads it. The committed artifact's own claim is compared last.
        """
        bound = _bound_release_names(self.source)
        self.assertTrue(bound, "no name in the generator is bound from oaif.__version__, so the "
                               "criteria pin's version has no stated authority")
        used = _pin_version_expression(self.source)
        self.assertIn(used, bound,
                      f"criteria_pin sets its version from {used!r}, which this module does not bind "
                      "from the release authority")

        pin = json.loads(run_bounded(
            [sys.executable, "-c",
             "import json,build_records;print(json.dumps(build_records.criteria_pin()))"],
            cwd=str(ROOT), capture_output=True, text=True).stdout)
        from oaif import __version__
        self.assertEqual(pin["version"], __version__,
                         "the criteria pin no longer states the release the specification belongs to")
        committed = json.loads((ROOT / "extensions" / "register.json").read_text(encoding="utf-8"))
        self.assertEqual(committed["criteria"], pin,
                         "the committed register's criteria pin does not match what the generator "
                         "measures from the tree, so the register is stale rather than the generator")
        # Control: a grammar-bound name is a different authority and must not satisfy the reader.
        coupled = ('GRAMMAR = oaif.GRAMMAR_IDENTITY\n'
                   'def criteria_pin():\n    return {"version": GRAMMAR}\n')
        self.assertEqual(_bound_release_names(coupled), {},
                         "the binding reader accepts a grammar constant as a release authority")
        self.assertEqual(_pin_version_expression(coupled), "GRAMMAR",
                         "the pin reader cannot see the version expression it is meant to bound")

    # O2-015: the drift gate this module's header once said was missing, landed.
    #
    # `governance/contract-only-scope.md` stated the gap in the repository's own words -- "Placement is
    # a root-level convenience, not a contract artifact; no drift gate currently re-runs it, unlike
    # sdk/" -- and the consequence had already arrived by this revision. Measured at 84848b9: the
    # clause all four records quote sits at `specification/core.md:106` while every committed record
    # still names `:105`, and `extensions/register.json` carries the digests of those four stale
    # records. Nothing above noticed, because each arm reads the generator's syntax tree instead of
    # what it produces; `X.verify_all()` reads the bytes a correct run leaves behind, and this run was
    # not re-taken.
    #
    # The set below is a stated defect, not a threshold: it refuses drift this gate has not been told
    # about, and it refuses an exemption that stops diverging, so repairing the register with
    # `python build_records.py` turns this red until the list is deleted. Both arms are needed: a list
    # that only ever subtracts reads as a permanent allowance.
    #
    # Emptied on 2026-12-25 by the derived-record lane, in the same commit as the re-publication it
    # describes: `python build_records.py` moved all four records from the stale
    # `specification/core.md:105` to `:106`, where the clause each one quotes actually sits, and
    # `extensions/register.json` re-derived its digests from those bytes. The tree therefore agrees on
    # every listed path, which is the condition this constant exists to refuse carrying. Both arms of
    # the gate survive the deletion -- a drifted path that is not listed is still an unexpected one,
    # and the witness perturbation below still fires -- so an empty set is a measurement, not a
    # relaxed threshold: it fails again the moment any of these five artifacts diverges.
    STALE_AT_LANDING = frozenset()
    RUN_BOUND_SECONDS = 180

    def test_the_generator_republishes_what_the_tree_carries(self):
        """Re-run the root generator in a copied tree and hold its bytes to the committed ones.

        The copy is the point: ``build_records.py`` resolves ``ROOT`` from ``__file__`` and writes
        through it, so a run whose script lives under a temporary directory re-publishes the artifacts
        there and leaves the worktree untouched -- which is the same isolation
        ``test_the_harness_exit_status_refuses_a_red_suite`` in ``tests/test_cli_surface.py`` uses for
        the collection harness. Reading and writing happen inside the copy, so the comparison is
        between two generations of the same bytes rather than between a run and a stale import cache.
        """
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            # The tracked census, not a directory glob: `oaif.contract` refuses a partial tree ("the
            # OAIF data directories are absent beside this package"), and the freeze census in
            # `oaif/baseline.py` is the same `git ls-files` walk, so the copy the generator reads is
            # the set the repository attests. 658 files, ~13 MB, measured on this lane's host.
            listing = run_bounded(["git", "ls-files", "-z"], cwd=str(ROOT), capture_output=True,
                                  text=True, bound=self.RUN_BOUND_SECONDS)
            self.assertEqual(listing.returncode, 0, f"the tracked census failed: {listing.stderr[-300:]}")
            names = [name for name in listing.stdout.split("\0") if name]
            self.assertIn("build_records.py", names,
                          "the generator is no longer a tracked path, so this gate has nothing to run")
            for rel in names:
                source = ROOT / rel
                if not source.is_file():
                    continue
                target = work / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
            result = run_bounded([sys.executable, "-B", str(work / "build_records.py")],
                                 cwd=str(work), capture_output=True, text=True,
                                 bound=self.RUN_BOUND_SECONDS)
            self.assertEqual(result.returncode, 0,
                             f"build_records.py exited {result.returncode} in a copied root: "
                             f"{result.stderr[-600:]}")
            produced = sorted(p for p in (work / "extensions").rglob("*.json"))
            self.assertEqual(len(produced), len(list((ROOT / "extensions").rglob("*.json"))),
                             "the re-run added or removed an artifact under extensions/, so the "
                             "census below is comparing different trees")
            diverged = {p.relative_to(work).as_posix() for p in produced
                        if (ROOT / p.relative_to(work)).read_bytes() != p.read_bytes()}
            unexpected = sorted(diverged - self.STALE_AT_LANDING)
            self.assertEqual(unexpected, [],
                             f"the generator re-publishes these artifacts differently from the "
                             f"committed bytes and no gate noticed before this one: {unexpected}; "
                             "run `python build_records.py` and land its output with the change "
                             "that moved a quoted clause")
            self.assertEqual(diverged, self.STALE_AT_LANDING,
                             "these rows are listed as stale but the tree no longer diverges: the "
                             "register was re-published, so delete the listing rather than carry an "
                             f"allowance for bytes that agree (still diverging: {sorted(diverged)})")
            # Control: the census reacts to a byte it was not told about, so an empty `unexpected`
            # above is a measurement and not a comparison that cannot fail.
            witness = work / "extensions" / "schemas" / "record.schema.json"
            witness.write_bytes(witness.read_bytes() + b"\n")
            after = {p.relative_to(work).as_posix() for p in produced
                     if (ROOT / p.relative_to(work)).read_bytes() != p.read_bytes()}
            self.assertIn("extensions/schemas/record.schema.json", after - diverged,
                          "the byte comparison cannot see a perturbed artifact, so the drift it "
                          "reports is not evidence")


def _bound_release_names(source):
    """Names a module binds from ``oaif.__version__``, directly or through one assignment."""
    found = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.ImportFrom) and node.module == "oaif":
            for alias in node.names:
                if alias.name == "__version__":
                    found[alias.asname or alias.name] = "oaif.__version__"
        elif isinstance(node, ast.Assign) and ast.unparse(node.value) in found:
            for target in node.targets:
                if isinstance(target, ast.Name):
                    found[target.id] = found[ast.unparse(node.value)]
    return found


def _pin_version_expression(source):
    """The expression text ``criteria_pin`` puts under its ``version`` key."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.FunctionDef) and node.name == "criteria_pin":
            for inner in ast.walk(node):
                if isinstance(inner, ast.Dict):
                    for key, value in zip(inner.keys, inner.values):
                        if isinstance(key, ast.Constant) and key.value == "version":
                            return ast.unparse(value)
    raise AssertionError("criteria_pin no longer returns a dict with a version key")


if __name__ == "__main__":
    unittest.main()
