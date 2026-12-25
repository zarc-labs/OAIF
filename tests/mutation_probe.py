"""Targeted source-mutation probe: does the suite notice a changed decision (OAIF-QA-022).

Dev-only entry point in spirit, CI-invoked in fact: ``.github/workflows/coverage-report.yml`` runs
this file and refuses on the invariants below. It ships no dependency -- mutating text, compiling
it and running ``unittest`` is all standard library -- which is the reason the earlier note here
claiming mutation testing "needs a mutation tool installed, which means a new pin" was wrong: it
described one method and reported it as a blocker.

The table is the deliverable, not a percentage. Each row names one guard in shipped code, the exact
text that carries it, and the modules claimed to notice its loss. A row that no admissible module
kills is a blind spot, and it is REPORTED rather than hidden, because the finding asks which
decisions the suite does not protect. What this file refuses instead is an instrument that graded
nothing, which is the failure mode a report like this is most likely to produce:

* A mutant whose anchor text appears zero or several times is refused, not guessed at, because a
  mutation that silently did not apply reads as "the suite survived it" -- a clean result from a
  comparison that never happened. One of the dev passes for this lane did exactly that: a tamper
  that did not apply printed a satisfied census.
* A module that is red on the UNMUTATED copy is dropped, and the drop is named. Without this rule a
  red module reports "killed" for every mutant including the behaviourally equivalent ones, which is
  how a host without ``websockets`` and a Windows host without ``os.O_NOFOLLOW`` intake would produce
  a kill matrix full of owners that do not exist. Both cases measured in this tree on 2026-12-20.
* A mutation that changes no behaviour -- the two ``equivalent`` rows -- must SURVIVE. An equivalent
  that gets killed means the kills in the table are noise from the harness rather than from the code.
* The child interpreter must import ``oaif`` from the copy being mutated, not from an installed
  distribution. If it does not, every mutant in the table survives no matter what the suite contains.
* A timeout or an output with no unittest trailer is a measurement failure, not a survival.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

try:  # ``discover -s tests`` puts this directory on the path; a repo-root call does not.
    from probe_bounds import CLI_BOUND_SECONDS, check_output_bounded, run_bounded
except ImportError:  # pragma: no cover - the repo-root import form
    from tests.probe_bounds import CLI_BOUND_SECONDS, check_output_bounded, run_bounded

ROOT = Path(__file__).resolve().parent.parent
MODULE_BOUND = 300
RUNNER_BOUND = CLI_BOUND_SECONDS

# One entry per decision under test. ``old`` must occur exactly once in ``path``; ``modules`` is the
# candidate owner set, from which the admissible (base-green) modules are chosen at run time.
MUTANTS = (
    {
        "id": "pin-agreement-inverted",
        "path": "oaif/payload.py",
        "old": "if declared != pin(observed):",
        "new": "if declared == pin(observed):",
        "equivalent": False,
        "decision": "resolve() refuses bytes that disagree with the pin they cite "
                    "(specification/assurance.md:17)",
        "modules": ("tests.test_payload", "tests.test_artifact_classes", "tests.test_assurance_evidence",
                    "tests.test_wire_interop", "tests.test_contract_semantics", "tests.test_layer_contract",
                    "tests.test_canonicalisation_differential"),
    },
    {
        "id": "ceiling-inverted",
        "path": "oaif/payload.py",
        "old": "if len(result) > MAX_BYTES:",
        "new": "if len(result) < MAX_BYTES:",
        "equivalent": False,
        "decision": "pack() refuses an envelope larger than 1 MiB rather than shipping one",
        "modules": ("tests.test_payload", "tests.test_artifact_classes", "tests.test_assurance_evidence",
                    "tests.test_wire_interop", "tests.test_contract_semantics", "tests.test_layer_contract",
                    "tests.test_canonicalisation_differential"),
    },
    {
        "id": "unpack-bound-dropped",
        "path": "oaif/payload.py",
        "old": "if not isinstance(payload, bytes) or not 1 <= len(payload) <= MAX_BYTES:",
        "new": "if not isinstance(payload, bytes):",
        "equivalent": False,
        "decision": "unpack() bounds the byte string before parsing it",
        "modules": ("tests.test_payload", "tests.test_artifact_classes", "tests.test_assurance_evidence",
                    "tests.test_wire_interop", "tests.test_contract_semantics", "tests.test_layer_contract",
                    "tests.test_canonicalisation_differential"),
    },
    {
        "id": "envelope-shape-dropped",
        "path": "oaif/payload.py",
        "old": 'if envelope["contract"] != pin(contract) or not isinstance(envelope["document"], dict):',
        "new": 'if envelope["contract"] != pin(contract):',
        "equivalent": False,
        "decision": "unpack() requires the envelope's document to be a mapping",
        "modules": ("tests.test_payload", "tests.test_artifact_classes", "tests.test_assurance_evidence",
                    "tests.test_wire_interop", "tests.test_contract_semantics", "tests.test_layer_contract",
                    "tests.test_canonicalisation_differential"),
    },
    {
        "id": "canonicality-dropped",
        "path": "oaif/payload.py",
        "old": 'if pack(contract, envelope["document"]) != payload:',
        "new": "if False:",
        "equivalent": False,
        "decision": "unpack() refuses a payload that is not the canonical form of its own envelope",
        "modules": ("tests.test_payload", "tests.test_artifact_classes", "tests.test_assurance_evidence",
                    "tests.test_wire_interop", "tests.test_contract_semantics", "tests.test_layer_contract",
                    "tests.test_canonicalisation_differential"),
    },
    {
        "id": "pin-fields-dropped",
        "path": "oaif/payload.py",
        "old": "if not isinstance(declared, dict) or set(declared) != set(PIN_FIELDS):",
        "new": "if not isinstance(declared, dict):",
        "equivalent": False,
        "decision": "a contract pin must carry exactly id, version and sha256",
        "modules": ("tests.test_payload", "tests.test_artifact_classes", "tests.test_assurance_evidence",
                    "tests.test_wire_interop", "tests.test_contract_semantics", "tests.test_layer_contract",
                    "tests.test_canonicalisation_differential"),
    },
    {
        "id": "floor-domain-inverted",
        "path": "oaif/value.py",
        "old": "if float_at(kind, -last) > bound:",
        "new": "if float_at(kind, -last) < bound:",
        "equivalent": False,
        "decision": "the value floor search looks on the negative side of the domain",
        "modules": ("tests.test_value", "tests.test_value_bounds", "tests.test_contract_semantics",
                    "tests.test_canonicalisation_differential"),
    },
    {
        "id": "floor-search-tightened",
        "path": "oaif/value.py",
        "old": "if float_at(kind, middle) <= bound:",
        "new": "if float_at(kind, middle) < bound:",
        "equivalent": False,
        "decision": "the floor search's boundary case is inclusive, so an exact-limit value is legal",
        "modules": ("tests.test_value", "tests.test_value_bounds", "tests.test_contract_semantics",
                    "tests.test_canonicalisation_differential"),
    },
    {
        "id": "ceil-domain-inverted",
        "path": "oaif/value.py",
        "old": "if float_at(kind, last) < bound:",
        "new": "if float_at(kind, last) > bound:",
        "equivalent": False,
        "decision": "the value ceiling search looks on the positive side of the domain",
        "modules": ("tests.test_value", "tests.test_value_bounds", "tests.test_contract_semantics",
                    "tests.test_canonicalisation_differential"),
    },
    {
        "id": "ceil-search-loosened",
        "path": "oaif/value.py",
        "old": "if float_at(kind, middle) >= bound:",
        "new": "if float_at(kind, middle) > bound:",
        "equivalent": False,
        "decision": "the ceiling search's boundary case is inclusive, so an exact-limit value is legal",
        "modules": ("tests.test_value", "tests.test_value_bounds", "tests.test_contract_semantics",
                    "tests.test_canonicalisation_differential"),
    },
    # Behaviourally identical rewrites. These exist to fail the instrument, not the suite: a killed
    # equivalent means the harness is grading its own noise.
    {
        "id": "equiv-operand-order",
        "path": "oaif/payload.py",
        "old": "if declared != pin(observed):",
        "new": "if pin(observed) != declared:",
        "equivalent": True,
        "decision": "same comparison, operands exchanged",
        "modules": ("tests.test_payload", "tests.test_artifact_classes", "tests.test_assurance_evidence",
                    "tests.test_wire_interop", "tests.test_contract_semantics", "tests.test_layer_contract",
                    "tests.test_canonicalisation_differential"),
    },
    {
        "id": "equiv-chained-split",
        "path": "oaif/payload.py",
        "old": "or not 1 <= len(payload) <= MAX_BYTES:",
        "new": "or not (len(payload) >= 1 and len(payload) <= MAX_BYTES):",
        "equivalent": True,
        "decision": "same bound, written as two comparisons",
        "modules": ("tests.test_payload", "tests.test_artifact_classes", "tests.test_assurance_evidence",
                    "tests.test_wire_interop", "tests.test_contract_semantics", "tests.test_layer_contract",
                    "tests.test_canonicalisation_differential"),
    },
)

SOURCE_PROBE = ("import oaif.payload, tests; print('OAIF_SOURCE ' + oaif.payload.__file__); "
                "print('TESTS_PATH ' + list(tests.__path__)[0])")


def checked(argv, **kwargs):
    """A git query that names itself when it fails, rather than raising past the report.

    Both calls below decide whether the matrix has a subject at all, so an unreadable repository is
    a refusal this file states, not a traceback the workflow log shows and the reader interprets.
    """
    try:
        return check_output_bounded(argv, bound=RUNNER_BOUND, **kwargs)
    except Exception as failure:
        raise SystemExit(f"OAIF mutation probe refused: {' '.join(argv)} did not succeed ({failure})")


def tracked_files(cwd):
    """The committed file list, so a stray build artefact cannot enter a copy."""
    out = check_output_bounded(["git", "ls-files", "-z"], cwd=str(cwd), bound=RUNNER_BOUND)
    return [rel for rel in out.decode("utf-8", "replace").split("\0") if rel]


def copy_tree(dest, files):
    """A copy of tracked bytes only: no .git, no build/, no __pycache__, no installed egg-info.

    ``tests/__init__.py`` is written into the copy because the repository carries none, and that absence
    is not cosmetic. A directory with no ``__init__.py`` becomes a *namespace* portion, and a namespace
    portion loses to the first *regular* package of the same name found later on ``sys.path`` -- even when
    the namespace portion is first. Measured in a scratch tree with the two arrangements: with only the
    copy present the dotted run passes, with a regular ``tests`` package added later on the path the same
    command runs the OTHER package's test, and with a marker file in the copy the copy wins again. The
    runner image installs distributions that ship a top-level ``tests`` package, so an unmarked copy
    imports `tests` from site-packages and answers ``No module named 'tests.test_payload'`` for every
    candidate -- which is what the hosted attempt at `94991164` did (job 156383333460, 2026-12-20): 9
    modules void, 0 graded, 1.1 s, a host with a perfectly good suite reported as measuring nothing.

    The marker is written to the copy only. The tracked tree keeps its namespace layout, so no
    suite-count, discovery or import-root census in the repository sees this file.
    """
    for rel in files:
        src = ROOT / rel
        if not src.is_file():
            continue  # a path inside a submodule or a symlink; nothing to mutate either way
        dst = dest / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    suite = dest / "tests"
    if suite.is_dir() and not (suite / "__init__.py").exists():
        marker = suite / "__init__.py"
        marker.write_text("# written by tests/mutation_probe.py so this copy, not an installed "
                          "distribution, owns the name `tests` in the child interpreter; "
                          "see copy_tree for the measurement\n", encoding="utf-8")


def trailer(done):
    """Classify one child run from the unittest trailer, or report that there is no trailer."""
    text = (done.stdout or b"").decode("utf-8", "replace") + (done.stderr or b"").decode("utf-8", "replace")
    lines = [line.strip() for line in text.splitlines()]
    if "FAILED" in lines or any(line.startswith("FAILED ") for line in lines):
        return "killed", text
    ran = [line for line in lines if line.startswith("Ran ")]
    if not ran:
        return "unclassified", text
    if done.returncode == 0:
        return "survived", text
    return "killed", text


def first_problem(text):
    """The shortest honest label for why a module could not be graded on this host."""
    for marker in ("ModuleNotFoundError:", "ImportError:", "OSError:", "SkipError"):
        for line in text.splitlines():
            if marker in line:
                return line.strip()[:200]
    for line in text.splitlines():
        if line.startswith("ERROR:") or line.startswith("FAIL:"):
            return line.strip()[:200]
    return (text.strip().splitlines() or ["no output"])[-1][:200]


def run_module(tree, module, problems, *, label):
    argv = [sys.executable, "-m", "unittest", module]
    try:
        done = run_bounded(argv, cwd=str(tree), bound=MODULE_BOUND, capture_output=True)
    except Exception as stalled:  # ProbeTimeout and any runner failure are measurement failures
        problems.append(f"{label}: {module} could not be run ({type(stalled).__name__})")
        return None, ""
    verdict, text = trailer(done)
    if verdict == "unclassified":
        problems.append(f"{label}: {module} produced no unittest trailer, so its result is unknown")
        return None, text
    return verdict, text


def main(argv):
    out_path = Path(argv[1]).resolve() if len(argv) > 1 else None
    problems: list[str] = []
    started = time.monotonic()
    revision = checked(["git", "rev-parse", "HEAD"], cwd=str(ROOT)).decode().strip()
    files = tracked_files(ROOT)
    if len(files) < 100:
        problems.append(f"the tracked-file census read {len(files)} files, which is not this repository")

    base = Path(tempfile.mkdtemp(prefix="oaif-mut-"))
    rows = []
    try:
        # --- preflight 1: the child must import oaif from the copy, not from site-packages -------
        probe = base / "source-probe"
        probe.mkdir()
        copy_tree(probe, files)
        where = run_bounded([sys.executable, "-c", SOURCE_PROBE], cwd=str(probe),
                            bound=MODULE_BOUND, capture_output=True)
        shown = (where.stdout or b"").decode("utf-8", "replace").strip().splitlines()
        located = [line.split(" ", 1)[1] for line in shown if line.startswith("OAIF_SOURCE ")]
        suite_paths = [line.split(" ", 1)[1] for line in shown if line.startswith("TESTS_PATH ")]
        if not located or not suite_paths:
            problems.append("the source-location probe printed no module path, so no mutation below "
                            "can be assumed to have been in scope")
        elif not Path(located[-1]).resolve().is_relative_to(probe.resolve()):
            problems.append(f"the child imports oaif from {located[-1]}, outside the mutated copy at "
                            f"{probe}, so every mutant would survive regardless of the suite")
        elif not Path(suite_paths[-1]).resolve().is_relative_to(probe.resolve()):
            problems.append(f"the child resolves the name `tests` to {suite_paths[-1]}, outside the "
                            f"mutated copy at {probe}, so an installed distribution owns the suite's "
                            "package name and every candidate module would be reported void on a host "
                            "whose suite is fine")

        # --- preflight 2: which owner modules are green on THIS host -----------------------------
        clean = base / "clean"
        clean.mkdir()
        copy_tree(clean, files)
        candidates = sorted({module for mutant in MUTANTS for module in mutant["modules"]})
        admissible, dropped = [], {}
        for module in candidates:
            verdict, text = run_module(clean, module, problems, label="(unmutated)")
            if verdict == "survived":
                admissible.append(module)
            else:
                dropped[module] = first_problem(text)
        if not admissible:
            problems.append("no candidate module passed preflight on this host, so the matrix below "
                            "grades nothing and its column is empty rather than clean")
        for module in sorted(dropped):
            print(f"OAIF mutation void module {module}: red at base, so its verdict would be the "
                  f"host's failure and not the suite's response -- {dropped[module]}")

        # --- the matrix --------------------------------------------------------------------------
        for mutant in MUTANTS:
            rel = mutant["path"]
            if rel not in files:
                problems.append(f"{mutant['id']}: {rel} is not a tracked file, so the copy holds no "
                                "subject to mutate")
                continue
            tree = base / mutant["id"]
            tree.mkdir()
            copy_tree(tree, files)
            target = tree / rel
            source = target.read_text(encoding="utf-8")
            hits = source.count(mutant["old"])
            if hits != 1:
                problems.append(f"{mutant['id']}: the anchor occurs {hits} times in {rel}, so the "
                                "mutation either did not apply or applied to an ambiguous site")
                continue
            target.write_text(source.replace(mutant["old"], mutant["new"]), encoding="utf-8",
                              newline="\n")
            if target.read_text(encoding="utf-8").count(mutant["new"]) != 1:
                problems.append(f"{mutant['id']}: the mutation did not land in {rel}")
                continue
            owners, survivors, void = [], [], []
            for module in mutant["modules"]:
                if module not in admissible:
                    void.append(module)
                    continue
                verdict, _ = run_module(tree, module, problems, label=mutant["id"])
                if verdict == "killed":
                    owners.append(module)
                elif verdict == "survived":
                    survivors.append(module)
            graded = bool(owners or survivors)
            if graded:
                if mutant["equivalent"] and owners:
                    problems.append(f"{mutant['id']} is behaviourally identical to the code it "
                                    f"replaces and was killed by {owners}, so the kills in this table "
                                    "are harness noise rather than suite response")
                rows.append({"id": mutant["id"], "path": rel, "equivalent": mutant["equivalent"],
                             "decision": mutant["decision"], "owners": owners,
                             "survivors": survivors, "void_modules": void,
                             "verdict": ("killed" if owners else "survived") if not mutant["equivalent"]
                             else ("REFUSED" if owners else "survived-as-expected")})
            else:
                problems.append(f"{mutant['id']}: no admissible module ran against it, so it is "
                                "ungraded rather than survived")
            print(f"OAIF mutation {mutant['id']:24s} "
                  f"{'equivalent' if mutant['equivalent'] else 'mutant    '} "
                  f"killed by {owners if owners else 'nothing'}"
                  f"{'' if not void else '  (void: ' + ', '.join(m.split('.')[-1] for m in void) + ')'}")
    finally:
        shutil.rmtree(base, ignore_errors=True)

    for problem in problems:
        print(f"OAIF mutation probe refused: {problem}", file=sys.stderr)
    real = [row for row in rows if not row["equivalent"]]
    blind = [row["id"] for row in real if not row["equivalent"] and not row["owners"]]
    report = {"revision": revision, "host": {"platform": sys.platform, "python": sys.version.split()[0]},
              "admissible_modules": admissible, "void_modules": dropped,
              "mutants": [row for row in rows if not row["equivalent"]],
              "equivalents": [row for row in rows if row["equivalent"]],
              "blind_spots": blind, "seconds": round(time.monotonic() - started, 1),
              "graded": len(real), "refusals": problems}
    if out_path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8",
                            newline="\n")
    print(f"OAIF mutation matrix: {len(real)} real mutants graded, {len(real) - len(blind)} killed, "
          f"{len(blind)} blind spot(s) {blind if blind else '[]'}, "
          f"{len(dropped)} module(s) void on this host, in {report['seconds']}s")
    if problems:
        return 1
    if len(real) < len([m for m in MUTANTS if not m["equivalent"]]):
        print("OAIF mutation probe refused: fewer mutants were graded than the table declares",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
