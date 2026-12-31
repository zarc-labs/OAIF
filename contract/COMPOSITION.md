# Typed assembly composition

Normative contract module.

This module defines a portable, declarative composition of engineering component descriptions and instances. It references one admitted semantic library. It does not execute components, route messages, model a physical network, or establish runtime behavior. The exact library document is an explicit input to admission; identity and version alone do not prove byte equality. Do not select or substitute a library implicitly.

## Admission rules

Apply composition.schema.json using JSON Schema 2020-12; then apply all rules below after admitting the supplied semantic library under SEMANTICS.md.

| Rule | Requirement | Refusal |
|---|---|---|
| CP-R01 | The supplied library's library identity and version must exactly equal the composition library id and version. | CMP_LIBRARY |
| CP-R02 | Group, instance and link IDs are case-sensitive and unique in their respective tables. Component identity is the unique pair (id, version). Port IDs are unique in their component. | CMP_DUPLICATE_ID, CMP_DUPLICATE_PORT |
| CP-R03 | Group parent references resolve and are acyclic. Every instance resolves its exact component pair and group. | CMP_GROUP_REFERENCE, CMP_GROUP_CYCLE, CMP_COMPONENT_REFERENCE |
| CP-R04 | Each port references a supported primitive or an existing named type in the supplied library. Quantity and unit must occur together; each resolves and dimensions match. A quantity-bearing port is a numeric primitive or locally resolved fixed type. Any frame resolves in the library. | CMP_TYPE, CMP_QUANTITY_PAIR, CMP_DIMENSION, CMP_QUANTITY_TYPE, CMP_QUANTITY_REFERENCE, CMP_FRAME |
| CP-R05 | Link endpoints resolve an instance and its declared port. Links originate at an out port and terminate at an in port. Source and target instances are distinct. | CMP_ENDPOINT, CMP_DIRECTION, CMP_SELF_LINK |
| CP-R06 | Linked ports agree exactly on type, quantity, unit and frame, including presence or absence. No automatic unit or frame conversion, primitive widening or semantic inference is performed. A separate declared transformation would require its own contract and evidence. | CMP_LINK_SEMANTICS |
| CP-R07 | An input endpoint has at most one producer; an output may fan out. The directed instance graph must be acyclic for this static assembly subset. Unconnected declared ports are permitted only when their cardinality permits zero. Feedback and runtime ordering are outside the subset. | CMP_MULTIPLE_PRODUCERS, CMP_LINK_CYCLE |

The hierarchical group relation describes engineering containment, not execution order. Array order is significant for document identity. Admission is not evidence that a realized assembly behaves accordingly.

## Portable cases
composition.cases.json applies each set or remove operation to a fresh composition.example.json. The supplied library for all cases is semantic-library.example.json. Use JSON Pointer syntax with decimal array indexes and "-" to append to an array. A set may add an optional member. SCHEMA is structural refusal; CMP_* is semantic refusal; ADMIT means both admission passes. Mutations with multiple failures may return additional findings. No deployment or independent realization is claimed.

## Configuration baselines and engineering viewpoints

| Rule | Requirement | Refusal |
|---|---|---|
| CP-R08 | A port may declare inclusive minimum and maximum link counts, with minimum not exceeding maximum. An input maximum shall not exceed one. Without cardinality, inputs permit 0–1 links and outputs permit 0–4096. Check actual counts for every instantiated port in the assembly and each configuration in which it is selected. | CMP_CARDINALITY |
| CP-R09 | Configuration IDs are unique. Each configuration selects explicit instance and link IDs from the assembly; every selected link shall have both endpoints selected. No automatic inclusion is inferred. A configuration is an exact static subset, not a feature solver or runtime selection. | CMP_DUPLICATE_ID, CMP_CONFIGURATION_REFERENCE, CMP_CONFIGURATION_CLOSURE |
| CP-R10 | Viewpoint IDs are unique. Every selected group, instance and link resolves in the assembly; for a selected link both endpoint instances must be included in the viewpoint. A viewpoint is a named projection and purpose, not another authoritative model. Group selection alone does not imply membership. | CMP_DUPLICATE_ID, CMP_VIEW_REFERENCE, CMP_VIEW_CLOSURE |
