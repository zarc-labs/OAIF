# Reading the examples

`examples/` is a fixture directory with five different kinds of thing in it, and the kinds differ in how much
weight a reader may put on each. Treating them as one category — "the examples" — is how a non-normative
artifact ends up carrying a normative claim. This page gives the distinction, then walks the directory.

Nothing in `examples/` is approved, admitted, qualified or certified.
`examples/README.md` states the standing condition for the whole tree: "All examples are fictitious,
review-only. No real vehicle identifiers, proprietary interfaces, actual model artifacts, executable controls
or claims of qualified hardware."

## The five-way distinction

| Class | What it is | What it may be read as | Where it lives |
| --- | --- | --- | --- |
| **Normative contract** | One of the 25 declarations in the interface collection | The candidate's own statement of what a contract may say | `collection-4.0.0/contracts/*.json` |
| **Technology mapping specification** | A declarative record of how a target represents a contract's meaning | That a mapping was authored, never that it was exercised against a real target | `bindings/catalog.json`, `examples/bindings/` |
| **Generated type definition** | Machine-emitted language output for one contract | That the declaration surface is projectable, never that the code builds | `sdk/<TARGET>/`, `collection-4.0.0/dialect4/**` |
| **Illustrative example** | A hand-authored fixture written to demonstrate a semantic | That the specification permits the shape shown | `examples/*.yaml`, `examples/values/`, `examples/compositions/`, `examples/architectures/` |
| **External interoperability evidence** | A record of behaviour observed against something outside this repository | The only class that could support an interoperability claim | none present — see below |

The fifth class is the one with no members. `bindings/catalog.json` records all 120 entries with
`qualification_state: NOT_ASSESSED_BY_REFERENCE_TOOL`, and the string `DEVICE_EXERCISED` — the evidence basis
that would name such a thing, defined at `oaif/catalog.py:22` — appears 0 times in the catalog.
`docs/known-limitations.md` §4 carries the counts. A reader who cannot find external interoperability
evidence in this tree has not missed it.

Two rules follow from the table. **A generated file is not authored content**: `sdk/**` and
`collection-4.0.0/dialect4/**` are produced by their generators, and a change belongs in the generator, not in
the bytes. **An illustrative example is not a conformance vector**: the vectors live in
`conformance/vectors/`, 35 of them, and are written to be scored by a stranger's implementation.

## What is in `examples/`

16 files at the top level, plus 16 under `bindings/models/`, 6 more under `bindings/`, 1 in each of
`architectures/` and `compositions/`, and 2 in `values/` — 42 tracked files.

`examples/README.md` is the authoritative table for this directory: it names each fixture and says what it
demonstrates. The reading below groups them by the kind of claim they support rather than restating that table.

### Contract-shape demonstrations (illustrative)

Twelve root YAML files each exercise one region of the semantic surface:
`temperature.yaml` (a minimal property, with `temperature.json` as the same document in the other authoring
format), `embedded_speed.yaml` (a bounded hard real-time observation stream), `simulator.yaml` (a
long-running action with feedback, virtual time and state), `ai_perception.yaml` (a tensor with resource and
accelerator constraints), `robot_observation.yaml`, `fleet_events.yaml`, `iot_offline.yaml`
(resource-constrained and intermittent), `adaptive_provider.yaml`, `agent_catalog.yaml`,
`safety_observation.yaml` (safety context and evidence boundary, explicitly no qualification),
`stateful_config.yaml` (logical write and a state graph), and `structured_data.yaml` (bounded structured
types, nullable versus optional, exact rationals).

These prove that the candidate grammar admits the shapes shown. They prove nothing about any target
technology, and they are not the contract collection.

One of the twelve carries a note rather than a demonstration and should be read as the exception it is:
`external_observation.yaml` pins an external data schema, and `examples/README.md` records that its digest is
a "synthetic hash, not real artifact evidence". `specification/core.md` is explicit that an external type's
`artifact.uri` is an identifier rather than permission to retrieve it, and that OAIF validates none of the
referenced meaning.

### The source contract, and why its name matters

`structured_data.yaml` is the only illustrative example that is also an input to a generator:
`oaif/sdk.py:49` sets `SOURCE_CONTRACT = "examples/structured_data.yaml"`, and all 13 trees under `sdk/`
are emitted from it. Its contract `id` is `org.example.structured_data` — an `org.example` namespace.

That single fact is the reason the classes above must not be collapsed. `sdk/**` is *generated type
definition* for one `org.example` illustration. It is not the interface collection rendered in thirteen
languages, and `docs/known-limitations.md` §5 records the measured consequence: 0 of the 13 manifests
reference the contract collection, and each declares 13 constructs.

### Value documents (illustrative, checked)

`values/temperature.json` and `values/structured.json` are exact semantic sample value documents, exercised by
the review-value checker — `python -m oaif value examples/temperature.yaml examples/values/temperature.json`.
`specification/review-values.md` governs them. They check declared types and ranges independently of any wire
format, which is a narrower claim than payload validation. `values/structured.json` is additionally named as
the round-trip source in every SDK manifest.

### Composition and architecture fixtures (illustrative)

`compositions/mixed_system.json` declares an exact pinned graph across
`embedded_speed.yaml`, `ai_perception.yaml`, `fleet_events.yaml` and `external_observation.yaml`, and
`specification/core.md:87` governs what a composition may and may not accumulate from its pins.
`architectures/zonal_vehicle.yaml` is the deployment-shape fixture. Both are single files; neither is a
reference architecture.

### Technology mapping fixtures (declarative)

`bindings/observation.yaml` is the synthetic read-only wire-profile observation the executable slices exchange
— `specification/interoperability.md` names *observation* as example vocabulary that "The specification never
defines". Alongside it sit the original native schemas the mapping records reference: `observation.proto`,
`observation.avsc`, `observation.fbs`, `observation.protobuf.plan.json` and `fmi-modelDescription.xml`.

Read `examples/README.md`'s own caveat with these: the FlatBuffers table and the FMI model description are
illustrative and "not compiled or XSD-validated".

### Model projections (declarative, restricted)

`bindings/models/` holds eight artifacts and eight exact plans — 16 files, one pair per target: AsyncAPI,
DBC, IFEX, OMG IDL, VSS, WIT, WoT and YANG. `examples/README.md` characterises the set as "Eight original
model artifacts and exact plans, restricted round-trip assessment".

"Restricted" is the load-bearing word. `governance/verification.md` records that the acceptance clause "each
admitted model has external tool and fixture evidence; otherwise remains restricted" is **unmet for all eight,
and they stay restricted**, because `oaif/models.py` checking its own projection is exactly why the register
asks for an external one. A projection is not a native toolchain qualification, and it is not a model import:
the published native schema and compiler tools are not run for these targets.

### The deliberately-negative fixture

`temperature.binding.json` is a mapping crafted to be unsupported, and
`examples/README.md` labels it as such: "Deliberately unsupported illustrative mapping, source identity bound."
It exists so that a refusal path has a committed input. When reading a refusal produced against it, remember
`specification/core.md:89`: the refusal is the normative result, the diagnostic is not.

## Reading rules that apply to all classes

- **A fixture's identity string is not a registry entry.** `specification/core.md:20` states that IDs are
  stable but "a name or version is not proof of identity without a trusted registry/manifest", and the
  `org.example` namespaces in this directory announce themselves as illustrations.
- **A valid example earns no access.** `specification/core.md:85`: "A valid contract has no automatic right to
  access a system."
- **The checker is not the specification.** `specification/core.md:5` — where the schema and the reference
  checker disagree, "Any contradiction blocks admission until resolved."
- **Narrow by design.** Each executable slice carries exactly one read-only uint32 property or event, with no
  specialized profiles or facets, and `bindings/README.md` states what that leaves out: other types,
  multi-member operations, actions, write effects, streaming, errors, state, trust and real-time guarantees.
- **Commands run from the repository root.** `examples/README.md` ends with that instruction; the CLI examples
  in `README.md` follow it.

## What this page does not establish

It catalogues fixture classes; it does not admit any of them as normative. It records that eight model
projections are restricted; it does not lift the restriction. It notes that no external interoperability
evidence exists in the tree; it does not schedule any. No reviewer, approver or admission decision is named,
and none can be created by documentation about fixtures.

## Related

- [`../examples/README.md`](../examples/README.md) — the per-fixture table this page groups rather than repeats.
- [`mapping-guide.md`](mapping-guide.md) — how to read the declarative mappings and generated representations.
- [`known-limitations.md`](known-limitations.md) — §§4, 5 and 11 for the measured coverage position.
- [`glossary.md`](glossary.md) — *slice*, *realization*, *peer*, *reference checker*, *model artifact*.
