# Architecture and permanent design principles

**OAIF 3.0.0 candidate · design specification · not admitted**

## Purpose

OAIF specifies observable interfaces at boundaries of components, independent of how those components are built or deployed. Its automotive-first domain includes embedded ECUs, zonal controllers, gateways, vehicle computers, sensors, diagnostics, simulation and fleet systems; the same model can express interfaces for robotics, connected devices, AI services and heterogeneous computers. It is not a mandated vehicle runtime, network stack, operating system, scheduler, certification scheme or AI orchestration product.

> As easy to understand as a datasheet, as easy to edit as a configuration file, as precise as an engineering standard, and as portable as an open interface.

The owner endorsed this direction on 2026-12-18. It governs candidate design decisions but is not normative approval. The foundations are human-first, data-driven, contract-first, asynchronous-capable, state-aware, bounded where needed, trust-aware, hardware-neutral, language-neutral, protocol-neutral, offline-capable, affordable, extensible, and independently verifiable. AI is a participant, never a dependency. Reuse the core when possible, pin external data definitions and express new normative semantics through independently admitted mandatory extensions or a new format dialect. A new technology may require a separate binding without changing the model.

## Layers and ownership

| Layer | Responsibility | Not its responsibility |
|---|---|---|
| OAIF authoring | Interface card, reusable templates, YAML/JSON, catalog | Mandatory visual tool |
| OAIF semantic model | Identity, types, five interactions, semantics, requirements | Deployment topology |
| OAIF profiles | Compose additional obligations, explicit conflict detection | Independent IDLs |
| OAIF binding records | Map a contract to a particular representation/transport/API | Implicit equivalent semantics |
| OAIF composition | Offline graph of exact contract pins and provider/consumer roles | Live deployment, scheduling or runtime routing |
| OAIF conformance | Observable obligations, reproducible vectors, evidence scope | Certifying a complete product |
| ZARC or other implementation | Execute, schedule, communicate, enforce authority, resource management and fallback | Changing the contract |
| ZARC-Studio or other tools | Author, visualize, simulate, compare, generate and verify | Independent duplicate authority |

ZARC retains present product contract authority until a separately approved cutover and compatibility verification; this repository is independently consumable.

## Single source, multiple views

The source definition uses one contract identity, members and type graph. Each stakeholder may exchange its preferred view: requirements/acceptance table for customers, dependency and timing view for architects, complete integration package for suppliers, generated API for developers, executable test vectors for testers, evidence report for reviewers, typed capability description for AI agents. A visual form or spreadsheet is an editor/importer for the model, not an independent normative format. A generated view is bound to the source digest and version and cannot modify that source silently. Unknown or absent details are shown as such.

Progressive authoring: concept → functional → engineering → integration → assurance → qualification. A concept may be saved by a tool before required fields are filled, but only a structurally and semantically valid contract enters the candidate validator. A valid document is not a qualified implementation. Default behavior is minimal and explicit; profiles declare their required facets. Profiles may overlap; obligations accumulate and never weaken each other.

## Interaction model

Five kinds are sufficient for the common cases: property (read/write state), operation (request/result, sync or async), action (long-running request with acceptance, progress, result, cancellation semantics), event (occurrence), stream (ordered or explicitly unordered series). State and time are orthogonal; one contract can expose multiple kinds. Transport, serialization, locality, topology and deployment are orthogonal to interaction.

## Control and data planes

Control plane: versioned contracts, capabilities, identity, policy, health, lifecycle, admission, configuration and audit. Data plane: typed values and payloads, bounded queues, stream delivery, efficient buffers and transfer. They may share a transport but must not be conflated. In particular YAML/JSON specifications do not require JSON payloads; a native ABI, compact encoding, shared buffer or accelerator-specific data representation can implement an authorized, validated mapping. Resource ownership and synchronization are part of the relevant contract, not inferred from a pointer.

## Runtime adaptability

Three deployment modes: static, startup discovery, controlled dynamic discovery. A provider advertises supported exact versions, bindings, capabilities, resource limits and evidence; a consumer declares compatible requirements. Discovery alone grants no permission, compatible shape alone grants no equivalence, and a declaration alone proves no performance. A runtime may select an alternative only after policy, semantic compatibility, timing/resource and applicable qualification checks. Changes are restricted to permitted choices within approved operational limits. The adaptation facet always carries mode, permitted changes, fallback and an evidence reference; a contract whose permitted changes can reach a safety, real-time or physically effectful member must additionally specify state transfer, interruption, isolation and revalidation, and a static facet specifies none of them. Critical paths must not depend on AI, remote discovery or unrestricted live reconfiguration to remain safe; the model carries no independent-path object, so this is bounded rather than proved: an AI facet requires a named fallback and intended use, is refused on a hard real-time contract and without a safety facet on any critical contract, unrestricted agent approval is refused on a critical contract, and dynamic discovery is refused on a critical contract or without a trust facet. A partitioned node with intermittent or offline connectivity declares local fallback or store-and-forward with a delivery facet, never rejection. No runtime is required to implement every profile.


## Architecture description

A contract says what a member means. It does not say what the member runs on, and a system of
contracts has no meaning at all until someone states which computers carry it. OAIF therefore
describes a deployment as a set of components, each placed on one substrate, inside one architecture
class, optionally nested inside another component, with `schemas/architecture-deployment.schema.json`
holding the shape and `oaif/architecture.py` holding the classes.

Twenty-nine architecture classes are describable: distributed ECUs, domain controllers, zonal
controllers, central vehicle computers, automotive HPC, mixed-criticality systems, bare-metal systems,
RTOS systems, POSIX systems, microkernel systems, containers, virtual machines, hypervisors,
hardware/software co-design, connected vehicles, cloud-connected vehicles, disconnected vehicles,
legacy and modern networks, software-defined commercial vehicles, agricultural vehicles, off-highway
vehicles, electric vehicles, hybrid vehicles, autonomous systems, robotics, humanoid systems, edge
computing, IoT and digital twins. Each class states the substrates it presupposes, the strictest timing
obligation it carries without a stated reservation, whose ownership boundary its obligations sit
behind, which classes it may be placed inside, and the assumption a reader is entitled to draw from
placing something there. An electric or hybrid charge session is modelled through a supporting
charging-interface class rather than by pretending the off-board side is part of the vehicle.

Nothing in that list is a supported platform. A class is admitted as *describable*, which is why
`governance/architecture-coverage.json` records each one as modelled by the reference tool with a
sentence naming the limit of the claim, and why no row is recorded as exercised: no device has been
cited. A description that could not be wrong could not be checked either, so the classes exist to be
contradicted by a deployment.

### Reviewing a deployment

`python -m oaif architecture-review DEPLOYMENT [CONTRACT...]` reads the deployment against the class
table and refuses the incoherence a heterogeneous diagram hides: a component placed on a substrate its
class does not presuppose, a placement the guest class declares no admission for, a component nested
inside one whose substrate cannot host it, a nesting cycle, two components sharing a name, an
externally-owned component holding state the operator cannot read back, a disconnected vehicle that
still depends off-board, and a contract pin the review was not given the contract for. Supplied
contracts are read rather than trusted: a member obligation stricter than the ceiling of the class a
component sits in is refused unless the deployment states a reservation that carries it, and a facet
reference that resolves to nothing is a refusal instead of an absence of obligation.

Every substrate is real at the same time, which is the point of the description: a hard real-time ECU
and a bare-metal camera node can sit on partitions of one zone controller while a container runs on
the HPC beside them and a twin model runs on the operator's edge. The order is directed and acyclic,
so a deployment always has a top, and it is checked as a graph rather than pairwise, because a
three-class loop passes every pairwise test and still leaves a nesting depth without a bottom.

A review that passes has refused contradictions between declarations. It has not run a vehicle, a
scheduler, a hypervisor or a cloud service. Its result carries deployment conformance and runtime
behaviour as unassessed and approval as not granted, and the interfaces it counted as exercised stay
zero, because an architecture description is an assumption record and never an authorization:
`specification/assurance.md` keeps the evidence levels apart and `specification/interoperability.md`
keeps matching an engineering disposition.

## Non-goals

No claim of universal performance, automatically generated safety cases, universal lossless translation, ISO certification, production release, transport-specific behavior without a binding or unrestricted physical actions by AI. Proprietary definitions are never assumed reusable. Historical API migration and backwards compatibility with the earlier OAIF tree are not in scope.

## Portfolio scope and scalability

The same model serves a bare-metal static scalar property, a real-time stream, a long-running simulation, a stateful service, a high-volume perception tensor, a cloud event and an offline IoT device. Specialized numeric ranges, time units, coordinate frames, shape bounds, security policies, failure responses and resource budgets are explicit. A device may implement only a small admitted contract subset; parsing or reflection on that device is not mandatory. Build-time generation and offline static integration are first-class. High-performance targets can use separately qualified buffers, QoS, execution and acceleration mechanisms.
