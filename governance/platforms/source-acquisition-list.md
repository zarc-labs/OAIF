# Lane W2-F source acquisition list

Format: `oaif.platforms.source-acquisition/1.0.0`. Authored 2026-12-22 against baseline
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`, branch `recon/w2-f`. Covers WP-24, WP-26, WP-29, WP-30.

This is the lane's honesty ledger: everything its four documents would need in order to say more than they
say. Nothing here is a claim that the item does not exist — several rows record measurements made from this
host, which state reachability and nothing else. Each `NOT_OBTAINED` is one line to fill: set `status` and add
`obtained_at`, and the dependent rows in the four documents become writable.

`approval: NOT_GRANTED` · `external_items_recorded: 30` · `in_repo_items_recorded: 7` · `items_obtained: 0` · `person_slots: VACANT`

## 1. Roles, and what they are not

Acquisition roles are lane-local labels, not the ownership register. The authoritative role definitions are
W2-A's (`governance/authority-model.md`, `governance/tool-qualification.md`) and W2-D's
(governance/ownership/); where those define different names, theirs win and this file is a pointer update.
No person is named anywhere in this list. `AWAITING_OWNER_APPOINTMENT` marks an item whose completion requires
a human act this repository cannot take. Blocker classes are the existing tokens from
`governance/external-qualification-plan.md:19-30` (`EXTERNAL_SPECIFICATION_REQUIRED`,
`LICENSING_AUTHORIZATION_REQUIRED`, `PHYSICAL_HARDWARE_REQUIRED`, `INDEPENDENT_ASSESSMENT_REQUIRED`,
`OEM_OR_SUPPLIER_ACCESS_REQUIRED`).

## 2. Licensed specification documents

| ID | Item | Needed for | Unblocks | Blocker | Role | Status |
| --- | --- | --- | --- | --- | --- | --- |
| `EXT-SPEC-SOMEIP` | AUTOSAR FO PRS SOME/IP + SOME/IP-SD, edition-identified | `middleware-capability-matrix.md` §3 SOME/IP row, §5 union/event rows | a SOME/IP row above "header encode/dissect"; eventgroup, `TpPeriodic`, SD offer/find/subscribe lifetimes | `EXTERNAL_SPECIFICATION_REQUIRED` + `LICENSING_AUTHORIZATION_REQUIRED` | `RIGHTS_AND_LIAISON_OFFICER` | `NOT_OBTAINED`. Nearest anchor: `collection/standards-crosswalk.json` `SOMEIP` → `…/R25-11/FO/AUTOSAWAR…` path recorded as "R25-11 public document", `conformance: NOT_ASSESSED`, `rights: NOT_RECORDED` — the document itself was not opened |
| `EXT-SPEC-DDS` | OMG DDS + DDS-XTypes + RTPS, pinned editions (`XTypes` 1.3 formal / 1.4 beta per crosswalk) | §3 DDS rows; the QoS policy table | mapping `delivery.reliability`/`ordering`/`history`/`ownership` to real QoS policies | both of the above | `RIGHTS_AND_LIAISON_OFFICER` | `NOT_OBTAINED`; `specification/references.md:22-23` both `NOT_VERIFIED` |
| `EXT-SPEC-DDSTSN` | OMG DDS-TSN v1.0 (2023) | `middleware-capability-matrix.md` §4, §6 | the DDS↔TSN binding space, gap AB-07 | both | `RIGHTS_AND_LIAISON_OFFICER` | `NOT_OBTAINED` — `research/dds-tsn-mapping-note-2026-12-21.md:14-21` records 0 catalog hits, "edition details beyond v1.0 (2023) are UNVERIFIED", and that **"DDS-TOPS" does not exist and must never be cited** |
| `EXT-SPEC-IEEE8021` | IEEE 802.1Q / 802.1AS / 802.1AB and IEEE 1588 editions | `zonal-mapping-guide.md` §3.3 | a backbone timing claim; `GSDV-19` closure | `EXTERNAL_SPECIFICATION_REQUIRED` + `PHYSICAL_HARDWARE_REQUIRED` | `HARDWARE_LAB_OWNER` | `NOT_OBTAINED`; `standards-crosswalk.json` `PTP` = "public overview; specific edition not verified" |
| `EXT-SPEC-CAPI` | AUTOSAR CommonAPI C++ runtime + Franca IDL spec, edition-identified | `executable-standards-policy.md` §2, §4, §6 | the A5 authority rank tier for CAPI; a real disagreement instance | both of the above | `RIGHTS_AND_LIAISON_OFFICER` | `NOT_OBTAINED`; `bindings/catalog.json:334` `qualification` asks for exactly this artifact |
| `EXT-SPEC-ADAPTIVE` | AUTOSAR Adaptive Foundation release with machine-readable ARA APIs and method/field binding tables | `platform-capability-matrix.md` §3, §5 | the Adaptive column; ARA-API→member mapping | both | `RIGHTS_AND_LIAISON_OFFICER` | `NOT_OBTAINED`; `bindings/catalog.json:177` states publisher licence is "INFORMATION ONLY" and "no determination is recorded on the terms a partnership or licence would grant" |
| `EXT-SPEC-CLASSIC` | AUTOSAR Classic ARXML schema set, release-pinned | `platform-capability-matrix.md` §3 | an ARXML import row; E2E protection semantics | both | `RIGHTS_AND_LIAISON_OFFICER` | `NOT_OBTAINED`; `bindings/catalog.json:159`; `specification/references.md:17` warns the portal is "rolling", so "an admitted binding must pin a release rather than this entry point" |
| `EXT-SPEC-SCORE` | Eclipse S-CORE 1.x baseline: Baselibs, deterministic IPC, orchestration, persistency interfaces | `executable-standards-policy.md` §2; `platform-capability-matrix.md` §3 | a S-CORE IPC→facet mapping; the "deterministic IPC" comparison OAIF currently cannot make | `EXTERNAL_SPECIFICATION_REQUIRED` | `BINDING_QUALIFICATION_OWNER` | `NOT_OBTAINED`; `research/eclipse-platform-mapping-2026-12-21.md` sources S-CORE 1.0 (2026) from a survey, not a primary read |
| `EXT-SPEC-SOAFEE` | A bindable SOAFEE interface baseline + deployment descriptor schema | `executable-standards-policy.md` §2; `fleet-clouddata-mapping.md` §4 | car↔cloud continuity declarations; C-2's edge/cloud seam | both | `RIGHTS_AND_LIAISON_OFFICER` | `NOT_OBTAINED`; measured in `research/soafee-deployment-interface-scoping-2026-12-21.md:62-64` (org 404, user with 0 public repos, 22 third-party search results) |
| `EXT-SPEC-AADK` | Autoware Open AD Kit / SOAFEE blueprint artifacts and their rights terms | `executable-standards-policy.md` §2 | the "first SOAFEE blueprint" claim | both | `BINDING_QUALIFICATION_OWNER` | `NOT_OBTAINED`; only in-repo occurrence is a GitHub search-hit description at `research/soafee-deployment-interface-scoping-2026-12-21.md:64` |
| `EXT-SPEC-UPROTOCOL` | Eclipse uProtocol specification: addressing, message attributes, transports | `middleware-capability-matrix.md` §3; `fleet-clouddata-mapping.md` §2 | a uProtocol column above E0 | `EXTERNAL_SPECIFICATION_REQUIRED` | `BINDING_QUALIFICATION_OWNER` | `NOT_OBTAINED`; `bindings/catalog.json:281` probe sweep found no usable implementation |
| `EXT-SPEC-VSS` | A versioned COVESA VSS release: the signal catalog and its toolchain | `fleet-clouddata-mapping.md` §2, §3 | any "VSS signal collection" statement; unit and datatype alignment | `EXTERNAL_SPECIFICATION_REQUIRED` | `BINDING_QUALIFICATION_OWNER` | `NOT_OBTAINED`; `standards-crosswalk.json` `VSS` = "unversioned public overview"; `bindings/catalog.json:230` slice excludes "VSS toolchain, catalog import or full model qualification" |
| `EXT-SPEC-VISS` | COVESA VISS server/client spec and a reachable implementation | `fleet-clouddata-mapping.md` §2 | an access-policy (read/subscribe/write) comparison — the one place OAIF's constant `access: read` would be tested | both | `BINDING_QUALIFICATION_OWNER` | `NOT_OBTAINED`; `bindings/catalog.json:247` |
| `EXT-SPEC-YORIITO` | JASPAR Yoriito vehicle API edition | `fleet-clouddata-mapping.md` §2 | a national vehicle-API counterpart row | both | `RIGHTS_AND_LIAISON_OFFICER` | `NOT_OBTAINED`; `bindings/catalog.json:352` |
| `EXT-SPEC-FLEETBP` | Eclipse SDV Fleet Management Blueprint | `fleet-clouddata-mapping.md` §2 | C-1/C-3 fleet shapes grounded in a real blueprint instead of inferred | both | `BINDING_QUALIFICATION_OWNER` | `NOT_OBTAINED`; **no catalog row and no repository mention exists** — the name arrives only via the owner's directive, so it is `SECONDARY_ONLY` |
| `EXT-SPEC-E2E` | The vehicle-signals "E2E" blueprint WP-30 names, and AUTOSAR E2E protection (SOME/IP and CAN variants) | `fleet-clouddata-mapping.md` §2 | end-to-end signal integrity claims | both | `RIGHTS_AND_LIAISON_OFFICER` | `NOT_OBTAINED`; the only `E2E` occurrence is a *request* inside `bindings/catalog.json:159`'s `qualification` text |
| `EXT-SPEC-FMS` | FMS standard SPN/PGN tables for a named revision | `fleet-clouddata-mapping.md` §3 | heavy-vehicle fleet metrics | both | `RIGHTS_AND_LIAISON_OFFICER` | `NOT_OBTAINED`; `bindings/catalog.json:561` records the publisher conditions access on a per-standard registration "that was not performed here" |
| `EXT-SPEC-REG-FCD` | The fuel-consumption / odometer / driver-data collection instrument a fleet operator is subject to, at a named jurisdiction and edition | `fleet-clouddata-mapping.md` §2, §4 (C-3) | turning C-3 from a placeholder into a regulation-mapped contract | both + `INDEPENDENT_ASSESSMENT_REQUIRED` | `RIGHTS_AND_LIAISON_OFFICER`, then `AWAITING_OWNER_APPOINTMENT` | `NOT_OBTAINED`, and deliberately **not named**: no regulation is cited anywhere in this lane. `standards-crosswalk.json` has `UN155`/`UN156` at "edition and jurisdiction not verified" and no fuel/mileage/driver instrument |
| `EXT-SPEC-KS` | GB 44495-2024 / GB 44496-2024 clause text (directive-named; not opened here) | `fleet-clouddata-mapping.md` §4 trust fields | jurisdictional trust/consent carriers | both | `RIGHTS_AND_LIAISON_OFFICER` | `NOT_OBTAINED` — `bindings/catalog.json:1761` is the repository's own precedent for refusing to author a grammar on unopened national standards |

## 3. Installed stacks, runtimes and hardware

| ID | Item | Needed for | Unblocks | Blocker | Role | Status |
| --- | --- | --- | --- | --- | --- | --- |
| `STACK-FASTDDS` | eProsima Fast DDS (plus a `bindings/catalog.json` row) | `middleware-capability-matrix.md` §3 second-DDS-vendor column | RTPS wire interop between two vendors; the DDS row's own `qualification` | `EXTERNAL_SPECIFICATION_REQUIRED` | `BINDING_QUALIFICATION_OWNER` | `NOT_OBTAINED` — 0 hits for `fast`/`fastrtps` in the catalog; only CycloneDDS 11.1.1 is pinned (`bindings/README.md:79`) |
| `STACK-VSOMEIP` | vsomeip or an equivalent SOME/IP stack with SD | same §3 SOME/IP row | offer/find/subscribe and event notifications as E2 evidence | `EXTERNAL_SPECIFICATION_REQUIRED` | `BINDING_QUALIFICATION_OWNER` | `NOT_OBTAINED`; `bindings/catalog.json:298` measured `someipx`, `vsomeip`, `python-someip`, `ipc4all` as not-found |
| `STACK-DDSQOS` | A DDS deployment where QoS policies are actually varied | §4 reliability row | turning `delivery.*` from an unused grammar limb into a measured mapping | `PHYSICAL_HARDWARE_REQUIRED` | `HARDWARE_LAB_OWNER` | `NOT_OBTAINED`; `governance/verification.md:411` states none of the seven SDK-stack slices exercises "QoS variation, subscriptions, …" (cell pointer re-derived 2026-12-24 from `:341` and again from `:403` at `03167fa`, which the verdict rows pushed down; the same command as `governance/platforms/middleware-capability-matrix.md:119` names answers it) |
| `STACK-ZENOHROUTER` | Multi-host Zenoh router deployment | §3 Zenoh row | clustering, query/get, interest and QoS semantics | `PHYSICAL_HARDWARE_REQUIRED` | `HARDWARE_LAB_OWNER` | `NOT_OBTAINED`; `bindings/catalog.json:823` scope excludes them by name |
| `STACK-COMMONAPI` | CommonAPI C++ runtime + generator + a transport binding | `executable-standards-policy.md` §6 | a real CAPI↔OAIF disagreement instance | `EXTERNAL_SPECIFICATION_REQUIRED` | `BINDING_QUALIFICATION_OWNER` | `NOT_OBTAINED` |
| `STACK-SCORE` | An Eclipse S-CORE installation (and a non-name-collision `score` package) | `platform-capability-matrix.md` §3 | a S-CORE IPC/API row | both | `BINDING_QUALIFICATION_OWNER` | `NOT_OBTAINED`; the live PyPI name `score` at 0.0.1a0 declares "not open source" |
| `STACK-ANDROID` | Android SDK/NDK with `aidl`, plus a VHAL emulator or device | `platform-capability-matrix.md` §3, §5 | the AAOS column; VHAL property→member mapping | `OEM_OR_SUPPLIER_ACCESS_REQUIRED` | `BINDING_QUALIFICATION_OWNER` | `NOT_OBTAINED`; `bindings/catalog.json:388` measured `command -v aidl` exit 1 and "no Android SDK or NDK" |
| `STACK-QNX` | QNX SDP with documented licence position | `platform-capability-matrix.md` §3 | the QNX column; `microkernel` substrate evidence beyond an author declaration | both | `RIGHTS_AND_LIAISON_OFFICER` | `NOT_OBTAINED` |
| `STACK-ADAPTIVE` | An AUTOSAR Adaptive runtime (ARA) build on a target | `platform-capability-matrix.md` §3, §5 | the Adaptive column | both | `HARDWARE_LAB_OWNER` | `NOT_OBTAINED` |
| `STACK-TSN` | A TSN-capable test network: managed switch, gPTP, measurable latency and jitter | `zonal-mapping-guide.md` §3.3 | every backbone and inter-zone timing row | `PHYSICAL_HARDWARE_REQUIRED` | `HARDWARE_LAB_OWNER` | `NOT_OBTAINED`; `GSDV-19` and `GSDV-21` both blocked on it, and the DDS-TSN note states such obligations are "hardware-dependent; never a simulated pass" |
| `STACK-INDEP-PEER` | An implementation written outside this repository | `executable-standards-policy.md` §5 (G4) | `CAP-ROUND_TRIP_VERIFICATION` / `CAP-INDEPENDENT_INTEROPERABILITY_TESTS` — both currently admit the peers are in-repo | `INDEPENDENT_ASSESSMENT_REQUIRED` | `BINDING_QUALIFICATION_OWNER` | `NOT_OBTAINED` |

## 4. In-repo work this list does not need an external item for

Recorded separately so the wave lead can tell "waiting on a document" from "waiting on us".

| ID | Item | Unblocks | Owner |
| --- | --- | --- | --- |
| `INT-FASTDDS-ROW` | a `FASTDDS` catalog entry (currently absent) | `middleware-capability-matrix.md` §3 column | W2-G/owner admission; `AWAITING_OWNER_APPOINTMENT` |
| `INT-SDK-SOURCE` | `oaif/sdk.py:54` `SOURCE_CONTRACT` still points at `examples/structured_data.yaml`; 0 of 13 manifests reference the collection | the G2 gate in `executable-standards-policy.md` §5; fork F-2 | F-2 owner decision |
| `INT-FACET-CARRIER` | 0 of 25 normative contracts declare `facets`; `max_items` on 13 of 869 types; `availability` `optional` on 410 of 410 | every QoS, optionality and cardinality row in §4, §5 and `platform-capability-matrix.md` §4 | W2-B grammar decision; not this lane's authority |
| `INT-ZONE-JOIN` | no rule ties a contract `zone_id`/`zone_count`/`zonal_profile` field to a `zonal_controller` component in a deployment | `zonal-mapping-guide.md` §2, §5.1 | W2-B/W2-E; `GSDV-20` is `RECORDED_NEW_REQUIREMENT` |
| `INT-PRIORITY-CARRIER` | no priority field exists in `$defs/facets` or anywhere in oaif/ | §4 "Priority handling"; the `rtos` class assumption | grammar change; owner decision |
| `INT-CITATION-PREFIXES` | `tests/test_architecture_inventory.py:42-43` `CITATION` allowlist omits `sdk/`, examples/, grammar/, docs/, tck/, extensions/, so citations to those roots are **silently unchecked** | verifiability of every `examples/…` and `sdk/…` citation in this lane | logged for wave 3, per the brief's C-6 |
| `INT-CHECKS` | the intended assertions in §5 below | wave-3 check integration | `CHECK_NOT_IMPLEMENTED` for all of them |

## 5. Intended checks this lane requests (none implemented in wave 2)

`CHECK_NOT_IMPLEMENTED` — the exact assertion each document wants, and the existing `OAIF2-*` row it would
join, per the brief's constraint C-1. No test file was written and no requirement row is proposed.

1. Every matrix row's `evidence_level` ∈ `{E0, E1, E2, E2a}` and no row anywhere in governance/platforms/
   contains the token `DEVICE_EXERCISED` except in the sentence stating the count is 0. Joins
   **OAIF2-088** ("keep every architecture coverage claim at the level its evidence supports") and the
   evidence-class half of **OAIF2-105**.
2. Every external assertion in `governance/platforms/*.md` carries `OBTAINED_AT=`, `NOT_OBTAINED` or
   `SECONDARY_ONLY`, and each `NOT_OBTAINED` names a non-empty acquiring role. Joins **OAIF2-029** (external
   standards evaluation, licensing and provenance), **OAIF2-036** (the catalog distinguishes implemented slices
   from untested targets) and the provenance-pin half of **OAIF2-081**.
3. Counts stated in `governance/platforms/*.md` re-derive from the commands printed beside them:
   120 catalog entries; `HOST_BINDING_ONLY` 70 / `NO_SLICE_RECORDED` 47 / `ABSENCE_REFUTED` 3; 50
   `NATIVE_SLICES`; 25 contracts / 410 members / 869 types; `max_items` on 13 types; `availability`
   `optional` 410/410; 13/13 manifests `GENERATED_NOT_COMPILED`; 0 files under `sdk/` naming a collection
   contract; 30 external items in §2–§3 above, all `NOT_OBTAINED`. Joins **OAIF2-069** (a register states
   measured reach, not aspiration) and the totals half of **OAIF2-036**
   (`test_catalog_totals_and_planned_wording`).

## 6. Non-claims

This list is not a plan, a schedule, an approval or a commitment by anyone. `items_obtained: 0` is the
measured state at this baseline. Every HTTP or PyPI figure quoted above is a `2026-12-20`/`2026-12-21`
measurement inherited from the catalog and the research records, restated with its anchor rather than
re-run here; it says what was reachable from that host and nothing about the artifact's existence, quality or
rights. No item is marked as assigned to a person.
