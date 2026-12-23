"""The master completion register required by the owner's 3.0.0 mission directive.

One machine-readable record per requirement, research obligation, interface capability,
technology target, binding, language SDK, review finding, verification activity and
qualification obligation, carrying the fifteen fields section 20 names. The register is
DERIVED, not authored: identity, title, source, evidence and next action come from the
authorities that already state them -- ``specification/requirements.md``,
``bindings/catalog.json``, the research coverage register, the saved mission directive, the
test tree -- and ``governance/register-overlay.json`` supplies only what no file can state:
whether work is finished, what blocks it, and what to do next.

Three properties are deliberate and load-bearing.

An external blocker is never a completion. Mission section 20: "An external blocker is not
a successful implementation." A row that names one is excluded from every count, and the
gate refuses a row that claims an advanced state while also naming a blocker.

Nothing promotes itself. ``evidence_level`` walks section 18's seven rungs and never rises
from a derived signal -- a schema existing, a catalog naming a target, a test being present,
a build succeeding. It moves only where the overlay moves it, an overlay claim above the
third rung must name the outside implementation that reached it, and a claim of independent
verification from inside this repository is refused outright.

Default dispositions are the LOWEST state, not a favourable one. A row with no overlay
entry reads NOT_IMPLEMENTED/NOT_RUN, so an omission shows up as unfinished work rather than
as silent credit, which is the failure mode mission section 21 warns about.

This module makes completion countable. It grants nothing: ``governance/release-gates.json``
holds admissions, and this file cannot edit it.

It reads two trees the other commands do not: the research coverage register, whose every row
needs a disposition, and the committed test tree, which is the only place a cited test either is
defined or is not. Both are authorities, so both are declared in ``oaif.contract.DATA_DIRS`` and
``repo_root`` refuses a tree that lacks either. An empty census is the failure this avoids: a
register built where the test walk found nothing would report every citation as dead, and a
register built where the coverage file was absent would report no obligation outstanding.
"""
import csv
import hashlib
import json
import re
import subprocess

from . import GRAMMAR_IDENTITY as PROFILE_VERSION
from . import baseline, models, semantics
from .contract import (MAX_BYTES, InvalidContract, canonical, data_path, fail, load, repo_root)

# `git status` walks the index, so a held index.lock or a credential prompt is a stall rather than an
# answer, and a stall here is the register reading a dirty tree as clean. Same bound as
# oaif/baseline.py's plumbing probes: measured 0.07-0.09s per call, so this carries ~300x headroom and
# a bound that fires means a hang (OAIF-QA-020).
GIT_PROBE_SECONDS = 30
FORMAT = f"oaif.completion-register/{PROFILE_VERSION}"
OVERLAY_DOC = "governance/register-overlay.json"
RECORD_DOC = "governance/completion-register.json"
DASHBOARD_DOC = "governance/completion-dashboard.md"
# Mission section 23 deliverable 20. Its own file because it is the part a reader outside this
# repository acts on: what is owed by whom, and what no amount of local work can close.
PLAN_DOC = "governance/external-qualification-plan.md"

MISSION_DOC = "governance/missions/oaif-3.0.0-global-sdv-mission.md"
CORE_DOC = "specification/core.md"
# A requirement id is only semantics if the normative core carries its clause, so the gate
# reads the obligation register itself rather than trusting a row to point at it.
CLAUSE_HEAD = re.compile(r"^- (OAIF2-\d{3}) [^\n]*\n", re.M)

REQUIREMENTS_DOC = "specification/requirements.md"
CATALOG_DOC = "bindings/catalog.json"
COVERAGE_CSV = "research/global-sdv-coverage-2026-12-18/coverage-obligations.csv"
# Where each coverage obligation's disposition is argued. The CSV column carries the verdict; this
# file carries why, so a row without a paragraph here has an assertion rather than a judgement.
DISPOSITIONS_DOC = "research/global-sdv-coverage-2026-12-18/dispositions.md"
GATES_DOC = "governance/release-gates.json"
# The capability matrix is what mission section 6's widening work produces. Its absence
# leaves every semantic category at NOT_IMPLEMENTED, so the register cannot report coverage
# that no artifact carries.
CAPABILITY_MATRIX = "governance/capability-matrix.json"

# Mission section 20, in the order it names them.
RECORD_CLASSES = (
    "requirement", "research_obligation", "interface_capability", "technology_target",
    "binding", "language_sdk", "review_finding", "verification_activity",
    "qualification_obligation",
)
FIELDS = (
    "id", "title", "source", "requirement_reference", "implementation_location",
    "technology_target", "implementation_status", "integration_status",
    "verification_status", "qualification_status", "evidence", "known_limitations",
    "remaining_dependencies", "acceptance_criteria", "next_action",
)
# Section 20's implementation states, ordered: a later one claims strictly more.
IMPLEMENTED_STATES = (
    "NOT_IMPLEMENTED", "PARTIALLY_IMPLEMENTED", "IMPLEMENTED", "INTEGRATED",
    "SOFTWARE_VERIFIED", "INDEPENDENTLY_VERIFIED",
)
INTEGRATION_STATES = ("NOT_APPLICABLE", "NOT_INTEGRATED", "INTEGRATED", "INTEROPERABILITY_VERIFIED")
VERIFICATION_STATES = ("NOT_RUN", "PARTIALLY_VERIFIED", "SOFTWARE_VERIFIED", "INDEPENDENTLY_VERIFIED")
QUALIFICATION_STATES = ("NOT_RUN", "WAIVED_WITH_DISCLOSURE", "BLOCKED_EXTERNAL", "QUALIFIED")
BLOCKERS = (
    "EXTERNAL_SPECIFICATION_REQUIRED", "LICENSING_AUTHORIZATION_REQUIRED",
    "PHYSICAL_HARDWARE_REQUIRED", "INDEPENDENT_ASSESSMENT_REQUIRED",
    "OEM_OR_SUPPLIER_ACCESS_REQUIRED",
)
# Mission section 10's recorded dispositions, read from the coverage register's ``status`` column.
# Each verb commits the repository to a next action, which is why an unrecognised verb is refused
# rather than reported as unknown: a disposition nobody can act on is the review's original
# PROPOSED_REVIEW_ONLY under a new name.
DISPOSITIONS = ("MAPPED_TO_EXISTING", "REFINE_EXISTING", "NEW_REQUIREMENT", "REJECTED_JUSTIFIED",
                "DEFERRED_NEEDS_EVIDENCE")
DISPOSITION_ACTION = {
    "MAPPED_TO_EXISTING": "Implement the obligation behind the candidate requirement this row maps "
                          "to, then cite the artifact that verifies it.",
    "REFINE_EXISTING": "Refine the linked candidate requirement until it states this obligation, "
                       "then implement and cite the verification.",
    "NEW_REQUIREMENT": "Raise the candidate requirement row this disposition says is needed in "
                       "specification/requirements.md and specification/core.md, then implement it.",
    "REJECTED_JUSTIFIED": "Nothing further unless the recorded reason is refuted: the obligation is "
                          "rejected, and the reason stands in its place.",
    "DEFERRED_NEEDS_EVIDENCE": "Obtain the evidence this row defers to, then re-disposition it.",
}
# A bracketed token is either a section 21 blocker or a rejection reason. They are different claims:
# a blocker says something outside this repository is owed, a reason says nothing is owed.
REJECTION_REASONS = ("DUPLICATES_EXISTING_REQUIREMENT", "NOT_EXPRESSIBLE_IN_IDL")
UNDISPOSED = "PROPOSED_REVIEW_ONLY"
# The four ways a semantic category can reach an implementation, which is the axis mission section 6
# is counted over: the pinned wire plan, the restricted model projection, the native API/ABI slice,
# and the planned targets that exercise none of them yet.
FAMILIES = semantics.MATRIX_FAMILIES  # one authority: oaif/semantics.py declares the four
# Section 6's own words for what a binding may do with a semantic: preserve it faithfully, map it
# conditionally with the conditions stated and verified, map it lossily with the loss enumerated, or
# refuse it precisely. UNEXERCISED is the fifth the matrix needs: a path nobody ran proves nothing in
# either direction, and reporting it as a refusal would claim a decision that was never made. Both tuples are bound to the declaration in oaif/semantics.py rather than restated here, so one
FAMILY_DISPOSITIONS = semantics.FAMILY_DISPOSITIONS  # vocabulary edited on one side only
# What each verb leaves outstanding inside this repository, stated beside whatever it names outside.
DISPOSITION_DEBT = {
    "MAPPED_TO_EXISTING": "The candidate requirement this row maps to has no implementation of this "
                          "obligation behind it yet.",
    "REFINE_EXISTING": "The linked candidate requirement does not yet state this obligation, and "
                       "nothing implements what it will state.",
    "NEW_REQUIREMENT": "The candidate requirement row and normative clause this disposition calls "
                       "for are not written, so nothing implements them either.",
    "REJECTED_JUSTIFIED": "Nothing is owed while the recorded reason stands; reopening the "
                          "obligation requires refuting it.",
    "DEFERRED_NEEDS_EVIDENCE": "The disposition is recorded but the evidence it waits for is not in "
                               "this repository, so the obligation stays undispositioned in fact.",
}
# Section 18's ladder, ordered, so a refusal can name the rung it stopped at.
EVIDENCE_LEVELS = (
    "STRUCTURALLY_VALIDATED", "SEMANTICALLY_VALIDATED", "REFERENCE_IMPLEMENTATION_EXECUTED",
    "INDEPENDENT_IMPLEMENTATION_VERIFIED", "NATIVE_TARGET_INTEROPERABILITY_VERIFIED",
    "PHYSICAL_HARDWARE_QUALIFIED", "INDEPENDENTLY_APPROVED",
)
# Rungs this repository may not claim for itself: the fourth and beyond belong to someone
# outside it, so an overlay entry reaching them must name that party.
EXTERNAL_RUNGS = EVIDENCE_LEVELS[3:]
# The rung order the dashboard reports, with the state every row starts in: a row with no declared
# rung is measured as UNDECLARED rather than left out of the table, so an absent rung stays visible.
EVIDENCE_ORDER = (*EVIDENCE_LEVELS, "UNDECLARED")
# Mission section 22's domains, plus five a technology register needs that the named list does
# not cover. "Cover at least" permits the additions; refusing them would force industrial
# fieldbuses to be reported as automotive networks and a supply-chain obligation to be reported
# as repository hygiene. build() refuses any domain here with no row attached.
DOMAINS = (
    "Core semantics", "Schema system", "Composition", "Compatibility", "Extension framework",
    "Automotive platforms", "Automotive networks", "Diagnostics", "Commercial vehicles",
    "Charging", "IoT", "Distributed middleware", "Cloud integration", "AI", "Robotics",
    "HPC", "Accelerators", "Native ABI", "Programming languages", "Engineering tooling",
    "Simulation", "Safety assurance", "Trust and privacy", "SDK distribution",
    "Repository quality", "Vehicle data models", "Industrial networks", "Timing and realtime",
    "Verification and conformance", "Research coverage", "Governance and ecosystem",
)
LAYER_DOMAIN = {
    "data": "Core semantics", "vehicle_network": "Automotive networks",
    "vehicle_data": "Vehicle data models", "industrial": "Industrial networks",
    "application": "Cloud integration", "event": "Distributed middleware",
    "distributed": "Distributed middleware", "automotive_model": "Automotive platforms",
    "timing": "Timing and realtime", "diagnostic": "Diagnostics",
    "measurement": "Engineering tooling", "robotics": "Robotics", "iot": "IoT",
    "ai_hpc": "HPC", "component": "Native ABI", "simulation": "Simulation",
    "engineering": "Engineering tooling", "agent": "AI", "charging": "Charging",
    "v2x": "Automotive networks",
}
# The coverage register's own 73 subject tags folded into the section 22 dashboard domains. A
# tag is not invented here: _mapping_guards() refuses a CSV domain absent from this table, so a
# new obligation cannot arrive without a place to be reported.
GSDV_DOMAIN = {
    "core": "Core semantics", "types": "Core semantics", "numeric": "Core semantics",
    "units": "Core semantics", "spatial": "Core semantics", "time": "Timing and realtime",
    "stream": "Core semantics", "identity": "Core semantics", "errors": "Core semantics",
    "encoding": "Schema system", "variant": "Compatibility", "versioning": "Compatibility",
    "api": "Cloud integration", "service": "Distributed middleware",
    "rpc": "Distributed middleware", "pubsub": "Distributed middleware",
    "discovery": "Distributed middleware", "qos": "Distributed middleware",
    "transport": "Automotive networks", "isolation": "Safety assurance",
    "resilience": "Distributed middleware", "observability": "Diagnostics",
    "data-space": "Cloud integration", "architecture": "Composition",
    "adas": "Automotive platforms", "vehicle-control": "Automotive platforms",
    "chassis": "Automotive platforms", "powertrain": "Automotive platforms",
    "battery": "Charging", "body": "Automotive platforms", "cockpit": "Automotive platforms",
    "vehicle-data": "Vehicle data models", "mapping": "Vehicle data models",
    "localization": "Vehicle data models", "regional": "Automotive platforms",
    "network": "Automotive networks", "v2x": "Automotive networks",
    "diagnostics": "Diagnostics", "calibration": "Engineering tooling",
    "measurement": "Engineering tooling", "testing": "Verification and conformance",
    "engineering": "Engineering tooling", "conformance": "Verification and conformance",
    "charging": "Charging", "energy": "Charging", "power": "Native ABI",
    "cloud": "Cloud integration", "deployment": "Cloud integration",
    "update": "Cloud integration", "persistence": "Cloud integration",
    "configuration": "Cloud integration", "maintenance": "Repository quality",
    "end-of-life": "Repository quality", "supervision": "Safety assurance",
    "ai": "AI", "execution": "AI", "memory": "Native ABI", "resource": "Native ABI",
    "accelerator": "Accelerators", "hardware": "Native ABI",
    "simulation": "Simulation", "safety": "Safety assurance", "assurance": "Safety assurance",
    "security": "Trust and privacy", "privacy": "Trust and privacy",
    "provenance": "Trust and privacy", "supply-chain": "Trust and privacy",
    "commercial": "Commercial vehicles", "specialty": "Commercial vehicles",
    "governance": "Governance and ecosystem", "ecosystem": "Governance and ecosystem",
    "cost": "Governance and ecosystem", "manufacturing": "Governance and ecosystem",
}
# Catalog targets whose single layer spans two mission domains, keyed by the catalog's own id.
# _mapping_guards() refuses a key no catalog entry has, so this cannot keep overriding a target
# that was renamed away.
TARGET_DOMAIN = {
    "SYCL": "Accelerators", "OPENCL": "Accelerators", "VULKAN": "Accelerators",
    "FMS": "Commercial vehicles", "ISOBUS": "Commercial vehicles",
}
CLASS_DOMAIN = {
    "requirement": "Core semantics",
    "interface_capability": "Core semantics", "language_sdk": "Programming languages",
    "review_finding": "Repository quality",
    "verification_activity": "Verification and conformance",
    "qualification_obligation": "Safety assurance",
}
# Which recorded release-gate value means the qualification is externally blocked. Everything
# else, including a recorded direction or a local pass, leaves the obligation NOT_RUN.
GATE_VALUES = {"BLOCKED": "BLOCKED_EXTERNAL"}
# Requirements whose obligation belongs to a subsystem rather than the core model. Named by id
# because requirements.md carries no domain column, and read off each row's own title. An id
# missing here lands in Core semantics, which is where the model-independent obligations belong.
REQUIREMENT_DOMAIN = {
    "OAIF2-011": "Composition", "OAIF2-035": "Composition",
    "OAIF2-013": "Timing and realtime", "OAIF2-059": "Timing and realtime",
    "OAIF2-016": "Safety assurance", "OAIF2-030": "Safety assurance",
    "OAIF2-051": "Safety assurance",
    "OAIF2-015": "Trust and privacy", "OAIF2-029": "Trust and privacy",
    "OAIF2-019": "AI", "OAIF2-020": "AI", "OAIF2-090": "Repository quality",
    "OAIF2-021": "Native ABI", "OAIF2-048": "Native ABI",
    "OAIF2-022": "Robotics", "OAIF2-063": "Robotics",
    "OAIF2-023": "Simulation", "OAIF2-065": "Simulation", "OAIF2-066": "Simulation",
    "OAIF2-024": "Diagnostics", "OAIF2-055": "Diagnostics",
    "OAIF2-025": "Compatibility", "OAIF2-026": "Compatibility", "OAIF2-034": "Compatibility",
    "OAIF2-027": "SDK distribution", "OAIF2-068": "SDK distribution",
    "OAIF2-031": "Schema system", "OAIF2-032": "Schema system", "OAIF2-050": "Schema system",
    "OAIF2-018": "Extension framework", "OAIF2-033": "Extension framework",
    "OAIF2-017": "Distributed middleware",
    "OAIF2-036": "Research coverage", "OAIF2-069": "Research coverage",
    "OAIF2-040": "Verification and conformance", "OAIF2-044": "Verification and conformance",
    "OAIF2-047": "Verification and conformance", "OAIF2-067": "Verification and conformance",
    "OAIF2-041": "Cloud integration", "OAIF2-042": "Vehicle data models",
    "OAIF2-049": "Vehicle data models", "OAIF2-043": "HPC",
    "OAIF2-039": "Automotive networks", "OAIF2-045": "Automotive networks",
    "OAIF2-058": "Automotive networks", "OAIF2-053": "Industrial networks",
    "OAIF2-054": "IoT", "OAIF2-060": "IoT", "OAIF2-056": "Engineering tooling",
    "OAIF2-064": "Engineering tooling", "OAIF2-057": "Automotive platforms",
    "OAIF2-061": "Accelerators", "OAIF2-062": "Accelerators",
    "OAIF2-052": "Repository quality", "OAIF2-028": "Core semantics",
    # The register, its dashboard and its qualification plan are governance artifacts: they report on
    # the programme rather than on the interface model, so their obligations sit with the programme.
    "OAIF2-070": "Governance and ecosystem", "OAIF2-071": "Governance and ecosystem",
    "OAIF2-072": "Governance and ecosystem",
    # The mission section 7 semantic core: identity, value domains, fixed-point arithmetic, time,
    # pose, quality, validity, lifecycle rulings and evolution. Named here even though the default
    # for an unlisted id is Core semantics, so the mapping says what these rows are rather than
    # leaving their domain to a fallback the reader has to know about.
    "OAIF2-073": "Core semantics", "OAIF2-074": "Core semantics", "OAIF2-075": "Core semantics",
    "OAIF2-076": "Core semantics", "OAIF2-077": "Core semantics", "OAIF2-078": "Core semantics",
    "OAIF2-079": "Core semantics", "OAIF2-080": "Core semantics", "OAIF2-081": "Core semantics",
    "OAIF2-082": "Core semantics", "OAIF2-083": "Core semantics", "OAIF2-084": "Core semantics",
    "OAIF2-085": "Composition", "OAIF2-086": "Composition", "OAIF2-087": "Composition",
    "OAIF2-088": "Composition",
}
IMPLEMENTED_SET = ("IMPLEMENTED", "INTEGRATED", "SOFTWARE_VERIFIED", "INDEPENDENTLY_VERIFIED")
INTEGRATED_SET = ("INTEGRATED", "INTEROPERABILITY_VERIFIED")

ROW_HEAD = re.compile(r"^\|\s*(OAIF2-\d{3})\s*\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$", re.M)
TEST_TOKEN = re.compile(r"test_[A-Za-z0-9_]+")
DEFINED_TEST = re.compile(r"^\s*def\s+(test_[A-Za-z0-9_]+)\s*\(", re.M)
FINDING_HEAD = re.compile(r"^(OAIF-\d{3}):\s*$", re.M)
BULLET = re.compile(r"^- (.+)$", re.M)
FOR_IN = re.compile(r"\bfor\s+\w+(?:\s*,\s*\w+)*\s+in\s+([A-Za-z_][\w.]*)")
# A loop over a projection table reaches every profile in that table, so a naming census alone would
# report an exercised slice as a gap: tests/test_model_bindings.py plans all eight model profiles by
# iterating models.PROFILES and never spells one of them. Each entry pairs a collection a test module
# iterates with the call that consumes its loop variable; membership is read from the module that owns
# the table, so a removed table or a call that no longer exists trips _mapping_guards instead of
# quietly widening the credit.
LOOP_EXERCISE = {"models.PROFILES": "models.plan("}

DEFAULT_ACCEPTANCE = (
    "Requirement documented; semantics precisely specified; implementation exists; "
    "integration established; normal behaviour verified; boundary and refusal behaviour "
    "verified; limitations explicit; evidence reproducible; dependencies and rights "
    "documented; catalog scope accurate; documentation matches implementation."
)
# Section 21's eleven bullets, in the order the mission states them, as the keys the gate reports.
# A twelfth judgement or a renamed limb is a change to the acceptance criteria, so it is refused by
# _counts() rather than absorbed quietly into a committed register.
ACCEPTANCE_CRITERIA = (
    "requirement_documented", "semantics_specified", "implementation_exists",
    "integration_established", "normal_behavior_verified", "refusal_behavior_verified",
    "limitations_explicit", "evidence_reproducible", "dependencies_and_rights_documented",
    "catalog_scope_accurate", "documentation_matches_implementation",
)
GATE_VERDICTS = ("SATISFIED", "NOT_SATISFIED", "NOT_APPLICABLE", "NOT_ASSESSED")


def tree_file(rel: str) -> bool:
    """Whether a cited repository-relative path is a file in the tree this register describes.

    A pointer that leaves the root is answered as absent rather than raised. The caller is
    reporting that one row's citation does not point, and mission section 20 wants that stated per
    row; an abort from the resolver would name the path shape instead of the row.
    """
    try:
        return data_path(rel).is_file()
    except InvalidContract:
        return False


def mission_section(number: int) -> str:
    """The body of ``## <number>. TITLE`` up to the next numbered heading."""
    path = data_path(MISSION_DOC)
    if not path.is_file():
        fail("register", f"{MISSION_DOC} is the authority for the register's scope and is absent")
    text = path.read_text(encoding="utf-8")
    head = re.search(rf"^## {number}\. .*$", text, re.M)
    if not head:
        fail("register", f"the mission directive has no section {number}")
    following = re.search(r"^## \d+\. ", text[head.end():], re.M)
    end = head.end() + (following.start() if following else len(text) - head.end())
    return text[head.end():end]


def section_bullets(number: int, stop_at: str | None = None) -> list[str]:
    """Bullet items of a section, stopping at a sub-heading when one separates two lists."""
    body = mission_section(number)
    if stop_at is not None:
        cut = body.find(stop_at)
        if cut < 0:
            fail("register", f"section {number} no longer carries the {stop_at!r} marker")
        body = body[:cut]
    return BULLET.findall(body)


def tracked_files() -> list[str]:
    return list(baseline.tracked_paths())


def documented_pointers() -> set:
    """Every requirement pointer the tree currently honors.

    The gate reads a row's pointers against this set instead of trusting the string: section 21 asks
    whether a requirement is documented, and a pointer to a renumbered mission section, a renamed
    release gate or a dropped coverage row documents nothing while still looking like a citation.
    """
    found = {f"{REQUIREMENTS_DOC}#{rid}" for rid, _, _ in
             ROW_HEAD.findall(data_path(REQUIREMENTS_DOC).read_text(encoding="utf-8"))}
    found |= {f"{MISSION_DOC} section {number}"
              for number in re.findall(r"^## (\d+)\.",
                                       data_path(MISSION_DOC).read_text(encoding="utf-8"), re.M)}
    with data_path(COVERAGE_CSV).open(encoding="utf-8", newline="") as handle:
        found |= {f"{COVERAGE_CSV}#{row['id'].strip()}" for row in csv.DictReader(handle)}
    gates = json.loads(data_path(GATES_DOC).read_bytes().decode("utf-8"))["gates"]
    found |= {f"{GATES_DOC}#{name}" for name in gates}
    return found


def test_sources() -> dict:
    """Committed test module path -> its text, read once per build."""
    return {rel: data_path(rel).read_text(encoding="utf-8")
            for rel in tracked_files() if rel.startswith("tests/") and rel.endswith(".py")}


def defined_tests(sources: dict | None = None) -> dict:
    """test function name -> defining module, across the committed suite."""
    sources = test_sources() if sources is None else sources
    owner = {}
    for rel, text in sources.items():
        for name in DEFINED_TEST.findall(text):
            owner.setdefault(name, rel)
    return owner


# Owner decision G-3 (2026-12-23) quarantined the native lane to ``tools/``, and a graph that could
# not cross that boundary lost 188 implementation pointers on the day of the move: 28 rows lost the
# umbrella module, 85 lost the pins record, and every package module reached THROUGH the lane went
# with them. Both roots are one graph here. Nothing about the shipped surface changes -- the package
# declaration in pyproject.toml names ``oaif`` alone, so tools/ ships in no distribution and is
# credited here as a location in the tree, not as a module that installs.
IMPORT_ROOT = r"(?:oaif|tools)"
IMPORT_ABS = re.compile(rf"^(?:from|import)\s+({IMPORT_ROOT}(?:\.[A-Za-z_]\w*)*)", re.M)
IMPORT_FROM = re.compile(rf"^from\s+({IMPORT_ROOT}(?:\.[A-Za-z_]\w*)*)\s+import\s+([^\n(#]+)", re.M)
# ``from . import x`` and ``from .mod import x``: one leading dot is the importing module's own
# package, which is ``oaif`` for the shipped side and the implicit ``tools`` namespace on the
# quarantined lane, so only one-dot forms are followed. Two dots leave both roots, where the register
# has no module to credit.
IMPORT_REL = re.compile(r"^from\s+\.([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)?\s+import\s+([^\n(#]+)", re.M)


def imported_names(text: str, own_module: str | None) -> set:
    """Dotted names one module pulls in, including names bound by ``from oaif import a, b``.

    A ``from`` line is credited both to the module named and to each name imported from it, because
    ``from oaif import models`` executes ``oaif/models.py``. Relative forms are resolved against the
    importing module's own package, which is ``oaif`` inside the shipped tree and ``tools`` on the
    lane the quarantine moved out of it.
    """
    found = set(IMPORT_ABS.findall(text))
    for parent, names in IMPORT_FROM.findall(text):
        found.add(parent)
        for name in names.replace("(", "").split(","):
            leaf = name.strip().split(" ")[0]
            if leaf.isidentifier():
                found.add(f"{parent}.{leaf}")
    if own_module:
        package = own_module.rpartition(".")[0] or "oaif"
        for stem, names in IMPORT_REL.findall(text):
            base = f"{package}.{stem}" if stem else package
            found.add(base)
            for name in names.replace("(", "").split(","):
                leaf = name.strip().split(" ")[0]
                if leaf.isidentifier():
                    found.add(f"{base}.{leaf}")
    return found


def module_paths() -> dict:
    """Dotted module name -> tracked path, for both roots of the boundary.

    ``oaif/`` is the shipped package; ``tools/`` is where owner decision G-3 put the quarantined lane.
    The graph lists both because a register that lists only the package credits an obligation with no
    implementation the moment its code sits beside the contract instead of inside it, which is the
    shape the quarantine was meant to produce. A name is unique across the two roots, and
    ``tests/test_completion_register.py`` refuses it if that ever stops being true.
    """
    paths = {}
    for rel in tracked_files():
        if not rel.endswith(".py") or not (rel.startswith("oaif/") or rel.startswith("tools/")):
            continue
        dotted = rel[: -len(".py")].replace("/", ".")
        paths[dotted] = rel
        if dotted.endswith(".__init__"):
            paths[dotted[: -len(".__init__")]] = rel
    return paths


def package_reach(sources: dict | None = None) -> dict:
    """Each committed test module -> the ``oaif`` and quarantined-lane modules its imports execute.

    Section 21 asks whether integration is established, and a figure copied from the register's own
    integration column cannot answer that: it would only repeat whatever was last claimed. Following
    the import graph does. A test that reimplements the behaviour inline reaches no shipped module,
    so it establishes nothing about integration however confidently its row is labelled.

    The graph is walked once, not once per row. ``reach`` was a fresh traversal for every test module,
    so a shipped module reached from many tests had its source read and its import lines scanned again
    for each of them: measured at this tip, one call did 558 ``read_text`` reads over 104 distinct
    files, with ``oaif/contract.py`` read 63 times and ``oaif/__init__.py`` 58, for 1,574 ms of a
    5,125 ms build. Caching the import set of a file and the reach set of a node turns the walk into
    one pass over the graph, and both caches live inside this call, so they are scoped to one build
    by construction and nothing about a previous build can answer for this one. The value returned is
    the same mapping, in the same order, computed from the same bytes.

    Dated 2026-12-23, one edit later: that last sentence held for the caching refactor alone and stops
    holding for the root widening above. A mapping produced now differs from one produced at the base of
    the quarantine wherever a test reached the package through the native lane, and it must: the lane is
    where that code lives, and the graph that cannot name it reports the obligation behind it as
    reaching nothing. Measured on this tree, the widening is what puts ``tools/native.py`` into the
    reach of the fourteen native test modules and restores the package modules the move took with it.
    """
    sources = test_sources() if sources is None else sources
    paths = module_paths()
    creditable = set(paths.values())
    imports: dict[str, set] = {}
    reached: dict[str, set] = {}

    def imported(rel: str) -> set:
        """The dotted names one file pulls in, scanned from its text exactly once per build."""
        found = imports.get(rel)
        if found is None:
            text = sources.get(rel) or (data_path(rel).read_text(encoding="utf-8")
                                        if rel in creditable else "")
            found = imported_names(text, rel[: -len(".py")].replace("/", "."))
            imports[rel] = found
        return found

    def reach(rel: str) -> set:
        if rel in reached:
            return reached[rel]
        seen, queue = set(), [rel]
        while queue:
            current = queue.pop()
            for name in imported(current):
                target = paths.get(name)
                if target and target not in seen:
                    seen.add(target)
                    queue.append(target)
        reached[rel] = seen
        return seen

    return {rel: sorted(reach(rel)) for rel in sources}


def exercise_table(collection: str) -> list:
    """The profiles a table holds, read from the module that owns it.

    ``LOOP_EXERCISE`` is keyed by the dotted name a test module writes, and its members are whatever
    the owner declares now, so the credit follows the code instead of a list copied here.
    """
    owner, _, attribute = collection.partition(".")
    if owner == "models" and attribute == "PROFILES":
        return sorted(models.PROFILES)
    fail("register", f"LOOP_EXERCISE names the table {collection!r}, which this module cannot read")


def profile_tests(sources: dict) -> dict:
    """Each catalog profile -> the test modules that reach it, by name or by table iteration.

    Module paths, not function names: one narrow per-profile test and a shared ceremony module
    that names every profile are different strengths of evidence, and a register that conflated
    them would let a broad list assertion carry a target nobody tested on its own.
    """
    catalog = json.loads(data_path(CATALOG_DOC).read_bytes().decode("utf-8"))["entries"]
    profiles = sorted({entry["profile"] for entry in catalog if entry["profile"]})
    # One alternation per module instead of one scan per profile per module: the register is built
    # on every checker run, and 73 patterns over 60 files dominated its runtime.
    pattern = re.compile(r"\b(" + "|".join(re.escape(p) for p in profiles) + r")\b")
    hits = {profile: set() for profile in profiles}
    for rel, text in sources.items():
        for found in pattern.findall(text):
            hits[found].add(rel)
        walked = {collection for collection in LOOP_EXERCISE
                  if any(name == collection or name.startswith(collection + ".")
                         for name in FOR_IN.findall(text))
                  and LOOP_EXERCISE[collection] in text}
        for collection in walked:
            for profile in exercise_table(collection):
                if profile in hits:
                    hits[profile].add(rel)
    return {profile: sorted(modules) for profile, modules in hits.items()}


def capability_matrix() -> dict:
    """Section 6's capability matrix, unwrapped to the mapping keyed by capability identifier.

    The artifact is a document with a format field rather than a bare map, because a reader holding a
    file named ``capability-matrix.json`` needs to know which revision of the matrix they are reading.
    """
    path = data_path(CAPABILITY_MATRIX)
    if not path.is_file():
        return {}
    document = json.loads(path.read_bytes().decode("utf-8"))
    if "capabilities" not in document or "format" not in document:
        fail("register", f"{CAPABILITY_MATRIX} is not a matrix document: it carries "
                         f"{sorted(document)} rather than a format and a capabilities map")
    return document["capabilities"]


def slug(text: str) -> str:
    """A stable id segment for prose, spelled rather than stripped.

    ``C``, ``C++`` and ``C#`` all reduce to ``C`` if the punctuation is merely dropped, and a
    register with two rows claiming one id cannot be joined back to the mission item either one
    of them stands for.
    """
    for symbol, word in (("++", " PLUS"), ("#", " SHARP"), ("/", "_"), ("-", "_"), (".", "_")):
        text = text.replace(symbol, word)
    return re.sub(r"_+", "_", re.sub(r"[^A-Z0-9]+", "_", text.upper())).strip("_")[:56]


def slice_module(kind) -> str:
    return {"WIRE": "oaif/wire.py", "MODEL": "oaif/models.py",
        # Owner decision G-3 (2026-12-23): the native review-slice lane is quarantined outside the
        # package, so a register row names the lane where it now lives rather than a module that
        # ships in no distribution.
        "NATIVE": "tools/native.py"}[
        kind if kind in ("WIRE", "MODEL", "NATIVE") else "NATIVE"]


def coverage_obligations() -> list:
    """The coverage register's rows as section 10's disposition record wrote them.

    Read through one function so a test can substitute a row and prove the refusals below actually
    fire, rather than trusting that a hand-written CSV would have been noticed.
    """
    with data_path(COVERAGE_CSV).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def disposition(value: str, gid: str) -> tuple[str, list, list]:
    """Split a coverage-register status into its verb, its blockers and its rejection reasons.

    The coverage register spells a disposition as ``RECORDED_<VERB>[TOKEN;TOKEN]``. Only three things
    may appear inside the bracket, and which of the three it was decides whether the row owes the
    reader a dependency, an explanation or nothing, so an unrecognised token is refused instead of
    quietly read as a reason.
    """
    text = value.strip()
    if text == UNDISPOSED:
        fail("register", f"{gid} still reads {UNDISPOSED}: mission section 10 asks every coverage "
                         "obligation for a recorded disposition, and this row has none")
    head, bracket, rest = text.partition("[")
    if not head.startswith("RECORDED_") or (bracket and not rest.endswith("]")):
        fail("register", f"{gid} has the coverage status {text!r}, which is not the "
                         "RECORDED_<verb>[<token>;...] form the dispositions record writes")
    verb = head[len("RECORDED_"):]
    if verb not in DISPOSITIONS:
        fail("register", f"{gid} records the disposition {verb!r}; the coverage register uses "
                         f"{list(DISPOSITIONS)}")
    tokens = [t.strip() for t in rest[:-1].split(";")] if bracket else []
    if any(not t for t in tokens):
        fail("register", f"{gid} has an empty token in its coverage status {text!r}")
    blockers = [t for t in tokens if t in BLOCKERS]
    reasons = [t for t in tokens if t not in BLOCKERS]
    unknown = sorted(set(reasons) - set(REJECTION_REASONS))
    if unknown:
        fail("register", f"{gid} names {unknown}, which is neither a section 21 blocker nor a "
                         f"recorded rejection reason {list(REJECTION_REASONS)}")
    if verb == "REJECTED_JUSTIFIED" and not reasons:
        fail("register", f"{gid} is rejected without a reason, which section 10 does not permit")
    if verb == "DEFERRED_NEEDS_EVIDENCE" and not blockers:
        fail("register", f"{gid} defers to evidence while naming nothing that owes it")
    return verb, blockers, reasons


def derived_rows(tests: dict | None = None, matrix: dict | None = None,
                 sources: dict | None = None, reach: dict | None = None) -> list:
    """Every row the repository can state about itself, before overlay dispositions."""
    sources = test_sources() if sources is None else sources
    tests = defined_tests(sources) if tests is None else tests
    matrix = capability_matrix() if matrix is None else matrix
    reach = package_reach(sources) if reach is None else reach
    exercising = profile_tests(sources)
    rows = []
    # Kept as rows rather than re-derived per catalog entry: mission section 3 rule 3 makes one
    # register state each fact once, and a target's requirement pointer is which obligation names it.
    spec_rows = ROW_HEAD.findall(data_path(REQUIREMENTS_DOC).read_text(encoding="utf-8"))

    # Two tree censuses, read once: sections 11 and 18 ask for artifacts whose absence the register
    # may state only while the directory really is absent, so the wording follows the listing.
    tracked = tracked_files()
    sdk_trees = {rel.split("/")[1] for rel in tracked if rel.startswith("sdk/")}
    tck_cases = [rel for rel in tracked if rel.startswith("tck/")]
    # The kit, read off the tree rather than through its own runner: oaif/tck.py imports this module
    # for the ladder and the activity list, so the register cannot import the kit back. What it needs
    # is which activity has a case whose bytes are the ones the kit pinned -- an activity is discharged
    # by a case that exists and matches its pin, not by a directory that merely holds files.
    kit_cases: dict[str, str] = {}
    kit_path = data_path("tck", "kit.json")
    if kit_path.is_file():
        for entry in json.loads(kit_path.read_bytes().decode("utf-8")).get("cases", []):
            if not isinstance(entry, dict) or not {"id", "path", "sha256"} <= set(entry):
                continue
            rel = f"tck/{entry['path']}"
            body = data_path(*rel.split("/"))
            if body.is_file() and hashlib.sha256(body.read_bytes()).hexdigest() == entry["sha256"]:
                kit_cases[entry["id"]] = rel

    def documented_by(catalog_id: str) -> list:
        """The candidate obligations that name this catalog entry, by id or by its display name."""
        return [f"{REQUIREMENTS_DOC}#{rid}" for rid, title, text in spec_rows
                if catalog_id in f"{title} {text}"]

    for row in spec_rows:
        rid, title, evidence_text = row
        cited = sorted({t for t in TEST_TOKEN.findall(evidence_text) if t in tests})
        rows.append({
            "id": rid, "record_class": "requirement", "title": title.strip(),
            "source": REQUIREMENTS_DOC, "requirement_reference": [f"{REQUIREMENTS_DOC}#{rid}"],
            # The package modules the cited tests import are the implementation; the test file is
            # where the behaviour is shown. Section 20 asks for the location, so both are named and
            # neither is authored: an import graph decides it.
            "implementation_location": sorted({tests[t] for t in cited}
                                              | {m for t in cited for m in reach[tests[t]]}),
            "technology_target": None, "evidence": cited,
            "unmet_citations": sorted({t for t in TEST_TOKEN.findall(evidence_text) if t not in tests}),
            "known_limitations": evidence_text.strip(),
            "domain": REQUIREMENT_DOMAIN.get(rid, CLASS_DOMAIN["requirement"]),
            "implementation_status": "PARTIALLY_IMPLEMENTED" if cited else "NOT_IMPLEMENTED",
            "verification_status": "PARTIALLY_VERIFIED" if cited else "NOT_RUN",
        })

    for obligation in coverage_obligations():
        gid = obligation["id"].strip()
        # ``UNMAPPED`` is the coverage register's sentinel for "no candidate requirement yet",
        # not an identifier. Reading it as one would point at a requirement row that never
        # existed and report the obligation as documented by it.
        links = [x.strip() for x in obligation["related_candidate_requirements"].split(";")
                 if x.strip() and x.strip() != "UNMAPPED"]
        tag = obligation["domain"].strip()
        if tag not in GSDV_DOMAIN:
            fail("register", f"{gid} carries the subject tag {tag!r}, which no dashboard "
                             "domain accepts")
        verb, blockers, reasons = disposition(obligation["status"], gid)
        rows.append({
            "id": gid, "record_class": "research_obligation",
            "title": obligation["title"].strip(), "source": COVERAGE_CSV,
            # A linked candidate requirement is the stronger pointer, but the coverage row is
            # itself the documented obligation, so an unlinked row is documented rather than
            # floating free of any authority.
            "requirement_reference": [f"{REQUIREMENTS_DOC}#{x}" for x in links]
            or [f"{COVERAGE_CSV}#{gid}"],
            "implementation_location": [], "technology_target": None,
            # The disposition is a written engineering judgement, so the document that carries
            # its reasoning is evidence beside the row it disposes.
            "evidence": [f"{COVERAGE_CSV}#{gid}", f"{DISPOSITIONS_DOC}#{gid}"],
            "disposition": verb, "disposition_reasons": reasons,
            "external_blockers": blockers,
            "known_limitations": f"Priority {obligation['priority']}; the 2026-12-18 review "
                                 f"proposed {obligation['proposed_disposition']}; recorded "
                                 f"disposition {verb}"
                                 + (f", rejected because {'; '.join(reasons)}" if reasons else "")
                                 + (f", owed {'; '.join(blockers)}" if blockers else "") + ".",
            "acceptance_criteria": obligation["acceptance_evidence"].strip(),
            "remaining_dependencies": [DISPOSITION_DEBT[verb]]
            + [f"Owed {blocker} by a party outside this repository." for blocker in blockers],
            "next_action": DISPOSITION_ACTION[verb],
            "domain": GSDV_DOMAIN[tag],
            # A disposition is not an implementation. Section 10 records what the repository will
            # do; whether it did is a question the test tree answers, and nothing here has.
            "implementation_status": "NOT_IMPLEMENTED", "verification_status": "NOT_RUN",
        })

    for entry in json.loads(data_path(CATALOG_DOC).read_bytes().decode("utf-8"))["entries"]:
        executable = entry["state"] == "EXECUTABLE_SLICE"
        domain = TARGET_DOMAIN.get(entry["id"], LAYER_DOMAIN[entry["layer"]])
        # The target row and its binding row cite the same modules because the same modules reach
        # them. Stating a slice as implemented while its target named no evidence would let the
        # register report an exercise the reader could not go and run.
        profile = entry["profile"]
        modules = exercising.get(profile, []) if executable else []
        rows.append({
            "id": f"TARGET-{entry['id']}", "record_class": "technology_target",
            "title": entry["name"], "source": CATALOG_DOC,
            "requirement_reference": [f"{MISSION_DOC} section 5", *documented_by(entry["id"])],
            "implementation_location": [slice_module(entry["exercise_kind"])] if executable else [],
            "technology_target": entry["id"],
            "evidence": [f"{CATALOG_DOC}#{entry['id']}", entry["evidence_basis"],
                         entry["qualification_state"], *modules],
            "known_limitations": entry["scope"], "next_action": entry["qualification"],
            "domain": domain,
            "implementation_status": "PARTIALLY_IMPLEMENTED" if executable else "NOT_IMPLEMENTED",
            "verification_status": "PARTIALLY_VERIFIED" if executable else "NOT_RUN",
        })
        if not executable:
            continue
        rows.append({
            "id": f"BINDING-{profile}", "record_class": "binding",
            "title": f"{entry['name']} slice {profile}", "source": CATALOG_DOC,
            "requirement_reference": [f"{MISSION_DOC} section 6", *documented_by(entry["id"])],
            "implementation_location": [slice_module(entry["exercise_kind"])],
            "technology_target": entry["id"],
            "evidence": [f"{CATALOG_DOC}#{entry['id']}"] + modules,
            "known_limitations": entry["scope"] if modules else (
                f"{entry['scope']} No committed test module names this profile, so the slice is "
                "implemented while its exercise stays unverified."),
            "next_action": entry["qualification"],
            "domain": domain, "unexercised": not modules,
            "implementation_status": "IMPLEMENTED",
            "verification_status": "PARTIALLY_VERIFIED" if modules else "NOT_RUN",
        })

    for language in section_bullets(11, "Support:"):
        slug_name = slug(language)
        tree_rel = f"sdk/{slug_name}/manifest.json"
        committed = slug_name in sdk_trees
        rows.append({
            "id": f"SDK-{slug_name}", "record_class": "language_sdk", "title": language,
            "source": f"{MISSION_DOC} section 11",
            "requirement_reference": [f"{MISSION_DOC} section 11"],
            # The generator module derives the tree and the manifest pins it: the row points at the
            # bytes a reader can go and hash, not at a claim that they were compiled or published.
            "implementation_location": ["oaif/sdk.py"] if committed else [],
            "technology_target": None,
            "evidence": [tree_rel] if committed else [],
            "known_limitations": (
                f"A tree is committed under sdk/{slug_name}/ and its manifest.json pins every "
                "artifact's octets and sha256 over one canonical contract and review value, but the "
                "generator records GENERATED_NOT_COMPILED: no toolchain ran to compile these "
                "sources, and no publication or reproduction digest exists for them." if committed else
                "No SDK artifact for this language is committed."),
            "next_action": "", "domain": "Programming languages",
            # The artifact exists, which is the section 20 sense the TCK rows use; verification
            # stays NOT_RUN because no compilation, publication or independent reproduction is
            # recorded for any tree, and the interpreter round-trips tests/test_sdk.py runs are
            # this repository's own runs, not evidence about another implementation.
            "implementation_status": "IMPLEMENTED" if committed else "NOT_IMPLEMENTED",
            "verification_status": "NOT_RUN",
        })

    for capability in section_bullets(6):
        cid = f"CAP-{slug(capability)}"
        declared = matrix.get(cid, {})
        families = declared.get("families", {})
        unknown = sorted(set(families.values()) - set(FAMILY_DISPOSITIONS))
        if unknown:
            fail("register", f"{cid} reports the family disposition(s) {unknown}, which section 6 "
                             f"does not name; it uses {list(FAMILY_DISPOSITIONS)}")
        missing = sorted(set(FAMILIES) - set(families))
        if families and missing:
            fail("register", f"{cid} reports {sorted(families)} but leaves {missing} unjudged; a "
                             "family nobody rated reads as absent rather than as not exercised")
        rows.append({
            "id": cid, "record_class": "interface_capability", "title": capability,
            "source": f"{MISSION_DOC} section 6",
            "requirement_reference": [f"{MISSION_DOC} section 6"],
            "implementation_location": sorted(declared.get("locations", [])),
            "technology_target": None, "evidence": declared.get("evidence", []),
            "families": {family: families.get(family, "UNJUDGED") for family in FAMILIES},
            "known_limitations": declared.get("limitations", "No capability matrix entry."),
            "next_action": declared.get("next_action", ""),
            "domain": declared.get("domain", CLASS_DOMAIN["interface_capability"]),
            "implementation_status": declared.get("implementation_status", "NOT_IMPLEMENTED"),
            "verification_status": declared.get("verification_status", "NOT_RUN"),
        })

    body = mission_section(4)
    for match in FINDING_HEAD.finditer(body):
        title = body[match.end():].lstrip("\n").split("\n\n", 1)[0].strip().replace("\n", " ")
        rows.append({
            "id": f"FINDING-{match.group(1)}", "record_class": "review_finding", "title": title,
            "source": f"{MISSION_DOC} section 4",
            "requirement_reference": [f"{MISSION_DOC} section 4"],
            "implementation_location": [], "technology_target": None, "evidence": [],
            # The mission reports the finding and no other committed artifact adjudicates it, which
            # is why the row carries no evidence pointer. A resolution belongs in the overlay, where
            # the register can show what was decided against what was found.
            "known_limitations": ("No artifact in this repository records that the defect was "
                                  "corrected or the claim retracted, so the finding stays open as "
                                  "reported."),
            "next_action": "", "domain": CLASS_DOMAIN["review_finding"],
            "implementation_status": "NOT_IMPLEMENTED", "verification_status": "NOT_RUN",
        })

    for activity in section_bullets(18):
        case_id = f"TCK-{slug(activity)}"
        case_rel = kit_cases.get(case_id)
        rows.append({
            "id": case_id, "record_class": "verification_activity",
            "title": activity, "source": f"{MISSION_DOC} section 18",
            "requirement_reference": [f"{MISSION_DOC} section 18"],
            "implementation_location": [], "technology_target": None,
            "evidence": [case_rel] if case_rel else [],
            "known_limitations": (
                f"{len(tck_cases)} files are committed under tck/ and this activity's case "
                f"{case_rel} carries the digest the kit pins, but only this repository's own runner "
                "has executed it, so the case demonstrates what this implementation does with it "
                "and nothing about an independent one." if case_rel else
                f"{len(tck_cases)} files are committed under tck/ while this row cites none of "
                "them, so no case is tied to this activity." if tck_cases else
                "No tck/ tree is committed, so this activity has no conformance case, pass report "
                "or matching refusal case."),
            "next_action": "",
            "domain": CLASS_DOMAIN["verification_activity"],
            # An activity whose case is committed and matches its pin is implemented in the section 20
            # sense: the artifact exists. Verification stays NOT_RUN because no implementation outside
            # this repository has reported a run of the case, which is the distinction section 18
            # refuses to collapse; tests/test_tck.py gates the kit's own behaviour in this tree, and a
            # run by this repository's checker is not that external report.
            "implementation_status": "IMPLEMENTED" if case_rel else "NOT_IMPLEMENTED",
            "verification_status": "NOT_RUN",
        })

    gates = json.loads(data_path(GATES_DOC).read_bytes().decode("utf-8"))["gates"]
    for name, value in sorted(gates.items()):
        rows.append({
            "id": f"GATE-{name}", "record_class": "qualification_obligation",
            "title": f"Release gate {name.replace('_', ' ')}", "source": GATES_DOC,
            "requirement_reference": [f"{GATES_DOC}#{name}"],
            "implementation_location": [GATES_DOC],
            "technology_target": None, "evidence": [f"{GATES_DOC}#{name}={value}"],
            "known_limitations": "", "next_action": "",
            "domain": CLASS_DOMAIN["qualification_obligation"],
            "implementation_status": "NOT_IMPLEMENTED", "verification_status": "NOT_RUN",
            # Read off the gate's own recorded value: BLOCKED is the one value the file itself
            # states as an external stop. A recorded direction or a local pass is progress
            # towards a qualification, not one, so it stays NOT_RUN rather than being promoted.
            "qualification_status": GATE_VALUES.get(value, "NOT_RUN"),
        })

    # A row whose authority is one mission section is documented by that section. The gate refuses a
    # pointer whose section no longer exists, so this stays a measured link rather than a filler.
    for row in rows:
        if not row["requirement_reference"] and row["source"].startswith(MISSION_DOC):
            row["requirement_reference"] = [row["source"]]
    return rows


# Overlay vocabulary beyond the fifteen mandated fields. A blocker is not one of them because
# section 20 lists it inside remaining_dependencies and known_limitations; splitting it into a
# keyed field is what lets the counts refuse a row that names one.
OVERLAY_FIELDS = set(FIELDS) | {"external_blockers", "evidence_level", "evidence_provenance",
                                "domain"}
# Section 3 rule 3 makes the register authoritative over identities the repository already
# states, so the overlay may not restate them: an id, title, source or class that disagrees
# with its authority would be a second register of the same fact.
DERIVED_ONLY = {"id", "title", "source", "record_class"}


def overlay_document() -> dict:
    """The overlay as committed. Field validation is separate, in validate_overlay().

    Split so a caller can hand the builder a hypothetical overlay -- which is how
    tests/test_completion_register.py shows each refusal firing -- without stepping around the
    validation that is supposed to reject it.
    """
    path = data_path("governance", "register-overlay.json")
    if not path.is_file():
        fail("register", f"{OVERLAY_DOC} is required: it is the only place a completion "
                         "disposition may be recorded")
    return json.loads(path.read_bytes().decode("utf-8"))


def validate_overlay(overlay: dict) -> None:
    records = overlay.get("records", {})
    if not isinstance(records, dict) or not records:
        fail("register", f"{OVERLAY_DOC} declares no record classes")
    unknown = sorted(set(records) - set(RECORD_CLASSES))
    if unknown:
        fail("register", f"{OVERLAY_DOC} names classes outside section 20: {unknown}")
    missing = sorted(set(RECORD_CLASSES) - set(records))
    if missing:
        fail("register", f"{OVERLAY_DOC} is silent about the section 20 classes {missing}; a "
                         "class with no disposition still needs an explicit _default")
    for cls, table in records.items():
        if not isinstance(table, dict):
            fail("register", f"{OVERLAY_DOC} records.{cls} must map ids to fields")
        for key, fields in table.items():
            if not isinstance(fields, dict):
                fail("register", f"{OVERLAY_DOC} records.{cls}.{key} must be an object")
            extra = sorted(set(fields) - OVERLAY_FIELDS)
            if extra:
                fail("register", f"{OVERLAY_DOC} records.{cls}.{key} writes fields outside "
                                 f"section 20: {extra}")
            authored = sorted((set(fields) & DERIVED_ONLY) - {"id"})
            if authored:
                fail("register", f"{OVERLAY_DOC} records.{cls}.{key} restates {authored}, which "
                                 "the register derives from its own authority")


def _disposition(overlay: dict, row: dict) -> dict:
    by_class = overlay["records"].get(row["record_class"], {})
    merged = dict(by_class.get("_default", {}))
    merged.update(by_class.get(row["id"], {}))
    return merged


REFUSAL = re.compile(r"assertRaises\(InvalidContract\)|\.refusal\(|raises\(InvalidContract\)")
# What mission section 5 says a planned target lacks: a recorded determination, not a promise.
DETERMINATIONS = ("rights", "access", "feasibility")


def determinations(target: dict | None) -> dict:
    """The catalog's rights, access and feasibility record for one target.

    The three may be spelled as top-level catalog fields or grouped under one ``grounds``
    object, because section 21 asks whether the determination exists, not which key shape the
    catalog author chose. A missing, empty or whitespace-only value reads as not recorded, so a
    placeholder key cannot retire the criterion.
    """
    if not target:
        return {}
    merged = dict(target)
    grounds = target.get("grounds")
    if isinstance(grounds, dict):
        merged.update(grounds)
    return {name: str(merged[name]).strip() for name in DETERMINATIONS
            if str(merged.get(name) or "").strip()}


def acceptance_gate(record: dict, sources: dict, target: dict | None, clauses: set,
                    reach: dict, owners: dict, documented: set) -> dict:
    """Mission section 21's eleven criteria, evaluated against the tree for one row.

    Section 21 says a capability may not be marked complete until each criterion is proven. Most of
    them are decidable from the tree, and two are reported rather than inferred: whether a cited
    module refuses THIS row's near-miss, and whether the documentation matches the implementation.
    A criterion is never satisfied by the register's own status column, because that would let the
    claim under review certify itself. ``documentation_matches_implementation`` stays NOT_ASSESSED
    until section 24's review is recorded, so no row is reported ready while that review is missing.

    Section 21 says "all applicable criteria", so the criteria that speak about behaviour do not
    apply to a row that claims no implementation: that row is the work item, not a candidate for
    completion, and ``ready`` requires the claim as well as the criteria. The claim comes from
    ``implementation_status``, which the catalog sets, so a row cannot step across the line by
    editing this register.
    """
    # Evidence is cited either as a module path or as the test function inside one; both name the
    # same committed file to a reader who runs it, so both are read as the module here.
    modules = sorted({owners.get(item, item) for item in record["evidence"]
                      if item in owners or item.startswith("tests/")}
                     | {p for p in record["implementation_location"] if p.startswith("tests/")})
    refusal_seen = any(REFUSAL.search(sources.get(module, "")) for module in modules)
    reached = sorted({rel for module in modules for rel in reach.get(module, [])})
    claimed = record["implementation_status"] != "NOT_IMPLEMENTED"
    grounds_needed = record["record_class"] in ("technology_target", "binding")
    absent = ([f"{name} determination" for name in DETERMINATIONS
               if name not in determinations(target)] if grounds_needed else [])
    undocumented = absent + ([] if record["remaining_dependencies"] else ["remaining dependencies"])

    def decide(applicable, satisfied, reason):
        if not applicable:
            return "NOT_APPLICABLE"
        return "SATISFIED" if satisfied else "NOT_SATISFIED: " + reason

    gate = {
        "requirement_documented": decide(
            True,
            record["requirement_reference"]
            and all(part in documented for part in record["requirement_reference"]),
            "no pointer this row carries names a requirement the repository still states"),
        "semantics_specified": decide(
            claimed,
            any(part.startswith("specification/") and not part.startswith(REQUIREMENTS_DOC)
                for part in [record["source"], *record["evidence"],
                             *record["implementation_location"]])
            or (record["record_class"] == "requirement" and record["id"].split("#")[-1] in clauses),
            "nothing this row cites defines its semantics; the requirements table states the "
            "obligation, the normative core is what specifies it"),
        "implementation_exists": decide(
            claimed, bool(record["implementation_location"]),
            "the row claims implementation while naming no location in the tree"),
        "integration_established": decide(
            claimed, bool(reached),
            "the modules this row cites import nothing from the shipped package, so the behaviour "
            "is exercised beside the implementation rather than through it"),
        "normal_behavior_verified": decide(
            claimed, bool(modules),
            "no committed test module is cited as evidence of the ordinary case"),
        "refusal_behavior_verified": decide(
            claimed and bool(modules), refusal_seen,
            "the cited modules contain no refusal assertion; only an acceptance case is shown"),
        "limitations_explicit": decide(
            True, bool(record["known_limitations"].strip()),
            "the row states no limitation, so a reader cannot tell what it does not cover"),
        "evidence_reproducible": decide(
            claimed, bool(record["evidence"]),
            "the row claims progress with no evidence pointer to re-run"),
        "dependencies_and_rights_documented": decide(
            True, not undocumented, "undocumented: " + ", ".join(undocumented)),
        "catalog_scope_accurate": decide(
            record["record_class"] in ("technology_target", "binding"),
            bool(target) and ((target.get("state") == "EXECUTABLE_SLICE") == claimed),
            "the catalog's state and this row's implementation status disagree"),
        # Section 24's line-by-line review, not a checker: a document agreeing with a script is a
        # claim about the script, so this stays NOT_ASSESSED until the review is recorded.
        "documentation_matches_implementation": "NOT_ASSESSED: section 24's review is not recorded",
    }
    drift = sorted(set(ACCEPTANCE_CRITERIA) ^ set(gate))
    if drift:
        fail("register", f"the gate reports {drift} against section 21's criteria "
                         f"{list(ACCEPTANCE_CRITERIA)}; an acceptance criterion is added or "
                         "renamed in the mission, not here")
    open_items = sorted(key for key, value in gate.items() if not value.startswith("SATISFIED")
                        and not value.startswith("NOT_APPLICABLE"))
    return {"criteria": {key: gate[key] for key in ACCEPTANCE_CRITERIA},
            "ready": claimed and not open_items, "open": open_items, "package_reach": reached}


def _counts(rows: list) -> dict:
    """Section 21's anti-inflation rule: a row naming a blocker never counts as complete."""
    free = [r for r in rows if not r["external_blockers"]]
    return {
        "total": len(rows),
        "by_class": {c: sum(1 for r in rows if r["record_class"] == c) for c in RECORD_CLASSES},
        "implementation_status": {s: sum(1 for r in rows if r["implementation_status"] == s)
                                  for s in IMPLEMENTED_STATES},
        "integration_status": {s: sum(1 for r in rows if r["integration_status"] == s)
                               for s in INTEGRATION_STATES},
        "verification_status": {s: sum(1 for r in rows if r["verification_status"] == s)
                                for s in VERIFICATION_STATES},
        "qualification_status": {s: sum(1 for r in rows if r["qualification_status"] == s)
                                 for s in QUALIFICATION_STATES},
        "external_blockers": {b: sum(1 for r in rows if b in r["external_blockers"])
                              for b in BLOCKERS},
        "rows_with_blockers": len(rows) - len(free),
        # Section 21's gate per criterion, not one "ready" boolean: a single number would hide which
        # limb is outstanding, and eleven measurements summarized as one is how inflation starts.
        "acceptance_criteria": {
            criterion: {verdict: sum(1 for r in rows
                                     if r["acceptance_gate"]["criteria"][criterion].split(":")[0]
                                     == verdict)
                        for verdict in GATE_VERDICTS}
            for criterion in ACCEPTANCE_CRITERIA},
        "gate_ready": sum(1 for r in rows if r["acceptance_gate"]["ready"]),
        "evidence_levels": {**{e: sum(1 for r in rows if r["evidence_level"] == e)
                               for e in EVIDENCE_LEVELS},
                            # A row with no rung is the normal state, not an omission: the rung
                            # is claimed by the overlay alone, so an empty one says the register
                            # has measured nothing about who verified it.
                            "UNDECLARED": sum(1 for r in rows if not r["evidence_level"])},
        "implemented": sum(1 for r in free if r["implementation_status"] in IMPLEMENTED_SET),
        "integrated": sum(1 for r in free if r["integration_status"] in INTEGRATED_SET),
        "software_verified": sum(1 for r in free if r["verification_status"] == "SOFTWARE_VERIFIED"),
        "independently_verified": sum(1 for r in free
                                     if r["verification_status"] == "INDEPENDENTLY_VERIFIED"),
        "hardware_qualified": sum(1 for r in free if r["qualification_status"] == "QUALIFIED"),
        "remaining": sum(1 for r in free if r["implementation_status"] in
                         ("NOT_IMPLEMENTED", "PARTIALLY_IMPLEMENTED")),
    }


def _domain_counts(rows: list) -> dict:
    out = {}
    for domain in DOMAINS:
        subset = [r for r in rows if r["domain"] == domain]
        free = [r for r in subset if not r["external_blockers"]]
        out[domain] = {
            "total_applicable": len(subset),
            "implemented": sum(1 for r in free if r["implementation_status"] in IMPLEMENTED_SET),
            "integrated": sum(1 for r in free if r["integration_status"] in INTEGRATED_SET),
            "software_verified": sum(1 for r in free if r["verification_status"] == "SOFTWARE_VERIFIED"),
            "independently_verified": sum(1 for r in free
                                          if r["verification_status"] == "INDEPENDENTLY_VERIFIED"),
            "hardware_qualified": sum(1 for r in free if r["qualification_status"] == "QUALIFIED"),
            "external_blockers": len(subset) - len(free),
            "remaining": sum(1 for r in free if r["implementation_status"] in
                             ("NOT_IMPLEMENTED", "PARTIALLY_IMPLEMENTED")),
        }
    return out


def _mapping_guards() -> None:
    """Refuse a domain map that has drifted away from the authorities it indexes.

    LAYER_DOMAIN, TARGET_DOMAIN and REQUIREMENT_DOMAIN are hand-written keys against generated
    ids. Without this, a renamed catalog layer raises KeyError somewhere inside the derivation and
    a renamed requirement silently moves to its default domain, which reads as a completed
    migration rather than as a mapping that stopped pointing.
    """
    catalog = json.loads(data_path(CATALOG_DOC).read_bytes().decode("utf-8"))["entries"]
    ids = {entry["id"] for entry in catalog}
    if not set(TARGET_DOMAIN) <= ids:
        fail("register", f"TARGET_DOMAIN overrides catalog ids that do not exist: "
                         f"{sorted(set(TARGET_DOMAIN) - ids)}")
    layers = {entry["layer"] for entry in catalog}
    if not layers <= set(LAYER_DOMAIN):
        fail("register", f"catalog layers with no dashboard domain: {sorted(layers - set(LAYER_DOMAIN))}")
    if not set(LAYER_DOMAIN) <= layers:
        fail("register", f"LAYER_DOMAIN names layers the catalog no longer has: "
                         f"{sorted(set(LAYER_DOMAIN) - layers)}")
    defined = {row[0] for row in ROW_HEAD.findall(data_path(REQUIREMENTS_DOC).read_text(
        encoding="utf-8"))}
    if not set(REQUIREMENT_DOMAIN) <= defined:
        fail("register", f"REQUIREMENT_DOMAIN names requirement ids that requirements.md does not "
                         f"define: {sorted(set(REQUIREMENT_DOMAIN) - defined)}")
    with data_path(COVERAGE_CSV).open(encoding="utf-8", newline="") as handle:
        tags = {row["domain"].strip() for row in csv.DictReader(handle)}
    if not tags <= set(GSDV_DOMAIN):
        fail("register", f"coverage obligations with no dashboard domain: {sorted(tags - set(GSDV_DOMAIN))}")
    if not set(GSDV_DOMAIN) <= tags:
        fail("register", f"GSDV_DOMAIN maps subject tags the coverage register no longer uses: "
                         f"{sorted(set(GSDV_DOMAIN) - tags)}")
    # The loop-exercise map credits evidence by iteration, so it is the map most likely to outlive
    # what it points at: a table that no longer holds those profiles, a call renamed away from the
    # one the loop consumes, or a module that stopped walking it would each silently change which
    # bindings read as exercised.
    sources = test_sources()
    registered = {entry["profile"] for entry in catalog if entry["profile"]}
    for collection, call in LOOP_EXERCISE.items():
        members = exercise_table(collection)
        if not set(members) <= registered:
            fail("register", f"{collection} holds profiles the catalog does not register: "
                             f"{sorted(set(members) - registered)}")
        walking = [rel for rel, text in sources.items()
                   if call in text and any(name == collection or name.startswith(collection + ".")
                                           for name in FOR_IN.findall(text))]
        if not walking:
            fail("register", f"LOOP_EXERCISE credits {collection} through {call!r}, which no "
                             "committed test module does")


def build() -> dict:
    """Derived rows, overlay dispositions, then derived counts."""
    _mapping_guards()
    overlay = overlay_document()
    validate_overlay(overlay)
    sources = test_sources()
    tests = defined_tests(sources)
    reach = package_reach(sources)
    clauses = set(CLAUSE_HEAD.findall(data_path(CORE_DOC).read_text(encoding="utf-8")))
    documented = documented_pointers()
    catalog = {entry["id"]: entry for entry in
               json.loads(data_path(CATALOG_DOC).read_bytes().decode("utf-8"))["entries"]}
    matrix = capability_matrix()
    rows = []
    for row in derived_rows(tests, matrix, sources, reach):
        if row.get("unmet_citations"):
            fail("register", f"{row['id']} is cited to test names no module defines: "
                             f"{row['unmet_citations']}")
        entry = _disposition(overlay, row)
        # A blocker may be derived from the authority a row reads (the coverage register's own
        # disposition bracket) or entered in the overlay by whoever establishes it. Neither replaces
        # the other: an overlay may add one it has evidence for, and it may not delete a derived one.
        blockers = sorted(set(entry.get("external_blockers", []))
                          | set(row.get("external_blockers", [])))
        for blocker in blockers:
            if blocker not in BLOCKERS:
                fail("register", f"{row['id']} names {blocker!r}, outside the section 20 "
                                 f"blocker vocabulary {BLOCKERS}")
        unknown = sorted(set(entry) - OVERLAY_FIELDS)
        if unknown:
            fail("register", f"{OVERLAY_DOC} gives {row['id']} fields outside section 20: "
                             f"{unknown}")
        implementation = entry.get("implementation_status", row["implementation_status"])
        if implementation not in IMPLEMENTED_STATES:
            fail("register", f"{row['id']} records {implementation!r}, outside the state vocabulary")
        if blockers and implementation in ("INTEGRATED", "SOFTWARE_VERIFIED", "INDEPENDENTLY_VERIFIED"):
            fail("register", f"{row['id']} claims {implementation} while naming {blockers}; "
                             "an external blocker is not a successful implementation")
        if row["record_class"] == "interface_capability":
            # The matrix is the authority for a widened semantic, so an overlay entry that
            # claims more than it does is a contradiction rather than a preference.
            matrix_row = matrix.get(row["id"], {})
            if matrix_row:
                claimed = IMPLEMENTED_STATES.index(implementation)
                stated = IMPLEMENTED_STATES.index(matrix_row["implementation_status"])
                if claimed > stated:
                    fail("register", f"{row['id']} is claimed {implementation} in {OVERLAY_DOC} "
                                     f"while {CAPABILITY_MATRIX} states "
                                     f"{matrix_row['implementation_status']}")
        evidence = entry.get("evidence", row["evidence"])
        if isinstance(evidence, str):
            evidence = [evidence]
        for cited in evidence:
            if not isinstance(cited, str):
                fail("register", f"{row['id']} carries a non-string evidence item")
            if TEST_TOKEN.fullmatch(cited) and cited not in tests:
                fail("register", f"{row['id']} cites {cited}, which no test module defines")
            # An anchored citation names a file and a place inside it. Which place, the pointer gates
            # above resolve; what matters here is that the file is real. A row whose evidence document
            # had been deleted would otherwise keep reading as evidenced, because the string still
            # contains a slash.
            if "/" in cited and not tree_file(cited.split("#", 1)[0]):
                fail("register", f"{row['id']} cites {cited}, whose file is not in the tree")
        location = sorted(set(entry.get("implementation_location", row["implementation_location"])))
        for rel in location:
            if not tree_file(rel):
                fail("register", f"{row['id']} points at {rel}, which is not in the tree")
        level = entry.get("evidence_level", "")
        if level and level not in EVIDENCE_LEVELS:
            fail("register", f"{row['id']} claims evidence level {level!r}, outside section 18")
        if level in EXTERNAL_RUNGS and not entry.get("evidence_provenance"):
            fail("register", f"{row['id']} claims {level}, which belongs outside this "
                             "repository, without naming who reached it")
        record = {
            "acceptance_criteria": entry.get("acceptance_criteria",
                                             row.get("acceptance_criteria", DEFAULT_ACCEPTANCE)),
            "domain": entry.get("domain", row["domain"]),
            # Section 10's disposition is a fact the coverage register states and the reader must be
            # able to see per row, so it travels with the row rather than only through its prose.
            "disposition": row.get("disposition", ""),
            "disposition_reasons": list(row.get("disposition_reasons", [])),
            "evidence": evidence,
            "evidence_level": level,
            # Section 18's rungs above the third are reached by someone else, so who is recorded
            # beside the rung. An unattributed claim of independent verification would otherwise
            # survive as a bare assertion in a committed artifact.
            "evidence_provenance": entry.get("evidence_provenance", ""),
            "external_blockers": blockers,
            # Section 6 asks which of the four semantic families a capability serves, and the matrix
            # judges each one; a row that served no family would read as complete without the gap.
            "families": dict(row.get("families", {})),
            "id": row["id"],
            "implementation_location": location,
            "implementation_status": implementation,
            "integration_status": entry.get("integration_status", "NOT_INTEGRATED"),
            "known_limitations": entry.get("known_limitations", row["known_limitations"]),
            "next_action": entry.get("next_action", row.get("next_action", "")),
            "qualification_status": entry.get("qualification_status",
                                             row.get("qualification_status", "NOT_RUN")),
            "record_class": row["record_class"],
            # Same discipline as a blocker: the overlay adds what its author established and cannot
            # delete what the authority a row reads already says is owed.
            "remaining_dependencies": sorted(set(entry.get("remaining_dependencies", []))
                                             | set(row.get("remaining_dependencies", []))),
            "requirement_reference": entry.get("requirement_reference", row["requirement_reference"]),
            "source": row["source"],
            "technology_target": entry.get("technology_target", row["technology_target"]),
            "title": row["title"],
            "verification_status": entry.get("verification_status", row["verification_status"]),
        }
        for state, vocabulary in (("integration_status", INTEGRATION_STATES),
                                 ("verification_status", VERIFICATION_STATES),
                                 ("qualification_status", QUALIFICATION_STATES)):
            if record[state] not in vocabulary:
                fail("register", f"{record['id']} records {record[state]!r} for {state}, "
                                 f"outside {vocabulary}")
        if record["verification_status"] == "INDEPENDENTLY_VERIFIED":
            fail("register", f"{record['id']} reports independent verification from inside this "
                             "repository; the register has no authority to grant it")
        if record["domain"] not in DOMAINS:
            fail("register", f"{record['id']} names the domain {record['domain']!r}, which the "
                             "section 22 dashboard does not render")
        if blockers and record["qualification_status"] == "QUALIFIED":
            fail("register", f"{record['id']} is qualified while naming {blockers}")
        record["acceptance_gate"] = acceptance_gate(
            record, sources, catalog.get(record["technology_target"]), clauses, reach, tests,
            documented)
        integration = record["acceptance_gate"]["criteria"]["integration_established"]
        if (record["integration_status"] in ("INTEGRATED", "INTEROPERABILITY_VERIFIED")
                and not integration.startswith("SATISFIED")):
            # Section 21's own shape: the gate is measured, so an authored status that the gate
            # contradicts is a claim the register cannot print as established.
            fail("register", f"{record['id']} claims {record['integration_status']} while "
                             f"integration is {integration}")
        rows.append(record)

    rows.sort(key=lambda r: (r["record_class"], r["id"]))
    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)):
        fail("register", f"duplicated register ids: {sorted({i for i in ids if ids.count(i) > 1})}")
    seen = set(ids)
    records = overlay.get("records", {})
    orphans = sorted(
        key for cls, table in records.items() for key in table
        if key != "_default" and key not in seen)
    if orphans:
        fail("register", f"{OVERLAY_DOC} carries dispositions for ids the repository no longer "
                         f"derives: {orphans}")
    empty = [cls for cls in RECORD_CLASSES
             if not any(r["record_class"] == cls for r in rows)]
    if empty:
        fail("register", f"no rows were derived for the section 20 classes {empty}; the register "
                         "would report them as satisfied by absence")
    # An empty dashboard row is the misleading case, not the safe one: a domain the mission names
    # with no row attached reads as "nothing outstanding here" to everyone who reads the table.
    vacant = [d for d in DOMAINS if not any(r["domain"] == d for r in rows)]
    if vacant:
        fail("register", f"no obligation was mapped to the section 22 domains {vacant}; either the "
                         "mapping lost a row or the domain should be dropped from the dashboard")
    return {
        "format": FORMAT,
        "profile_version": PROFILE_VERSION,
        "status": "MEASURED_COMPLETION_REGISTER",
        "record_classes": list(RECORD_CLASSES),
        "fields": list(FIELDS),
        "vocabularies": {
            "implementation_status": list(IMPLEMENTED_STATES),
            "integration_status": list(INTEGRATION_STATES),
            "verification_status": list(VERIFICATION_STATES),
            "qualification_status": list(QUALIFICATION_STATES),
            "external_blockers": list(BLOCKERS),
            "evidence_levels": list(EVIDENCE_LEVELS),
            "domains": list(DOMAINS),
            # Section 21's own list, printed with the figures it produces: a reader who doubts which
            # limb a count came from can check it against the mission without reading the code.
            "acceptance_criteria": list(ACCEPTANCE_CRITERIA),
            "gate_verdicts": list(GATE_VERDICTS),
        },
        "counts": _counts(rows),
        "by_domain": _domain_counts(rows),
        "rows": rows,
    }


def dashboard(record: dict | None = None) -> str:
    """The section 22 table, rendered only from the register's own counts.

    A caller may hand the committed file rather than a fresh build, so the shared references that
    file encodes are expanded here first: a dashboard of ``shared:next_action/4`` would be a table of
    pointers instead of a table of claims.
    """
    record = record or build()
    record = hydrate(record)
    totals = record["counts"]
    lines = [
        "# OAIF completion dashboard",
        "",
        "Derived from `governance/completion-register.json` by `python -m oaif register-build`.",
        "The numbers here are a rendering: a row moves only when the register says it moves, and",
        "the register derives what it can from `specification/requirements.md`,",
        "`bindings/catalog.json`, the research coverage register and the saved mission directive.",
        "",
        f"Register identity `{record['format']}`, profile version `{record['profile_version']}`.",
        "",
        "Counts never include a row that names an external blocker. Mission section 20:",
        '"An external blocker is not a successful implementation."',
        "",
        "| Domain | Total applicable obligations | Implemented | Integrated | Software verified |"
        " Independently verified | Hardware qualified | External blockers | Remaining |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for domain, cells in _ordered(record["by_domain"], DOMAINS):
        lines.append(
            f"| {domain} | {cells['total_applicable']} | {cells['implemented']} |"
            f" {cells['integrated']} | {cells['software_verified']} |"
            f" {cells['independently_verified']} | {cells['hardware_qualified']} |"
            f" {cells['external_blockers']} | {cells['remaining']} |")
    lines += [
        "",
        f"Across {totals['total']} records: {totals['implemented']} implemented,",
        f"{totals['integrated']} integrated, {totals['software_verified']} software verified,",
        f"{totals['independently_verified']} independently verified,",
        f"{totals['hardware_qualified']} hardware qualified,",
        f"{totals['rows_with_blockers']} rows naming an external blocker.",
        "",
        "## Records by class",
        "",
        "| Record class | Rows |",
        "| --- | --- |",
    ]
    lines += [f"| {cls} | {number} |" for cls, number
                in _ordered(totals["by_class"], RECORD_CLASSES)]
    lines += ["", "## External blockers", "", "| Blocker class | Rows |", "| --- | --- |"]
    lines += [f"| {blocker} | {number} |" for blocker, number
                in _ordered(totals["external_blockers"], BLOCKERS)]
    lines += [
        "",
        "## Evidence ladder",
        "",
        "| Rung | Rows |",
        "| --- | --- |",
    ]
    lines += [f"| {level} | {number} |" for level, number
                in _ordered(totals["evidence_levels"], EVIDENCE_ORDER)]
    lines += [
        "",
        "## Acceptance criteria",
        "",
        "Mission section 21's criteria, counted over every row. A row counts toward a criterion only",
        "where the criterion applies to it, so the columns do not sum to the record count.",
        "",
        "| Criterion | Satisfied | Not satisfied | Not applicable | Not assessed |",
        "| --- | --- | --- | --- | --- |",
    ]
    lines += [
        f"| {criterion} | {cells['SATISFIED']} | {cells['NOT_SATISFIED']} |"
        f" {cells['NOT_APPLICABLE']} | {cells['NOT_ASSESSED']} |"
        for criterion, cells in _ordered(totals["acceptance_criteria"], ACCEPTANCE_CRITERIA)]
    lines += [
        "",
        f"{totals['gate_ready']} of {totals['total']} rows satisfy every applicable criterion. The",
        "remaining rows are the work list, and `governance/external-qualification-plan.md` is what",
        "the register says stands between them and completion.",
        "",
        "This dashboard records measured reach. It is not an approval, a certification or a",
        "release admission; `governance/release-gates.json` holds those, separately, and this",
        "file cannot edit that one.",
        "",
    ]
    return "\n".join(lines)


def _bullet(head: str, ids: list, limit: int = 12) -> list:
    """One bullet, with the identifiers it names wrapped onto continuation lines.

    Markdown folds an indented continuation into the list item, and the plan's own line-length guard
    refuses a single line carrying a dozen long identifiers. A set larger than the limit is counted
    rather than listed, because a truncation the reader cannot complete is worse than a pointer.
    """
    lines = [head]
    if len(ids) > limit:
        return lines + [f"  {len(ids)} rows -- see each row's own `acceptance_gate` field."]
    row = ""
    for name in sorted(ids):
        piece = f"`{name}`"
        if row and len(row) + 2 + len(piece) > 94:
            lines.append("  " + row)
            row = piece
        else:
            row = f"{row}, {piece}" if row else piece
    if row:
        lines.append("  " + row)
    return lines


def external_plan(record: dict | None = None) -> str:
    """Mission section 23's deliverable 20: the remaining external qualification plan.

    "Exact" is the operative word. Every line names the rows that carry the dependency, so the plan
    cannot be satisfied by rephrasing it, and each section is derived from the gate's own verdicts --
    a section empties when the rows in it change state, which is the only way this file improves.
    """
    record = hydrate(record or build())
    rows = record["rows"]
    totals = record["counts"]
    criteria = {r["id"]: r["acceptance_gate"]["criteria"] for r in rows}

    def open_on(criterion: str, verdict: str = "NOT_SATISFIED") -> list:
        return [r for r in rows
                if criteria[r["id"]][criterion].split(":")[0] == verdict]

    lines = [
        "# OAIF remaining external qualification plan",
        "",
        "Derived from `governance/completion-register.json` by `python -m oaif register-build`.",
        "This file has no authored counts: every row below is a register row whose section 21 gate",
        "names the dependency, so the plan changes only when the repository changes.",
        "",
        "## What this plan is not",
        "",
        "It is not an approval, a certification, or authority to release. Mission section 24 refuses",
        "production release, external qualification, normative adoption and consumer migration on",
        "the strength of passing repository CI, and `governance/release-gates.json` holds admissions",
        "that this register reads and cannot write.",
        "",
        "## External blockers named by a row",
        "",
    ]
    if totals["rows_with_blockers"]:
        for blocker, number in _ordered(totals["external_blockers"], BLOCKERS):
            if number:
                lines += _bullet(f"- `{blocker}`: {number} row(s)",
                                 [r["id"] for r in rows if blocker in r["external_blockers"]])
    else:
        missing = len(open_on("dependencies_and_rights_documented"))
        lines += [
            f"No row names an external blocker. Read that beside the next section, where {missing}",
            "rows still lack a recorded rights, access or feasibility determination. The register",
            "reports that gap through the gate rather than as a blocker nobody told it about. A",
            "blocker is entered in `governance/register-overlay.json` by whoever establishes it, and",
            "a row that names one leaves every completion count.",
        ]
    lines += ["", "## Rows awaiting a rights, access or feasibility determination", ""]
    awaiting = open_on("dependencies_and_rights_documented")
    if awaiting:
        lines += [
            "Each row's qualification action is recorded beside the entry it comes from, and this",
            "table points there instead of copying it, so rewording a catalog entry cannot leave a",
            "stale paragraph behind.",
            "",
            "| Row | Class | Undocumented limb | Action recorded in |", "| --- | --- | --- | --- |",
        ]
        for row in sorted(awaiting, key=lambda r: (r["record_class"], r["id"])):
            # acceptance_gate builds this verdict as "NOT_SATISFIED: undocumented: <limbs>".
            gap = criteria[row["id"]]["dependencies_and_rights_documented"].split(": ", 2)[2]
            where = next((e for e in row["evidence"] if e.startswith(row["source"] + "#")),
                         row["source"])
            lines.append(f"| `{row['id']}` | {row['record_class']} | {gap} | `{where}` |")
    else:
        lines += ["Every row's dependencies and rights are documented in the catalog or the overlay."]
    lines += [
        "",
        "## Release gates awaiting an owner decision",
        "",
        "| Gate | Recorded value | Qualification state |",
        "| --- | --- | --- |",
    ]
    gates = [r for r in rows if r["record_class"] == "qualification_obligation"]
    for row in sorted(gates, key=lambda r: r["id"]):
        stated = next((e.split("=", 1)[1] for e in row["evidence"] if "=" in e), "unknown")
        lines.append(f"| `{row['id']}` | {stated} | {row['qualification_status']} |")
    lines += [
        "",
        "## Acceptance criteria still open",
        "",
    ]
    for criterion in ACCEPTANCE_CRITERIA:
        blocked = open_on(criterion)
        unassessed = open_on(criterion, "NOT_ASSESSED")
        if not (blocked or unassessed):
            continue
        lines += _bullet(f"- `{criterion}`: {len(blocked)} not satisfied,"
                         f" {len(unassessed)} not assessed",
                         [r["id"] for r in blocked + unassessed])
    unclaimed = sum(1 for row in rows if row["implementation_status"] == "NOT_IMPLEMENTED")
    lines += [
        "",
        f"{unclaimed} rows state no implementation yet, so the criteria about behaviour are not",
        "applicable to them and their gate reads as a work item rather than a pass.",
        "",
        "`documentation_matches_implementation` is the criterion no checker in this repository can",
        "close: mission section 24's second line-by-line independent review is a person reading the",
        "code against the prose. Until that review is recorded the register reports it as not",
        "assessed for every row, and no row is reported ready.",
        "",
        "## Evidence ladder position",
        "",
        "| Rung | Rows |",
        "| --- | --- |",
    ]
    lines += [f"| {level} | {number} |" for level, number
                in _ordered(totals["evidence_levels"], EVIDENCE_ORDER)]
    independent = totals["evidence_levels"].get("INDEPENDENT_IMPLEMENTATION_VERIFIED", 0)
    interchange = totals["evidence_levels"].get("NATIVE_TARGET_INTEROPERABILITY_VERIFIED", 0)
    lines += [
        "",
        f"{independent} rows reach the rung an independent implementation provides and {interchange}",
        "reach a native-target interchange. Both rungs belong to parties outside this repository,",
        "which is why they are listed here rather than counted as progress.",
        "",
    ]
    text = "\n".join(lines)
    # Prose wraps; a markdown table row cannot, so only the prose is length-checked.
    long = [line for line in text.split("\n") if len(line) > 100 and not line.startswith("|")]
    if long:
        fail("register", f"the qualification plan renders {len(long)} prose lines over 100 "
                         f"characters, starting {long[0][:60]!r}")
    return text


def _ordered(table: dict, authority: tuple) -> list:
    """``table`` read in the order the authority lists it, and only that order.

    Two problems are answered here. The committed register cannot carry a key order, because its
    canonical encoding sorts keys for digest stability, so a rendering that followed the document's
    own order would reorder every table when read back from the file. And a counts table that names a
    state outside the vocabulary, or drops one, is a table that silently stopped measuring.
    """
    missing = [key for key in authority if key not in table]
    extra = sorted(set(table) - set(authority))
    if missing or extra:
        fail("register", f"a counts table omits {missing} or names {extra} outside the authority "
                         f"{list(authority)}")
    return [(key, table[key]) for key in authority]


def summary(record: dict, domain: str | None = None, status: str | None = None,
            outstanding_only: bool = True) -> list[str]:
    """The register as a work list, one line per row.

    Read as a queue rather than a tally: a count tells an author how far the project is and
    nothing about what to do, which is why next action is a mandated field of every row. The
    default drops rows already reported complete, because a list of every row where most of them need
    nothing is how a work list stops being one.
    """
    if domain and domain not in DOMAINS:
        fail("register", f"no dashboard domain {domain!r}; the register renders {list(DOMAINS)}")
    if status and status not in IMPLEMENTED_STATES:
        fail("register", f"no implementation state {status!r}; the register uses "
                         f"{list(IMPLEMENTED_STATES)}")
    rows = [r for r in hydrate(record)["rows"]
            if (domain is None or r["domain"] == domain)
            and (status is None or r["implementation_status"] == status)
            and (not outstanding_only or r["implementation_status"] in
                 ("NOT_IMPLEMENTED", "PARTIALLY_IMPLEMENTED") or r["external_blockers"])]
    return [f"{r['id']}\t{r['record_class']}\t{r['implementation_status']}\t"
            f"{r['verification_status']}\t{r['title']}"
            + (f"\t{r['next_action']}" if r["next_action"] else "") for r in rows]


# --- the committed encoding -------------------------------------------------
#
# Mission section 20 asks for one authoritative register, and section 21's criteria are the same
# sentences for most rows: the rows this file derives repeat a couple of hundred distinct texts
# thousands of times. Stated inline, that repetition pushed the document past the per-file bound
# ``oaif.status.read_published`` refuses, so the published site could not carry the register at all.
# The compact encoding states each repeated value once in ``shared`` and lets rows point at it, which
# is the same claim with less paper -- ``hydrate`` returns exactly what ``build`` produced. The
# reference form belongs to the committed file only: ``build`` keeps returning whole rows, so nothing
# in the code has to carry two representations of one register.
SHARED_FIELDS = ("acceptance_criteria", "evidence_provenance", "known_limitations", "next_action",
                 "remaining_dependencies", "source")
SHARED_GATE = "acceptance_gate_criteria"
SHARED_GATE_FIELDS = ("open", "package_reach", "ready")
REFERENCE_PREFIX = "shared:"
# The register's publication bound is its own authority, an independent literal rather than a
# derivation. It used to be `MAX_BYTES * 3 // 4`, which made the parser's input census and the
# register's capacity one fact written twice: raising or lowering a bound meant to stop an untrusted
# document silently changed how much engineering record this publisher could carry. The value stays
# below `oaif/contract.py:38 MAX_BYTES` (1,048,576) so a register this publisher accepts remains
# readable by this repository's own parser; `tests/test_completion_register.py` asserts that ordering.
PUBLICATION_LIMIT = 1_000_000


def _reference_inside(value) -> str | None:
    """A string at any depth of ``value`` that reads as a shared reference, or ``None``.

    The reference form is what the encoder writes, so no value the register derives -- at any nesting
    -- may already spell it. A list element holding one would survive interning and decode into a
    second hop, which is a pointer a reader would never follow.
    """
    if isinstance(value, str):
        return value if value.startswith(REFERENCE_PREFIX) else None
    if isinstance(value, dict):
        for item in value.values():
            found = _reference_inside(item)
            if found:
                return found
    elif isinstance(value, (list, tuple)):
        for item in value:
            found = _reference_inside(item)
            if found:
                return found
    return None


def _intern(field: str, sites: list) -> list:
    """Replace the value at each site by a reference; return one entry per distinct value.

    A site is ``(container, key, row id)``. Two values share an entry only when their canonical JSON
    is equal, so no row is quietly merged with a row that phrases the same claim differently.
    """
    texts, chosen = [], {}
    for container, key, row_id in sites:
        value = container[key]
        if _reference_inside(value):
            fail("register", f"{row_id}: {field} reads as a shared reference, a form this file "
                             "writes and no derived row may spell for itself")
        text = json.dumps(value, sort_keys=True)
        if text not in chosen:
            chosen[text] = f"{REFERENCE_PREFIX}{field}/{len(texts)}"
            texts.append(text)
        container[key] = chosen[text]
    return [json.loads(text) for text in texts]


def deduplicate(record: dict) -> dict:
    """``record`` in the form committed to ``governance/completion-register.json``."""
    compact = json.loads(json.dumps(record))
    rows = compact["rows"]
    shared: dict[str, list] = {}
    for field in (*SHARED_FIELDS, SHARED_GATE, *SHARED_GATE_FIELDS):
        if field == SHARED_GATE:
            sites = [(row["acceptance_gate"], "criteria", row["id"]) for row in rows
                     if isinstance(row.get("acceptance_gate"), dict) and "criteria" in row["acceptance_gate"]]
        elif field in SHARED_GATE_FIELDS:
            sites = [(row["acceptance_gate"], field, row["id"]) for row in rows
                     if isinstance(row.get("acceptance_gate"), dict) and field in row["acceptance_gate"]]
        else:
            sites = [(row, field, row["id"]) for row in rows if field in row]
        distinct = {json.dumps(container[key], sort_keys=True) for container, key, _ in sites}
        # A value no row repeats gains nothing from an indirection, and a reader of the file should
        # find it in the row it belongs to rather than in a shared table of one.
        if len(distinct) < len(sites):
            shared[field] = _intern(field, sites)
    if shared:
        compact["shared"] = shared
    return compact


def hydrate(record: dict) -> dict:
    """``record`` with every shared reference replaced by the value it names.

    Strict in both directions: a reference that names no value, or names a different field than the
    one holding it, is refused, and so is a ``shared`` entry no row cites. A register that decodes to
    something other than what it says it holds is the failure this whole encoding could introduce.
    """
    full = json.loads(json.dumps(record))
    shared = full.pop("shared", {})
    used = {name: set() for name in shared}

    def expand(container, key, field, row_id):
        value = container.get(key)
        if not (isinstance(value, str) and value.startswith(REFERENCE_PREFIX)):
            return
        name, separator, digits = value[len(REFERENCE_PREFIX):].rpartition("/")
        items = shared.get(name) if separator else None
        if (items is None or name != field or not digits.isdigit() or int(digits) >= len(items)):
            fail("register", f"{row_id}: shared reference {value!r} names no {field!r} value the "
                             "register publishes")
        used[name].add(int(digits))
        expanded = items[int(digits)]
        if _reference_inside(expanded):
            fail("register", f"{row_id}: {value!r} names a value that itself holds a shared "
                             "reference; the register encodes one hop, not a chain")
        container[key] = expanded

    for row in full["rows"]:
        for field in SHARED_FIELDS:
            expand(row, field, field, row.get("id", "a register row"))
        if isinstance(row.get("acceptance_gate"), dict):
            expand(row["acceptance_gate"], "criteria", SHARED_GATE, row.get("id", "a register row"))
            for field in SHARED_GATE_FIELDS:
                expand(row["acceptance_gate"], field, field, row.get("id", "a register row"))
    for name, items in shared.items():
        unused = sorted(set(range(len(items))) - used[name])
        if unused:
            fail("register", f"shared table {name!r} publishes values no row cites at "
                             f"{unused}; the register states what its rows claim, nothing beside it")
    return full


def serialise(record: dict) -> bytes:
    payload = canonical(deduplicate(record)) + b"\n"
    if len(payload) > PUBLICATION_LIMIT:
        fail("register", f"the completion register encodes to {len(payload)} bytes, past the "
                         f"{PUBLICATION_LIMIT} byte limit this publisher sets for the register alone "
                         f"(the parser's input census at oaif/contract.py:38 is {MAX_BYTES} bytes, and "
                         "this bound is deliberately kept below it so a register that publishes can "
                         "still be read back). The register has to state what its rows share instead of "
                         "repeating it per row")
    return payload


def verify() -> dict:
    """Refuse unless the committed register and dashboard equal the derived ones."""
    path = data_path(RECORD_DOC)
    if not path.is_file():
        fail("register", f"{RECORD_DOC} is not committed; generate it with the checker")
    record = build()
    if path.read_bytes() != serialise(record):
        fail("register", f"{RECORD_DOC} has drifted from the repository it describes; "
                         "regenerate it rather than editing the numbers")
    loaded = json.loads(path.read_bytes().decode("utf-8"))
    if loaded["counts"] != record["counts"] or loaded["by_domain"] != record["by_domain"]:
        fail("register", "the committed counts do not summarize the rows they claim to")
    rendered = data_path(DASHBOARD_DOC)
    if not rendered.is_file():
        fail("register", f"{DASHBOARD_DOC} is not committed")
    if rendered.read_text(encoding="utf-8") != dashboard(record):
        fail("register", f"{DASHBOARD_DOC} has drifted from the register")
    plan = data_path(PLAN_DOC)
    if not plan.is_file():
        fail("register", f"{PLAN_DOC} is not committed; it is section 23's deliverable 20")
    if plan.read_text(encoding="utf-8") != external_plan(record):
        fail("register", f"{PLAN_DOC} has drifted from the register")
    return record


def _clean_tree() -> None:
    """Refuse to freeze a register over uncommitted tracked bytes.

    The rows read tracked files, so a modified-but-uncommitted ``specification/requirements.md``
    would be summarized from its working copy while every other record in the repository still
    describes the commit. The freeze manifest binds files to a revision; this register describes a
    tree, so the tree has to be the committed one. Untracked files -- the register's own output
    among them -- are not a divergence.
    """
    try:
        probe = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                               cwd=repo_root(), capture_output=True, text=True,
                               timeout=GIT_PROBE_SECONDS)
    except subprocess.TimeoutExpired:
        fail("register", f"git status --porcelain exceeded its {GIT_PROBE_SECONDS}s bound; a git that "
                         "will not answer is not a clean tree, and refusing is the only reading that "
                         "cannot be mistaken for one")
    dirty = probe.stdout.strip()
    if dirty:
        fail("register", "refusing to write a completion register over uncommitted tracked "
                         f"changes:\n{dirty}\ncommit them, then regenerate the register.")


def write() -> dict:
    _clean_tree()
    record = build()
    # Render all three before touching the disk: a refusal in one renderer would otherwise leave the
    # other two committed against a tree that no longer describes, which is the drift this tool exists
    # to prevent.
    rendered = {
        RECORD_DOC: serialise(record),
        DASHBOARD_DOC: dashboard(record),
        PLAN_DOC: external_plan(record),
    }
    for name, payload in rendered.items():
        data_path(name).write_bytes(payload if isinstance(payload, bytes)
                                   else payload.encode("utf-8"))
    return record
