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
import json
import re
import subprocess

from . import __version__ as PROFILE_VERSION
from . import baseline, models
from .contract import InvalidContract, canonical, data_path, fail, load, repo_root

FORMAT = f"oaif.completion-register/{PROFILE_VERSION}"
OVERLAY_DOC = "governance/register-overlay.json"
RECORD_DOC = "governance/completion-register.json"
DASHBOARD_DOC = "governance/completion-dashboard.md"

MISSION_DOC = "governance/missions/oaif-3.0.0-global-sdv-mission.md"
REQUIREMENTS_DOC = "specification/requirements.md"
CATALOG_DOC = "bindings/catalog.json"
COVERAGE_CSV = "research/global-sdv-coverage-2026-12-18/coverage-obligations.csv"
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
# Section 18's ladder, ordered, so a refusal can name the rung it stopped at.
EVIDENCE_LEVELS = (
    "STRUCTURALLY_VALIDATED", "SEMANTICALLY_VALIDATED", "REFERENCE_IMPLEMENTATION_EXECUTED",
    "INDEPENDENT_IMPLEMENTATION_VERIFIED", "NATIVE_TARGET_INTEROPERABILITY_VERIFIED",
    "PHYSICAL_HARDWARE_QUALIFIED", "INDEPENDENTLY_APPROVED",
)
# Rungs this repository may not claim for itself: the fourth and beyond belong to someone
# outside it, so an overlay entry reaching them must name that party.
EXTERNAL_RUNGS = EVIDENCE_LEVELS[3:]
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
    "OAIF2-019": "AI", "OAIF2-020": "AI",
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
    path = data_path(CAPABILITY_MATRIX)
    if not path.is_file():
        return {}
    return json.loads(path.read_bytes().decode("utf-8"))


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
    return {"WIRE": "oaif/wire.py", "MODEL": "oaif/models.py", "NATIVE": "oaif/native.py"}[
        kind if kind in ("WIRE", "MODEL", "NATIVE") else "NATIVE"]


def derived_rows(tests: dict | None = None, matrix: dict | None = None,
                 sources: dict | None = None) -> list:
    """Every row the repository can state about itself, before overlay dispositions."""
    sources = test_sources() if sources is None else sources
    tests = defined_tests(sources) if tests is None else tests
    matrix = capability_matrix() if matrix is None else matrix
    exercising = profile_tests(sources)
    rows = []

    for row in ROW_HEAD.findall(data_path(REQUIREMENTS_DOC).read_text(encoding="utf-8")):
        rid, title, evidence_text = row
        cited = sorted({t for t in TEST_TOKEN.findall(evidence_text) if t in tests})
        rows.append({
            "id": rid, "record_class": "requirement", "title": title.strip(),
            "source": REQUIREMENTS_DOC, "requirement_reference": [f"{REQUIREMENTS_DOC}#{rid}"],
            "implementation_location": sorted({tests[t] for t in cited}),
            "technology_target": None, "evidence": cited,
            "unmet_citations": sorted({t for t in TEST_TOKEN.findall(evidence_text) if t not in tests}),
            "known_limitations": evidence_text.strip(),
            "domain": REQUIREMENT_DOMAIN.get(rid, CLASS_DOMAIN["requirement"]),
            "implementation_status": "PARTIALLY_IMPLEMENTED" if cited else "NOT_IMPLEMENTED",
            "verification_status": "PARTIALLY_VERIFIED" if cited else "NOT_RUN",
        })

    with data_path(COVERAGE_CSV).open(encoding="utf-8", newline="") as handle:
        for obligation in csv.DictReader(handle):
            gid = obligation["id"].strip()
            links = [x.strip() for x in obligation["related_candidate_requirements"].split(";")
                     if x.strip()]
            tag = obligation["domain"].strip()
            if tag not in GSDV_DOMAIN:
                fail("register", f"{gid} carries the subject tag {tag!r}, which no dashboard "
                                 "domain accepts")
            rows.append({
                "id": gid, "record_class": "research_obligation",
                "title": obligation["title"].strip(), "source": COVERAGE_CSV,
                "requirement_reference": [f"{REQUIREMENTS_DOC}#{x}" for x in links],
                "implementation_location": [], "technology_target": None,
                "evidence": [f"{COVERAGE_CSV}#{gid}"],
                # The register's status column is the honest ceiling here: every row is
                # PROPOSED_REVIEW_ONLY, so section 10's disposition is an outstanding
                # obligation, not a completed one, whatever the proposed disposition says.
                "known_limitations": f"Priority {obligation['priority']}; proposed "
                                     f"{obligation['proposed_disposition']}; register status "
                                     f"{obligation['status']}.",
                "acceptance_criteria": obligation["acceptance_evidence"].strip(),
                "next_action": obligation["proposed_coverage_obligation"].strip(),
                "domain": GSDV_DOMAIN[tag],
                "implementation_status": "NOT_IMPLEMENTED", "verification_status": "NOT_RUN",
            })

    for entry in json.loads(data_path(CATALOG_DOC).read_bytes().decode("utf-8"))["entries"]:
        executable = entry["state"] == "EXECUTABLE_SLICE"
        domain = TARGET_DOMAIN.get(entry["id"], LAYER_DOMAIN[entry["layer"]])
        rows.append({
            "id": f"TARGET-{entry['id']}", "record_class": "technology_target",
            "title": entry["name"], "source": CATALOG_DOC, "requirement_reference": [],
            "implementation_location": [slice_module(entry["exercise_kind"])] if executable else [],
            "technology_target": entry["id"],
            "evidence": [f"{CATALOG_DOC}#{entry['id']}", entry["evidence_basis"],
                         entry["qualification_state"]],
            "known_limitations": entry["scope"], "next_action": entry["qualification"],
            "domain": domain,
            "implementation_status": "PARTIALLY_IMPLEMENTED" if executable else "NOT_IMPLEMENTED",
            "verification_status": "PARTIALLY_VERIFIED" if executable else "NOT_RUN",
        })
        if not executable:
            continue
        profile = entry["profile"]
        modules = exercising.get(profile, [])
        rows.append({
            "id": f"BINDING-{profile}", "record_class": "binding",
            "title": f"{entry['name']} slice {profile}", "source": CATALOG_DOC,
            "requirement_reference": [], "implementation_location": [slice_module(entry["exercise_kind"])],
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
        rows.append({
            "id": f"SDK-{slug(language)}", "record_class": "language_sdk", "title": language,
            "source": f"{MISSION_DOC} section 11", "requirement_reference": [],
            "implementation_location": [], "technology_target": None, "evidence": [],
            "known_limitations": "No SDK artifact for this language is committed.",
            "next_action": "", "domain": "Programming languages",
            "implementation_status": "NOT_IMPLEMENTED", "verification_status": "NOT_RUN",
        })

    for capability in section_bullets(6):
        cid = f"CAP-{slug(capability)}"
        declared = matrix.get(cid, {})
        rows.append({
            "id": cid, "record_class": "interface_capability", "title": capability,
            "source": f"{MISSION_DOC} section 6", "requirement_reference": [],
            "implementation_location": sorted(declared.get("locations", [])),
            "technology_target": None, "evidence": declared.get("evidence", []),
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
            "source": f"{MISSION_DOC} section 4", "requirement_reference": [],
            "implementation_location": [], "technology_target": None, "evidence": [],
            "known_limitations": "", "next_action": "", "domain": CLASS_DOMAIN["review_finding"],
            "implementation_status": "NOT_IMPLEMENTED", "verification_status": "NOT_RUN",
        })

    for activity in section_bullets(18):
        rows.append({
            "id": f"TCK-{slug(activity)}", "record_class": "verification_activity",
            "title": activity, "source": f"{MISSION_DOC} section 18", "requirement_reference": [],
            "implementation_location": [], "technology_target": None, "evidence": [],
            "known_limitations": "", "next_action": "",
            "domain": CLASS_DOMAIN["verification_activity"],
            "implementation_status": "NOT_IMPLEMENTED", "verification_status": "NOT_RUN",
        })

    gates = json.loads(data_path(GATES_DOC).read_bytes().decode("utf-8"))["gates"]
    for name, value in sorted(gates.items()):
        rows.append({
            "id": f"GATE-{name}", "record_class": "qualification_obligation",
            "title": f"Release gate {name.replace('_', ' ')}", "source": GATES_DOC,
            "requirement_reference": [], "implementation_location": [GATES_DOC],
            "technology_target": None, "evidence": [f"{GATES_DOC}#{name}={value}"],
            "known_limitations": "", "next_action": "",
            "domain": CLASS_DOMAIN["qualification_obligation"],
            "implementation_status": "NOT_IMPLEMENTED", "verification_status": "NOT_RUN",
            # Read off the gate's own recorded value: BLOCKED is the one value the file itself
            # states as an external stop. A recorded direction or a local pass is progress
            # towards a qualification, not one, so it stays NOT_RUN rather than being promoted.
            "qualification_status": GATE_VALUES.get(value, "NOT_RUN"),
        })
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
    matrix = capability_matrix()
    rows = []
    for row in derived_rows(tests, matrix, sources):
        if row.get("unmet_citations"):
            fail("register", f"{row['id']} is cited to test names no module defines: "
                             f"{row['unmet_citations']}")
        entry = _disposition(overlay, row)
        blockers = sorted(set(entry.get("external_blockers", [])))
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
            if "/" in cited and "#" not in cited and not tree_file(cited):
                fail("register", f"{row['id']} cites {cited}, which is not in the tree")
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
            "evidence": evidence,
            "evidence_level": level,
            # Section 18's rungs above the third are reached by someone else, so who is recorded
            # beside the rung. An unattributed claim of independent verification would otherwise
            # survive as a bare assertion in a committed artifact.
            "evidence_provenance": entry.get("evidence_provenance", ""),
            "external_blockers": blockers,
            "id": row["id"],
            "implementation_location": location,
            "implementation_status": implementation,
            "integration_status": entry.get("integration_status", "NOT_INTEGRATED"),
            "known_limitations": entry.get("known_limitations", row["known_limitations"]),
            "next_action": entry.get("next_action", row.get("next_action", "")),
            "qualification_status": entry.get("qualification_status",
                                             row.get("qualification_status", "NOT_RUN")),
            "record_class": row["record_class"],
            "remaining_dependencies": sorted(set(entry.get("remaining_dependencies", []))),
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
        },
        "counts": _counts(rows),
        "by_domain": _domain_counts(rows),
        "rows": rows,
    }


def dashboard(record: dict | None = None) -> str:
    """The section 22 table, rendered only from the register's own counts."""
    record = record or build()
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
    for domain, cells in record["by_domain"].items():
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
    lines += [f"| {cls} | {number} |" for cls, number in totals["by_class"].items()]
    lines += ["", "## External blockers", "", "| Blocker class | Rows |", "| --- | --- |"]
    lines += [f"| {blocker} | {number} |" for blocker, number in totals["external_blockers"].items()]
    lines += [
        "",
        "## Evidence ladder",
        "",
        "| Rung | Rows |",
        "| --- | --- |",
    ]
    lines += [f"| {level} | {number} |" for level, number in totals["evidence_levels"].items()]
    lines += [
        "",
        "This dashboard records measured reach. It is not an approval, a certification or a",
        "release admission; `governance/release-gates.json` holds those, separately, and this",
        "file cannot edit that one.",
        "",
    ]
    return "\n".join(lines)


def summary(record: dict, domain: str | None = None, status: str | None = None,
            outstanding_only: bool = True) -> list[str]:
    """The register as a work list, one line per row.

    Read as a queue rather than a tally: a count tells an author how far the project is and
    nothing about what to do, which is why next action is a mandated field of every row. The
    default drops rows already reported complete, because a list of 421 lines where 142 need
    nothing is how a work list stops being one.
    """
    if domain and domain not in DOMAINS:
        fail("register", f"no dashboard domain {domain!r}; the register renders {list(DOMAINS)}")
    if status and status not in IMPLEMENTED_STATES:
        fail("register", f"no implementation state {status!r}; the register uses "
                         f"{list(IMPLEMENTED_STATES)}")
    rows = [r for r in record["rows"]
            if (domain is None or r["domain"] == domain)
            and (status is None or r["implementation_status"] == status)
            and (not outstanding_only or r["implementation_status"] in
                 ("NOT_IMPLEMENTED", "PARTIALLY_IMPLEMENTED") or r["external_blockers"])]
    return [f"{r['id']}\t{r['record_class']}\t{r['implementation_status']}\t"
            f"{r['verification_status']}\t{r['title']}"
            + (f"\t{r['next_action']}" if r["next_action"] else "") for r in rows]


def serialise(record: dict) -> bytes:
    return canonical(record) + b"\n"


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
    return record


def _clean_tree() -> None:
    """Refuse to freeze a register over uncommitted tracked bytes.

    The rows read tracked files, so a modified-but-uncommitted ``specification/requirements.md``
    would be summarized from its working copy while every other record in the repository still
    describes the commit. The freeze manifest binds files to a revision; this register describes a
    tree, so the tree has to be the committed one. Untracked files -- the register's own output
    among them -- are not a divergence.
    """
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                           cwd=repo_root(), capture_output=True, text=True).stdout.strip()
    if dirty:
        fail("register", "refusing to write a completion register over uncommitted tracked "
                         f"changes:\n{dirty}\ncommit them, then regenerate the register.")


def write() -> dict:
    _clean_tree()
    record = build()
    data_path(RECORD_DOC).write_bytes(serialise(record))
    data_path(DASHBOARD_DOC).write_text(dashboard(record), encoding="utf-8", newline="")
    return record
