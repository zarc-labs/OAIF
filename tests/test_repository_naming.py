# SPDX-License-Identifier: Apache-2.0
"""Repository path-naming gate, ported from ZARC's terminology tooling.

ZARC enforces path naming inside ``src/engineering/tooling/publication/
check_terminology.py`` (``valid_filename`` / ``valid_directory`` plus the
repo-wide sweep) with ``docs/standards/naming-exceptions.json`` as its register.
OAIF has neither that engine nor any lint configuration, so nothing in CI ever
looked at how a path is named. This module ports the same mechanism using only
the standard library, so the gate holds in a bare checkout of the pinned
interpreter, and ``pyproject.toml`` enables Ruff's naming family (``N``) for the
Python identifiers that live inside those paths.

Net-zero-violation rule: the sweep runs over ``git ls-files``, so a new tracked
path must either conform or be registered in
``docs/standards/naming-exceptions.json`` with a reason, an owner and the
requirement that fixes it. The rules were not loosened to fit the existing
tree: ``test_exceptions_do_not_hide_a_loosened_rule`` re-checks every excepted
path against the bare rules, and ``test_exception_register_entries_are_all_live``
refuses an exception whose path is gone. No rename is proposed or implied here;
renaming a governed path additionally needs an owner decision and a
``governance/local-tree-disposition.json`` row.

Integration corrections (close-out leg, 2026-12-18): the ported engine carried two
defects that made it fail its own unit tests before any exception was consulted.
``load_exceptions`` tested the mandatory-section guard in the wrong direction, so a
register missing ``directories`` raised ``KeyError`` instead of being rejected; and
``valid_directory`` returned from the package-shape branch rather than falling
through, which rejected every ordinary lowercase tree directory. Both are fixed
here, not by editing the negative tests. Neither fix admits a name the documented
kebab-case, numeric, ADR or package conventions do not already admit.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCEPTIONS = ROOT / "docs/standards/naming-exceptions.json"

# Code modules carry a lowercase underscore stem. ``.mjs`` is code here: every
# conformance, metamodel, generator and binding module is imported by path, and
# conformance/common_outcomes.py restricts its own source paths to
# ``conformance/[A-Za-z0-9_]+.(py|mjs)``.
CODE_SUFFIXES = {".py", ".c", ".cpp", ".h", ".hpp", ".mjs"}
BUILTIN_FILES = {"README.md", "CMakeLists.txt"}
REQUIREMENTS = {"exact", "git-metadata", "license-metadata", "toolchain-metadata"}
FILE_RULE = re.compile(r"[a-z0-9]+(?:[.-][a-z0-9]+)*")
DOCUMENT_RULE = re.compile(r"(?:ADR|DD|ICD|VIEW)-[A-Z0-9]+(?:-[a-z0-9]+)*"
                          r"\.(?:md|csv|json|mmd|svg)")
CODE_STEM_RULE = re.compile(r"[a-z0-9_]+")
NUMERIC_DIR = re.compile(r"[0-9]+(?:\.[0-9]+)+")
PACKAGE_DIR = re.compile(r"[a-z][a-z0-9_]*")
KEBAB_DIR = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def strict_object(pairs):
    """Refuse a JSON object that repeats a key, so a register cannot double-list."""
    seen = set()
    for key, _ in pairs:
        if key in seen:
            raise ValueError("duplicate JSON key: " + key)
        seen.add(key)
    return dict(pairs)


def load_exceptions(root, raw=None):
    """Every exact-path naming exception must carry its reason, owner and requirement."""
    target = Path(root) / "docs/standards/naming-exceptions.json"
    document = json.loads(target.read_bytes() if raw is None else raw, object_pairs_hook=strict_object)
    # ``schema``, ``files`` and ``directories`` are mandatory sections; ``comment``
    # is optional prose. A register missing a mandatory section is malformed
    # (see the {"schema": 1, "files": []} negative case below), not merely sparse.
    if not isinstance(document, dict) or not set(document) >= {"schema", "files", "directories"}:
        raise ValueError("invalid naming exception register")
    if set(document) - {"schema", "comment", "files", "directories"}:
        raise ValueError("unknown naming exception register section")
    if document["schema"] != 1:
        raise ValueError("unknown naming exception schema")
    register = {"files": {}, "directories": {}}
    for section in ("files", "directories"):
        if not isinstance(document[section], list):
            raise ValueError(section + " must be a list")
        for entry in document[section]:
            if not isinstance(entry, dict) or set(entry) != {"path", "reason", "owner", "requirement"}:
                raise ValueError("invalid naming exception entry")
            for field in ("path", "reason", "owner"):
                if not isinstance(entry[field], str) or not entry[field].strip():
                    raise ValueError("exception without a recorded reason and owner")
            if entry["path"] in register[section]:
                raise ValueError("duplicate naming exception: " + entry["path"])
            if entry["requirement"] not in REQUIREMENTS:
                raise ValueError("invalid naming exception requirement")
            register[section][entry["path"]] = entry
    return register


_REGISTER = None


def exceptions():
    global _REGISTER
    if _REGISTER is None:
        _REGISTER = load_exceptions(ROOT)
    return _REGISTER


def valid_filename(rel, register=None):
    """Is this tracked file named by the convention, or excepted with a reason?"""
    register = exceptions() if register is None else register
    path = Path(rel.as_posix() if isinstance(rel, Path) else rel)
    name = path.name
    if rel in register["files"] or name in BUILTIN_FILES:
        return True
    if path.suffix in CODE_SUFFIXES:
        return CODE_STEM_RULE.fullmatch(path.stem) is not None
    if DOCUMENT_RULE.fullmatch(name):
        return True
    return FILE_RULE.fullmatch(name) is not None


def valid_directory(rel, register=None, paths=None):
    """Is this tracked directory named by the convention, or excepted with a reason?"""
    register = exceptions() if register is None else register
    rel = rel.as_posix() if isinstance(rel, Path) else rel
    name = Path(rel).name
    recorded = register["directories"].get(rel)
    if recorded is not None:
        return True
    if NUMERIC_DIR.fullmatch(name):
        return True
    if PACKAGE_DIR.fullmatch(name):
        # A package-shaped name is only a Python package if it is one. Absent an
        # ``__init__.py`` the directory is judged by the kebab-case convention, so
        # an ordinary lowercase tree directory (``docs``, ``api``, ``sdk``) is not
        # a violation while an underscored non-package (``local_exchange``) is.
        marker = rel + "/__init__.py"
        if (marker in paths) if paths is not None else (ROOT / marker).is_file():
            return True
    return KEBAB_DIR.fullmatch(name) is not None


def tracked_paths():
    completed = subprocess.run(["git", "--no-replace-objects", "-C", str(ROOT), "ls-files", "-z"],
                               check=True, capture_output=True)
    return [entry.decode("utf-8", "replace") for entry in completed.stdout.split(b"\0") if entry]


def directory_paths(paths):
    parents = set()
    for rel in paths:
        parts = rel.split("/")[:-1]
        for index in range(1, len(parts) + 1):
            parents.add("/".join(parts[:index]))
    return sorted(parents)


def naming_violations(paths, register=None, names=None, directories=None):
    """Every tracked path that neither conforms nor is excepted, with the rule name."""
    register = exceptions() if register is None else register
    names = set(paths) if names is None else names
    found = []
    for rel in sorted(paths):
        if not valid_filename(rel, register):
            found.append((rel, "filename", Path(rel).name))
    for rel in directory_paths(paths) if directories is None else sorted(directories):
        if not valid_directory(rel, register, names):
            found.append((rel, "directory", Path(rel).name))
    return found


class RepositoryNamingTests(unittest.TestCase):
    def test_filename_rules_accept_conforming_names(self):
        register = {"files": {}, "directories": {}}
        self.assertTrue(valid_filename("registry/draft-interfaces.json", register))
        self.assertTrue(valid_filename("tests/test_repository_naming.py", register))
        self.assertTrue(valid_filename("conformance/common_outcomes.mjs", register))
        self.assertTrue(valid_filename("sdk/oaif/observation.h", register))
        self.assertTrue(valid_filename("test-vectors/d08-golden-vectors.json", register))
        self.assertTrue(valid_filename("docs/adr/ADR-0001-interface-contract.md", register))
        self.assertTrue(valid_filename(".github/workflows/ci.yml", register))
        self.assertTrue(valid_filename("src/CMakeLists.txt", register))

    def test_filename_rules_reject_nonconforming_names(self):
        register = {"files": {}, "directories": {}}
        for rel in ("docs/Software Requirements.md", "src/VehicleController.cpp",
                    "sdk/VehicleObservation.h", "conformance/check-new-name.mjs",
                    "bindings/js/d07ModelMetadata.mjs", "tests/Test_Naming.py",
                    "requirements/OAIF-SRS-draft.md", "docs/PULL_REQUEST_TEMPLATE.md",
                    "docs/UPPER_case.json", "scripts/build_all.sh"):
            self.assertFalse(valid_filename(rel, register), rel)

    def test_directory_rules(self):
        register = {"files": {}, "directories": {}}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertTrue(valid_directory("docs/5.0.0", register, set()))
            self.assertTrue(valid_directory("requirements/draft-increment-01", register, set()))
            self.assertFalse(valid_directory("docs/SoftwareDesign", register, set()))
            self.assertFalse(valid_directory("docs/not_a_package", register, set()))
            (root / "local_exchange").mkdir()
            self.assertTrue(valid_directory("local_exchange", register, {"local_exchange/__init__.py"}))
            self.assertFalse(valid_directory("local_exchange", register, set()))
            self.assertFalse(valid_directory("docs/ISSUE_TEMPLATE", register, set()))
            self.assertFalse(valid_directory(".github", register, set()))

    def test_every_tracked_path_is_named_conformingly_or_excepted(self):
        paths = tracked_paths()
        self.assertGreater(len(paths), 400, "the naming sweep must see the tracked tree")
        violations = naming_violations(paths)
        self.assertEqual(violations, [],
                         f"{len(violations)} tracked path(s) break the naming convention and are "
                         "not in docs/standards/naming-exceptions.json: "
                         + ", ".join(f"{rel} [{kind}]" for rel, kind, _ in violations[:10]))

    def test_exception_register_entries_are_all_live(self):
        register = exceptions()
        paths = set(tracked_paths())
        stale_files = sorted(p for p in register["files"] if p not in paths)
        stale_dirs = sorted(p for p in register["directories"]
                            if p not in set(directory_paths(paths)))
        self.assertEqual(stale_files, [], "exception for a path that is not tracked: "
                                          + ", ".join(stale_files))
        self.assertEqual(stale_dirs, [], "exception for a directory that is not tracked: "
                                         + ", ".join(stale_dirs))

    def test_exceptions_do_not_hide_a_loosened_rule(self):
        bare = {"files": {}, "directories": {}}
        paths = set(tracked_paths())
        for rel in exceptions()["files"]:
            self.assertFalse(valid_filename(rel, bare),
                             f"{rel} is excepted but already conforms; the exception is dead weight")
        for rel in exceptions()["directories"]:
            self.assertFalse(valid_directory(rel, bare, paths),
                             f"{rel} is excepted but already conforms; the exception is dead weight")

    def test_non_exact_requirements_point_at_external_mandates(self):
        for rel, entry in exceptions()["files"].items():
            requirement = entry["requirement"]
            with self.subTest(path=rel):
                if requirement == "git-metadata":
                    self.assertTrue(rel.startswith(".github/") or Path(rel).parent == Path("."),
                                    "git-metadata exception outside the root or .github")
                elif requirement == "license-metadata":
                    self.assertEqual(Path(rel).name, "LICENSE",
                                     "license-metadata exception is not a licence file")
                elif requirement == "toolchain-metadata":
                    self.assertTrue(rel.endswith(".cmake.in") or rel.endswith("CMakeLists.txt"),
                                    "toolchain-metadata exception is not a toolchain-mandated name")
                else:
                    self.assertEqual(requirement, "exact", "unknown naming requirement")
        for rel, entry in exceptions()["directories"].items():
            if entry["requirement"] == "git-metadata":
                self.assertTrue(rel.startswith(".github"), f"{rel} is not a GitHub-mandated directory")

    def test_exception_register_requires_reason_owner_and_requirement(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "docs" / "standards"
            target.mkdir(parents=True)
            entry = {"path": "LICENSE", "reason": "licence filename", "owner": "maintainers",
                     "requirement": "license-metadata"}
            register = target / "naming-exceptions.json"
            register.write_text(json.dumps({"schema": 1, "files": [entry], "directories": []}),
                                encoding="utf-8")
            self.assertEqual(load_exceptions(tmp)["files"]["LICENSE"]["owner"], "maintainers")
            for broken, pattern in (
                ({"schema": 1, "files": [dict(entry, owner=" ")], "directories": []},
                 "reason and owner"),
                ({"schema": 1, "files": [dict(entry, requirement="because")], "directories": []},
                 "invalid naming exception requirement"),
                ({"schema": 1, "files": [entry, entry], "directories": []},
                 "duplicate naming exception"),
                ({"schema": 2, "files": [], "directories": []}, "unknown naming exception schema"),
                ({"schema": 1, "files": {"LICENSE": entry}, "directories": []}, "must be a list"),
                ({"schema": 1, "files": [dict(entry, extra=1)], "directories": []},
                 "invalid naming exception entry"),
                ({"schema": 1, "files": []}, "invalid naming exception register"),
            ):
                register.write_text(json.dumps(broken), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, pattern):
                    load_exceptions(tmp)
            register.write_text('{"schema": 1, "files": [], "files": [], "directories": []}',
                                encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                load_exceptions(tmp)

    def test_sweep_fails_on_a_path_that_only_an_exception_would_admit(self):
        paths = ["docs/Design Notes.md", "sdk/oaif/observation.h"]
        self.assertEqual([rel for rel, _, _ in naming_violations(paths, {"files": {},
                                                                        "directories": {}})],
                         ["docs/Design Notes.md"])
        excepted = {"files": {"docs/Design Notes.md": {"path": "docs/Design Notes.md",
                                                       "reason": "test fixture",
                                                       "owner": "test", "requirement": "exact"}},
                    "directories": {}}
        self.assertEqual(naming_violations(paths, excepted), [])

    def test_ruff_configuration_selects_only_naming_rules(self):
        try:
            import tomllib
        except ModuleNotFoundError:  # pragma: no cover - CI runs a pinned 3.12
            self.skipTest("tomllib needs Python 3.11 or newer to read pyproject.toml")
        config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        ruff = config["tool"]["ruff"]
        self.assertEqual(sorted(ruff), ["lint", "target-version"],
                         "pyproject.toml carries unreviewed Ruff settings")
        self.assertEqual(ruff["target-version"], "py312")
        self.assertEqual(sorted(ruff["lint"]), ["select"],
                         "only the naming selection is authorised in this change")
        self.assertEqual(ruff["lint"]["select"], ["N"],
                         "only Ruff's naming family is authorised; switching on other rule "
                         "families is a separate owner decision")


if __name__ == "__main__":
    unittest.main()
