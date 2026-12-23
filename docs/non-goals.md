# Non-goals and scope boundary

What OAIF is not, and who is responsible for the thing it is not.

`governance/contract-only-scope.md:3` states the position in one sentence, and this page expands it
rather than softening it:

> OAIF is an interface and contract specification, not an implementation platform. Its normative content
> must be hardware-, operating-system-, middleware-, language- and vendor-neutral. A contract may describe
> a hardware-facing boundary or map an abstract value to a named technology without requiring that device
> or technology to author, validate, or exchange the declaration.

A contract may *describe* a thing. That is the whole of what it does.

## What OAIF does not do

Each row below is a category OAIF declines to be, with the artifact that records the refusal.

| OAIF is not | Recorded at |
| --- | --- |
| an operating system, or a claim about one | `specification/architecture.md:100`; `governance/contract-only-scope.md:3` |
| a runtime | `README.md:33`; the tool's own output, `card` printing "Review only. Runtime qualification not assessed." |
| middleware | `README.md:33`; `specification/interoperability.md` treats binding as a review artifact, not a transport |
| a vehicle application | `governance/contract-only-scope.md:10` assigns execution and measurement to external implementation |
| a device driver or a hardware-control implementation | `governance/contract-only-scope.md:16` — "Hardware, drivers and execution engines: No implementation dependency" |
| a HAL realization | `governance/contract-only-scope.md:11` splits "declarative mapping and portable example vectors" from "native integration and platform-specific transport" |
| a simulation engine or a digital-twin platform | `governance/contract-only-scope.md:13` assigns simulation and physical behaviour to "ZARC-Studio or another external laboratory"; `collection-4.0.0/dialect4/README.md:47` — "OAIF defines interfaces and contracts; it does not implement a simulator, vehicle runtime, or device control." |
| a cloud service | `governance/contract-only-scope.md:14`; a contract may describe a cloud event without hosting one |
| a discovery protocol or an auto-deploying tool | `README.md:16`: the tool "deliberately does not advertise discovery" because the candidate "defines binding review records, not a discovery wire protocol or automatic runtime deployment tool" |
| a permission, an authorization or an access grant | `specification/core.md:77` — "Allowed access does not imply authorization"; `specification/core.md:85` — "A valid contract has no automatic right to access a system" |
| a safety case, a certification or a compliance determination | `specification/architecture.md:100`; `governance/verification.md:3-5` |

`specification/architecture.md:100` is the specification's own non-goals sentence and lists what may not be
inferred from anything in this repository: no claim of universal performance, no automatically generated
safety cases, no universal lossless translation, no ISO certification, no production release, no
transport-specific behaviour without a binding, and no unrestricted physical actions by AI. It adds that
"Proprietary definitions are never assumed reusable."

## Portfolio split

The work OAIF declines is owned elsewhere. This is a scope statement, not an ownership register —
`governance/contract-only-scope.md:7-14` is where the per-area responsibility is recorded, and the
cross-repository ownership register is a separate artifact.

- **ZARC owns runtime realization.** Where a contract describes an interaction that must actually execute,
  the execution, the measurement and the platform-specific transport belong to ZARC or another provider.
  A passing OAIF validation is not a statement that any of that works.
- **ZARC Studio owns engineering, visualization, testing and simulation realization.** Authoring surfaces,
  scenario execution, model-in-the-loop and hardware-in-the-loop behaviour are its responsibility. The
  ordinary engineering document schemas OAIF maps identifier syntax against live in the ZARC and
  ZARC-Studio repositories, outside this one — `governance/contract-only-scope.md:39` says so explicitly
  about `collection-4.0.0/generate_engineering.py`, which "is **not** part of the portable lane".
- **OAIF owns the declaration.** Interface identity, types, units, semantics and constraints are specified
  and validated here (`governance/contract-only-scope.md:9`); nothing below that line is implemented here.

`README.md`'s ecosystem diagram shows the same shape: authoring tooling above, the semantic contract in the
middle, and ZARC, independent implementations, and simulators/cloud/tools as three separate consumers below.
Existing product contract authority is not transferred by the candidate.

## Two things that exist in the tree and are easy to mistake for the boundary being crossed

**tools/native*.py and tests/peers/ are quarantined, not repudiated.** `governance/contract-only-scope.md:28`
places "Inherited technology-specific verification implementation" — 22 modules and 7,248 lines of
tools/native*.py (21 modules and 7,100 lines of them at the oaif/ path this sentence carried until owner
decision G-3 moved the lane on 2026-12-23), 655 lines across seven peers, plus the native integration suites and
`requirements-verification.txt` — "outside the contract-only lane, retained pending separate relocation and
dependency review." They are verification scaffolding for mapping records, not an OAIF runtime, and no
contract depends on them. Their presence was a boundary awaiting an owner decision until 2026-12-23, when
owner decision G-3 accepted the quarantine and moved the lane into tools/; what is open now is the
dependency review that quoted row names and an out-of-tree runner for the archived lane, not the
destination. Neither fact makes tools/ hardware-independent, and after the move the claim inverts: the
destination is precisely the root that carries the vendor SDK header records, the ctypes, socket and
subprocess import sites and the loopback transports. The neutrality this framework claims belongs to the
contract and never to a directory, which is why this document states the destination as quarantined
rather than neutral. `governance/contract-only-scope.md:41` refuses to let it read as completion: "The strict whole-repository
boundary is **not yet satisfied** … Do not equate portable contract success with whole-repository
purification." See `docs/known-limitations.md` §12.

No hardware realization exists in any of it. Every CAN probe in the native slices connects with
`interface="virtual"` (`tools/native_bus.py:33,38,143,174`, `tools/native_diagnostics.py:79`), `oaif/wire.py`
builds bytes without opening a socket, and `tests/peers/automotive_abi.c:16` asserts a structure layout from
`<linux/can.h>` without touching a bus. That last file is the one genuine neutrality conflict in the tree: a
peer that includes an OS- and hardware-specific header. The other six peers are portability or
cross-language probes.

**`sdk/` is a representation example, not a shipped library obligation.**
`governance/contract-only-scope.md:27` classifies it as "Representation examples and language-specific
evidence, not required for contract authoring". All thirteen trees are generated from one illustrative
contract and none of their manifests claims a build
(`docs/known-limitations.md` §5).

## What is out of scope for the candidate on purpose

- **Historical support.** `governance/design-freeze.md:3` records "No legacy support is required", and
  `specification/architecture.md:100` puts "Historical API migration and backwards compatibility with the
  earlier OAIF tree" out of scope. Past tags and Git history are preserved; no migration shim is provided.
- **Vendor-neutral names for proprietary surfaces.** `specification/architecture.md:100` refuses to assume
  proprietary definitions are reusable, and `bindings/README.md` records "No proprietary mappings are
  asserted." Where a catalog entry needs a rights-cleared source, the catalog says so in its own
  `qualification` text rather than substituting a guess.
- **Unbounded guarantees.** `specification/core.md:81` fixes facets at contract scope and states that a
  member may not be narrowed or widened individually — "This is a deliberate limit rather than an omission."
  Members needing different guarantees are expressed by declaring more contracts.
- **Runtime resource models.** `specification/architecture.md:210,212` makes two explicit non-claims:
  "**Bounded execution: no claim is made**" — no memory ceiling, CPU budget, scheduler setting, cgroup limit
  or `ulimit` is declared anywhere — and "**Liveness: delegated, not provided**" — no watchdog, heartbeat or
  monotonic-clock primitive exists in the reference package or in any committed schema. The `monotonic`
  token at `schemas/interface.schema.json:757` is an ordering kind for a value series, not a clock. Those
  concerns "live in the implementing system and in that system's own assurance case, outside this
  repository", and the record notes that "no reader may infer" resource consumption from anything here.
- **Safety, trust and privacy adjudication.** They are specified as declared obligations with evidence
  vocabulary attached (`specification/assurance.md`); the assessment of any of them is external, and
  `governance/release-gates.json` holds `security_and_trust_qualification` at `NOT_RUN`.
- **Extension as escape hatch.** `specification/core.md:85` states that informational extensions "cannot
  weaken obligations or become a source of policy truth", and an unknown required extension blocks
  admission.

## Reading this page against the rest

A scope boundary is not a limitation, and a limitation is not a scope boundary. `docs/known-limitations.md`
records what this repository has tried and cannot yet show — unqualified bindings, self-attested gates,
expiring evidence. This page records what it has decided not to try. Confusing the two either hides a real
gap behind a policy statement, or implies a decision to build something the specification declines.
