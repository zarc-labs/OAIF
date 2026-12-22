# OAIF zonal architecture mapping guide

Format: `oaif.platforms.zonal-mapping/1.0.0`. Authored 2026-12-22 against baseline
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`, branch `recon/w2-f`, work package WP-26 (companion to
`governance/platforms/middleware-capability-matrix.md`).

`status: DESIGN_ONLY` · `approval: NOT_GRANTED` · `devices_qualified: 0`

## 1. Scope and the one rule that governs it

Zonal E/E architecture means: a small number of high-performance compute nodes, several zone controllers
that own the I/O for a physical region of the vehicle, an Ethernet backbone between them, and messaging
that crosses zone boundaries. This guide maps OAIF's **declarations** onto those four constructs. It does
not say OAIF runs in a zonal vehicle.

The rule: OAIF describes interfaces. `oaif/architecture.py:1-20` says it in its own words — "OAIF
describes interfaces, so this module does not claim that a vehicle runs anything", "Every class here is an
author declaration: no row is a measurement of a real ECU, hypervisor, scheduler or cloud service", and
"A class is admitted as a *describable* architecture, never as a supported or certified platform."
`governance/architecture-coverage.json` carries that into data: 29 rows, **every one** `state: MODELLED`,
`devices_cited: 0`, `interfaces_exercised: 0`, file-level `status: CANDIDATE_DESIGN_ONLY` and
`approval: NOT_GRANTED`.

## 2. The zonal vocabulary already in the collection (checked before inventing any)

WP-26 asked for zone, zonal, ethernet, backbone. Searched first, as required:

```sh
grep -rn -E "zonal_profile|zone_count|zone_id" collection-4.0.0/contracts/
grep -rin -E "backbone" collection-4.0.0/ contracts/ schemas/ oaif/  # 1 hit: bindings/catalog.json TSN row scope text
```

The keys are real, and they are **record fields inside type definitions**, not members and not grammar
fields. All four are reachable from a member through the standard `Observation → Content (union) → Data`
chain:

| Key | Type | Contract / member | Feature | Declared as |
| --- | --- | --- | --- | --- |
| `zonal_profile` | `Id` (`text`, `max_bytes: 240`) | `foundation_za_02` / `legacy_and_zonal_coexistence_with_staged_integration_fut_wp_za_12` | FUT-WP-ZA-12 (ZARC#1652) | free-form identifier |
| `legacy_profile` | `Label` (`text`, `max_bytes: 160`) | same member | same | free-form identifier |
| `compatibility` | `State` (enum, 8 values) | same member | same | `unknown / not_assessed / available / unavailable / degraded / accepted / rejected / pending` |
| `zone_count` | `uint32` | `engineering_twin_02` / `whole_vehicle_climate_and_thermal_simulation_st_n13` | ST-N13 (ZARC-Studio#914) | count, unbounded |
| `zone_id` | `Id` | `vehicle_semantics_02` / `cabin_comfort_climate_and_thermal_zone_interfaces_oa_n13` | OA-N13 (OAIF#430) | free-form identifier |
| `zone_id` | `Id` | `vehicle_domain_03` / `cabin_air_quality_and_defogging_observation_vd_19` | VD-19 (OAIF#467) | free-form identifier |
| `defog_status` | `State` | `vehicle_domain_03` / same | same | same enum |

**What this does and does not establish.** A zone is named, not modelled. `zone_id` is an opaque `Id`; there
is no zone type, no zone membership, no zone-to-controller binding, no gateway, no failure domain.
`GSDV-20 Distributed/domain/zonal topology` in
`research/global-sdv-coverage-2026-12-18/dispositions.md` states exactly this — "No node/zone/gateway/failure-domain
vocabulary exists", disposition `RECORDED_NEW_REQUIREMENT`. `governance/architecture-coverage.json` does
carry `zonal_controller`, `automotive_hpc` and `central_vehicle_computer` as *classes*, but they live in the
architecture-deployment document shape, not in the contract shape, and nothing joins a `zone_id` string in a
contract to a `zonal_controller` component in a deployment. Naming that missing join is this guide's main
deliverable.

One further honest observation: availability is declared **twice, by two unrelated mechanisms** — member
`availability: optional` (410 of 410 members) and the payload enum `State.available / .unavailable`. No
rule in `oaif/contract.py` correlates them. A zonal reader that suppresses an unavailable member and a zonal
reader that forwards `State: "unavailable"` produce different vehicles from the same contract.

## 3. The four zonal constructs, mapped

### 3.1 Automotive HPC

Carrier exists, in code: `oaif/architecture.py:118` `automotive_hpc` — `substrate ∈ {posix,
virtual_machine, accelerator_offload, hypervisor_partition}`, `ceiling: "soft"`, `boundary: "in_vehicle"`,
`hosts: ()` (nothing may be nested inside it), assumption "High throughput with accelerators; an
accelerator offload never shortens a deadline, it only moves work that already had one."

Mapping to contract semantics: the HPC's `soft` ceiling is the strictest timing class it may carry without a
stated reservation, read against `TIMING_ORDER` derived from the schema (`oaif/architecture.py:39`).
`oaif/architecture.py:596-601` refuses any component whose pinned contract declares a *stricter* timing
class than its class ceiling, unless the component states a `reservation`.

Loss: **the refusal cannot fire for the normative collection.** `review()` reads obligations through
`_facet_sets()` (`oaif/architecture.py:442`), which reads `facets` from the document and from each member —
and `facets` appears 0 times as a structural key in all 25 contracts. So today the HPC ceiling rule has no
input from the normative collection; it fires only on `examples/*.yaml`, which are illustrative. Recording
that as a limitation is the deliverable, not a workaround.

Related slices, all E2 `HOST_BINDING_ONLY`: `cuda_host_bindings_u32`, `rocm_host_bindings_u32` — and note the
latter is `ABSENCE_REFUTED` (`bindings/catalog.json:1404`), which by `schemas/binding-catalog.schema.json:68`
means the recorded proof is a refusal that "would turn red exactly where that runtime IS installed" and
"refutes that a device was reached". HPC acceleration is therefore **E2a at best, E3 never**.

### 3.2 Zonal controller

Carrier exists, in code: `oaif/architecture.py:98` `zonal_controller` — `substrate ∈ {rtos, posix,
microkernel, hypervisor_partition}`, `ceiling: "hard"`, `hosts: ("central_vehicle_computer",
"automotive_hpc")`, assumption: "Zone-local I/O and actuation with a central computer above it; an interface
placed here is expected to survive losing that uplink."

Two consequences OAIF can state and one it cannot:

- It can state that a hard obligation is admissible on a zone controller and **not** on the HPC above it
  without a reservation. That is a real, checkable rule (`oaif/architecture.py:593`).
- It can state the uplink-loss obligation *as data*: `adaptation.state_transfer ∈ {none, carry_forward,
  reinitialize, reconcile}` (`schemas/interface.schema.json:1100`) and `distribution.partition ∈ {reject,
  local_fallback, store_forward}` (`:1060`) are the only fields that mean "the uplink went away".
  `examples/adaptive_provider.yaml` is the one in-repo document that sets `partition: local_fallback` with
  `adaptation.mode: approved_only` — illustrative, not normative.
- It **cannot** state "survive losing that uplink" as anything checkable. `oaif/architecture.py:105-106`
  puts that sentence in `assumption`, which is prose. There is no dependency-loss propagation: `GSDV-12`
  records "A declared-vs-effective-readiness clause and dependency-loss propagation" as outstanding.

### 3.3 Ethernet backbone

No contract-level backbone construct exists. `backbone` appears once in the repository — inside the TSN
row's `scope` text at `bindings/catalog.json:613`, describing an 802.1ah *provider backbone tag* in a
scapy frame model, which is a VLAN-architecture field and not an OAIF declaration.

What the collection does have is the `tsn_8021q_frame_u32`, `ptp_v2_timing_u32` and
`ethernet_local_abi_u32` slices, all E2, and each one's `scope` names its own ceiling:

- TSN (`:613`): priority code point, drop-preferred, VLAN IDs, 802.1Q/802.1ad/802.1ah tag layouts and
  802.1AB TLVs encode and dissect. "No switch, bridge, port queue, scheduler, shaping or policing
  behaviour, hardware or software timestamping, gPTP grandmaster election, 802.1AS neighbour, stream
  reservation, frame preemption, cable, interface or link is exercised, and no time-critical semantic is
  claimed for the encoded priority value."
- PTP (`:630`): Sync / Follow Up / Announce encode-dissect and UDP carriage on event port 319. "No clock
  domain, grandmaster election, servo behaviour, hardware or software timestamping on a real interface …
  is exercised."
- Automotive Ethernet (`:596`): a local header fixture. "No frame transmission, automotive PHY, AVB or TSN."

Mapping verdict for the backbone: the **only** OAIF field a backbone could carry a claim through is
`timing.class`, and §4 of `middleware-capability-matrix.md` shows no normative member sets it. A zonal
Ethernet backbone therefore has no OAIF-declared timing obligation to preserve. `GSDV-19` keeps this row
open at `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;PHYSICAL_HARDWARE_REQUIRED]` —
it needs licensed IEEE editions **and a TSN-capable test network**, and the note explicitly says "never a
simulated pass".

### 3.4 Inter-zone messaging

The candidate carriers, with what each actually preserves:

| OAIF carrier | Inter-zone meaning it can carry | Loss |
| --- | --- | --- |
| `member.kind = event` + companion `*_event` member (205 pairs) | "this changed", which is what a zone seam publishes | no subscription, no filtering, no snapshot-vs-delta — `GSDV-15` records all four absent |
| `delivery.reliability` / `ordering` / `history` / `queue_depth` | the two zones' agreement on loss and staleness | 0 of 25 contracts declare it |
| `timing.deadline_ns`, `freshness_ns`, `on_miss` | end-to-end budget across a seam | 0 declare it; `GSDV-06` records "No epoch, resolution, uncertainty or holdover field" |
| `field.required` (2695 true / 230 false of 2925 fields) | which zone data is mandatory at a seam | preserved as a checker rule only; no exercised slice encodes field presence |
| `distribution.scope ∈ {local, vehicle, edge, cloud, federated}` | which side of the vehicle the observation belongs to | a single value per contract — it cannot name *both* zones a seam joins; there is no per-zone scope |
| `contracts/…` identity + `interop.py` offer/requirement matching | two zones agreeing on one contract version | `CAP-CAPABILITY_DISCOVERY`: "no discovery protocol was joined to that ruling and advertisements stay untrusted inputs, never authority" |

The structural blocker for inter-zone messaging is that **`distribution.scope` is one-valued**. A zone seam
is by definition a pair of places; OAIF has one field for a place. Any honest mapping says the seam is
modelled as two contracts, not one, and that nothing in the grammar prevents two contracts from disagreeing.

## 4. The worked zonal layout that already exists

`examples/architectures/zonal_vehicle.yaml` is a whole-vehicle zonal deployment written for
`python -m oaif architecture-review`, and the suite reads it rather than describes it:
`tests/test_architecture.py:337` (`class ShippedDeployment`) loads it with its two pinned contracts and calls
`review()` on it. Its file header states "It is a statement of assumptions, not a supported platform: nothing
here has run". It places, in one document:

`zone_front` (`zonal_controller` on `hypervisor_partition`) hosting `brake_ecu` (`distributed_ecu`/`rtos`,
pinning contract digest `914de337…` = `examples/embedded_speed.yaml`), `camera_node`
(`distributed_ecu`/`bare_metal`) and `infotainment_net` (`legacy_and_modern_networks`/`rtos`);
`hpc` (`automotive_hpc`/`posix`) hosting `perception` (`container`); `central`
(`central_vehicle_computer`/`virtual_machine`) hosting `body_services` (`posix`); `edge`
(`edge_computing`/`container`) hosting `roadside_unit` (`iot`) and `twin` (`digital_twin`, pinning
`593bdcea…` = `examples/simulator.yaml`, **with** a `reservation`); plus `cloud_link`
(`cloud_connected_vehicle`/`external_service`).

That is the shape a zonal mapping row needs — a nesting graph, a substrate per component, a ceiling per
class, and one component that carries an obligation the class does not and says so. It is one file, in
`examples/`, for a synthetic pair of contracts. It is not the normative collection, and under C-6 a citation
to `examples/…` is silently unchecked by `tests/test_architecture_inventory.py:42-43`.

## 5. What a future zonal row must state before it can be admitted

1. A zone identity carrier distinct from `Id` — with a rule tying `zone_id` to a
   `zonal_controller` component name, so §2's missing join closes.
2. A gateway/failure-domain class, per `GSDV-20`'s `RECORDED_NEW_REQUIREMENT`.
3. Which of `State` (payload enum) and `availability` (member field) is authoritative when they disagree,
   with the other deprecated or derived.
4. The edition and rights position for every IEEE 802.1, 802.1AS/1588 and OPEN Alliance artifact it cites.
   `specification/references.md:62` already refuses to name a body without an edition; `SECONDARY_ONLY` is
   the strongest status any of those standards has in this repository.
5. An evidence level from `schemas/binding-catalog.schema.json:63-68`. Nothing in this guide is above E2,
   and the backbone claims in §3.3 are frame-model exercises that never crossed a link.

## 6. Non-claims

No topology here was run, measured, simulated against hardware, or reviewed. `architecture-review` on
`examples/architectures/zonal_vehicle.yaml` reports `deployment_conformance: NOT_ASSESSED`,
`runtime_behaviour: NOT_ASSESSED`, `approval: NOT_GRANTED` (`oaif/architecture.py:654-656`). This guide
repeats those three values rather than paraphrasing them, and adds no claim of its own.
