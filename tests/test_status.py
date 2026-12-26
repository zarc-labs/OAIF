"""The published status record and Pages surface must be derived state asserting no approval."""
import ast
import contextlib
import hashlib
import io
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from posixpath import dirname, join, normpath
from unittest import mock

import yaml

from oaif import __version__, baseline, status
from oaif import status_io, status_render
from oaif.catalog import ALL_PROFILES, PROFILE_GROUPS
from oaif.catalog import summary as catalog_summary
from oaif.contract import ROOT, InvalidContract, canonical

COMMIT = "0123456789abcdef0123456789abcdef01234567"
LINK_RX = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
RECORD_SHAPE = ("bindings", "candidate_state", "candidate_version", "commit",
                "document_citations", "format", "gates", "oaif_version", "profiles",
                "published", "statements", "this_record")
# A published record may report a status the repository already carries. It must never
# state a governance outcome that no human or body has decided.
CLAIMS = {"APPROVED", "APPROVE", "GRANTED", "ACCEPTED", "ACCEPT", "CERTIFIED", "CERTIFY",
          "QUALIFIED", "CONFORMANT", "COMPLIANT", "REVIEWED", "AUTHORIZED", "AUTHORISED",
          "ADMITTED", "ADOPTED", "PASSED", "SUCCESSFUL", "RELEASED", "SHIPPED", "YES", "OK"}
# The shapes are escaped byte literals because the specification cites the tests/ root, so this file
# is itself published through the citation closure and a raw shape here would make the guard below
# match its own detector. The values are identical: tests/test_cli_surface.py reads them with
# ast.literal_eval, which evaluates the escapes.
SECRET_SHAPES = (b"\x2d\x2d\x2d\x2d\x2dBEGIN", b"ghp\x5f", b"github\x5fpat\x5f", b"gho\x5f",
                 b"\x78ox", b"\x41uthorization: Bearer")
# The publication boundary OAIF-QA-038 asks for: the surface the publisher uploads must itself carry
# this candidate's provenance and qualification state, so unapproved material cannot be rendered as
# normative even when every digest still matches. These names mirror the guard step in
# .github/workflows/publish.yml; a decision value the repository never granted is refused here.
BOUNDARY_STEP = "Refuse to publish a surface that does not declare its own candidate state"
# Dated 2026-12-24: normative_admission moved from SEPARATION_GATES to ADMISSIBLE_GATES by the owner
# decision recorded in governance/release-gates.json and in the record its decisions entry names. It is
# refused below unless that entry, its record file and the surface's copy of it all agree, so admitting
# it is a check rather than an omission. Dated 2026-12-26: release_authorization follows the same
# mechanism on its own evidence, and the four gates that stayed separated are refused on the same
# condition as before -- an affirmative value in any of them still stops the publication here.
SEPARATION_GATES = ("production_qualification", "consumer_cutover",
                    "independent_review", "rights_clearance")
# Each admissible gate with the affirmative literal its owner decision carries. Not one word: the
# admission reads APPROVED, the release grant reads GRANTED, and a value that is neither unresolved nor
# that gate's own literal is refused rather than waved through.
ADMISSIBLE_GATES = {"normative_admission": "APPROVED", "release_authorization": "GRANTED"}
HUMAN_DECISION = {"normative_admission": "NORMATIVE_ADMISSION_RECORDED",
                  "release_authorization": "RELEASE_AUTHORIZATION_RECORDED"}
DECISION_JOIN = "+"
# The prose label each admissible gate would carry in this_record.records_no while the surface has no
# decision to show for it. The disclaimer and the decision move together: a gate an owner decision settles
# leaves `status.NOT_ASSERTED` with it, so a surface that kept disclaiming it would hide a recorded
# decision, and one that dropped a still-open disclaimer would invent a decision nobody made.
DISCLAIMERS = {"normative_admission": "normative admission",
               "release_authorization": "release authorization"}
DECISION_WORDS = ("APPROVED", "APPROVE", "GRANTED", "GRANT", "ACCEPTED", "ACCEPT", "CERTIFIED",
                  "AUTHORIZED", "AUTHORISED", "ADMITTED", "ADOPTED", "RELEASED", "SHIPPED",
                  "QUALIFIED", "REVIEWED", "CONFORMANT", "COMPLIANT", "PASSED", "SUCCESSFUL")
OPEN_GATE = re.compile(r"\ANOT_\w+\Z")
DATE_SHAPE = re.compile(r"\A\d{4}-\d{2}-\d{2}\Z")


def decision_entry(committed, name, site=None):
    """(entry, gap) for one gate's committed decision record, mirroring the workflow's own reader.

    It is called once per gate in ADMISSIBLE_GATES, so the release grant of 2026-12-26 is held to the
    same evidence as the admission of 2026-12-24 and neither inherits the other's record.

    Red cases this returns a gap for, each one an injected condition the boundary must refuse: no
    decisions object, or no key for the gate being read; a record path outside the tree; a path with no
    file behind it, or a file the built surface does not serve; an empty actor; an actor naming an agent
    in any case; and a date that is not a bare YYYY-MM-DD string.
    """
    entry = (committed.get("decisions") or {}).get(name)
    if not isinstance(entry, dict):
        return None, f"the committed gate record carries no decisions.{name} object"
    rel = entry.get("record")
    if not isinstance(rel, str) or not rel or rel.startswith("/") or ".." in rel.split("/"):
        return None, f"decisions.{name}.record {rel!r} is not an in-tree repository path"
    if not (ROOT / rel).is_file():
        return None, f"decision record {rel} is not a file in this checkout"
    if site is not None and not (Path(site) / rel).is_file():
        return None, f"decision record {rel} is not served on the built surface"
    actor = entry.get("actor")
    if not isinstance(actor, str) or not actor.strip():
        return None, f"decisions.{name}.actor is missing or empty"
    if "agent" in actor.lower():
        return None, f"decisions.{name}.actor {actor!r} names an agent, not a decision holder"
    date = entry.get("date")
    if not isinstance(date, str) or not DATE_SHAPE.match(date):
        return None, f"decisions.{name}.date {date!r} is not a YYYY-MM-DD string"
    return entry, None


def string_values(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from string_values(value)
    elif isinstance(node, list):
        for value in node:
            yield from string_values(value)


def repository_decision_values(gates):
    """The settled values the repository itself publishes, so a derived page may render them.

    The engineers view renders each conformance vector's expected outcome (``ACCEPT``/``REFUSE``).
    Those words state what an implementation must do with an input, not what anyone decided about
    this release, so they are not approval claims. Deriving the exemption from the committed corpus
    keeps it true when a vector changes, which a hand-maintained word list would not.
    """
    values = set(gates.values())
    for path in sorted((ROOT / "conformance" / "vectors").glob("*.json")):
        outcome = json.loads(path.read_text(encoding="utf-8")).get("outcome")
        if isinstance(outcome, str):
            values.add(outcome)
    return values


STATUS_LAYERS = ("status", "status_io", "status_render")
# The primitives that reach outside a module: the repository resolver, the bytes it answers with, and
# the host the build runs on. `oaif/status.py` and `oaif/status_render.py` must answer with nothing
# here, because a record derived from an argument and a record derived from a read look identical
# until the tree moves under them.
OUTSIDE_READS = ("data_path", "listdir", "load", "lstat", "open", "python_version", "read_bytes",
                 "read_local_schema", "read_text", "repo_root", "tracked_paths", "write_bytes",
                 "write_text")
OUTSIDE_MODULES = ("io", "os", "platform", "shutil", "stat", "subprocess")
# What the template layer is allowed to be made of: markup escaping, a lexical scan, and typing.
# `__future__` is admitted because `annotations` is inert at run time and the package declares it in
# every module; it opens no door. Anything else here is a door out of the record, so the set is a
# ceiling rather than a convenience -- `pathlib` is absent because a template that can name a path can
# read one.
RENDER_ALLOWED_IMPORTS = frozenset({"__future__", "html", "re", "typing"})
TREE_READS = ("read_bytes", "read_text", "listdir", "iterdir", "rglob", "glob", "exists", "is_dir",
              "is_file", "lstat", "stat", "walk", "mkdir", "write_bytes", "write_text", "open")
HOST_BUILTINS = ("open", "__import__", "exec", "eval", "compile", "input", "breakpoint")
HOST_MODULES = ("io", "os", "pathlib", "platform", "shutil", "stat", "subprocess", "sys", "tempfile")


def layer_imports(module):
    """Which status layers a layer takes names from, whether by relative or absolute import.

    Both spellings matter: `from . import status` and `from oaif import status` are the same edge, and
    a module that imports its own package by name could re-derive the record behind the derivation's
    back. Only the layer names count, because the shared primitives in `oaif/contract.py` are taken by
    every layer on purpose.
    """
    tree = ast.parse((ROOT / "oaif" / f"{module}.py").read_text(encoding="utf-8"))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            sources = [node.module] if node.module else []
            if node.level:
                sources += [alias.name for alias in node.names]
            elif (node.module or "").split(".")[0] == "oaif":
                sources += [f"oaif.{alias.name}" for alias in node.names]
            for name in sources:
                if name in STATUS_LAYERS or (name or "").split(".")[-1] in STATUS_LAYERS:
                    found.add((name or "").split(".")[-1])
        elif isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if "oaif" in parts and STATUS_LAYERS and parts[-1] in STATUS_LAYERS:
                    found.add(parts[-1])
    return found


def layer_reads(module):
    """Every access to the tree or the host one status layer performs, as qualified names.

    Read from the syntax tree, not the text, for two reasons. A docstring is free to *discuss*
    `data_path` while only a call can use it, and `oaif/status.py` deliberately binds the names it
    re-exports without calling them, so an import is not a read. An attribute on a host module counts
    once for the module and once for the access, because `os.path.isfile` and `os.listdir` are
    different calls that both leave the module.
    """
    tree = ast.parse((ROOT / "oaif" / f"{module}.py").read_text(encoding="utf-8"))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in OUTSIDE_READS:
            found.add(node.func.id)
        elif isinstance(node, ast.Attribute):
            owner = node.value.id if isinstance(node.value, ast.Name) else ""
            if owner in OUTSIDE_MODULES or node.attr in OUTSIDE_READS:
                found.add(f"{owner}.{node.attr}")
    return found


def layer_edges(module):
    """Which status layers a layer takes names from, so the split has a stated direction.

    The templates may not read, and a template that imported the reading layer would read. Naming the
    edge rather than only the primitive is what keeps `counts = gate_value_counts(record["gates"])`
    from being quietly moved back into a page, where it would render a number the derivation never
    handed over.
    """
    tree = ast.parse((ROOT / "oaif" / f"{module}.py").read_text(encoding="utf-8"))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1:
            for name in [node.module or ""] + [alias.name for alias in node.names]:
                if name in STATUS_LAYERS:
                    found.add(name)
    return found


def layer_definitions():
    """Top-level functions each status layer defines, so one name cannot live in two of them.

    A copy is how a split decays: the record keeps rendering from the old one and the new module
    becomes the file nobody reads. Only functions count, because the re-exported constants and readers
    are bound by import on purpose.
    """
    found = {}
    for module in STATUS_LAYERS:
        tree = ast.parse((ROOT / "oaif" / f"{module}.py").read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
                found.setdefault(node.name, []).append(module)
    return found


def boundary_problems(site, revision, gates=None):
    """Audit a written surface for candidate provenance; return every reason to refuse to upload it.

    This reads the bytes on disk -- the artifact ``actions/upload-pages-artifact`` would publish --
    rather than the generator's in-memory blobs, because a generator that stopped rendering the
    candidate banner still produces a surface byte-consistent with its own record, and no digest
    check can see that a state declaration went missing.

    ``gates`` is the committed gate record the audit is measured against, read from the tree when it is
    not given. The parameter exists for the injected red cases in
    ``test_publication_boundary_refuses_every_injected_release_state``: a refusal the suite can only
    reach by editing ``governance/release-gates.json`` is a refusal nobody verifies, so the injected
    record arrives as data instead. The CI step has no such parameter and reads one file; what this
    mirror proves is that the conditions are enumerated and reachable, which the step's own body is
    asserted against in ``PublishWorkflowChecks.test_exactly_one_uploaded_surface_and_it_is_not_the_repository``.
    """
    site = Path(site)
    problems = []
    record = json.loads((site / status.STATUS_FILE).read_text(encoding="utf-8"))
    committed = (json.loads((ROOT / "governance" / "release-gates.json").read_text(encoding="utf-8"))
                 if gates is None else gates)
    served = json.loads((site / "governance" / "release-gates.json").read_text(encoding="utf-8"))
    if record["commit"] != revision:
        problems.append(f"surface names {record['commit']}, the run resolved {revision}")
    if record["candidate_state"] != committed["status"]:
        problems.append(f"candidate state {record['candidate_state']!r} is not the committed "
                        f"{committed['status']!r}")
    if record["candidate_version"] != committed["candidate_version"]:
        problems.append("candidate version is not the committed one")
    if served != committed:
        problems.append("the served gate record is not the committed gate record")
    if record["gates"] != committed["gates"]:
        problems.append("the published gates are not the committed gate values verbatim")
    for name in SEPARATION_GATES:
        value = committed["gates"].get(name)
        if not (OPEN_GATE.match(value or "") or value == "BLOCKED"):
            problems.append(f"gate {name} is {value!r}, so this is no longer a candidate surface")
    evidenced = {}
    for name, admitted in ADMISSIBLE_GATES.items():
        value = committed["gates"].get(name)
        if OPEN_GATE.match(value or ""):
            continue
        if value != admitted:
            problems.append(f"gate {name} is {value!r}, which is neither an unresolved state nor the "
                            f"{admitted!r} this route can evidence for it")
            continue
        entry, gap = decision_entry(committed, name, site)
        if gap:
            problems.append(f"gate {name} is {value} without its decision record: {gap}")
        else:
            evidenced[name] = {key: entry[key] for key in ("record", "date", "actor")}
    this = record["this_record"]
    # The token follows the committed evidence, both ways and over every evidenced gate: an admitted gate
    # whose surface still says NONE_RECORDED hides a recorded decision, a recorded token with no entry
    # behind it invents one, and a token that keeps a withdrawn decision claims one nobody left standing.
    wanted = (DECISION_JOIN.join(HUMAN_DECISION[name] for name in sorted(evidenced)) if evidenced
              else "NONE_RECORDED")
    if this["human_decision"] != wanted:
        problems.append(f"the record states {this['human_decision']!r}, not the {wanted!r} the gate "
                        "record supports")
    for name in ADMISSIBLE_GATES:
        if this.get(f"{name}_decision") != evidenced.get(name, "NOT_RECORDED"):
            problems.append(f"the record does not copy the committed decisions.{name} entry verbatim")
    if this["verification_verdict"] != "NOT_EVALUATED_BY_THIS_RECORD":
        problems.append(f"the record evaluates the hosted verdict: {this['verification_verdict']!r}")
    for omitted in ("production qualification", "independent review", "signing or provenance"):
        if omitted not in this["records_no"]:
            problems.append(f"the record no longer disclaims {omitted!r}")
    # Dated 2026-12-26: the disclaimer and the decision move together, so a surface that still disclaims
    # the release authorization its own gate record evidences is as false as one that invents it.
    if "release_authorization" in evidenced and "release authorization" in this["records_no"]:
        problems.append("the record disclaims a release authorization its own gate record evidences")
    pages = sorted(p.relative_to(site).as_posix() for p in site.rglob("*.html") if p.is_file())
    if "index.html" not in pages:
        problems.append("the built surface has no landing page")
    index = (site / "index.html").read_text(encoding="utf-8")
    for name, value in sorted(committed["gates"].items()):
        # The admitted value is rendered on the same terms as an unresolved one, so a page that drops or
        # softens the row fails here once the word scan below stops seeing APPROVED or GRANTED as an
        # offender. Dated 2026-12-26, that covers the release row as well as the admission row.
        if OPEN_GATE.match(value) or value == "BLOCKED" or value in ADMISSIBLE_GATES.values():
            if f"<td><code>{name}</code></td><td>{value}</td>" not in index:
                problems.append(f"gate {name}={value} is not rendered on the landing page")
    allowed = repository_decision_values(committed["gates"])
    for rel in pages + [status.STATUS_FILE]:
        raw = (site / rel).read_text(encoding="utf-8")
        for token, label in ((record["candidate_state"], "candidate state"),
                             (revision, "published revision"),
                             (record["candidate_version"], "candidate version"),
                             (this["human_decision"], "no human decision"),
                             (this["verification_verdict"], "verdict not evaluated")):
            if token not in raw:
                problems.append(f"{rel} does not carry its {label} ({token!r})")
        if "candidate" not in raw:
            problems.append(f"{rel} never says it is a candidate")
        for word in DECISION_WORDS:
            if word in allowed:
                continue
            if f">{word}<" in raw or f'"{word}"' in raw:
                problems.append(f"{rel} presents {word} as a decision value")
    return problems


class StatusRecordChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.files = status.build(COMMIT)
        cls.gates = json.loads((ROOT / "governance" / "release-gates.json").read_text(encoding="utf-8"))
        cls.paths = {item["path"]: item for item in cls.record["published"]["files"]}

    def test_record_is_derived_from_committed_state(self):
        self.assertEqual(self.record["oaif_version"], __version__)
        self.assertEqual(self.record["candidate_version"], self.gates["candidate_version"])
        self.assertEqual(self.record["candidate_state"], self.gates["status"])
        self.assertEqual(self.record["gates"], self.gates["gates"])
        self.assertEqual(self.record["commit"], COMMIT)
        self.assertEqual(self.record["format"], status.SITE_FORMAT)
        # The record is derived in `oaif/status.py`, and that sentence is only worth checking because
        # the module that derives it reads nothing: every byte arrives through `oaif/status_io.py` and
        # every page through `oaif/status_render.py`. A derivation that could reach the tree directly
        # would let a record and a page disagree about the same committed file, which is what the
        # separation exists to prevent. `oaif.status` stays the one address the publisher and this
        # suite resolve, so each re-exported name has to be the layer's own object and not a copy.
        self.assertEqual(layer_reads("status"), set(),
                         f"the derivation reaches the tree or the host itself: "
                         f"{sorted(layer_reads('status'))}")
        self.assertEqual(layer_edges("status"), {"status_io", "status_render"},
                         "the module that derives the record is no longer the only point the two "
                         "layers are composed at")
        duplicated = {name: modules for name, modules in layer_definitions().items() if len(modules) > 1}
        self.assertEqual(duplicated, {}, f"a status name is defined by more than one layer: {duplicated}")
        for name in ("binding_catalog", "conformance_corpus", "directory_members", "obligation_rows",
                     "provenance_files", "read_published", "toolchain_identity", "tracked_paths",
                     "verify_site", "write_site"):
            self.assertIs(getattr(status, name), getattr(status_io, name),
                          f"oaif.status.{name} is a second definition, not the reading layer's own")
        for name in ("landing_page", "role_views"):
            self.assertIs(getattr(status, name), getattr(status_render, name),
                          f"oaif.status.{name} is a second definition, not the template's own")

    def test_profile_and_catalog_counts_match_the_checker(self):
        profiles = self.record["profiles"]
        self.assertEqual(profiles["group_counts"], {k: len(v) for k, v in PROFILE_GROUPS.items()})
        self.assertEqual(profiles["groups"], {k: sorted(v) for k, v in PROFILE_GROUPS.items()})
        self.assertEqual(profiles["total"], len(ALL_PROFILES))
        self.assertEqual(sum(profiles["group_counts"].values()), len(ALL_PROFILES))
        summary = catalog_summary()
        for key in ("catalog_entries", "executable_slices", "planned_not_tested",
                    "fully_qualified", "completion", "qualification"):
            self.assertEqual(self.record["bindings"][key], summary[key])
        self.assertEqual(self.record["bindings"]["unqualified_entries"], len(summary["unqualified_ids"]))

    def test_unresolved_gate_values_pass_through_verbatim(self):
        source = self.gates["gates"]
        open_values = sorted({value for value in source.values() if value.startswith("NOT_")})
        payload = json.dumps(self.record, sort_keys=True)
        for value in open_values:
            with self.subTest(gate=value):
                self.assertIn(f'"{value}"', payload)
        self.assertEqual(sorted({value for value in self.record["gates"].values() if value.startswith("NOT_")}),
                         open_values, "the published record must not hide an unresolved gate")
        for key, value in source.items():
            self.assertEqual(self.record["gates"][key], value)

    def test_no_recorded_field_asserts_approval_or_acceptance(self):
        # Anything this generator states itself must read as an unresolved candidate state.
        # Governance values are only ever a verbatim copy of the committed gate record, so a
        # future decision belongs to that record and is never invented, softened or implied here.
        derived = {key: value for key, value in self.record.items()
                   if key not in ("gates", "candidate_state", "candidate_version")}
        for value in string_values(derived):
            with self.subTest(value=value[:70]):
                self.assertNotIn(value.strip().upper(), CLAIMS)
        self.assertEqual(self.record["gates"], self.gates["gates"])
        self.assertEqual(self.record["candidate_state"], self.gates["status"])
        # One pair per gate this route can publish as settled, each read from the committed record on its
        # own evidence. Red cases for either gate, each of which moves the expected value below: the gate
        # keeps its affirmative literal but its decisions entry is deleted; that entry's record path names
        # no file in the tree; its actor is empty or spells "agent" in any case; its date reads
        # 2026-12-26T00:00 rather than a bare YYYY-MM-DD.
        evidenced = []
        for name, admitted in ADMISSIBLE_GATES.items():
            with self.subTest(gate=name):
                entry, gap = decision_entry(self.gates, name)
                settled = self.gates["gates"].get(name) == admitted and not gap
                self.assertEqual(self.record["this_record"][f"{name}_decision"],
                                 "NOT_RECORDED" if not settled
                                 else {key: entry[key] for key in ("record", "date", "actor")},
                                 "the published decision field is not the committed decisions entry verbatim")
                if settled:
                    evidenced.append(name)
        self.assertEqual(self.record["this_record"]["human_decision"],
                         DECISION_JOIN.join(HUMAN_DECISION[name] for name in sorted(evidenced))
                         if evidenced else "NONE_RECORDED",
                         "the decision token must follow the committed evidence, in both directions")
        # Dated 2026-12-26: the tuple and the decision moved together, exactly as they did on 2026-12-24.
        # A surface that still disclaimed an evidenced release authorization would be stating a falsehood
        # about its own record, and one that dropped a disclaimer the gate record leaves open would be
        # claiming a decision nobody made; `boundary_problems` refuses both directions at the surface.
        for name in ADMISSIBLE_GATES:
            if name in evidenced:
                self.assertNotIn(DISCLAIMERS[name], self.record["this_record"]["records_no"],
                                 f"the record still disclaims the {name} the gate record evidences")
        for omitted in ("production qualification", "independent review", "signing or provenance"):
            self.assertIn(omitted, self.record["this_record"]["records_no"],
                          f"the record no longer disclaims {omitted!r}")
        self.assertEqual(self.record["this_record"]["records_no"], list(status.NOT_ASSERTED))
        self.assertEqual(self.record["this_record"]["verification_verdict"], "NOT_EVALUATED_BY_THIS_RECORD")

    def test_publication_boundary_refuses_every_injected_release_state(self):
        """The grant is publishable on evidence only, so each way that evidence can fail stays red.

        Injected conditions, one per refusal this fold added or kept, and each one a state the committed
        gate record does not hold today: ``GRANTED`` with no ``decisions`` entry at all; an entry whose
        record path is absent from the checkout; an entry whose record is in the tree but not served on the
        built surface; an ``actor`` naming an agent in any case; a ``date`` of ``2026-12-26T00:00``; a
        surface whose decision token still says ``NONE_RECORDED`` while the gate record evidences the
        grant; a ``RECORDED`` token with no entry behind it; the token naming a decision that was
        withdrawn; ``production_qualification: COMPLETE`` and every other affirmative value in a separated
        gate; a gate value that is neither unresolved nor that gate's own literal; and a surface whose
        copied gate values differ from the committed file.

        Nothing here approves the grant. It is the refusal that is being measured, so every case is a
        record that would have to be false for the boundary to let a page through.
        """
        unserved = ".github/workflows/publish.yml"  # in the tree, never on the surface
        self.assertTrue((ROOT / unserved).is_file())
        self.assertNotIn(unserved, self.paths)

        def gate_record(**changes):
            """The committed gate record with each dotted path replaced; a None value deletes the key."""
            document = json.loads(json.dumps(self.gates))
            for path, value in changes.items():
                node = document
                keys = path.split(".")
                for key in keys[:-1]:
                    node = node[key]
                if value is None:
                    node.pop(keys[-1], None)
                else:
                    node[keys[-1]] = value
            return document

        cases = {
            "grant with no decisions entry": (
                gate_record(**{"decisions.release_authorization": None}),
                "carries no decisions.release_authorization object"),
            "grant whose record is absent from the checkout": (
                gate_record(**{"decisions.release_authorization.record": "governance/no-such-record.md"}),
                "is not a file in this checkout"),
            "grant whose record is not served on the surface": (
                gate_record(**{"decisions.release_authorization.record": unserved}),
                "is not served on the built surface"),
            "grant whose actor is empty": (
                gate_record(**{"decisions.release_authorization.actor": "  "}),
                "actor is missing or empty"),
            "grant whose actor names an agent in mixed case": (
                gate_record(**{"decisions.release_authorization.actor": "Delegated_Agent"}),
                "names an agent"),
            "grant with a timestamp instead of a date": (
                gate_record(**{"decisions.release_authorization.date": "2026-12-26T00:00"}),
                "is not a YYYY-MM-DD string"),
            "grant that also claims the admission literal": (
                gate_record(**{"gates.release_authorization": "APPROVED"}),
                "neither an unresolved state nor the 'GRANTED'"),
            "production qualification COMPLETE": (
                gate_record(**{"gates.production_qualification": "COMPLETE"}),
                "no longer a candidate surface"),
            "consumer cutover AUTHORISED": (
                gate_record(**{"gates.consumer_cutover": "AUTHORISED"}), "no longer a candidate surface"),
            "independent review COMPLETED": (
                gate_record(**{"gates.independent_review": "COMPLETED"}), "no longer a candidate surface"),
            "rights clearance CLEARED": (
                gate_record(**{"gates.rights_clearance": "CLEARED"}), "no longer a candidate surface"),
        }
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "site"
            status.write_site(site, self.files)
            self.assertEqual(boundary_problems(site, COMMIT), [],
                             "the honest surface no longer clears its own boundary")
            for label, (document, expected) in sorted(cases.items()):
                with self.subTest(case=label):
                    problems = boundary_problems(site, COMMIT, document)
                    self.assertTrue(any(expected in p for p in problems),
                                    f"{label} was accepted: {problems}")
            status_path = site / status.STATUS_FILE
            honest = json.loads(status_path.read_text(encoding="utf-8"))
            withdrawn = gate_record(**{"gates.release_authorization": "NOT_GRANTED",
                                        "decisions.release_authorization": None})

            def record_with(**this_changes):
                """The served record's `this_record` rewritten, then re-serialised to the built surface."""
                document = json.loads(json.dumps(honest))
                for key, value in this_changes.items():
                    if value is None:
                        document["this_record"].pop(key, None)
                    else:
                        document["this_record"][key] = value
                status_path.write_bytes(canonical(document) + b"\n")
                return document

            for label, changes, injected, expected in (
                ("evidenced grant the surface still reports as NONE_RECORDED",
                 {"human_decision": "NONE_RECORDED", "release_authorization_decision": "NOT_RECORDED"},
                 None, "not the 'NORMATIVE_ADMISSION_RECORDED+RELEASE_AUTHORIZATION_RECORDED'"),
                ("RECORDED token naming a decision the gate record no longer evidences",
                 {}, withdrawn, "not the 'NORMATIVE_ADMISSION_RECORDED' the gate record supports"),
                ("invented decision field beside an absent entry",
                 {"release_authorization_decision": self.gates["decisions"]["release_authorization"]},
                 withdrawn, "does not copy the committed decisions.release_authorization entry verbatim"),
                ("surface that stops disclaiming production qualification",
                 {"records_no": [s for s in status.NOT_ASSERTED if s != "production qualification"]},
                 None, "the record no longer disclaims 'production qualification'"),
                ("surface that still disclaims the evidenced grant",
                 {"records_no": list(status.NOT_ASSERTED) + ["release authorization"]},
                 None, "disclaims a release authorization its own gate record evidences"),
                ("copied gate values that differ from the committed file",
                 {}, gate_record(**{"gates.normative_admission": "NOT_APPROVED"}),
                 "not the committed gate values verbatim"),
            ):
                with self.subTest(case=label):
                    record_with(**changes)
                    problems = boundary_problems(site, COMMIT, injected)
                    self.assertTrue(any(expected in p for p in problems),
                                    f"{label} was accepted: {problems}")
            status_path.write_bytes(canonical(honest) + b"\n")
            self.assertEqual(boundary_problems(site, COMMIT), [],
                             "the audit did not clear once the injected records were removed")

    def test_declared_schema_identities_are_backed_by_published_paths(self):
        """Every committed schema that declares a site identity is served at exactly that path.

        Widened 2026-12-24 [PRD-140] from a `schemas/` listing to every committed schema in the tree.
        The old census walked one directory, so a schema that moved out of it kept declaring the
        identity the directory used to give it and nothing objecting: `grammar/contract-manifest.schema.json`
        moved on 2026-12-22 with its blob unchanged and its `$id` therefore pointed at a Pages path no
        build emitted. An identity outside the published base is not a Pages address and is not served:
        the `oaif:artifact/...` identities under `extensions/schemas/` are counted and named below, so
        the exclusion is a measured figure rather than a directory the census forgot to walk.
        """
        base = status.PAGES_BASE_URL + "/"
        declared, offsite = {}, {}
        for rel in status.committed_schema_paths():
            artifact_id = status.declared_identity(rel)
            if not artifact_id:
                continue
            (declared if artifact_id.startswith(base) else offsite)[rel] = artifact_id
        self.assertTrue(declared)
        grammar_path = "collection/dialect4/schema.json"
        self.assertIn(grammar_path, declared, "normative grammar has no published canonical identity")
        self.assertNotEqual(declared[grammar_path], declared["schemas/interface.schema.json"],
                            "normative and compatibility schemas share one identity")
        # Anti-vacuity for the widening: a census that still only saw `schemas/` would pass every
        # assertion below while being exactly the census that missed the moved schema.
        self.assertTrue([rel for rel in declared if not rel.startswith("schemas/")],
                        "the widened identity census reaches no schema outside schemas/, so the "
                        "widening is untested and a moved schema is invisible to it again")
        self.assertTrue(offsite, "no committed schema declares an identity outside the published "
                                 "base, so the exclusion below would be vacuous")
        for rel, artifact_id in declared.items():
            with self.subTest(schema=rel):
                raw = (ROOT / rel).read_bytes()
                item = self.paths[artifact_id[len(base):]]
                self.assertEqual(item["source"], rel)
                self.assertEqual(item["canonical_id"], artifact_id)
                self.assertEqual(item["sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(item["bytes"], len(raw))
                self.assertIn((item["path"], raw), self.files)
        for rel, artifact_id in sorted(offsite.items()):
            with self.subTest(offsite_schema=rel):
                self.assertNotIn(artifact_id, self.record["published"]["canonical_schema_ids"],
                                 "a non-Pages identity is published as if it were a site address")
        self.assertEqual(len(declared), len(self.record["published"]["canonical_schema_ids"]))
        self.assertEqual(set(declared.values()), set(self.record["published"]["canonical_schema_ids"]))
        self.assertEqual([name for name in os.listdir(ROOT / "schemas") if (ROOT / "schemas" / name).is_dir()],
                         [], "every canonical identity path must be generated, not copied from the tree")

    def test_surface_publishes_the_specification_and_nothing_secret_shaped(self):
        for item in self.record["published"]["files"]:
            if "source" in item:
                self.assertTrue((ROOT / item["source"]).is_file())
            else:
                self.assertEqual(item["generated"], "oaif/status.py")
        blobs = dict(self.files)
        for item in self.record["published"]["files"]:
            parts = item["path"].split("/")
            self.assertFalse(item["path"].startswith("/"))
            self.assertNotIn("..", parts)
            self.assertFalse([part for part in parts if part.startswith(".")])
            raw = blobs[item["path"]]
            self.assertEqual(item["sha256"], hashlib.sha256(raw).hexdigest())
            for shape in SECRET_SHAPES:
                self.assertNotIn(shape, raw)
        spec = {item["source"] for item in self.record["published"]["files"]
                if item.get("source", "").startswith("specification/")}
        self.assertEqual(spec, {f"specification/{n}" for n in sorted(os.listdir(ROOT / "specification"))})
        # The generated half of the surface is exactly the landing page and the audience pages the
        # template layer declares it renders, and every other artifact is a committed file pinned to
        # the repository path it was read from. This is the intended set stated once, not inferred
        # from what the build happened to emit.
        generated = {item["path"] for item in self.record["published"]["files"] if "generated" in item}
        self.assertEqual(generated, {self.record["published"]["index_path"]}
                         | {f"{status.VIEWS_DIR}/{name}" for name in status.ROLE_VIEWS},
                         "the generated half of the surface is not the declared page set")
        paths = {item["path"] for item in self.record["published"]["files"]}
        sources = {item["source"] for item in self.record["published"]["files"] if "source" in item}
        self.assertTrue(sources <= paths,
                        "an artifact is published from a file the surface itself does not serve: "
                        f"{sorted(sources - paths)}")
        self.assertNotIn(self.record["published"]["status_path"], generated,
                         "status.json is served beside the manifest, not listed inside it")
        # Each generated page credits the module the publishing workflow runs, and nothing else: the two
        # layers hold definitions rather than published provenance, so a reader is never sent to check
        # the surface against a file the record does not derive it from. The freeze manifest does carry
        # the layer paths, because they are tracked repository content, and that is the inventory's
        # claim rather than this one.
        for path in sorted(generated):
            raw = blobs[path]
            with self.subTest(artifact=path):
                self.assertEqual(self.paths[path]["generated"], "oaif/status.py")
                for layer in ("oaif/status_io.py", "oaif/status_render.py"):
                    self.assertNotIn(layer.encode("utf-8"), raw,
                                     f"{path} attributes published bytes to {layer!r}")

    # Measured over the published governance records at base 84848b9 with the same scan the block
    # below runs: 99 occurrences naming 27 distinct test sources, beside 17 marked citations. A
    # ratchet, not a threshold -- it may only fall, and every fall is one span converted to the
    # marker inside `governance/`, a tree the citation-discipline lane does not own.
    UNMARKED_TEST_SPAN_BOUND = 99

    def unmarked_test_span_occurrences(self, text):
        """``(line, path)`` for every inline code span naming a committed test source, unmarked.

        Occurrences rather than paths: a path cited by four records publishes its module once, so a
        per-path census under-reports the number of places an author chose the plain spelling, and it
        is silent about a record whose citation duplicates a path some other citation already serves.
        Marked spans cannot appear here -- ``PATHISH_RX`` refuses a leading ``@`` -- which is exactly
        the property that makes the plain form an escape and this census its only counter.
        """
        found = []
        for number, line in enumerate(text.splitlines(), 1):
            for token in status.CODE_RX.findall(line):
                token = token.strip()
                if not status.PATHISH_RX.match(token) or "://" in token:
                    continue
                if not token.startswith("tests/"):
                    continue
                if not (ROOT / token).is_file():
                    continue
                found.append((number, token))
        return found

    def test_every_published_document_citation_is_published_or_recorded(self):
        """Both citation forms must resolve, so no published document carries a dead reference.

        The shipped truth is: a Markdown link is resolved against the citing document and is
        either published or listed under ``document_citations``; an inline code span names a
        repository path from the root, and when it matches a committed file it is published. A
        path-shaped code span that matches no committed file is prose, so it is neither published
        nor recorded as a gap.
        """
        paths = {item["path"] for item in self.record["published"]["files"]}
        recorded = {(c["cited_from"], c["citation"]) for c in self.record["document_citations"]["not_published"]}
        docs = [item["path"] for item in self.record["published"]["files"]
                if item.get("source", "").endswith(".md")]
        self.assertTrue(docs)
        for doc_rel in docs:
            text = (ROOT / doc_rel).read_text(encoding="utf-8")
            for target in LINK_RX.findall(text):
                if "://" in target or target.startswith(("#", "/", "mailto:", "data:")):
                    continue
                bare = target.split("#", 1)[0].split("?", 1)[0]
                if not bare:
                    continue
                rel = normpath(join(dirname(doc_rel), bare))
                if rel.startswith(".."):
                    continue
                if (doc_rel, rel) in recorded:
                    continue
                if rel in paths:
                    continue
                if (ROOT / rel).is_dir():
                    # A cited directory is satisfied file by file, which is the only reason its
                    # former recorded gap is gone; an unpublished member would keep the gap open.
                    members, skipped = status.directory_members(rel)
                    self.assertEqual(skipped, [], f"{doc_rel}: {rel} still has unpublished members")
                    self.assertTrue(members, f"{doc_rel}: {rel} published nothing")
                    self.assertEqual([m for m in members if m not in paths], [],
                                     f"{doc_rel}: cited directory {rel} is not fully served")
                    continue
                self.fail(f"{doc_rel}: cited {rel} is neither published nor recorded")
            for rel in status.inline_code_citations(text.encode("utf-8")):
                if not (ROOT / rel).is_file():
                    self.assertNotIn((doc_rel, rel), recorded,
                                     f"{doc_rel}: prose {rel} must not be recorded as a citation gap")
                    continue
                self.assertIn(rel, paths, f"{doc_rel}: inline code path {rel} is unpublished")

        # O2-008: the same closure read from the other side. Every assertion above asks whether a
        # citation the record *does* carry resolves. None of them can see a citation that was left
        # unmarked, because the marked form is invisible to this path by construction: `PATHISH_RX`
        # refuses a leading "@", so `@identity tests/x.py` never enters `inline_code_citations` and
        # an unmarked `tests/x.py` never enters `identity_citations`. The two enumerations are
        # disjoint, and an author escaping owner decision F-11's marker picks the plain spelling --
        # which publishes the module's bytes instead of recording its digest. The class was already
        # visible only through the surface arithmetic in
        # ``test_published_surface_stays_inside_its_early_warning_margin``, i.e. reported per path
        # and only when the whole-tree byte total crossed; this block reports it per occurrence.
        governance_docs = [d for d in docs if d.startswith("governance/")]
        escapes = []
        marked = 0
        for doc_rel in governance_docs:
            text = (ROOT / doc_rel).read_text(encoding="utf-8")
            marked += len(status.identity_citations(text.encode("utf-8")))
            escapes += [(doc_rel, line, rel) for line, rel in self.unmarked_test_span_occurrences(text)
                        if rel in paths]
        # Both halves must be non-empty or the comparison below is vacuous in either direction: no
        # markers means the route under test was withdrawn from the records, no findings means this
        # enumerator lost the shape it exists to catch.
        self.assertTrue(governance_docs, "no governance document is on the published surface")
        self.assertTrue(marked, "no published governance record carries an `@identity` marker, so "
                        "there is no marked form left for the plain one to bypass")
        self.assertTrue(escapes, "the unmarked-span census reports nothing over a surface that "
                        f"still carries {marked} marked citations: either every plain test-source "
                        "citation was converted (then lower this block's bound to zero and say so) "
                        "or the enumerator stopped seeing the shape")
        self.assertLessEqual(len(escapes), self.UNMARKED_TEST_SPAN_BOUND,
                             f"{len(escapes)} unmarked plain spans in published governance records "
                             f"name test sources the surface serves, against the recorded bound "
                             f"{self.UNMARKED_TEST_SPAN_BOUND}; each is a citation that could carry "
                             f"`@identity` and pays the module's bytes because it does not. First "
                             f"five: {escapes[:5]}")
        # The differential the census is worthless without: a span invented here, in memory, over a
        # path already inside the published set, must be reported -- and the same span carrying the
        # marker must not be. The two strings differ by the marker and nothing else, so what is
        # measured is the marker, not the fixture. No file in the tree is edited to obtain a case.
        sample = escapes[0][2]
        self.assertIn(sample, paths, "the differential's sample left the published set")
        plain = f"prose `{sample}` prose\n"
        self.assertEqual([(line, rel) for line, rel
                          in self.unmarked_test_span_occurrences(plain) if rel in paths],
                         [(1, sample)],
                         "a synthetic unmarked test-source span was not reported as a finding")
        self.assertEqual(self.unmarked_test_span_occurrences(
            plain.replace(f"`{sample}", f"`@identity {sample}")), [],
            "the marked form of the same span still reads as an escape, so the census measures the "
            "path rather than the marker")

    def test_published_surface_stays_inside_its_early_warning_margin(self):
        """Trip while prose can still be compacted, not only when the publisher refuses.

        The caps in ``oaif/status.py`` are a refusal, so a wave learns it overshot the surface only after
        the prose is committed and the build fails. Owner decision F-10 of 2026-12-22 keeps the closure
        rule untouched and adds this bound instead: reaching four fifths of either cap is a failure here
        while there is still room to de-span a token or narrow a citation.

        Dated 2026-12-25, when the same margin became a publisher refusal too: the sentence above about
        learning only at the cap describes the state F-10 left, not the state this file now pins. Both
        readings of the bound are kept on purpose -- this assertion enumerates every bound a surface
        busted and says what caused it, while ``test_publication_refuses_past_the_early_warning_margin``
        below stops the site from being written at all. A wave therefore learns twice, in different
        detail, and cannot publish between the two.
        """
        built = self.record["published"]
        # One derivation, shared with the publisher: the refusal at ``--site`` and this assertion can no
        # longer drift apart, because both read the same two constants.
        file_ceiling = status.EARLY_WARNING_FILES
        byte_ceiling = status.EARLY_WARNING_BYTES
        # One run reports every bound the surface busted, not just the first. A sequential pair of
        # asserts let a surface that overshot both -- which is what happened at the red run, where
        # 9,288,502 bytes stood past an 8,388,608-byte ceiling -- arrive as a single file-count
        # failure and understate the breach.
        for bound, measured, ceiling, cap, advice in (
            ("file_count", built["file_count"], file_ceiling, status.MAX_SITE_FILES,
             "a directory citation was added rather than a file one"),
            ("total_bytes", built["total_bytes"], byte_ceiling, status.MAX_SITE_BYTES,
             "a cited directory dragged whole trees onto the surface"),
        ):
            with self.subTest(bound=bound):
                self.assertLessEqual(measured, ceiling,
                                     f"the published surface is {measured} {bound} against the "
                                     f"{cap} cap, past the {ceiling} early-warning ceiling; {advice}")

    def test_record_shape_and_serialisation_are_stable(self):
        self.assertEqual(tuple(sorted(self.record)), RECORD_SHAPE)
        self.assertEqual(sorted(self.record["published"]),
                         ["base_url", "canonical_schema_ids", "file_count", "files", "index_path",
                          "status_path", "total_bytes"])
        self.assertEqual(self.record["published"]["index_path"], "index.html")
        for item in self.record["published"]["files"]:
            self.assertTrue({"bytes", "path", "sha256"} <= set(item))
            self.assertEqual(
                set(item) - {"bytes", "path", "sha256", "canonical_id", "source", "generated"},
                set(), "a published entry carries a field the record does not declare")
            named = {"source", "generated"} & set(item)
            self.assertIn(named, ({"source"}, {"generated"}),
                          "a published file is either a committed repository file or generated")
        self.assertEqual(self.record["published"]["file_count"], len(self.record["published"]["files"]))
        self.assertEqual(self.record["published"]["status_path"], "status.json")
        again, files = status.build(COMMIT)
        self.assertEqual(canonical(again), canonical(self.record))
        self.assertEqual(files, self.files)
        self.assertEqual(files[-1][0], "status.json")
        payload = files[-1][1]
        self.assertTrue(payload.endswith(b"\n") and not payload.endswith(b"\n\n"))
        self.assertEqual(json.loads(payload.decode("utf-8")), self.record)
        self.assertEqual(payload, canonical(self.record) + b"\n")

    def test_ps_gate_provenance_records_are_published(self):
        """The record cites governance files, so the site must serve them for a reader to check.

        A published statement says the gate values are copied verbatim from
        governance/release-gates.json. That claim is only checkable if the file itself is served;
        this compares the served bytes with the committed bytes. It approves nothing and records no
        decision about any gate.
        """
        provenance = status.provenance_files(self.record["candidate_version"])
        self.assertEqual(provenance[0], "governance/release-gates.json")
        self.assertIn("governance/", provenance[1])
        self.assertTrue(any(provenance[0] in line for line in self.record["statements"]),
                        "the record makes a verbatim claim about a file it does not name")
        blobs = dict(self.files)
        for rel in provenance:
            with self.subTest(provenance=rel):
                item = self.paths[rel]
                self.assertEqual(item["source"], rel)
                raw = (ROOT / rel).read_bytes()
                self.assertEqual(item["sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(blobs[rel], raw, "the served bytes differ from the committed file")
        served = json.loads(blobs[provenance[0]].decode("utf-8"))
        self.assertEqual(self.record["gates"], served["gates"], "the published gates are not the file verbatim")
        self.assertEqual(self.record["candidate_version"], served["candidate_version"])
        self.assertEqual(self.record["candidate_state"], served["status"])
        named = [p for p in self.record["this_record"]["derived_from"]
                 if not p.startswith("oaif/") and not p.endswith("/")]
        self.assertTrue(named, "the record names no committed provenance file")
        for rel in named:
            self.assertIn(rel, self.paths, f"{rel} is cited as provenance but not served")

    def test_ps_cited_example_model_files_are_served_individually(self):
        """A cited directory is served file by file, and the recorded gap clears only because of that."""
        cited = "examples/bindings/models"
        members, skipped = status.directory_members(cited)
        self.assertTrue(members, "the cited example-model directory yielded nothing publishable")
        self.assertEqual(skipped, [], "a cited directory member was left unpublished without a record")
        on_disk = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / cited).iterdir() if p.is_file())
        self.assertEqual(members, on_disk, "the published set is not the whole cited directory")
        blobs = dict(self.files)
        for rel in members:
            with self.subTest(model=rel):
                raw = (ROOT / rel).read_bytes()
                self.assertEqual(self.paths[rel]["sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(blobs[rel], raw)
        gaps = [c for c in self.record["document_citations"]["not_published"]
                if c["citation"].startswith(cited)]
        self.assertEqual(gaps, [], "the directory gap was recorded while its files are now served")
        rows = [c for c in self.record["document_citations"]["published"]
                if c.get("via_directory") == cited]
        # A member may be cited through the directory by several documents; each contributes one row.
        # The invariant is that the cited members are exactly the served set, so compare as a set.
        self.assertEqual(sorted({c["citation"] for c in rows}), members)
        self.assertTrue(any(c["cited_from"] == "bindings/README.md" for c in rows))

    # Composed from the declared version, not spelled: tests/test_version_authority.py refuses a
    # second version authority in this suite.
    MATRIX_DOC = f"governance/relocation/release-acceptance-matrix-{__version__}.md"

    def derive_with_span(self, span):
        """Re-derive the citation closure over one governance document carrying an extra code span.

        Two names are replaced, both for a stated reason, and neither is the rule under test. The
        document's committed bytes are returned with the caller's span appended, so no file in the
        tree is edited to obtain a case. The test directory's wildcard is answered with no members in
        case a wave reintroduces one: a ``tests/`` span serves every module in the tree whatever any
        single span says, which would make the pair measure the directory instead of the marker.
        """
        doc = self.MATRIX_DOC
        real = status_io.read_published

        def read_published(rel):
            return real(rel) + span if rel == doc else real(rel)

        def directory_members(rel):
            return ([], []) if rel == "tests" else status_io.directory_members(rel)

        with mock.patch.object(status, "read_published", side_effect=read_published), \
                mock.patch.object(status, "directory_members", side_effect=directory_members):
            files, _blobs, _ids, citations = status.surface(self.record["candidate_version"])
        return {item["path"] for item in files}, citations, sum(item["bytes"] for item in files)

    def test_ps_identity_reference_publishes_no_test_source(self):
        """A marked test citation pins a digest and adds no bytes; the same span unmarked publishes.

        Owner decision F-11 of 2026-12-24 answered the surface-budget pressure with a citation rule
        rather than a raised ceiling: ``@identity <path>`` names the test source a governance claim was
        measured against, records its digest at the revision the record builds, and serves none of its
        bytes. Both builds below differ from one another by the marker and nothing else, so the pair
        measures the marker -- not a mock -- as the thing that withheld the module.
        """
        rel = "tests/evidence_class_samples.py"
        raw = (ROOT / rel).read_bytes()
        committed_rows = [r for r in self.record["document_citations"]["identity"]
                          if r["citation"] == rel]
        self.assertEqual(len(committed_rows), 1,
                         "this wave's conversion stopped marking the module the differential measures")
        paths_plain, citations_plain, bytes_plain = self.derive_with_span(f"\n`{rel}`\n".encode("utf-8"))
        paths_marked, citations_marked, bytes_marked = self.derive_with_span(
            f"\n`@identity {rel}`\n".encode("utf-8"))
        self.assertIn(rel, paths_plain, "an ordinary code span stopped publishing the file it cites")
        self.assertNotIn(rel, paths_marked, "an identity reference served the bytes it withholds")
        self.assertNotIn(rel, {r["citation"] for r in citations_marked["published"]},
                         "an identity reference was also recorded as a published citation")
        self.assertEqual(bytes_marked, bytes_plain - len(raw) + len("@identity "),
                         "the marker did not withhold exactly the one module it names")
        plain_rows = [r for r in citations_plain["identity"] if r["citation"] == rel]
        marked_rows = [r for r in citations_marked["identity"] if r["citation"] == rel]
        # `served_by` and `published_by` are the two fields the differential is *supposed* to move: the
        # synthetic span both serves the module and is the document that serves it. Everything else in
        # the row -- citation, digest, citing document -- must be untouched by the plain form.
        stable = ("served_by", "published_by")
        self.assertEqual([{k: v for k, v in r.items() if k not in stable} for r in plain_rows],
                         [{k: v for k, v in r.items() if k not in stable} for r in committed_rows],
                         "an ordinary span changed the identity row's citation, digest or document")
        self.assertEqual([r["published_by"] for r in committed_rows], [[]],
                         "a withheld module's identity row names a publishing document, so the "
                         "differential below measures that document and not the marker")
        self.assertEqual([r["published_by"] for r in plain_rows], [[self.MATRIX_DOC]],
                         "the plain span's own record is not reported as the publisher, so the row "
                         "states a defeat it cannot be traced to")
        # `derive_with_span` silences the test-directory wildcard, so this pair is the marker measured
        # against nothing else: unmarked the module lands on the surface, marked it does not. The
        # committed row reads `repository` because no other span names this module either.
        self.assertEqual([r["served_by"] for r in plain_rows], ["surface"],
                         "an ordinary span stopped serving the module it cites")
        self.assertEqual([r["served_by"] for r in committed_rows], ["repository"],
                         "the committed identity row still has the module on the surface, so the "
                         "differential measures nothing")
        self.assertEqual(len(marked_rows), 1, "the marked span did not deduplicate to one row")
        self.assertEqual(marked_rows[0]["cited_from"], self.MATRIX_DOC)
        self.assertEqual(marked_rows[0]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(marked_rows[0]["served_by"], "repository",
                         "a withheld test source was reported as served by the surface")
        self.assertTrue(citations_marked["identity_meaning"],
                        "the record carries identity rows without stating what they attest")
        for phrase in ("sha256sum", "attests nothing", "refuses the build"):
            self.assertIn(phrase, citations_marked["identity_meaning"],
                          "the record states identity rows without saying how to confirm one, "
                          "what they do not attest, or where the form is refused")

    # Measured over the committed tree at 9cc9796: the identity rows resolve to 14 distinct test
    # sources, 8 withheld by the mark alone and 6 still published because another governance record
    # cites the same module in a plain span. Ratchet, not threshold -- it may only fall, and every fall
    # is one plain span converted to the marker, which also moves the owner-pinned withheld census below
    # and is therefore the lead's re-key rather than this file's edit.
    DEFEATED_IDENTITY_PATH_BOUND = 6

    def assert_ps_identity_rows_name_their_publisher(self):
        """Every identity row states who serves its module, so a mark cannot silently cost bytes.

        PRD-038 was reported as one span: `governance/verification.md` cited
        `tests/evidence_class_samples.py` plainly while another record marked it, and the closure served
        the bytes the marker exists to withhold. That span is marked now, but nothing in the suite could
        see the class: the census method that calls this helper intersects the plain citations with the
        *withheld* set, and a module a plain span publishes is by construction not in it -- so a defeated
        mark arrives as a row whose `served_by` reads `surface` and nothing more. This reads the same rows
        from the other side: a row is lawful only when the record can name the document that publishes it,
        that document is itself served, and it carries the span the attribution claims. A withheld row must
        name nobody. Both halves must be non-empty or the comparison is vacuous, and the sentence the
        record publishes has to describe the census it ships.

        Held as a helper rather than its own method on purpose: `specification/requirements.md` is the
        only route by which a `def test_` name stops being an uncited definition in
        `conformance/statement-index.json`, and that grammar is not this lane's to extend.
        """
        rows = self.record["document_citations"]["identity"]
        published = self.record["document_citations"]["published"]
        meaning = self.record["document_citations"]["identity_meaning"]
        defeated = set()
        withheld = set()
        # One scan per publishing document, not one per row: `verification.md` is cited by four of the
        # defeated paths and a fresh token walk of it per row costs more than the build under test.
        span_cache: dict[str, set[str]] = {}
        for row in rows:
            rel = row["citation"]
            with self.subTest(identity=rel, cited_from=row["cited_from"]):
                self.assertIn("published_by", row,
                              "an identity row reports whether it is served without reporting by what")
                publishers = row["published_by"]
                self.assertEqual(publishers, sorted(set(publishers)),
                                 "published_by is neither sorted nor deduplicated")
                served = rel in self.paths
                self.assertEqual(row["served_by"], "surface" if served else "repository",
                                 "served_by disagrees with the derived site file set")
                if not served:
                    withheld.add(rel)
                    self.assertEqual(publishers, [],
                                     f"{rel} is recorded as withheld while {publishers} is attributed "
                                     "as its publisher: the mark declares bytes the surface serves")
                    continue
                defeated.add(rel)
                self.assertTrue(publishers,
                                f"{rel} is on the published surface and no citation is attributed for "
                                "it, so a reader cannot tell a defeated mark from an unmarked module")
                for doc in publishers:
                    with self.subTest(publisher=doc):
                        self.assertIn(doc, self.paths,
                                      f"{doc} is credited with publishing {rel} but is not on the surface")
                        if doc not in span_cache:
                            text = (ROOT / doc).read_text(encoding="utf-8")
                            span_cache[doc] = {hit for _, hit in self.unmarked_test_span_occurrences(text)}
                        directories = [c["via_directory"] for c in published
                                       if c["citation"] == rel and c["cited_from"] == doc
                                       and c.get("via_directory")]
                        self.assertTrue(rel in span_cache[doc] or directories,
                                        f"{doc} is attributed as the publisher of {rel} yet carries "
                                        "neither an unmarked span of it nor a directory citation that "
                                        "contains it, so the attribution is invented")
        with self.subTest(bound="both_classes_are_exercised"):
            self.assertTrue(withheld, "no identity row withholds its module, so the marker this suite "
                            "exists to police has been withdrawn from the records")
            self.assertTrue(defeated or self.DEFEATED_IDENTITY_PATH_BOUND == 0,
                            "no identity row is served by another citation; if every plain span was "
                            "converted, lower DEFEATED_IDENTITY_PATH_BOUND to 0 in the same change and "
                            "say so, because this test's defeat half is then vacuous")
        self.assertLessEqual(len(defeated), self.DEFEATED_IDENTITY_PATH_BOUND,
                             f"{len(defeated)} identity-cited test sources are on the published surface "
                             f"against the recorded bound {self.DEFEATED_IDENTITY_PATH_BOUND}; each is a "
                             "mark the closure could not honour, i.e. bytes the surface serves after a "
                             f"record declared them withheld. First four: {sorted(defeated)[:4]}")
        # The register's own escape, replayed without editing a tracked file: PRD-038 was a plain span in
        # `governance/verification.md` naming a module another record marks. Inject exactly that over the
        # committed bytes -- the same two mocks `derive_with_span` uses, for the same reasons -- and check
        # this test's attribution reports it instead of the arithmetic in a surface test doing so later.
        rel = "tests/evidence_class_samples.py"
        victim = "governance/verification.md"
        self.assertNotIn(rel, self.paths, "PRD-038's module is no longer withheld, so the replay below "
                         "would measure the tree rather than the injected span")
        self.assertTrue(any(r["citation"] == rel and r["cited_from"] != victim for r in rows),
                        "no record marks PRD-038's module any more, so there is no mark to defeat")
        span = f"\nProse names `{rel}` as the source it measured.\n".encode("utf-8")
        real = status_io.read_published

        def read_published(target):
            return real(target) + span if target == victim else real(target)

        def directory_members(target):
            return ([], []) if target == "tests" else status_io.directory_members(target)

        with mock.patch.object(status, "read_published", side_effect=read_published), \
                mock.patch.object(status, "directory_members", side_effect=directory_members):
            escaped_files, _blobs, _ids, escaped = status.surface(self.record["candidate_version"])
        with self.subTest(bound="prd_038_replay_is_attributed"):
            self.assertIn(rel, {item["path"] for item in escaped_files},
                          "the injected plain span did not put the withheld module back on the surface, "
                          "so the replay measures nothing")
            replay = [r for r in escaped["identity"] if r["citation"] == rel]
            self.assertTrue(replay, "the replay lost the marked identity row entirely")
            self.assertEqual({r["served_by"] for r in replay}, {"surface"},
                             "a defeated mark still reads as withheld, so `served_by` reports the "
                             "marker's intent instead of the surface's state")
            self.assertEqual({tuple(r["published_by"]) for r in replay}, {(victim,)},
                             "the record does not name the document whose span defeated the mark, which "
                             "is the blindness PRD-038 reported")
        # The claim and the census move together or the record publishes a sentence its own rows refute.
        if defeated:
            for token in ("served_by", "published_by"):
                self.assertIn(token, meaning,
                              f"{len(defeated)} identity rows are served, so the published meaning has "
                              f"to explain {token} rather than assert withholding outright")
            self.assertNotIn("the surface serves no bytes for it", meaning,
                             "the record states a blanket the identity census refutes for "
                             f"{sorted(defeated)}")

    def test_ps_identity_reference_refuses_every_wider_use(self):
        """The rule is a boundary, so every use beyond the one it names is a refusal, not a fallback."""
        doc = self.MATRIX_DOC
        lawful = "tests/test_layer_contract.py"
        self.assertIsNone(status.identity_refusal(doc, lawful))
        cases = (
            # A nonexistent path is an error under the marker, where an ordinary span reads as prose.
            (doc, "tests/nonexistent_zzz.py", "TARGET_NOT_IN_REPOSITORY"),
            # A directory cannot be an identity reference: the marker must not withdraw a served tree.
            (doc, "tests", "NOT_A_TEST_SOURCE"),
            (doc, "tests/peers", "TARGET_IS_A_DIRECTORY"),
            (doc, "tests/", "OUTSIDE_REPOSITORY"),
            # Anything outside the test source tree still publishes, marked or not.
            (doc, "oaif/status.py", "NOT_A_TEST_SOURCE"),
            (doc, "governance/release-gates.json", "NOT_A_TEST_SOURCE"),
            (doc, "conformance/vectors", "NOT_A_TEST_SOURCE"),
            (doc, "../tests/test_layer_contract.py", "NOT_A_TEST_SOURCE"),
            (doc, "tests/../oaif/status.py", "OUTSIDE_REPOSITORY"),
            # The normative corpus may not de-publish a citation it opens.
            ("specification/requirements.md", lawful, "NOT_A_GOVERNANCE_RECORD"),
            ("specification/future-interoperability.md", lawful, "NOT_A_GOVERNANCE_RECORD"),
            ("README.md", lawful, "NOT_A_GOVERNANCE_RECORD"),
            ("governance", lawful, "NOT_A_GOVERNANCE_RECORD"),
        )
        for cited_from, target, reason in cases:
            with self.subTest(citation=f"{cited_from}: {target}"):
                self.assertEqual(status.identity_refusal(cited_from, target), reason)
        # The derivation normalises a marked path before it judges it, so an indirect spelling cannot
        # land on the lawful form: a "." keeps the path it means, and a ".." is read as the target it
        # escapes to, which is outside the test tree and therefore refused.
        self.assertEqual(status.identity_citations(b"`@identity tests/./test_layer_contract.py`"),
                         [lawful])
        self.assertEqual(status.identity_citations(b"`@identity tests/../oaif/status.py`"),
                         ["oaif/status.py"])
        self.assertEqual(status.identity_refusal(doc, "oaif/status.py"), "NOT_A_TEST_SOURCE")

    def test_ps_identity_marker_refuses_the_build_and_the_unmarked_shape_does_not(self):
        """The guard bites in the derivation, not only in the classifier.

        ``tests/nonexistent_zzz.py`` is the positive control F-11's rule needs: today a Markdown link to
        a missing path is recorded as a gap that the zero-gap assertion refuses, and a marked span to the
        same path refuses the build outright. The unmarked span is the same text with the marker removed,
        and it stays prose -- which is why the marker is the only thing under test in either build.
        """
        missing = "`@identity tests/nonexistent_zzz.py`"
        with self.assertRaises(InvalidContract) as refused:
            self.derive_with_span(f"\n{missing}\n".encode("utf-8"))
        self.assertIn("identity citation of 'tests/nonexistent_zzz.py' is refused", str(refused.exception))
        self.assertIn("TARGET_NOT_IN_REPOSITORY", str(refused.exception))
        paths, citations, _bytes = self.derive_with_span("\n`tests/nonexistent_zzz.py`\n".encode("utf-8"))
        self.assertNotIn("tests/nonexistent_zzz.py", paths)
        self.assertEqual([c for c in citations["published"]
                          if c["citation"] == "tests/nonexistent_zzz.py"], [])
        self.assertEqual([c for c in citations["not_published"]
                          if c["citation"] == "tests/nonexistent_zzz.py"], [])
        for shape in ("`@identity tests`", "`@identity tests/peers`", "`@identity oaif/status.py`"):
            with self.subTest(marker=shape):
                with self.assertRaises(InvalidContract):
                    self.derive_with_span(f"\n{shape}\n".encode("utf-8"))

    def test_ps_identity_marker_grammar_admits_one_form_only(self):
        """A marked span is the reserved word, whitespace and one path; any other shape is prose."""
        spans = (b"`@identity tests/a.py`", b"`@identity\ta.py`", b"`@identity tests/a.py `",
                 b"a `@identity tests/sub/b.py` b", b"`@identity  tests/a.py`", b"`@identity`",
                 b"`@identitytests/a.py`", b"`@identity tests/a.py tests/b.py`",
                 b"`@identity tests/`", b"`@IDENTITY tests/a.py`", b"`x @identity tests/a.py`")
        self.assertEqual(status.identity_citations(spans[0]), ["tests/a.py"])
        self.assertEqual(status.identity_citations(spans[1]), ["a.py"])
        self.assertEqual(status.identity_citations(spans[2]), ["tests/a.py"])
        self.assertEqual(status.identity_citations(spans[3]), ["tests/sub/b.py"])
        self.assertEqual(status.identity_citations(spans[4]), ["tests/a.py"])
        self.assertEqual(status.identity_citations(spans[8]), ["tests"])
        for malformed in spans[5:8] + spans[9:]:
            with self.subTest(span=malformed):
                self.assertEqual(status.identity_citations(malformed), [],
                                 "a span the identity grammar does not state was read as one")
        # A marked span is invisible to the ordinary scan, so it can never both publish and be marked.
        self.assertEqual(status.inline_code_citations(spans[0]), [])
        self.assertEqual(status.inline_code_citations(b"`requirements.txt` `@identity tests/a.py`"),
                         ["requirements.txt"])

    def test_ps_identity_conversions_left_the_evidence_published(self):
        """Every module this wave marked is either still served or withheld by exactly one span.

        The rule withholds a module from the span that marks it; it does not remove a module another
        citation serves. Two states are lawful and a third is not: ``surface`` when some other span
        still publishes the module, ``repository`` when the mark is the only reference and the bytes
        are withheld by design. A row whose ``served_by`` disagrees with the published set, or whose
        digest is not the committed blob, is the failure this test exists to catch.
        """
        rows = self.record["document_citations"]["identity"]
        self.assertEqual(sorted({r["citation"] for r in rows}), sorted([
            "tests/evidence_class_samples.py",
            "tests/test_assurance_evidence.py", "tests/test_assurance_retention.py",
            "tests/test_binding_catalog.py", "tests/test_completion_register.py",
            "tests/test_contract_crosswalk.py", "tests/test_environment_record.py",
            "tests/test_evidence_classes.py",
            "tests/test_evidence_retention.py", "tests/test_extension_generator.py",
            "tests/test_packaging.py",
            "tests/test_qualification.py", "tests/test_review_census.py",
            "tests/test_status.py"]))
        self.assertEqual({r["cited_from"] for r in rows}, {
            "governance/attributes/README.md", "governance/change-control.md",
            "governance/design-freeze.md", "governance/evidence-retention.md",
            "governance/owner-decisions-2026-12-22.md", "governance/owner-decisions-2026-12-24.md",
            "governance/relocation/dialect4-contract-crosswalk.md",
            "governance/relocation/owner-decision-request-F-11-surface-budget.md",
            "governance/relocation/published-surface-budget-2026-12-23.md",
            self.MATRIX_DOC, "governance/verification.md"})
        withheld = []
        for row in rows:
            with self.subTest(identity=row["citation"], cited_from=row["cited_from"]):
                served = row["citation"] in self.paths
                self.assertEqual(row["served_by"], "surface" if served else "repository",
                                 "served_by disagrees with the published set")
                self.assertEqual(row["sha256"], hashlib.sha256(
                    (ROOT / row["citation"]).read_bytes()).hexdigest(),
                    "the identity digest is not the digest of the committed bytes")
                if not served:
                    withheld.append(row["citation"])
        # A withheld module must be withheld by the mark alone: if any unmarked span still named it,
        # the build would serve it, so this census is the check that no sentence lost its reference.
        unmarked = {c["citation"] for c in self.record["document_citations"]["published"]
                    if c["citation"].startswith("tests/")}
        with self.subTest(bound="no_plain_span_of_a_withheld_module"):
            self.assertEqual(sorted(set(withheld) & unmarked), [],
                             "a module is recorded as identity-only while a plain span still cites it")
        self.assertEqual(len(set(withheld)), 8,
                         "the count of withheld test sources moved; each one is bytes the surface no "
                         "longer serves, so a change here is a change of evidence policy")
        # Nothing the conversion was not for moved: no gap opened, and the non-test evidence a row
        # quotes a field from is still published beside the record that quotes it. Held in its own
        # subTest because the census above failing must not hide the gaps beside it (O2-027): a red
        # run at 85f69e347 reported one identity failure where two conditions were measured.
        with self.subTest(bound="citation_gaps_stayed_closed"):
            self.assertEqual(self.record["document_citations"]["not_published"], [])
        for rel in ("governance/completion-register.json", "governance/normative-status.json",
                    "bindings/catalog.json", "tck/kit.json", "oaif/register.py", "tools/native.py"):
            with self.subTest(evidence=rel):
                self.assertIn(rel, self.paths, f"{rel} stopped being published")
        # The same rows read from the other side (PRD-038): every served identity module is attributed to
        # the citation that serves it, and every withheld one to nobody. Called rather than being its own
        # method because an obligation row in `specification/requirements.md` is the only way a new
        # `def test_` name stops being an uncited definition in `conformance/statement-index.json`, and
        # that grammar is not this lane's to extend; this method already owns the row set.
        self.assert_ps_identity_rows_name_their_publisher()
        again, files = status.build(COMMIT)
        self.assertEqual(again["document_citations"]["identity"], rows,
                         "the identity rows are not byte-stable across a rebuild")
        self.assertEqual(files, self.files)

    def test_ps_cited_directory_publishes_tracked_members_at_every_depth(self):
        """A cited directory is served at every depth, and only repository content is served.

        A one-level walk can never satisfy the documented invariant for a directory that itself
        holds directories, and a bare filesystem walk would publish whatever a host build left
        beside the tracked files. Both bounds are measured against the real tree.
        """
        members, skipped = status.directory_members("tests")
        self.assertEqual(skipped, [], "a tracked member of a cited directory went unpublished")
        self.assertIn("tests/peers/observation.mjs", members,
                      "a tracked member nested below the cited directory was not served")
        tracked = set(baseline.tracked_paths())
        self.assertEqual(set(members) - tracked, set(),
                         "the citation census accepted bytes the repository does not track")
        self.assertFalse([p for p in members if "__pycache__" in p.split("/")],
                         "host-built bytecode counted as repository content")
        self.assertEqual(members, sorted(members), "the citation census is not deterministic")

    def test_ps_surface_is_invariant_to_untracked_working_tree_residue(self):
        """The same revision derives the same surface whether or not the tree has been worked in.

        Two routes build this site: a hosted runner that checks out a clean tree, and a contributor
        or a campaign lane that has run the suite in place. The second leaves bytes the first never
        sees -- compiled caches, an installed or generated file inside a cited tree, a directory a
        finished relocation left standing at the retired name. None of it is tracked, so none of it
        is repository content, and a derivation that reads it publishes rows and digests no freeze
        record pins. Measured before the guard landed: one stray file inside `schemas/` moved the
        surface from 319 to 320 published files, and one stray directory resolved as a cited
        directory with no tracked member and added two recorded gaps, changing `status.json`.

        So the residue is seeded here rather than argued: caches under two cited trees, a plain file
        and a bare directory inside the schema tree, and a file whose name the census would sort
        among the schemas. Both the primitive and the whole build are then re-read, and the build
        must answer with the record it made before the seeding, byte for byte.
        """
        before, before_files = status.build(COMMIT)
        created_files = []
        created_dirs = []
        residue = ("schemas/__residue_probe__.json", "schemas/zz-residue-probe.json",
                   "tests/__pycache__/residue-probe.cpython-000.pyc",
                   "oaif/__pycache__/residue-probe.cpython-000.pyc")
        stray_dir = "schemas/__residue_probe__"
        try:
            for rel in residue:
                path = ROOT / rel
                if not path.parent.is_dir():
                    path.parent.mkdir(parents=True)
                    created_dirs.append(path.parent)
                path.write_bytes(b"{}" if rel.endswith(".json") else b"residue-probe")
                created_files.append(path)
            (ROOT / stray_dir).mkdir()
            created_dirs.append(ROOT / stray_dir)
            listing = status_io.committed_file_names("schemas")
            expected = {path.split("/", 1)[1] for path in baseline.tracked_paths()
                        if path.startswith("schemas/")}
            self.assertEqual(set(listing), expected,
                             "the publication census of a cited tree is not its tracked content")
            for name in ("__residue_probe__.json", "zz-residue-probe.json", "__residue_probe__"):
                self.assertNotIn(name, listing,
                                 f"an untracked {name} entered the publication census")
            for rel in ("schemas/__residue_probe__.json", stray_dir, "tests/__pycache__"):
                self.assertEqual(status_io.citation_state(rel), "absent",
                                 f"host residue at {rel} resolved as repository content")
            members, skipped = status_io.directory_members("schemas")
            self.assertEqual(skipped, [], "an untracked entry under a cited tree was recorded as a "
                                          "skipped member rather than left out of the census")
            self.assertEqual(set(members) - set(baseline.tracked_paths()), set(),
                             "the citation census accepted bytes the repository does not track")
            after, after_files = status.build(COMMIT)
        finally:
            for path in created_files:
                path.unlink(missing_ok=True)
            for directory in sorted(created_dirs, key=lambda item: -len(item.parts)):
                try:
                    directory.rmdir()
                except OSError:
                    pass
        self.assertEqual(after["document_citations"], before["document_citations"],
                         "untracked bytes changed the citation rows the published record carries")
        self.assertEqual([path for path, _ in after_files], [path for path, _ in before_files],
                         "untracked bytes changed which files the surface publishes")
        self.assertEqual(dict(after_files), dict(before_files),
                         "untracked bytes changed the published bytes of a file the surface serves")

    def test_ps_landing_page_is_generated_from_derived_state(self):
        """The site has one entry point, and every number on it is measured, never written by hand."""
        entry = self.paths["index.html"]
        self.assertEqual(entry["generated"], "oaif/status.py")
        self.assertNotIn("source", entry)
        raw = dict(self.files)["index.html"]
        self.assertEqual(entry["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(entry["bytes"], len(raw))
        page = raw.decode("utf-8")
        self.assertTrue(page.startswith("<!DOCTYPE html>") and page.endswith("</html>\n"))
        self.assertIn(self.record["commit"], page)
        self.assertIn(self.record["candidate_state"], page)
        self.assertIn(f"({len(self.record['gates'])} gates", page)
        self.assertIn(f"({self.record['profiles']['total']} declared profiles)", page)
        self.assertIn(f"({len(self.record['published']['canonical_schema_ids'])})", page)
        for key, value in self.record["gates"].items():
            self.assertIn(f"<td><code>{key}</code></td><td>{value}</td>", page,
                          f"gate {key} is not served on the page")
        for item in self.record["published"]["files"]:
            if item["path"] == "index.html":
                continue
            self.assertIn(f"href='/{item['path']}'", page, f"{item['path']} is not listed on the page")
            self.assertIn(item["sha256"], page)
        for artifact_id in self.record["published"]["canonical_schema_ids"]:
            self.assertIn(artifact_id, page)
        self.assertIn(self.record["this_record"]["human_decision"], page)
        self.assertIn(self.record["this_record"]["verification_verdict"], page)
        again, files = status.build(COMMIT)
        self.assertEqual(dict(files)["index.html"], raw, "the landing page is not byte-identical on rebuild")

    def test_ps_inline_code_path_citations_are_published(self):
        """Backtick-quoted repository paths are citations the Markdown scanner could not see."""
        for doc, rel in (("bindings/README.md", "requirements.txt"),
                         ("bindings/README.md", "requirements-verification.txt"),
                         ("specification/future-interoperability.md", "tests/test_spec_claims.py")):
            with self.subTest(citation=rel):
                self.assertIn(rel, self.paths, f"{rel} cited in {doc} is not served")
                rows = [c for c in self.record["document_citations"]["published"]
                        if c["cited_from"] == doc and c["citation"] == rel]
                self.assertTrue(rows, f"{rel} is served but not recorded as a citation of {doc}")
        # An inline code path is a repository path, so a document-relative reading is wrong here.
        self.assertNotIn("bindings/requirements.txt", self.paths)
        self.assertNotIn("specification/tests/test_spec_claims.py", self.paths)
        # Prose that merely looks like a path publishes nothing and is not logged as a gap.
        for shape in ("opc.tcp", "127.0.0.1", "message/send", "onnxruntime==1.32.0", "artifact.sha256"):
            self.assertNotIn(shape, self.paths, f"{shape} is prose, not a citation")
        self.assertEqual(self.record["document_citations"]["not_published"], [],
                         "every citation in the published surface now resolves")

    def test_ps_published_surface_reports_catalog_slice_counts(self):
        """The served record and page carry the derived slice counts of the binding catalog.

        These are counts of what the reference implementation exercises against what the catalog
        still lists as planned. Recording them publishes no qualification result and admits nothing.
        """
        summary = catalog_summary()
        for key in ("executable_slices", "planned_not_tested", "fully_qualified"):
            self.assertEqual(self.record["bindings"][key], summary[key])
        self.assertNotEqual(self.record["bindings"]["executable_slices"],
                            self.record["bindings"]["planned_not_tested"])
        self.assertEqual(self.record["bindings"]["qualification"], "NOT_ASSESSED_BY_REFERENCE_TOOL")
        page = dict(self.files)["index.html"].decode("utf-8")
        for key in ("executable_slices", "planned_not_tested", "catalog_entries"):
            self.assertIn(f"<td><code>{key}</code></td><td>{self.record['bindings'][key]}</td>", page)
        for kind, names in self.record["profiles"]["groups"].items():
            self.assertIn(f"<td><code>{kind}</code></td><td>{len(names)}</td>", page)

    def test_refuses_a_revision_that_is_not_an_object_id(self):
        for bad in ("", "abc123", COMMIT.upper(), COMMIT[:-1], "g" * 40, None, 12):
            with self.subTest(commit=bad):
                with self.assertRaises(InvalidContract):
                    status.build(bad)

    def test_site_writes_are_exact_and_refuse_anything_else(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "site"
            status.write_site(site, self.files)
            self.assertEqual(status.verify_site(site, self.record, self.files), len(self.files))
            # OAIF-QA-038: a digest check proves the bytes match the record, not that the record and
            # its pages still declare the candidate state. Audit the rendered artifact itself, because
            # the candidate banner is a single span and a generator regression could drop it while
            # leaving every SHA-256 self-consistent.
            self.assertEqual(boundary_problems(site, COMMIT), [],
                             "the built surface does not prove its own candidate state")
            index = site / "index.html"
            truthful = index.read_bytes()
            self.assertEqual(truthful.count(b"FROZEN_REVIEW_CANDIDATE"), 1,
                             "the landing page carries more than one candidate state banner")
            # Dated 2026-12-26: this fixture planted a softened release row, and the committed record now
            # carries GRANTED there, so the planted softening moved to a gate the grant does not reach.
            # production_qualification is NOT_RUN in that record and stays separated at the boundary, so a
            # page rendering it as QUALIFIED is refused twice over: the verbatim row is gone, and QUALIFIED
            # is a decision value no committed record of this candidate carries.
            index.write_bytes(truthful
                              .replace(b"FROZEN_REVIEW_CANDIDATE", b"RELEASE_READY")
                              .replace(b"<td><code>production_qualification</code></td><td>NOT_RUN</td>",
                                       b"<td><code>production_qualification</code></td><td>QUALIFIED</td>"))
            problems = boundary_problems(site, COMMIT)
            self.assertTrue(any("candidate state" in p for p in problems),
                            f"a surface with no candidate banner was accepted: {problems}")
            self.assertTrue(any("production_qualification" in p for p in problems),
                            f"a surface that softened a gate row was accepted: {problems}")
            self.assertTrue(any("presents QUALIFIED as a decision value" in p for p in problems),
                            f"a surface rendering an unqualified gate was accepted: {problems}")
            with self.assertRaises(InvalidContract):
                status.verify_site(site, self.record, self.files)
            # The granted row is verbatim material in both directions now: a surface that hides the
            # recorded grant misstates the gate record as surely as one that grants a release on its own
            # authority, and the boundary refuses either rather than trusting the page.
            index.write_bytes(truthful.replace(
                b"<td><code>release_authorization</code></td><td>GRANTED</td>",
                b"<td><code>release_authorization</code></td><td>NOT_GRANTED</td>"))
            problems = boundary_problems(site, COMMIT)
            self.assertTrue(any("release_authorization=GRANTED is not rendered" in p for p in problems),
                            f"a surface that hid the recorded grant was accepted: {problems}")
            index.write_bytes(truthful)
            self.assertEqual(boundary_problems(site, COMMIT), [],
                             "the audit did not clear once the banner was restored")
            (site / "status.json").write_bytes(b"{}")
            with self.assertRaises(InvalidContract):
                status.verify_site(site, self.record, self.files)
            (site / "status.json").write_bytes(canonical(self.record) + b"\n")
            (site / "extra.txt").write_bytes(b"x")
            with self.assertRaises(InvalidContract):
                status.verify_site(site, self.record, self.files)
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "site"
            site.mkdir()
            (site / "leftover").write_bytes(b"x")
            with self.assertRaises(InvalidContract):
                status.write_site(site, self.files)
        with self.assertRaises(InvalidContract):
            status.write_site(ROOT / "_site", self.files)
        self.assertFalse((ROOT / "_site").exists())
        # An unreadable path is a recorded refusal at every census site, never an escaping
        # OSError. Four sites convert, the way the module's own lstat site already did: the
        # schema listing, the specification listing, the built-surface walk and the per-file
        # read. All four now live in oaif/status_io.py, so the patches target that module.
        # The specification listing is denied by name rather than globally: a global denial is
        # already satisfied by the schema listing the surface takes first, so the block would
        # prove the first site twice and never reach the second one.
        denied = PermissionError(13, "denied")
        real_listdir = os.listdir

        def deny_specification(path, *args, **kwargs):
            if Path(path).name == status_io.SPEC_DIR:
                raise denied
            return real_listdir(path, *args, **kwargs)

        with mock.patch.object(status_io.os, "listdir", side_effect=denied):
            with self.assertRaises(InvalidContract) as ctx:
                status.declared_identities()
            self.assertIn("schemas/: not readable", str(ctx.exception))
        with mock.patch.object(status_io.os, "listdir", side_effect=deny_specification):
            with self.assertRaises(InvalidContract) as ctx:
                status.surface(self.record["candidate_version"])
            self.assertIn("specification/: not readable", str(ctx.exception))
        with tempfile.TemporaryDirectory() as tmp:
            walked = Path(tmp) / "site"
            walked.mkdir()
            with mock.patch.object(Path, "rglob", side_effect=denied):
                with self.assertRaises(InvalidContract) as ctx:
                    status.verify_site(walked, self.record, self.files)
            self.assertIn("census not readable", str(ctx.exception))
        with tempfile.TemporaryDirectory() as tmp:
            unreadable = Path(tmp) / "site"
            unreadable.mkdir()
            (unreadable / "one.bin").write_bytes(b"x")
            with mock.patch.object(Path, "read_bytes", side_effect=denied):
                with self.assertRaises(InvalidContract) as ctx:
                    status.verify_site(unreadable, self.record, self.files)
            self.assertIn("one.bin: not readable", str(ctx.exception))


    def test_role_views_are_generated_and_declared(self):
        """Every audience page is generated surface, declared once, and pinned like any artifact.

        A role view is a derived reading, so it carries ``generated`` and no repository source, and
        adding one must not change the declared shape of the record.
        """
        declared = {f"{status.VIEWS_DIR}/{name}" for name in status.ROLE_VIEWS}
        views = {item["path"]: item for item in self.record["published"]["files"]
                 if item["path"] in declared}
        self.assertEqual(set(views), declared, "a declared role view is not published")
        blobs = dict(self.files)
        for path, item in views.items():
            with self.subTest(view=path):
                self.assertEqual(item["generated"], "oaif/status.py")
                self.assertNotIn("source", item, "a role view is not a committed repository file")
                self.assertEqual(item["sha256"], hashlib.sha256(blobs[path]).hexdigest())
                self.assertEqual(item["bytes"], len(blobs[path]))
                self.assertTrue(blobs[path].startswith(b"<!DOCTYPE html>"))
                self.assertTrue(blobs[path].endswith(b"</html>\n"))
        self.assertEqual(tuple(sorted(self.record)), RECORD_SHAPE,
                         "a role view changed the declared record shape")
        self.assertEqual(sorted(self.record["published"]),
                         ["base_url", "canonical_schema_ids", "file_count", "files", "index_path",
                          "status_path", "total_bytes"])

    def test_role_views_carry_the_records_own_limits(self):
        """No audience page can be read as an approval: each carries the record's limits verbatim."""
        this = self.record["this_record"]
        blobs = dict(self.files)
        for name in status.ROLE_VIEWS:
            page = blobs[f"{status.VIEWS_DIR}/{name}"].decode("utf-8")
            with self.subTest(view=name):
                self.assertIn(this["human_decision"], page)
                self.assertIn(this["verification_verdict"], page)
                self.assertIn(this["generated_by"], page)
                self.assertIn(self.record["commit"], page)
                self.assertIn("What this record does not assert", page)
                # OAIF-QA-038: the limits alone are not enough. A reader on one audience page must be
                # told which candidate that page belongs to, so the qualification state is asserted
                # per page instead of only on the landing page.
                self.assertIn(self.record["candidate_state"], page,
                              f"{name} omits the candidate state this surface was derived from")
                self.assertIn(self.record["candidate_version"], page,
                              f"{name} omits the candidate version")
                self.assertIn("candidate", page, f"{name} never says it is a candidate")
                for statement in this["records_no"]:
                    self.assertIn(statement, page, f"the view drops the limit {statement!r}")

    def test_role_views_agree_with_their_committed_sources(self):
        """Every measured number on an audience page is the number its source file carries."""
        blobs = dict(self.files)
        rows = status.obligation_rows()
        text = (ROOT / "specification" / "requirements.md").read_text(encoding="utf-8")
        self.assertEqual(sum(1 for line in text.splitlines()
                             if line.startswith(status.OBLIGATION_ROW_PREFIX)), len(rows),
                         "the parser did not read the whole committed register")
        register = blobs[f"{status.VIEWS_DIR}/register.html"].decode("utf-8")
        self.assertEqual(register.count("<tr id='OAIF2-"), len(rows))
        for row in rows:
            self.assertIn(f"<tr id='{row['id']}'>", register)
        managers = blobs[f"{status.VIEWS_DIR}/managers.html"].decode("utf-8")
        distribution = status.gate_value_counts(self.record["gates"])
        self.assertEqual(sum(distribution.values()), len(self.record["gates"]))
        for value, count in distribution.items():
            self.assertIn(f"<td><code>{value}</code></td><td>{count}</td>", managers)
        architects = blobs[f"{status.VIEWS_DIR}/architects.html"].decode("utf-8")
        self.assertEqual(architects.count("<tr><td><a href='/views/register.html#OAIF2-"), len(rows))
        engineers = blobs[f"{status.VIEWS_DIR}/engineers.html"].decode("utf-8")
        self.assertEqual(engineers.count("<td><code>OAIF-"),
                         status.conformance_corpus()["counts"]["total"])
        suppliers = blobs[f"{status.VIEWS_DIR}/suppliers.html"].decode("utf-8")
        self.assertEqual(suppliers.count("<tr><td><code>"), len(status.binding_catalog()["entries"]))
        # Agreement with a committed source is only a claim about a page if the page was handed that
        # source. The templates hold no read of their own and take no name from the reading layer, so
        # every number above arrives as an argument; re-rendering from the derivation's own state must
        # reproduce the published bytes, because a page that needed anything else could not be checked
        # against this record at all.
        self.assertEqual(layer_reads("status_render"), set(),
                         f"a template reaches the tree or the host itself: "
                         f"{sorted(layer_reads('status_render'))}")
        self.assertEqual(layer_edges("status_render"), set(),
                         f"a template imports another status layer: {sorted(layer_edges('status_render'))}")
        provenance = status.provenance_files(self.record["candidate_version"])
        published = set(self.paths) | {status.STATUS_FILE}
        rendered = status_render.role_views(self.record, rows, status.normative_clauses(rows),
                                            published, status.conformance_corpus(),
                                            status.binding_catalog(), distribution, provenance)
        self.assertEqual(rendered, {path: blobs[path] for path in rendered},
                         "a role view is not a function of the state the derivation passes it")
        self.assertEqual(sorted(rendered),
                         sorted(f"{status.VIEWS_DIR}/{name}" for name in status.ROLE_VIEWS),
                         "the template layer no longer renders exactly the declared audience pages")
        # The provenance file names are handed to the landing page instead of read by it, so an
        # invented pair has to appear on the rendered page and the committed pair must not. This is the
        # read moving out of a template, checked by behaviour rather than by shape.
        invented = ("gate-record.json", "freeze-manifest.json")
        page = status_render.landing_page(self.record, invented).decode("utf-8")
        self.assertIn(f"unchanged from <a href='/{invented[0]}'><code>", page,
                      "the landing page names a gate record of its own choosing, not the one derived")
        self.assertIn(f"manifest is served at <a href='/{invented[1]}'><code>", page,
                      "the landing page names a freeze manifest of its own choosing, not the one derived")
        for path in provenance:
            self.assertNotIn(f"unchanged from <a href='/{path}'><code>", page,
                             f"the landing page still derives {path} from the repository")
            self.assertNotIn(f"manifest is served at <a href='/{path}'><code>", page,
                             f"the landing page still derives {path} from the repository")

    def test_role_view_links_resolve_to_published_paths(self):
        """An audience page that links somewhere the surface does not serve is a dead reference."""
        # status.json is served beside the manifest rather than listed in it, so it is a target
        # the record does not name and the surface still serves.
        published = {item["path"] for item in self.record["published"]["files"]} | {status.STATUS_FILE}
        blobs = dict(self.files)
        for name in status.ROLE_VIEWS:
            page = blobs[f"{status.VIEWS_DIR}/{name}"].decode("utf-8")
            for target in status.VIEW_LINK_RX.findall(page):
                with self.subTest(view=name, link=target):
                    self.assertTrue(target.startswith("/") or "://" in target,
                                    "a relative link in a role view does not resolve from the root")
                    if target.startswith("/"):
                        path = target[1:].split("#", 1)[0].split("?", 1)[0]
                        self.assertIn(path, published,
                                      f"{name} links to /{path}, which the surface does not serve")

    def test_role_views_publish_each_fact_once(self):
        """No fact is rendered on two pages: each has exactly one home in the generated surface.

        The gate table, the obligation prose, the binding catalog rows and the derivation vectors
        each belong to one page. A second page restating one is a redundancy this gate refuses.
        """
        blobs = dict(self.files)
        pages = {name: blobs[f"{status.VIEWS_DIR}/{name}"].decode("utf-8")
                 for name in status.ROLE_VIEWS}
        index = blobs["index.html"].decode("utf-8")
        owned = {
            "One implementation-independent contract model": "register.html",
            "<td><code>RFC-8259</code></td><td>JSON</td>": "suppliers.html",
            "<td><a href='/conformance/vectors/OAIF-CAN-001.json'>ACCEPT</a></td>": "engineers.html",
            # Dated 2026-12-24: this fixture row carries the committed gate value, so it moved with the
            # owner decision recorded in governance/release-gates.json. The assertion is about one home
            # for the verbatim gate table, not about which value the gate holds.
            "<td><code>normative_admission</code></td><td>APPROVED</td>": None,
        }
        for marker, owner in owned.items():
            with self.subTest(marker=marker[:48]):
                if owner is None:
                    self.assertIn(marker, index, "the surface page no longer tables the gate record")
                    for name, page in pages.items():
                        self.assertNotIn(marker, page,
                                         f"{name} restates the verbatim gate table")
                else:
                    self.assertIn(marker, pages[owner], f"{owner} no longer carries its fact")
                    for name, page in pages.items():
                        if name != owner:
                            self.assertNotIn(marker, page,
                                             f"{name} restates a fact owned by {owner}")

    def test_landing_page_navigates_to_every_role_view(self):
        """The entry point reaches every audience page and lists each with its digest."""
        index = dict(self.files)["index.html"].decode("utf-8")
        self.assertIn("<nav>", index)
        for path, label in status.VIEW_NAV:
            with self.subTest(link=path):
                self.assertIn(f"href='/{path}'>{label}</a>", index)
        for name in status.ROLE_VIEWS:
            path = f"{status.VIEWS_DIR}/{name}"
            with self.subTest(view=name):
                self.assertIn(f"href='/{path}'", index)
                self.assertIn(self.paths[path]["sha256"], index)

    def test_render_layer_performs_no_repository_or_host_access(self):
        """The template layer cannot reach the tree or the host, by shape and by import alike.

        `OAIF2-027` says the generated views are a derived rendering of the record. That is only true
        while a page is a function of what it is handed, so this checks the two ways a template could
        stop being one. An import census catches a module that would make access possible at all
        (`os`, `subprocess`, `pathlib`, `shutil`) even before any call uses it; a call census catches
        a read spelled without an import, through the builtins `open`, `__import__` or an attribute
        read such as `Path.read_text`. A docstring that merely names these words is not evidence, so
        both halves read the syntax tree. Red cases: a template opening a file, listing a directory,
        running a process, or asking the interpreter which host it is on.
        """
        tree = ast.parse((ROOT / "oaif" / "status_render.py").read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                imported.add(node.module.split(".")[0])
        self.assertEqual(imported, RENDER_ALLOWED_IMPORTS,
                         f"the template layer imports something it could reach the host with: "
                         f"{sorted(imported - RENDER_ALLOWED_IMPORTS)}; it may take "
                         f"{sorted(RENDER_ALLOWED_IMPORTS - imported)} back")
        escaped = set()
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Name):
                if func.id in HOST_BUILTINS:
                    escaped.add(func.id)
            elif isinstance(func, ast.Attribute):
                # A method on a host module escapes whatever the module is; an attribute whose name is
                # a filesystem verb escapes regardless of its owner. A builtin name used as a method --
                # `re.compile` -- is not the builtin `compile`, so the two lists stay separate.
                owner = func.value.id if isinstance(func.value, ast.Name) else ""
                if owner in HOST_MODULES or func.attr in TREE_READS:
                    escaped.add(f"{owner}.{func.attr}")
        self.assertEqual(escaped, set(),
                         f"a template read the tree or the host instead of the record: "
                         f"{sorted(escaped)}")

    def test_status_layer_edges_run_one_way_only(self):
        """Neither lower layer may name the derivation, so the split cannot silently invert.

        `oaif/status.py` composes the record from the reading layer and hands both to the templates; a
        lower layer that imported it could re-derive state behind the record's back and the published
        page would no longer be checkable against the published JSON. This walks the relative and
        absolute package imports of `status_io.py` and `status_render.py` and requires an empty set of
        edges into any status layer, then requires the derivation itself to take names from exactly
        the two layers it is composed of. Red cases: `from . import status` in either lower layer, a
        `from .status_io import` inside the templates, and the derivation losing one of its edges.
        """
        for module in ("status_io", "status_render"):
            with self.subTest(layer=module):
                self.assertEqual(layer_imports(module), set(),
                                 f"oaif/{module}.py imports a status layer, so the layering is a cycle")
        self.assertEqual(layer_imports("status"), {"status_io", "status_render"},
                         "oaif/status.py no longer composes exactly the two lower layers")
        for module in ("status", "status_io", "status_render"):
            text = (ROOT / "oaif" / f"{module}.py").read_text(encoding="utf-8")
            self.assertNotIn("import oaif.", text,
                             f"oaif/{module}.py reaches its own package by absolute import")

    def test_representative_page_digest_moves_only_with_the_record(self):
        """A re-rendered page reproduces its published digest, and a changed record changes it.

        Two assertions make this a pin rather than a tautology. First the equality: rendering the
        managers view from the derived record and the derived distribution reproduces the bytes the
        surface published, digest for digest -- the page is that function and nothing else. Then the
        positive control, because an equality a template could satisfy from any input proves nothing:
        adding a gate to a copy of the record, and changing one value of the distribution, must each
        move the digest away from the published one. Red cases: a template that ignores an argument it
        claims to render, and a template that stops depending on the record it is handed.
        """
        published = self.paths[f"{status.VIEWS_DIR}/managers.html"]["sha256"]
        counts = status.gate_value_counts(self.record["gates"])
        def digest(record, values):
            return hashlib.sha256(status_render.managers_view(record, values)).hexdigest()
        self.assertEqual(digest(self.record, counts), published,
                         "a re-rendered audience page is not the byte the surface published")
        moved = {
            "one more gate": ({**self.record, "gates": {**self.record["gates"],
                                                        "OAIF-TEST-CONTROL": "UNSET"}}, counts),
            "one different count": (self.record, {**counts,
                                                  next(iter(counts)): next(iter(counts.values())) + 1}),
        }
        for label, (record, values) in moved.items():
            with self.subTest(control=label):
                self.assertNotEqual(digest(record, values), published,
                                    f"the published digest survived {label}, so the page does not "
                                    f"depend on the state it is handed")


class StatusCliChecks(unittest.TestCase):
    """The workflow calls this module directly; the CLI form is the published mechanism."""

    def run_cli(self, *args, **kwargs):
        return subprocess.run([sys.executable, "-m", "oaif.status", *args], cwd=ROOT,
                              capture_output=True, text=True, timeout=180, **kwargs)

    def test_cli_builds_checks_and_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = str(Path(tmp) / "site")
            built = self.run_cli("--commit", COMMIT, "--site", site)
            self.assertEqual(built.returncode, 0, built.stderr)
            self.assertIn("OAIF surface built", built.stdout)
            checked = self.run_cli("--commit", COMMIT, "--check-site", site)
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertIn("OAIF surface verified", checked.stdout)
            self.assertTrue(Path(site, "status.json").is_file())
            # The site path for a schema is a function of the $id the schema itself declares,
            # so the expectation reads that declaration instead of restating a major segment --
            # a restated "2" would survive as a passing assertion only until the next release.
            interface_id = json.loads((ROOT / "schemas" / "interface.schema.json").read_text(
                encoding="utf-8"))["$id"].split("/")
            published = Path(site, "schemas",
                             interface_id[interface_id.index("schemas") + 1],
                             "interface.schema.json")
            self.assertTrue(published.is_file(), f"{published} was not written to the surface")
            version = json.loads((ROOT / "governance" / "release-gates.json").read_text(
                encoding="utf-8"))["candidate_version"]
            for served in ("index.html", "requirements.txt",
                           "examples/bindings/models/wot_property_u32.json",
                           *status.provenance_files(version)):
                self.assertTrue(Path(site, served).is_file(), f"{served} was not written to the surface")
            (Path(site) / "status.json").write_text("{}", encoding="utf-8")
            drifted = self.run_cli("--commit", COMMIT, "--check-site", site)
            self.assertEqual(drifted.returncode, 2)
            self.assertIn("refused", drifted.stderr)
        printed = self.run_cli("--commit", COMMIT)
        self.assertEqual(printed.returncode, 0, printed.stderr)
        emitted = json.loads(printed.stdout)
        self.assertEqual(emitted["commit"], COMMIT)
        self.assertEqual(emitted["oaif_version"], __version__)
        self.assertEqual(emitted["gates"], json.loads(
            (ROOT / "governance" / "release-gates.json").read_text(encoding="utf-8"))["gates"])
        bad = self.run_cli("--commit", "not-a-revision")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("refused", bad.stderr)
        # A filesystem error is a refusal, never a traceback: --site naming a file where the
        # surface must be a directory is tamper-driven and reachable on every host. The
        # documented prefix stays on stderr and the exit code stays 2.
        with tempfile.TemporaryDirectory() as tmp:
            not_a_dir = Path(tmp) / "not-a-dir"
            not_a_dir.write_bytes(b"x")
            refused = self.run_cli("--commit", COMMIT, "--site", str(not_a_dir))
            self.assertEqual(refused.returncode, 2, refused.stderr)
            self.assertTrue(refused.stderr.startswith("OAIF status generation refused:"),
                            refused.stderr)
            self.assertNotIn("Traceback", refused.stderr)

    def test_publication_refuses_past_the_early_warning_margin(self):
        """The margin is a publisher refusal, not only an assertion (F-11 §7, closed 2026-12-25).

        Owner decision F-10 of 2026-12-22 added the four-fifths margin as a test and left the publisher
        refusing only at the caps, so the Pages job of run 51436563594 deployed a surface that the same
        commit's verdict job had already failed: publication happened before any assertion looked at the
        numbers. The bound is enforced at ``--site`` now. The margin is lowered here rather than the
        surface grown, because a test that wrote 8.4 MB of governance prose to trip it would itself move
        the figure it measures.
        """
        published = status.build(COMMIT)[0]["published"]
        self.assertLessEqual(published["total_bytes"], status.EARLY_WARNING_BYTES,
                             "precondition broken: the surface is already past the margin this test lowers")
        # The two tiers must stay two tiers; a margin re-based onto the cap would make this guard the
        # only bound and quietly retire the cap's own refusal.
        self.assertLess(status.EARLY_WARNING_BYTES, status.MAX_SITE_BYTES)
        self.assertLess(status.EARLY_WARNING_FILES, status.MAX_SITE_FILES)
        for field, measured in (("EARLY_WARNING_BYTES", published["total_bytes"]),
                                ("EARLY_WARNING_FILES", published["file_count"])):
            with self.subTest(bound=field), tempfile.TemporaryDirectory() as tmp:
                site = Path(tmp) / "site"
                err = io.StringIO()
                with mock.patch.object(status, field, measured - 1):
                    with contextlib.redirect_stderr(err):
                        rc = status.main(["--commit", COMMIT, "--site", str(site)])
                self.assertEqual(rc, 2, err.getvalue())
                self.assertIn("early-warning margin", err.getvalue(), err.getvalue())
                self.assertIn("owner-decisions-2026-12-24.md", err.getvalue(),
                              "a refusal that does not name the rule it enforces is not actionable")
                self.assertFalse(site.exists(), "a refused publication wrote a site anyway")
        # Positive control: unpatched, the same call publishes. Without it every assertion above could
        # be satisfied by a path that never writes anything.
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "site"
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(status.main(["--commit", COMMIT, "--site", str(site)]), 0)
            self.assertIn("OAIF surface built", out.getvalue())
            self.assertTrue((site / "status.json").is_file())


class PublishWorkflowChecks(unittest.TestCase):
    """The publishing workflow must stay the only route to the published surface."""

    @classmethod
    def setUpClass(cls):
        cls.workflow = yaml.safe_load((ROOT / ".github" / "workflows" / "publish.yml").read_text(encoding="utf-8"))
        cls.verify = yaml.safe_load((ROOT / ".github" / "workflows" / "verify.yml").read_text(encoding="utf-8"))
        cls.record, cls.files = status.build(COMMIT)

    @staticmethod
    def triggers(workflow):
        # YAML 1.1 resolves the bare key `on` to boolean True; both spellings are accepted.
        return workflow["on"] if "on" in workflow else workflow[True]

    @staticmethod
    def python_pins(workflow):
        return [step["with"]["python-version"] for job in workflow["jobs"].values()
                for step in job["steps"]
                if isinstance(step.get("with"), dict) and "python-version" in step["with"]]

    def test_ps_publisher_toolchain_is_pinned_and_recorded(self):
        """The publisher runs the same interpreter as the verifier and says so in the record.

        The record embeds the interpreter that generated it so a reader can tell which toolchain
        produced the bytes. That is a generator identity, not an attestation: nothing here signs or
        qualifies the artifact, and no approval is recorded.
        """
        published = self.python_pins(self.workflow)
        verifier = self.python_pins(self.verify)
        self.assertEqual(len(published), 1, "the publisher declares more than one interpreter")
        self.assertEqual(published, verifier, "publisher and verifier run different interpreters")
        for pin in published:
            self.assertRegex(pin, r"\A\d+\.\d+\.\d+\Z", "pin a point release, not a floating minor")
        toolchain = self.record["this_record"]["toolchain"]
        self.assertEqual(toolchain["python_version"], platform.python_version())
        self.assertEqual(toolchain["python_version_banner"], f"Python {platform.python_version()}")
        self.assertEqual(toolchain["implementation"], platform.python_implementation())
        self.assertTrue({"measured_by", "not_a"} <= set(toolchain),
                        "the toolchain identity must state how it was measured and what it is not")
        page = dict(self.files)["index.html"].decode("utf-8")
        self.assertIn(toolchain["python_version_banner"], page)
        # No job or step that another file cites may be renamed.
        self.assertEqual(sorted(self.workflow["jobs"]), ["build", "deploy"])
        names = [step.get("name") for job in self.workflow["jobs"].values() for step in job["steps"]]
        for required in ("Resolve the published revision", "Generate the surface from committed state",
                         "Require byte-identical regeneration",
                         "Report the canonical identities being published",
                         BOUNDARY_STEP, "Deploy to GitHub Pages"):
            self.assertIn(required, names)

    def test_required_verdict_job_is_untouched(self):
        self.assertEqual([job["name"] for job in self.verify["jobs"].values()],
                         ["Required consolidated verification verdict"])

    def test_triggers_permissions_and_concurrency(self):
        events = self.triggers(self.workflow)
        self.assertEqual(sorted(str(key) for key in events), ["push", "workflow_dispatch"])
        self.assertEqual(events["push"]["branches"], ["main"])
        # Least privilege, asserted per job rather than as one workflow-level grant: only the
        # deployment step may write Pages or mint an OIDC token, and the job that derives and
        # uploads the artifact must not be able to.
        self.assertEqual(self.workflow["permissions"], {"contents": "read"})
        self.assertEqual(self.workflow["jobs"]["build"].get("permissions"), None,
                         "the derivation job should inherit read-only, not declare its own scope")
        # `actions: read` joined the deploy job for PRD-160: that job now refuses to serve a revision
        # whose verify.yml run is not settled green, and reading the hosted run list is what the scope
        # is for. It is a read on run metadata and nothing else -- the write scopes stay exactly the
        # two the Pages deployment needs, and the derivation job still declares none.
        self.assertEqual(self.workflow["jobs"]["deploy"]["permissions"],
                         {"actions": "read", "contents": "read", "id-token": "write", "pages": "write"})
        gate = [step for step in self.workflow["jobs"]["deploy"]["steps"]
                if "Refuse to deploy" in (step.get("name") or "")]
        self.assertEqual(len(gate), 1, "the verdict gate step the deploy job depends on is not shipped")
        self.assertEqual([step.get("name") for step in self.workflow["jobs"]["deploy"]["steps"]],
                         ["Refuse to deploy a revision whose consolidated verdict is not green",
                          "Deploy to GitHub Pages"],
                         "the verdict gate must run before the step that serves the surface")
        self.assertTrue(self.workflow["concurrency"]["group"].endswith("${{ github.ref }}"))
        self.assertIs(self.workflow["concurrency"]["cancel-in-progress"], False)

    def test_build_and_deploy_use_the_generator_and_the_pages_actions(self):
        jobs = self.workflow["jobs"]
        self.assertEqual(sorted(jobs), ["build", "deploy"])
        run = " ".join(step.get("run", "") for step in jobs["build"]["steps"])
        self.assertIn("python -m oaif.status", run)
        self.assertIn("--check-site", run)
        uses = [step["uses"] for job in jobs.values() for step in job["steps"] if "uses" in step]
        self.assertTrue([use for use in uses if use.startswith("actions/upload-pages-artifact@")])
        self.assertTrue([use for use in uses if use.startswith("actions/deploy-pages@")])
        for use in uses:
            self.assertRegex(use.split("@", 1)[1], r"\A[0-9a-f]{40}\Z")
        self.assertEqual(jobs["deploy"]["environment"]["name"], "github-pages")
        self.assertEqual(jobs["deploy"]["needs"], "build")
        for job in jobs.values():
            self.assertEqual(job["if"], "github.ref == 'refs/heads/main'")
        self.assertTrue([step for step in jobs["build"]["steps"]
                         if "persist-credentials: false" in yaml.safe_dump(step)])

    def test_exactly_one_uploaded_surface_and_it_is_not_the_repository(self):
        uploads = [step["with"]["path"] for job in self.workflow["jobs"].values()
                   for step in job["steps"] if step.get("uses", "").startswith("actions/upload-pages-artifact")]
        self.assertEqual(len(uploads), 1)
        self.assertNotIn(uploads[0], (".", "./", "", "schemas", "specification"))
        self.assertIn("SITE", uploads[0].upper())
        # OAIF-QA-038: the boundary audit only means something if it inspects the exact directory that
        # is uploaded, after it is written, and before anything leaves the job. An audit of some other
        # path, or one ordered after the upload step, would publish an unaudited surface.
        steps = self.workflow["jobs"]["build"]["steps"]
        names = [step.get("name") for step in steps]
        built = [i for i, step in enumerate(steps)
                 if step.get("uses", "").startswith("actions/upload-pages-artifact")]
        self.assertEqual(len(built), 1)
        guard = names.index(BOUNDARY_STEP)
        self.assertLess(guard, built[0], "the surface is uploaded before its candidate state is audited")
        audited = steps[guard]["env"]["OAIF_SITE"]
        self.assertEqual(audited, uploads[0], "the audit reads a different directory than it uploads")
        body = steps[guard]["run"]
        # The audit must be a refusal, not a report: it reads the bytes on disk and exits non-zero.
        for obligation in ("site.rglob", "raise SystemExit", "committed[\"gates\"]",
                           "record[\"commit\"]", "committed[\"status\"]"):
            self.assertIn(obligation, body, f"the boundary audit no longer checks {obligation}")
        for gate in SEPARATION_GATES:
            self.assertIn(gate, body, f"the audit lets the surface publish {gate} as settled")
        self.assertFalse(set(SEPARATION_GATES) & set(ADMISSIBLE_GATES),
                         "one gate cannot be both separated and admissible at the boundary")
        self.assertIn("separation = (", body, "the audit no longer carries a separated-gate tuple")
        # Dated 2026-12-24: a gate an owner decision has admitted is published only on the evidence the
        # committed record carries, so the audit must name the gate, its decisions entry and its token.
        # Dated 2026-12-26: with two gates the per-gate literal is the point. The step has to hold each
        # gate to its own affirmative value instead of comparing both against one word. Red cases: a guard
        # step that admits APPROVED on the gate value alone, one that treats GRANTED as the admission
        # literal, and one that prints the value without the record that authorized it.
        for gate, admitted in ADMISSIBLE_GATES.items():
            self.assertIn(gate, body, f"the audit no longer conditions {gate} on its decision record")
            self.assertIn(f'"{gate}": "{admitted}"', body,
                          f"the audit no longer holds {gate} to its own affirmative literal {admitted}")
            self.assertIn("decisions", body, "the audit no longer reads the committed decisions entry")
            self.assertIn(HUMAN_DECISION[gate], body,
                          f"the audit no longer demands the evidenced {gate} decision token")
        # Two evidenced gates mean one token joined from the evidence, never from a single constant.
        self.assertIn('+".join(HUMAN_DECISION[name]', body,
                      "the audit no longer derives the decision token from the evidenced gates")
        self.assertIn('"".join(f"- gate', body,
                          "the audit summary no longer names the decision record behind a settled value")
        self.assertIn("does not move", body,
                      "the audit summary no longer states what a grant leaves unmet")
        self.assertIn("NONE_RECORDED", body)
        self.assertIn("NOT_EVALUATED_BY_THIS_RECORD", body)
        self.assertIn("GITHUB_STEP_SUMMARY", body,
                      "the audited candidate state is not recorded on the run itself")

if __name__ == "__main__":
    unittest.main()
