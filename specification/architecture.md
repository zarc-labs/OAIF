# Architecture and permanent design principles

**OAIF 4.0.0 candidate · design principles, layers and reference-tool architecture description · not admitted**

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

This repository is the authoritative owner of the contract descriptions in its collection: the identities, members, type graphs, obligations and profiles a consumer implements against are decided here, and a consumer restates them by reference rather than by copy. ZARC and ZARC-Studio own execution, scheduling, transport and their own internal engineering records, and ZARC retains present-in-force authority over the contracts it has already pinned until it declares a cutover and passes compatibility verification against a later revision. Ownership of a description is not authority over a deployment: an implementation may reject a contract this repository publishes, and that rejection is a product decision rather than a conformance failure. This repository is independently consumable.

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

## Reference-tool module inventory

This section describes the implementation, which the sections above do not. It is **measured, not drawn**: the graph was derived by parsing every committed `oaif/*.py` with CPython's `ast` module and resolving `import` and `from ... import` statements to modules of this package. Statements at module scope give the dependency direction; statements nested inside a `def`, `async def` or `class` body are recorded separately, because they do not make the package cyclic at import time.

Measured on the merged tree at `e350fc8` on 2026-12-20 with the gate's own reader, a census of that revision kept as measured, with the 2026-12-23 re-measurement following it: 53 `.py` files, being 52 named modules plus `oaif/__init__.py`; 176 distinct module-scope intra-package edges; 6 nested ones; 180 distinct any-depth edges, the last figure being a set of module-to-dependee pairs rather than a sum, because two nested pairs (`__main__` on `contract`, `native_accelerator` on `wire`) are also module-scope edges. Re-measured 2026-12-23 with the same reader, after owner decision G-3 moved the lane out of the package: 32 `.py` files, being 31 named modules plus `oaif/__init__.py`; 84 distinct module-scope intra-package edges; 4 nested ones; 87 distinct any-depth edges, one nested pair (`__main__` on `contract`) also being a module-scope edge -- the second overlapping pair at the revision above, `native_accelerator` on `wire`, left with the module it was written in. The lane's intra-lane edges were most of the difference: they still exist, but they are not edges of the shipped package, and this inventory describes the package. `tests/test_architecture_inventory.py` re-derives all of this from the committed tree and refuses a table that disagrees with the measurement in either direction: a dependee the code no longer imports fails, and an import the table does not list fails. These four counts are prose, not read by any test, so they are re-measured with the gate's own reader whenever the package changes shape:

```
python -c "import sys; sys.path[:0]=['.','tests']; import test_architecture_inventory as t;\
top,nested=t.measured_graph(); pairs={(m,d) for m,vs in top.items() for d in vs};\
print(len(pairs),len(nested),len(pairs|{(m,d) for m,d,_ in nested}))"
```

The table and the nested-site list below are gated.

**Stated limitation.** The reader is static. It cannot see an edge created at run time: `_matter_import` at `tools/native.py:323` resolves pinned third-party codecs through `importlib.import_module` at `tools/native.py:326`, and an edge reached through attribute lookup on a module object is likewise invisible. Edges into third-party packages are out of scope entirely. The counts above are of statements resolved to a module of this package, not of import statements, and `from . import x` counts once per submodule name rather than once per statement.

### Layers

| Layer | Name | Responsibility |
|---|---|---|
| L1 | Core semantics (`foundation`) | Contract identity, types and interaction kinds, the closed outcome categories, bounded review values |
| L2 | Representation and catalogue (`vocabulary-and-pins`) | Wire bindings, the review-value envelope, native model projections, the binding catalogue, the profile vocabulary, native pins, DDS type declarations |
| L3 | Review and derivation (`catalog-and-composition-shapes`) | Artifact intake, the freeze baseline, the digest index, interop records, qualification intake, composition review, the published status record |
| L4 | Model and value (`model-and-value`) | The freeze record, the composition review shape, the static SDK surface and the review-value domain; the command line is not here — `__main__` is assigned L9 |

The layer assignment is a design decision recorded here; the edges are a measurement. The rule the assignment imposes is: **a module MAY import only from a module in its own layer or a lower-numbered one.** An edge that points upward is a design decision, not a refactor. It requires this layer table, the inventory and the acyclicity check to be changed together, and the gate refuses an inventory that contradicts the code without regard to whether the new edge looks reasonable.

### Module inventory

Every module of the package appears exactly once, with its layer and its permitted dependees. The permitted set is the measured set: it describes the edges the code has today, it is not an aspiration, and widening it is a change to be argued for.

| Module | Layer | Permitted dependees |
|---|---|---|
| `__init__` | L1 | — |
| `__main__` | L9 | `architecture`, `artifacts`, `baseline`, `catalog`, `composition`, `contract`, `digest_index`, `interop`, `models`, `payload`, `qualification`, `register`, `value`, `wire` |
| `architecture` | L5 | `catalog`, `composition`, `contract` |
| `artifacts` | L7 | `contract`, `payload` |
| `baseline` | L4 | `catalog`, `contract` |
| `catalog` | L3 | `contract`, `profile_registry` |
| `composition` | L4 | `composition_dimensions`, `composition_flows`, `composition_scopes`, `contract`, `outcome` |
| `composition_dimensions` | L3 | `composition_scopes`, `contract` |
| `composition_flows` | L3 | `composition_scopes`, `contract` |
| `composition_scopes` | L2 | `contract` |
| `contract` | L1 | — |
| `dds_types` | L7 | `models` |
| `digest_index` | L5 | `baseline`, `contract` |
| `extensions` | L5 | `baseline`, `contract` |
| `interop` | L8 | `contract`, `payload`, `qualification` |
| `models` | L6 | `contract`, `profile_registry`, `semantics`, `wire` |
| `outcome` | L2 | `contract` |
| `payload` | L6 | `contract`, `value`, `wire` |
| `profile_registry` | L2 | `contract` |
| `qualification` | L7 | `catalog`, `contract`, `payload` |
| `register` | L7 | `baseline`, `contract`, `models`, `semantics` |
| `sdk` | L2 | `contract` |
| `sdk_emitters` | L3 | `sdk` |
| `sdk_static` | L4 | `sdk_emitters` |
| `semantics` | L3 | `contract`, `outcome` |
| `status` | L6 | `baseline`, `catalog`, `contract`, `status_io`, `status_render` |
| `status_io` | L5 | `baseline`, `contract` |
| `status_render` | L2 | `contract` |
| `tck` | L8 | `contract`, `models`, `payload`, `register`, `value` |
| `value` | L4 | `contract`, `semantics` |
| `vocabulary` | L9 | `catalog`, `contract`, `models`, `wire` |
| `wire` | L5 | `contract`, `profile_registry`, `value` |

`contract` is the fan-in maximum, imported by 27 of the 31 named modules. Only the four sites named below reach a module from inside a function body. Measured 2026-12-23 with the gate's own reader after owner decision G-3 quarantined the native lane into tools/: the departed modules had imported contract between them, which is the whole of the fall from the 47 of 52 recorded above at e350fc8.

### Nested import sites

Four intra-package imports sit inside a function body. Each is a deliberate break, and each is named here so the break cannot be widened silently. Three of them (rows 1 to 3) are the only thing keeping a pair of modules out of a module-scope import cycle; one (row 4) is locality, where the module already depends on its target at module scope and the nested statement pulls a second name only where it is used. The sites and their count were read from `measured_graph()` in `tests/test_architecture_inventory.py`, which returns one entry per nested statement that resolves to a module of this package. The table
carried six rows until 2026-12-23; the two that left are recorded below rather than deleted with the
rows, because each states a coupling a reader still has to honour.

| Source | Target | Site | Why it is nested |
|---|---|---|---|
| `contract` | `outcome` | `oaif/contract.py:1005` | `outcome` imports `contract.fail` at module scope (`oaif/outcome.py:6`), so a module-level import of `outcome` would close a two-module cycle. Nesting the import keeps the module-scope graph acyclic: `contract` and `outcome` form one strongly connected component only when nested edges are counted. The site moved up from `oaif/contract.py:867` when the memoized resolver precondition was added above it; the statement itself is unchanged. |
| `sdk` | `sdk_emitters` | `oaif/sdk.py:919` | `sdk_emitters` imports `sdk` at module scope (`oaif/sdk_emitters.py:33`), so the reverse module-level import would close a cycle and would point upward through the declared layers (`sdk` L2 into `sdk_emitters` L3). The tree builder pulls the emitters only when a language tree is actually built. |
| `sdk_emitters` | `sdk_static` | `oaif/sdk_emitters.py:437` | `sdk_static` imports `sdk_emitters` at module scope (`oaif/sdk_static.py:14`), so a module-level import back would close a cycle and point upward (`sdk_emitters` L3 into `sdk_static` L4). Only the statically typed dialects need the roundtrip table, and the script dialects above that branch never reach it. The site moved down from `oaif/sdk_emitters.py:436` when the version-authority import was added above it; the statement itself is unchanged. |
| `__main__` | `contract` | `oaif/__main__.py:161` | The unpack path reads a size bound only when a payload command is selected. Also locality: `__main__` imports `contract` at module scope (`oaif/__main__.py:7`) for the other commands, and this statement adds the `MAX_BYTES` name inside the branch that enforces it. The site moved down from oaif/__main__.py:158 when owner decision G-3 took the deferred native-lane import out of the module header; it moved down one further line at `fcfb390`, which added a module-scope import to the header for a return annotation, and the module-scope citation above moved with it. Both anchors were re-aimed on 2026-12-24 against the statements they name rather than against the arithmetic; the statements themselves are unchanged. |

**Two nested sites left the table with the lane, 2026-12-23 (owner decision G-3).** Both are still in
the tree and both are still deliberate; neither is a nested import *of the shipped package* any more,
which is what this table is defined to enumerate. They are recorded here so the reasons do not vanish
with the rows, and the citations are held load-bearing by `LOAD_BEARING` in
`tests/test_architecture_inventory.py`.

The first is the vendor-SDK quarantine proper: the DDS slice's `from oaif.dds_types import` sits at
`tools/native.py:268`, inside the slice rather than at module scope, because `dds_types` imports
`cyclonedds` at module scope and a module-level import would make a vendor SDK mandatory on the
authoring path. `tests/test_release_gates.py::test_no_mandatory_runtime_dependencies` guards that
exact site by name (tests/test_release_gates.py:390), and the form it pins moved with the module: it
now requires the four-space-indented `from oaif.dds_types import` and forbids the unindented one.

The second is locality rather than cycle-breaking: the ONNX identity graph builds its varint framing
locally, so the helper is pulled in only by the builder that needs it, at `tools/native_accelerator.py:90`.
That module already imports `wire` at module scope (`tools/native_accelerator.py:15`) for the envelope
checker, and `wire` sits a layer below. The site had itself moved here from the facade when the
accelerator slice was split out; the statement is unchanged in both moves.

The two rows left the table without disturbing anything below them: every edit in this section is line-neutral by construction, so citations elsewhere in the repository to the sections that follow keep resolving at the numbers they were written with.

## Resource and liveness non-claims

**Bounded execution: no claim is made.** The reference tool declares no bounded-execution property. No memory ceiling, CPU budget, scheduler setting, cgroup limit or `ulimit` is declared for the process or for any job in this repository; the only bound in the committed CI definition is a wall-clock job timeout (`timeout-minutes: 10` at `.github/workflows/verify.yml:32`, and one per job in `.github/workflows/publish.yml` at `.github/workflows/publish.yml:70` and `.github/workflows/publish.yml:388`, re-aimed on 2026-12-24 because the admission boundary below `:62` and `:267` added lines to that workflow, re-aimed again on 2026-12-25 because the publication gate's four-line note above the deploy job moved it four further, and re-aimed a third time on 2026-12-26 because the release-decision evidence added thirty-nine more lines above the same step; that second citation reads `timeout-minutes: 75` from that commit onward, which is still a wall-clock bound on the job and still declares no bound on any resource). The `threading`, `concurrent.futures`, `asyncio` and wall-clock waiting sites that do exist are all inside function bodies of the native verification slices, quarantined into tools/ by owner decision G-3 on 2026-12-23 — `threading` in `tools/native_bus.py` and `tools/native_diagnostics.py`, `concurrent.futures` in `tools/native_ceremony.py`, `asyncio` in `tools/native_middleware.py`, `tools/native_rpc.py` and `tools/native_transport.py`, and the deadline loops in `tools/native.py` and those same slices — where they bound the native verification campaign's own test run. They are scaffolding for a measurement, not a runtime resource model, and they support no claim about execution in a target system. The C peer programs under tests/peers/ use no locks, atomics or threads and therefore cannot race; that is a property of the peer code, not of OAIF. No resource consumption is estimated anywhere in this repository, and no reader may infer one.

**Liveness: delegated, not provided.** Liveness is not a primitive of this model. No watchdog, heartbeat or monotonic-clock primitive exists anywhere in the reference package or in any committed schema. The `monotonic` value at `schemas/interface.schema.json:757` is an ordering kind for a value series, not a clock, and the wall-clock reads in `tools/native.py` and the native slices bound a test run only. Liveness, health supervision, watchdog policy, degraded state and recovery reporting live in the implementing system and in that system's own assurance case, outside this repository. The need is recorded as a P0 discovery row at `research/global-sdv-coverage-2026-12-18/coverage-obligations.csv:47` (GSDV-46), whose `related_candidate_requirements` column reads `UNMAPPED`. Its `proposed_disposition` value is a proposal authored during the 2026-12-18 discovery pass, **not an owner decision**. No owner disposition exists for that row and this document does not create one: assigning it is an owner act requiring a named authority, and none has been recorded. A reader must not infer liveness support from OAIF.

## Viewpoints and correspondences

This file is an architecture description in the sense of ISO/IEC/IEEE 42010:2022, *Software, systems and enterprise: Architecture description* (2nd edition), listed in the [research and standards register](references.md). The edition is named from the ISO/IEC JTC 1 catalogue listing. The standard's licensed text is not in this repository and was not read while writing this section, so what follows aligns published artifacts to the standard's element names. It is not a conformance claim, and no body has assessed it as one.

**Stakeholders.** Interface authors; contract consumers and integrators; supplier and binding-catalogue readers; verification and test engineers; assurance reviewers; implementers of a runtime, whom this repository explicitly does not serve.

**Concerns.** Which interfaces exist and where their boundaries are; what a contract obliges; how a contract is represented on a given transport; what has been composed with what; what evidence exists and what it does not prove; what may be claimed about conformance.

**Viewpoints and views.** One derived record is rendered once per audience. Each row names the viewpoint it realises and the concern that viewpoint answers.

| View | Published artifact | Viewpoint: the concern it answers | Generated by |
|---|---|---|---|
| Obligation register | `views/register.html` | Which obligations are stated, and by which clause: the completeness concern | `oaif/status_render.py::register_view` |
| Gate distribution | `views/managers.html` | What decision state the gates are in, as a measured distribution no committed file states | `oaif/status_render.py::managers_view` |
| Obligation-to-clause join | `views/architects.html` | How each obligation corresponds to the normative clause that states it | `oaif/status_render.py::architects_view` |
| Derivation corpus | `views/engineers.html` | How an implementation is scored against the corpus, offline | `oaif/status_render.py::engineers_view` |
| Binding catalog as delivered | `views/suppliers.html` | What the binding catalogue contains, unfiltered, each entry carrying its own state | `oaif/status_render.py::suppliers_view` |
| Suggestion lane | `views/suggest.html` | How a reader may propose a change without editing the source | `oaif/status_render.py::suggest_view` |

`oaif/status_render.py:36` declares the six role views and `oaif/status_render.py:39` declares their navigation (re-aimed 2026-12-24, when the record-shape comment above them grew a line). `index.html` is the surface page that reaches all of them and is not itself a role view.

### Correspondences

* **One source, six readings.** Every view is rendered from the same derived state produced by `oaif/status.py`. No view holds a fact the committed files do not, and a fact is published once.
* **No view is an authority.** Each view cites the committed file it renders and is bound to the source digest and version, so it cannot modify that source silently. A view that disagrees with its source is a defect in the view.
* **A new audience is a new path, not a new format.** Adding a viewpoint means adding a path to the surface manifest (`oaif/status_render.py:34`), not adding a tracked source or a normative document.
* **Correspondence to the layer view.** The layers above are the same decomposition the module inventory measures: moving from what this package is made of to what a given audience needs to see crosses no unstated boundary.
* **What is not modelled.** No decision register exists. The design decisions this file records were taken before the trace and gate machinery, and reconstructing a decision log for them would be invention, so the absence is stated rather than filled.

## Layer table completion, 2026-12-23 (review finding RC-035)

The table above defined L1-L4 while the module inventory assigns its `53` rows across nine layers -
measured census at this revision: L1 3, L2 6, L3 5, L4 4, L5 5, L6 4, L7 21, L8 3, L9 2 - so `35`
rows sat at layers no table row defined and no prose described them. The names and rosters below are
not new design intent: they are the nine tuples and the nine identifiers the layer gate already
declares at `tests/test_layer_contract.py:28` and `tests/test_layer_contract.py:53`, transcribed. What
changed is that this document now states what that gate already enforces.

| Layer | Identifier (`LAYER_NAMES`) | Modules assigned, measured from the inventory |
|---|---|---|
| L5 | architecture-and-wire | `architecture`, `digest_index`, `extensions`, `status_io`, `wire` |
| L6 | models-and-ceremony | `models`, `native_ceremony`, `payload`, `status` |
| L7 | native-protocols-and-aggregates | `artifacts`, `dds_types`, the 17 `native_*` protocol sub-modules, `qualification`, `register` |
| L8 | interop-and-tck | `interop`, `native`, `tck` |
| L9 | cli-and-vocabulary | `__main__`, `vocabulary` |

**The numbering offset, stated once.** The gate's comments at `tests/test_layer_contract.py:28` are
0-based (L0-L8); this document is 1-based (L1-L9). L0 there is L1 here, and L8 there is L9 here. The
rosters are identical in order - that identity is what the gate recomputes from the module-scope
graph, so the transcription is checkable rather than plausible.

**The L4 caption was wrong, not merely incomplete.** The row read "Entry point | The command line".
The inventory's L4 rows are `baseline`, `composition`, `sdk_static` and `value`; the module that *is*
the command line, `__main__`, is assigned L9. The caption was corrected in place rather than the
layers renumbered, because the assignment is the measurement and the caption was the outlier. Each of
the four original rows now also carries its `LAYER_NAMES` identifier inline, so the document and the
gate use one vocabulary rather than two.

**What this section does not do.** It adds no edge, changes no module's assignment, admits no
qualification and records no reviewer, approver or sign-off. The rule above the inventory is
unchanged - a module may import only from its own layer or a lower-numbered one - and an upward edge
remains a design decision that requires the table, the inventory and the acyclicity check to move
together.

**The check added with this section.** `test_layer_table_defines_every_layer_the_inventory_uses` in
`tests/test_architecture_inventory.py` reads every layer-definition row in this file, wherever it
sits, and refuses four things: an inventory that assigns a module to a layer no row defines, a row
for a layer no module uses, numbering that is not contiguous from L1, and a row count that no longer
matches the nine identifiers in `tests/test_layer_contract.py:53`. Its falsification witness is an
inventory row renumbered to an undefined layer. Before it the gap was reproducible only by reading
the document; the method is a new gate, so the suite census moves by one.
