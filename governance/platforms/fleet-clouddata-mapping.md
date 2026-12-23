# OAIF fleet and cloud-edge data mapping

Format: `oaif.platforms.fleet-clouddata-mapping/1.0.0`. Authored 2026-12-22 against baseline
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`, branch `recon/w2-f`, work package WP-30.

`status: DESIGN_ONLY` · `approval: NOT_GRANTED` · `flows_demonstrated: 0` · `vehicles_connected: 0`

## 1. What this document can and cannot deliver

WP-30's evidence bar asks for a **demonstrated in-vehicle → edge → cloud flow**. That is not achievable here,
and the reason is structural rather than a gap in effort: OAIF is a contract-only repository.
`governance/contract-only-scope.md` assigns "Hardware, drivers and execution engines" to "**No implementation
dependency** — ZARC or other providers" and "Simulation and physical behavior" to "ZARC-Studio or another
external laboratory"; every native slice binds to `127.0.0.1`, an in-process virtual bus or an in-process ASGI
transport (`bindings/README.md:167`); and the whole binding register holds `DEVICE_EXERCISED` **0** of 120.
A runtime flow cannot be demonstrated by a repository that has never run one.

What is delivered instead is the **contract-level declaration** for such a flow — real members, real fields,
the existing carriers — plus a plain statement that demonstrating it requires ZARC, which owns runtime under
§5. Where WP-30 names an external artifact, the status is one of `NOT_OBTAINED` / `SECONDARY_ONLY`, per the
wave's external-source rule.

## 2. External targets named by WP-30

| Target | Status | What the repository actually holds |
| --- | --- | --- |
| Eclipse SDV Fleet Management Blueprint | `NOT_OBTAINED` — no document was fetched or opened; `fleet` appears in the catalog only as free text in `FMS` and `OEMIF-COMMERCIAL-VEHICLE` scope prose, and there is no `FLEET` row id | acquisition role `BINDING_QUALIFICATION_OWNER`; blocker `EXTERNAL_SPECIFICATION_REQUIRED` |
| E2E vehicle-signals blueprint | `NOT_OBTAINED` — the token `e2e` occurs in `conformance/manifest.json`, `governance/register-overlay.json` and research notes as an unrelated hash/test string; no end-to-end signal blueprint artifact exists here. Note `AUTOSAR-CLASSIC`'s own `qualification` text asks for "signal/service types, SWC ports, deployment, timing and **E2E**" — an outstanding request, not a mapping | `RIGHTS_AND_LIAISON_OFFICER`; blocker `EXTERNAL_SPECIFICATION_REQUIRED` + `LICENSING_AUTHORIZATION_REQUIRED` |
| Eclipse uProtocol | row exists: `bindings/catalog.json:281`, `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`; its scope records seven of ten probed PyPI names not found and the three live names unusable, so "no stable uProtocol transport, message or attribute contract was exercised in-process and none is claimed". `specification/references.md:20` holds it at `NOT_VERIFIED` | `BINDING_QUALIFICATION_OWNER`; blocker `EXTERNAL_SPECIFICATION_REQUIRED` |
| COVESA VSS signal collection | **strongest external anchor in this lane**: `bindings/catalog.json:230`, `EXECUTABLE_SLICE` / `HOST_BINDING_ONLY` (E2), profile `vss_sensor_u32`, projection authored at `oaif/models.py:158`. Scope: "Exact restricted synthetic read-only uint32 vspec leaf/branch projection and round-trip assessment; no VSS toolchain, catalog import or full model qualification." `collection-4.0.0/standards-crosswalk.json` holds VSS at `conformance: NOT_ASSESSED`, `rights: NOT_RECORDED`, "unversioned public overview" | a versioned signal catalog edition + the VSS toolchain; `BINDING_QUALIFICATION_OWNER` |
| COVESA VISS / uServices | `bindings/catalog.json:247` and `:264`, both `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`, each with a measured probe sweep showing no reachable implementation | `BINDING_QUALIFICATION_OWNER` |
| JASPAR Yoriito vehicle API | `bindings/catalog.json:352`, `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` | `RIGHTS_AND_LIAISON_OFFICER` |
| Eclipse Kuksa | not a catalog row; tracked in `research/eclipse-platform-mapping-2026-12-21.md` as a survey-sourced WG project (vehicle data orchestration) — `SECONDARY_ONLY` | `BINDING_QUALIFICATION_OWNER` |
| Cloud back-end transfer | three real E2 slices: CloudEvents `bindings/catalog.json:142` (structured JSON 1.0 + loopback HTTP POST; "not broker delivery, deduplication or native SDK conformance"), MQTT `:928` ("MQTT 3.1.1 one **QoS 0** non-retained PUBLISH … no broker, CONNECT/session, subscriptions or QoS 1/2"), Parquet `:1268` (one-row single uint32 column) | `HARDWARE_LAB_OWNER` for anything beyond loopback |
| Fleet operator's regulatory obligation to collect fuel consumption, mileage and driver information | `SECONDARY_ONLY` — known from the owner's directive text. **No regulation is cited, numbered or paraphrased here.** `collection-4.0.0/standards-crosswalk.json` carries `UN155` and `UN156` at "edition and jurisdiction not verified", `conformance: NOT_ASSESSED`, `rights: NOT_RECORDED`, and no fuel-consumption, mileage or driver-data instrument | `RIGHTS_AND_LIAISON_OFFICER`; blocker `EXTERNAL_SPECIFICATION_REQUIRED` + `INDEPENDENT_ASSESSMENT_REQUIRED`. A jurisdictional determination is a human/regulatory act and is `AWAITING_OWNER_APPOINTMENT` |

## 3. Fleet and cloud material already in the normative collection

Searched before proposing, as required. These are real members with real fields; the fleet/cloud vocabulary
lives in **record fields**, not in grammar.

| Contract | Member (property + `_event`) | Payload fields | Reads as |
| --- | --- | --- | --- |
| `vehicle_lifecycle_03` | `offline_capable_fleet_lifecycle_management_za_n21` | `fleet_scope: Id`, `queued_records: uint32`, `last_sync_ns: Measure_ns_uint64`, `connectivity: State` | store-and-forward fleet sync |
| `vehicle_lifecycle_03` | `privacy_preserving_fleet_quality_analytics_za_n22` | `cohort_ref: Id`, `metric_name: Label`, `aggregate_count: uint32`, `privacy_review_ref: Id` | cohort aggregate with a privacy review pointer |
| `foundation_za_01` | `edge_cloud_coordination_and_privacy_preserving_intelligence_fut_wp_za_09` (FUT-WP-ZA-09, ZARC#1646) | `edge_profile: Id`, `cloud_profile: Id`, `privacy_assessment_ref: Id`, `coordination_status: State` | an edge↔cloud seam, named from both sides |
| `engineering_twin_04` | `fleet_software_rollout_simulation_st_n35` (ST-N35, ZARC-Studio#943) | `rollout_model_ref: Id`, `simulated_fleet_count: uint32`, `rollout_stage: Label`, `simulation_ref: Id` | fleet-scale rollout staged against a simulation |
| `vehicle_domain_02` | `fuel_and_emissions_system_measurements_vd_14` | `fuel_kind: Label`, `fuel_remaining_l: Measure_L_Nonnegative`, `emissions_measurement_ref: Id`, `diagnostic_status: State` | **fuel** quantity, not consumption rate |
| `vehicle_domain_01` | `vehicle_motion_and_odometry_observation_vd_08` | `coordinate_frame: Id`, `speed_mps`, `traveled_distance_m: Measure_m_Nonnegative`, `acceleration_mps2` | **mileage** as a nonnegative metre measure |
| `vehicle_semantics_02` | `driver_and_occupant_monitoring_data_contracts_oa_n14` (OA-N14, OAIF#427) | `occupant_zone: Label`, `assessment: State`, `confidence: Fraction`, `consent_ref: Id` | **driver information**, with a consent reference in the payload |
| `vehicle_domain_01` | `acoustic_warnings_and_driver_information_vd_07` | — | driver-facing output |

The `ecosystem_*` family (2 contracts, `ecosystem_01` 20 members / `ecosystem_02`) is the fleet-operator-facing
family: `software_defined_vehicle_passport_xr_n01`, `digital_vehicle_identity_throughout_lifecycle_xr_n03`,
`continuous_software_update_impact_analysis_xr_n07`, `distributed_supplier_engineering_collaboration_xr_n08`,
`regional_vehicle_market_applicability_engine_xr_n10`. Traces: `collection-4.0.0/trace/ecosystem.json`
(`XR-N01` … `XR-N15`, all `status: DRAFT`).

Three honest gaps inside these rows, before anyone maps them to a cloud:

1. **Fuel consumption is not declared.** `fuel_remaining_l` is a level in litres and
   `traveled_distance_m` is a distance. Neither is a rate, and no member declares a per-distance or per-time
   consumption quantity. A regulator-facing consumption figure would have to be *computed by a binding*, which
   puts the obligation's numeric basis outside OAIF — §5 territory.
2. **`consent_ref` and `privacy_review_ref` are opaque `Id`s.** They assert that a consent record exists
   somewhere; they carry no consent state, purpose, retention or jurisdiction field. `availability: optional`
   on all 410 members means the *member* can be absent, which is not the same as a withheld field: only 230 of
   2925 record fields are `required: false`. A privacy-suppression path therefore has no carrier except
   omission of the whole member, which is indistinguishable from "not measured".
3. **`connectivity` and `coordination_status` reuse the generic `State` enum** (`unknown, not_assessed,
   available, unavailable, degraded, accepted, rejected, pending`). "Offline" and "not yet asked" collapse onto
   the same token, which is precisely what a store-and-forward fleet contract must not do.

## 4. Candidate contracts, declared with existing carriers only

The instruction is right that instantiating an existing field is cheaper than adding one:
`$defs/facets.distribution` (`schemas/interface.schema.json:1061`) already enumerates
`scope ∈ {local, vehicle, edge, cloud, federated}` with `connectivity ∈ {connected, intermittent, offline}`,
`discovery ∈ {static, startup, dynamic}` and `partition ∈ {reject, local_fallback, store_forward}`, and the
limb is **fully validated in the checker** (`oaif/semantics.py`, `oaif/composition_dimensions.py`) and used by
zero normative contracts. Every candidate below therefore adds no field.

**C-1 `org.zarc_labs.oaif.candidate.fleet_telemetry_forwarding` (vehicle → edge).**
Members: the `za_n21` pair (§3) plus
`foundation_st_01`/`physical_lab_correlation_and_authorized_telemetry_fut_wp_st_05`, whose
`telemetry_manifest: Digest` is the nearest in-repo analogue of an authorized upload set. Facet declaration to
instantiate:
`distribution: {scope: vehicle, connectivity: intermittent, discovery: startup, partition: store_forward}`,
`delivery: {reliability: reliable, ordering: per_source, queue_depth: <bounded>, history: 1,
overflow: drop_oldest, deduplication: window}`. Shape precedent in-repo: `examples/iot_offline.yaml`
(`partition: store_forward`, `scope: edge`) and `examples/fleet_events.yaml`
(`reliability: reliable`, `ordering: per_source`, `queue_depth: 8`, `history: 1`, `overflow: drop_oldest`).
Losses to state in the candidate itself: `deduplication: window` has no exercised transport — the MQTT slice is
QoS 0 only (`bindings/catalog.json:928`) and CloudEvents is "not broker delivery, deduplication" (`:142`); the
`State`-enum ambiguity in §3.3 means `connectivity` cannot distinguish offline from unasked; `last_sync_ns` is
`uint64` and **no slice carries a uint64** (every executable slice is one `uint32`).

**C-2 `org.zarc_labs.oaif.candidate.cloud_edge_coordination` (edge → cloud / federated).**
Members: the `fut_wp_za_09` pair plus the `za_n22` pair.
`distribution: {scope: edge, connectivity: connected, discovery: static, partition: local_fallback}` with a
companion contract at `scope: cloud`, because `distribution.scope` is **single-valued per contract** and a
seam joins two places. Losses: no gateway or failure-domain vocabulary exists
(`GSDV-20`, "No node/zone/gateway/failure-domain vocabulary exists"); `privacy_assessment_ref` and
`privacy_review_ref` are unresolvable identifiers with no consent-state carrier; `architecture-coverage.json`
puts `cloud_connected_vehicle` at `ceiling: best_effort`, `boundary: external`, whose assumption already states
"no in-vehicle timing obligation may be discharged here" — so **any obligation C-2 declares above the seam is
refused by the checker, not by the cloud**.

**C-3 `org.zarc_labs.oaif.candidate.regulated_fleet_metrics` (fuel / mileage / driver data).**
Members: the `vd_14` pair, the `vd_08`-carrying motion member, the `oa_n14` pair.
`trust: {identity: mutual, integrity: true, confidentiality: true, audit: true, revocation: required,
policy_ref: <unresolved>}`, `distribution: {scope: federated}`. Losses, and they are the point of the row:
no consumption **rate** exists (§3.1); no jurisdiction, purpose-limitation, retention or erasure field exists;
`specification/references.md` holds no data-protection instrument at an edition; and the clause-level content of
any real fuel-consumption or driver-data regulation is `NOT_OBTAINED`. C-3 is therefore a **placeholder with a
named acquirer**, and it must not be admitted until §2's regulatory row closes.

For each candidate: `availability` remains the only optionality carrier (410/410 = `optional`), and `max_items`
remains the only cardinality carrier (13 of 869 types, all of them `Labels` with ceiling 128). There is no
member-level cardinality field. A fleet contract with "at most N signals per upload" cannot be written today.

## 5. Flow declaration versus flow demonstration

Declared, at contract level, from `examples/architectures/zonal_vehicle.yaml` (§3 of
`zonal-mapping-guide.md`): `zone_front`/`brake_ecu`/`camera_node` in-vehicle, `edge` (`edge_computing`)
hosting `roadside_unit` (`iot`) and `twin` (`digital_twin`), `cloud_link` (`cloud_connected_vehicle`,
`external_service`). That is a **topology statement the checker can refuse if it is incoherent** — for example,
a deployment that places a `cloud_connected_vehicle` component and also declares `disconnected_vehicle` is
rejected outright (`oaif/architecture.py:625-633`).

It is not a flow. Nothing crossed a network boundary between those three tiers; the review's own output ends
`runtime_behaviour: NOT_ASSESSED`. The demonstrated-flow evidence bar belongs to ZARC under §5 and to the
external qualification programme in `governance/external-qualification-plan.md`, whose named blockers include
`PHYSICAL_HARDWARE_REQUIRED` (7 rows) and `OEM_OR_SUPPLIER_ACCESS_REQUIRED` (`GSDV-32`, `GSDV-69`, `GSDV-71`).
This document records the declaration and stops.

## 6. Non-claims

No fleet, no cloud account, no broker and no vehicle was contacted. No VSS catalog version is asserted — the
crosswalk says "unversioned public overview". No uProtocol, Kuksa, VISS, FMS or Fleet Management Blueprint claim
is made; each is `NOT_OBTAINED` with a role. `qualification_state` for all 120 catalog rows is
`NOT_ASSESSED_BY_REFERENCE_TOOL`, so the E2 rows in §2 are not assessed either. No regulation is named,
numbered or summarized, and no compliance or certification is claimed. The candidate contracts in §4 are
declarations to be reviewed, not admitted: `binding admission is an owner-gated act`, as
`research/dds-tsn-mapping-note-2026-12-21.md` already states for the same reason.
