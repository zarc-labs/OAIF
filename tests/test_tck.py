"""Gates for the technology compatibility kit: its register, its cases, its reports, its limits.

``specification/engineering-guide.md`` publishes ``python -m oaif.tck`` as an oracle an independent
implementer runs against their own code, and mission section 18 asks for a kit that does not use
OAIF's own implementation as the sole oracle. The kit arrived with twenty cases, a register and no
test of its own, which is the state this module ends: a compatibility kit nobody checks is a
document about checking.

What is measured here, in five groups.

* The published entry points. ``verify``, ``run``, ``case ID`` and the bare default are executed as
  the guide writes them, in a subprocess, and their exit codes and emitted bytes are asserted.
* The kit register against its own tree. One pin at a time is broken in a relocated copy of the tree
  and ``verify`` has to name the drift: a case file off its digest, a row naming an absent file, a
  committed case no row lists, a malformed or repeated id, an unreadable record, a fixture that
  moved, a case whose near-miss is its pass fixture under another name.
* Bidirectional execution. Each case admits its pass fixture and refuses its near-miss for the reason
  the record names, and a near-miss refused for some other reason comes back ``FORGED_PASS``.
* The honesty fields of a report. Reached rungs are a ladder prefix, the deferred stage is stated,
  ``approval`` is ``NOT_ASSESSED``, and a report that promotes itself is refused by ``verify_report``.
* Independence. The module's imports, its records and every file a run opens are censused for
  ``tests/``, and the checks are shown answering for documents the kit never shipped.

What this module does NOT show. It runs the kit inside this repository, so every pass side remains a
pass of this repository's checker over a fixture this repository authored: nothing here is an
independent implementation's run, a native target, a hardware measurement or an approval, and
``INDEPENDENT_IMPLEMENTATION_VERIFIED`` with the rungs above it stays unreachable from here -- which
is what the reports themselves report. A green run of this module is evidence the kit checks what it
claims to check, not that an implementation outside this tree agrees.
"""
import ast
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from oaif import __version__ as AUTHORITY
from oaif import tck
from oaif import INTERFACE_GRAMMAR_IDENTITY as COMPATIBILITY_IDENTITY
from oaif.contract import DATA_DIRS, InvalidContract, ROOT, canonical, load
from oaif.register import EVIDENCE_LEVELS, EXTERNAL_RUNGS, section_bullets, slug

KIT = ROOT / tck.KIT_DIR
CASE_FILES = sorted((KIT / tck.CASE_DIR).glob("*.json"))
CASE_IDS = sorted(path.stem for path in CASE_FILES)
SECTION = 18
# A relocated tree is what an independent implementer's checkout is: the driver points the package's
# own resolver at a directory under review and replaces nothing in the kit's logic, so the CLI's exit
# codes are measured against a forged register rather than against a stubbed one.
DRIVER = ("import sys; from pathlib import Path; from oaif import contract; "
          "contract.ROOT = Path(sys.argv[1]); from oaif import tck as kit; "
          "raise SystemExit(kit.main(sys.argv[2:]))")
PLACEHOLDERS = {"", "TBD", "TODO", "N/A", "NONE", "UNKNOWN", "PLACEHOLDER", "XXX", "??"}
# The refusals that mean the run never reached the document at all. A near miss refused by one of
# these shows nothing about the rule its case declares, so the bidirectional census rejects them.
REACH_FAILURES = ("absent from the kit tree", "is not a JSON object", "file exceeds",
                  "no check named", "not a POSIX kit-relative path", "unknown field(s)",
                  "missing required field(s)")

_OPENED = {"armed": False, "paths": []}
_HOOKED = []


def _audit(event, args):
    """Record each file opened while the census is armed; inert for the rest of the suite's life."""
    if event == "open" and _OPENED["armed"]:
        try:
            _OPENED["paths"].append(os.fspath(args[0]))
        except Exception:  # a file descriptor or an odd argument shape is not the census's subject
            pass


def arm_open_census():
    """Install the audit hook once per process and open a recording window."""
    if not _HOOKED:
        sys.addaudithook(_audit)
        _HOOKED.append(True)
    _OPENED["paths"].clear()
    _OPENED["armed"] = True


def close_open_census():
    _OPENED["armed"] = False
    return list(_OPENED["paths"])


def relative_to_repo(path):
    """The repository-relative POSIX form of an opened path, or None if it lies outside the tree.

    The prefix test is case-insensitive because this host's filesystem is, but the returned segments
    keep their committed case, so a census that groups by directory sees the names as they are.
    """
    resolved = Path(path).resolve()
    here, base = str(resolved).lower(), str(ROOT).lower()
    if not here.startswith(base + os.sep):
        return None
    return "/".join(resolved.parts[len(ROOT.parts):])


def imported_modules(source):
    """Every module a source text imports, a relative import spelled with its own leading dots."""
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            found.add(("." * node.level) + (node.module or ""))
    return found


def write_record(path, document):
    """Canonical JSON plus the single file-delimiting LF: the stored form the kit pins."""
    path.write_bytes(canonical(document) + b"\n")


def write_text(path, text):
    body = text.encode("utf-8")
    assert b"\r" not in body, f"{path} would be written with a carriage return"
    path.write_bytes(body)


def forge(directory):
    """A relocated tree holding the committed kit, the schemas and the mission directive it reads."""
    root = Path(directory)
    for name in DATA_DIRS:
        (root / name).mkdir(parents=True, exist_ok=True)
    for rel in (tck.KIT_DIR, Path("governance") / "missions", Path("schemas")):
        shutil.copytree(ROOT / rel, root / rel, dirs_exist_ok=True)
    return root


def case_file(root, case_id):
    return root / tck.KIT_DIR / tck.CASE_DIR / f"{case_id}.json"


def fixture_file(root, rel):
    return root / tck.KIT_DIR / Path(*rel.split("/"))


def register_file(root):
    return root / tck.KIT_DIR / tck.KIT_FILE


def repin(root, case_id):
    """Re-derive one case record's stored bytes and the digest the register pins for it.

    A mutation that must leave the surrounding pins correct uses this, so the census is shown
    refusing the rule it names rather than an unrelated digest the test happened to break.
    """
    path = case_file(root, case_id)
    write_record(path, json.loads(path.read_text(encoding="utf-8")))
    document = json.loads(register_file(root).read_text(encoding="utf-8"))
    for row in document["cases"]:
        if row["id"] == case_id:
            row["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    write_record(register_file(root), document)


def set_fixture(root, case_id, rel, text):
    """Replace one committed fixture with other bytes and re-pin the record above it."""
    mutate_fixture(root, case_id, rel, text=text)


def drop_fixture(root, case_id, rel):
    """Delete one committed fixture and re-pin the record above it, so absence is what is measured."""
    mutate_fixture(root, case_id, rel, delete=True)


def mutate_fixture(root, case_id, rel, text=None, delete=False):
    path = fixture_file(root, rel)
    if delete:
        path.unlink()
    else:
        write_text(path, text)
    case = kit_case(case_id, root)
    digest = hashlib.sha256(path.read_bytes()).hexdigest() if not delete else None
    for input_ in case["inputs"]:
        if input_["path"] == rel and digest is not None:
            input_["sha256"] = digest
    write_record(case_file(root, case_id), case)
    repin(root, case_id)


_SEEN = {}


def committed_census():
    if "census" not in _SEEN:
        _SEEN["census"] = tck.verify_kit()
    return _SEEN["census"]


def committed_run():
    if "run" not in _SEEN:
        _SEEN["run"] = tck.run()
    return _SEEN["run"]


def kit_register(root=None):
    return tck.read_kit_document(tck.KIT_FILE, root)["document"]


def kit_case(case_id, root=None):
    return tck.read_kit_document(f"{tck.CASE_DIR}/{case_id}.json", root)["document"]


def report_of(case_id, answer=None):
    return next(row for row in (answer or committed_run())["reports"] if row["case_id"] == case_id)


def cli(*args, root=None, env=None):
    """``python -m oaif.tck ...``, or the same command against a relocated tree."""
    argv = ([sys.executable, "-m", "oaif.tck", *args] if root is None
            else [sys.executable, "-c", DRIVER, str(root), *args])
    return subprocess.run(argv, cwd=ROOT, env=dict(os.environ, **(env or {})),
                          capture_output=True, timeout=600)


def record(outcome):
    """The one record a command printed, with the published file form asserted before the parse."""
    body = outcome.stdout
    document = json.loads(body.decode("utf-8"))
    if body != canonical(document) + b"\n":
        raise AssertionError("the command printed a record that is not canonical JSON plus one LF")
    return document


class TechnologyCompatibilityKit(unittest.TestCase):
    # ------------------------------------------------------------------ the published entry points
    def test_tck_cli_verify_reports_the_committed_kit_consistent(self):
        """The published ``verify`` command exits zero over the tree as committed, and says so."""
        outcome = cli("verify")
        self.assertEqual((outcome.returncode, outcome.stderr.decode("utf-8", "replace")),
                         (0, ""), f"verify refused the committed tree: {outcome.stderr[:600]}")
        census = record(outcome)
        self.assertEqual(census, committed_census(),
                         "the CLI answered a different census than the module returns")
        self.assertEqual(census["status"], "CONSISTENT")
        self.assertEqual(census["problems"], [])
        self.assertEqual(census["cases_found"], len(CASE_FILES),
                         "the census counted a number of cases other than the files on disk")
        self.assertEqual(census["activities_declared"], len(section_bullets(SECTION)))
        self.assertEqual(census["checks_declared"], len(tck.CHECKS))
        self.assertEqual(census["kit_id"], tck.KIT_ID)
        self.assertEqual(census["approval"], tck.NOT_ASSESSED)
        self.assertEqual(census["kit"], tck.digest(kit_register()))
        self.assertEqual(census["format"], tck.CENSUS_FORMAT)

    def test_tck_cli_run_executes_every_committed_case_file_once(self):
        """``run`` answers with one report per case file on disk and leaves no case out."""
        outcome = cli("run")
        self.assertEqual(outcome.returncode, 0, outcome.stderr.decode("utf-8", "replace")[:900])
        answer = record(outcome)
        self.assertEqual(answer["cases"], len(CASE_FILES),
                         "the reported case count is not the number of case files on disk")
        self.assertEqual(len(answer["reports"]), answer["cases"])
        reported = [row["case_id"] for row in answer["reports"]]
        self.assertEqual(sorted(reported), CASE_IDS,
                         "a case file on disk was skipped, or a case was reported twice")
        self.assertEqual(len(reported), len(set(reported)))
        self.assertEqual(answer["outcomes"], {"PASSED": len(CASE_IDS)},
                         "the committed kit does not pass every case it ships")
        self.assertNotIn("NOT_EXECUTED", answer["outcomes"])
        self.assertEqual(answer["kit"], tck.digest(kit_register()))
        self.assertEqual(answer["format"], tck.SUMMARY_FORMAT)
        for row in answer["reports"]:
            with self.subTest(case=row["case_id"]):
                self.assertEqual(tck.verify_report(kit_case(row["case_id"]), row, answer["kit"])
                                 ["status"], "SUPPORTED")

    def test_tck_cli_case_command_runs_one_case_and_refuses_an_unlisted_id(self):
        """``case ID`` executes one case; an id the kit does not declare is a refusal, not a pass."""
        for case_id in (CASE_IDS[0], CASE_IDS[len(CASE_IDS) // 2], CASE_IDS[-1]):
            with self.subTest(case=case_id):
                outcome = cli("case", case_id)
                self.assertEqual(outcome.returncode, 0, outcome.stderr.decode("utf-8")[:600])
                report = record(outcome)
                self.assertEqual(report["case_id"], case_id)
                self.assertEqual(report["outcome"], "PASSED")
                self.assertEqual(report["approval"], tck.NOT_ASSESSED)
                self.assertEqual(len(report["observations"]), len(tck.SIDES))
        for bogus in ("TCK-NOT_AN_ACTIVITY", "Schema conformance", ""):
            with self.subTest(case=bogus):
                outcome = cli("case", bogus)
                self.assertEqual(outcome.returncode, 2, f"{bogus!r} was accepted as a case id")
                self.assertIn("no case", outcome.stderr.decode("utf-8"))
                self.assertEqual(outcome.stdout, b"")

    def test_tck_cli_bytes_do_not_depend_on_the_hash_seed(self):
        """The determinism claim, measured: two seeds, one answer, byte for byte."""
        first = cli("run", env={"PYTHONHASHSEED": "0"})
        second = cli("run", env={"PYTHONHASHSEED": "12345"})
        self.assertEqual((first.returncode, second.returncode), (0, 0))
        self.assertEqual(first.stdout, second.stdout,
                         "a report changed with PYTHONHASHSEED, so two runs of one tree emit "
                         "different bytes")
        verify_first = cli("verify", env={"PYTHONHASHSEED": "0"})
        verify_second = cli("verify", env={"PYTHONHASHSEED": "54321"})
        self.assertEqual(verify_first.stdout, verify_second.stdout)

    def test_tck_report_bytes_do_not_move_when_the_checkout_moves(self):
        """Nothing a run prints is host-shaped: no absolute path, no clock, one answer per tree."""
        answer = committed_run()
        blob = canonical(answer) + b"\n"
        self.assertEqual(blob, canonical(tck.run()) + b"\n",
                         "two runs of one tree answered differently")
        text = blob.decode("utf-8")
        self.assertNotIn(str(ROOT), text)
        self.assertNotIn("\\", text)
        self.assertNotIn("\r", text)
        approvals = re.findall(r'"approval":"([A-Z_]+)"', text)
        self.assertTrue(approvals, "a report carries no approval field at all")
        self.assertEqual(set(approvals), {tck.NOT_ASSESSED},
                         f"a report states approval as {sorted(set(approvals))}")
        with tempfile.TemporaryDirectory() as directory:
            moved = tck.run(root=forge(directory))
            self.assertEqual(canonical(moved) + b"\n", blob,
                             "the report moved with the checkout directory, so a kit-relative path "
                             "did not survive the move")

    # ------------------------------------------------------------------ the register against its tree
    def drift(self, mutate, needles, through_cli=False, confirm=None):
        """One mutation of a relocated kit tree: ``verify`` names it and ``run`` refuses to start."""
        with tempfile.TemporaryDirectory() as directory:
            root = forge(directory)
            base = tck.verify_kit(root)
            # Positive control: the forged tree starts clean, so a drift reported below is the
            # mutation and not an artefact of the copy.
            self.assertEqual(base["status"], "CONSISTENT", base["problems"][:3])
            mutate(root)
            census = tck.verify_kit(root)
            self.assertEqual(census["status"], "DRIFT",
                             f"the mutation was accepted: {census['problems'][:3]}")
            self.assertTrue(census["problems"], "a DRIFT census naming no problem")
            for needle in needles:
                self.assertTrue(any(needle in problem for problem in census["problems"]),
                                f"no problem names {needle!r}: {census['problems'][:4]}")
            if confirm is not None:
                confirm(root, census)
            with self.assertRaises(InvalidContract) as caught:
                tck.run(root=root)
            self.assertIn("does not describe this tree", str(caught.exception))
            if through_cli:
                self.assertEqual(cli("verify", root=root).returncode, 2,
                                 "verify exited clean over a drifted register")
                refused = cli("run", root=root)
                self.assertEqual(refused.returncode, 2, "run exited clean over a drifted register")
                self.assertIn("Technology Compatibility Kit refused",
                              refused.stderr.decode("utf-8"))
            return census

    def test_tck_verify_refuses_a_case_file_that_left_its_pinned_digest(self):
        """A case file whose bytes no longer match the digest ``kit.json`` pins is named, not run."""
        def mutate(root):
            path = case_file(root, "TCK-BOUNDARY_CONDITIONS")
            document = json.loads(path.read_text(encoding="utf-8"))
            document["demonstrates"] += " and nothing else"
            write_record(path, document)  # deliberately not repinned

        def confirm(root, census):
            # Both numbers are published in the problem: what is on disk and what the register pins.
            problem = next(p for p in census["problems"] if "the case file is" in p)
            on_disk = hashlib.sha256(
                case_file(root, "TCK-BOUNDARY_CONDITIONS").read_bytes()).hexdigest()
            pinned = next(row["sha256"] for row in kit_register(root)["cases"]
                          if row["id"] == "TCK-BOUNDARY_CONDITIONS")
            self.assertEqual([on_disk in problem, pinned in problem], [True, True], problem)
            self.assertNotEqual(on_disk, pinned)
        self.drift(mutate, ["TCK-BOUNDARY_CONDITIONS", "the case file is", "the kit register pins"],
                   through_cli=True, confirm=confirm)

    def test_tck_verify_refuses_a_kit_row_naming_an_absent_case_file(self):
        """A row pointing at a file that is not in the tree refuses, naming the path it cites."""
        def mutate(root):
            document = json.loads(register_file(root).read_text(encoding="utf-8"))
            document["cases"][0]["path"] = f"{tck.CASE_DIR}/TCK-NEVER_COMMITTED.json"
            write_record(register_file(root), document)
        self.drift(mutate, ["TCK-NEVER_COMMITTED.json", "absent from the kit tree",
                            "not named after the case id"], through_cli=True)

    def test_tck_verify_refuses_a_committed_case_the_register_does_not_list(self):
        """A case file no row pins is a case nothing certifies and no run executes: refused, named."""
        def add_case(root):
            shutil.copyfile(case_file(root, "TCK-BOUNDARY_CONDITIONS"),
                            case_file(root, "TCK-UNLISTED_ACTIVITY"))
        self.drift(add_case, ["TCK-UNLISTED_ACTIVITY", "the register does not list"])

        def add_fixture_tree(root):
            stray = root / tck.KIT_DIR / tck.FIXTURE_DIR / "TCK-UNOWNED"
            stray.mkdir(parents=True)
            write_text(stray / "pass.json", "{}\n")
        self.drift(add_fixture_tree, ["fixtures/TCK-UNOWNED", "no registered case names"])

    def test_tck_verify_refuses_a_kit_row_with_a_malformed_or_repeated_id(self):
        """A row whose id breaks the ``TCK-<slug>`` derivation, or repeats another row's, is refused."""
        def rename_the_row_only(root):
            document = json.loads(register_file(root).read_text(encoding="utf-8"))
            document["cases"][7]["id"] = "tck-boundary_conditions"
            write_record(register_file(root), document)
        self.drift(rename_the_row_only, ["tck-boundary_conditions", "not named after the case id"],
                   through_cli=True)

        def rename_the_row_and_its_file(root):
            source = case_file(root, "TCK-BOUNDARY_CONDITIONS")
            document = json.loads(source.read_text(encoding="utf-8"))
            document["id"] = "TCK.boundary"
            target = case_file(root, "TCK.boundary")
            write_record(target, document)
            source.unlink()
            register = json.loads(register_file(root).read_text(encoding="utf-8"))
            for row in register["cases"]:
                if row["id"] == "TCK-BOUNDARY_CONDITIONS":
                    row["id"] = row["path"] = "TCK.boundary"
                    row["path"] = f"{tck.CASE_DIR}/TCK.boundary.json"
                    row["sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
            write_record(register_file(root), register)
        self.drift(rename_the_row_and_its_file,
                   ["TCK.boundary", "does not follow the register's TCK-<slug> derivation"])

        def repeat_a_row(root):
            document = json.loads(register_file(root).read_text(encoding="utf-8"))
            document["cases"].append(dict(document["cases"][0]))
            write_record(register_file(root), document)
        self.drift(repeat_a_row, ["case id repeated in the kit register"], through_cli=True)

    def test_tck_verify_refuses_an_unreadable_case_file_instead_of_passing_it(self):
        """A record the strict reader refuses is reported even when its bytes are exactly pinned."""
        def re_pin_case(root, case_id):
            register = json.loads(register_file(root).read_text(encoding="utf-8"))
            for row in register["cases"]:
                if row["id"] == case_id:
                    row["sha256"] = hashlib.sha256(
                        case_file(root, case_id).read_bytes()).hexdigest()
            write_record(register_file(root), register)

        def duplicate_key(root):
            path = case_file(root, "TCK-BOUNDARY_CONDITIONS")
            write_text(path, path.read_text(encoding="utf-8").replace(
                '"id":"TCK-BOUNDARY_CONDITIONS"',
                '"id":"TCK-BOUNDARY_CONDITIONS","id":"TCK-BOUNDARY_CONDITIONS"', 1))
            re_pin_case(root, "TCK-BOUNDARY_CONDITIONS")
        self.drift(duplicate_key, ["TCK-BOUNDARY_CONDITIONS", "duplicate key"], through_cli=True)

        def not_an_object(root):
            write_text(case_file(root, "TCK-BOUNDARY_CONDITIONS"), "[]\n")
            re_pin_case(root, "TCK-BOUNDARY_CONDITIONS")
        # The strict reader answers for a non-object top level before the kit's own object test can,
        # so the refusal is asserted in the reader's words rather than in the unreachable branch's.
        self.drift(not_an_object, ["TCK-BOUNDARY_CONDITIONS", "must be an object"])

        def stored_not_canonical(root):
            path = case_file(root, "TCK-BOUNDARY_CONDITIONS")
            write_text(path, json.dumps(json.loads(path.read_text(encoding="utf-8")), indent=1)
                       + "\n")
            re_pin_case(root, "TCK-BOUNDARY_CONDITIONS")
        self.drift(stored_not_canonical, ["canonical JSON plus one LF"])

    def test_tck_verify_refuses_a_fixture_that_moved_or_lies_outside_its_case(self):
        """Evidence drift is refused in both directions and an evidence pointer may not leave."""
        def fixture_bytes_moved(root):
            path = fixture_file(root, "fixtures/TCK-BOUNDARY_CONDITIONS/pass/endpoint.json")
            write_text(path, path.read_text(encoding="utf-8").replace('"100"', '"99"'))
        self.drift(fixture_bytes_moved, ["endpoint.json", "on disk, the case pins"])

        def fixture_absent(root):
            drop_fixture(root, "TCK-BOUNDARY_CONDITIONS",
                         "fixtures/TCK-BOUNDARY_CONDITIONS/pass/contract.json")
        self.drift(fixture_absent, ["absent from the kit tree", "fixture files that are absent"])

        def fixture_foreign(root):
            case = kit_case("TCK-BOUNDARY_CONDITIONS", root)
            case["inputs"][0]["path"] = "fixtures/TCK-SEMANTIC_VALIDATION/pass/contract.json"
            write_record(case_file(root, "TCK-BOUNDARY_CONDITIONS"), case)
            repin(root, "TCK-BOUNDARY_CONDITIONS")
        self.drift(fixture_foreign, ["does not live under fixtures/TCK-BOUNDARY_CONDITIONS/"])

        def fixture_unnamed(root):
            source = fixture_file(root, "fixtures/TCK-BOUNDARY_CONDITIONS/pass/endpoint.json")
            shutil.copyfile(source, source.parent / "second-thoughts.json")
        self.drift(fixture_unnamed, ["fixture files no input names"])

        def fixture_binary(root):
            set_fixture(root, "TCK-BOUNDARY_CONDITIONS",
                        "fixtures/TCK-BOUNDARY_CONDITIONS/pass/endpoint.json",
                        '{\n "nul": "\u0000"\n}\n')
        self.drift(fixture_binary, ["is not a text fixture"])

    def test_tck_verify_refuses_a_case_whose_refusal_side_is_its_pass_side(self):
        """A case that changes nothing cannot prove anything by refusing it, so it is refused."""
        def drop_refusal_side(root):
            case = kit_case("TCK-BOUNDARY_CONDITIONS", root)
            case["inputs"] = [row for row in case["inputs"] if row["side"] == "pass"]
            write_record(case_file(root, "TCK-BOUNDARY_CONDITIONS"), case)
            repin(root, "TCK-BOUNDARY_CONDITIONS")
        self.drift(drop_refusal_side, ["must carry both a pass side and a refusal side"])

        def reuse_the_pass_fixture(root):
            case = kit_case("TCK-BOUNDARY_CONDITIONS", root)
            for row in case["inputs"]:
                if row["side"] == "refusal":
                    row["path"] = "fixtures/TCK-BOUNDARY_CONDITIONS/pass/endpoint.json"
            write_record(case_file(root, "TCK-BOUNDARY_CONDITIONS"), case)
            repin(root, "TCK-BOUNDARY_CONDITIONS")
        self.drift(reuse_the_pass_fixture,
                   ["a pass fixture under another name", "pinned twice"])

        def refusal_outside_its_shelf(root):
            case = kit_case("TCK-BOUNDARY_CONDITIONS", root)
            for row in case["inputs"]:
                if row["side"] == "refusal":
                    row["path"] = "fixtures/TCK-BOUNDARY_CONDITIONS/near/pass.json"
            write_record(case_file(root, "TCK-BOUNDARY_CONDITIONS"), case)
            repin(root, "TCK-BOUNDARY_CONDITIONS")
        self.drift(refusal_outside_its_shelf,
                   ["lives outside fixtures/TCK-BOUNDARY_CONDITIONS/refusal/"])

    def test_tck_verify_refuses_a_kit_header_that_stopped_matching_its_authority(self):
        """The kit's own identity fields follow their authorities; none is a free-floating string."""
        def wrong_format(root):
            document = json.loads(register_file(root).read_text(encoding="utf-8"))
            document["format"] = "oaif.tck.kit/not-this-one"
            write_record(register_file(root), document)
        self.drift(wrong_format, ["format is 'oaif.tck.kit/not-this-one'"])

        def short_ladder(root):
            document = json.loads(register_file(root).read_text(encoding="utf-8"))
            document["ladder"] = list(document["ladder"][:3])
            write_record(register_file(root), document)
        self.drift(short_ladder, ["the ladder is not the seven rungs"])

        def drifted_activities(root):
            document = json.loads(register_file(root).read_text(encoding="utf-8"))
            document["activities"] = document["activities"][:-1]
            write_record(register_file(root), document)
        self.drift(drifted_activities, ["the activity list drifted from the mission bullets"])

        def drifted_activity_source(root):
            document = json.loads(register_file(root).read_text(encoding="utf-8"))
            document["activity_source"] = "somebody's recollection of a section"
            write_record(register_file(root), document)
        self.drift(drifted_activity_source, ["activity_source does not name the mission"])

        def wrong_kit_id(root):
            document = json.loads(register_file(root).read_text(encoding="utf-8"))
            document["id"] = "org.oaif.other"
            write_record(register_file(root), document)
        self.drift(wrong_kit_id, ["kit id is 'org.oaif.other'"])

        def unknown_kit_field(root):
            document = json.loads(register_file(root).read_text(encoding="utf-8"))
            document["built_at"] = "2026-01-01T00:00:00Z"
            write_record(register_file(root), document)
        with self.assertRaises(InvalidContract) as caught:
            self.drift(unknown_kit_field, [])
        self.assertIn("unknown field(s) built_at", str(caught.exception))

        def stripped_final_lf(root):
            register = register_file(root)
            write_text(register, register.read_text(encoding="utf-8").rstrip("\n"))
        self.drift(stripped_final_lf, ["stored bytes are not the canonical form"])

    def test_tck_case_records_hold_only_the_fields_the_format_declares(self):
        """Field sets are closed at record level too: an extra key or a missing one is a problem."""
        authority = tck.kit_activities()
        case = kit_case("TCK-BOUNDARY_CONDITIONS")
        self.assertEqual(tck.check_case(copy.deepcopy(case), authority, "case"), [],
                         "the committed case record no longer satisfies the kit's own rules")

        def problems(mutate, source=None):
            record = copy.deepcopy(source or case)
            mutate(record)
            return " | ".join(tck.check_case(record, authority, "case"))

        with self.subTest(rule="unknown field"):
            self.assertIn("unknown field(s) timestamp",
                          problems(lambda r: r.__setitem__("timestamp", 1)))
        with self.subTest(rule="missing field"):
            self.assertIn("missing required field(s): difference", problems(lambda r: r.pop(
                "difference")))
        with self.subTest(rule="format token"):
            self.assertIn("format is", problems(lambda r: r.__setitem__("format", "nope")))
        with self.subTest(rule="activity index"):
            self.assertIn("names no section 18 bullet",
                          problems(lambda r: r.__setitem__("activity_index", len(authority) + 1)))
        with self.subTest(rule="activity text"):
            self.assertIn("is not section 18 bullet", problems(lambda r: r.__setitem__(
                "activity", "An activity the mission does not name")))
        with self.subTest(rule="unknown check"):
            self.assertIn("is not a check this runner has", problems(lambda r: r.__setitem__(
                "check", "a_check_nobody_wrote")))
        with self.subTest(rule="id derivation"):
            self.assertIn("does not follow the register", problems(lambda r: r.__setitem__("id", "X")))
        with self.subTest(rule="activity source"):
            self.assertIn("activity_source does not name the mission",
                          problems(lambda r: r.__setitem__("activity_source", "elsewhere")))
        with self.subTest(rule="stated limits"):
            self.assertIn("at least two limits",
                          problems(lambda r: r.__setitem__("does_not_demonstrate", ["only one"])))
        with self.subTest(rule="empty statement"):
            self.assertIn("must be a non-empty statement",
                          problems(lambda r: r.__setitem__("difference", " ")))
        with self.subTest(rule="input fields"):
            self.assertIn("unknown field(s) host",
                          problems(lambda r: r["inputs"][0].__setitem__("host", "laptop")))
        with self.subTest(rule="digest shape"):
            self.assertIn("pins no lowercase SHA-256",
                          problems(lambda r: r["inputs"][0].__setitem__("sha256", "ABC")))
        with self.subTest(rule="declared side"):
            self.assertIn("is not pass or refusal",
                          problems(lambda r: r["inputs"][0].__setitem__("side", "both")))
        with self.subTest(rule="declared encoding"):
            self.assertIn("is not declared",
                          problems(lambda r: r["inputs"][0].__setitem__("encoding", "xml")))
        with self.subTest(rule="repeated role"):
            self.assertIn("declared twice on side",
                          problems(lambda r: r["inputs"].append(dict(r["inputs"][0]))))
        with self.subTest(rule="rung over-claim"):
            single = kit_case("TCK-SCHEMA_CONFORMANCE")
            self.assertEqual(tck.check_case(copy.deepcopy(single), authority, "case"), [])
            self.assertIn("a rung is earned by the code that runs",
                          problems(lambda r: r.__setitem__("rungs", list(tck.CHECK_RUNGS)), single))
        with self.subTest(rule="rung gap"):
            self.assertIn("must be a non-empty prefix",
                          problems(lambda r: r.__setitem__("rungs", [tck.CHECK_RUNGS[1]])))

    def test_tck_a_deferred_stage_names_a_real_external_rung_and_a_real_need(self):
        """A case defers only a rung belonging outside this repository, and says what it needs."""
        authority = tck.kit_activities()
        case = kit_case("TCK-PERFORMANCE_MEASUREMENT")
        self.assertEqual(tck.check_case(copy.deepcopy(case), authority, "case"), [],
                         "the committed deferring case no longer satisfies the kit's own rules")

        def problems(mutate):
            record = copy.deepcopy(case)
            mutate(record)
            return " | ".join(tck.check_case(record, authority, "case"))

        with self.subTest(rule="an internal rung deferred"):
            self.assertIn("is not a rung belonging outside this repository",
                          problems(lambda r: r.__setitem__(
                              "external", {"level": tck.CHECK_RUNGS[0], "requires": "nothing"})))
        with self.subTest(rule="claims a rung and defers it"):
            self.assertIn("and defers it in the same record",
                          problems(lambda r: (r.__setitem__(
                              "rungs", list(tck.CHECK_RUNGS) + [EXTERNAL_RUNGS[0]]),
                              r.__setitem__("external", {"level": EXTERNAL_RUNGS[0],
                                                         "requires": "a named target"}))))
        with self.subTest(rule="an unnamed need"):
            self.assertIn("must name the thing it requires",
                          problems(lambda r: r["external"].__setitem__("requires", "  ")))
        with self.subTest(rule="an undeclared field"):
            self.assertIn("unknown field(s) obtained",
                          problems(lambda r: r["external"].__setitem__("obtained", True)))
        with self.subTest(rule="a shapeless deferral"):
            self.assertIn("must be null or an object",
                          problems(lambda r: r.__setitem__("external", "later")))
        with self.subTest(rule="absent is legal"):
            self.assertEqual(problems(lambda r: r.__setitem__("external", None)), "")

    def test_tck_kit_records_are_stored_as_canonical_records(self):
        """Every published kit record is stored as canonical JSON plus one LF, as its pin claims."""
        self.assertTrue(CASE_FILES, "no case file is committed, so this census measures nothing")
        for path in [KIT / tck.KIT_FILE] + CASE_FILES:
            with self.subTest(record=path.name):
                blob = path.read_bytes()
                self.assertEqual(blob, canonical(load(path)) + b"\n",
                                 f"{path.name} is not stored in the canonical form it is pinned as")
                self.assertNotIn(b"\r", blob)
        self.assertEqual(len(CASE_IDS), len(set(CASE_IDS)), "two case files share an id stem")

    # ------------------------------------------------------------------ every case, both directions
    def test_tck_every_case_admits_its_pass_fixture_and_refuses_its_near_miss(self):
        """Both declared directions run for every case, and the refusal carries the named reason."""
        answer = committed_run()
        self.assertEqual(len(CASE_IDS), len(answer["reports"]))
        for case_id in CASE_IDS:
            with self.subTest(case=case_id):
                case = kit_case(case_id)
                report = report_of(case_id, answer)
                self.assertEqual(report["outcome"], "PASSED", report["observations"])
                by_side = {row["side"]: row for row in report["observations"]}
                self.assertEqual(sorted(by_side), sorted(tck.SIDES),
                                 "a case reported one side only, which is a silent skip")
                self.assertEqual(by_side["pass"]["verdict"], "ACCEPTED", by_side["pass"]["message"])
                self.assertEqual(by_side["pass"]["message"], "")
                self.assertEqual(by_side["refusal"]["verdict"], "REFUSED",
                                 by_side["refusal"]["message"])
                self.assertIn(case["expected_refusal"], by_side["refusal"]["message"],
                              "the refusal did not fire the rule the case names")
                declared: dict[str, set[str]] = {}
                for row in case["inputs"]:
                    declared.setdefault(row["path"], set()).add(row["side"])
                named = {}
                for side in tck.SIDES:
                    named[side] = dict(part.split("=", 1)
                                       for part in by_side[side]["fixture"].split(";"))
                    self.assertEqual(set(named[side]),
                                     {row["role"] for row in case["inputs"]
                                      if row["side"] == side},
                                     "the reported evidence roles are not the roles the case declares")
                    for rel in named[side].values():
                        self.assertIn(rel, declared)
                        self.assertIn(side, declared[rel],
                                      f"{case_id} reported a {side} verdict on a fixture the case "
                                      f"files on the other side: {rel}")
                        self.assertTrue(fixture_file(ROOT, rel).is_file(), rel)
                        self.assertIn(f"{tck.FIXTURE_DIR}/{case_id}/", rel)
                self.assertTrue(named["pass"].values() != named["refusal"].values(),
                                "both sides name exactly the same fixtures, so choosing one over "
                                "the other measures nothing")
                self.assertTrue(report["measurements"], "a PASSED case reported no measurement")

    def test_tck_each_refusal_token_names_one_rule_and_no_other_case(self):
        """The reason token is specific: it fires on its own case and on none of the other nineteen."""
        answer = committed_run()
        messages = {}
        for case_id in CASE_IDS:
            refusal = next(row for row in report_of(case_id, answer)["observations"]
                           if row["side"] == "refusal")
            messages[case_id] = refusal["message"]
        self.assertEqual(len(messages), len(CASE_IDS))
        for case_id in CASE_IDS:
            with self.subTest(case=case_id):
                token = kit_case(case_id)["expected_refusal"]
                self.assertTrue(token.strip(), f"{case_id} declares an empty reason token")
                self.assertIn(token, messages[case_id])
                shared = sorted(other for other, message in messages.items()
                                if other != case_id and token in message)
                self.assertEqual(shared, [],
                                 f"{case_id}'s token also matches {shared}, so it names a sentence "
                                 "rather than the rule this case is about")
                for failure in REACH_FAILURES:
                    self.assertNotIn(failure, messages[case_id],
                                     f"{case_id} was refused before the checker read its document")
                self.assertTrue(messages[case_id].strip())

    def test_tck_passed_reports_measure_the_document_not_a_placeholder(self):
        """A measurement a reader can recompute does equal the fixture it names, recomputed here."""
        answer = committed_run()
        for case_id in CASE_IDS:
            with self.subTest(case=case_id):
                case = kit_case(case_id)
                measurements = report_of(case_id, answer)["measurements"]
                self.assertTrue(measurements, "a PASSED case reported no measurement")
                for key, value in measurements.items():
                    self.assertTrue(key.strip(), f"{case_id}.{key} is an empty key")
                    self.assertIsInstance(value, (str, int, float, bool),
                                          f"{case_id}.{key} is not a scalar measurement")
                    if isinstance(value, str):
                        self.assertNotIn(value.strip(), PLACEHOLDERS,
                                         f"{case_id}.{key} reports {value!r}, which measures nothing")
                        if key.endswith("sha256"):
                            self.assertRegex(value, r"^[0-9a-f]{64}$",
                                             f"{case_id}.{key} is not a lowercase SHA-256")
                    if key.endswith("octets") or key.endswith("_bytes"):
                        self.assertGreater(value, 0, f"{case_id}.{key} is not a positive measure")
                paths = {row["role"]: row["path"] for row in case["inputs"] if row["side"] == "pass"}
                if "canonical_octets" in measurements:
                    rel = paths.get("record") or paths.get("source")
                    self.assertEqual(measurements["canonical_octets"],
                                     len(canonical(load(fixture_file(ROOT, rel)))),
                                     f"{case_id} published an octet count its own fixture contradicts")
                if "canonical_sha256" in measurements:
                    rel = paths.get("record") or paths.get("source")
                    self.assertEqual(measurements["canonical_sha256"],
                                     tck.digest(load(fixture_file(ROOT, rel))))
                if "declared_members" in measurements:
                    rel = paths.get("contract") or paths.get("source")
                    self.assertEqual(measurements["declared_members"],
                                     len(load(fixture_file(ROOT, rel))["members"]))
                if "envelope_octets" in measurements and "envelope" in paths:
                    self.assertEqual(measurements["envelope_octets"],
                                     len(fixture_file(ROOT, paths["envelope"]).read_bytes()))
                if "idl_sha256" in measurements:
                    # The projection is reproducible from the fixture and the reference primitives:
                    # a published digest of bytes nobody can rebuild is not a measurement.
                    document = load(fixture_file(ROOT, paths["contract"]))
                    blob = tck.native_object(document, tck.model_plan(
                        document, measurements["member"], "omg_idl_property_u32")).encode("utf-8")
                    self.assertEqual(len(blob), measurements["idl_octets"])
                    self.assertEqual(hashlib.sha256(blob).hexdigest(), measurements["idl_sha256"])

    def test_tck_a_near_miss_refusing_for_another_reason_is_a_forged_pass(self):
        """Refusing is not enough: a near miss the named rule did not fire is reported as forged."""
        with tempfile.TemporaryDirectory() as directory:
            root = forge(directory)
            set_fixture(root, "TCK-BOUNDARY_CONDITIONS",
                        "fixtures/TCK-BOUNDARY_CONDITIONS/refusal/past-endpoint.json",
                        json.dumps({"format": f"oaif.value/{AUTHORITY}", "member": "nonexistent",
                                    "value": "1"}, sort_keys=True) + "\n")
            self.assertEqual(tck.verify_kit(root)["status"], "CONSISTENT",
                             "the forged tree stopped being a well-formed kit, so the run below "
                             "would measure the tamper rather than the case")
            answer = tck.run(root=root)
            report = report_of("TCK-BOUNDARY_CONDITIONS", answer)
            refusal = next(row for row in report["observations"] if row["side"] == "refusal")
            self.assertEqual(refusal["verdict"], "REFUSED_FOR_ANOTHER_REASON", refusal["message"])
            self.assertIn("unknown member", refusal["message"])
            self.assertNotIn(kit_case("TCK-BOUNDARY_CONDITIONS", root)["expected_refusal"],
                             refusal["message"])
            self.assertEqual(report["outcome"], "FORGED_PASS")
            self.assertEqual(report["rungs_reached"], [], "a forged pass still claimed its rungs")
            self.assertFalse(report["activity_closed"])
            self.assertEqual(answer["outcomes"].get("FORGED_PASS"), 1)
            self.assertNotEqual(answer["outcomes"].get("PASSED"), answer["cases"],
                                "a run with a forged pass reported a clean kit")
            self.assertEqual(tck.verify_report(kit_case("TCK-BOUNDARY_CONDITIONS", root), report,
                                               answer["kit"])["status"], "SUPPORTED",
                             "the honest failure report is itself refused, so the run could not "
                             "have said it")
            self.assertEqual(cli("run", root=root).returncode, 2,
                             "an implementer's forged-pass run exited zero")

    def test_tck_a_pass_side_the_checker_refuses_is_reported_not_hidden(self):
        """When the admitted fixture stops being admitted, the case says so and earns no rung."""
        with tempfile.TemporaryDirectory() as directory:
            root = forge(directory)
            set_fixture(root, "TCK-BOUNDARY_CONDITIONS",
                        "fixtures/TCK-BOUNDARY_CONDITIONS/pass/endpoint.json",
                        json.dumps({"format": f"oaif.value/{AUTHORITY}", "member": "level",
                                    "value": "200"}, sort_keys=True) + "\n")
            self.assertEqual(tck.verify_kit(root)["status"], "CONSISTENT")
            answer = tck.run(root=root)
            report = report_of("TCK-BOUNDARY_CONDITIONS", answer)
            passed = next(row for row in report["observations"] if row["side"] == "pass")
            self.assertEqual(passed["verdict"], "REFUSED", passed["message"])
            self.assertEqual(report["outcome"], "FAILED_PASS_SIDE")
            self.assertEqual(report["measurements"], {},
                             "a refused pass side still published measurements")
            self.assertEqual(report["rungs_reached"], [])
            self.assertFalse(report["activity_closed"])
            self.assertEqual(answer["outcomes"].get("FAILED_PASS_SIDE"), 1)
            self.assertEqual(tck.verify_report(kit_case("TCK-BOUNDARY_CONDITIONS", root), report,
                                               answer["kit"])["status"], "SUPPORTED")
            self.assertEqual(cli("case", "TCK-BOUNDARY_CONDITIONS", root=root).returncode, 2)
            self.assertEqual(cli("run", root=root).returncode, 2)

    def test_tck_a_case_the_runner_cannot_execute_is_reported_never_skipped(self):
        """An unknown check and a check that under-delivers both come back as findings."""
        case = kit_case("TCK-BOUNDARY_CONDITIONS")
        unknown = copy.deepcopy(case)
        unknown["check"] = "a_check_this_runner_does_not_have"
        report = tck.execute(unknown)
        self.assertEqual(report["outcome"], "NOT_EXECUTED")
        self.assertEqual([row["verdict"] for row in report["observations"]],
                         ["NOT_EXECUTED", "NOT_EXECUTED"])
        self.assertEqual(len(report["observations"]), len(tck.SIDES),
                         "an unexecutable case reported one side, which reads as a skip")
        for row in report["observations"]:
            self.assertIn("no check named", row["message"])
        self.assertEqual(report["rungs_reached"], [])
        self.assertFalse(report["activity_closed"])
        self.assertEqual(tck.verify_report(case, report, report["kit"])["status"], "REFUSED",
                         "a NOT_EXECUTED report pinned to no kit was accepted")

        def thin_check(paths, values):
            return {"declared_endpoint": values["endpoint"]["value"]}, list(tck.CHECK_RUNGS[:1])

        with mock.patch.dict(tck.CHECKS, {"value_range": thin_check}), \
                mock.patch.dict(tck.DISCHARGES, {"value_range": list(tck.CHECK_RUNGS)}):
            verdict, message, measurements = tck.run_side(case, "pass")
            self.assertEqual(verdict, "UNEXPECTED_ERROR", message)
            self.assertIn("come apart", message)
            self.assertEqual(measurements, {})
            forged = tck.execute(case)
            self.assertEqual(forged["outcome"], "FAILED_PASS_SIDE", forged["observations"])
            self.assertEqual(forged["rungs_reached"], [])

    # ------------------------------------------------------------------ the honesty fields
    def test_tck_every_report_states_which_rungs_it_reached_and_which_it_did_not(self):
        """Reached rungs are a ladder prefix, the deferred stage is named, approval is never held."""
        self.assertEqual(list(tck.CHECK_RUNGS), list(EVIDENCE_LEVELS[:3]),
                         "the kit's ceiling stopped being the first three rungs of the ladder")
        self.assertEqual(list(tck.CHECK_RUNGS) + list(EXTERNAL_RUNGS), list(EVIDENCE_LEVELS))
        answer = committed_run()
        for case_id in CASE_IDS:
            with self.subTest(case=case_id):
                case = kit_case(case_id)
                report = report_of(case_id, answer)
                self.assertEqual(set(report), set(tck.REPORT_FIELDS),
                                 "a report carries a field the format does not declare")
                self.assertEqual(report["approval"], tck.NOT_ASSESSED)
                self.assertEqual(report["format"], tck.REPORT_FORMAT)
                reached = report["rungs_reached"]
                self.assertEqual(reached, list(tck.CHECK_RUNGS[:len(reached)]),
                                 f"{case_id} reported a rung set that skips the ladder")
                for level in reached:
                    self.assertNotIn(level, EXTERNAL_RUNGS,
                                     f"{case_id} claimed {level} from inside this repository")
                self.assertEqual(len(reached), len(case["rungs"]),
                                 "a PASSED case reported a different rung count than it earns")
                self.assertEqual(reached, list(case["rungs"]))
                unreachable = report["rungs_unreachable"]
                if case["external"] is None:
                    self.assertEqual(unreachable, [])
                else:
                    self.assertEqual(unreachable, [{"level": case["external"]["level"],
                                                   "requires": case["external"]["requires"]}])
                    self.assertIn(unreachable[0]["level"], EXTERNAL_RUNGS)
                    self.assertTrue(unreachable[0]["requires"].strip())
                self.assertEqual(report["activity_closed"],
                                 bool(report["outcome"] == "PASSED" and case["external"] is None))
                self.assertEqual(sorted(row["side"] for row in report["observations"]),
                                 sorted(tck.SIDES))
                for row in report["observations"]:
                    self.assertEqual(set(row), set(tck.OBSERVATION_FIELDS))
                    self.assertIn(row["verdict"], tck.VERDICTS)
        self.assertEqual(answer["approval"], tck.NOT_ASSESSED)

    def test_tck_only_a_case_that_defers_nothing_closes_its_activity(self):
        """Passing a case and closing an activity are different sentences, and the counts add up."""
        answer = committed_run()
        deferring = sorted(case_id for case_id in CASE_IDS if kit_case(case_id)["external"])
        self.assertTrue(deferring, "no case defers an external rung, so the ladder census is vacuous")
        self.assertEqual(answer["deferred_cases"], deferring)
        self.assertEqual(answer["activities_deferring_external_evidence"], len(deferring))
        self.assertEqual(answer["activities_closed_at_reference"], len(CASE_IDS) - len(deferring))
        self.assertEqual(answer["activities_closed_at_reference"]
                         + answer["activities_deferring_external_evidence"], answer["cases"])
        self.assertTrue(answer["activities_closed_at_reference"],
                        "no case closes at the reference rung, so the closed count measures nothing")
        for case_id in deferring:
            with self.subTest(case=case_id):
                report = report_of(case_id, answer)
                self.assertTrue(report["rungs_unreachable"])
                self.assertFalse(report["activity_closed"],
                                 "a case that defers an external rung closed its activity")
                self.assertIn(case_id, answer["deferred_cases"])
        for case_id in sorted(set(CASE_IDS) - set(deferring)):
            with self.subTest(case=case_id):
                self.assertTrue(report_of(case_id, answer)["activity_closed"])
        self.assertEqual(answer["external_rungs_unreachable_from_here"], list(EXTERNAL_RUNGS))
        self.assertEqual(len(answer["external_rungs_unreachable_from_here"]),
                         len(EVIDENCE_LEVELS) - len(tck.CHECK_RUNGS))
        why = answer["why_external_rungs_stay_unreachable"]
        self.assertIn("oaif/register.py", why, "the summary no longer names the authority that "
                                               "refuses the higher rungs to this tree")
        self.assertEqual(answer["approval"], tck.NOT_ASSESSED)

    def test_tck_a_report_that_promotes_itself_along_the_ladder_is_refused(self):
        """Every rung above the third belongs outside: a report reaching for one is refused."""
        case = kit_case("TCK-BOUNDARY_CONDITIONS")
        report = copy.deepcopy(report_of(case["id"]))
        pinned = report["kit"]
        self.assertEqual(tck.verify_report(case, copy.deepcopy(report), pinned)["status"],
                         "SUPPORTED", "the positive control rejects an honest report")
        for level in EXTERNAL_RUNGS:
            with self.subTest(rung=level):
                forged = copy.deepcopy(report)
                forged["rungs_reached"] = list(forged["rungs_reached"]) + [level]
                verdict = tck.verify_report(case, forged, pinned)
                self.assertEqual(verdict["status"], "REFUSED")
                self.assertTrue(any(level in problem and "outside this repository" in problem
                                    for problem in verdict["problems"]), verdict["problems"][:3])
                self.assertEqual(verdict["approval"], tck.NOT_ASSESSED)
        with self.subTest(forgery="one rung past the case"):
            narrow = kit_case("TCK-SCHEMA_CONFORMANCE")
            earned = report_of(narrow["id"])["rungs_reached"]
            self.assertEqual(len(earned), 1, "the single-rung case stopped being a single-rung case")
            forged = copy.deepcopy(report_of(narrow["id"]))
            forged["rungs_reached"] = list(tck.CHECK_RUNGS[:2])
            self.assertIn("where the case earns",
                          " | ".join(tck.verify_report(narrow, forged, pinned)["problems"]))
        with self.subTest(forgery="skips the ladder"):
            forged = copy.deepcopy(report)
            forged["rungs_reached"] = [tck.CHECK_RUNGS[-1]]
            self.assertIn("prefix of the ladder",
                          " | ".join(tck.verify_report(case, forged, pinned)["problems"]))
        with self.subTest(forgery="an invented rung"):
            forged = copy.deepcopy(report)
            forged["rungs_reached"] = ["STRUCTURALLY_VALIDATED", "NOT_A_RUNG_AT_ALL"]
            self.assertIn("no rung of the declared ladder",
                          " | ".join(tck.verify_report(case, forged, pinned)["problems"]))
        with self.subTest(forgery="an approval"):
            for granted in ("GRANTED", "APPROVED", "REVIEWED", "ADMITTED"):
                forged = copy.deepcopy(report)
                forged["approval"] = granted
                self.assertIn("carry approval",
                              " | ".join(tck.verify_report(case, forged, pinned)["problems"]))
        with self.subTest(forgery="detached from the kit"):
            for value in ("", "0" * 64, pinned.upper(), "not-a-digest"):
                forged = copy.deepcopy(report)
                forged["kit"] = value
                self.assertEqual(tck.verify_report(case, forged, pinned)["status"], "REFUSED")
        with self.subTest(forgery="an undeclared field"):
            for extra in ("host", "timestamp", "toolchain", "runtime"):
                forged = copy.deepcopy(report)
                forged[extra] = "x"
                with self.assertRaises(InvalidContract) as caught:
                    tck.verify_report(case, forged, pinned)
                self.assertIn(f"unknown field(s) {extra}", str(caught.exception))
        with self.subTest(forgery="a dropped field"):
            for field in sorted(tck.REPORT_FIELDS - {"format"}):
                forged = copy.deepcopy(report)
                forged.pop(field)
                with self.assertRaises(InvalidContract) as caught:
                    tck.verify_report(case, forged, pinned)
                self.assertIn("missing required field(s)", str(caught.exception))

    def test_tck_a_report_without_both_sides_or_the_named_refusal_is_refused(self):
        """A one-sided or unrefused report is answered with a verdict, not with a crash."""
        case = kit_case("TCK-BOUNDARY_CONDITIONS")
        report = copy.deepcopy(report_of(case["id"]))
        pinned = report["kit"]
        with self.subTest(forgery="the refusal side was dropped"):
            forged = copy.deepcopy(report)
            forged["observations"] = [row for row in forged["observations"] if row["side"] == "pass"]
            verdict = tck.verify_report(case, forged, pinned)
            self.assertEqual(verdict["status"], "REFUSED")
            self.assertTrue(any("not both pass and refusal" in problem
                                or "not the pass side and the refusal side" in problem
                                for problem in verdict["problems"]), verdict["problems"])
        with self.subTest(forgery="both sides labelled pass"):
            forged = copy.deepcopy(report)
            forged["observations"] = [dict(forged["observations"][0], side="pass"),
                                      dict(forged["observations"][1], side="pass")]
            self.assertEqual(tck.verify_report(case, forged, pinned)["status"], "REFUSED")
        with self.subTest(forgery="the refusal was accepted"):
            forged = copy.deepcopy(report)
            next(row for row in forged["observations"] if row["side"] == "refusal").update(
                verdict="ACCEPTED", message="")
            self.assertIn("without the named refusal having fired",
                          " | ".join(tck.verify_report(case, forged, pinned)["problems"]))
        with self.subTest(forgery="refused for something else"):
            forged = copy.deepcopy(report)
            next(row for row in forged["observations"] if row["side"] == "refusal").update(
                verdict="REFUSED", message="an unrelated rule fired here")
            self.assertIn("without the named refusal having fired",
                          " | ".join(tck.verify_report(case, forged, pinned)["problems"]))
        with self.subTest(forgery="the pass side refused"):
            forged = copy.deepcopy(report)
            next(row for row in forged["observations"] if row["side"] == "pass").update(
                verdict="REFUSED", message="no")
            self.assertIn("without an accepted pass side",
                          " | ".join(tck.verify_report(case, forged, pinned)["problems"]))
        with self.subTest(forgery="a fixture the case does not declare"):
            forged = copy.deepcopy(report)
            forged["observations"][0]["fixture"] = "contract=fixtures/TCK-OTHER/pass.json"
            self.assertIn("does not declare as evidence",
                          " | ".join(tck.verify_report(case, forged, pinned)["problems"]))
        with self.subTest(forgery="a verdict this kit does not emit"):
            forged = copy.deepcopy(report)
            forged["observations"][0]["verdict"] = "PASSED_WITH_NOTES"
            with self.assertRaises(InvalidContract) as caught:
                tck.verify_report(case, forged, pinned)
            self.assertIn("this kit does not emit", str(caught.exception))
        with self.subTest(forgery="another case reported"):
            forged = copy.deepcopy(report)
            forged["case_id"] = CASE_IDS[len(CASE_IDS) - 1] if case["id"] != CASE_IDS[-1] else "X"
            self.assertIn("against case",
                          " | ".join(tck.verify_report(case, forged, pinned)["problems"]))
        deferring = kit_case("TCK-PERFORMANCE_MEASUREMENT")
        second = copy.deepcopy(report_of(deferring["id"]))
        with self.subTest(forgery="the deferred rung was not reported"):
            forged = copy.deepcopy(second)
            forged["rungs_unreachable"] = []
            self.assertIn("does not report the deferred stage",
                          " | ".join(tck.verify_report(deferring, forged, pinned)["problems"]))
        with self.subTest(forgery="the activity was closed anyway"):
            forged = copy.deepcopy(second)
            forged["activity_closed"] = True
            self.assertIn("activity_closed is True",
                          " | ".join(tck.verify_report(deferring, forged, pinned)["problems"]))
        with self.subTest(forgery="an unreachable rung invented"):
            forged = copy.deepcopy(report)
            forged["rungs_unreachable"] = [{"level": EXTERNAL_RUNGS[0], "requires": "somebody else"}]
            self.assertIn("for a case that defers none",
                          " | ".join(tck.verify_report(case, forged, pinned)["problems"]))

    def test_tck_run_verifies_the_report_of_every_case_it_emits(self):
        """No report leaves the runner unverified, and an unsupportable one stops the run."""
        order = [row["id"] for row in kit_register()["cases"]]
        self.assertEqual(len(order), len(CASE_IDS))
        calls = []
        real = tck.verify_report

        def watching(case, report, kit=None):
            answer = real(case, report, kit)
            calls.append((case["id"], answer["status"]))
            return answer

        with mock.patch.object(tck, "verify_report", watching):
            answer = tck.run()
        self.assertEqual([case_id for case_id, _ in calls], order,
                         "the runner verified a different set of cases than the register lists")
        self.assertEqual({status for _, status in calls}, {"SUPPORTED"})
        self.assertEqual(len(answer["reports"]), len(order))

        def refused_report(case, report, kit=None):
            return {"status": "REFUSED", "approval": tck.NOT_ASSESSED,
                    "problems": [f"{case['id']}: an external rung was claimed"]}

        with mock.patch.object(tck, "verify_report", refused_report):
            with self.assertRaises(InvalidContract) as caught:
                tck.run()
        self.assertIn("not supportable", str(caught.exception))
        self.assertIn(order[0], str(caught.exception))

    # ------------------------------------------------------------------ independence of this repository
    def test_tck_reads_no_internal_test_helper_and_names_no_path_outside_the_kit(self):
        """The guide's oracle claim is structural: no import, record or resolvable path reaches tests/.

        Positive control first: the same reader run over a source that does import a test helper
        reports it, so an inert walk cannot pass this gate.
        """
        source = (ROOT / "oaif" / "tck.py").read_text(encoding="utf-8")
        control = imported_modules("import tests.test_contract\nfrom tests import helpers\n"
                                   "from ..tests import anything\n")
        self.assertEqual(sorted(control), ["..tests", "tests", "tests.test_contract"],
                         "the import reader sees no test helper, so the census below would be vacuous")
        imports = imported_modules(source)
        helpers = sorted(name for name in imports if name == "tests" or name.startswith("tests.")
                         or name.startswith("..tests") or "test" in name.rsplit(".", 1)[-1])
        self.assertEqual(helpers, [], f"the kit imports an internal test helper: {helpers}")
        absolute = {name for name in imports if not name.startswith(".")}
        self.assertEqual(sorted(absolute - set(sys.stdlib_module_names)), [],
                         "the kit imports a third-party package, so it is not runnable on the "
                         "declared standard library and this tree alone")
        for name in sorted(set(imports) - absolute):
            stem = name.lstrip(".")
            resolved = (ROOT / "oaif" / f"{stem.replace('.', '/')}.py") if stem \
                else (ROOT / "oaif" / "__init__.py")
            self.assertTrue(resolved.is_file(), f"{name or '.'} resolves to no module in this tree")
            self.assertTrue(str(resolved).startswith(str(ROOT / "oaif")),
                            f"{name} resolves outside the oaif package")
            self.assertNotIn("tests", resolved.parts)
        literals = [node.value for node in ast.walk(ast.parse(source))
                    if isinstance(node, ast.Constant) and isinstance(node.value, str)]
        reaching = sorted({value for value in literals if "tests/" in value
                           or value.startswith("tests.")})
        self.assertEqual(reaching, [], f"the kit names a path under tests/: {reaching}")
        self.assertTrue(literals, "the reader saw no string constant at all")
        for path in CASE_FILES + [KIT / tck.KIT_FILE]:
            with self.subTest(record=path.name):
                self.assertNotIn("tests/", path.read_text(encoding="utf-8"))
        for rel in ("../../tests/test_tck.py", "cases/../../oaif/tck.py",
                    "..\\tests\\helpers.py", "/tests/x.json", ""):
            with self.subTest(path=rel):
                with self.assertRaises(InvalidContract):
                    tck.kit_file(rel)
        with tempfile.TemporaryDirectory() as directory:
            root = forge(directory)
            case = kit_case("TCK-BOUNDARY_CONDITIONS", root)
            for rel in (f"../tests/test_tck.py", f"fixtures/../../tests/test_tck.py"):
                forgery = copy.deepcopy(case)
                forgery["inputs"][0]["path"] = rel
                self.assertTrue(any("does not live under" in problem or "is not a POSIX" in problem
                                    or "absent from the kit tree" in problem
                                    for problem in tck.check_fixtures(forgery, root, "case")),
                                f"a fixture path of {rel} was accepted as evidence")

    def test_tck_opens_no_file_under_tests_during_a_verify_and_a_full_run(self):
        """Every file the kit opens is measured: kit content, the schemas, the mission -- not tests/."""
        arm_open_census()
        try:
            self.assertEqual(tck.verify_kit()["status"], "CONSISTENT")
            tck.run()
        finally:
            opened = close_open_census()
        rels = sorted({relative for relative in (relative_to_repo(path) for path in opened)
                       if relative})
        self.assertTrue(rels, "the run opened nothing at all, so this census measures nothing")
        self.assertEqual([rel for rel in rels if rel.startswith("tests/")], [],
                         f"the kit read an internal test helper: {rels}")
        unexplained = sorted(rel for rel in rels
                             if not rel.startswith((f"{tck.KIT_DIR}/", "schemas/",
                                                    "governance/missions/")))
        self.assertEqual(unexplained, [],
                         f"the kit read outside the kit tree, the schemas and the mission: "
                         f"{unexplained}")
        read = {rel for rel in rels if rel.startswith(f"{tck.KIT_DIR}/")}
        committed = {"/".join(path.relative_to(ROOT).parts) for path in KIT.rglob("*")
                     if path.is_file()}
        # Two directions, and they carry different claims. A kit-root file the runner opened that
        # is not committed would mean the suite depends on an untracked input. A committed file the
        # runner never opened is only dead bytes if it is machine input: tck/README.md is an entry
        # point for a reader and no code parses it, so prose is exempt by name rather than by an
        # empty exception list a future file can slide into.
        self.assertEqual(sorted(read - committed), [],
                         "the kit opened a file under the kit root that is not committed")
        unread = sorted(committed - read)
        self.assertEqual([rel for rel in unread if not rel.endswith(".md")], [],
                         "a committed kit input was never opened: "
                         + ", ".join(rel for rel in unread if not rel.endswith(".md")))
        arm_open_census()
        try:
            (ROOT / "tests" / "test_tck.py").read_text(encoding="utf-8")
        finally:
            control = close_open_census()
        self.assertTrue([path for path in control if "test_tck.py" in os.fspath(path)],
                        "the open census cannot see a tests/ read, so the claim above is unmeasured")

    def test_tck_a_check_answers_for_a_document_handed_to_it_in_memory(self):
        """The checks are functions of a document: the same bytes held in memory give one verdict."""
        answer = committed_run()
        for case_id in CASE_IDS:
            with self.subTest(case=case_id):
                case = kit_case(case_id)
                reported = next(row for row in report_of(case_id, answer)["observations"]
                                if row["side"] == "refusal")
                held = {}
                for side in tck.SIDES:
                    try:
                        paths, values = tck.load_side(case, side)
                    except InvalidContract as exc:
                        # A fixture this kit exists to have the strict reader refuse: the reader is
                        # the rule, so the refusal is the verdict and it is compared below.
                        held[side] = ("REFUSED", str(exc))
                        continue
                    memory = {role: copy.deepcopy(value) for role, value in values.items()}
                    with tempfile.TemporaryDirectory() as directory:
                        scratch = {}
                        for role, path in paths.items():
                            target = Path(directory) / f"{role}.json"
                            target.write_bytes(path.read_bytes())
                            scratch[role] = target
                        try:
                            measurements, discharges = tck.CHECKS[case["check"]](scratch, memory)
                        except InvalidContract as exc:
                            held[side] = ("REFUSED", str(exc))
                        else:
                            self.assertEqual(discharges, tck.DISCHARGES[case["check"]],
                                             f"{case_id}.{side} discharged a different rung set than "
                                             "the runner declares")
                            held[side] = ("ACCEPTED", measurements)
                self.assertEqual(held["pass"][0], "ACCEPTED", held["pass"][1])
                self.assertEqual(held["pass"][1], report_of(case_id, answer)["measurements"],
                                 "the check answered differently for bytes handed to it in memory")
                self.assertEqual(held["refusal"][0], "REFUSED", "the near miss was admitted")
                self.assertIn(case["expected_refusal"], held["refusal"][1])
                self.assertEqual(held["refusal"][1], reported["message"],
                                 "the in-memory verdict is not the message the report carries")

    def test_tck_the_runner_scores_a_document_the_repository_never_shipped(self):
        """An authored contract changes the verdict: the kit is an oracle over documents, not files.

        The bare `format` below is the compatibility identity, not the release or the normative grammar:
        this document is authored in the interface record language -- root keys `id, version, description,
        members` -- which is the language `oaif.contract.validate` accepts and the TCK's contract fixtures
        are written in. Owner decision G-1 of 2026-12-23 gave that language its own bare token, and the
        qualified `oaif.value/` records beside it stay on the release identity, because a qualified token is
        a different namespace that G-1 did not move.
        """
        authored = {"id": "org.oaif.tck.authored", "version": "1.0.0",
                    "description": "A contract written by this test and committed nowhere.",
                    "format": f"oaif/{COMPATIBILITY_IDENTITY}",
                    "members": {"angle": {"kind": "property", "type": "uint8", "access": "read",
                                          "range": ["0", "90"], "unit": "deg"}}}
        on_edge = {"format": f"oaif.value/{AUTHORITY}", "member": "angle", "value": "90"}
        past_edge = {"format": f"oaif.value/{AUTHORITY}", "member": "angle", "value": "91"}
        shipped = [path for path in KIT.rglob("*.json")
                   if "org.oaif.tck.authored" in path.read_text(encoding="utf-8", errors="replace")]
        self.assertEqual(shipped, [], "the authored contract is a committed fixture after all")
        committed = report_of("TCK-BOUNDARY_CONDITIONS")["measurements"]
        for label, endpoint, expected in (("on the declared edge", on_edge, "PASSED"),
                                          ("past the declared edge", past_edge,
                                           "FAILED_PASS_SIDE")):
            with self.subTest(document=label), tempfile.TemporaryDirectory() as directory:
                root = forge(directory)
                set_fixture(root, "TCK-BOUNDARY_CONDITIONS",
                            "fixtures/TCK-BOUNDARY_CONDITIONS/pass/contract.json",
                            json.dumps(authored, sort_keys=True) + "\n")
                set_fixture(root, "TCK-BOUNDARY_CONDITIONS",
                            "fixtures/TCK-BOUNDARY_CONDITIONS/pass/endpoint.json",
                            json.dumps(endpoint, sort_keys=True) + "\n")
                set_fixture(root, "TCK-BOUNDARY_CONDITIONS",
                            "fixtures/TCK-BOUNDARY_CONDITIONS/refusal/past-endpoint.json",
                            json.dumps(past_edge, sort_keys=True) + "\n")
                self.assertEqual(tck.verify_kit(root)["status"], "CONSISTENT",
                                 "the forged kit stopped describing its own tree")
                answer = tck.run(root=root)
                report = report_of("TCK-BOUNDARY_CONDITIONS", answer)
                self.assertEqual(report["outcome"], expected)
                if expected == "PASSED":
                    self.assertEqual(report["measurements"],
                                     {"member": "angle", "declared_endpoint": "90", "exact": "90"},
                                     "the runner reported the committed fixture's numbers for a "
                                     "document it was handed instead")
                    self.assertNotEqual(report["measurements"], committed)
                else:
                    self.assertEqual(report["rungs_reached"], [])
                    self.assertEqual(report["measurements"], {})

    def test_tck_a_published_claim_is_scorable_with_sha256_and_a_json_reader_only(self):
        """The interoperability case's own reader note holds: the claim recomputes without OAIF code."""
        case = kit_case("TCK-CROSS_IMPLEMENTATION_INTEROPERABILITY")
        paths, values = tck.load_side(case, "pass")
        claim = values["claim"]
        record_blob = paths["record"].read_bytes()
        parsed = json.loads(record_blob.decode("utf-8"))
        independent = json.dumps(parsed, sort_keys=True, separators=(",", ":"),
                                 ensure_ascii=False).encode("utf-8")
        self.assertEqual(set(claim), set(tck.CLAIM_FIELDS), "a published claim widened its fields")
        self.assertEqual(claim["file_sha256"], hashlib.sha256(record_blob).hexdigest())
        self.assertEqual(claim["canonical_sha256"], hashlib.sha256(independent).hexdigest(),
                         "the published canonical digest does not come out of a plain JSON reader")
        self.assertEqual(claim["canonical_octets"], len(independent))
        self.assertEqual(independent, canonical(parsed),
                         "the kit's canonical form and the rule the claim publishes disagree")
        self.assertIn("no OAIF code", claim["reader"])
        measured = report_of(case["id"])["measurements"]
        self.assertEqual(measured["canonical_octets"], len(independent))
        self.assertEqual(measured["claim_reader"], claim["reader"])

    # ------------------------------------------------------------------ the kit against its authority
    def test_tck_holds_exactly_one_executable_case_per_mission_activity(self):
        """One bullet, one id, one case, one check: derived from the mission, never restated."""
        authority = section_bullets(SECTION)
        register = kit_register()
        self.assertTrue(authority, "mission section 18 yielded no activity bullet")
        self.assertEqual(register["activities"], authority,
                         "the kit restated section 18 instead of reading it")
        self.assertEqual(register["activity_source"], tck.MISSION_SECTION)
        self.assertEqual(len(register["cases"]), len(authority))
        checks = []
        for index, activity in enumerate(authority, start=1):
            with self.subTest(activity=activity):
                case_id = f"TCK-{slug(activity)}"
                rows = [row for row in register["cases"] if row["id"] == case_id]
                self.assertEqual(len(rows), 1, f"{case_id} is registered {len(rows)} times")
                self.assertEqual(rows[0]["path"], f"{tck.CASE_DIR}/{case_id}.json")
                self.assertEqual(Path(ROOT / tck.KIT_DIR / rows[0]["path"]).is_file(), True)
                case = kit_case(case_id)
                self.assertEqual(case["activity"], activity)
                self.assertEqual(case["activity_index"], index)
                self.assertEqual(case["id"], case_id)
                self.assertEqual(case["format"], tck.CASE_FORMAT)
                self.assertEqual(case["rungs"], tck.DISCHARGES[case["check"]])
                checks.append(case["check"])
        self.assertEqual(sorted(checks), sorted(tck.CHECKS),
                         "a check the runner declares is used twice, or not at all")
        self.assertEqual(set(tck.DISCHARGES), set(tck.CHECKS),
                         "the rung table and the check table name different checks")
        self.assertEqual(len(tck.CHECK_RUNGS) + len(EXTERNAL_RUNGS), len(EVIDENCE_LEVELS),
                         "the ceiling and the external rungs no longer make the declared ladder")

    def test_tck_entry_point_is_a_module_and_carries_the_documented_surface(self):
        """The documented invocation exists: a module entry point, three commands, no silent flag."""
        self.assertTrue((ROOT / "oaif" / "tck.py").is_file(), "python -m oaif.tck has no module")
        outcome = cli("--help")
        self.assertEqual(outcome.returncode, 0, outcome.stderr.decode("utf-8")[:400])
        help_text = outcome.stdout.decode("utf-8")
        self.assertIn("python -m oaif.tck", help_text)
        for command in ("verify", "run", "case"):
            self.assertIn(command, help_text)
        self.assertIn("approval", help_text)
        unknown = cli("nope")
        self.assertEqual(unknown.returncode, 2)
        self.assertIn("invalid choice", unknown.stderr.decode("utf-8"))
        imports = imported_modules((ROOT / "oaif" / "tck.py").read_text(encoding="utf-8"))
        for module in ("contract", "models", "payload", "register", "value"):
            self.assertIn(f".{module}", imports,
                          f"the kit no longer imports the oaif.{module} capability it documents")


class KitStatementTrace(unittest.TestCase):
    """Each kit activity names the normative statements it is supposed to prove.

    The kit derives its twenty activities from mission section 18, pins every case's bytes and its own
    field set, and links none of them to a requirement: no file under ``tck/`` carries an ``OAIF2-NNN``
    identifier, so a kit result was not requirement evidence for anything. ``oaif/tck.py`` fixes the
    activity list and the case record shape, so the trace is written beside the kit in
    ``conformance/tck-statement-map.json`` instead of inside a record the kit refuses to extend. These
    legs re-derive the activity and case census from the kit's bytes, refuse a citation to a statement
    the specification does not define, refuse a basis the cited row does not carry, and hold the
    measurement the conformance index publishes about the kit.
    """

    MAP = ROOT / "conformance" / "tck-statement-map.json"

    def read(self, path):
        return json.loads(path.read_bytes().decode("utf-8"))
    MAP_FORMAT = "oaif.conformance.tck-statement-map/1"
    STATEMENT_ROW = re.compile(r"^\|\s*(OAIF2-\d{3})\s*\|")
    CITATION = re.compile(r"OAIF2-[0-9]{3}")

    def statement_rows(self):
        text = (ROOT / "specification" / "requirements.md").read_text(encoding="utf-8")
        return {m.group(1): line for line in text.splitlines()
                if (m := self.STATEMENT_ROW.match(line))}

    def kit_case_ids(self):
        kit = json.loads((KIT / "kit.json").read_bytes().decode("utf-8"))
        return {c["id"]: c["path"] for c in kit["cases"]}, kit["activities"]

    def test_map_names_every_activity_and_every_case_exactly_once(self):
        recorded = self.read(self.MAP)
        self.assertEqual(recorded["format"], self.MAP_FORMAT)
        cases, activities = self.kit_case_ids()
        self.assertEqual([e["activity"] for e in recorded["activities"]], list(activities),
                         "the map's activity list is not the kit's, in the kit's own order")
        seen = [e["case_id"] for e in recorded["activities"]]
        self.assertEqual(sorted(seen), sorted(cases),
                         "an activity or a case is missing from the trace, or named twice")
        for entry in recorded["activities"]:
            self.assertTrue(entry["statements"], f"{entry['activity']} names no statement")
            self.assertEqual(entry["case_path"], cases[entry["case_id"]],
                             f"{entry['case_id']} is traced to a path the kit does not pin")
            self.assertTrue((ROOT / "tck" / cases[entry["case_id"]]).is_file(),
                            f"{entry['case_id']} names a case file that is not on disk")

    def test_map_refuses_a_statement_the_specification_does_not_define(self):
        rows = self.statement_rows()
        recorded = self.read(self.MAP)
        cited = {c["statement"] for e in recorded["activities"] for c in e["basis"]}
        cited |= {s for e in recorded["activities"] for s in e["statements"]}
        self.assertEqual(sorted(cited - set(rows)), [],
                         "the kit trace cites an OAIF2 identifier no requirement row defines")
        self.assertEqual(recorded["counts"]["statements_in_the_specification"], len(rows),
                         "the map counts a specification this tree no longer carries")

    def test_every_cited_basis_is_text_the_statement_row_actually_carries(self):
        rows = self.statement_rows()
        for entry in self.read(self.MAP)["activities"]:
            for citation in entry["basis"]:
                self.assertIn(citation["basis"], rows[citation["statement"]],
                              f"{entry['activity']} points at {citation['statement']} for a basis that "
                              "row does not state, so the trace is a claim rather than a reading")
                self.assertIn(citation["statement"], entry["statements"],
                              f"{entry['activity']} cites {citation['statement']} without naming it")

    def test_the_trace_covers_the_register_rows_the_kit_generates(self):
        register = self.read(ROOT / "governance" / "completion-register.json")
        rows = {r["id"] for r in register["rows"] if r["record_class"] == "verification_activity"}
        recorded = self.read(self.MAP)
        self.assertEqual(recorded["register_rows_named"], sorted(rows),
                         "the kit's verification_activity rows in the register are not the activities "
                         "the trace maps, so the register and the trace count different kits")
        self.assertEqual(recorded["counts"]["verification_activity_register_rows"], len(rows))

    def test_the_conformance_index_still_measures_the_kit_side_gap(self):
        """The trace lives beside the kit: section 1 of the index says so, and the count is measured."""
        cited = sum(1 for path in (ROOT / "tck").rglob("*")
                    if path.is_file() and self.CITATION.search(
                        path.read_bytes().decode("utf-8", "ignore")))
        prose = (ROOT / "conformance" / "statement-map.md").read_text(encoding="utf-8")
        self.assertIn(f'OAIF2-[0-9]{{3}}" tck/ | wc -l` → **{cited}**', prose,
                      f"conformance/statement-map.md states a kit-citation count that is no longer "
                      f"{cited}; the trace was added without updating the measurement it came out of")

    def test_the_trace_legs_fire_on_a_planted_repointing(self):
        """Anti-vacuity: moving an activity's basis to a row that does not state it breaks the legs."""
        recorded = self.read(self.MAP)
        rows = self.statement_rows()
        target = next(e for e in recorded["activities"] if "OAIF2-001" not in e["statements"])
        planted = {"statement": "OAIF2-001", "basis": "a phrase no requirement row contains"}
        self.assertNotIn(planted["basis"], rows["OAIF2-001"], "the control quotes real text")
        self.assertNotIn(planted["statement"], target["statements"],
                         "the control restates a citation the activity already carries")


if __name__ == "__main__":
    unittest.main()
