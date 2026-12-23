"""The extension register generator is a script, and the register it writes is its own last word.

``build_records.py`` is the authoring-side generator for ``extensions/records/*.json`` and
``extensions/register.json``. No drift gate re-runs it -- ``governance/contract-only-scope.md`` says so in
its own row -- so a suite that only reads the artifacts it produced cannot see the generator itself
breaking. Two shapes were measured on 2026-12-23 and are pinned here: the module used to write on import,
and its refusal-repair branch used to write the whole register document over the record file it had just
patched. Both are invisible to ``verify_all``, which reads the bytes a correct run leaves behind.

The gates read the generator's syntax tree rather than its output, so deleting either behaviour turns this
red. Each arm states the control that shows its reader is live, because a census that returns nothing for
the wrong reason reads as a pass.
"""

from __future__ import annotations

import ast
import hashlib
import json
import sys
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
