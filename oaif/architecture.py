"""SDV architecture classes and the coherence of a heterogeneous deployment.

OAIF describes interfaces, so this module does not claim that a vehicle runs anything. What it can do
is state, for each architecture class an SDV programme deploys, which execution substrate a component
presupposes, how strict a timing obligation an interface placed there may carry without a stated
reservation, and whether the class keeps its obligations inside the operator's boundary or reaches
through an external dependency. A deployment review then refuses the combinations where those
declarations contradict each other or contradict the contracts pinned to them, which is the concrete
sense in which OAIF "supports" heterogeneous architectures: it can say what the mix assumed and refuse
a mix that quietly drops an obligation.

Single sources, read rather than restated:
  * the timing class order and the state modes -- ``oaif/composition.py``;
  * the evidence vocabulary a coverage row may carry -- ``oaif/catalog.py``.

Limits, stated rather than implied. Every class here is an author declaration: no row is a measurement
of a real ECU, hypervisor, scheduler or cloud service, and a passing review reports deployment
conformance and runtime behaviour as unassessed (``specification/assurance.md``). A class is admitted
as a *describable* architecture, never as a supported or certified platform.
"""
from __future__ import annotations

from . import GRAMMAR_IDENTITY
from .catalog import NOT_ASSESSED_BY_REFERENCE_TOOL
from .composition import state_modes, timing_class_order
from .contract import check_tree, data_path, digest, fail, load, structural

# Every artifact class this module emits carries the interface grammar identity, derived from the one
# place that declares it: an emitted document that reads as a 1.x artifact, or that follows a release
# bump the grammar did not make, is a second, contradictory version statement
# (tests/test_version_authority.py refuses either outright).
DEPLOYMENT_FORMAT = f"oaif.architecture-deployment/{GRAMMAR_IDENTITY}"
REVIEW_FORMAT = f"oaif.architecture-review/{GRAMMAR_IDENTITY}"
COVERAGE_FORMAT = f"oaif.architecture-coverage/{GRAMMAR_IDENTITY}"
COVERAGE_SUMMARY_FORMAT = f"oaif.architecture-coverage-summary/{GRAMMAR_IDENTITY}"
MAX_COMPONENTS = 256

# The strictness order comes from the facet schema, not from this module, so a reordering there moves
# the ceilings here instead of leaving a second ranking to drift out of agreement with the first.
TIMING_ORDER = timing_class_order()
STATE_MODES = state_modes()


def _rank(timing_class: str) -> int:
    """Position in the schema's strictest-first order; smaller is a stricter obligation."""
    if timing_class not in TIMING_ORDER:
        fail("architecture", f"unknown timing class {timing_class!r}")
    return TIMING_ORDER.index(timing_class)


# Substrates a component can be placed on. An architecture class names the ones it presupposes; a
# component declares the one it actually runs on, which is what makes nesting checkable.
SUBSTRATES = ("bare_metal", "rtos", "posix", "microkernel", "container", "virtual_machine",
              "hypervisor_partition", "accelerator_offload", "external_service", "unspecified")

# What each host substrate is able to run. One relation, read in whichever direction a deployment
# needs it: a component nested inside another is admissible only when the outer component's substrate
# can host the inner one's, so "a container inside a bare-metal ECU" is refused as a contradiction and
# not as a preference.
HOSTABLE = {
    "bare_metal": {"bare_metal", "unspecified"},
    "rtos": {"rtos", "unspecified"},
    "posix": {"posix", "container", "accelerator_offload", "external_service", "unspecified"},
    "microkernel": {"microkernel", "container", "unspecified"},
    "container": {"container", "external_service", "accelerator_offload", "unspecified"},
    "virtual_machine": {"virtual_machine", "posix", "rtos", "microkernel", "container", "unspecified"},
    "hypervisor_partition": {"hypervisor_partition", "bare_metal", "rtos", "posix", "microkernel",
                             "virtual_machine", "unspecified"},
    "accelerator_offload": {"accelerator_offload", "unspecified"},
    "external_service": {"external_service", "unspecified"},
    "unspecified": set(SUBSTRATES),
}

# The 29 architecture classes. ``substrate`` lists what a component placed in the class may run on,
# ``ceiling`` is the strictest timing obligation the class carries without a stated reservation,
# ``boundary`` says whether the class keeps its obligations inside the operator, and ``hosts`` names
# the classes this one may be nested inside, so a deployment cannot claim a zonal controller sitting
# inside a bare-metal ECU.
ARCHITECTURE_CLASSES: dict[str, dict] = {
    "distributed_ecu": {
        "label": "Distributed ECUs",
        "group": "topology",
        "substrate": ("bare_metal", "rtos", "posix"),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": ("domain_controller", "zonal_controller", "central_vehicle_computer", "automotive_hpc"),
        "assumption": "One owner-operated compute node per function, reached over an in-vehicle network.",
    },
    "domain_controller": {
        "label": "Domain controllers",
        "group": "topology",
        "substrate": ("rtos", "posix", "microkernel", "hypervisor_partition"),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": ("central_vehicle_computer", "automotive_hpc", "zonal_controller"),
        "assumption": "A functional group's interfaces consolidate here, so a seam crossing out of the "
                      "domain leaves the group's timing assumptions behind.",
    },
    "zonal_controller": {
        "label": "Zonal controllers",
        "group": "topology",
        "substrate": ("rtos", "posix", "microkernel", "hypervisor_partition"),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": ("central_vehicle_computer", "automotive_hpc"),
        "assumption": "Zone-local I/O and actuation with a central computer above it; an interface placed "
                      "here is expected to survive losing that uplink.",
    },
    "central_vehicle_computer": {
        "label": "Central vehicle computers",
        "group": "topology",
        "substrate": ("posix", "microkernel", "virtual_machine", "hypervisor_partition"),
        "ceiling": "firm",
        "boundary": "in_vehicle",
        "hosts": ("automotive_hpc",),
        "assumption": "Vehicle-wide coordination rather than actuation, so a member with an actuation "
                      "effect placed here states its own reservation.",
    },
    "automotive_hpc": {
        "label": "Automotive HPC",
        "group": "topology",
        "substrate": ("posix", "virtual_machine", "accelerator_offload", "hypervisor_partition"),
        "ceiling": "soft",
        "boundary": "in_vehicle",
        "hosts": (),
        "assumption": "High throughput with accelerators; an accelerator offload never shortens a "
                      "deadline, it only moves work that already had one.",
    },
    "mixed_criticality": {
        "label": "Mixed-criticality systems",
        "group": "integration_model",
        "substrate": ("rtos", "microkernel", "hypervisor_partition", "posix"),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": ("automotive_hpc", "central_vehicle_computer", "domain_controller", "zonal_controller"),
        "assumption": "Components of different criticality share a host, so every co-resident component "
                      "must name the class it is isolated with; absence is a refusal, not a default.",
    },
    "bare_metal": {
        "label": "Bare-metal systems",
        "group": "substrate",
        "substrate": ("bare_metal",),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": ("distributed_ecu", "mixed_criticality", "hypervisor"),
        "assumption": "No OS layer between the interface and the device, so no container or virtualisation "
                      "claim may be made for a component placed here.",
    },
    "rtos": {
        "label": "RTOS systems",
        "group": "substrate",
        "substrate": ("rtos",),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": ("distributed_ecu", "zonal_controller", "domain_controller", "mixed_criticality"),
        "assumption": "A bounded scheduler with declared priorities; a timing obligation is met by "
                      "configuration the operator controls.",
    },
    "posix": {
        "label": "POSIX systems",
        "group": "substrate",
        "substrate": ("posix",),
        "ceiling": "firm",
        "boundary": "in_vehicle",
        "hosts": ("domain_controller", "central_vehicle_computer", "automotive_hpc", "edge_computing"),
        "assumption": "General-purpose scheduling, so a hard obligation placed here needs a stated "
                      "reservation or is refused.",
    },
    "microkernel": {
        "label": "Microkernel systems",
        "group": "substrate",
        "substrate": ("microkernel",),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": ("domain_controller", "zonal_controller", "mixed_criticality", "central_vehicle_computer"),
        "assumption": "Drivers and services run as separate address spaces, so an interface's failure "
                      "domain stops at the server that answers it.",
    },
    "container": {
        "label": "Containers",
        "group": "substrate",
        "substrate": ("container",),
        "ceiling": "soft",
        "boundary": "in_vehicle",
        "hosts": ("posix", "automotive_hpc", "central_vehicle_computer", "edge_computing"),
        "assumption": "A shared kernel with a namespace boundary; the class carries no isolation claim "
                      "beyond that boundary and inherits the host's update model.",
    },
    "virtual_machine": {
        "label": "Virtual machines",
        "group": "substrate",
        "substrate": ("virtual_machine",),
        "ceiling": "firm",
        "boundary": "in_vehicle",
        "hosts": ("hypervisor", "automotive_hpc", "central_vehicle_computer"),
        "assumption": "A complete guest OS, so a component here may carry its own update and restart "
                      "cycle independent of a neighbour.",
    },
    "hypervisor": {
        "label": "Hypervisors",
        "group": "substrate",
        "substrate": ("hypervisor_partition",),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": ("automotive_hpc", "central_vehicle_computer", "mixed_criticality"),
        "assumption": "The isolation boundary a mixed-criticality mix relies on; partitions are peers, "
                      "so no partition may be described as hosting the one that isolates it.",
    },
    "hardware_software_codesign": {
        "label": "Hardware/software co-design",
        "group": "integration_model",
        "substrate": ("bare_metal", "accelerator_offload", "rtos"),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": ("automotive_hpc", "distributed_ecu"),
        "assumption": "An interface whose behaviour depends on a device description that is not itself "
                      "software, so the description is pinned as an external definition.",
    },
    "connected_vehicle": {
        "label": "Connected vehicles",
        "group": "deployment_context",
        "substrate": ("posix", "rtos", "external_service"),
        "ceiling": "soft",
        "boundary": "operator",
        "hosts": ("cloud_connected_vehicle", "edge_computing", "legacy_and_modern_networks"),
        "assumption": "Reachability exists but is not an obligation; an interface here must state what "
                      "it does while the link is down.",
    },
    "cloud_connected_vehicle": {
        "label": "Cloud-connected vehicles",
        "group": "deployment_context",
        "substrate": ("external_service", "posix"),
        "ceiling": "best_effort",
        "boundary": "external",
        "hosts": (),
        "assumption": "The far side is a third party outside the operator's build, so no in-vehicle "
                      "timing obligation may be discharged here and no interface metadata authorizes it.",
    },
    "disconnected_vehicle": {
        "label": "Disconnected vehicles",
        "group": "deployment_context",
        "substrate": ("bare_metal", "rtos", "posix", "microkernel"),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": (),
        "assumption": "No external reach at all: the offline-capable baseline, so any component placed "
                      "under this class must resolve without an external service.",
    },
    "legacy_and_modern_networks": {
        "label": "Legacy and modern networks",
        "group": "deployment_context",
        "substrate": ("bare_metal", "rtos", "posix"),
        "ceiling": "firm",
        "boundary": "in_vehicle",
        "hosts": ("distributed_ecu", "domain_controller", "zonal_controller"),
        "assumption": "The same interface crosses a gateway between network generations, so a seam here "
                      "names both sides rather than assuming one transport reaches through.",
    },
    "software_defined_commercial_vehicle": {
        "label": "Software-defined commercial vehicles",
        "group": "market_segment",
        "substrate": ("posix", "container", "virtual_machine"),
        "ceiling": "firm",
        "boundary": "operator",
        "hosts": ("cloud_connected_vehicle", "edge_computing"),
        "assumption": "Fleet-scale update and per-vehicle variation, so an interface is expected to be "
                      "versioned against a fleet pin rather than one build.",
    },
    "agricultural_vehicle": {
        "label": "Agricultural vehicles",
        "group": "market_segment",
        "substrate": ("rtos", "posix", "bare_metal"),
        "ceiling": "firm",
        "boundary": "operator",
        "hosts": (),
        "assumption": "Long service life with vendor-proprietary field buses and intermittent coverage, "
                      "so an interface states its behaviour across a season-scale absence of link.",
    },
    "off_highway_vehicle": {
        "label": "Off-highway vehicles",
        "group": "market_segment",
        "substrate": ("rtos", "bare_metal", "posix"),
        "ceiling": "firm",
        "boundary": "operator",
        "hosts": (),
        "assumption": "Machine-level networks with their own address and frame conventions, plus remote "
                      "operation where no vehicle-side operator exists.",
    },
    "electric_vehicle": {
        "label": "Electric vehicles",
        "group": "market_segment",
        "substrate": ("rtos", "posix", "bare_metal"),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": ("connected_vehicle",),
        "assumption": "High-voltage and charging interfaces whose effect is physical, so an availability "
                      "claim on them is a safety-relevant statement and not a metadata default.",
    },
    "hybrid_vehicle": {
        "label": "Hybrid vehicles",
        "group": "market_segment",
        "substrate": ("rtos", "bare_metal", "posix"),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": ("connected_vehicle",),
        "assumption": "Two energy paths whose interfaces must stay distinguishable, so one member cannot "
                      "stand for both.",
    },
    "autonomous_system": {
        "label": "Autonomous systems",
        "group": "capability",
        "substrate": ("posix", "accelerator_offload", "virtual_machine"),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": ("automotive_hpc", "robotics", "edge_computing"),
        "assumption": "Perception through actuation with a degraded mode, so an interface carries a "
                      "quality or confidence reading rather than a single value.",
    },
    "robotics": {
        "label": "Robotics",
        "group": "capability",
        "substrate": ("posix", "rtos", "accelerator_offload"),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": (),
        "assumption": "Closed-loop motion with its own middleware traditions, so a component here is "
                      "described against that middleware rather than flattened into generic transport.",
    },
    "humanoid_system": {
        "label": "Humanoid systems",
        "group": "capability",
        "substrate": ("posix", "rtos", "accelerator_offload"),
        "ceiling": "hard",
        "boundary": "in_vehicle",
        "hosts": ("robotics",),
        "assumption": "Continuous whole-body control in contact with people, so an actuation member is "
                      "expected to state limits and an availability consequence.",
    },
    "edge_computing": {
        "label": "Edge computing",
        "group": "edge",
        "substrate": ("posix", "container", "virtual_machine"),
        "ceiling": "soft",
        "boundary": "operator",
        "hosts": ("cloud_connected_vehicle",),
        "assumption": "Near but not on the vehicle: reachability is better than cloud and still not an "
                      "obligation an in-vehicle seam may depend on.",
    },
    "iot": {
        "label": "Internet of Things",
        "group": "edge",
        "substrate": ("rtos", "posix", "external_service"),
        "ceiling": "best_effort",
        "boundary": "external",
        "hosts": ("edge_computing", "cloud_connected_vehicle"),
        "assumption": "Constrained devices behind a gateway that is often somebody else's, so an "
                      "interface names what it loses when the gateway does not carry it.",
    },
    "digital_twin": {
        "label": "Digital twins",
        "group": "edge",
        "substrate": ("posix", "container", "external_service"),
        "ceiling": "best_effort",
        "boundary": "operator",
        "hosts": ("edge_computing", "cloud_connected_vehicle", "automotive_hpc"),
        "assumption": "A model of the vehicle rather than the vehicle, so a twin's answers are "
                      "simulated observations and are never reported as a device exercise.",
    },
    # Named so the charging classes can nest it; it is not one of the 29 mission classes.
    "charging_interface": {
        "label": "Charging interface (supporting)",
        "group": "supporting",
        "substrate": ("rtos", "bare_metal", "external_service"),
        "ceiling": "firm",
        "boundary": "external",
        "hosts": ("electric_vehicle", "hybrid_vehicle", "connected_vehicle", "edge_computing"),
        "assumption": "The off-board side of an electric or hybrid charge session, kept separate so a "
                      "vehicle-side member cannot stand for the charger's.",
    },
}

MISSION_CLASSES = tuple(k for k, v in ARCHITECTURE_CLASSES.items() if v["group"] != "supporting")
BOUNDARIES = ("in_vehicle", "operator", "external")
REVIEW_STAGES = ("format", "substrate", "nesting", "timing", "boundary", "state")


def class_persistence(name: str) -> bool:
    """Whether a component placed in this class can be relied on to keep state between calls.

    Derived from the ownership boundary rather than declared per class, so a class cannot say one
    thing about who owns it and another about whether its data survives: an obligation that lives
    outside the operator's persistence — a charger, a third-party cloud, a constrained device behind
    somebody else's gateway — has no state here to read back.
    """
    return known_class(name, "class_persistence")["boundary"] != "external"

# What a coverage row may claim, and what evidence a claim may rest on. Both are deliberately below
# anything an approval could read: the strongest state here still says OAIF described the class.
COVERAGE_STATES = ("DECLARED_ONLY", "MODELLED", "EXERCISED")
COVERAGE_BASES = (NOT_ASSESSED_BY_REFERENCE_TOOL, "reference tool executed", "host build executed")


def known_class(name: str, where: str) -> dict:
    """The class declaration, refusing an unknown identifier with the place that named it."""
    if name not in ARCHITECTURE_CLASSES:
        fail("architecture", f"{where} names no declared architecture class: {name!r}")
    return ARCHITECTURE_CLASSES[name]


def _component(document: dict, name: str) -> dict:
    for component in document["components"]:
        if component["name"] == name:
            return component
    fail("architecture", f"a seam names the component {name!r}, which the deployment does not declare")


def _obligations(contract: dict, pool: dict[str, dict]) -> list[tuple[str, str | None, str | None]]:
    """``(where, timing class, state mode)`` for everything a pinned contract promises.

    Two dialects carry these fields in the shipped examples: a contract states its facets on the
    document itself, and a member states them by naming another contract in the ``contracts`` pool the
    review was given. Both are read, because checking only the document would let a member's obligation
    go unseen and checking only members would miss the document-level promise. A named facet that is
    neither an inline object nor a resolvable alias is refused rather than skipped: an obligation this
    reviewer cannot read is not an obligation that is absent.
    """
    found = []
    for where, facets in _facet_sets(contract, pool):
        timing = facets.get("timing") if isinstance(facets.get("timing"), dict) else None
        state = facets.get("state") if isinstance(facets.get("state"), dict) else None
        timing_class = (timing or {}).get("class")
        state_mode = (state or {}).get("mode")
        if timing_class is not None and timing_class not in TIMING_ORDER:
            fail("architecture", f"{where} names the timing class {timing_class!r}, outside the order "
                                 f"{', '.join(TIMING_ORDER)} read from the interface schema")
        if state_mode is not None and state_mode not in STATE_MODES:
            fail("architecture", f"{where} names the state mode {state_mode!r}, outside "
                                 f"{', '.join(STATE_MODES)} read from the interface schema")
        found.append((where, timing_class, state_mode))
    return found


def _facet_sets(document: dict, pool: dict[str, dict]) -> list[tuple[str, dict]]:
    """Every facet mapping a contract declares, with reference-dialect aliases resolved.

    The document's own ``facets`` come first, then one entry per member that declares facets. A facet
    slot holding a string is a contract reference: the alias must resolve inside this document's
    ``contracts`` map, and the referenced document must itself be in the pool the review was handed, or
    the promise cannot be read and the review refuses.
    """
    sets = []
    document_facets = document.get("facets", {})
    if isinstance(document_facets, dict) and document_facets:
        sets.append(("the contract document", document_facets))
    members = document.get("members", {})
    members = members if isinstance(members, dict) else {m.get("name", "?"): m for m in members}
    for member, body in members.items():
        if not isinstance(body, dict):
            continue
        facets = body.get("facets", {})
        if not isinstance(facets, dict) or not facets:
            continue
        resolved = {}
        for name, facet in facets.items():
            if isinstance(facet, dict):
                resolved[name] = facet
                continue
            if not isinstance(facet, str):
                fail("architecture", f"the member {member!r} declares its {name} facet as "
                                     f"{type(facet).__name__}, which is neither a facet nor a reference")
            alias = document.get("contracts", {}).get(facet)
            if alias is None:
                fail("architecture", f"the member {member!r} refers its {name} facet to the contract "
                                     f"alias {facet!r}, which the contract declares no such alias for")
            referenced = pool.get(alias) if isinstance(alias, str) else None
            if not isinstance(referenced, dict):
                fail("architecture", f"the member {member!r} refers its {name} facet to {alias!r}, a "
                                     f"contract this review was not given, so the promise cannot be read")
            resolved[name] = referenced.get("facets", {}).get(name, {})
        sets.append((f"the member {member!r}", resolved))
    return sets


def check_class_surface() -> None:
    """The class table is internally coherent before any deployment is read against it.

    A class whose substrate list is empty, whose ceiling is not in the schema's order, or whose hosts
    name a class that does not name it back as a possible host, would make a review pass on a table
    that cannot actually constrain anything.
    """
    if len(MISSION_CLASSES) != 29:
        fail("architecture", f"{len(MISSION_CLASSES)} mission architecture classes are declared, expected 29")
    for name, declared in ARCHITECTURE_CLASSES.items():
        for field in ("label", "group", "substrate", "ceiling", "boundary", "hosts", "assumption"):
            if field not in declared:
                fail("architecture", f"the class {name} declares no {field}")
        if not declared["substrate"] or any(s not in SUBSTRATES for s in declared["substrate"]):
            fail("architecture", f"the class {name} names a substrate outside the closed set")
        if declared["ceiling"] not in TIMING_ORDER:
            fail("architecture", f"the class {name} sets a ceiling outside the schema's timing classes")
        if declared["boundary"] not in BOUNDARIES:
            fail("architecture", f"the class {name} names an unknown ownership boundary")
        if name in declared["hosts"]:
            fail("architecture", f"the class {name} lists itself as one of its own hosts")
        for host in declared["hosts"]:
            host_class = known_class(host, f"the class {name}'s hosts")
            if name in host_class["hosts"]:
                fail("architecture",
                     f"{name} may sit inside {host} and {host} may sit inside {name}, so the "
                     f"placement order the table declares has no top")
            if not any(guest in HOSTABLE[outer] for outer in host_class["substrate"]
                       for guest in declared["substrate"]):
                fail("architecture",
                     f"{name} claims it can sit inside {host}, but no substrate {host} runs on is able "
                     f"to host any substrate {name} runs on")
    _refuse_class_cycles()


def _refuse_class_cycles() -> None:
    """The placement relation must be a strict order, or no deployment has a top level.

    The pair test above catches a class that admits a class which admits it back. A three-class loop
    passes that test and still makes nesting undecidable, so the whole graph is walked here.
    """
    for start in ARCHITECTURE_CLASSES:
        seen, stack = set(), [start]
        while stack:
            cursor = stack.pop()
            if cursor in seen:
                if cursor == start:
                    fail("architecture", f"the class table places {start} inside itself through a chain "
                                         f"of admissions, so a nesting depth has no bottom")
                continue
            seen.add(cursor)
            stack.extend(ARCHITECTURE_CLASSES[cursor]["hosts"])


def review(deployment: dict, contracts: dict[str, dict] | None = None) -> dict:
    """Refuse the incoherence a heterogeneous deployment can hide, and report what was assumed.

    ``contracts`` maps a contract digest to the parsed contract, so a component that pins one is read
    against its real members instead of against the deployment's own description of them. Without it
    the timing and state stages report ``NOT_SUPPLIED`` rather than passing quietly: an unchecked
    stage is stated as unchecked.
    """
    check_class_surface()
    check_tree(deployment)
    structural(deployment, "architecture-deployment.schema.json")
    if len(deployment["components"]) > MAX_COMPONENTS:
        fail("architecture", f"a deployment describes at most {MAX_COMPONENTS} components")
    contracts = contracts or {}

    names = [component["name"] for component in deployment["components"]]
    if len(set(names)) != len(names):
        fail("architecture", "two components share a name, so a seam could not say which one it joined")

    placed = {}
    for component in deployment["components"]:
        declared = known_class(component["architecture"], f"the component {component['name']!r}")
        if component["substrate"] not in declared["substrate"]:
            fail("architecture",
                 f"the component {component['name']!r} runs on {component['substrate']}, which the class "
                 f"{component['architecture']} does not place itself on")
        placed[component["name"]] = (component, declared)

    nested = []
    for name, (component, declared) in placed.items():
        host_name = component.get("inside")
        if host_name is None:
            continue
        if host_name == name:
            fail("architecture", f"the component {name!r} is nested inside itself")
        host, host_class = placed[host_name]
        if host["architecture"] not in declared["hosts"]:
            fail("architecture",
                 f"the component {name!r} is placed inside {host_name!r}, but the class "
                 f"{component['architecture']} declares no admission for {host_class['label']}: it may "
                 f"sit inside " + (", ".join(declared["hosts"]) if declared["hosts"] else "nothing"))
        if component["substrate"] not in HOSTABLE[host["substrate"]]:
            fail("architecture",
                 f"the component {name!r} runs on {component['substrate']}, which cannot be hosted by "
                 f"{host_name!r} running on {host['substrate']}")
        nested.append((name, host_name))
    _refuse_cycles(nested)

    stages = {"format": "CHECKED", "substrate": "CHECKED", "nesting": "CHECKED"}
    timing = state = "NOT_SUPPLIED"
    if contracts:
        timing, state = "CHECKED", "CHECKED"
        for name, (component, declared) in placed.items():
            pin = component.get("contract")
            if not pin:
                continue
            contract = contracts.get(pin)
            if contract is None:
                fail("architecture", f"the component {name!r} pins a contract this review was not given")
            ceiling = _rank(declared["ceiling"])
            for member, member_timing, member_state in _obligations(contract, contracts):
                if member_timing and _rank(member_timing) < ceiling:
                    if not component.get("reservation"):
                        fail("architecture",
                             f"the member {member!r} of {name!r} carries a {member_timing} obligation, "
                             f"which is stricter than the {declared['ceiling']} ceiling the class "
                             f"{component['architecture']} declares; state a reservation or place it "
                             f"on a class that carries the obligation")
                if member_state == "stateful" and not class_persistence(component["architecture"]):
                    fail("architecture",
                         f"the member {member!r} of {name!r} declares state on "
                         f"{component['architecture']}, whose obligations sit outside the operator's "
                         f"own persistence")
    else:
        for name, (component, _) in placed.items():
            if component.get("contract"):
                fail("architecture",
                     f"the component {name!r} pins a contract that this review was not given to read")

    # Reaching off-board is how a connected vehicle works, so it is reported rather than refused. What
    # is refused is a deployment that also claims disconnection, because the same vehicle cannot both
    # keep its obligations on board and depend on something outside it.
    boundary = "CHECKED"
    crossing = []
    for name, (component, declared) in placed.items():
        if declared["boundary"] != "external":
            continue
        crossing.append({"component": name, "class": declared["label"],
                         "reaches_through": [host_name for host_name, _ in _ancestors(name, placed, nested)]})
    disconnected = sorted(name for name, (component, _) in placed.items()
                          if component["architecture"] == "disconnected_vehicle")
    if disconnected:
        outside = sorted(name for name, (_, declared) in placed.items() if declared["boundary"] == "external")
        if outside:
            fail("architecture",
                 f"{', '.join(repr(n) for n in disconnected)} is declared as a disconnected vehicle while "
                 f"{', '.join(outside)} sits on an externally owned class, so the deployment claims both "
                 f"that the obligations are met without any external dependency and that they are not")

    return {
        "format": REVIEW_FORMAT,
        "deployment_digest": digest(deployment),
        "stages": {"format": "CHECKED", "substrate": "CHECKED", "nesting": "CHECKED",
                   "timing": timing, "boundary": boundary, "state": state},
        "components": {name: {"architecture": component["architecture"],
                              "class_label": declared["label"],
                              "group": declared["group"],
                              "substrate": component["substrate"],
                              "ceiling": declared["ceiling"],
                              "boundary": declared["boundary"],
                              "inside": component.get("inside"),
                              "assumption": declared["assumption"]}
                       for name, (component, declared) in placed.items()},
        "external_reach": sorted(item["component"] for item in crossing),
        "external_paths": sorted(crossing, key=lambda item: item["component"]),
        # A review that passes has refused contradictions between declarations. It has not run a
        # vehicle, a scheduler or a cloud service, and nothing here admits an implementation.
        "deployment_conformance": NOT_ASSESSED_BY_REFERENCE_TOOL,
        "runtime_behaviour": NOT_ASSESSED_BY_REFERENCE_TOOL,
        "approval": "NOT_GRANTED",
    }


def _roots(placed: dict, nested: list[tuple[str, str]]) -> list[str]:
    inside = {child for child, _ in nested}
    return [name for name in placed if name not in inside]


def _ancestors(name: str, placed: dict, nested: list[tuple[str, str]]) -> list[tuple[str, dict]]:
    parent = dict(nested)
    found, cursor = [], name
    while cursor in parent:
        cursor = parent[cursor]
        found.append((cursor, placed[cursor][1]))
    return found


def _refuse_cycles(nested: list[tuple[str, str]]) -> None:
    parent = dict(nested)
    for start in parent:
        seen, cursor = set(), start
        while cursor in parent:
            if cursor in seen:
                fail("architecture", f"the nesting of components forms a cycle through {cursor!r}")
            seen.add(cursor)
            cursor = parent[cursor]


def placeable_classes() -> dict:
    """Every class built as a root component through the authoring helpers and reviewed.

    A coverage row is a claim that OAIF can describe a class. Reading the table back proves the claim
    in the only way available here: a component of each class is placed on each substrate the class
    presupposes, through the same ``empty_deployment`` and ``add_component`` calls an author makes, and
    the result is reviewed. A class whose own substrates cannot hold it is a table entry, not a
    describable architecture, and this refuses instead of counting it.
    """
    placements, classes = 0, set()
    for name in MISSION_CLASSES:
        for substrate in ARCHITECTURE_CLASSES[name]["substrate"]:
            document = empty_deployment(f"placeable-{name}")
            add_component(document, name="subject", architecture=name, substrate=substrate)
            outcome = review(document)
            described = outcome["components"]["subject"]
            if described["substrate"] != substrate or described["architecture"] != name:
                fail("architecture", f"the placement of {name} on {substrate} came back describing "
                                     f"{described['architecture']} on {described['substrate']}")
            placements += 1
            classes.add(name)
    if classes != set(MISSION_CLASSES):
        fail("architecture", f"only {len(classes)} of {len(MISSION_CLASSES)} classes could be placed")
    return {"classes": len(classes), "placements": placements}


def coverage() -> dict:
    """The per-class coverage register, re-read from the committed artifact each time.

    A row is refused if it claims a state its evidence basis cannot support, so the register cannot
    be inflated by editing a word: ``EXERCISED`` needs a device citation, and every row keeps the
    sentence saying what the claim does not reach.
    """
    document = load(data_path("governance", "architecture-coverage.json"))
    if document["format"] != COVERAGE_FORMAT:
        fail("architecture", "the coverage register carries an unknown format")
    rows = {row["architecture"]: row for row in document["classes"]}
    if set(rows) != set(MISSION_CLASSES):
        missing = sorted(set(MISSION_CLASSES) - set(rows))
        extra = sorted(set(rows) - set(MISSION_CLASSES))
        fail("architecture", f"the coverage register does not match the class table: missing {missing}, "
                             f"unknown {extra}")
    for architecture, row in rows.items():
        if row["state"] not in COVERAGE_STATES:
            fail("architecture", f"the row for {architecture} claims an unknown coverage state")
        if row["basis"] not in COVERAGE_BASES:
            fail("architecture", f"the row for {architecture} rests on an unknown evidence basis")
        if row["state"] == "EXERCISED" and not row.get("device_citation"):
            fail("architecture",
                 f"the row for {architecture} claims an exercised architecture with no device citation")
        if not row.get("claim_limit"):
            fail("architecture", f"the row for {architecture} states no limit on its own claim")
    return {"format": COVERAGE_SUMMARY_FORMAT,
            "classes": len(rows),
            "placeable": placeable_classes(),
            "by_state": {state: sum(1 for r in rows.values() if r["state"] == state)
                         for state in COVERAGE_STATES},
            "by_group": {group: sum(1 for k in rows if ARCHITECTURE_CLASSES[k]["group"] == group)
                         for group in sorted({v["group"] for v in ARCHITECTURE_CLASSES.values()})},
            "approval": "NOT_GRANTED"}


def empty_deployment(owner: str = "local-review") -> dict:
    """A valid, empty deployment document, so a caller can add components instead of hand-rolling one."""
    return {"format": DEPLOYMENT_FORMAT, "id": f"deployment-{owner}", "owner": owner, "components": []}


def add_component(deployment: dict, name: str, architecture: str, substrate: str,
                  inside: str | None = None, contract: str | None = None,
                  reservation: str | None = None) -> dict:
    """Append one placement, refusing an unknown class at the point of authoring."""
    known_class(architecture, f"the component {name!r}")
    if substrate not in SUBSTRATES:
        fail("architecture", f"{substrate!r} is not a declared substrate")
    if any(component["name"] == name for component in deployment["components"]):
        fail("architecture", f"the deployment already declares a component named {name!r}")
    component = {"name": name, "architecture": architecture, "substrate": substrate}
    if inside:
        component["inside"] = inside
    if contract:
        component["contract"] = contract
    if reservation:
        component["reservation"] = reservation
    deployment["components"].append(component)
    return deployment
