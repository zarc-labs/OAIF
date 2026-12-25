# OAIF middleware capability matrix

Format: `oaif.platforms.middleware-capability-matrix/1.0.0`. Authored 2026-12-22 against baseline
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`, branch `recon/w2-f`, work package WP-26. This document is
a mapping of contract semantics onto middleware technologies. It is not a claim that OAIF runs on,
qualifies, supports or is compatible with any middleware named here.

`status: DESIGN_ONLY` · `approval: NOT_GRANTED` · `devices_qualified: 0`

## 1. What this matrix is derived from

Every row is derived from an artifact in this repository, not from a middleware specification. No
middleware specification, datasheet or licensed standard edition was opened while authoring it. Where a
statement would need one, the row reads `NOT_OBTAINED` and names an acquisition role in
`governance/platforms/source-acquisition-list.md`.

In-repo sources, with the command that re-derives each count:

| Source | What it supplies |
| --- | --- |
| `bindings/catalog.json` — 120 entries under `root.entries` | the middleware rows that exist, their `state`, `evidence_basis`, `scope` and `qualification` |
| tools/native.py:998 `NATIVE_SLICES` — 50 entries | which middleware has executable code in this repository |
| tools/native_middleware.py (235 lines, unchanged by the move) | what the Zenoh, OPC UA, AMQP 1.0 and SOME/IP slices actually assert |
| tools/native.py:260 `dds_rtps_u32`, `oaif/dds_types.py` (the package survivor of owner decision G-3) | what the DDS slice actually asserts |
| `schemas/interface.schema.json:698` `$defs/facets` (14 limbs, `:701`–`:1399`) | the only place OAIF declares QoS-like obligations |
| `governance/capability-matrix.json` `CAP-*` rows, all with `status: null` for coverage claims | what the reference tool rules versus what it measures |
| `governance/architecture-coverage.json` — 29 classes, `status: CANDIDATE_DESIGN_ONLY` | the zonal and edge topology vocabulary (§5 and `zonal-mapping-guide.md`) |
| `sdk/*/manifest.json` — 13 manifests | the mapping shape this document deliberately reuses |

```sh
python -c "import json,collections;d=json.load(open('bindings/catalog.json',encoding='utf-8'));e=d['entries'];print(len(e),collections.Counter(x['evidence_basis'] for x in e),collections.Counter(x['qualification_state'] for x in e))"
python -c "import ast,pathlib;t=ast.parse(pathlib.Path('tools/native.py').read_text(encoding='utf-8'));print(len([n for n in ast.walk(t) if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='NATIVE_SLICES'][0].value.keys))"
```

Measured at this baseline: 120 entries; `evidence_basis` = `HOST_BINDING_ONLY` **70** /
`NO_SLICE_RECORDED` **47** / `ABSENCE_REFUTED` **3**; `qualification_state` =
`NOT_ASSESSED_BY_REFERENCE_TOOL` **120**; `DEVICE_EXERCISED` **0**.

## 2. Three evidence levels, and they are not interchangeable

The directive collapses "there is code" with "it ran" with "it is qualified". This matrix keeps them
apart using the repository's own vocabulary at `schemas/binding-catalog.schema.json:63-68` and
`oaif/catalog.py:22`.

| Level | Token | Meaning | Rows today |
| --- | --- | --- | --- |
| E0 | `NO_SLICE_RECORDED` | the technology is named; no proof of any kind exists | 47 |
| E1 | `CODE_ONLY` | a slice function exists in `NATIVE_SLICES`; it was not executed on this host during the authoring of this document | subset of E2 |
| E2 | `HOST_BINDING_ONLY` | the recorded proof drives a host-side binding, codec, fixture, loopback or in-process exchange; it reaches no target device | 70 |
| E2a | `ABSENCE_REFUTED` | the recorded proof is a refusal whose failure would flip exactly where the runtime *is* installed; it proves a device was **not** reached | 3 |
| E3 | `DEVICE_EXERCISED` | the proof reaches the target's own device, adapter, bus or accelerator | **0** |

No row in this document is E3, and no row may be read as E3. `qualification_state` is
`NOT_ASSESSED_BY_REFERENCE_TOOL` for all 120 entries, so not one row is assessed even by the reference
tool. E1 is an annotation, not a catalog token: the catalog records the *strongest* basis, so an executed
slice is E2 and its existence as code is E1.

## 3. Interaction-semantics coverage per middleware

OAIF declares four interaction kinds that a middleware must carry: `property` (205 of 410 members),
`event` (205 of 410), plus `stream`, `operation` and `action`, which the normative collection declares
**zero** of and which `governance/capability-matrix.json` `CAP-OPERATIONS` and `CAP-STREAMS` both record
as `families.native = REFUSED`. Read the row cells as *the strongest evidence level this repository can
show for that interaction on that middleware*, never as capability.

| Middleware | Catalog anchor | Slice | property | event | stream | operation | Request/Reply | Notes on the ceiling |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Eclipse Zenoh | `bindings/catalog.json:823` | `zenoh_keyexpr_u32` | E2 | E2 | E0 | E0 | E0 | key-expression put taken by a declared subscriber; `scope` states "no clustering, query, attachment, QoS or interest semantics" |
| OMG DDS (Cyclone DDS) | `bindings/catalog.json:789` | `dds_rtps_u32` | E2 | E2 | E0 | E0 | E0 | one typed `uint32` sample, tools/native.py:260; `scope` states "no QoS policy, partition, discovery or RTPS wire-format inspection" |
| OMG DDS (Fast DDS) | **no row exists** | none | E0 | E0 | E0 | E0 | E0 | `NOT_OBTAINED` — a probe of `bindings/catalog.json` for `fast`/`fastrtps` returns 0 hits; the DDS row's `qualification` asks for "a second vendor stack", which Fast DDS would be |
| AUTOSAR SOME/IP | `bindings/catalog.json:195` (`AUTOSAR-FO`) | `someip_message_u32` | E2 | E2 | E0 | E0 | E1 | a REQUEST-shaped message (`msg_type=0`) encoded and dissected; `scope` states "no socket, service-offer, find, subscribe or event lifecycle, interface serialization, routing manager, transport binding or target ECU" |
| Franca IDL / CommonAPI (CAPI) | `bindings/catalog.json:334` | `franca_idl_u32` | E2 | E0 | E0 | E2 | E2 | parse-and-read-back of a FIDL source only; `scope` states "No CommonAPI runtime, no generated binding, no SOME/IP or D-Bus transport" |
| AMQP 1.0 | `bindings/catalog.json:945` | `amqp1_message_u32` | E2 | E2 | E0 | E0 | E0 | codec-only inside one process; `scope` states "no TCP socket, broker, connection open, attach, flow, transfer framing, settlement, disposition" |
| MQTT 3.1.1/5.0 | `bindings/catalog.json:928` | `mqtt_publish_u32` | E0 | E2 | E0 | E0 | E0 | one QoS 0 non-retained PUBLISH; "no broker, CONNECT/session, subscriptions or QoS 1/2" |
| gRPC | `bindings/catalog.json:996` | `grpc_unary_u32` | E0 | E0 | E0 | E2 | E2 | unary request/response is the only operation-shaped evidence in the catalog; "no TLS, streaming, deadlines, interceptors or status-code semantics" |
| OPC UA | `bindings/catalog.json:857` | `opcua_variable_u32` | E2 | E0 | E0 | E0 | E0 | one address-space variable over unsecured `opc.tcp` loopback; "no companion models, subscriptions, methods or security policies" |
| Eclipse uProtocol | `bindings/catalog.json:281` | none | E0 | E0 | E0 | E0 | E0 | `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`; the row records that no bindable uProtocol artifact was reachable |
| Eclipse S-CORE | `bindings/catalog.json:298` | none | E0 | E0 | E0 | E0 | E0 | `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`; `qualification` = "Runtime integration and selected IPC/API semantics" |
| Bridge / gateway | **no row exists** | none | E0 | E0 | E0 | E0 | E0 | `NOT_OBTAINED` — see §6; the nearest carriers are the `legacy_and_modern_networks` class and the `adaptation` facet limb |

`oaif/dds_types.py:5-6` states the pinned middleware is imported only during a DDS exercise;
`oaif/dds_types.py:17-18` imports `cyclonedds.idl` at module scope. That is a committed contradiction
(`architecture-02-target.md` §8.3), recorded here so no reader takes the docstring as the fact.

## 4. Contract semantics that no middleware row can express

The three properties WP-26 asks about explicitly. Each is stated against the carrier OAIF has and the
carrier OAIF lacks.

**Deterministic scheduling.** Carrier: `$defs/facets.timing` — `class ∈ {hard, firm, soft, best_effort}`,
`deadline_ns`, `freshness_ns`, `jitter_ns`, `period_ns`, `on_miss ∈ {reject, discard, degrade, fail_safe}`
(`schemas/interface.schema.json:736`). Ruled at the declaration layer only:
`oaif/contract.py:818` refuses a `critical` member with `timing.class = best_effort`. But `facets` appears
**0 times as a structural key across the 25 normative contracts** — the grammar allows it and the
collection never uses it, so no normative member carries a scheduling obligation for any middleware to
preserve or lose. `CAP-TIMING_AND_QOS` records `families = {model: REFUSED, native: REFUSED,
planned: UNEXERCISED, wire: REFUSED}` and "no family measures a clock". `GSDV-21` in
`research/global-sdv-coverage-2026-12-18/dispositions.md:536` records "No activation model, priority field
or overload outcome" and disposition `RECORDED_REFINE_EXISTING[PHYSICAL_HARDWARE_REQUIRED]`.

**Priority handling.** There is **no priority carrier in OAIF at all**. A grep of the whole facet
grammar for `priority` returns no field; the only `priority` in the package is the J1939 frame parameter at
tools/native_bus.py:187. The nearest thing to a priority code point is the `tsn_8021q_frame_u32` slice,
whose own `scope` (`bindings/catalog.json:613`) states the pinned model "offers no layer and no field for
802.1Qav, 802.1Qcb, 802.1Qcg, 802.1Qci, 802.1Qbu or 802.1Qat, so there is no queue, selection window,
gating, reservation, preemption or replication structure here, only the priority code point those standards
classify traffic by" and "no time-critical semantic is claimed for the encoded priority value".
`GSDV-16` records "no durability, priority or bandwidth field". Mapping a DDS `ResourceLimits::priority`,
a SOME/IP `TpPeriodic`/`MsSomeipLength`-class priority or a Zenoh priority therefore has **no OAIF source
field**; it would have to be invented, and inventing it is what this document refuses to do.

**Reliability QoS.** Carrier: `$defs/facets.delivery` — `reliability ∈ {best_effort, reliable}`,
`ordering ∈ {none, per_source, total}`, `queue_depth`, `history`, `overflow ∈ {reject, drop_oldest,
drop_newest, block_bounded}`, `deduplication ∈ {none, idempotent, window}` (`:812`). Validated in
`oaif/semantics.py:522`; `oaif/composition_dimensions.py:83` orders the vocabulary weakest-obligation-first.
Same ceiling as scheduling: 0/25 normative contracts declare it, and the two example contracts that do
(`examples/fleet_events.yaml`, `examples/adaptive_provider.yaml`) are illustrative, not normative. On the
middleware side the recorded slices never vary QoS: `bindings/README.md:206` and
`governance/verification.md:446` state plainly that none of the seven SDK-stack profiles exercises "QoS
variation, subscriptions, schema registries, evolution, real vehicle buses or supplier implementations" -- pointer re-derived on 2026-12-24, where it read `:341`, a line that has been `oaif/sdk.py` response-table prose since the register gained verdict rows above it; `git show HEAD:governance/verification.md | grep -n 'QoS variation, subscriptions'` returns `446` at the tip this lands on, three fold-trails past `411` -- the twenty-first citation fold's two verdict rows and the sentence this band carries; the same sentence read `:341` until the ledger rows this register carries pushed it down and `:403` until the two green verdict rows at `6fe1a3f` pushed it eight further, which is why the number is dated here rather than trusted. The co-citation moved too, and for a different reason: `bindings/README.md:79` was never this sentence. At this tip that line is a `dds_rtps_u32` table row, and the file's plain statement of the same ceiling is the expansion-priority item that lists complete QoS cases as lying beyond the reference slices -- `grep -n 'complete async, event/stream and QoS'` over that file returns `206`, and that is the number the citation takes now. A pointer to a line that exists but says something else is the failure this band was written to describe: bounds-checked gates pass it, readers do not.

## 5. Per-construct mapping, one contract, three middlewares

The evidence bar for WP-26 is one contract mapped to at least two middlewares with explicit preservation
**and** loss. Chosen contract: **`org.zarc_labs.oaif.collection.vehicle_semantics_02`**
(`collection/contracts/vehicle_semantics_02.json`), member
**`cabin_comfort_climate_and_thermal_zone_interfaces_oa_n13`** (feature `OA-N13`,
`collection/trace/vehicle_semantics.json`, OAIF#430, title "Cabin comfort, climate and thermal-zone
interfaces"), plus its companion `_event` member. It is the collection's only member whose
payload names a **zone** (`TOAN13Data.zone_id: Id`), so it is simultaneously the zonal and the
interaction-semantics anchor. Chain: member → `TOAN13Observation` (record, 10 fields) → `TOAN13Content`
(union, 2 variants) → `TOAN13Data` (record, 4 fields).

Shape and disposition tokens are the ones `oaif/sdk.py:57` defines (`EXACT`, `LOSSY`) plus
`sdk/*/manifest.json`'s `not_expressed` limb/reason pair. `target` names the middleware construct. Every
row is E2 or E0 as marked; none is E3.

```sh
python -c "import json;d=json.load(open('collection/contracts/vehicle_semantics_02.json',encoding='utf-8'));print(json.dumps([d['types']['TOAN13Observation'],d['types']['TOAN13Content'],d['types']['TOAN13Data']],indent=1))"
```

| Construct | Declared by | SOME/IP target | DDS target | Zenoh target | Disposition | Disclosed loss |
| --- | --- | --- | --- | --- | --- | --- |
| `uint32` (observation value) | scalar | payload octets, big-endian | `uint32` IDL field | payload `struct.pack("<I")` | EXACT (E2) | octet order differs: the SOME/IP leg is big-endian (tools/native_middleware.py:_someip_exchange), Zenoh little-endian (`:51`), DDS host-order — no OAIF field declares byte order, so the binding states it |
| `uint64` (`observed_at_ns`) | record field | no fixed-width field in the exercised header | not exercised | not exercised | **LOSSY / E0** | every slice carries exactly one `uint32` (`CAP-PRIMITIVE_AND_COMPOSITE_TYPES`); the timestamp has no exercised representation on any of the three |
| `rational` + `range` + `unit` (`Measure_Cel_Signed`, ±1e18, `Cel`) | scalar | none | none | none | **LOSSY / E0** | `CAP-UNITS_AND_RANGES`: "unit codes are lexical only … every model slice refuses a member unit"; an exact rational has no DDS/SOME/IP/Zenoh carrier in this repository |
| `text` + `max_bytes` (`Id` 240, `Label` 160) | scalar | none exercised | none exercised | key expression uses the contract `sha256` + member name only | **LOSSY / E0** | the byte bound survives as a checker rule, not as a wire bound; nothing in the three slices proves a receiver refuses an over-length string |
| `bytes` + `max_bytes` (`Digest`, 32) | scalar | none | none | none | **LOSSY / E0** | `sdk/*/manifest.json` maps it `EXACT` to a language type but no middleware slice transports one |
| `enum` with explicit codes (`ObservationQuality`, 5 values) | named type | `retcode` is 1 octet, semantically unrelated | not exercised | not exercised | **LOSSY / E0** | `CAP-ENUMERATIONS`: "the integer codes an enumeration needs on a wire belong to a separately defined binding and none in this tree carries one" |
| `union` variants (`available` / `unavailable`) | named type | `msg_type` distinguishes REQUEST/NOTIFICATION, not this union | union topic not exercised | two key expressions would be a modelling choice, not a derivation | **LOSSY / E0** | `CAP-UNIONS`: "the wire tag numbers a union needs are deliberately absent"; no OAIF field carries the discriminant |
| `record` field `required: true` (9 fields) | record field | 16-byte header + payload | one flat `IdlStruct` | one flat payload | EXACT-as-a-check (E2 for `uint32` only) | presence is total: a required field is always there, so this row proves nothing about optionality |
| `record` field `required: false` (`evidence_ref`) | record field | none | none | none | **LOSSY / E0** | measured: 230 of 2925 record fields are `required: false`; no exercised slice encodes a present/absent field, and `CAP-NULLABLE_AND_OPTIONAL_VALUES` records optional availability as **refused by every executable model slice** |
| member `availability: optional` (both members) | member | none | none | none | **NOT_EXPRESSED** | limb `availability`; reason: it is the collection's only optionality carrier (410/410 members) and every slice refuses it — see `sdk/*/manifest.json` `not_expressed` for the same disclosure shape |
| member `access: read` (property member) | member | REQUEST only; no field-level ACL | read-only attribute not exercised | no access control on a key expression | **LOSSY / E0** | `CAP-PROPERTIES`: "write access is refused by every slice"; the constant-valued `access` field is F-7's subject |
| `property` + companion `event` pair | two members | `someip_message_u32` exercises `msg_type=0` only | no event/topic pair exercised | one key expression carries both, so the pair collapses | **LOSSY / E1** | the `event` half is the loss: `TOAN13…_event` exists for the same type, and the SOME/IP leg never sends a NOTIFICATION |
| `profiles` (contract-level) | grammar limb | — | — | — | **NOT_EXPRESSED** | reason copied from `sdk/PYTHON/manifest.json`: "A profile is a declaration about deployment, not about a value type, so no target-language declaration holds it." |
| `facets.timing`, `facets.delivery` | grammar limb | no header field for either | **the natural carrier exists and is unexercised**: DDS reliability is a QoS policy; the slice's `scope` says "no QoS policy" | Zenoh has priorities/reliability; the slice says "no … QoS … semantics" | **NOT_EXPRESSED** | limb `facets`; reason from the same manifest: "No language type expresses them, so the SDK states the declared bounds it can carry and leaves the rest to the checker." The middleware analogue is identical: **OAIF's QoS vocabulary has carriers on all three targets and no carrier in this collection** |
| `facets.distribution` | grammar limb | — | — | — | **NOT_EXPRESSED** | same limb, same reason; see `fleet-clouddata-mapping.md` for the `scope` enumeration |
| interaction over a bounded sequence (`Labels`, `max_items: 128`) | named type | not exercised | not exercised | not exercised | **LOSSY / E0** | measured: `max_items` appears on **13 of 869** declared types and nowhere at member level; `CAP-ARRAYS_AND_BOUNDED_SEQUENCES`: "no executable slice carries one, so dynamic-length wire semantics remain unbound" |

**Net result for this contract:** 16 construct rows — 2 EXACT at E2 (row `uint32`, and the record-presence
row, which is exact only as a structural check and for its `uint32` field), 10 LOSSY (9 at E0, 1 at E1),
4 NOT_EXPRESSED.
That is the honest shape of the mapping today: the three middlewares preserve a `uint32` and a total
record layout, and lose the presence, optionality, cardinality, discriminant, unit, range and QoS
semantics that the contract declares. `CAP-MAPPING` states the general ceiling: "no mapping was executed
against a target, so the classification remains an authored claim, not a measured equivalence."

## 6. Bridge and gateway patterns

No bridge, gateway, translator or routing construct exists as data. Measured: `grep -ric "gateway"` over
collection/contracts/ matches only prose in `description` fields, and no key named gateway, bridge
or route appears in the used keyspace (root `description, format, id, members, types, version`; member
`access, availability, description, kind, type`; type `base, fields, items, kind, max_bytes, max_items,
range, unit, values, variants`). What exists instead:

- the architecture class `legacy_and_modern_networks` (`oaif/architecture.py:248`), whose own
  assumption is "The same interface crosses a gateway between network generations, so a seam here names
  both sides rather than assuming one transport reaches through";
- the `adaptation` facet limb (`schemas/interface.schema.json:1103`) with `mode ∈ {static, approved_only}`,
  `state_transfer ∈ {none, carry_forward, reinitialize, reconcile}`, `interruption`, `isolation ∈ {none,
  shared, process, partition}` and `revalidation` — a declaration-level vocabulary for what a gateway does
  to state;
- `examples/architectures/zonal_vehicle.yaml`, which places a `charging_interface` and a `roadside_unit`
  on `external_service` across a boundary.

`GSDV-20` in research/global-sdv-coverage-2026-12-18/dispositions.md records the gap plainly:
"OAIF2-017, OAIF2-011/035 composition … **No node/zone/gateway/failure-domain vocabulary exists**",
disposition `RECORDED_NEW_REQUIREMENT`. A gateway mapping row cannot be authored honestly until that
vocabulary has a carrier; proposing one now would be the fabrication this lane exists to avoid.

## 7. Non-claims

- No row here is a conformance, interoperability, production-readiness or certification claim.
- No `EXECUTABLE_SLICE` count is quoted as "73 qualified" — 70 `HOST_BINDING_ONLY` plus 3
  `ABSENCE_REFUTED` are different proofs and the wave brief's `73` merges them.
- `AUTOSAR-FO`, `DDS`, `ZENOH` and the rest are catalog rows in a register whose own `scope` says
  "No row implies production certification."
- Fast DDS, uProtocol payloads, S-CORE IPC, DDS-TSN and every bridge row are `NOT_OBTAINED`, not absent.
  `research/dds-tsn-mapping-note-2026-12-21.md` already refuses the DDS-TSN mapping for the same reason and
  additionally records that **"DDS-TOPS" does not exist and must never be cited**.
- `specification/references.md:22-23` holds OMG DDS and DDS-XTypes at `NOT_VERIFIED`; `:62` states that
  naming a body without an edition "would be worse than admitting the gap". This document follows it.
