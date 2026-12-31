# OAIF 6 admission rules

Status: 6.0.1 candidate, independent of the frozen [edition 5 source](https://github.com/zarc-labs/OAIF/tree/f449a24253748631d7f4e4328a13a9897238bc16). No publication decision, protocol certification or product authorization follows from these examples.

Start with [speed.json](speed.json), then [vehicle.json](vehicle.json) and [perception.json](perception.json). The latter two contain fictional evidence identifiers. The [work register](work.json) tracks edition 6 work only. See the [integrated profile](PROFILE.md). Profile-implemented means a scoped rule with a schema, example and refusal test. External evidence and full qualification remain separate.

## Evidence and scope

Read the [profile rules](PROFILE.md), [tested integration subsets](INTEGRATION.md), [work register](work.json) and [draft governance procedure](GOVERNANCE.md). The OAIF-6.0.1-review workflow artifact contains matrix.json and its supporting transcripts. Declaration checks cover all 75 items. The bench array names narrower demonstration evidence where available. Empty arrays mean declaration coverage only. The remaining field identifies the next evidence or implementation dependency, not an assertion of qualification.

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

The [workflow](https://github.com/zarc-labs/OAIF/actions/workflows/edition6.yml) checks out the pinned external verifier. From the OAIF checkout with that repository under verifier and dependencies installed:

```sh
python verifier/edition6/check.py test edition6
python verifier/edition6/integrated.py edition6
python verifier/edition6/check.py validate edition6 edition6/vehicle.json
python verifier/edition6/check.py diff edition6 edition6/speed.json edition6/vehicle.json
```

[Cases](cases.json) start from a fresh example and replace fields by slash-separated paths with zero-based array indices. Compare the exact expected outcome. PASS means admission under these rules only. The KUKSA test uses isolated loopback and synthetic 42.25 km/h, logs resolved image digests and requires readback. The harness pins both 0.6.0 images by digest. A generated gRPC reader checks the CLI publication. Organizational independence is unverified.

## Identity axes

Eleven identity axes exist and only two of them are allowed to be equal by construction.
Their machine-readable record is the `identity` member of [release.json](release.json); the
values below were read from this tree at revision 6.0.1.

| Axis | Value | Where it is defined |
| --- | --- | --- |
| Specification edition | 6 | this directory and its classifications in the manifest |
| Interface format | `oaif/6.0.0` | `format` const in [bundle.schema.json](bundle.schema.json) |
| Release version | 6.0.1 | root `VERSION` file and the manifest `version` member |
| Proposed tag | `v6.0.1` | manifest `proposedTag`, derived as `v` + release version |
| Declaration version | 1.0.0 in the shipped reference declarations | `contract.version` in the schema |
| Schema identity | `urn:oaif:bundle:6.0.0`, `urn:oaif:result:6.0.0` | `$id` in [bundle.schema.json](bundle.schema.json) and [result.schema.json](result.schema.json) |
| Binding grammar | `oaif.binding-catalog/4.0.0` and other `4.0.0` tokens | `bindings/`, `examples/` values and `extensions/` documents |
| Canonicalization profile | `oaif-canonical-json/1`, profile version 4.0.0 | `conformance/manifest.json`, RFC 8785 with `sha256:` lowercase hex |
| Candidate status | 6.0.1 candidate, 75 records `profile-implemented` | [work.json](work.json) and [trace.json](trace.json) |
| Published GitHub Release | tag and release `v6.0.1` exist on the remote | the dated `publicationStatusNote` in the manifest |
| Publication authorization | `blocked`, all three decisions `pending` | the manifest `publication` and `decisions` members |

The format token names the syntax; the release version names this payload of documents. A
patch release therefore republishes `oaif/6.0.0` under 6.0.1, and that inequality is
intentional. The same holds for schema identity, the retained edition 5 binding grammars, the
canonicalization profile version and every declaration's own `contract.version`. Do not
reconcile these axes: unifying the format token with the release version would make each patch
release read as a grammar break, and pinning `contract.version` to the release would make the
conservative member comparison report every release as breaking.

Two couplings are deliberate and are enforced by the pinned verifier: `proposedTag` must be
exactly `v` plus the release version, and the release version must start with the two-component
band taken from the format token. Nothing else may be derived from anything else.

The independence of these axes is executable, not merely stated. [cases.json](cases.json)
carries `ID-FORMAT-RELEASE`, `ID-FORMAT-BAND` and `ID-FORMAT-BAND-NEXT`, which refuse `oaif/6.0.1`,
`oaif/6.0` and `oaif/6.1.0` in the `format` slot, alongside `ID-CONTRACT-VERSION-RELEASE`, which
admits the same string `6.0.1` in the `contract.version` slot. Anyone who later collapses the two
axes reddens at least one of these four vectors.

```sh
python verifier/edition6/check.py test edition6
```

## Capability coverage

The measured capability register lives at `grammar/capability-matrix.md` (outside this
archive, so it is named rather than linked). At this revision the executed corpus is 238
vectors over 22 top-level bundle sections, and it produces 76 of the 82 semantic refusal codes
named in the pinned verifier. Six codes remain without an in-tree vector, and the reason for
each is recorded there rather than hidden: `DUPLICATE_KEY` and `IDENTITY` are not reachable from
`cases.json` mutations because they belong to the document reader and to `compare()`; `SIZE` is
already bounded by the schema's own integer limits; `FLOW`, `ONEWAY` and `SIGNATURE` are reachable
and remain open. Every capability area named as supported has at least one executed vector; the
`conformance/`, `extensions/`, `bindings/` and `candidates/` corpora are declared evidence whose
execution status is stated in `conformance/README.md` and is not implied by this document.

## Claims and change control

L1 requires a named edition, profile and reproducible contract results. L2 additionally requires mapping fidelity and target-specific refusal evidence. L3 requires independent producer and consumer results with wire evidence and versions. L4 requires deployment-specific measurements, traceable safety and security evidence and independent review. No level is awarded by this draft.

For each change submit scope, ownership, normative rule, schema, canonical form, migration, positive and refusal cases, external implementation and rights provenance. Record reviewed evidence for the exact revision and any outstanding limitations before closing a work item. Keep runtime code outside OAIF.

## Portable results

Use [result.schema.json](result.schema.json) for a scoped report. Every result names an exact subject, revision, verifier and attempt. Profiles include core. Each check has a unique ID and a passing report requires the expected and observed outcomes to match. Supply JSON evidence under the selected evidence directory. Each digest covers canonical JSON. The checker rejects paths outside that directory. A report alone grants no release or certification authority.

Level requirements accumulate. L1 requires contract evidence. L2 adds projection evidence and the exact target edition and direction. L3 adds wire evidence and distinct implementation and organization identifiers. L4 adds deployment evidence and a review of the bundle digest. A passing L4 report requires an accepted decision. The identity, independence, scope and substance of every external claim require separate review.

The OAIF-6.0.1-review artifact includes result.json and speed.json for a single L1 core example. After unpacking to evidence, verify the references with the pinned verifier.

```sh
python verifier/edition6/results.py edition6 evidence/result.json evidence/speed.json evidence
```

[Trace entries](trace.json) link R01–R55 and the mapping subsets to illustrative positive and negative cases. Review-and-CI entries also require inspection of the named artifact or process. The portable examples do not establish completeness of a standard or substitute for human decisions.

Every file in this directory is canonicalised with RFC 8785 by the pinned verifier, so a case may not carry an integer literal outside the safe double-integer domain: `9007199254740992` as an integer raises a domain error and the whole file stops digesting. `NODE-BOUNDARY` therefore writes that value as `9.007199254740992e15`, which parses to the same number and canonicalises to the same bytes, while the schema `maximum` of `9007199254740991` still refuses it.

A contract evidence file must contain the actual bundle. Its digest must equal both the supplied evidence digest and the subject bundle digest. The result checker verifies references and structure only. It cannot establish authorship or organizational independence.
