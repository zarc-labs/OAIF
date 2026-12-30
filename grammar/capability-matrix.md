# OAIF capability matrix

Two matrices live here. The first is the edition 5 reference list that this directory
carries with no edition 6 authority. The second is a **measured** edition 6 coverage
register: every row was produced by reading this tree and running the pinned verifier,
not by reading a claim.

The matrix describes language capabilities only. Runtime, native, protocol, hardware,
and product capabilities are not OAIF capabilities. See `../governance/contract-only-scope.md`
and `../governance/capability-matrix.json` for the non-claims register.

## Edition 5 reference list

The current OAIF model covers contract identity, types, units, ranges,
profiles, interactions, lifecycle, composition, evolution, extensions,
declarative bindings, and portable conformance vectors.

## Edition 6 measured capability coverage

Authority for the schema column is `../edition6/bundle.schema.json`; authority for the
vector column is `../edition6/cases.json`, which the pinned verifier executes as
`python verifier/edition6/check.py test edition6 evidence/vectors.json`. Measured baseline
at this revision: **238 vectors, 22 top-level bundle sections, 82 semantic refusal codes of
which 76 are produced by at least one vector, 32 declared mapping targets, 18 profiles.**

Status vocabulary: `implemented` means the language construct exists, is schema-bound and
has at least one executed vector with an expected outcome. `declared-only` means documents
or corpora assert it but no edition 6 CI step executes anything for it. `future-proposed`
means named work that this revision does not deliver.

| Capability | Normative location | Schema anchor | Executed vector(s) | Status |
| --- | --- | --- | --- | --- |
| Signals | `../edition6/LANGUAGE.md` Definitions and values | `#/$defs/member` kind `property` | `E6-1`, `E6-2`, `TYPE-OK` | implemented |
| Measurements | `../edition6/LANGUAGE.md` Definitions and values | `#/$defs/member/properties/{unit,range,quality,quantity}` | `SIGNED-0`, `SIGNED-1`, `UNSIGNED-0`, `UNSIGNED-1`, `FLOAT-0`, `FLOAT-1`, `BAD-QUALITY`, `BAD-QUANTITY` | implemented |
| Typed data | `../edition6/LANGUAGE.md` Definitions and values | `#/$defs/contract/properties/types`, `#/$defs/typeName` | `TYPE-OK`, `TYPE-UNRESOLVED`, `TYPE-RECURSION`, `TYPE-SYMBOL`, `TYPE-FIXED`, `TYPE-VARIANT`, `TYPE-MAP_KEY`, `TYPE-TENSOR`, `TYPE-WIRE_SIZE`, 16 `ATOM-*` | implemented |
| Events | `../edition6/LANGUAGE.md` Interaction, state and composition | `#/$defs/member` kind `event`, `#/x-oaif-mappings` | `E6-3`, `E6-33`, `E6-34`, `MAP-20-edition`, `MAP-20-loss` | implemented |
| Services | `../edition6/README.md` Admission rules | `#/$defs/service` | `E6-11`, `E6-12`, `E6-13`, `RELEASE-PROVIDER` | implemented |
| Request/response | `../edition6/LANGUAGE.md` Interaction, state and composition | `#/$defs/member/properties/call` | `CALL-async`, `TYPE-RETRY`, `TYPE-RETURN`, `MAP-UNARY` | implemented |
| Actions | `../edition6/LANGUAGE.md` Interaction, state and composition | `#/$defs/member` kind `operation` with access `invoke` | `VEH-ACCESS`, `CALL-oneway`, `CALL-client-stream`, `CALL-server-stream`, `CALL-duplex` | implemented |
| Properties | `../edition6/LANGUAGE.md` Definitions and values | `#/$defs/member/properties/{kind,access}` | `E6-6`, `VEH-ACCESS` | implemented |
| Streaming | `../edition6/LANGUAGE.md` Interaction, state and composition | `#/$defs/delivery`, member kind `stream` | `PER-STREAM`, `E6-28`, `E6-29`, `E6-30` | implemented |
| Timing | `../edition6/LANGUAGE.md` Profiles and projections | `#/$defs/timing` | `E6-14`, `E6-15`, `VEH-CLOCK` | implemented |
| Quality of service | `../edition6/README.md` Admission rules | `#/$defs/member/properties/flow`, profile `streaming` | `TYPE-LOSS`, `BAD-FLOW`, `E6-28` | implemented; the `FLOW` refusal branch itself has no vector |
| Lifecycle | `../edition6/INTEGRATION.md` | `#/$defs/{inventory,package,update,node,deployment}` | `E6-18`..`E6-24`, `RELEASE-DUPLICATE`, `RELEASE-PLATFORM`, `RELEASE-DEPENDENCY`; round-trip and staged rollout by `verifier/edition6/lifecycle.py` | implemented in-tree; external implementation evidence `unassessed` |
| State transitions | `../edition6/LANGUAGE.md` Interaction, state and composition | `#/properties/machine` | `TYP-STATE`, `TYP-TRANSITION`, `TYPE-UNREACHABLE` | implemented |
| Sessions | `../edition6/LANGUAGE.md` Interaction, state and composition | `#/$defs/session` | `sessions-ok`, `SESSION-selected`, `SESSION-trace`, `SESSION-nowNs`, `SESSION-attempt`, `SESSION-sequence`, `SESSION-provider`, `SESSION-offered` | implemented |
| Composition | `../edition6/LANGUAGE.md` Interaction, state and composition | `#/properties/link`, `../schemas/composition.schema.json` | `links-ok`, `LINK-scale`, `LINK-loss`, `LINK-meaning`, `RELEASE-CYCLE` | implemented for edition 6 links; the edition 5 `examples/compositions/mixed_system.json` is declared-only on this surface |
| Units | `../edition6/LANGUAGE.md` Definitions and values | `#/$defs/member/properties/unit`, `#/x-oaif-mappings` | `LINK-scale`, `E6-5`, `E6-7` | implemented; the unit-registry extension corpus in `../extensions/` is declared-only here |
| Semantic annotations | `../edition6/LANGUAGE.md` Change rules | `#/$defs/member/properties/meaning`, `../edition6/meanings.json` | `E6-5`, `E6-7`, `LINK-meaning` | implemented |
| Compatibility and evolution | `../edition6/README.md` Authoring and compatibility | `compare()` over `#/$defs/contract` | `check.py test` two comparison checks, `E6-22`; `../conformance/evolution-cases.json` | partially implemented; the evolution corpus is declared-only on the edition 6 surface |
| Error descriptions | `../edition6/LANGUAGE.md` Interaction, state and composition | `#/$defs/member/properties/call/properties/errors` | `BAD-ERROR`, `CALL-oneway`, `TYPE-RETURN` | implemented; the `SIGNATURE`, `ONEWAY` and `SIZE` branches have no vector |
| Binding declarations | `../edition6/LANGUAGE.md` Profiles and projections | `#/x-oaif-mappings` (32 targets), `../bindings/catalog.json` | `MAP-ALL` plus 96 `MAP-nn-{edition,loss,selector}`, `VEH-TYPE`, `MAP-READONLY`, `EDGE-*` | implemented for the declaration grammar; `../bindings/catalog.json` qualification scopes are declared-only |
| Version negotiation | `../edition6/README.md` Admission rules | `#/$defs/session/properties/{clientMajors,serverMajors,selected}` | `SESSION-selected`, `SESSION-offered` | implemented |
| Profiles | `../edition6/PROFILE.md` | `#/properties/profiles`, `#/x-oaif-profiles` (18), `../edition6/profile.schema.json` | `SPD-EMBEDDED`, `UNKNOWN-PROFILE`, `POWER-PASS`, `TYPE-SCHEMA` | implemented |
| Extensions | `../edition6/README.md` Claims and change control | `#/properties/extensions`, `../extensions/schemas/record.schema.json` | `VEH-CLOCK`, `TYPE-EXTENSION` | implemented for admission; `../extensions/vectors/` is declared-only on this surface |
| Node placement and capacity | `../edition6/INTEGRATION.md` | `#/$defs/node` | `NODE-DUPLICATE`, `NODE-CAPACITY`, `NODE-PLATFORM`, `NODE-BOUNDARY`, `E6-16`, `E6-17` | implemented as of this revision; had no vector before it |
| Energy budget | `../edition6/README.md` Admission rules | `#/properties/power` | `POWER-PASS`, `POWER-FAIL` | implemented |
| Simulation twin | `../edition6/LANGUAGE.md` Profiles and projections | `#/properties/twin` | `TYPE-TWIN`, `TWIN` | implemented |
| Privacy and assurance | `../edition6/README.md` Evidence and scope | `#/$defs/{privacy,assurance}` | `E6-25`, `E6-26`, `E6-27` | implemented |
| Reference vehicle | `../edition6/genesis-zonal.json` | `../edition6/bundle.schema.json` | `GENESIS-ZONAL`, `GENESIS-ZONAL-MIGRATED` | validated on every run as of this revision |

### Identity axes

Specification edition, interface format, release version, proposed tag, declaration version,
schema identity, binding grammar, canonicalization profile, candidate status, published GitHub
Release identity and formal publication authorization are eleven distinct axes. Their values,
where each is defined, and which pairs are deliberately not equal are recorded in
`../edition6/release.json#/identity`. Format identity `oaif/6.0.0` while the release is `6.0.1`
is intentional and is not a defect to reconcile.
### Boundary against future work

`../edition6/work.json` holds 75 records, all `status: profile-implemented` with
`externalEvidence: unassessed` and a `remaining` field naming what is still open, for example
`Independent parser conformance`, `Cross-platform canonical hashes`, `Namespace ownership
review`, `Supplier compatibility corpus`, `Independent profile implementation`, `Extension
publisher review`. Nothing in this matrix promotes any of those to delivered.

Measured on the tracker at 2026-12-30T23:10Z UTC, OAIF issues #399 through #410 are all **open** and all
titled `[FUT-WP-OA-01]` through `[FUT-WP-OA-12]`: general semantic type and payload bindings,
service/actions/property/outcome contracts, streaming/timing/QoS interoperability,
state/lifecycle/compatibility negotiation, provider discovery and composition contracts, native
format import/export, multilingual SDK and code generation, complete global binding catalogue,
independent native conformance and physical qualification, formal semantic contract and knowledge
graph, embodied AI/humanoid/accelerator contracts, and digital twin/assurance/evolution
contracts. Every `implemented` cell above means the edition 6 **declaration grammar is
schema-bound and vectorised in this repository**. It never means the interoperability named by a
future work package exists: services and actions remain `#402`, streaming/timing/QoS remain `#403`,
state transitions/lifecycle/negotiation remain `#404`, composition and discovery remain `#401`,
typed data and units remain `#399`, binding declarations remain `#406`, compatibility and
evolution remain `#404` and `#410`, simulation twin and assurance remain `#410`, and no cell here
speaks to `#407` physical qualification.

### Enforcement caveat

Only `../edition6/cases.json`, `../edition6/profile-cases.json`, `../edition6/work.json`,
`../edition6/result-cases.json` and `../edition6/trace.json` are executed by
`../.github/workflows/edition6.yml`. The corpora under `../conformance/` are executed by the
archived edition 5 harness only; see `../conformance/README.md` for the commands and the exact
counts.
