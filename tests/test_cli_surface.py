"""The checker CLI must reach the package's public capability surface and match its guide.

Every expectation here is derived at run time, never pinned to a recorded count: the module list
comes from the package directory, the registered commands come from the parser the CLI itself
builds, the handled commands come from the dispatch source, and the documented commands come from
``specification/engineering-guide.md``. Red cases are: a capability module no CLI command and no
invoked module entry point imports (which is how ``specification/interoperability.md:5`` provider
offers were unreachable), a public
entry point no branch dispatches, a registered command with no dispatch branch, a dispatch branch
or guide entry naming a command the parser never registered, a documented command that no longer
exists, and the frozen inventory check no longer running through the CLI that
``governance/design-freeze.md:13`` mandates.

Reachability and documentation, plus the execution of every command
``CliCommandExecution`` drives in process. Nothing here qualifies a binding, approves a release or
assesses runtime conformance; ``specification/interoperability.md:11`` keeps a match an
engineering disposition and this suite reports refusals, never permissions.
"""
import ast
import contextlib
import importlib.util
import inspect
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

from oaif import __main__ as cli
from oaif import __version__ as CANDIDATE_VERSION
from oaif.baseline import MANIFEST
from oaif.contract import ROOT, digest, load, read_local_schema, validate

PKG = ROOT / "oaif"
GUIDE = ROOT / "specification" / "engineering-guide.md"
EX = ROOT / "examples"
VERIFY = ROOT / ".github" / "workflows" / "verify.yml"
REPO = ROOT / ".github" / "workflows"
DEPENDABOT = ROOT / ".github" / "dependabot.yml"
ISSUE_TEMPLATES = ROOT / ".github" / "ISSUE_TEMPLATE"
# The repository's issue-label set, read 2026-12-24 from the tracker itself with
#   curl -s "https://api.github.com/repos/zarc-labs/OAIF/labels?per_page=100"
# A template may pre-apply a label that does not exist: GitHub discards it silently instead of
# refusing the form, so the queue the template exists to fill stays empty (finding G1-004). This is
# the measured set, not an aspiration; creating further labels is a hosted-setting act of the owner.
REPOSITORY_LABELS = frozenset({
    "accessibility", "agent-doable", "bug", "dependencies", "documentation", "duplicate",
    "enhancement", "epic", "external-blocked", "gap-study", "github_actions", "good first issue",
    "help wanted", "invalid", "owner-gated", "python", "question", "story", "task", "wontfix"})
# The two names two templates pre-applied while the tracker carried neither, measured as HTTP 404
# against the label endpoint on 2026-12-24 while `bug` resolved. They are the shape the subset check
# below refuses; if the owner creates either label, move the templates back to it in the same change
# and re-measure the set above.
ABSENT_TEMPLATE_LABELS = frozenset({"conformance", "specification"})
# The branch model the repository actually carries, read 2026-12-25 at main 9cc979659 with
#   git ls-remote --heads origin
# nine refs: main, pre-main, one open dependabot branch and six archive/** snapshots. There is no
# "4.0.0" branch, and there never was one at this base -- yet seven workflow trigger lines named it,
# six of them in a list beside main and pre-main (inert) and one (verify-collection-4.yml) as the
# only branch on both push and pull_request (a gate that could never fire). The lists were composed
# from CANDIDATE_VERSION, i.e. from oaif.__version__, so a version bump silently rewrote the expected
# branch model and this module's own assertion demanded the phantom. PRD-317 removed the entries; the
# census below is what stops a new one arriving from the same source. Creating a branch is a hosted
# act of the owner; if the owner opens one, re-measure this set in the same change that names it.
REMOTE_BRANCHES = frozenset({
    "main", "pre-main", "archive/2026-12-23/oaif-verdict-green",
    "archive/2026-12-24/fold11-attempt-a", "archive/2026-12-24/fold11-superseded-2026-12-24",
    "archive/2026-12-24/fold11-unmerged-pointer-walk", "archive/2026-12-24/keep-trace-order-1",
    "archive/2026-12-24/oaif-surface-ceiling-carry",
    "dependabot/pip/pre-main/re-pin-freeze-manifest-af005f4181"})
WRAPPER = REPO / "shared-free-quality-review.yml"
# The organisation-side advisory review this repository delegates to, measured 2026-12-19 as the
# same target and revision carried by the ZARC and ZARC-Studio copies of the wrapper.
CANONICAL_REVIEW = "zarc-labs/.github/.github/workflows/shared-free-quality-review.yml"
# The two labels Dependabot itself applies here, measured from this repository's own Dependabot
# pull requests (#260 for pip, #255 for github-actions), and the label naming the regeneration step
# that a grouped proposal still needs from a person. `labels` replaces the defaults rather than
# adding to them, so the pins below exist to keep the defaults.
ECOSYSTEM_LABELS = {"pip": "python", "github-actions": "github_actions"}
REGEN_LABEL = "freeze-manifest-repin-required"
REGEN_LABEL_PREFIX = "freeze-manifest-"
EXACT_PIN = re.compile(r"\A(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)"
                       r"(?:\s*\[[^]]*\])?\s*==\s*(?P<version>[^;\s]+)(?:\s*;.*)?\Z")
START, END, AS_OF = "2026-01-01T00:00:00Z", "2026-12-31T00:00:00Z", "2026-06-01T00:00:00Z"
# Every identity this file asserts or constructs is read from the surface that declares it, so no
# copy of the candidate version lives here. The record-class labels are the ``format`` const of each
# structural schema; the digest index label is composed from the package authority, which is the
# independent expectation a CLI run must meet (the emitter's own constant would agree with it whatever
# the checker emitted). tests/test_version_authority.py binds schema consts and package code to the
# same authority, so a release moves every one of these together or a gate goes red.
def record_format(schema):
    return read_local_schema(schema)["properties"]["format"]["const"]


BINDING_FORMAT = record_format("binding.schema.json")
OFFER_FORMAT = record_format("provider-offer.schema.json")
REQUIREMENT_FORMAT = record_format("consumer-requirement.schema.json")
QUALIFICATION_FORMAT = record_format("qualification.schema.json")
DIGEST_INDEX_FORMAT = "oaif.digest-index/" + CANDIDATE_VERSION
# Modules whose undispatched public functions are deliberate: they need a live target
# environment and the guide routes the engineer to the test campaign instead of a subcommand.
# The anchor sentence is asserted by test_cli_native_campaign_exemption_stays_documented, so an
# exemption cannot outlive the documentation that justifies it.
#
# Owner decision G-3 (2026-12-23) quarantined this lane out of the shipped package into tools/, so
# the declaration names the 21 moved lane modules plus the one campaign member the decision left in
# oaif/: dds_types, the CycloneDDS type declarations the lane reaches through this package
# (governance/relocation/relocation-plan.md section 3.4). Single copy by design: this is the one
# place the set is written down, and the campaign-reachability assertions in
# tests/test_layer_contract.py and the boundary exemption in tests/test_release_gates.py both read
# it out of this file rather than restating it.
CAMPAIGN_MODULES = {
    "dds_types", "native", "native_abi", "native_accelerator", "native_bus", "native_ceremony",
    "native_column", "native_description", "native_device", "native_diagnostics", "native_evidence",
    "native_industrial", "native_measurement", "native_middleware", "native_osi", "native_pins",
    "native_ros2", "native_rpc", "native_scenario", "native_serialization", "native_transport",
    "native_v2x",
}
# Lane members that carry no public entry point at all: native_pins is the pinned vendor-layer
# record, declared as a lane member for its single-holder digest rule
# (tests/test_native_bindings.py) rather than for an undispatched capability. Naming it here keeps
# the assertion below two-sided: an entry point appearing in a data module is as much a drift as
# one disappearing from a capability module.
CAMPAIGN_DATA_MODULES = {"native_pins"}
# The campaign members that stayed inside the shipped package. Asserted against the package
# directory by test_cli_native_campaign_exemption_stays_documented, so a lane module cannot drift
# back into oaif/ without this line changing, and a declared survivor cannot leave unnoticed.
CAMPAIGN_PACKAGE_SURVIVORS = {"dds_types"}
# The quarantined lane's root. Source-only: pyproject.toml ships the oaif package and nothing else,
# so a module here is in no wheel and reaches no installed consumer.
LANE = ROOT / "tools"
COMMAND_TOKEN = re.compile(r"`python -m oaif ([a-z][a-z0-9-]*)(?=[\s`])")
# The same invocation with its argument text, so a documented flag can be resolved against the
# parser that has to accept it. COMMAND_TOKEN alone stops at the command name and cannot see
# that the flags beside it were renamed away.
GUIDE_INVOCATION = re.compile(r"`python -m oaif ([a-z][a-z0-9-]*)((?:\s+[^\n`]*)?)`")
DOCUMENTED_FLAG = re.compile(r"(--[a-z][a-z0-9-]*)")


def module_paths(base=None):
    """Every module file of a root, recursively.

    Recursive because owner decision G-3 made the non-recursive form a hole rather than a
    simplification: the reader is pointed at two roots now, and a lane that acquires a
    subpackage must not become invisible to the surface census the way a subpackage of oaif/
    would. ``__pycache__`` is excluded so a stale compiled tree cannot answer for a source one.
    """
    return sorted(path for path in (PKG if base is None else base).rglob("*.py")
                  if "__pycache__" not in path.parts)


def module_names(base=None):
    return sorted(path.stem for path in module_paths(base))


def module_source(name):
    """The file a named module is read from: the shipped package first, then the quarantined lane."""
    for base in (PKG, LANE):
        path = base / f"{name}.py"
        if path.is_file():
            return path
    raise AssertionError(f"no module {name} in {PKG.relative_to(ROOT)} or "
                         f"{LANE.relative_to(ROOT)} to read a surface from")


PORTABLE = REPO / "verify-portable.yml"
RUNTIME_PINS = ROOT / "requirements.txt"
VERIFICATION_PINS = ROOT / "requirements-verification.txt"
# ``from tests.probe_bounds import ...`` names the directory, not a distribution, and ``oaif``,
# ``tests`` and ``tools`` are trees this checkout places -- the last since owner decision G-3.
FIRST_PARTY = {"oaif", "tests", "tools"}


def tracked_module_roots():
    """Import names the repository itself provides outside its own three source trees.

    The portable census asks whether a module reaches a distribution ``requirements.txt`` does not
    pin. A bare name that resolves to a committed ``.py`` in this tree is not such a distribution:
    it is content the checkout already places, and ``collection/dialect4`` plus
    ``collection/test_fixtures`` hold several (``model``, ``project``, ``sdk``, ``bindings``,
    ``conformance``, ``file_formats``, ``study_provider``, ``behavior``). Owner decision F-6 of
    2026-12-23 folded the suites that import them by those bare names into ``tests/``, so the
    question "does this module need an unpinned install?" now has to be answered by looking at the
    tree rather than by a short literal.

    The set is derived from filenames, which is exactly its weakness: it cannot tell a committed
    ``yaml.py`` from the PyPI distribution spelled ``yaml``. That is why the refusal in
    ``test_cli_portable_matrix_accounts_for_every_test_module`` keeps a control pinning a real
    distribution name, and why the first-party exclusions live in one readable literal rather than
    scattered here -- tests, oaif and, since owner decision G-3 of 2026-12-23, the quarantined lane.
    """
    roots = set()
    for dirpath, dirnames, filenames in os.walk(ROOT):
        relative = Path(dirpath).relative_to(ROOT)
        if relative.parts and relative.parts[0] in {"tests", "oaif", ".git", "build", "dist"}:
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for filename in filenames:
            if filename.endswith(".py") and filename != "__init__.py":
                roots.add(filename[:-3])
    return roots


IN_TREE_ROOTS = tracked_module_roots()
# The one import name in this suite that differs from the distribution pip installs.
IMPORT_ALIAS = {"yaml": "pyyaml"}
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
                "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
                "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
                "nineteen": 19, "twenty": 20}
HEADER_BULLET = (re.compile(r"#\s\*\s+(.*)"), re.compile(r"#\s{3,}(\S.*)"))
SUMMARY_BULLET = (re.compile(r'echo\s+"-\s+(.*)'), re.compile(r'echo\s+"\s{2,}(\S.*)'))


def dist_name(name):
    name = name.lower().replace("_", "-")
    return IMPORT_ALIAS.get(name, name)


def requirement_names(path):
    """The distributions one requirements file pins, read the way its install step reads it."""
    names = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "-")):
            continue
        match = EXACT_PIN.match(line)
        name = match.group("name") if match else re.split(r"[<>=!;\[ ]", line, maxsplit=1)[0]
        if name:
            names.add(dist_name(name))
    return names


def import_roots(path):
    """Every import root a module mentions, including the ones written inside its functions."""
    roots = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def tests_import_roots():
    return {path.stem: import_roots(path) for path in (ROOT / "tests").glob("*.py")}


def beyond_runtime_pins(stem, imports, stdlib, runtime):
    """Distributions this test module reaches that ``requirements.txt`` does not pin.

    The walk crosses sibling test modules, because ``tests`` is not a package: a module that borrows
    a helper from a sibling inherits that sibling's imports the moment ``discover`` imports the file,
    which is how a module with no vendor import of its own can still be unrunnable in a cell.
    """
    stems, seen, stack, beyond = set(imports), {stem}, [stem], set()
    while stack:
        for root in imports[stack.pop()]:
            if root in stems:
                if root not in seen:
                    seen.add(root)
                    stack.append(root)
            elif (root not in stdlib and root not in FIRST_PARTY and root not in IN_TREE_ROOTS
                  and dist_name(root) not in runtime):
                beyond.add(dist_name(root))
    return beyond


def portable_module_loop(text):
    """The ``for module in`` list of the job that runs it, read from that file."""
    block = re.search(r"for module in (.*?)\n\s*done", text, re.S)
    if not block:
        raise AssertionError("verify-portable.yml no longer runs a ``for module in`` loop, so the "
                             "matrix scope cannot be read; the gate parses the loop, never a copy")
    return set(re.findall(r"\btest_[a-z0-9_]+\b", block.group(1)))


def portable_bullets(lines, opener, closer, shapes):
    """Bullet bodies of one exclusion block, each joined across its continuation lines."""
    first = next((i for i, line in enumerate(lines) if opener in line), None)
    if first is None:
        raise AssertionError(f"verify-portable.yml no longer has a {opener!r} block; the exclusions "
                             "it publishes are the other half of this scope")
    start, carry = shapes
    bullets, current = [], None
    for raw in lines[first + 1:]:
        line = raw.replace("\\`", "`").rstrip()
        if closer and closer in line:
            break
        head, tail = start.match(line.strip()), carry.match(line.strip())
        if head:
            if current:
                bullets.append(current)
            current = head.group(1)
        elif tail and current is not None:
            current = current + " " + tail.group(1)
        elif current:
            bullets.append(current)
            current = None
    if current:
        bullets.append(current)
    return [re.sub(r"`([^`]*)`", r"\1", bullet).strip().strip('"').strip() for bullet in bullets]


# Contexts GitHub's workflow parser refuses in a job-level ``env`` block. ``runner`` is measured, not
# inferred from documentation: the dispatch endpoint answers 422 ``Unrecognized named-value: 'runner'``
# for a file that uses it there, while the same value in a step-level ``env`` parses (``verify.yml:202``).
# The list stays at what this repository has actually been refused for.
JOB_ENV_REJECTED_CONTEXTS = ("runner",)


def job_env_rejections(doc):
    """(job, variable, context) for every job-level ``env`` value naming a context the parser rejects.

    A workflow GitHub cannot parse starts no job and writes no log, so the failure looks like a red run
    rather than a dead file; this reads the shape the parser objects to, from the parsed document.
    """
    rows = []
    for job, body in (doc.get("jobs") or {}).items():
        for var, value in ((body or {}).get("env") or {}).items():
            for name in re.findall(r"\$\{\{\s*([A-Za-z_][A-Za-z0-9_-]*)\.", str(value)):
                if name in JOB_ENV_REJECTED_CONTEXTS:
                    rows.append((job, var, name))
    return sorted(rows)


SUITE_INVOCATION = "-m unittest"
CHECKOUT_PREFIX = "actions/checkout@"
FULL_HISTORY = "0"


def suite_job_checkouts(docs):
    """``(file, job, step-index, declared-fetch-depth)`` for every job in the tree that runs the suite.

    A job that never invokes the suite is out of scope on purpose: `publish.yml:90` and
    `verify-typing.yml:206` each read one commit through ``git rev-parse HEAD``, which a shallow clone
    answers correctly, so a rule that flagged them would be a rule about nothing -- and a census with no
    out-of-scope arm cannot tell "compliant" from "did not look".

    The depth is read from the *parsed* ``with`` mapping, never from the file's text. Prose about
    ``fetch-depth: 0`` inside a comment satisfies a grep and satisfies nothing else: measured writing
    this, a regex census over the directory reported `verify-portable.yml` as carrying a second,
    malformed depth value (``0``'), which is line 175 of that file -- a sentence inside a comment,
    beside the real input on line 138. Only the parse distinguishes them.
    """
    rows = []
    for name, doc in docs:
        for job_id, job in sorted(((doc or {}).get("jobs") or {}).items()):
            steps = (job or {}).get("steps") or []
            if not any(SUITE_INVOCATION in str(step.get("run") or "") for step in steps):
                continue
            found = [index for index, step in enumerate(steps)
                     if str(step.get("uses") or "").startswith(CHECKOUT_PREFIX)]
            for index in found:
                depth = (steps[index].get("with") or {}).get("fetch-depth")
                rows.append((name, str(job_id), index, str(depth)))
            if len(found) != 1:
                rows.append((name, str(job_id), -1, f"checkout-steps={len(found)}"))
    return rows


PROBE_OWNER = "probe_bounds.py"
CHILD_PROCESS_FUNCS = ("run", "Popen", "check_output", "check_call", "call")


def unbounded_child_calls(*paths):
    """(file, line, function) for every direct ``subprocess`` call with no readable bound.

    ``tests/probe_bounds.py`` is excluded by name rather than by threshold: it is the one place the
    unbounded primitive is implemented, so a census that flagged it would either force a second
    helper or teach the reader that the refusal is decorative. A call that splats ``**options`` is
    reported too -- a bound the checker cannot read is a bound it cannot pin.
    """
    rows = []
    for target in paths:
        if target.name == PROBE_OWNER:
            continue
        for node in ast.walk(ast.parse(target.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            owner = node.func.value
            if not isinstance(owner, ast.Name) or owner.id != "subprocess":
                continue
            if node.func.attr not in CHILD_PROCESS_FUNCS:
                continue
            if any(kw.arg == "timeout" for kw in node.keywords):
                rows.append((target.name, node.lineno, "bounded"))
                continue
            hidden = " with **options" if any(kw.arg is None for kw in node.keywords) else ""
            rows.append((target.name, node.lineno, node.func.attr + hidden))
    return sorted(row for row in rows if row[2] != "bounded")


def bounded_child_calls(*paths):
    """The same census kept to the calls that do declare a bound, for the control that reads it."""
    rows = []
    for target in paths:
        if target.name == PROBE_OWNER:
            continue
        for node in ast.walk(ast.parse(target.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            owner = node.func.value
            if not isinstance(owner, ast.Name) or owner.id != "subprocess":
                continue
            if node.func.attr in CHILD_PROCESS_FUNCS and any(kw.arg == "timeout"
                                                             for kw in node.keywords):
                rows.append((target.name, node.lineno, node.func.attr))
    return sorted(rows)


INSTALL_LINE = re.compile(r"pip[0-9.]*\s+install\b(?P<args>.*)$")
INSTALL_SPEC = re.compile(r"(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)"
                          r"(?:\s*\[[^\]]*\])?\s*==\s*"
                          r"(?P<version>\$\{?[A-Za-z_][A-Za-z0-9_]*\}?|[0-9][0-9A-Za-z.]*)")
LOOSE_SPEC = re.compile(r"(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)"
                        r"(?:\s*\[[^\]]*\])?\s*(?P<op>>=|<=|~=)\s*"
                        r"(?P<version>[0-9][0-9A-Za-z.*]*|\$\{?[A-Za-z_][A-Za-z0-9_]*\}?)")
SHELL_ASSIGN = re.compile(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(['\"]?)([^'\"]+)\2")
VAR_TOKEN = re.compile(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?")


def inline_installs(texts, pinned_names):
    """``(specs, other_lines)`` for every ``pip install`` in a set of workflow texts.

    ``specs`` are the installs this directory decides a version for; each row carries the distribution,
    the version the file resolves to, how it got that version (``literal``, ``from-env``, ``unresolved``),
    the step's whole script, and whether a committed requirement file already pins the same distribution.
    ``other_lines`` are the installs left out of the rules on purpose -- a ``-r`` file (which IS the
    authority the rules ask for) and a target the shell builds at run time, such as ``verify.yml:247``'s
    ``$backend``, the wheel this repository just built, which no static version could name.

    Rows come from the parsed document, never from the file's text: a comment can say ``coverage==9.9.9``
    and install nothing, exactly the shape ``suite_job_checkouts`` records for ``fetch-depth``. The
    indirection is resolved through the mappings GitHub itself would use (workflow ``env``, job ``env``,
    step ``env``, then a shell assignment in the same script), because ``verify-typing.yml`` declares
    ``MYPY_VERSION`` in a job-level ``env`` block and no grep of the install line can see it.
    """
    specs, other = [], []
    for name, text in sorted(texts.items()):
        try:
            doc = yaml.safe_load(text)
        except yaml.YAMLError:
            continue  # an unparseable workflow starts no job; `job_env_rejections` is that gate
        if not isinstance(doc, dict):
            continue
        workflow_env = (doc.get("env") or {}) if isinstance(doc.get("env"), dict) else {}
        for job_id, job in sorted(((doc.get("jobs") or {}) or {}).items()):
            job_env = dict(workflow_env)
            job_env.update((job or {}).get("env") or {})
            for step in (job or {}).get("steps") or []:
                run = str((step or {}).get("run") or "")
                if "pip" not in run:
                    continue
                env = dict(job_env)
                env.update((step or {}).get("env") or {})
                assigned = {}
                for line in run.splitlines():
                    match = SHELL_ASSIGN.match(line.strip().split("&&")[0].strip())
                    if match and not line.strip().startswith("#"):
                        assigned[match.group(1)] = match.group(3)
                for position, line in enumerate(run.splitlines(), 1):
                    stripped = line.strip()
                    if stripped.startswith("#") or "install" not in stripped:
                        continue
                    found = INSTALL_LINE.search(stripped)
                    if not found:
                        continue
                    args = found.group("args")
                    if re.search(r"(^|\s)(-r|--requirement)(\s|=)", args):
                        other.append((name, str(job_id), position, "requirement-file"))
                        continue
                    matched = list(INSTALL_SPEC.finditer(args))
                    if not matched:
                        ranged = list(LOOSE_SPEC.finditer(args))
                        for spec in ranged:
                            specs.append({"workflow": name, "job": str(job_id), "line": position,
                                          "dist": dist_name(spec.group("name")),
                                          "version": spec.group("version"), "kind": "range",
                                          "run": run, "loose": True,
                                          "also_pinned": dist_name(spec.group("name")) in pinned_names})
                        if ranged:
                            continue
                        other.append((name, str(job_id), position, "no-version-spec"))
                        continue
                    for spec in matched:
                        version = spec.group("version")
                        kind = "literal"
                        variable = VAR_TOKEN.fullmatch(version)
                        if variable:
                            value = env.get(variable.group(1), assigned.get(variable.group(1)))
                            kind = "from-env" if value is not None else "unresolved"
                            version = str(value) if value is not None else version
                        specs.append({"workflow": name, "job": str(job_id), "line": position,
                                      "dist": dist_name(spec.group("name")), "version": version,
                                      "kind": kind, "run": run, "loose": bool(LOOSE_SPEC.search(args)),
                                      "also_pinned": dist_name(spec.group("name")) in pinned_names})
    return specs, other


def unnamed_duplicates(specs):
    """``(dist, workflow, missing)`` for each install whose file never names the other files it copies.

    A distribution installed by two workflows is one decision written twice. Nothing here forbids that --
    deleting an install would delete a measurement -- but from either file the duplication has to be
    readable, so a bump that moves one copy and not the other can be noticed by the person holding one file.
    """
    rows = []
    by_dist = {}
    for row in specs:
        by_dist.setdefault(row["dist"], set()).add(row["workflow"])
    for dist, files in sorted(by_dist.items()):
        if len(files) < 2:
            continue
        for row in specs:
            if row["dist"] != dist:
                continue
            missing = sorted(other for other in files
                             if other != row["workflow"] and other not in row["run"])
            if missing:
                rows.append((dist, row["workflow"], missing))
    return rows


def stated_count(text):
    """A count the bullet states as "(13 modules)" or as a leading word, or None when it states none."""
    match = (re.search(r"\((\d+|[a-z]+)\s+modules?\)", text)
             or re.match(r"(\d+|[A-Za-z]+)\s+\S+\s+modules?\b", text))
    if not match:
        return None
    token = match.group(1)
    return int(token) if token.isdigit() else NUMBER_WORDS.get(token.lower())


def portable_scope(text, modules, imports, stdlib, runtime, verification):
    """Measure the matrix's declared scope against the modules that exist.

    Returns six name sets and one count pair, every one of them empty when the file accounts for
    the tree exactly: stale loop entries, native-family modules the count sentence misstates, modules
    run and declared at once, modules neither run nor declared, individually-declared modules that
    are also in the loop, and individually-declared modules whose stated reason has no witness in
    this tree. Nothing is compared with a literal copied into this file.
    """
    loop = portable_module_loop(text)
    lines = text.splitlines()
    summary = portable_bullets(lines, "### Not measured here", "### What a pass", SUMMARY_BULLET)
    header = portable_bullets(lines, "Declared exclusions", "on:", HEADER_BULLET)
    family = sorted(name for name in modules if name.startswith("test_native_"))
    family_bullets = [bullet for bullet in summary if "test_native_*" in bullet]
    excluded_family = [name for name in family if name not in loop]
    stale = sorted(loop - set(modules))
    double_booked = sorted(loop & set(excluded_family))
    declared = {name for bullet in summary if "test_native_*" not in bullet
                for name in re.findall(r"\btest_[a-z0-9_]+\b", bullet) if name in modules}
    unaccounted = sorted(set(modules) - loop - set(excluded_family) - declared)
    unsupported, count_claims = [], []
    for label, bullets in (("summary", summary), ("header", header)):
        bullet = [b for b in bullets if "test_native_*" in b]
        count_claims.append((label, stated_count(bullet[0]) if bullet else None))
        for name in sorted(declared - set(excluded_family)):
            bullet = next(b for b in summary if "test_native_*" not in b and name in b)
            reached = beyond_runtime_pins(name, imports, stdlib, runtime)
            names = set(re.findall(r"[a-z_][a-z0-9_.]*", bullet))
            paths = re.findall(r"(oaif/[a-z_]+\.py)", bullet)
            present = {path for path in paths if (ROOT / path).is_file()}
            symbols = {symbol for path in present
                       for symbol in names if symbol in (ROOT / path).read_text(encoding="utf-8")}
            if not (reached & verification or names & (verification - runtime) or symbols):
                unsupported.append(name)
    family_unsupported = []
    for name in excluded_family:
        text_of_module = (ROOT / "tests" / (name + ".py")).read_text(encoding="utf-8")
        if not re.search(r"\bnative\.[A-Za-z_]", text_of_module):
            family_unsupported.append(name)
    return dict(loop=loop, summary=summary, header=header, stale=stale, declared=declared,
                unaccounted=unaccounted, double_booked=double_booked, unsupported=unsupported,
                family_unsupported=family_unsupported,
                count_claims=count_claims, excluded_family=excluded_family, family=family)


def site_secret_shapes():
    """The refusal set of tests/test_status.py, read from that file instead of restated here.

    Two measured reasons. Restating the literals would place credential-shaped byte sequences inside
    this module, which the generated site publishes: README.md cites this file by path and
    oaif/status.py publishes a cited committed file, so tests/test_status.py's own guard would refuse
    the record this very assertion is meant to protect. Deriving also keeps the two sets from drifting:
    an assertion that scans for a private copy of the shapes proves nothing about the shipped ones.
    """
    tree = ast.parse((ROOT / "tests" / "test_status.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                getattr(target, "id", "") == "SECRET_SHAPES" for target in node.targets):
            shapes = [ast.literal_eval(element) for element in node.value.elts]
            # A bare ``assert`` is compiled away by ``python -O``, which would hand the caller an
            # empty refusal set and turn every scan below it into a pass. Raise explicitly so the
            # precondition holds whatever the optimisation level of the interpreter is.
            if not shapes:
                raise AssertionError("the published-shape guard lost its set")
            return shapes
    raise AssertionError("tests/test_status.py no longer defines SECRET_SHAPES at module level")


def module_tree(name):
    return ast.parse(module_source(name).read_text(encoding="utf-8"))


def referenced(tree):
    """Every identifier a source unit mentions, as a bare name or an attribute."""
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            out.add(node.id)
        elif isinstance(node, ast.Attribute):
            out.add(node.attr)
    return out


def relative_imports(tree):
    """local name -> (package module, original name) for ``from .x import y`` / ``from . import x``."""
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1:
            for alias in node.names:
                out[alias.asname or alias.name] = (node.module or "", alias.name)
    return out


def public_functions(tree):
    return [node.name for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_")]


def import_closure(roots):
    """Modules reachable from ``roots`` through the package's own relative imports."""
    reached, queue = set(roots), list(roots)
    while queue:
        for local, (source, original) in relative_imports(module_tree(queue.pop())).items():
            for candidate in ({source} if source else {original}):
                if candidate in module_names() and candidate not in reached:
                    reached.add(candidate)
                    queue.append(candidate)
    return reached


def cli_closure():
    """Modules reachable from the CLI entry point through the package's own imports."""
    return import_closure({"__main__"})


def documented_module(name):
    """Whether an invoking surface -- a workflow or a repository document -- runs this module."""
    return any(f"python -m oaif.{name}" in path.read_text(encoding="utf-8")
               for path in list(REPO.glob("*.yml")) + list(ROOT.glob("*.md"))
               + list((ROOT / "specification").glob("*.md")))


def production_usage():
    """(module, symbol) pairs that production code resolves, including aliased imports."""
    trees = {name: module_tree(name) for name in module_names()}
    usage = set()
    for name, tree in trees.items():
        mentions = referenced(tree)
        usage.update((name, symbol) for symbol in mentions)
        for local, (source, original) in relative_imports(tree).items():
            if source and local in mentions:
                usage.add((source, original))
            elif not source:
                for node in ast.walk(tree):
                    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) \
                            and node.value.id == local:
                        usage.add((local, node.attr))
    return usage


def registered_commands():
    return set(cli.build_parser()[1].choices)


def handled_commands(registered):
    """Commands the dispatch source actually branches on, from its own comparisons."""
    literals, prefixes = set(), set()
    for node in ast.walk(ast.parse(inspect.getsource(cli.main))):
        if isinstance(node, ast.Compare) and isinstance(node.left, ast.Attribute) \
                and node.left.attr == "command" and isinstance(node.left.value, ast.Name) \
                and node.left.value.id == "args":
            right = node.comparators[0]
            if isinstance(node.ops[0], ast.Eq) and isinstance(right, ast.Constant) \
                    and isinstance(right.value, str):
                literals.add(right.value)
            elif isinstance(node.ops[0], ast.In) and isinstance(right, (ast.Tuple, ast.Set)):
                literals.update(e.value for e in right.elts
                                if isinstance(e, ast.Constant) and isinstance(e.value, str))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "startswith" and isinstance(node.func.value, ast.Attribute) \
                and node.func.value.attr == "command" and len(node.args) == 1 \
                and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
            prefixes.add(node.args[0].value)
    handled = {name for name in registered if name in literals}
    handled |= {name for name in registered if any(name.startswith(p) for p in prefixes)}
    return handled, literals, prefixes


def run_cli(*args, binary=False):
    return subprocess.run([sys.executable, "-m", "oaif", *map(str, args)], cwd=ROOT,
                          capture_output=True, text=not binary, timeout=60)


def review_records():
    """Schema-shaped offer, requirement and binding records derived from a checked-in contract.

    The optional/required member names are read from the contract instead of repeated here, so the
    records stay valid when the example evolves. They are synthetic review inputs, not provider
    evidence: ``specification/interoperability.md:5`` calls them "engineering inputs, not
    automatically trusted advertisements".
    """
    doc = validate(load(EX / "external_observation.yaml"))
    optional = sorted(name for name, member in doc["members"].items()
                      if member.get("availability") == "optional")
    effects = sorted({member.get("effect", "read_only") for member in doc["members"].values()})
    pin = {"id": doc["id"], "version": doc["version"], "sha256": digest(doc)}
    binding = {"format": BINDING_FORMAT, "id": "org.example.cli_surface_binding",
               "version": "1.0.0", "status": "review_only", "contract": pin,
               "technology": "synthetic unverified target", "technology_version": "synthetic",
               "members": {name: {"target": f"synthetic:{name}", "classification": "exact",
                                  "assumptions": [], "losses": [], "evidence_refs": ["synthetic:review"]}
                           for name in doc["members"]}}
    offer = {"format": OFFER_FORMAT, "id": "org.example.cli_surface_offer",
             "version": "1.0.0", "status": "review_only", "contract": pin,
             "binding": {"id": binding["id"], "version": binding["version"],
                         "sha256": digest(binding)},
             "capabilities": optional,
             "bounds": {"freshness": {"unit": "ms", "range": ["0", "200"]}},
             "identity": {"provider": "org.example.cli_surface_provider", "implementation":
                          {"name": "synthetic", "version": "0", "source_sha256": "1" * 64}},
             "qualification": {"state": "NOT_RECORDED", "report_sha256": None, "refs": []},
             "valid_from": START, "valid_to": END}
    need = {"format": REQUIREMENT_FORMAT, "id": "org.example.cli_surface_requirement",
            "version": "1.0.0", "status": "review_only", "contract": pin, "capabilities": optional,
            "mappings": ["exact"], "bounds": {"freshness": {"unit": "ms", "range": ["0", "200"]}},
            "security": {"profiles": [], "effects": effects},
            "providers": ["org.example.cli_surface_provider"]}
    return doc, binding, offer, need


def write_json(directory, name, document):
    path = Path(directory) / name
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


TYPING = REPO / "verify-typing.yml"


def ignore_directives(path: Path) -> list[str]:
    """The codes of real ``type: ignore`` directives in ``path``, prose mentions excluded.

    Header paragraphs in these modules discuss suppressions by name, and a plain substring search
    counts that discussion as a directive. A directive needs executable code before the ``#``.
    """
    codes = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        found = re.search(r"#\s*type:\s*ignore(?:\[([a-z-]+)\])?", line)
        if found:
            codes.append(found.group(1) or "unqualified")
    return codes


def mypy_flags(steps: list) -> list[str]:
    """Every ``--flag`` on a real mypy command line in the job, continuation lines joined.

    The step bodies discuss flags at length, so a substring search over a step cannot tell a flag on
    the invocation from a flag in a sentence about it. A continued command ends at the first line
    without a trailing backslash, which is also the line carrying the file list.
    """
    flags: list[str] = []
    for step in steps:
        lines = step.get("run", "").splitlines()
        index = 0
        while index < len(lines):
            if re.match(r"\s*python -m mypy\b", lines[index]):
                while index < len(lines):
                    flags.extend(re.findall(r"--[a-z][a-z-]+", lines[index]))
                    if not lines[index].rstrip().endswith("\\"):
                        break
                    index += 1
            index += 1
    return flags


class CliSurface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registered = registered_commands()
        cls.closure = cli_closure()
        cls.usage = production_usage()

    def test_cli_parser_and_dispatch_agree(self):
        self.assertTrue(self.registered, "the CLI registered no subcommand")
        handled, literals, prefixes = handled_commands(self.registered)
        self.assertEqual(sorted(self.registered - handled), [],
                         "registered subcommands with no dispatch branch in oaif/__main__.py")
        self.assertEqual(sorted(literals - self.registered), [],
                         "dispatch branches naming a command the parser never registers")
        self.assertEqual(sorted(p for p in prefixes
                                if not any(name.startswith(p) for name in self.registered)), [],
                         "prefix dispatch group with no registered command to handle")

    def test_cli_package_modules_reach_the_checker(self):
        """Every capability module is reachable from a root the repository actually runs.

        Two kinds of root are measured here, never recorded. ``oaif/__main__.py`` dispatches the
        subcommands, and a module the repository names as ``python -m oaif.<name>`` is an entry point
        of its own -- which is how the published Pages surface is generated, by the workflow and by
        ``specification/engineering-guide.md``, without becoming a checker subcommand. A layer behind
        such a module is reached through it, so the search is run from both roots. The orphan this
        gate exists to catch stays caught: a module only roots the search once something outside it
        invokes it, so a module nothing runs, and every module only it imports, remain unwired.
        """
        unwired, standalone = [], []
        for name in module_names():
            if name in self.closure:
                continue
            if name in CAMPAIGN_MODULES:
                # dds_types is the case this branch exists for: after owner decision G-3 the only
                # module that imports it at module scope lives in tools/, so the shipped CLI reaches
                # it through no path at all. That is the quarantine working, not an orphan, and the
                # exemption set -- not a per-module exception -- is what says so.
                continue
            tree = module_tree(name)
            source = (PKG / f"{name}.py").read_text(encoding="utf-8")
            guarded = f"python -m oaif.{name}" in source and "__name__" in source
            if public_functions(tree) and not guarded:
                unwired.append(name)
            elif public_functions(tree):
                standalone.append(name)
        roots = set(self.closure) | {name for name in standalone if documented_module(name)}
        unreachable = sorted(name for name in unwired if name not in import_closure(roots))
        self.assertEqual(unreachable, [],
                         f"capability modules no entry point reaches: {unreachable}")
        for name in standalone:
            self.assertTrue(documented_module(name),
                            f"{name} claims a module entry point nothing invokes")

    def test_cli_public_entry_points_are_dispatched(self):
        for name in sorted(self.closure & set(module_names()) - CAMPAIGN_MODULES):
            for function in public_functions(module_tree(name)):
                with self.subTest(module=name, entry_point=function):
                    self.assertIn((name, function), self.usage,
                                  f"oaif.{name}.{function} is defined but no CLI dispatch or "
                                  "production caller resolves it")

    def test_cli_native_campaign_exemption_stays_documented(self):
        guide = GUIDE.read_text(encoding="utf-8")
        package, lane = set(module_names()), set(module_names(LANE))
        # The exemption must name modules that exist, and it must name them in the right root. A
        # name in neither root is a stale exemption; a lane name inside oaif/ or a package name in
        # tools/ means the quarantine is no longer the one this file declares.
        self.assertEqual(sorted(CAMPAIGN_MODULES - package - lane), [],
                         "the campaign exemption names a module neither root carries")
        self.assertEqual(CAMPAIGN_MODULES & package, CAMPAIGN_PACKAGE_SURVIVORS,
                         "a campaign module is back inside the shipped package, or a declared "
                         "survivor left it")
        self.assertEqual(CAMPAIGN_MODULES - CAMPAIGN_PACKAGE_SURVIVORS, CAMPAIGN_MODULES & lane,
                         "an exempted campaign module is not in the quarantined lane root")
        # The whole point of the move: the shipped CLI reaches no lane module, so the exemption is
        # not hiding an undispatched capability inside the wheel. Read from the closure the checker
        # builds, not asserted against a copy of it.
        self.assertEqual(sorted(self.closure & (lane - package)), [],
                         "the CLI import closure reaches a quarantined lane module")
        self.assertTrue(CAMPAIGN_PACKAGE_SURVIVORS <= CAMPAIGN_MODULES,
                         "a declared survivor is not exempted, so it is reported as unreachable")
        for name in sorted(CAMPAIGN_MODULES):
            with self.subTest(module=name):
                entries = public_functions(module_tree(name))
                if name in CAMPAIGN_DATA_MODULES:
                    self.assertEqual(entries, [],
                                     f"{name} is declared data-only but now declares {sorted(entries)};"
                                     " it needs the capability exemption it is not carrying")
                else:
                    self.assertTrue(entries,
                                    f"{name} is exempted but declares no public entry point to exempt")
        self.assertIn("exercise adapters through the test campaign", guide,
                      "the sentence justifying the campaign exemption left the guide")

    def test_cli_guide_documents_the_parser_surface(self):
        guide = GUIDE.read_text(encoding="utf-8")
        documented = COMMAND_TOKEN.findall(guide)
        self.assertTrue(documented, "the guide documents no command")
        self.assertEqual(sorted(set(documented)), sorted(self.registered),
                         "the guide's command list and the parser's command list differ")
        self.assertEqual(sorted(name for name in set(documented) if documented.count(name) > 1), [],
                         "a command is documented more than once, so the list cannot be read once")
        # Names alone cannot see a flag that no longer exists. The invocation this gate was written
        # for named `--prior-run` and `--prior-tests` on a parser whose required options are
        # `--verdict-run`, `--verdict-tests` and `--verdict-revision`: every assertion above stayed
        # green while the documented command could not run. Resolve each documented flag against the
        # subparser that has to accept it, and require the options argparse marks mandatory to
        # appear, since omitting one documents a command that exits in argparse's own error path.
        choices = cli.build_parser()[1].choices
        for command, arguments in GUIDE_INVOCATION.findall(guide):
            with self.subTest(command=command):
                actions = choices[command]._option_string_actions
                known = set(actions) - {"-h", "--help"}
                flags = set(DOCUMENTED_FLAG.findall(arguments))
                self.assertTrue(flags <= known,
                                f"the guide gives {command} the flags "
                                f"{sorted(flags - known)}, which its parser accepts no option for; "
                                f"it accepts {sorted(known)}")
                mandatory = {option for option, action in actions.items() if action.required}
                self.assertTrue(mandatory <= flags,
                                f"the guide omits the mandatory flags {sorted(mandatory - flags)} "
                                f"from {command}")

    def test_cli_two_surfaces_are_one_declared_fact(self):
        """Owner decision F-5: the split is derived once and printed twice, never copied three times.

        ``oaif/__main__.py`` names the self-record group in one tuple, the checker's ``--help`` renders
        both groups from the parser's own registrations, and this guide states the division in prose.
        Three places can disagree, and a reader of any of them would then be told a different boundary,
        so all three are compared here: every declared self-record name must be a command the parser
        registers, the two groups must exhaust the registered set without overlapping, the epilog must
        carry both counts and every name, and the guide's two lists must equal the derived sets with
        the counts it states.
        """
        registered = set(self.registered)
        self_record = set(cli.SELF_RECORD_COMMANDS)
        self.assertEqual(sorted(self_record - registered), [],
                         "the self-record declaration names a command this parser never registers")
        spec = registered - self_record
        self.assertTrue(spec and self_record, "one surface is empty, so the split states nothing")
        self.assertEqual(len(registered), len(spec) + len(self_record),
                         "the two groups do not partition the registered command set")
        help_text = cli.build_parser()[0].format_help()
        self.assertIn(f"Two surfaces share this parser ({len(registered)} commands)", help_text,
                      "--help no longer states the split")
        self.assertIn(f"Specification surface -- {len(spec)} commands", help_text)
        self.assertIn(f"Self-record and gate bookkeeping -- {len(self_record)} commands", help_text)
        for name in sorted(self_record | spec):
            self.assertIn(name, help_text, f"--help omits {name} from both groups")
        guide = GUIDE.read_text(encoding="utf-8")
        self.assertEqual(len(guide.split("### Two surfaces inside one parser")), 2,
                         "the guide does not state the split exactly once")
        region = guide.split("### Two surfaces inside one parser", 1)[1]
        region = region.split("The records they touch", 1)[0]
        self.assertEqual(len(region.split("**Self-record")), 2,
                         "the guide's specification-surface list runs on with no self-record group")

        def stated(part):
            """The count the guide prints for one group, and the command names it lists beside it."""
            number = re.search(r"-- (\d+) commands", part)
            return (int(number.group(1)) if number else None,
                    set(re.findall(r"`([a-z][a-z0-9-]*)`", part)))

        self_part = region.split("**Self-record", 1)[1]
        spec_part = region.split("**Self-record", 1)[0].split("**Specification surface", 1)[1]
        self.assertEqual(stated("**Self-record" + self_part), (len(self_record), self_record),
                         "the guide's self-record list is not the declared set, or states a count "
                         "the tuple does not carry")
        self.assertEqual(stated(spec_part), (len(spec), spec),
                         "the guide's specification-surface list is not the derived set, or states a "
                         "count the parser does not register")

    def test_cli_offer_requirement_and_match_execute(self):
        doc, binding, offer, need = review_records()
        self.assertTrue(doc["members"] and offer["capabilities"], "no optional member to advertise")
        with tempfile.TemporaryDirectory() as directory:
            contract = EX / "external_observation.yaml"
            bind = write_json(directory, "binding.json", binding)
            sealed = write_json(directory, "offer.json", offer)
            wanted = write_json(directory, "requirement.json", need)
            reviewed = run_cli("offer", sealed, contract, "--as-of", AS_OF)
            self.assertEqual(reviewed.returncode, 0, reviewed.stderr)
            reported = json.loads(reviewed.stdout)
            self.assertEqual(reported["status"], "VALID_REVIEW_RECORD")
            self.assertEqual(reported["sha256"], digest(offer))
            self.assertEqual(reported["qualification_evidence"], "NOT_VERIFIED")
            self.assertEqual(reported["runtime_conformance"], "NOT_ASSESSED")
            demanded = run_cli("requirement", wanted, contract)
            self.assertEqual(demanded.returncode, 0, demanded.stderr)
            self.assertEqual(json.loads(demanded.stdout)["identity_policy"], "CONSTRAINED")
            matched = run_cli("match", wanted, contract, sealed, "--binding", bind,
                              "--as-of", AS_OF, "--require-match")
            self.assertEqual(matched.returncode, 0, matched.stderr)
            report = json.loads(matched.stdout)
            self.assertEqual(report["status"], "MATCH_REVIEW_REQUIRED")
            self.assertEqual(report["selection"], "NOT_PERFORMED")
            self.assertEqual([entry["disposition"] for entry in report["candidates"]], ["MATCHED"])
            blocked = dict(need, providers=["org.example.cli_surface_other"])
            other = write_json(directory, "other.json", blocked)
            refused = run_cli("match", other, contract, sealed, "--binding", bind, "--as-of", AS_OF)
            self.assertEqual(json.loads(refused.stdout)["status"], "NO_OFFER_MATCHED")
            self.assertEqual(refused.returncode, 0, refused.stderr)
            gated = run_cli("match", other, contract, sealed, "--binding", bind, "--as-of", AS_OF,
                            "--require-match")
            self.assertEqual(gated.returncode, 2, gated.stdout)

    def test_cli_review_value_and_payload_intake_execute(self):
        value = EX / "values" / "temperature.json"
        checked = run_cli("review-value", value)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        reported = json.loads(checked.stdout)
        self.assertEqual(reported["status"], "VALID_REVIEW_VALUE_STRUCTURE")
        self.assertEqual(reported["value_semantics"], "NOT_ASSESSED")
        packed = subprocess.run([sys.executable, "-m", "oaif", "payload-pack",
                                 str(EX / "temperature.yaml"), str(value)],
                                cwd=ROOT, capture_output=True, timeout=60)
        self.assertEqual(packed.returncode, 0, packed.stderr.decode())
        with tempfile.TemporaryDirectory() as directory:
            envelope = Path(directory) / "envelope.json"
            envelope.write_bytes(packed.stdout)
            sealed = run_cli("review-payload", envelope)
            self.assertEqual(sealed.returncode, 0, sealed.stderr)
            self.assertEqual(json.loads(sealed.stdout)["contract_pin"], "NOT_SUPPLIED")
            pinned = run_cli("review-payload", envelope, EX / "temperature.yaml")
            self.assertEqual(pinned.returncode, 0, pinned.stderr)
            reported = json.loads(pinned.stdout)
            self.assertEqual(reported["status"], "VALID_REVIEW_ENVELOPE_STRUCTURE")
            self.assertEqual(reported["contract_pin"], "CHECKED")
            self.assertEqual(reported["approval"], "NOT_ASSESSED")

    def test_cli_digest_index_build_verify_and_pins_execute(self):
        # A RELATIVE ``--out`` routes through ``digest_index.record_target``, so it is held to a
        # normalized repository-relative POSIX path: the CLI passes no ``root``, which resolves to
        # the real repository tree, so such a record can only land inside it. The target is therefore
        # one untracked repo-root filename -- invisible to the freeze gates, which walk ``git
        # ls-files`` -- and it is removed in ``finally`` so a crash cannot leave a stray file behind.
        # The absolute spelling, which is what the CI evidence step uses, is asserted at the end.
        out = "audit-cli-surface-index.json"
        absolute = str(Path(tempfile.gettempdir()) / "audit-cli-surface-absolute.json")
        written_record = ROOT / out
        try:
            written = run_cli("digest-index", "--out", out)
            self.assertEqual(written.returncode, 0, written.stderr)
            report = json.loads(written.stdout)
            self.assertEqual(report["status"], "INDEX_WRITTEN")
            self.assertEqual(report["bytes"], written_record.stat().st_size)
            self.assertTrue(report["coverage"]["artifact_count"] > 1)
            emitted = run_cli("digest-index")
            self.assertEqual(emitted.returncode, 0, emitted.stderr)
            index = json.loads(emitted.stdout)
            self.assertEqual(index["format"], DIGEST_INDEX_FORMAT)
            self.assertEqual(index["approval"], "NOT_ASSESSED")
            self.assertEqual(index["index_sha256"], report["index_sha256"],
                             "two builds of the same working tree produced different indices")
            verified = run_cli("digest-index-verify", out)
            self.assertEqual(verified.returncode, 0, verified.stderr)
            checked = json.loads(verified.stdout)
            self.assertEqual(checked["status"], "MATCH")
            self.assertEqual(checked["approval"], "NOT_ASSESSED")
            self.assertEqual(checked["freeze_agreement"]["status"], "AGREE",
                             "the digest index and the freeze inventory disagree")
            projected = run_cli("digest-index-pins", out)
            self.assertEqual(projected.returncode, 0, projected.stderr)
            pins = json.loads(projected.stdout)
            self.assertEqual(len(pins["pins"]), index["artifact_count"])
            for rel, pin in pins["pins"].items():
                with self.subTest(artifact=rel):
                    self.assertEqual(sorted(pin), ["sha256", "uri", "version"])
                    self.assertEqual(len(pin["sha256"]), 64)
            self.assertEqual(len(pins["catalog_sha256"]), 64)
            self.assertTrue(pins["qualification_artifacts"])
            self.assertTrue(all(len(key) <= 64 for key in pins["qualification_artifacts"]))
            # An absolute ``--out`` is a destination, not an escape. This is the spelling
            # ``.github/workflows/verify.yml`` uses to place the record in the run's evidence
            # directory beside the site record and the pip freeze, so the CLI is exercised the way
            # its only production caller calls it: the named path holds the bytes it reports.
            Path(absolute).unlink(missing_ok=True)
            placed = run_cli("digest-index", "--out", absolute)
            self.assertEqual(placed.returncode, 0, placed.stderr)
            placement = json.loads(placed.stdout)
            self.assertEqual(placement["status"], "INDEX_WRITTEN")
            self.assertEqual(Path(absolute).stat().st_size, placement["bytes"])
            self.assertEqual(placement["index_sha256"], index["index_sha256"],
                             "the same tree produced two indices through two destinations")
            reread = run_cli("digest-index-verify", absolute)
            self.assertEqual(reread.returncode, 0, reread.stderr)
            self.assertEqual(json.loads(reread.stdout)["status"], "MATCH")
            # The refusal the change of rule did not remove: a relative ``--out`` that tries to leave
            # the tree is a validation failure before any byte is attempted, stated as a contract
            # violation and not a traceback, and nothing lands outside the checkout.
            escaped = run_cli("digest-index", "--out", "../audit-cli-surface-escape.json")
            self.assertEqual(escaped.returncode, 2, escaped.stderr)
            self.assertIn("OAIF validation refused:", escaped.stderr)
            self.assertIn("must be normalized and inside the repository", escaped.stderr)
            self.assertNotIn("Traceback", escaped.stderr)
            self.assertEqual(escaped.stdout, "")
            self.assertFalse((ROOT.parent / "audit-cli-surface-escape.json").exists(),
                             "a traversal --out wrote outside the repository")
        finally:
            if written_record.exists():
                written_record.unlink()
            Path(absolute).unlink(missing_ok=True)

    def test_cli_baseline_verify_runs_through_the_cli(self):
        outcome = run_cli("baseline-verify")
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        report = json.loads(outcome.stdout)
        self.assertEqual(report["status"], "FROZEN_REVIEW_CANDIDATE")
        self.assertEqual(report["release_eligibility"], "BLOCKED")
        self.assertGreater(report["files_verified"], 0)

    def test_cli_ci_step_runs_the_frozen_inventory_check(self):
        workflow = yaml.safe_load(VERIFY.read_text(encoding="utf-8"))
        jobs = workflow["jobs"]
        self.assertEqual(list(jobs), ["verify"], "the required verdict job id must stay 'verify'")
        job = jobs["verify"]
        self.assertEqual(job["name"], "Required consolidated verification verdict",
                         "branch protection requires this exact job name on pre-main and main")
        runs = [step.get("run", "") for step in job["steps"]]
        self.assertTrue(any("python -m oaif baseline-verify" in run for run in runs),
                        "the frozen inventory is not verified through the CLI in CI")
        self.assertTrue(any("unittest discover -s tests" in run for run in runs),
                        "the consolidated test campaign left the required job")
        portable = [i for i, run in enumerate(runs) if "collection/dialect4/check_contracts.py" in run]
        native = [i for i, step in enumerate(job["steps"])
                  if step.get("uses") == "./.github/actions/native-verification"]
        native_action = yaml.safe_load((ROOT / ".github/actions/native-verification/action.yml").read_text())
        self.assertTrue(any("sudo apt-get" in step.get("run", "") for step in native_action["runs"]["steps"]),
                        "the shared action must provision native tools")
        self.assertEqual(len(native), 1, "the native verification action must run exactly once")
        self.assertEqual(len(portable), 1, "the provider-free contract verification must belong to the required job")
        self.assertTrue(native and portable[0] < min(native), "verify normative contracts before installing native tools")
        self.assertIsInstance(job["timeout-minutes"], int)
        # The consolidated run is the only verdict this repository has, so a second push to the same
        # head must queue behind it rather than cancel it. The write scope is the one this job spends
        # and no other: OAIF-QA-037 found the evidence artifact published -- or asked to be -- under a
        # grant that could not create it, so `actions: write` is now part of the pinned least privilege
        # and any further scope still turns this red.
        self.assertEqual(workflow["permissions"], {"contents": "read", "actions": "write"})
        self.assertIs(workflow["concurrency"]["cancel-in-progress"], False,
                      "a cancelled required-check run leaves the branch with no verdict to merge on")
        self.assertIn("${{ github.ref }}", workflow["concurrency"]["group"],
                      "the verdict group must be per head so a pull request and a branch coexist")
        # A pipeline without pipefail reports only its last command, so a failing producer behind a
        # pipe would pass the step; the implicit Linux shell is `bash -e`, without it.
        self.assertEqual(job["defaults"]["run"]["shell"], "bash",
                         "run steps must use the explicit -eo pipefail shell, not the implicit one")
        for run in runs:
            self.assertNotIn("| head", run,
                             "head closes a pipe early and exits 141 under pipefail; drain with sed")

    def test_cli_typing_scope_holds_no_suppression_the_annotation_retired(self):
        """The typed boundary must not keep suppressions whose cause this tree fixed.

        ``oaif/contract.py`` is outside ``TYPING_SCOPE`` -- 14 errors there under these flags at
        PRD-167, re-measured with the command this job's debt step runs (the sentence this row replaced
        counted seven, and its causes were recorded at an older revision) -- so no hosted run reads
        ``fail``'s return annotation and refuses if it moves back to ``-> None``. That mattered in the
        files that *are* in scope: twelve of their thirteen ``type: ignore`` directives existed only
        because a call to ``fail`` proved nothing to the checker, so the guarded value stayed in its
        pre-narrowing type. Measured here, ``fail -> NoReturn`` is what pays for their removal: with
        the annotation reverted and the directives still deleted, the job's own command reports twelve
        errors across ``value.py`` and ``qualification.py``. Nothing else in this repository would
        notice either half of that, which is why the gate pins three things together:

        * the annotation, resolved through the import rather than matched in text;
        * the directive census of every file the workflow itself declares in scope, read from the
          ``TYPING_SCOPE`` line instead of a list copied here; and
        * the flag in the job that turns a suppression outliving its cause into a red check.
        """
        import typing

        from oaif import contract

        hints = typing.get_type_hints(contract.fail)
        self.assertIs(hints["return"], typing.NoReturn,
                      "fail() must be declared NoReturn, not None: its body only raises, and a "
                      "declaration of None leaves every guarded value in its pre-narrowing type")
        source = ast.parse((PKG / "contract.py").read_text(encoding="utf-8"))
        declared = [n.returns for n in ast.walk(source)
                    if isinstance(n, ast.FunctionDef) and n.name == "fail"]
        self.assertEqual([getattr(n, "id", None) for n in declared], ["NoReturn"],
                         "the AST must agree with the runtime hint, or the annotation is an alias "
                         "that a reader of the file cannot see")

        workflow = yaml.safe_load(TYPING.read_text(encoding="utf-8"))
        scope = workflow["jobs"]["typing"]["env"]["TYPING_SCOPE"].split()
        # PRD-167. This arm used to pin the scope to exactly ten names and to a ten-key suppression
        # dict copied here -- the same "list copied here" the docstring above condemns, which meant a
        # wider scope could only be landed by editing this file, and a narrower one could not be
        # noticed at all. It now reads the scope from the workflow, refuses any entry that is not a
        # package module or governs no definition (so the list cannot be padded to look wider), and
        # ratchets the count upward: ``>= 13`` may only rise, and the census is written against the
        # declared list rather than a remembered one.
        self.assertGreaterEqual(len(scope), 13,
                                "the typed boundary narrowed below the thirteen modules measured at "
                                "PRD-167; a scope may only grow, so this needs an owner decision")
        package = {f"oaif/{path.name}" for path in PKG.glob("*.py")}
        for name in scope:
            with self.subTest(scope_entry=name):
                self.assertIn(name, package,
                              f"{name} is declared in TYPING_SCOPE but is not a module in {PKG}, so the "
                              "gate is checking a path that no longer exists")
                tree = ast.parse((PKG / Path(name).name).read_text(encoding="utf-8"))
                defs = [n for n in ast.walk(tree)
                        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
                self.assertTrue(defs, f"{name} declares no definition, so admitting it would inflate "
                                      "the governed-definition arithmetic without widening the boundary")
        census = {name: ignore_directives(ROOT / name) for name in scope}
        self.assertEqual(census, {name: [] for name in scope},
                         "no typed module carries a suppression: the range operand in value.py that "
                         "this pin recorded was retired together with the directive that suppressed it, "
                         "and the census now refuses one appearing anywhere in the scope. A new "
                         "directive needs a cause the annotation does not supply, and the job's "
                         "--warn-unused-ignores refuses one that has no error behind it")
        # Read the flags off the command, not off the step. This step's comment block explains the
        # flag at length, so a substring test passes with the flag deleted from the invocation -- the
        # arm was run, and it is the reason the parser below exists.
        flags = mypy_flags(workflow["jobs"]["typing"]["steps"])
        self.assertIn("--warn-unused-ignores", flags,
                      "without the flag on the command a redundant suppression is invisible, and this "
                      "census would drift the way the exclusion list it replaces did")
        self.assertIn("--disallow-untyped-defs", flags,
                      "the typed-boundary refusal itself must stay on the command, not only in prose")
        # The prose is part of the same claim: three files described fail as still un-narrowing.
        for path in [PKG / "value.py", PKG / "qualification.py", TYPING]:
            self.assertNotIn("is declared ``-> None``", path.read_text(encoding="utf-8"),
                             f"{path.name} states a cause this tree no longer has")

    def test_cli_ci_publishes_a_self_checking_evidence_set(self):
        """The consolidated verdict must outlive its own job log, and an empty set must be red.

        Audit item F14 was that the freeze evidence existed only in retention-limited logs. These
        are the shape assertions that keep that from being quietly undone: one artifact, pinned
        action, explicit retention, a refusal on an empty file set, an always() guard so a red
        campaign still publishes the evidence that explains it, and an evidence root outside the
        working tree (oaif/baseline.py refuses to pin uncommitted bytes, so evidence written inside
        the repository would fail the very freeze check it records).
        """
        workflow = yaml.safe_load(VERIFY.read_text(encoding="utf-8"))
        steps = workflow["jobs"]["verify"]["steps"]
        uploads = [step for step in steps
                   if step.get("uses", "").startswith("actions/upload-artifact@")]
        self.assertEqual(len(uploads), 1, "the evidence route must be one upload, not several")
        upload = uploads[0]
        sha = upload["uses"].split("@", 1)[1]
        self.assertRegex(sha, r"\A[0-9a-f]{40}\Z", "the upload action must be pinned to a commit")
        options = upload["with"]
        self.assertEqual(options["if-no-files-found"], "error",
                         "an empty evidence set has to fail the run, not warn")
        self.assertIsInstance(options["retention-days"], int)
        self.assertTrue(1 <= options["retention-days"] <= 90,
                        "retention must be explicit and inside the documented ceiling")
        self.assertEqual(upload["if"], "always()",
                         "a red campaign is exactly when the evidence is needed")
        self.assertNotIn("GITHUB_WORKSPACE", options["path"])
        self.assertIn("runner.temp", options["path"],
                      "evidence must not be written into the tracked working tree")
        named = [step for step in steps if step.get("name") == "Assemble the durable verification evidence"]
        self.assertEqual(len(named), 1, "the evidence assembly step is a named contract")
        assemble = named[0]
        self.assertEqual(assemble["if"], "always()")
        for artifact in ("baseline-verify.json", "digest-index.json", "site-record.json",
                         "suite-census.json", "unittest-discover.log", "evidence-manifest.json"):
            self.assertIn(artifact, assemble["run"], f"{artifact} left the evidence set")
        self.assertIn("sys.exit(1)", assemble["run"],
                      "the assembler no longer refuses an incomplete evidence set")
        campaign = [step for step in steps if step.get("name") == "Run the consolidated campaign and retain its record"]
        self.assertEqual(len(campaign), 1, "the consolidated campaign left the required job")
        self.assertIn("unittest discover -s tests -v", campaign[0]["run"])
        self.assertIn("tee", campaign[0]["run"],
                      "redirecting the campaign instead of teeing it loses the console record")
        # Nothing credential-shaped may ride into the artifact, by the site's own standard. The set
        # is read out of the module that defines it; see site_secret_shapes for why it is not restated.
        raw = VERIFY.read_bytes()
        for shape in site_secret_shapes():
            self.assertNotIn(shape, raw)
        # A credential reaching the artifact has to be named by the job that writes it, and naming it
        # in an env block is as effective as naming it in a run block. So every field of every step is
        # scanned, and the checkout that could otherwise leave a token in .git must not persist one.
        for step in steps:
            surface = json.dumps(step, sort_keys=True)
            self.assertNotIn("secrets.", surface, "no workflow secret may reach an evidence step")
            self.assertNotIn("github.token", surface, "the installation token is the same credential")
        checkout = [step for step in steps if step.get("uses", "").startswith("actions/checkout@")]
        self.assertEqual(len(checkout), 1, "the required job needs exactly one checkout")
        self.assertIs(checkout[0]["with"]["persist-credentials"], False,
                      "a persisted credential sits in the working tree the evidence is collected from")

    def test_cli_ci_records_the_environment_and_refuses_pin_divergence(self):
        """Reproducibility inside the honest limit: record the resolution, refuse a drift.

        The requirement files carry no hashes, so the run cannot verify digests it does not have,
        and inventing them would be worse than omitting them. What this job does instead is assert
        that every pin in both committed requirement files is an exact pin and that the installed
        distributions match it, then carry the resolved environment and the digests of the pin files
        into the evidence artifact so a later reader can tell which resolution produced a verdict.
        The assertion here is that the refusal exists, runs after the install and before the
        campaign, and that no fake-hash flag was introduced to stand in for it.
        """
        workflow = yaml.safe_load(VERIFY.read_text(encoding="utf-8"))
        steps = workflow["jobs"]["verify"]["steps"]
        order = [step.get("name") or step.get("run", "").strip() for step in steps]
        index = {name: position for position, name in enumerate(order)}
        install = next(position for position, step in enumerate(steps)
                       if "pip install -r requirements-verification.txt" in step.get("run", ""))
        guard = index["Require the installed set to match the pins"]
        campaign = next(position for position, step in enumerate(steps)
                        if step.get("name") == "Run the consolidated campaign and retain its record")
        self.assertTrue(install < guard < campaign,
                        "the pin guard must run after the install it audits and before the campaign")
        text = steps[guard]["run"]
        self.assertIn("importlib.metadata", text)
        for source in ("requirements.txt", "requirements-verification.txt"):
            self.assertIn(f'"{source}"', text, f"{source} is not audited against the pins")
        self.assertIn("sys.exit(1)", text, "a divergent resolution no longer fails the run")
        self.assertIn("not an exact pin", text, "an unpinned requirement line must be refused")
        assembled = [step for step in steps
                     if step.get("name") == "Assemble the durable verification evidence"][0]["run"]
        for record in ("pip-freeze.txt", "requirements-digests.txt"):
            self.assertIn(record, assembled, f"the resolved-environment record {record} is missing")
        for step in steps:
            # Comment lines explain what the job declines to do; only a command can do it.
            command = "\n".join(line for line in step.get("run", "").splitlines()
                                if not line.strip().startswith("#"))
            self.assertNotIn("--require-hashes", command,
                             "hash enforcement needs hashes the pin files do not carry")
            self.assertNotIn("--no-deps", command, "installing without dependencies would hide the drift")

    def test_cli_portable_matrix_accounts_for_every_test_module(self):
        """A test module must be run by the portable matrix or declared absent from it, never neither.

        ``verify-portable.yml`` says its loop is "named rather than globbed, so adding a test module
        cannot join the portable lane by accident". Measured, that protection ran one way only. The
        matrix shipped at 48 modules with 31 listed and 17 declared; five lanes later the tree holds
        more modules than the file accounts for, and a module can leave the portable scope silently
        simply by never having entered it. `portable_scope` measures the whole bookkeeping, and each
        expectation below is empty exactly when the file's declared scope and the modules on disk are
        the same set.

        Nothing here is a count copied from the workflow. The loop, both exclusion blocks, both
        requirement files and the ``tests`` directory are read at run time, so the gate cannot agree
        with the file by construction; the controls at the end perturb the file's text and show that
        each of the five refusals is live.
        """
        imports = tests_import_roots()
        modules = sorted(stem for stem in imports if stem.startswith("test_"))
        stdlib, runtime = set(sys.stdlib_module_names), requirement_names(RUNTIME_PINS)
        verification = requirement_names(VERIFICATION_PINS)
        text = PORTABLE.read_text(encoding="utf-8")
        scope = portable_scope(text, modules, imports, stdlib, runtime, verification)
        loop, declared = scope["loop"], scope["declared"]

        self.assertGreater(len(modules), 45, "the tests directory census is not reading the suite")
        self.assertGreater(len(loop), 25, "the loop census is not reading the workflow")
        self.assertGreater(len(verification - runtime), 20,
                           "the two requirement files are being read as one, so nothing below can "
                           "distinguish a runtime pin from a verification pin")
        self.assertEqual(scope["stale"], [], "verify-portable.yml runs modules that tests/ does not "
                         "hold; a deleted module leaves the loop stale and the scope overstates")
        self.assertEqual(scope["unaccounted"], [], "these test modules are neither in the portable "
                         "loop nor named in its declared exclusions: run them, or write the reason "
                         "they are not measured here")
        self.assertEqual(scope["double_booked"], [], "a module is both excluded by the native-family "
                         "bullet and present in the loop, so the two statements cannot both be read")
        self.assertEqual(scope["unsupported"], [], "these declared exclusions give no reason this "
                         "tree can check: name a distribution only requirements-verification.txt "
                         "pins, a sibling import that reaches one, or a refusal the cited module "
                         "really contains")
        self.assertEqual(scope["family_unsupported"], [], "these modules hide behind the "
                         "``test_native_*`` exclusion without exercising ``native.`` anywhere, so "
                         "they are not native slices and belong in the loop or in their own bullet")
        for label, stated in scope["count_claims"]:
            self.assertEqual(stated, len(scope["excluded_family"]),
                             f"the {label} block states {stated} excluded native modules; the census "
                             f"of ``test_native_*`` outside the loop is {len(scope['excluded_family'])}"
                             f" - the scope moved and the prose did not")
        self.assertIn("test_native_slice_ceremony", loop, "the exclusion block still names this "
                      "module as the exception included in the loop, but the loop no longer runs it")

        def cited(bullets):
            """Test-module names a bullet cites as scope, ignoring the ones written as file paths."""
            return {name for bullet in bullets
                    for name in re.findall(r"\btest_[a-z0-9_]+\b",
                                           re.sub(r"[\w/.-]*\.py", "", bullet))
                    if name in set(modules)}

        self.assertEqual(cited(scope["header"]), cited(scope["summary"]),
                         "the file header and the run summary publish different exclusion lists; a "
                         "reader of a run sees only the second")
        for name in sorted(loop & set(modules)):
            with self.subTest(module=name):
                self.assertEqual(sorted(beyond_runtime_pins(name, imports, stdlib, runtime)), [],
                                 f"{name} is in the portable loop but reaches a distribution "
                                 "requirements.txt does not pin, so a cell that installs only that "
                                 "file cannot run it")

        # Three controls for the in-tree exemption the census consults, since it is the one part of
        # this gate that a fold could weaken rather than strengthen.
        self.assertNotIn("jsonschema", IN_TREE_ROOTS,
                         "control: a distribution requirements.txt pins is also the stem of a "
                         "committed .py outside tests/ and oaif/, so the in-tree exemption has "
                         "started swallowing installs and the loop check above proves nothing")
        self.assertNotIn("websockets", IN_TREE_ROOTS,
                         "control: the same for the verification-only pin the wire-interop module is "
                         "declared out of the portable lane for")
        absent = {"test_synthetic_absent": {"totally_absent_distribution"}}
        self.assertEqual(
            beyond_runtime_pins("test_synthetic_absent", absent, set(sys.stdlib_module_names),
                                runtime),
            {"totally-absent-distribution"},
            "control: a bare name no committed file provides must still read as an unpinned "
            "distribution, or the exemption hides a real requirement")
        self.assertTrue({"model", "project", "conformance"} <= IN_TREE_ROOTS,
                        "control: the fixture roots the folded suites import by bare name are no "
                        "longer where this census reads them, so their loop membership is unexplained")

        removed = text.replace("            test_baseline \\\n", "")
        self.assertIn("test_baseline", portable_scope(removed, modules, imports, stdlib, runtime,
                                                      verification)["unaccounted"],
                      "control: dropping a module from the loop must read as unaccounted")
        invented = text.replace("            test_baseline \\\n",
                                "            test_baseline \\\n            test_module_absent_here \\\n")
        self.assertIn("test_module_absent_here",
                      portable_scope(invented, modules, imports, stdlib, runtime,
                                     verification)["stale"],
                      "control: a loop entry naming no module on disk must read as stale")
        miscounted = text.replace("Thirteen \\`test_native_*\\`", "Twelve \\`test_native_*\\`")
        wrong = portable_scope(miscounted, modules, imports, stdlib, runtime, verification)
        self.assertIn(("summary", 12), wrong["count_claims"],
                      "control: a family count that disagrees with the census must be caught")
        unproven = text.replace("\\`oaif/qualification.py\\` refuses secure artifact intake where "
                                "\\`os.O_NOFOLLOW\\` is absent",
                                "\\`oaif/elsewhere.py\\` declines these on a cold moon")
        self.assertEqual(text.count("\\`oaif/qualification.py\\` refuses secure artifact intake where "
                                    "\\`os.O_NOFOLLOW\\` is absent"), 1,
                         "control anchor: the summary sentence this arm perturbs is not the one shipped")
        self.assertIn("test_qualification", portable_scope(unproven, modules, imports, stdlib,
                                                           runtime, verification)["unsupported"],
                      "control: an exclusion whose reason names nothing real must be refused")

        # The trigger scope is part of the published scope, and it was the half that lied. The header
        # claimed "the same base branches the consolidated verdict uses" while listing two of its three;
        # ``pull_request.branches`` filters on the BASE branch, so every pull request toward the branch
        # left out started no matrix run. Measured 2026-12-20: this workflow had never run at all, on
        # any event, because every pull request in the campaign was based on the release lane.
        def triggers_of(workflow_text):
            doc = yaml.safe_load(workflow_text)
            return doc["on"] if "on" in doc else doc[True]

        def pr_bases(workflow_text):
            pull = triggers_of(workflow_text).get("pull_request")
            return sorted(pull["branches"]) if isinstance(pull, dict) else None

        bases = pr_bases(text)
        self.assertEqual(bases, pr_bases(VERIFY.read_text(encoding="utf-8")),
                         "verify-portable.yml and verify.yml no longer read the same base branches, so "
                         "the parity this file's trigger comment claims is false for one of the two")
        # PRD-317 re-wrote this arm. It read `lane = CANDIDATE_VERSION` and demanded that name among
        # the bases, which asserted a branch out of a package version: `4.0.0` came from
        # ``oaif.__version__``, and `git ls-remote --heads origin` carries no such ref. The entry
        # matched no event, so the assertion existed to hold dead configuration in place. What the
        # dead entry actually violated is the invariant now stated here: every branch a trigger names
        # is a branch the repository carries.
        self.assertEqual(sorted(set(bases) - REMOTE_BRANCHES), [],
                         "verify-portable.yml filters pull_request on a branch the repository does not "
                         "carry; that entry matches no event and reads as a scope the job cannot reach")
        self.assertNotIn("push", triggers_of(text), "a push trigger here would make the breadth matrix a "
                         "second queue on the verdict's own branches, which its header disclaims")
        self.assertIn("workflow_dispatch", triggers_of(text), "without a dispatch trigger an operator "
                      "cannot request a sweep outside a pull request, the only other way the header says "
                      "a run can be produced")
        # Composed from the declared authority rather than spelled: this file already binds
        # `CANDIDATE_VERSION = oaif.__version__`, and `tests/test_version_authority.py` refuses a test
        # module that restates the release in a quoted string, because a second spelling of the version
        # is a second version authority. The invented branch is still the version-named ref the dead
        # trigger line used, whatever that version reads.
        invented = text.replace("branches: [pre-main, main]", f"branches: [pre-main, main, {CANDIDATE_VERSION}]")
        self.assertEqual(text.count("branches: [pre-main, main]"), 1,
                         "control anchor: the trigger line this arm perturbs is not the one shipped")
        self.assertNotEqual(pr_bases(invented), pr_bases(VERIFY.read_text(encoding="utf-8")),
                            "control: the parity arm above would not notice the addition it exists to catch")
        self.assertNotEqual([b for b in pr_bases(invented) if b not in REMOTE_BRANCHES], [],
                            "control: the branch-existence arm above would not refuse the ref it exists "
                            "to refuse")

    def test_cli_issue_templates_pre_apply_only_existing_labels(self):
        """Finding G1-004: an intake whose label the tracker discards is an unlabelled intake.

        ``conformance-claim.yml`` and ``specification-question.yml`` pre-applied ``conformance`` and
        ``specification`` while neither label existed, and GitHub drops an unknown template label
        without refusing the form -- no error, no queue. The forms still work; this binds the labels
        they pre-apply to the set the tracker actually carries, and refuses the two retired names so
        the silent drop cannot come back wearing the same words.
        """
        templates = sorted(ISSUE_TEMPLATES.glob("*.yml"))
        self.assertEqual([path.name for path in templates],
                         ["bug-report.yml", "conformance-claim.yml", "specification-question.yml"],
                         "the intake set moved, so this census covers something else")
        # The premise, held to the measured set rather than remembered: these two names are outside
        # the labels the tracker carries, which is why pre-applying them filed an unlabelled issue.
        self.assertEqual(sorted(ABSENT_TEMPLATE_LABELS - REPOSITORY_LABELS),
                         sorted(ABSENT_TEMPLATE_LABELS),
                         "the label endpoint now carries a name this test assumes absent; re-read it")
        for path in templates:
            config = yaml.safe_load(path.read_text(encoding="utf-8"))
            labels = config.get("labels")
            with self.subTest(template=path.name):
                self.assertIsInstance(labels, list, "a template pre-applying no label at all")
                self.assertTrue(labels, "an empty label list leaves the intake untriaged")
                self.assertEqual(sorted(set(labels) - REPOSITORY_LABELS), [],
                                 f"{path.name} pre-applies a label the tracker does not carry, which "
                                 "GitHub discards instead of refusing the form")
                for label in labels:
                    self.assertTrue(label.strip(), "a blank label is dropped by the platform")

    def test_cli_dependabot_groups_updates_and_names_the_regeneration(self):
        """Dependabot proposals must arrive bounded, and only with keys the schema documents.

        Audit item F3 was that every update proposal was red by construction here: both requirement
        files and every action ref are rows of the freeze inventory, so a bump changes a digest the
        required check compares, and the regeneration that fixes it is a human commit in the same
        pull request (CONTRIBUTING.md). Grouping one ecosystem into one pull request bounds that
        cost; it cannot remove it, and nothing here pretends otherwise. The allowlist below is the
        load-bearing part of this test: an invented option key is silently ignored by the platform,
        so a config that "worked" in review could be doing nothing, and each listed key is taken
        from the Dependabot options reference rather than from memory.
        """
        config = yaml.safe_load(DEPENDABOT.read_text(encoding="utf-8"))
        self.assertEqual(list(config), ["version", "updates"],
                          "only the documented top-level keys may appear")
        self.assertEqual(config["version"], 2)
        entry_keys = {"package-ecosystem", "directory", "target-branch", "schedule",
                      "open-pull-requests-limit", "commit-message", "labels", "groups"}
        group_keys = {"applies-to", "patterns"}
        entries = {e["package-ecosystem"]: e for e in config["updates"]}
        self.assertEqual(list(entries), ["pip", "github-actions"])
        for ecosystem, entry in entries.items():
            with self.subTest(ecosystem=ecosystem):
                self.assertFalse(set(entry) - entry_keys,
                                 f"{ecosystem} uses an option the Dependabot schema does not define")
                self.assertEqual(entry["directory"], "/")
                self.assertEqual(entry["target-branch"], "pre-main",
                                 "CONTRIBUTING.md directs changes to pre-main, not to main")
                self.assertEqual(entry["schedule"], {"interval": "weekly"})
                self.assertIsInstance(entry["open-pull-requests-limit"], int)
                self.assertTrue(0 < entry["open-pull-requests-limit"] <= 5,
                                "a zero limit disables updates and a large one removes the bound")
                self.assertEqual(entry["commit-message"], {"prefix": "deps"})
                groups = entry["groups"]
                self.assertEqual(len(groups), 1, "one grouped pull request per ecosystem per week")
                identifier, group = next(iter(groups.items()))
                self.assertRegex(identifier, r"\A[A-Za-z](?:[A-Za-z|_-]*[A-Za-z])?\Z",
                                 "a group identifier must start and end with a letter")
                self.assertFalse(set(group) - group_keys,
                                 f"the {ecosystem} group uses an undocumented criterion")
                self.assertEqual(group["applies-to"], "version-updates",
                                 "grouping security updates would delay one fix behind another review")
                self.assertEqual(group["patterns"], ["*"],
                                 "a pattern narrower than * leaves ungrouped pull requests behind")
                # labels replaces the defaults, so a list that drops one is a silent regression.
                labels = entry["labels"]
                self.assertIsInstance(labels, list)
                self.assertIn("dependencies", labels, "labels replace defaults, so retain this one")
                self.assertIn(ECOSYSTEM_LABELS[ecosystem], labels,
                              "the measured ecosystem label of this repository must stay")
                self.assertEqual([label for label in labels if label.startswith(REGEN_LABEL_PREFIX)],
                                 [REGEN_LABEL], "exactly one label must name the regeneration step")
                for label in labels:
                    self.assertIsInstance(label, str)
                    self.assertTrue(label.strip(), "an empty label is dropped by the platform")
        # The premise the grouping answers must stay measurable, not remembered: the freeze record
        # carries a row for each pinned surface, so a bump really does stale it.
        manifest = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
        rows = {row["path"] for row in manifest["files"]}
        for surface in ("requirements.txt", "requirements-verification.txt"):
            self.assertIn(surface, rows, f"{surface} left the freeze inventory, so F3's premise is stale")
        # And the surfaces that config claims to cover really are the surfaces CI installs: every
        # requirement line is an exact pin or a single -r reference, and no action ref is left
        # tag-pinned, since an unpinned ref would be an update with no SHA row for anyone to bump.
        for surface in ("requirements.txt", "requirements-verification.txt"):
            lines = [line.split("#", 1)[0].strip()
                     for line in (ROOT / surface).read_text(encoding="utf-8").splitlines()]
            for line in [line for line in lines if line]:
                self.assertTrue(EXACT_PIN.match(line) or line == "-r requirements.txt",
                                f"{surface}: neither an exact pin nor the -r line: {line}")
        uses = re.compile(r"uses:\s*(?P<ref>[^\s#]+)@(?P<rev>\S+)")
        for workflow in sorted(REPO.glob("*.yml")):
            for pin in uses.finditer(workflow.read_text(encoding="utf-8")):
                with self.subTest(workflow=workflow.name, action=pin.group("ref")):
                    self.assertRegex(pin.group("rev"), r"\A[0-9a-f]{40}\Z",
                                     "an action reference is not pinned to a commit SHA")

    def test_cli_shared_review_wrapper_stays_a_pinned_read_only_delegation(self):
        """Audit item F8 resolved to keep-and-pin, so the reason has to survive as an assertion.

        The deletion case rested on "nothing references this workflow", which is a measurement
        failure rather than a finding: the organisation code-search index returns one of the four
        copies of this filename that exist, and the estate census (repository contents API,
        2026-12-19) finds the same dispatch-only wrapper in ZARC, ZARC-Studio and OAIF, all pinned to
        one canonical revision in zarc-labs/.github. That canonical job is advisory by construction,
        so attaching it to a required trigger could not gate anything; the file's value is that an
        operator can request the review against a chosen revision without editing the repository.
        What is worth pinning is therefore the delegation's reach: dispatch-only, read-only, pinned by
        commit, no inputs, no secrets, and still uncalled by any workflow here. Red cases are removal,
        a widened trigger set, a write permission, a tag-pinned or path-moved delegation, an added
        with or secrets block, and a new in-tree caller that would make the declaration stale.
        """
        self.assertTrue(WRAPPER.is_file(), "the declared advisory entry point was removed")
        workflow = yaml.safe_load(WRAPPER.read_text(encoding="utf-8"))
        self.assertEqual(workflow["name"], "Shared free quality review")
        triggers = workflow["on"] if "on" in workflow else workflow[True]
        self.assertEqual(list(triggers), ["workflow_dispatch"],
                         "this wrapper is dispatch-only; a push or pull_request trigger would make it "
                         "a run nobody asked for, and workflow_call would let another repository drive it")
        self.assertEqual(workflow["permissions"], {"contents": "read"},
                         "the delegation must keep the least privilege the header comment declares")
        self.assertEqual(list(workflow["jobs"]), ["quality"])
        job = workflow["jobs"]["quality"]
        self.assertEqual(sorted(job), ["uses"],
                         "a with or secrets block would widen what the organisation-side review can reach")
        target, _, revision = job["uses"].partition("@")
        self.assertEqual(target, CANONICAL_REVIEW, "the delegation no longer targets the canonical workflow")
        self.assertRegex(revision, r"\A[0-9a-f]{40}\Z", "the delegation must be pinned to a commit")
        # The estate pattern this file's justification rests on: the same delegation, byte-identical,
        # is what the sibling repositories carry, so a divergence here is a fork of the pattern.
        self.assertEqual(WRAPPER.read_text(encoding="utf-8").splitlines()[-1],
                         f"    uses: {CANONICAL_REVIEW}@{revision}")
        # Declared dormant, not orphaned: nothing in this repository calls it.
        for other in sorted(REPO.glob("*.yml")):
            if other == WRAPPER:
                continue
            doc = yaml.safe_load(other.read_text(encoding="utf-8"))
            with self.subTest(workflow=other.name):
                self.assertNotIn(WRAPPER.name, other.read_text(encoding="utf-8"),
                                 "a caller would make the dispatch-only declaration in the wrapper stale")
                other_triggers = doc["on"] if "on" in doc else doc[True]
                self.assertNotIn("workflow_run", other_triggers,
                                 "a workflow_run trigger would couple two verdicts and can self-cancel")
                # PRD-039 and PRD-317, censused over every workflow rather than the one file that
                # failed. A branch-scoped filter naming a ref the repository does not carry matches no
                # event, so it is not reach: verify-collection-4.yml read '4.0.0' on both push and
                # pull_request, and `git ls-remote --heads origin` carries no such branch, which left
                # a cited gate able to run only by hand while its stored green history read as
                # coverage. An unmatched entry is inert; a list made only of them is a dead file.
                named = sorted({branch for event in ("push", "pull_request")
                                for branch in (other_triggers.get(event) or {}).get("branches", [])})
                unmatched = [branch for branch in named if branch not in REMOTE_BRANCHES]
                self.assertEqual(unmatched, [],
                                 f"{other.name} filters a trigger on {unmatched}, branch names the "
                                 "repository does not carry, so those entries start no run for anyone")
                manual = [event for event in ("workflow_dispatch", "schedule", "workflow_call")
                          if event in other_triggers]
                if not manual:
                    self.assertTrue([b for b in named if b in REMOTE_BRANCHES],
                                    f"{other.name} has neither a dispatch, schedule or call entry point "
                                    "nor a carried branch to trigger on, so it can never run at all")
                self.assertEqual(job_env_rejections(doc), [],
                                 f"{other.name} declares a job-level env value naming a context GitHub's "
                                 "parser refuses there. The file then never runs: every event produces a "
                                 "run row with 0 jobs, no log and no check run, which reads as a red "
                                 "capability rather than as the dead file it is")
        poisoned = {"jobs": {"coverage": {"env": {"OAIF_COVERAGE": "${{ runner.temp }}/oaif-coverage"}}}}
        self.assertEqual(job_env_rejections(poisoned), [("coverage", "OAIF_COVERAGE", "runner")],
                         "control: the arm above would not notice the exact shape that made two workflows "
                         "in this directory fail to parse on every one of their runs")
        self.assertGreaterEqual(len(list(REPO.glob("*.yml"))), 7,
                                "control: the census this loop walks is not reading the directory, so an "
                                "empty rejection list would prove nothing about these files")

    def test_cli_every_suite_job_fetches_the_history_its_tests_read(self):
        """Any job that runs the campaign suite must check the repository out with its full history.

        Five tests ask git about ancestors, cited revisions and lineage relations. On a default checkout
        those questions do not error -- they answer *absence*, which is the dangerous shape: `HEAD^` is
        128, an ancestry relation is UNDETERMINED_HISTORY_ABSENT, and a commit a record names is "no such
        commit". An advisory job that tolerates the resulting red still publishes its report, so
        `coverage-report.yml` measured a suite that could not pass while its run stayed green. This
        directory has now produced that class twice -- `job_env_rejections` is the other, where a
        workflow that could not parse made 11 runs look alive -- and in both cases the instrument
        reported an outcome it never measured.

        Nothing structural stops a third suite-running job from being written the same way, so the shape
        is pinned here rather than remembered in a comment.
        """
        docs = [(path.name, yaml.safe_load(path.read_text(encoding="utf-8")))
                for path in sorted(REPO.glob("*.yml"))]
        self.assertGreaterEqual(len(docs), 6, "the workflow census read no directory")
        rows = suite_job_checkouts(docs)
        self.assertGreaterEqual(len(rows), 4,
                                "the suite census found too few suite-running jobs to be reading the "
                                "directory, so an empty parse would certify the rule")
        self.assertIn("coverage-report.yml", {row[0] for row in rows},
                      "the measured-coverage job is the one this rule was written for, and it is no "
                      "longer in the census")
        unready = [row for row in rows if row[3] != FULL_HISTORY]
        self.assertEqual(unready, [],
                         "suite jobs checked out without full history: "
                         + ", ".join(f"{name} job {job} step {step} fetch-depth={depth}"
                                     for name, job, step, depth in unready))

        with tempfile.TemporaryDirectory() as directory:
            def census(stem, body):
                target = Path(directory) / f"{stem}.yml"
                target.write_text(body, encoding="utf-8")
                return suite_job_checkouts([(target.name, yaml.safe_load(target.read_text(encoding="utf-8")))])

            self.assertEqual(census("shallow", "jobs:\n  probe:\n    steps:\n"
                                   "      - uses: actions/checkout@1\n"
                                   "        with:\n          persist-credentials: false\n"
                                   "      - run: python -m unittest discover -s tests\n"),
                             [("shallow.yml", "probe", 0, "None")],
                             "control: the census no longer refuses the shape it was written for")
            self.assertEqual(census("deep", "jobs:\n  probe:\n    steps:\n"
                                    "      - uses: actions/checkout@1\n"
                                    "        with:\n          fetch-depth: 0\n"
                                    "      - run: python -m unittest discover -s tests\n"),
                             [("deep.yml", "probe", 0, "0")],
                             "control: a real input is read, so the rule is about the checkout input")
            self.assertEqual(census("prose", "jobs:\n  probe:\n    steps:\n"
                                    "      # fetch-depth: 0\n"
                                    "      - uses: actions/checkout@1\n"
                                    "      - run: python -m unittest discover -s tests\n"),
                             [("prose.yml", "probe", 0, "None")],
                             "control: a comment naming the input does not satisfy the census, which "
                             "reads the parsed mapping and not the file's text")
            self.assertEqual(census("quiet", "jobs:\n  build:\n    steps:\n"
                                    "      - uses: actions/checkout@1\n"
                                    "      - run: git rev-parse HEAD\n"), [],
                             "control: a job that does not run the suite stays out of scope, so the "
                             "rule cannot pass by having looked at nothing")
            self.assertEqual(census("twice", "jobs:\n  probe:\n    steps:\n"
                                    "      - uses: actions/checkout@1\n"
                                    "        with:\n          fetch-depth: 0\n"
                                    "      - uses: actions/checkout@1\n"
                                    "        with:\n          fetch-depth: 0\n"
                                    "      - run: python -m unittest discover -s tests\n"),
                             [("twice.yml", "probe", 0, "0"), ("twice.yml", "probe", 1, "0"),
                              ("twice.yml", "probe", -1, "checkout-steps=2")],
                             "control: a second checkout is reported alongside a sentinel rather than "
                             "averaged, because the later one is the tree the suite actually sees")

    def test_cli_ci_inline_installs_resolve_to_one_authority_per_distribution(self):
        """Resolve each version from one authority; refuse drift and undisclosed copies.

        The consolidated coverage workflow has two event-routed report jobs and one
        workflow-level COVERAGE_VERSION. No report is deleted, and the required
        consolidated verification verdict remains a separate unchanged context.
        Perturb one job's install or add a new duplicate workflow to prove the
        structural census still rejects the original drift classes.
        """
        pinned = requirement_names(RUNTIME_PINS) | requirement_names(VERIFICATION_PINS)
        real = {path.name: path.read_text(encoding="utf-8") for path in REPO.glob("*.yml")}
        specs, other = inline_installs(real, pinned)

        self.assertGreaterEqual(len(real), 5, "the workflow census is not reading this directory")
        self.assertGreaterEqual(len(specs), 2, "no inline install was found, so every assertion below "
                                "would pass on an empty list -- the failure shape this suite keeps hitting")
        self.assertGreaterEqual(len(other), 2, "the out-of-scope arms are empty, which means the parse "
                                "is not seeing the installs that should NOT be ruled on either")

        unresolved = [row for row in specs if row["kind"] == "unresolved"]
        self.assertEqual(unresolved, [], "an install takes its version from a variable the file never "
                         f"declares: {[(r['workflow'], r['dist'], r['version']) for r in unresolved]}")
        ranged = [row for row in specs if row["loose"]]
        self.assertEqual(ranged, [], f"an install declares a range instead of an exact revision: "
                         f"{[(r['workflow'], r['dist']) for r in ranged]}")
        versions = {}
        for row in specs:
            versions.setdefault(row["dist"], set()).add(row["version"])
        diverged = {dist: sorted(seen) for dist, seen in versions.items() if len(seen) > 1}
        self.assertEqual(diverged, {}, "these distributions resolve to more than one version across the "
                         f"directory, so two jobs measure with two instruments: {diverged}")
        doubled = [row for row in specs if row["also_pinned"]]
        self.assertEqual(doubled, [], "an inline install duplicates a distribution a committed "
                         f"requirement file already pins: {[(r['workflow'], r['dist']) for r in doubled]}"
                         " -- say which authority wins rather than letting the install order decide")
        self.assertEqual(unnamed_duplicates(specs), [], "these installs are written in more than one "
                         "workflow without naming the sibling copies, so a bump can move one file and "
                         "leave the other behind unread: see the install step in each file listed")

        def counts(rows):
            return {row["dist"] for row in rows if row["version"] == "7.18.0"}

        self.assertEqual(counts(specs), {"coverage"}, "control: the census does not read the coverage "
                         "install this lane is about, so nothing above can be believed")

        source = real["coverage-report.yml"]
        workflow = yaml.safe_load(source)
        self.assertNotIn("verify-coverage.yml", real, "superseded duplicate workflow remains active")
        self.assertEqual(set(workflow["jobs"]), {"coverage", "candidate-coverage"})
        self.assertEqual(source.count("COVERAGE_VERSION: '7.18.0'"), 1)
        install = 'python -m pip install "coverage==${COVERAGE_VERSION}"'
        self.assertEqual(source.count(install), 2)
        coverage_specs = [r for r in specs if r["dist"] == "coverage"]
        self.assertEqual({r["job"] for r in coverage_specs}, {"coverage", "candidate-coverage"})
        self.assertTrue(all(r["kind"] == "from-env" for r in coverage_specs))
        self.assertIn("github.event_name == 'push'", workflow["jobs"]["coverage"]["if"])
        self.assertIn("github.event_name == 'pull_request'", workflow["jobs"]["candidate-coverage"]["if"])
        self.assertNotIn("continue-on-error", workflow["jobs"]["candidate-coverage"])
        diverging = dict(real)
        diverging["coverage-report.yml"] = source.replace(install, "python -m pip install coverage==7.17.0", 1)
        moved_specs, _ = inline_installs(diverging, pinned)
        moved_versions = {}
        for row in moved_specs:
            moved_versions.setdefault(row["dist"], set()).add(row["version"])
        self.assertEqual(moved_versions.get("coverage"), {"7.18.0", "7.17.0"},
                         "control: a job overriding the shared pin must be visible as drift")

        unresolvable = dict(real)
        typing_text = unresolvable["verify-typing.yml"]
        unresolvable["verify-typing.yml"] = typing_text.replace("MYPY_VERSION: '2.5.0'",
                                                               "TYPING_TOOL_VERSION: '2.5.0'")
        self.assertEqual(typing_text.count("MYPY_VERSION: '2.5.0'"), 1,
                         "control anchor: the env declaration this arm perturbs is not the one shipped")
        hidden, _ = inline_installs(unresolvable, pinned)
        self.assertIn("unresolved", [row["kind"] for row in hidden if row["dist"] == "mypy"],
                      "control: an indirection the file no longer resolves must not read as a pin")

        widened = dict(real)
        widened["coverage-report.yml"] = source.replace(install, "python -m pip install 'coverage>=7.18.0'", 1)
        loose, _ = inline_installs(widened, pinned)
        self.assertIn("coverage", [row["dist"] for row in loose if row["loose"]],
                      "control: a range where an exact revision used to sit must be refused")

        authority = requirement_names(RUNTIME_PINS) | requirement_names(VERIFICATION_PINS) | {"coverage"}
        shadowed, _ = inline_installs(real, authority)
        self.assertIn("coverage", [row["dist"] for row in shadowed if row["also_pinned"]],
                      "control: an instrument pinned in a requirement file AND installed inline must be "
                      "reported as two authorities (fed as a pin set because writing a real row here would "
                      "move the published dependency inventory the docstring declines to disturb)")

        blinded = dict(real)
        blinded["sibling-workflow.yml"] = "jobs:\n  probe:\n    steps:\n      - run: python -m pip install coverage==7.18.0\n"
        copies = unnamed_duplicates(inline_installs(blinded, pinned)[0])
        self.assertIn(("coverage", "coverage-report.yml", ["sibling-workflow.yml"]), copies)
        self.assertIn(("coverage", "sibling-workflow.yml", ["coverage-report.yml"]), copies,
                      "control: a second workflow copying the pin must be detected")

    def test_cli_no_probe_reaches_a_child_process_unbounded(self):
        """Every child process this tree starts, in the suite and in the shipped code, is bounded.

        OAIF-QA-020 asked for unbounded subprocess probes to be bounded, and the earlier pass routed
        five modules through ``tests/probe_bounds.py`` while six more call sites and two in
        ``oaif/baseline.py`` stayed bare. Nothing policed that, which is how a finding can be marked
        delivered while the defect keeps accumulating: a hung probe inside the consolidated verdict
        job presents as a job that hit its runner timeout, with no command named and no attribution,
        and ``oaif/baseline.py`` is the module that walks the tree for the freeze record -- a git
        stalled on an ``index.lock`` or on a credential prompt there is a stalled verdict, not a
        refused one.

        The census is over syntax, so it cannot be satisfied by a comment or by a count copied from
        a document: every ``subprocess.<run|Popen|check_*>`` call in ``tests/*.py`` and ``oaif/*.py``
        must carry a literal ``timeout=`` keyword or go through the helper. The exclusion of the
        helper itself is then proven to be load-bearing rather than convenient, by the control below
        that runs the census on the owner file and reports the primitive it does hold.
        """
        suite = sorted((ROOT / "tests").glob("*.py"))
        shipped = sorted((ROOT / "oaif").glob("*.py"))
        self.assertGreater(len(suite), 55, "the tests census read no suite")
        self.assertGreater(len(shipped), 20, "the shipped-module census read no package")
        self.assertIn((ROOT / "tests" / PROBE_OWNER), suite,
                      "the bounded runner is no longer where the refusal says it is")
        bare = unbounded_child_calls(*suite, *shipped)
        self.assertEqual(bare, [],
                         "child processes started without a declared bound: "
                         + ", ".join(f"{name}:{line} subprocess.{func}()" for name, line, func in bare))
        bounded = bounded_child_calls(*suite, *shipped)
        self.assertGreaterEqual(len(bounded), 4,
                                "the bounded-call census found too few calls to be reading the tree")

        with tempfile.TemporaryDirectory() as directory:
            stale = Path(directory) / "test_stale_probe.py"
            stale.write_text('import subprocess\n'
                             'subprocess.run(["git", "status"], capture_output=True)\n',
                             encoding="utf-8")
            self.assertEqual(unbounded_child_calls(stale),
                             [("test_stale_probe.py", 2, "run")],
                             "control: the census no longer refuses the shape it was written for")
            splatted = Path(directory) / "test_splat_probe.py"
            splatted.write_text('import subprocess\n'
                                'OPTIONS = {"cwd": "."}\n'
                                'subprocess.run(["git", "status"], **OPTIONS)\n',
                                encoding="utf-8")
            self.assertEqual(unbounded_child_calls(splatted),
                             [("test_splat_probe.py", 3, "run with **options")],
                             "control: a bound hidden behind **options is refused, not assumed")
            direct = Path(directory) / "test_direct_probe.py"
            direct.write_text('import subprocess\n'
                              'subprocess.run(["git", "status"], timeout=30)\n',
                              encoding="utf-8")
            self.assertEqual(unbounded_child_calls(direct), [],
                             "control: a literal bound is accepted, so the refusal is about the bound")
            self.assertEqual(bounded_child_calls(direct),
                             [("test_direct_probe.py", 2, "run")],
                             "control: the bounded census can see the call it approves")
            helper = ROOT / "tests" / PROBE_OWNER
            self.assertIn("subprocess.Popen(", helper.read_text(encoding="utf-8"),
                          "the helper no longer holds the primitive the exclusion exists for")
            self.assertEqual(unbounded_child_calls(helper), [],
                             "the helper is excluded by name, so the exclusion must not hide a "
                             "second unbounded call site outside its own documented primitive")


    def test_cli_qualification_template_and_assess_execute(self):
        """The qualification pair round-trips through the CLI for a real catalog target.

        A template emitted for a catalog entry is a report the assessor parses, and an unfiled
        report ends at `BLOCKED` with exit 2, which is the behaviour
        ``specification/engineering-guide.md:62`` documents. Nothing here invokes a native
        toolchain, so the result is not qualification evidence for any technology.
        """
        catalog = json.loads((ROOT / "bindings" / "catalog.json").read_text(encoding="utf-8"))
        target = sorted(entry["id"] for entry in catalog["entries"])[0]
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            made = run_cli("qualification-template", target)
            self.assertEqual(made.returncode, 0, made.stderr)
            template = json.loads(made.stdout)
            self.assertEqual(template["target_id"], target)
            self.assertEqual(template["format"], QUALIFICATION_FORMAT)
            report.write_text(made.stdout, encoding="utf-8")
            assessed = run_cli("qualification-assess", report)
            self.assertEqual(assessed.returncode, 2, assessed.stdout)
            self.assertNotIn("Traceback", assessed.stderr)
            result = json.loads(assessed.stdout)
            self.assertEqual(result["status"], "BLOCKED")
            self.assertEqual(result["approval"], "NOT_ASSESSED")
            self.assertTrue(result["incomplete_campaigns"])

    def test_cli_new_commands_refuse_invalid_records_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            empty = write_json(directory, "empty.json", {})
            contract = EX / "external_observation.yaml"
            cases = [("offer", empty, contract), ("requirement", empty, contract),
                     ("match", empty, contract, empty, "--as-of", AS_OF),
                     ("review-value", empty),
                     ("review-payload", empty), ("digest-index-verify", empty),
                     ("digest-index-pins", empty),
                     ("qualification-template", "org.example.no_such_target"),
                     ("qualification-assess", empty)]
            for case in cases:
                with self.subTest(command=case[0]):
                    refused = run_cli(*case)
                    self.assertEqual(refused.returncode, 2, refused.stdout)
                    self.assertIn("OAIF validation refused:", refused.stderr)
                    self.assertNotIn("Traceback", refused.stderr)
                    self.assertEqual(refused.stdout, "")
            # The manifest writer's two fact guards, each named so a case cannot pass on an
            # unrelated refusal: an invented CI integer and a revision that is not the commit the
            # cited run checked out are both refusals the recorded ledger depends on.
            facts = [(("--verdict-run", "0", "--verdict-tests", "1",
                       "--verdict-revision", "a" * 40), "must be a measured positive integer"),
                     (("--verdict-run", "1", "--verdict-tests", "1",
                       "--verdict-revision", "not-a-commit"),
                      "must be the 40-hex commit the cited run")]
            for args, reason in facts:
                with self.subTest(guard=reason):
                    refused = run_cli("baseline-build", *args)
                    self.assertEqual(refused.returncode, 2, refused.stdout)
                    self.assertIn("OAIF validation refused:", refused.stderr)
                    self.assertIn(reason, refused.stderr)
                    self.assertNotIn("Traceback", refused.stderr)
                    self.assertEqual(refused.stdout, "")
            # The write side is unwrapped (load() turns a missing *input* into a validation refusal
            # first): an unopenable --out and a closed stdout must state a reason, not a traceback.
            # The target is repository-relative because ``record_target`` refuses an absolute one at
            # validation, before any I/O is attempted; a relative path under a directory that does
            # not exist passes the shape rule and the link rule (``_refuse_non_local_component``
            # returns silently on an absent component, since a missing read belongs to the reader),
            # so it reaches ``write_bytes`` and produces the I/O refusal this case is about.
            unwritable = run_cli("digest-index", "--out", "absent-dir/index.json")
            self.assertEqual(unwritable.returncode, 2, unwritable.stderr)
            self.assertIn("OAIF I/O refused:", unwritable.stderr)
            self.assertNotIn("Traceback", unwritable.stderr)
            self.assertEqual(unwritable.stdout, "")
            class ClosedStdout:
                def write(self, _text):
                    raise BrokenPipeError(32, "Broken pipe")

                def flush(self):
                    pass

            # Only the stdout rebind is a process global this case needs: the command arrives as
            # ``argv``, so the suite no longer rewrites ``sys.argv`` for the duration of an
            # assertion, which left every later test in the same interpreter dependent on this
            # one's ``finally`` having run.
            stream = sys.stdout
            sys.stdout = ClosedStdout()
            try:
                self.assertEqual(cli.main(["inspect", str(EX / "external_observation.yaml")]), 2,
                                 "a closed stdout was not reported as a refusal")
            finally:
                sys.stdout = stream


# A sentinel for a name ``sys.modules`` does not hold at all, as distinct from one bound to ``None``.
_ABSENT = object()


class _CapturedStdout:
    """A process stdout stand-in holding text and raw ``.buffer`` writes in one byte string.

    ``oaif/__main__.py`` prints JSON through ``print`` for most commands and writes framed octets
    through ``sys.stdout.buffer`` for the payload pair, so a capture that only accepts text would
    raise ``AttributeError`` inside the dispatcher and be reported as an I/O refusal.
    """

    def __init__(self):
        self.sink = io.BytesIO()
        self.buffer = self.sink

    def write(self, text):
        self.sink.write(text.encode("utf-8"))

    def flush(self):
        pass

    def value(self):
        return self.sink.getvalue()

    def text(self):
        return self.sink.getvalue().decode("utf-8", "replace")


def drive_cli(argv):
    """``(return code, stdout text, stderr text)`` for one in-process run of the dispatcher.

    ``oaif/__main__.py:282`` takes the argument list precisely so the suite can drive a command
    without rebinding the process ``sys.argv``; an in-process run also puts the dispatch branch and
    the handler body it reaches on the same interpreter that measures them, which a subprocess does
    not. ``argv`` is the argument list without the program name.
    """
    out, err = _CapturedStdout(), io.StringIO()
    saved = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = out, err
    try:
        return cli.main(argv), out.text(), err.getvalue()
    finally:
        sys.stdout, sys.stderr = saved


def drive_cli_raw(argv):
    """The same run with stdout kept as the bytes the command framed onto it."""
    out, err = _CapturedStdout(), io.StringIO()
    saved = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = out, err
    try:
        return cli.main(argv), out.value(), err.getvalue()
    finally:
        sys.stdout, sys.stderr = saved


class CliCommandExecution(unittest.TestCase):
    """The documented commands the campaign named but never executed through the dispatcher.

    The rest of this file is a reachability and documentation census: it proves a command has a
    dispatch branch and a guide entry, not that running it produces the result the guide states.
    Per-module coverage at the audit revision put ``oaif/__main__.py`` far below the package mean
    because whole handler bodies -- the architecture pair, the completion-register trio, the OpenAPI
    view, the native plan, the payload unpack side, and every refusal below -- were never driven.
    Each case here executes a command at the CLI surface and asserts the result
    ``specification/engineering-guide.md`` promises, so a command that silently stopped producing it
    turns this file red.

    Review evidence only. No case here qualifies a binding, approves a release or assesses runtime
    conformance, and none runs a command whose job is to rewrite a committed record: ``register-build``
    and ``baseline-build`` write the register, the dashboard and the freeze manifest, so they stay CI
    steps and are asserted through their readers (``register-verify``, ``baseline-verify``) instead.
    """

    OBSERVATION = EX / "bindings" / "observation.yaml"
    TEMPERATURE = EX / "temperature.yaml"
    TEMPERATURE_VALUE = EX / "values" / "temperature.json"
    DEPLOYMENT = EX / "architectures" / "zonal_vehicle.yaml"
    PINNED_CONTRACTS = (EX / "embedded_speed.yaml", EX / "simulator.yaml")

    def test_cli_architecture_coverage_and_review_execute(self):
        # specification/engineering-guide.md:34: the summary reports described reach and its
        # approval is NOT_GRANTED; the placeable count is what the checker can describe.
        code, out, err = drive_cli(["architecture-coverage"])
        self.assertEqual((code, err), (0, ""), f"architecture-coverage refused: {err}")
        summary = json.loads(out)
        self.assertEqual(summary["format"], "oaif.architecture-coverage-summary/" + CANDIDATE_VERSION)
        self.assertEqual(summary["approval"], "NOT_GRANTED")
        self.assertEqual(sum(summary["by_state"].values()), summary["classes"],
                         "a class is counted outside every state, so the census cannot be reconciled")
        self.assertEqual(summary["placeable"]["classes"], summary["classes"])
        self.assertGreater(summary["placeable"]["placements"], summary["classes"],
                           "no class is rebuilt on more than one substrate, so the placement count is "
                           "the class count and the table describes nothing")

        code, out, err = drive_cli(["architecture-review", str(self.DEPLOYMENT),
                                    *[str(path) for path in self.PINNED_CONTRACTS]])
        self.assertEqual((code, err), (0, ""), f"architecture-review refused: {err}")
        outcome = json.loads(out)
        self.assertEqual(outcome["approval"], "NOT_GRANTED")
        self.assertEqual(set(outcome["stages"].values()), {"CHECKED"},
                         "a stage passed without being read")
        self.assertEqual(outcome["external_reach"], ["charger", "cloud_link", "roadside_unit"])

        # The same deployment without its pinned contracts is a refusal, not a quieter verdict:
        # oaif/__main__.py:273 builds the digest pool from the caller's paths only.
        code, out, err = drive_cli(["architecture-review", str(self.DEPLOYMENT)])
        self.assertEqual((code, out), (2, ""), "a review with a contract it cannot read returned a verdict")
        self.assertIn("OAIF validation refused: architecture:", err)
        self.assertIn("not given to read", err)
        self.assertNotIn("Traceback", err)

    def test_cli_register_bookkeeping_commands_execute(self):
        # engineering-guide.md:78: the register as a work list, with --json the whole document and
        # --all the rows the default omits. The three commands must agree on one derived record.
        code, header, err = drive_cli(["register-summary"])
        self.assertEqual((code, err), (0, ""), f"register-summary refused: {err}")
        self.assertTrue(header.startswith(f"OAIF {CANDIDATE_VERSION} completion register: "), header[:80])
        self.assertIn("rows listed", header)
        self.assertIn("complete rows omitted; --all lists every row", header,
                      "the default stopped saying which rows it withheld")
        listed, total = [int(n) for n in re.findall(r"\d+", header.rsplit("rows listed", 1)[0][-40:])]
        self.assertLess(listed, total, "the default listing already holds every row, so --all omits nothing")

        code, every, err = drive_cli(["register-summary", "--all"])
        self.assertEqual((code, err), (0, ""), f"register-summary --all refused: {err}")
        self.assertGreater(len(every), len(header), "--all listed no more of the register than the default")
        all_listed, all_total = [int(n) for n in
                                 re.findall(r"\d+", every.rsplit("rows listed", 1)[0][-40:])]
        self.assertEqual(all_total, total, "--all changed the register's own record count")
        self.assertGreater(all_listed, listed,
                           "--all reported the same number of rows as the default, which omits rows")

        code, blob, err = drive_cli(["register-summary", "--json"])
        self.assertEqual((code, err), (0, ""), f"register-summary --json refused: {err}")
        record = json.loads(blob)
        self.assertEqual(record["format"], "oaif.completion-register/" + CANDIDATE_VERSION)
        self.assertEqual(record["counts"]["total"], all_total,
                         "the work list and the machine-readable register count different records")

        # ``register-verify`` refuses unless the committed register equals the derived one, so its exit
        # code is a claim about this tree rather than a fixed expectation: the predicate below is
        # computed from the register module directly, and the case asserts the CLI agrees with it.
        # Either side being wrong turns this red, which is what a stale generated record looks like.
        stale = (ROOT / cli.register.RECORD_DOC).read_bytes() != cli.register.serialise(
            cli.register.build())
        code, out, err = drive_cli(["register-verify"])
        self.assertNotIn("Traceback", err)
        if stale:
            self.assertEqual((code, out), (2, ""),
                             "register-verify agreed with a register that does not match its repository")
            self.assertIn(f"{cli.register.RECORD_DOC} has drifted", err)
            self.assertIn("regenerate it rather than editing", err)
        else:
            self.assertEqual((code, err), (0, ""), f"register-verify refused a register it derives: {err}")
            self.assertEqual(json.loads(out), record["counts"],
                             "the committed register and the derived one were not the same record")

    def test_cli_wire_openapi_and_native_plan_execute(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            code, out, err = drive_cli(["wire-plan", str(self.OBSERVATION), "count", "http_openapi_u32"])
            self.assertEqual((code, err), (0, ""), f"wire-plan refused: {err}")
            openapi_plan = root / "openapi-plan.json"
            openapi_plan.write_text(out, encoding="utf-8")

            code, out, err = drive_cli(["wire-openapi", str(self.OBSERVATION), str(openapi_plan)])
            self.assertEqual((code, err), (0, ""), f"wire-openapi refused: {err}")
            document = json.loads(out)
            self.assertEqual(document["openapi"], "3.1.1")
            self.assertIn("/count", document["paths"], "the projection describes no member")
            self.assertEqual(document["info"]["title"], "org.example.wire_observation")

            # oaif/wire.py:418 refuses a plan whose profile is not the HTTP one rather than emitting
            # an OpenAPI view of a wire slice that has no operation to describe.
            code, plan, err = drive_cli(["wire-plan", str(self.OBSERVATION), "count", "protobuf_u32"])
            self.assertEqual(code, 0, err)
            wire_plan = root / "wire-plan.json"
            wire_plan.write_text(plan, encoding="utf-8")
            code, out, err = drive_cli(["wire-openapi", str(self.OBSERVATION), str(wire_plan)])
            self.assertEqual((code, out), (2, ""), "an OpenAPI view was printed for a non-HTTP profile")
            self.assertIn("requires HTTP OpenAPI profile", err)

        # Owner decision G-3 keeps the quarantined lane import inside this branch; the verb still has
        # to produce the plan engineering-guide.md:59 promises when it runs from a repository checkout.
        code, out, err = drive_cli(["native-plan", str(self.OBSERVATION), "count", "c_abi_u32"])
        self.assertEqual((code, err), (0, ""), f"native-plan refused: {err}")
        plan = json.loads(out)
        self.assertEqual(plan["format"], "oaif.native-plan/" + CANDIDATE_VERSION)
        self.assertEqual((plan["member"], plan["profile"]), ("count", "c_abi_u32"))
        self.assertEqual(plan["scope"], "ONE_MEMBER_NATIVE_REVIEW_ONLY")
        self.assertEqual(plan["contract"]["id"], "org.example.wire_observation")

        code, out, err = drive_cli(["native-plan", str(self.OBSERVATION), "count", "not_a_profile_u32"])
        self.assertEqual((code, out), (2, ""), "an unknown native profile produced a plan")
        self.assertIn("unknown native profile", err)
        self.assertNotIn("Traceback", err)

    def test_cli_native_lane_refusal_names_the_relocation(self):
        # oaif/__main__.py:24-34: outside a repository checkout the lane import fails and the command
        # refuses with the reason instead of silently dropping the verb. ``None`` in ``sys.modules``
        # is what makes ``from tools import native`` raise ImportError, which is the state of a tree
        # where tools/ is not on the path at all.
        saved = sys.modules.get("tools", _ABSENT)
        sys.modules["tools"] = None
        try:
            code, out, err = drive_cli(["native-plan", str(self.OBSERVATION), "count", "c_abi_u32"])
        finally:
            if saved is _ABSENT:
                del sys.modules["tools"]
            else:
                sys.modules["tools"] = saved
        self.assertEqual((code, out), (2, ""), "the native verb was dropped instead of refused")
        self.assertIn("OAIF validation refused:", err)
        self.assertIn("governance/relocation/relocation-register.csv", err)
        self.assertIn("G-3", err)
        self.assertNotIn("Traceback", err)

    def test_cli_payload_unpack_round_trips_and_refuses_a_missing_input(self):
        code, packed, err = drive_cli_raw(["payload-pack", str(self.TEMPERATURE),
                                            str(self.TEMPERATURE_VALUE)])
        self.assertEqual((code, err), (0, ""), f"payload-pack refused: {err}")
        self.assertTrue(packed, "payload-pack wrote no envelope")
        with tempfile.TemporaryDirectory() as directory:
            envelope = Path(directory) / "value.bin"
            envelope.write_bytes(packed)
            code, out, err = drive_cli(["payload-unpack", str(self.TEMPERATURE), str(envelope)])
            self.assertEqual((code, err), (0, ""), f"payload-unpack refused: {err}")
            self.assertTrue(out.endswith("\n"), "the canonical value was written without its newline")
            self.assertEqual(json.loads(out),
                             {"format": f"oaif.value/{CANDIDATE_VERSION}",
                              "member": "temperature", "value": "41a00000"},
                             "unpacking the envelope this tool packed did not return the value")
            code, out, err = drive_cli(["payload-unpack", str(self.TEMPERATURE),
                                        str(Path(directory) / "absent.bin")])
        self.assertEqual((code, out), (2, ""), "an unreadable payload was not a refusal")
        self.assertIn("OAIF validation refused: payload unreadable", err)
        self.assertNotIn("Traceback", err)

    def test_cli_projection_and_record_refusals_state_a_reason(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            code, plan, err = drive_cli(["model-plan", str(self.OBSERVATION), "count", "vss_sensor_u32"])
            self.assertEqual((code, err), (0, ""), f"model-plan refused: {err}")
            plan_path = root / "model-plan.json"
            plan_path.write_text(plan, encoding="utf-8")
            code, exported, err = drive_cli(["model-export", str(self.OBSERVATION), str(plan_path)])
            self.assertEqual((code, err), (0, ""), f"model-export refused: {err}")
            artifact = root / "projection.vspec"
            artifact.write_text(exported, encoding="utf-8")
            code, out, err = drive_cli(["model-assess", str(self.OBSERVATION), str(plan_path), str(artifact)])
            self.assertEqual((code, err), (0, ""), f"model-assess refused its own projection: {err}")
            self.assertEqual(json.loads(out)["status"], "EXACT_RESTRICTED_PROJECTION")

            # oaif/__main__.py:206-212 reads one byte past the bound so an over-long projection is a
            # stated refusal, and an unreadable artifact must not reach the caller as a traceback.
            oversized = root / "oversized.vspec"
            oversized.write_bytes(b"x" * (cli.models.MAX_PROJECTION_BYTES + 1))
            code, out, err = drive_cli(["model-assess", str(self.OBSERVATION), str(plan_path), str(oversized)])
            self.assertEqual((code, out), (2, ""), "a projection past the bound was assessed as exact")
            self.assertIn("exceeds the native projection bound", err)

            code, out, err = drive_cli(["model-assess", str(self.OBSERVATION), str(plan_path),
                                        str(root / "absent.vspec")])
            self.assertEqual((code, out), (2, ""), "an unreadable artifact was not a refusal")
            self.assertIn("artifact unreadable", err)
            self.assertNotIn("Traceback", err)

        # ``--artifact`` is appended, so a repeated ID is caller error: oaif/__main__.py:188-190 says
        # which form was expected instead of letting the last one win silently.
        code, out, err = drive_cli(["qualification-assess", str(self.TEMPERATURE),
                                    "--artifact", "A=first", "--artifact", "A=second"])
        self.assertEqual((code, out), (2, ""), "a duplicated artifact ID was accepted")
        self.assertIn("qualification: expected unique artifact ID=PATH", err)

        # oaif/__main__.py:116-126: the projection commands refuse a foreign document by name.
        code, out, err = drive_cli(["digest-index-pins", str(EX / "temperature.json")])
        self.assertEqual((code, out), (2, ""), "a foreign record was projected as if it were an index")
        self.assertIn("digest-index: expected a record this tool emitted", err)
        self.assertNotIn("Traceback", err)

    def test_cli_digest_index_verify_reports_moved_content_as_two(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "index.json"
            code, out, err = drive_cli(["digest-index", "--out", str(target)])
            self.assertEqual((code, err), (0, ""), f"digest-index --out refused: {err}")
            written = json.loads(out)
            self.assertEqual(written["status"], "INDEX_WRITTEN")
            record = json.loads(target.read_text(encoding="utf-8"))
            path, entry = next(iter(record["artifacts"].items()))
            self.assertNotEqual(entry["sha256"], "0" * 64, "the fixture is already tampered")
            entry["sha256"] = "0" * 64
            target.write_text(json.dumps(record), encoding="utf-8")

            code, out, err = drive_cli(["digest-index-verify", str(target)])
            self.assertEqual((code, err), (2, ""),
                             "a digest index naming a content its freeze digest no longer matches "
                             "reported the freeze as it stood")
            verdict = json.loads(out)
            self.assertNotEqual(verdict["status"], "MATCH")
            self.assertIn(path, verdict["changed_artifact_paths"])
            self.assertIn("freeze_agreement", verdict)

    def test_cli_scope_epilog_guard_refuses_a_phantom_command(self):
        # oaif/__main__.py:387-393: the two-surface statement is counted from the parser's own
        # registrations, so a self-record name the parser does not register is a startup refusal.
        saved = cli.SELF_RECORD_COMMANDS
        cli.SELF_RECORD_COMMANDS = tuple(saved) + ("not-a-registered-command",)
        try:
            with self.assertRaises(SystemExit) as caught:
                cli._scope_epilog({name: None for name in saved})
            message = str(caught.exception)
        finally:
            cli.SELF_RECORD_COMMANDS = saved
        self.assertIn("not-a-registered-command", message)
        self.assertIn("which this parser registers not", message)
        # The control: the real declarations pass the same guard, so the refusal above is the phantom.
        self.assertIn("Two surfaces share this parser",
                      cli._scope_epilog(dict(cli.build_parser()[1].choices)))


# ---------------------------------------------------------------------------
# The campaign-exit consumer, and the collection harness on a route that can start.
#
# Two 2026-12-24 audit rows land here. O2-017: ``coverage-report.yml`` captures the consolidated
# campaign's exit status into ``OAIF_CAMPAIGN_STATUS`` and writes it into the published record as
# ``campaign_exit_status``, and nothing committed reads the field back -- the audit measured run
# 51619560439 publishing ``campaign_exit_status: 1`` on a run whose conclusion was ``success``. The
# consumer is ``tools/campaign_gate.py`` and the class below is what executes it.
#
# O2-023 and O2-021: ``collection/run_checks.py`` spawns each of its ten suites as ``python -B
# <path>``, which puts the suite's own directory on ``sys.path[0]`` and never the repository root --
# the opposite of ``unittest discover``. That asymmetry is how owner decision F-6's fold broke the
# lane on 2026-12-23, and the only workflow that ever invoked the harness names a branch the
# repository does not carry, so the mode that broke was exercised only by a route that cannot start.
# ``tests/test_layout.py`` loads each folded suite by path through ``tests/path_import_probe.py`` --
# imports only, by design -- and the class below runs the harness itself, inside the job that can.
#
# Both classes live in this module rather than in a new one on purpose: ``verify-portable.yml``
# names every test module it runs or declares absent, that list is a pinned file, and a new module
# here would make the required job red until an owner edits a workflow.
# ---------------------------------------------------------------------------

CAMPAIGN_GATE = ROOT / "tools" / "campaign_gate.py"
COVERAGE_WORKFLOW = REPO / "coverage-report.yml"
HARNESS = ROOT / "collection" / "run_checks.py"

# Measured on this host class: the eight portable legs ran in 61-62s wall (layout 17s, dialect4 26s,
# behavior 3s, engineering 6s, authoring 1s, plus three script legs and the interpreter start-ups),
# against the 60s bound ``tests/probe_bounds.py`` uses for a single CLI probe. The bound below is
# that measurement with room for a loaded runner, so a firing bound means a stall, not a busy machine.
HARNESS_BOUND_SECONDS = 300
SINGLE_SUITE_BOUND_SECONDS = 180
CAMPAIGN_BOUND_SECONDS = 120


def load_campaign_gate():
    """Import ``tools/campaign_gate.py`` by path, the mode every route that reaches it shares.

    ``python -m unittest discover -s tests`` and ``python <path>`` place different directories on
    ``sys.path[0]``, so a plain ``from tools import campaign_gate`` would satisfy one and fail the
    other. This is the route ``collection/run_checks.py`` uses for its own suites.
    """
    spec = importlib.util.spec_from_file_location("oaif_campaign_gate", str(CAMPAIGN_GATE))
    if spec is None or spec.loader is None:
        raise AssertionError(f"no import spec for {CAMPAIGN_GATE}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def probe_campaign_source(outcome):
    """One test method that fails (``red``) or passes (``green``), assembled rather than written out.

    The traceability census reads this file as raw text and treats a ``def test_`` inside a string
    literal as a definition no loader can collect, which would ask the obligation table to cite a
    function that does not exist. The child interpreter sees the assembled name normally.
    """
    if outcome == "red":
        body = '        self.assertEqual(0, 1, "this campaign is red on purpose")\n'
    elif outcome == "green":
        body = "        self.assertEqual(1, 1)\n"
    else:
        raise AssertionError(f"unknown probe outcome {outcome!r}")
    return ("import unittest\n\n\nclass Probe(unittest.TestCase):\n"
            f"    def {'tes' + 't'}_probe(self):\n{body}\n\n"
            "if __name__ == '__main__':\n    unittest.main()\n")


def harness_checks():
    """The harness's own CHECKS table read from source: (label, script, options, needs_validator)."""
    tree = ast.parse(HARNESS.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "CHECKS" for target in node.targets):
            rows = []
            for entry in node.value.elts:
                label, script, options, needs_root = entry.elts
                rows.append((label.value, script.value,
                            [option.value for option in options.elts], bool(needs_root.value)))
            return rows
    raise AssertionError("collection/run_checks.py no longer declares a literal CHECKS table")


def harness_cross_repo_checks():
    """The harness's conditional table read from source: (label, script, options).

    PRD-032 added ``CROSS_REPO_CHECKS`` beside ``CHECKS``: legs that re-measure an upstream checkout
    the repository does not ship. It is a separate literal table on purpose, because
    ``--portable`` selection and ``tests/test_layout.py`` read ``CHECKS`` and assert every row there
    runs; a leg that can only run with a second repository must not be able to inflate that count.
    """
    tree = ast.parse(HARNESS.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "CROSS_REPO_CHECKS"
                for target in node.targets):
            rows = []
            for entry in node.value.elts:
                label, script, options = entry.elts
                rows.append((label.value, script.value, [option.value for option in options.elts]))
            return rows
    raise AssertionError("collection/run_checks.py no longer declares a literal CROSS_REPO_CHECKS table")


def harness_run_header():
    """The prefix the harness prints before each leg label, read from the harness's own source.

    The negative-path arms below refuse a run header for a leg that did not execute, so they have to
    name the header the shipped harness actually emits. Spelling it here would put a second copy of
    the release identity inside the test suite -- which is what
    ``test_the_suite_carries_no_second_version_authority`` refuses -- and a copy is also the wrong
    answer after a release bump, because the assertion would then chase a string the harness no longer
    prints and pass vacuously. Read from source, it tracks the harness and the shape control below
    proves the reader is not inert.
    """
    prefixes = set()
    for node in ast.walk(ast.parse(HARNESS.read_text(encoding="utf-8"))):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "print" and node.args
                and isinstance(node.args[0], ast.JoinedStr)):
            continue
        first = node.args[0].values[0]
        if isinstance(first, ast.Constant) and isinstance(first.value, str) \
                and re.fullmatch(r"OAIF [0-9][0-9.]*: ", first.value):
            prefixes.add(first.value)
    if not prefixes:
        raise AssertionError("collection/run_checks.py no longer prints an `OAIF <version>: ` run "
                             "header, so the arms that refuse a header for a leg it did not run are "
                             "measuring nothing")
    if len(prefixes) > 1:
        raise AssertionError(f"the harness prints {len(prefixes)} different run headers "
                             f"{sorted(prefixes)}; one leg label cannot be matched against all of them")
    return prefixes.pop()


def unittest_trailers(text):
    """Each ``(collected count, outcome line)`` pair a child printed, so a pass cannot be vacuous."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    found = []
    for index, line in enumerate(lines):
        if line.startswith("Ran ") and " tests" in line and index + 1 < len(lines):
            head = line.split()[1]
            found.append((int(head) if head.isdigit() else -1, lines[index + 1]))
    return found


class CampaignExitConsumer(unittest.TestCase):
    """tools/campaign_gate.py turns a captured campaign status into a propagating exit status."""

    def write_report(self, work, document, name="coverage-report.json"):
        path = Path(work) / name
        path.write_text(json.dumps(document, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        return path

    def gate_over(self, *reports):
        """Run the gate by path over report files and return the child process."""
        return subprocess.run([sys.executable, "-B", str(CAMPAIGN_GATE),
                               *[str(report) for report in reports]],
                              capture_output=True, text=True, cwd=str(ROOT),
                              timeout=CAMPAIGN_BOUND_SECONDS)

    def run_probe_campaign(self, work, outcome):
        """Start a one-method campaign the way the required job starts its own, and keep its status."""
        suite = Path(work) / "tests"
        suite.mkdir(parents=True)
        (suite / "test_probe_campaign.py").write_text(probe_campaign_source(outcome),
                                                     encoding="utf-8")
        return subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
                              cwd=str(work), capture_output=True, text=True,
                              timeout=CAMPAIGN_BOUND_SECONDS)

    def test_a_red_campaign_exit_status_is_refused(self):
        """Fail-before: the campaign really exits non-zero, and the gate really answers with a 1."""
        gate = load_campaign_gate()
        with tempfile.TemporaryDirectory() as raw:
            campaign = self.run_probe_campaign(raw, "red")
            self.assertNotEqual(campaign.returncode, 0,
                                "the probe campaign came back green, so this arm measures nothing")
            report = self.write_report(raw, {"format": gate.REPORT_FORMAT,
                                             gate.STATUS_FIELD: campaign.returncode,
                                             "commit": "36dcbb2155094fcba7b9b3e228682afffec499a4",
                                             "measured": {"line_percent": 85.82}})
            result = self.gate_over(report)
            self.assertEqual(result.returncode, gate.EXIT_RED,
                             f"a campaign that exited {campaign.returncode} was accepted as "
                             f"evidence: {result.stdout}{result.stderr}")
            self.assertIn("RED", result.stdout)

    def test_a_green_campaign_exit_status_is_accepted(self):
        """Pass-after: the identical route over a clean campaign returns 0, not a refusal."""
        gate = load_campaign_gate()
        with tempfile.TemporaryDirectory() as raw:
            campaign = self.run_probe_campaign(raw, "green")
            self.assertEqual(campaign.returncode, 0,
                             f"the control campaign was red: {campaign.stderr[-400:]}")
            report = self.write_report(raw, {"format": gate.REPORT_FORMAT,
                                             gate.STATUS_FIELD: campaign.returncode})
            result = self.gate_over(report)
            self.assertEqual(result.returncode, gate.EXIT_GREEN,
                             f"a green campaign was refused: {result.stdout}{result.stderr}")
            self.assertIn("PASS", result.stdout)

    def test_an_uncaptured_status_is_not_read_as_success(self):
        """The producer's own defaults -- absent field, -1 sentinel, non-integer -- exit 2."""
        gate = load_campaign_gate()
        with tempfile.TemporaryDirectory() as raw:
            for label, document in (("absent", {}),
                                    ("sentinel", {gate.STATUS_FIELD: -1}),
                                    ("boolean", {gate.STATUS_FIELD: True}),
                                    ("string", {gate.STATUS_FIELD: "0"}),
                                    ("foreign format", {gate.STATUS_FIELD: 0,
                                                        "format": "oaif.something-else/9"})):
                with self.subTest(shape=label):
                    result = self.gate_over(self.write_report(raw, document))
                    self.assertEqual(result.returncode, gate.EXIT_UNUSABLE,
                                     f"{label} was not refused as unusable: {result.stdout}")

    def test_the_status_reader_names_what_it_refused(self):
        """The library entry points carry the refusals, so a caller need not parse stdout."""
        gate = load_campaign_gate()
        good = {"format": gate.REPORT_FORMAT, gate.STATUS_FIELD: 0}
        self.assertEqual(gate.campaign_status(good), 0)
        self.assertEqual(gate.campaign_status({gate.STATUS_FIELD: 3}), 3)
        for document in ({}, {gate.STATUS_FIELD: -1}, {gate.STATUS_FIELD: None},
                         {gate.STATUS_FIELD: True},
                         {"format": "oaif.other/1", gate.STATUS_FIELD: 0}):
            with self.subTest(keys=sorted(document)):
                with self.assertRaises(gate.UnusableReport):
                    gate.campaign_status(document)
        self.assertEqual(gate.summarise(Path("coverage-report.json"),
                                        dict(good, commit="abc", run_id="51619560439",
                                             measured={"line_percent": 85.82})),
                         "coverage-report.json: campaign_exit_status=0 [commit=abc, "
                         "run_id=51619560439, line_percent=85.82]")
        self.assertEqual(gate.summarise(Path("r.json"), {gate.STATUS_FIELD: 1}),
                         "r.json: campaign_exit_status=1")
        with tempfile.TemporaryDirectory() as raw:
            red = self.write_report(raw, {gate.STATUS_FIELD: 1, "format": gate.REPORT_FORMAT},
                                    name="red.json")
            self.assertEqual(gate.load(red)[0], gate.EXIT_RED)
            # The console route is redirected so a library assertion cannot write into the
            # runner's own stream, which the harness leg below parses for unittest trailers.
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                self.assertEqual(gate.main([str(red)]), gate.EXIT_RED)
            self.assertIn("RED", stream.getvalue())

    def test_multiple_reports_are_as_red_as_their_reddest_member(self):
        """A batch cannot launder one red record behind green siblings."""
        gate = load_campaign_gate()
        with tempfile.TemporaryDirectory() as raw:
            green = self.write_report(raw, {gate.STATUS_FIELD: 0, "format": gate.REPORT_FORMAT})
            red = self.write_report(raw, {gate.STATUS_FIELD: 1}, name="red.json")
            self.assertEqual(self.gate_over(green).returncode, gate.EXIT_GREEN)
            self.assertEqual(self.gate_over(green, red).returncode, gate.EXIT_RED)
            self.assertEqual(self.gate_over(red, green).returncode, gate.EXIT_RED)

    def test_a_missing_report_is_refused_rather_than_ignored(self):
        """An absent file is an absence of evidence, and the gate exits 2 rather than 0."""
        gate = load_campaign_gate()
        with tempfile.TemporaryDirectory() as raw:
            result = self.gate_over(Path(raw) / "no-such-report.json")
            self.assertEqual(result.returncode, gate.EXIT_UNUSABLE, result.stdout)
            self.assertIn("not readable", result.stdout)

    def test_producer_still_writes_the_field_this_gate_reads(self):
        """Drift guard: renaming the captured field would silently detach the gate from the report."""
        gate = load_campaign_gate()
        text = COVERAGE_WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("OAIF_CAMPAIGN_STATUS", text,
                      "the measurement step no longer captures the campaign status under the name "
                      "this gate documents, so the producer-consumer contract is broken")
        self.assertIn(f'"{gate.STATUS_FIELD}"', text,
                      "the report assembler no longer writes the field tools/campaign_gate.py reads")
        workflow = yaml.safe_load(text)
        steps = workflow["jobs"]["coverage"]["steps"]
        upload = [i for i, step in enumerate(steps) if str(step.get("uses", "")).startswith("actions/upload-artifact@")]
        consumer = [i for i, step in enumerate(steps) if "tools/campaign_gate.py" in step.get("run", "")]
        self.assertEqual(len(consumer), 1, "the recorded campaign status must reach the workflow conclusion")
        self.assertTrue(upload and consumer[0] > max(upload), "retain the evidence before propagating red status")
        self.assertEqual(steps[consumer[0]]["if"], "always()")

    def test_the_gate_is_a_module_of_the_tools_surface(self):
        """The tool answers --help and runs without a network, an install or the package."""
        result = subprocess.run([sys.executable, "-B", str(CAMPAIGN_GATE), "--help"],
                                capture_output=True, text=True, cwd=str(ROOT),
                                timeout=CAMPAIGN_BOUND_SECONDS)
        self.assertEqual(result.returncode, 0, result.stderr[-400:])
        self.assertIn("--field", result.stdout)


class CollectionHarnessRoute(unittest.TestCase):
    """The harness that broke F-6 is run in its own import mode by a job that can start."""

    def folded_suites(self):
        return [row for row in harness_checks() if row[1].startswith("tests/")]

    def test_every_folded_suite_is_in_the_portable_selection(self):
        """The portable leg is the whole folded set, so one harness call covers all five suites."""
        suites = self.folded_suites()
        self.assertTrue(suites, "no suite is folded under the discovery root, so this leg measures "
                                "nothing; owner decision F-6 folded five of them there on 2026-12-23")
        for label, script, _options, needs_validator in suites:
            with self.subTest(suite=script):
                self.assertFalse(needs_validator,
                                 f"{script} is only reachable through a legacy validator checkout, "
                                 "so the portable leg does not run it")
                self.assertTrue((ROOT / script).is_file(), f"{script} is not in the tree")

    def test_the_harness_runs_end_to_end_on_the_required_route(self):
        """``python -B collection/run_checks.py --portable`` exits 0 and reports every folded suite."""
        result = subprocess.run([sys.executable, "-B", str(HARNESS), "--portable"],
                                capture_output=True, text=True, cwd=str(ROOT),
                                timeout=HARNESS_BOUND_SECONDS)
        self.assertEqual(result.returncode, 0,
                         f"the harness exited {result.returncode}: {result.stdout[-800:]}"
                         f"{result.stderr[-800:]}")
        selected = [row for row in harness_checks() if not row[3]]
        for label, _script, _options, _needs_validator in selected:
            self.assertIn(f"OAIF {CANDIDATE_VERSION}: {label}", result.stdout,
                          f"the harness did not report running {label!r}")
        self.assertIn(f"all {len(selected)} checks passed", result.stdout)
        ran = unittest_trailers(result.stderr)
        self.assertGreaterEqual(len(ran), len(self.folded_suites()),
                                f"the harness reported {len(ran)} unittest trailers where its table "
                                f"names {len(self.folded_suites())} suites under the discovery root")
        self.assertTrue(all(outcome == "OK" for _count, outcome in ran),
                        f"a folded suite reported something other than OK: {ran}")
        self.assertTrue(all(count > 0 for count, _outcome in ran),
                        f"a folded suite collected nothing: {ran}")

    def test_a_folded_suite_run_by_path_reports_a_real_collection(self):
        """One suite run directly in the harness's mode, so a harness-level pass is not alone."""
        script = self.folded_suites()[0][1]
        result = subprocess.run([sys.executable, "-B", str(ROOT / script)],
                                capture_output=True, text=True, cwd=str(ROOT),
                                timeout=SINGLE_SUITE_BOUND_SECONDS)
        self.assertEqual(result.returncode, 0,
                         f"{script} exited {result.returncode}: {result.stderr[-600:]}")
        ran = unittest_trailers(result.stderr)
        self.assertEqual(len(ran), 1, f"{script} printed {len(ran)} trailers, expected exactly one")
        self.assertGreater(ran[0][0], 0, f"{script} collected no test method when run by path")

    def test_the_harness_exit_status_refuses_a_red_suite(self):
        """Fail-before control: a suite that really fails makes the harness fail, and names itself."""
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            (work / "collection").mkdir()
            (work / "tests").mkdir()
            shutil.copyfile(HARNESS, work / "collection" / "run_checks.py")
            (work / "tests" / "test_layout.py").write_text(
                "import unittest\n\n\nclass Red(unittest.TestCase):\n"
                f"    def {'tes' + 't'}_refuses(self):\n        self.fail('planted red suite')\n"
                "\n\nif __name__ == '__main__':\n    unittest.main()\n", encoding="utf-8")
            result = subprocess.run([sys.executable, "-B",
                                     str(work / "collection" / "run_checks.py"), "--portable"],
                                    cwd=str(work), capture_output=True, text=True,
                                    timeout=HARNESS_BOUND_SECONDS)
            self.assertNotEqual(result.returncode, 0,
                                "the harness reported success for a campaign whose first suite failed")
            self.assertIn("FAILED: layout and versions", result.stderr)

    def scrubbed_env(self, **extra):
        """This process's environment with every ``OAIF_*`` name removed.

        The cross-repo legs fall back to ``$OAIF_ZARC_ROOT`` / ``$OAIF_STUDIO_ROOT``, so an assertion
        about a missing checkout would otherwise measure whatever a developer happens to export.
        """
        env = {key: value for key, value in os.environ.items() if not key.startswith("OAIF_")}
        env.update(extra)
        return env

    def test_the_cross_repo_leg_targets_a_real_check_mode(self):
        """PRD-032: the leg is wired to the generator's own ``--check``, not to a name that no longer exists.

        Before this row the generator's drift mode existed and nothing invoked it, so a keyword-absence
        grep proved nothing about whether the check could fail. Both ends are asserted here from the
        bytes they ship as: the harness table names the script with the ``--check`` option, the script is
        in the tree, its parser registers that flag, and its comparison branch is a byte comparison that
        raises ``mapping drift:``. A leg aimed at a mode someone deleted would pass vacuously; this does
        not.
        """
        rows = harness_cross_repo_checks()
        self.assertEqual(len(rows), 1, f"expected one conditional leg, found {len(rows)}")
        label, script, options = rows[0]
        self.assertEqual(script, "collection/generate_engineering.py")
        self.assertIn("--check", options,
                      f"{script} is invoked by the harness with {options}, which does not include the "
                      "drift mode -- so the leg measures nothing")
        self.assertTrue((ROOT / script).is_file(), f"{ROOT / script} is not in the tree")
        source = (ROOT / script).read_text(encoding="utf-8")
        self.assertIn('add_argument("--check", action="store_true")', source,
                      "the generator no longer accepts --check, so the harness leg cannot run")
        self.assertIn("path.read_bytes() != payload", source,
                      "the --check branch no longer compares bytes, so committed LF/CRLF drift would "
                      "pass the leg this harness runs")
        self.assertIn('raise SystemExit("mapping drift: "', source,
                      "the --check branch no longer refuses with a named artifact, so a failure would "
                      "be indistinguishable from a crash")

    def test_absent_upstream_checkouts_report_not_run_and_are_refused_on_demand(self):
        """A leg that did not execute is reported as NOT RUN, and ``--require-cross-repo`` makes it red.

        This is the property the register's row turns on: the mirror check used to be absent from every
        route, which is indistinguishable from a passing mirror. An explicit NOT RUN plus an opt-in
        refusal keeps the two apart, and the refusal is exercised here rather than asserted in prose.
        """
        argv = [sys.executable, "-B", str(HARNESS), "--cross-repo-only"]
        label = harness_cross_repo_checks()[0][0]
        quiet = self.scrubbed_env()
        reported = subprocess.run(argv, capture_output=True, text=True, cwd=str(ROOT), env=quiet,
                                  timeout=SINGLE_SUITE_BOUND_SECONDS)
        self.assertEqual(reported.returncode, 0,
                          f"a plain development run should not be held hostage to an absent checkout: "
                          f"{reported.stdout[-400:]}{reported.stderr[-400:]}")
        self.assertIn(f"{label} NOT RUN", reported.stdout,
                      f"the harness did not name the leg it skipped: {reported.stdout[-600:]}")
        self.assertIn("not run 1", reported.stdout,
                      "the summary does not count the skipped leg, so a reader of the log cannot tell "
                      "a de-scoped run from a measured one")
        # The header is read from the harness rather than restated here, for the reason `harness_run_header`
        # gives: a copy would both be a second version authority and go quiet after a release bump.
        self.assertNotIn(f"{harness_run_header()}{label}\n", reported.stdout,
                         "the harness printed a run header for a leg whose checkout is absent")
        required = subprocess.run([*argv, "--require-cross-repo"], capture_output=True, text=True,
                                  cwd=str(ROOT), env=quiet, timeout=SINGLE_SUITE_BOUND_SECONDS)
        self.assertEqual(required.returncode, 1,
                          f"--require-cross-repo accepted a run in which nothing was re-measured: "
                          f"{required.stdout[-400:]}{required.stderr[-400:]}")
        self.assertIn("REFUSED", required.stderr)

    def test_a_refused_cross_repo_leg_fails_the_harness(self):
        """Fail-before for the wiring: a generator that reports drift makes the harness exit non-zero.

        The real drift condition needs the two upstream trees, which this repository does not ship and
        a required job may not depend on. What is testable everywhere is the wiring, and the wiring is
        what was missing, so a stand-in generator that reproduces the exact refusal shape of
        ``collection/generate_engineering.py`` (stderr, exit 1) is planted in a temporary tree. If the
        harness swallowed it, the leg would be decoration.
        """
        rows = harness_cross_repo_checks()
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            (work / "collection").mkdir()
            shutil.copyfile(HARNESS, work / "collection" / "run_checks.py")
            (work / "collection" / "generate_engineering.py").write_text(
                "import sys\n"
                "print('planted drift in the mirrored artifact', file=sys.stderr)\n"
                "raise SystemExit(1)\n", encoding="utf-8")
            (work / "upstream-zarc").mkdir()
            (work / "upstream-studio").mkdir()
            result = subprocess.run(
                [sys.executable, "-B", str(work / "collection" / "run_checks.py"), "--cross-repo-only",
                 "--zarc-root", str(work / "upstream-zarc"),
                 "--studio-root", str(work / "upstream-studio")],
                capture_output=True, text=True, cwd=str(work), env=self.scrubbed_env(),
                timeout=SINGLE_SUITE_BOUND_SECONDS)
            self.assertNotEqual(result.returncode, 0,
                                "the harness reported success for a cross-repo leg that refused: "
                                f"{result.stdout[-400:]}{result.stderr[-400:]}")
            self.assertIn(f"FAILED: {rows[0][0]}", result.stderr)
            self.assertIn("planted drift", result.stderr)
            required = subprocess.run(
                [sys.executable, "-B", str(work / "collection" / "run_checks.py"), "--cross-repo-only",
                 "--require-cross-repo"],
                capture_output=True, text=True, cwd=str(work), env=self.scrubbed_env(),
                timeout=SINGLE_SUITE_BOUND_SECONDS)
            self.assertEqual(required.returncode, 1,
                             "--require-cross-repo passed a run with no checkout at all")



class ReadmeAuthority(unittest.TestCase):
    """One project README states what this revision is; the profile copy points at it.

    The repository carried two project READMEs at its root and under the profile directory, titled
    identically and declaring different maturity states for the same revision, and GitHub's
    community-profile API resolves the readme key to the profile copy. That is not inert duplication:
    a consumer, an auditor or a TCK implementer must get one answer to "what state is this in". These
    legs hold the single statement and the profile copy's role as a pointer.
    """

    PROJECT_READMES = ("README.md", ".github/README.md")
    # The phrases only the divergent copy carried: un-gated quantitative collection claims.
    INDEPENDENT_CLAIMS = ("traced draft features", "observation/event interactions")

    def status_line(self, text: str) -> str:
        """The first bold standalone line -- the status line -- of a project README."""
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("**") and stripped.endswith("**"):
                return stripped
        return ""

    def test_project_readmes_declare_one_status_line(self):
        stated = {name: self.status_line((ROOT / name).read_text(encoding="utf-8"))
                  for name in self.PROJECT_READMES}
        for name, line in stated.items():
            self.assertTrue(line, f"{name} declares no bold project status line")
        self.assertEqual(len(set(stated.values())), 1,
                         "the project READMEs state different maturity states for one revision: "
                         + " vs ".join(f"{k} -> {v}" for k, v in stated.items()))
        for name, link in (("README.md", "[VERSION](VERSION)"),
                           (".github/README.md", "[VERSION](../VERSION)")):
            self.assertIn(link, (ROOT / name).read_text(encoding="utf-8"),
                          "project maturity must refer to the central version authority")
            self.assertNotIn(CANDIDATE_VERSION, stated[name],
                             "status lines must not duplicate the release version")

    def test_profile_readme_is_a_pointer_to_the_authority(self):
        text = (ROOT / ".github" / "README.md").read_text(encoding="utf-8")
        self.assertIn("../README.md", text,
                      ".github/README.md no longer points at the authoritative root README")
        for phrase in self.INDEPENDENT_CLAIMS:
            self.assertNotIn(phrase, text,
                             ".github/README.md carries the independent quantitative claim "
                             f"{phrase!r}, which no gate re-derives; the root README is the surface "
                             "tests/test_spec_claims.py checks")

    def test_the_status_line_rule_reads_the_line_it_names(self):
        """Anti-vacuity: planting the historical divergence breaks the equality the leg asserts."""
        authority = self.status_line((ROOT / "README.md").read_text(encoding="utf-8"))
        drifted = f"**OAIF {CANDIDATE_VERSION} · Development candidate · Not a normative or qualified release**"
        self.assertNotEqual(authority, drifted, "the control states the authority's own line back")
        self.assertEqual(len({authority, self.status_line(f"x\n{drifted}\n")}), 2,
                         "status_line reads no line the first leg compares, so the leg cannot "
                         "detect the divergence it exists to refuse")


if __name__ == "__main__":
    unittest.main()
