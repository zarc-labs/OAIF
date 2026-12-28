# OAIF 6 admission rules

Status: 6.0.0-rc.1 candidate, independent of the frozen [edition 5 source](https://github.com/zarc-labs/OAIF/tree/f449a24253748631d7f4e4328a13a9897238bc16). No publication decision, protocol certification or product authorization follows from these examples.

Start with [speed.json](speed.json), then [vehicle.json](vehicle.json) and [perception.json](perception.json). The latter two contain fictional evidence identifiers. The [work register](work.json) tracks edition 6 work only. See the [integrated profile](PROFILE.md). Profile-implemented means a scoped rule with a schema, example and refusal test. External evidence and full qualification remain separate.

## Evidence and scope

Read the [profile rules](PROFILE.md), [tested integration subsets](INTEGRATION.md), [work register](work.json) and [draft governance procedure](GOVERNANCE.md). The edition6-bench workflow artifact contains matrix.json and its supporting transcripts. Declaration checks cover all 75 items. The bench array names narrower demonstration evidence where available. Empty arrays mean declaration coverage only. The remaining field identifies the next evidence or implementation dependency, not an assertion of qualification.

## Authoring and compatibility

The [schema](bundle.schema.json) defines the closed JSON vocabulary. A bundle MUST contain format oaif/6.0.0 and one contract. Other sections are optional unless required by a selected profile. See [language rules](LANGUAGE.md), [typed declarations](typed.json), [local links](links.json), [session recovery](sessions.json) and the [mapping catalogue examples](mappings.json). Reject duplicate keys, unknown fields and unresolved member references. Use RFC 8785 canonical JSON and SHA-256, prefixed with sha256: and lowercase hex. Hash the contract object alone for placements, targets and registry links. Hash the entire document for bundle identity. Array order affects identity. Use finite interoperable JSON numbers and exact safe integers. No edition 5 object may be silently relabelled.

Members have unique names. Operations alone take invoke access. For the same contract ID, a consumer of the old member set can accept additions if every previous member remains structurally identical by name. A changed named type table, removal or any change to an existing member is breaking under this conservative rule. This comparison excludes deployment, timing and other optional sections. Compare those independently before rollout. Never infer compatibility from a version number alone.

## Admission rules

1. **Mapping** — Reject any intersection between declared mandatory obligations and losses. Preserve unit and meaning exactly. VSS accepts only a read-only float32 property in the local Vehicle.Speed subset, with a matching edition, leaf, float datatype and km/h. The [fixture](example-leaves.json) uses an OAIF-local meaning label. CI checks the sensor definition against [COVESA VSS 4.0](https://github.com/COVESA/vehicle_signal_specification/blob/249dc03f3d75f96218c95483df0a32a2c3535964/spec/Vehicle/Vehicle.vspec). Wheel speed is distinct. No implicit stream conversion. The uProtocol 1.0 event example requires identical payload type and declares delivery loss. The URI subset is checked lexically. Serialization and transport require separate evidence.
2. **Discovery** — For a service admission request require discovery, explicit authorization, no revocation and all requested capabilities. These booleans are declarations. The verifier cannot authenticate the provider.
3. **Streams** — Admit a sample only for an open stream with a live buffer. A sequence below next requires replay permission. A forward jump requires gap reporting. The owner is the declared lifetime authority. No sample processing or memory transfer occurs.
4. **Timing** — For a single declared clock, sum nonempty stage budgets plus uncertainty and reject totals above the deadline. Reject age plus uncertainty above freshness. All values use nanoseconds. Equality passes. The miss reaction describes downstream behavior.
5. **Placement** — Use unique node IDs. For each node aggregate all placements in millicores, bytes and bits per second. Reject unknown nodes, mismatched contract pins and overcommitment. An evidence category does not confer verification.
6. **Lifecycle** — Use unique package IDs and one inventory per node. Dependencies must resolve without cycles. Evaluate each update independently against its initial inventory. Replace an installed source with an absent target matching platform and contract. The compatible list must include every initially installed ID. Require dependency closure after replacement, consent and healthy state. Migration and rollback digests identify external artifacts. Their effectiveness is untested.
7. **Privacy and assurance** — This sample export policy requires declared consent for export. Assurance fields reference hazards, safe states, policies and evidence. Schema acceptance establishes neither legal compliance nor a review decision.
8. **Perception** — Require a nonempty positive shape. Confidence and threshold use parts per million up to one million. Below threshold refuse normal admission with FALLBACK. The implementation owns the declared response.
9. **Registry** — Require a namespace prefix separated by a dot and the exact contract digest. Publisher authority remains external.

## Verification

The [workflow](../.github/workflows/edition6.yml) checks out the pinned external verifier. From the OAIF checkout with that repository under verifier and dependencies installed:

```sh
python verifier/edition6/check.py test edition6
python verifier/edition6/integrated.py edition6
python verifier/edition6/check.py validate edition6 edition6/vehicle.json
python verifier/edition6/check.py diff edition6 edition6/speed.json edition6/vehicle.json
```

[Cases](cases.json) start from a fresh example and replace fields by slash-separated paths with zero-based array indices. Compare the exact expected outcome. PASS means admission under these rules only. The KUKSA test uses isolated loopback and synthetic 42.25 km/h, logs resolved image digests and requires readback. The harness pins both 0.6.0 images by digest. A generated gRPC reader checks the CLI publication. Organizational independence is unverified.

## Claims and change control

L1 requires a named edition, profile and reproducible contract results. L2 additionally requires mapping fidelity and target-specific refusal evidence. L3 requires independent producer and consumer results with wire evidence and versions. L4 requires deployment-specific measurements, traceable safety and security evidence and independent review. No level is awarded by this draft.

For each change submit scope, ownership, normative rule, schema, canonical form, migration, positive and refusal cases, external implementation and rights provenance. Record reviewed evidence for the exact revision and any outstanding limitations before closing a work item. Keep runtime code outside OAIF.
