"""Packaging and resource-safety gates for the OAIF candidate distribution (audit item E3).

Three claims are held here, each by measurement rather than by restatement:

* the project metadata in ``pyproject.toml`` describes this tree and adds no second authority --
  one version binding, one dependency list, one interpreter floor, and a declared file set that
  agrees with the files that actually exist;
* every repository data read resolves through the one resolver in ``oaif/contract.py``, and that
  resolver refuses a tree that does not carry the data rather than reporting a missing file;
* the freeze census cannot come back empty and be read as a clean verdict, which is what happens
  when the installed package directory sits inside somebody else's working tree.

A pass here is an integrity statement about the distribution, not an approval of the candidate.
"""
import ast
import fnmatch
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

import oaif
from oaif import baseline, contract, status
from oaif.contract import DATA_DIRS, InvalidContract, ROOT, data_path, repo_root

PYPROJECT = ROOT / "pyproject.toml"
PACKAGE = ROOT / "oaif"
# The functions that answer a repository data location. A read that reaches the tree any other
# way bypasses the refusal this module gates, so the call sites are what gets censused.
RESOLVERS = ("data_path", "repo_root", "read_local_schema")
WORKFLOW_FILES = (".github/workflows/verify.yml", ".github/workflows/publish.yml")
ROOT_DERIVATION = ("Path(__file__)", ".parents[")


def tracked():
    """Every tracked repository-relative POSIX path."""
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True)
    return {p for p in out.stdout.decode("utf-8", "surrogateescape").split("\0") if p}


def metadata():
    return tomllib.loads(PYPROJECT.read_bytes().decode("utf-8"))


def string_literals(path):
    """Every string literal in a module source, including module-level constant values."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = {node.value for node in ast.walk(tree)
             if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            found.add(node.value.value)
    return found


def resolver_arguments(path):
    """The literal arguments the shipped code hands to the resource resolver."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in RESOLVERS:
            for arg in list(node.args) + [kw.value for kw in node.keywords]:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    found.add(arg.value)
    return found


def opened_data_directories(names):
    """Top-level data directories the shipped code opens, by resolver argument and by tracked path.

    Two shapes carry the same intent: ``data_path("bindings/catalog.json")`` names a tracked file
    whose first segment is the directory, and ``data_path("conformance", "manifest.json")`` names
    the directory itself as one segment. Prose contributes nothing, because only arguments to the
    resolver functions and literals that equal tracked paths count. Directories whose tracked
    contents are all Python modules are excluded: the resolver declares where repository *data*
    lives, and the package directory holds code.
    """
    data_roots = {name.split("/")[0] for name in names if "/" in name and not name.endswith(".py")}
    found = set()
    for path in sorted(PACKAGE.glob("*.py")):
        tokens = resolver_arguments(path) | {token.strip() for token in string_literals(path)}
        for token in tokens:
            if not token:
                continue
            if token.endswith("/"):
                if token[:-1] in data_roots:
                    found.add(token[:-1])
            elif token in names and not token.endswith(".py"):
                found.add(token.split("/")[0])
            elif "/" not in token and token in data_roots \
                    and token in resolver_arguments(path):
                found.add(token)
    return found


def root_joins(path):
    """Line numbers where a module joins ``ROOT`` to something, i.e. bypasses the resolver."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) \
                and isinstance(node.left, ast.Name) and node.left.id == "ROOT":
            found.add(node.lineno)
    return found


def init_repository(directory):
    subprocess.run(["git", "init", "-q", str(directory)], check=True, capture_output=True)
    return Path(directory)


class ResourceResolver(unittest.TestCase):
    def test_pk_resolver_returns_the_checkout_root(self):
        """Inside a repository tree the resolver answers with the checkout root, as before."""
        root = repo_root()
        self.assertEqual(root, ROOT)
        self.assertEqual(root, PACKAGE.resolve().parent)
        for name in DATA_DIRS:
            with self.subTest(directory=name):
                self.assertTrue((root / name).is_dir(), f"{name} is not a directory in the tree")

    def test_pk_data_path_refuses_a_part_that_escapes_the_root(self):
        """A part that leaves the root, or is not a relative name, is refused before any read."""
        for parts in (("..", "requirements.md"), ("schemas", "..", "escape.md"),
                      ("/etc/passwd",), ("..\\outside.json",), ("",), (None,),
                      (Path("schemas"),), ("docs\\..\\escape.md",)):
            with self.subTest(parts=parts):
                with self.assertRaises(InvalidContract):
                    data_path(*parts)
        # A plain repository-relative path is answered, and answered inside the root.
        resolved = data_path("schemas", "interface.schema.json")
        self.assertTrue(resolved.is_file(), resolved)
        self.assertEqual(resolved, ROOT / "schemas" / "interface.schema.json")

    def test_pk_resolver_refuses_a_tree_without_the_data(self):
        """An installed package directory names the absent data rather than failing later."""
        with tempfile.TemporaryDirectory() as directory:
            fake = Path(directory) / "site-packages" / "oaif"
            fake.mkdir(parents=True)
            with mock.patch.object(contract, "ROOT", fake):
                with self.assertRaises(InvalidContract) as caught:
                    repo_root()
                message = str(caught.exception)
            self.assertTrue(message.startswith("source: "), message)
            for name in DATA_DIRS:
                self.assertIn(name, message, f"the refusal does not name {name}")
            # The refusal is a refusal, not a fallback: no path is handed back for a caller to read.
            with mock.patch.object(contract, "ROOT", fake):
                with self.assertRaises(InvalidContract):
                    data_path("bindings", "catalog.json")

    def test_pk_repository_root_has_one_derivation(self):
        """No shipped module derives a repository root of its own besides the resolver's constant."""
        offenders = [path.relative_to(ROOT).as_posix() for path in sorted(PACKAGE.glob("*.py"))
                     if any(token in path.read_text(encoding="utf-8") for token in ROOT_DERIVATION)]
        self.assertEqual(offenders, ["oaif/contract.py"],
                         f"repo-root derivations outside the resolver: {offenders}")

    def test_pk_repository_reads_join_no_root_outside_the_resolver(self):
        """Every ``ROOT`` join lives in ``repo_root``; readers go through the resolver instead.

        The single surviving join is the precondition test itself, which cannot ask the resolver
        which directories the resolver is about to check for.
        """
        for path in sorted(PACKAGE.glob("*.py")):
            joins = root_joins(path)
            if path.name != "contract.py":
                with self.subTest(module=path.name):
                    self.assertEqual(joins, set(),
                                     f"{path.name} joins ROOT by hand, bypassing the refusal in "
                                     "repo_root; route the read through data_path instead")
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            guard = {node.lineno for node in ast.walk(tree)
                     if isinstance(node, ast.FunctionDef) and node.name == "repo_root"}
            self.assertTrue(guard, "oaif/contract.py no longer defines repo_root")
            definition = next(node for node in tree.body
                              if isinstance(node, ast.FunctionDef) and node.name == "repo_root")
            inside = {line for line in joins
                      if definition.lineno <= line <= definition.end_lineno}
            with self.subTest(module="contract.py"):
                self.assertEqual(joins - inside, set(),
                                 "a ROOT join outside repo_root escaped the resolver")

    def test_pk_declared_data_dirs_equal_the_ones_the_code_opens(self):
        """Set equality, not a subset: the resolver declares exactly the data directories opened."""
        opened = opened_data_directories(tracked())
        self.assertTrue(opened, "no repository data directory is named by the shipped code")
        self.assertEqual(set(DATA_DIRS), opened,
                         f"declared {sorted(DATA_DIRS)} against opened {sorted(opened)}")


class DistributionMetadata(unittest.TestCase):
    def test_pk_declared_package_data_matches_the_package_tree(self):
        """Package data is declared if and only if the package directory actually holds data files."""
        declared = metadata().get("tool", {}).get("setuptools", {}).get("package-data", {})
        inside = {p for p in tracked() if p.startswith("oaif/") and not p.endswith(".py")}
        matched = set()
        for package, globs in sorted(declared.items()):
            for glob in globs:
                pattern = f"{package}/{glob}"
                hits = [p for p in tracked() if fnmatch.fnmatch(p, pattern)]
                with self.subTest(glob=pattern):
                    self.assertTrue(hits, f"declared package-data glob {pattern} matches no file")
                matched.update(hits)
        self.assertEqual(matched, matched & inside,
                         f"a package-data glob reaches outside the package: {sorted(matched)}")
        self.assertEqual(inside, matched,
                         f"in-package data files and declarations differ: {sorted(inside)}")

    def test_pk_metadata_reads_dependencies_from_the_single_requirements_file(self):
        """requirements.txt stays the one dependency authority; no second list is invented."""
        project = metadata()["project"]
        self.assertIn("dependencies", project.get("dynamic", []),
                      "dependencies are not declared dynamic")
        self.assertNotIn("dependencies", project, "pyproject restates a second dependency list")
        directive = metadata()["tool"]["setuptools"]["dynamic"]["dependencies"]
        self.assertEqual(directive.get("file"), ["requirements.txt"])
        pins = [line.strip() for line in
                (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.startswith("#")]
        self.assertTrue(pins, "requirements.txt declares no pins")
        for pin in pins:
            with self.subTest(pin=pin):
                self.assertRegex(pin, r"^[A-Za-z0-9][A-Za-z0-9._-]*==[0-9][^=]*$")

    def test_pk_metadata_does_not_restate_the_version(self):
        """The version is read from the single authority, and no metadata value carries it."""
        project = metadata()["project"]
        self.assertIn("version", project.get("dynamic", []))
        self.assertNotIn("version", project, "pyproject binds a static version")
        directive = metadata()["tool"]["setuptools"]["dynamic"]["version"]
        self.assertEqual(directive.get("attr"), "oaif.__version__")
        authority = oaif.__version__
        values = [value for table in metadata().values() if isinstance(table, dict)
                  for value in table.values() if isinstance(value, str)]
        self.assertTrue(values, "no metadata string value found to gate")
        for value in values:
            self.assertNotIn(authority, value, f"metadata value {value!r} restates the version")

    def test_pk_metadata_ships_only_the_package(self):
        """Discovery is explicit, so no content directory is mistaken for an importable package."""
        tables = metadata()["tool"]["setuptools"]
        self.assertEqual(tables.get("packages"), ["oaif"])
        self.assertNotIn("find", tables, "auto-discovery would sweep the content directories")
        self.assertNotIn("data-files", tables,
                         "data-files installs outside the package, where this tool cannot resolve it")

    def test_pk_requires_python_covers_the_hosted_interpreter(self):
        """The declared floor admits the interpreter every hosted job pins, and no lower one."""
        floor = metadata()["project"]["requires-python"]
        self.assertTrue(floor.startswith(">="), floor)
        declared = tuple(int(part) for part in floor[2:].split(".")[:2])
        pinned = {line.split("'")[1] for rel in WORKFLOW_FILES
                  for line in (ROOT / rel).read_text(encoding="utf-8").splitlines()
                  if "python-version" in line and "'" in line}
        self.assertEqual(len(pinned), 1, f"the hosted jobs pin more than one interpreter: {pinned}")
        hosted = tuple(int(part) for part in next(iter(pinned)).split(".")[:2])
        self.assertLessEqual(declared, hosted,
                             f"requires-python {floor} excludes the hosted interpreter {hosted}")


class AuditableCensus(unittest.TestCase):
    def census_root(self, root):
        """A root that carries the data directories, so the census is what gets tested.

        ``repo_root`` refuses a tree without the data before any reader runs, which is the right
        precedence and the wrong fixture: a census guard can only be reached by a root that passes
        it. Creating the directories empty is enough, because the precondition is their presence.
        """
        for name in DATA_DIRS:
            (root / name).mkdir(parents=True, exist_ok=True)
        return root

    def census_refusal(self, root, needle):
        """``tracked_paths`` refuses ``root``, and says why, rather than answering with nothing."""
        with mock.patch.object(contract, "ROOT", self.census_root(root)):
            with self.assertRaises(InvalidContract) as caught:
                baseline.tracked_paths()
        self.assertIn(needle, str(caught.exception), str(caught.exception))

    def test_pk_census_refuses_a_directory_that_is_not_a_repository(self):
        """With no repository at all the census refuses; no caller can receive an empty tuple."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with mock.patch.dict(os.environ, {"GIT_DIR": str(root / "absent.git")}):
                self.census_refusal(root, "git")

    def test_pk_census_refuses_a_root_inside_an_enclosing_repository(self):
        """The installed layout is not auditable, and git reports success with no paths there.

        A package directory under a virtualenv inside a checked-out project is not a repository of
        its own: ``git ls-files`` exits zero and lists nothing. Before this guard ``build`` turned
        that empty census into a manifest pinning zero files that ``write`` then verified before
        publishing it, and ``verify`` compared a record against nothing.
        """
        with tempfile.TemporaryDirectory() as directory:
            outer = init_repository(Path(directory) / "outer")
            nested = outer / "lib" / "site-packages"
            nested.mkdir(parents=True)
            probe = subprocess.run(["git", "ls-files", "-z"], cwd=nested, capture_output=True)
            self.assertEqual((probe.returncode, probe.stdout), (0, b""),
                             "positive control: git succeeds there and reports no paths")
            prefix = subprocess.run(["git", "rev-parse", "--show-prefix"], cwd=nested,
                                    capture_output=True).stdout
            self.assertTrue(prefix.strip(), "positive control: git reports the enclosing prefix")
            self.census_refusal(nested, "enclosing")

    def test_pk_census_refuses_a_repository_with_an_empty_index(self):
        """A repository with nothing tracked is a real working tree and still attests no freeze."""
        with tempfile.TemporaryDirectory() as directory:
            root = init_repository(Path(directory) / "fresh")
            prefix = subprocess.run(["git", "rev-parse", "--show-prefix"], cwd=root,
                                    capture_output=True).stdout.strip()
            self.assertEqual(prefix, b"", "the census must be taken at the top level of its tree")
            self.census_refusal(root, "no tracked paths")

    def test_pk_builder_refuses_a_tree_it_cannot_audit(self):
        """``build`` is the command that used to succeed on an empty census; it must not."""
        revision = "0" * 40
        with tempfile.TemporaryDirectory() as directory:
            outer = init_repository(Path(directory) / "outer")
            nested = self.census_root(outer / "lib" / "site-packages")
            nested.mkdir(parents=True, exist_ok=True)
            fresh = self.census_root(init_repository(Path(directory) / "fresh"))
            for label, root in (("enclosing tree", nested), ("empty index", fresh)):
                with self.subTest(census=label):
                    with mock.patch.object(contract, "ROOT", root):
                        with self.assertRaises(InvalidContract) as caught:
                            baseline.build(1, 1, revision, revision)
                    self.assertIn("tracked", str(caught.exception).lower(), str(caught.exception))

    def test_pk_freeze_commands_refuse_a_non_repository_copy(self):
        """The CLI refuses in a copy of the tree that carries no repository, printing no verdict.

        This is the installed shape end to end: the package resolves its own root from its file
        location, that root is not a working tree, and each command has to say so and exit
        non-zero rather than print a clean verdict over an inventory of nothing.
        """
        copy = Path(tempfile.mkdtemp(prefix="oaif-norepo-"))
        try:
            for name in DATA_DIRS:
                shutil.copytree(ROOT / name, copy / name)
            env = dict(os.environ, PYTHONPATH=str(copy), GIT_DIR=str(copy / "absent.git"))
            commands = (["baseline-verify"],
                        ["baseline-build", "--verdict-run", "1", "--verdict-tests", "1",
                         "--verdict-revision", "0" * 40])
            for command in commands:
                with self.subTest(command=command[0]):
                    outcome = subprocess.run([sys.executable, "-m", "oaif", *command], cwd=copy,
                                             env=env, capture_output=True, text=True, timeout=180)
                    self.assertNotEqual(outcome.returncode, 0,
                                        f"{command[0]} reported success outside a repository")
                    self.assertNotIn("FROZEN_REVIEW_CANDIDATE", outcome.stdout)
                    self.assertTrue((outcome.stderr + outcome.stdout).strip(),
                                    f"{command[0]} refused with no explanation")
        finally:
            shutil.rmtree(copy, ignore_errors=True)

    def test_pk_published_surface_shares_the_census_guard(self):
        """The site generator enumerates through the same guarded census, not a second walk."""
        self.assertIs(status.tracked_paths, baseline.tracked_paths)


if __name__ == "__main__":
    unittest.main()
