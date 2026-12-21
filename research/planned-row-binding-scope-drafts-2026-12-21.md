# Binding-scope drafts for seven planned rows (VHAL, FMS, JASPAR, AIDL, Rust FFI, LoRaWAN, LwM2M) — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT tracking record**, authored 2026-12-21 in branch `gap/issue-350-vhal-fms-jaspar-iot`
at `9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main at branch creation). Filed as OAIF
issue #350 ("vehicle_data + component + iot planned rows: VHAL, FMS, JASPAR, AIDL, Rust FFI,
LoRaWAN, LwM2M"). All seven catalog rows below are `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` at
that revision. This record changes no catalog state, admits no row, and claims no qualification,
conformance, adoption, runtime integration or deployment. Every slice design in this file is a
**DRAFT** pending owner admission; none of them is an admission, a mapping decision or a normative
act. `YORIITO` is recorded externally blocked on its JASPAR edition/licence surface; `LORAWAN`
carries a `PHYSICAL_HARDWARE_REQUIRED`-style flag — hardware obligations are never a simulated pass.

## Method and measured census

Industry facts come from the verified industry survey
(`inputs/industry-sdv-stack-survey-2026-12-21.md` of the 2026-12-21 gap study) and are not
re-derived here; the survey's NON-CLAIMS items are not asserted anywhere in this record. The
survey does not detail LwM2M or LoRaWAN, so external descriptions of those two rest only on the
catalog rows' own measured prose plus the OMA fetches recorded below; anything beyond that is
UNVERIFIED.

Catalog census measured at `9540a15` with
`python -c "import json; d=json.load(open('bindings/catalog.json')); ..."` over
`bindings/catalog.json`: 120 entries. Layer counts relevant here: `vehicle_data` 6, `component` 5,
`iot` 5. The seven subject rows and their executable peers:

| Row | Catalog anchor | State | Evidence basis |
| --- | --- | --- | --- |
| `ANDROID-VHAL` | `bindings/catalog.json:388` | `PLANNED_NOT_TESTED` | `NO_SLICE_RECORDED` |
| `FMS` | `bindings/catalog.json:561` | `PLANNED_NOT_TESTED` | `NO_SLICE_RECORDED` |
| `YORIITO` | `bindings/catalog.json:352` | `PLANNED_NOT_TESTED` | `NO_SLICE_RECORDED` |
| `AIDL` | `bindings/catalog.json:406` | `PLANNED_NOT_TESTED` | `NO_SLICE_RECORDED` |
| `RUST-FFI` | `bindings/catalog.json:1455` | `PLANNED_NOT_TESTED` | `NO_SLICE_RECORDED` |
| `LORAWAN` | `bindings/catalog.json:1166` | `PLANNED_NOT_TESTED` | `NO_SLICE_RECORDED` |
| `LWM2M` | `bindings/catalog.json:1149` | `PLANNED_NOT_TESTED` | `NO_SLICE_RECORDED` |
| `VSS` (peer) | `bindings/catalog.json:230` | `EXECUTABLE_SLICE` | `HOST_BINDING_ONLY` |
| `INDIA-AIS140` (peer) | `bindings/catalog.json:1733` | `EXECUTABLE_SLICE` | `HOST_BINDING_ONLY` |
| `C-ABI` (peer) | `bindings/catalog.json:1438` | `EXECUTABLE_SLICE` | `HOST_BINDING_ONLY` |
| `WIT-WASI` (peer) | `bindings/catalog.json:1472` | `EXECUTABLE_SLICE` | `HOST_BINDING_ONLY` |
| `WOT` (peer) | `bindings/catalog.json:1030` | `EXECUTABLE_SLICE` | `HOST_BINDING_ONLY` |
| `BLE` (peer) | `bindings/catalog.json:1115` | `EXECUTABLE_SLICE` | `HOST_BINDING_ONLY` |
| `MATTER` (peer) | `bindings/catalog.json:1132` | `EXECUTABLE_SLICE` | `ABSENCE_REFUTED` |

Revision relation to the issue's pin: `git diff --stat 6724cba 9540a15 -- bindings/catalog.json`
returns empty output — the catalog is byte-identical between the issue body's revision `6724cbac`
and this record's revision `9540a15` (two Wave I tranches merged in between), so every catalog
prose quotation and line anchor below is valid at both.

Crosswalk anchors (`specification/references.md` at the same revision): `:32` "JASPAR Yoriito"
(`NOT_VERIFIED`), `:33` "Android Automotive … VHAL, AIDL and vehicle services mapping"
(`NOT_VERIFIED`). Measured zero entries for `fleet`, `LwM2M`, `LoRa` or `Rust` in the crosswalk
(the `:32`/`:33` hits are the positive controls run in the same probe block, so the empty result
is a measurement and not a probe that reads nothing).

In-tree Rust peer measured: `sdk/RUST/manifest.json` carries `format` `oaif.sdk/3.0.0`, slug
`RUST`, `declared_constructs` 13, `toolchain.name` `rustc` with
`compile_commands` `["rustc","--edition","2021","-D","warnings","-o","$OUT","oaif_roundtrip.rs"]`,
`toolchain.status` `GENERATED_NOT_COMPILED` and `measured_on_this_host` false. `ls sdk/*.json`
shows per-language manifests only — the `sdk/BUILD-EVIDENCE.json` the manifest cites does not
exist in the tree, so no compiled proof of any SDK language exists in-tree (G11).

## Public-surface verification (fetched 2026-12-21)

Fetched during this record's authoring; each fetch is a public page and the quoted wording is the
page's own:

1. `https://source.android.com/docs/automotive/vhal` — http 200. Quotes: "In Android 13 and
   higher, VHAL migrated to AIDL at `IVehicle.aidl`"; "All new features, including new property
   definitions, will be added to the AIDL interface only."; new implementations MUST use the AIDL
   interface. Sub-pages named on the page: VHAL interface, Property configurations, Special
   properties, Reference implementation, native client.
2. AOSP gitiles `https://android.googlesource.com/platform/hardware/interfaces/+/refs/heads/main/automotive/vehicle/`
   — http 200. Tree listing: `aidl`, `aidl_property`, `proto`, `tools`, `vts`, `Android.bp`,
   `README.md`, `OWNERS`, `TEST_MAPPING`. Under `aidl/`: `aidl_api`, `aidl_test`, `android`,
   `emu_metadata`, `generated_lib`, `impl`, `rust_impl`. Under
   `aidl/android/hardware/automotive/vehicle/`: `IVehicle.aidl`, `IVehicleCallback.aidl`,
   `VehiclePropValue.aidl`, `VehiclePropertyAccess.aidl`, `VehiclePropertyChangeMode.aidl`,
   `VehiclePropertyStatus.aidl`, `VehicleAreaConfig.aidl`, `GetValueRequest(s).aidl`,
   `SetValueRequest(s).aidl`, `SubscribeOptions.aidl`, `RawPropValues.aidl`, `StatusCode.aidl`
   and the result/list parcels. Under `aidl/aidl_api/android.hardware.automotive.vehicle/`:
   frozen stable-AIDL versions `1`, `2`, `3` and `current`.
3. `https://source.android.com/docs/core/architecture/aidl` — http 200. Quotes: "various build
   systems use the `aidl` binary to construct C++ or Java bindings"; AIDL "uses the binder kernel
   driver to make calls"; for components updated separately "the versioning system known as Stable
   AIDL must be used".
4. `https://openmobilealliance.org/specifications/lwm2m` — http 200. Quotes: LwM2M is "a
   **lightweight, scalable, and secure** protocol designed for **efficient IoT device
   management**"; the page links protocol versions, enablers and documents, and carries "OMA
   Conformance Tool • Apply for Early Access". The releases page
   (`/specifications/lwm2m/releases`) lists editions `v1.0`, `v1.0.1`, `v1.0.2`, `v1.1`, `v1.1.1`,
   `v1.2`, `v1.2.1` and `v1.2.2`, the last marked "Latest Release – June 2024".

Not fetched here (blocked surfaces are recorded from the catalog rows' own 2026-12-20 audit
prose, not re-verified): `https://www.fms-standard.com/` (per-standard registration gate),
`https://lora-alliance.org/resource-hub/` (member material), `https://doc.rust-lang.org/nomicon/ffi.html`
(measured http 200 at 62470 bytes by the row audit), `https://yoriito.dev/` (row audit recorded
http 200 and the JASPAR open-source statement).

## Per-row binding-scope drafts

Each draft states: what an executable slice would bind, the public spec anchor (name + version),
the evidence path, and the blocker class. Model-level slices are OAIF-side assessments of the
target's published type/value vocabulary and run in-process; runtime slices need the target's
runtime and are recorded hardware/runtime-dependent — never a simulated pass.

### ANDROID-VHAL — Android Automotive VHAL (`vehicle_data`, catalog :388)

- **Slice draft.** An executable slice would bind the VHAL property-access vocabulary into OAIF's
  canonical value model: a property identified by ID and area, with declared access
  (`VehiclePropertyAccess`), change mode (`VehiclePropertyChangeMode`), status/availability
  (`VehiclePropertyStatus`) and a value envelope carrying a timestamp
  (`VehiclePropValue`), matching the row's qualification prose "Property IDs/areas, permissions,
  availability, timestamp and AIDL". Concretely: a model-level slice that encodes synthetic
  property-value records in the public AIDL type vocabulary and runs them through OAIF
  review-value/assessment with exact-accept and refuse vectors, in the pattern of the in-tree
  `VSS` row (`bindings/catalog.json:230`, an exact restricted synthetic read-only projection with
  round-trip assessment). A runtime slice (an `IVehicle` client against an emulator or device VHAL
  server) is hardware/runtime-dependent and stays out of scope until such a target exists.
- **Public spec anchor.** `android.hardware.automotive.vehicle` AIDL (`IVehicle.aidl` and the
  parcel set listed above), frozen stable-AIDL API versions 1, 2, 3 + current, AOSP
  `platform/hardware/interfaces` @ `refs/heads/main` (tree fetched 2026-12-21); edition framing:
  "VHAL migrated to AIDL at `IVehicle.aidl`" for Android 13 and higher (source.android.com,
  fetched 2026-12-21).
- **Evidence path.** The gitiles tree listings and the source.android.com page (both quoted
  above); the in-tree `VSS` row as the OAIF-side executable precedent; crosswalk `:33`
  ("VHAL, AIDL and vehicle services mapping", edition `NOT_VERIFIED`).
- **Blocker class.** None for the model-level slice — the interface description is public and
  fetchable. The survey positions AAOS as LOW-MEDIUM relevance ("app-level APIs, not
  cross-domain interface contracts"), so the slice must claim contract-level mapping only. The
  runtime leg is device/emulator-dependent (hardware/runtime class).

### FMS — Fleet Management System standard (`vehicle_data`, catalog :561)

- **Slice draft (blocked).** Once rights are cleared, the slice would bind FMS SPN definitions to
  OAIF typed records: an SPN's name, unit, scaling (offset/factor) and range mapped onto OAIF's
  scalar/record constructs, with a model-level assessment of scaling round-trips on synthetic SPN
  definitions. The row's own qualification prose — "Rights-cleared heavy-vehicle mappings, scaling
  and native CAN" — names the native-CAN leg, which needs a heavy-duty CAN bus or an authorised
  simulator (hardware class).
- **Public spec anchor.** None publicly readable at this revision. The row audit (recorded in the
  catalog prose at `:561`) measured `https://www.fms-standard.com/` returning http 200 with "Please
  select your Standard" and "Please note that you need for each standard a seperate registration
  to get information about updates" — document access is gated per standard and the registration
  was not performed. No FMS revision or edition may be named until a rights-cleared document is
  obtained; naming one now would be an unverified claim.
- **Evidence path.** The catalog row's own 2026-12-20 audit prose (`bindings/catalog.json:561`);
  the GSDV-52 obligation record below; GAP-REPORT §2 marks this row "Agent + Owner".
- **Blocker class.** Rights/access (per-standard registration and licence determination outstanding)
  plus hardware (heavy-duty CAN bus or authorised simulator for the native-CAN leg). GAP-REPORT §2
  assigns the row "Agent + Owner": the agent-side drafting is this record; the registration and
  rights clearance are owner acts.

#### GSDV-52 cross-link (NEW obligation, owner admission)

GAP-REPORT §2 records FMS as relating to **GSDV-52 (vehicle-to-cloud/fleet)**, a NEW obligation
with no OAIF2 row. Measured obligation text, `research/global-sdv-coverage-2026-12-18/coverage-obligations.csv`
line 53: "Define connectivity state, offline queueing, reconciliation, remote telemetry scope and
tenant boundaries." Acceptance evidence: "Simulate disconnect, reconnect, duplicate delivery and
eventual reconciliation." The disposition at `research/global-sdv-coverage-2026-12-18/dispositions.md`
line 567 records that OAIF's distribution facet already models connectivity `{connected,
intermittent, offline}` and partition `{reject, local_fallback, store_forward}` — offline queueing
has a model-side analogue — while tenant boundaries and reconciliation semantics are absent.
GAP-REPORT §5 (G4) lists -52 among the High-priority GSDV-NEW domains. The FMS row is the natural
catalog anchor for a future GSDV-52 obligation (fleet telemetry scope and connectivity state over
the vehicle-to-cloud leg); **admission is an owner act** — GSDV-52 is `RECORDED_NEW_REQUIREMENT`,
adding it is a normative change to the frozen 3.0.0 candidate. This record drafts the linkage only
and adds no obligation row.

### YORIITO — JASPAR Yoriito Vehicle API (`vehicle_data`, catalog :352)

- **Recorded status: EXTERNALLY BLOCKED on the JASPAR edition/licence surface.** GAP-REPORT §2
  assigns this row "External" (commercial/licence surface); issue #350 names JASPAR as staying
  externally blocked. The row's own 2026-12-20 audit prose (recorded at `bindings/catalog.json:352`)
  measured: no installable reference implementation on PyPI (seven probed names not found),
  `https://yoriito.dev/` http 200 stating Yoriito is an open-source project promoted by JASPAR,
  and the licence attached to the individual API deliverables not readable from that environment.
- **No slice design is drafted here.** The row's own next action stands: fetch the deliverable
  index and its licence before any mapping. No JASPAR content is asserted anywhere in this record.
- **Blocker class.** External — commercial/licence surface plus edition-pin outstanding; the
  qualification prose's pinned server/client pair cannot be designed against an unreadable edition.
- **Evidence path.** Catalog `:352` prose; crosswalk `:32` ("JASPAR Yoriito", edition
  `NOT_VERIFIED`).

### AIDL — Android AIDL (`component`, catalog :406)

- **Slice draft.** An executable slice would bind the AIDL interface-declaration model into OAIF:
  a typed interface (method signatures over parcelable argument types) expressed as an OAIF record
  with OAIF scalar/sequence/nullable/union constructs standing in for AIDL's type set, plus a
  versioning facet modelled on the Stable AIDL frozen-version pattern (numbered frozen API
  directories — measured in the VHAL tree: versions `1`, `2`, `3` + `current`). Assessment would
  run OAIF-side exact-accept and refuse vectors over synthetic interface declarations in-process,
  matching the row's qualification prose "Binder typed calls, parcelables, versioning and process
  identity" at the contract level. The Binder-runtime leg (actual typed calls, process identity)
  is device/runtime-dependent and never a simulated pass.
- **Public spec anchor.** AIDL language and Stable AIDL versioning, `source.android.com/docs/core/
  architecture/aidl` (fetched 2026-12-21, http 200): "various build systems use the `aidl` binary
  to construct C++ or Java bindings"; Stable AIDL "must be used" for components updated separately.
  The language has no numbered edition; the frozen-version mechanism is the versioning surface
  (per-interface, e.g. the VHAL `aidl_api` versions measured above).
- **Evidence path.** The AIDL docs page (quoted above); the VHAL `aidl_api` tree listing as a
  measured instance of the frozen-version pattern; crosswalk `:33` (edition `NOT_VERIFIED`).
- **Blocker class.** Toolchain access for any stub-generating exercise: the `aidl` compiler ships
  with the Android SDK/NDK and the row's probe measured `command -v aidl` exiting 1 in the pinned
  container (recorded in the catalog prose at `:406`). The OAIF-side model slice is not blocked by
  this; the stub-generation and Binder legs are.

### RUST-FFI — Rust FFI (`component`, catalog :1455)

- **Slice draft, two legs.** (a) Model-level (not blocked): the in-tree `sdk/RUST` emitter already
  states the OAIF-construct → Rust-type mapping with EXACT/LOSSY dispositions
  (`sdk/RUST/manifest.json`: 13 declared constructs; `Vec<u8>`, `Option<T>`, `i64`-bounded
  rationals, etc.). An executable slice assesses that manifest against its source contract
  (`examples/structured_data.yaml`, contract sha `3a306163…`) — declared constructs, disclosed
  losses and refusals checked in-process — with no toolchain involved. (b) Compile-and-run leg: a
  CI lane compiling `oaif_roundtrip.rs` with the manifest's own recorded command
  (`rustc --edition 2021 -D warnings …`) and running the round-trip assertion. **No compiled proof
  may be claimed beyond what CI actually compiles** — the row's G11 status `GENERATED_NOT_COMPILED`
  and the absence of `sdk/BUILD-EVIDENCE.json` in the tree stand until such a lane lands and its
  evidence is recorded.
- **Public spec anchor.** The Rustonomicon FFI chapter, `doc.rust-lang.org/nomicon/ffi.html` (row
  audit measured http 200 at 62470 bytes; the Nomicon is an unversioned book, so the edition is the
  fetched page) plus the Rust SDK emitter contract `oaif.sdk/3.0.0` (in-tree, `sdk/RUST/manifest.json`).
- **Evidence path.** `sdk/RUST/manifest.json` (measured fields quoted above); the catalog row's
  probe prose at `:1455` (no rustc/cargo/rustup in the pinned container); issue #350's note that
  the Rust SDK tree is the in-tree peer.
- **Blocker class.** Toolchain — no Rust toolchain in the pinned environment (row probe); the
  compile leg's evidence can only come from GitHub Actions, never a local build (user directive
  2026-12-21). The model-level leg has no blocker.

### LORAWAN — LoRaWAN (`iot`, catalog :1166)

- **Recorded status: tracker row with two named blockers; hardware prerequisite recorded.**
  1. **Rights/membership class**: the row audit (prose at `bindings/catalog.json:1166`) measured
     the LoRa Alliance resource hub pairing "Specification Documents" with member login and the
     sentence "Each member company receives one free LCTT license." — the specification documents
     and regional parameter sets are member material and membership was neither requested nor
     obtained. 2. **`PHYSICAL_HARDWARE_REQUIRED`**: the row's qualification prose — "Device
     payload, network/application semantics and test hardware" — names certified RF hardware and a
     network server as outstanding inputs. Hardware obligations are never a simulated pass, so no
     slice design is drafted and no LoRaWAN edition or region parameter may be named; the survey
     does not detail LoRaWAN, so anything beyond the catalog prose is UNVERIFIED.
- **Blocker class.** Rights/membership + physical hardware. Both must clear before a mapping draft
  is fileable; this record is the tracker entry.
- **Evidence path.** Catalog `:1166` prose (2026-12-20 audit); GAP-REPORT §2 assigns the row
  "Agent" for the drafting legs that remain.

### LWM2M — OMA LwM2M (`iot`, catalog :1149)

- **Slice draft.** An executable slice would bind the LwM2M object/resource model into OAIF: an
  object instance (object ID, instance ID) holding resources (resource ID, coarse type,
  readable/writable/observable flags), with registration and observation semantics expressed as
  OAIF facets, matching the row's qualification prose "Objects/resources, registration,
  observation and native client/server" at the contract level. Concretely: a model-level slice
  encoding synthetic object/resource records in the OAIF canonical vocabulary with exact-accept and
  refuse vectors, in the pattern of the in-tree `WOT`/`BLE` rows. The client/server leg (bootstrap,
  CoAP transport, a device client plus a server) is runtime-dependent and never a simulated pass.
- **Public spec anchor.** **LwM2M v1.2.2** — named "Latest Release – June 2024" on OMA's own
  releases page (`openmobilealliance.org/specifications/lwm2m/releases`, fetched 2026-12-21),
  which lists editions v1.0 through v1.2.2. The OMA landing page (fetched 2026-12-21) describes
  LwM2M as "a lightweight, scalable, and secure protocol designed for efficient IoT device
  management" and carries an "OMA Conformance Tool • Apply for Early Access" entry.
- **Evidence path.** The two OMA fetches quoted above; the catalog row's audit prose at `:1149`
  (which recorded the membership-framed navigation and the unreadable licence terms); in-tree
  `WOT` (`:1030`) and `BLE` (`:1115`) as executable iot peers.
- **Blocker class.** Partial: the public naming and the model-level design are unblocked, but the
  licence terms of the specification documents themselves remain unverified (the row audit recorded
  them unreadable from the host and this record did not fetch the document PDFs), so a
  repository-authored binding reproducing core objects needs that rights determination first — an
  owner/external act. The client/server leg is additionally runtime-dependent.

## Summary table

| Row | Slice class drafted | Spec anchor (name + version) | Blocker class |
| --- | --- | --- | --- |
| `ANDROID-VHAL` | model-level property-access mapping; runtime leg deferred | `android.hardware.automotive.vehicle` AIDL, frozen versions 1/2/3 + current (AOSP `main`, fetched 2026-12-21) | none for model slice; device/emulator for runtime |
| `FMS` | model-level SPN/scaling mapping (blocked draft) | none public — registration-gated; no edition named | rights/access + hardware (CAN bus/simulator) |
| `YORIITO` | none — tracker row | none — edition/licence unreadable | external (JASPAR commercial/licence) |
| `AIDL` | model-level interface + frozen-version mapping | AIDL language + Stable AIDL (source.android.com, fetched 2026-12-21; no numbered edition) | toolchain (`aidl` compiler) for stub legs; Binder runtime deferred |
| `RUST-FFI` | model-level manifest assessment; CI compile lane drafted | Nomicon FFI chapter (fetched-page edition) + `oaif.sdk/3.0.0` emitter | toolchain (no rustc in pinned env); CI-only compile proof |
| `LORAWAN` | none — tracker row, `PHYSICAL_HARDWARE_REQUIRED` | none — member material; no edition named | rights/membership + physical hardware |
| `LWM2M` | model-level object/resource mapping | LwM2M v1.2.2 (June 2024, OMA releases page, fetched 2026-12-21) | spec-document licence unverified; client/server runtime deferred |

## Corrections to the issue's premises

1. **`iot` census wording.** Issue #350's background states "`iot` 5 rows (2 executable + 3
   ABSENCE_REFUTED incl. Matter/Thread)". Measured at `9540a15` (census command above): the `iot`
   layer carries 5 rows of which **3** are `EXECUTABLE_SLICE` (`WOT` :1030, `BLE` :1115, `MATTER`
   :1132) and **1** carries `evidence_basis` `ABSENCE_REFUTED` (`MATTER`, whose name is
   "Matter / Thread" — one row, not two). The three `ABSENCE_REFUTED` rows in the catalog are
   `MATTER` (iot), `CUDA` and `ROCM` (both ai_hpc), measured over the serialized catalog. The
   delivered scope is unaffected; the corrected census is what this record measures.
2. **Revision pin.** The issue body pins revision `6724cbac`; origin/pre-main has advanced to
   `9540a15` (Wave I tranches #358 and #346/#368 merged). `git diff --stat 6724cba 9540a15 --
   bindings/catalog.json` is empty, so every catalog quotation and anchor holds at both revisions;
   this record's evidence is pinned to `9540a15`.

## What this record does NOT claim

- No conformance, qualification, certification, admission or acceptance claim for any row, draft
  slice or obligation; all catalog changes remain owner acts and the frozen byte surface is
  untouched.
- No JASPAR content is asserted; `YORIITO` is recorded blocked, not designed.
- No LoRaWAN edition, region parameter or network claim; the hardware prerequisite stands and is
  never a simulated pass.
- No Rust compilation proof: `GENERATED_NOT_COMPILED` stands until CI compiles and records evidence.
- No FMS SPN/PGN content, edition or revision is named; the registration gate stands.
- No membership, affiliation or endorsement claim with OMA, LoRa Alliance, Google/AOSP, JASPAR or
  any body named in passing; the fetches above are public-page reads, not relationships.
- Survey NON-CLAIMS items remain unasserted; anything beyond the survey and the four recorded
  fetches is UNVERIFIED.
- No reviewer, approver or signer identity is named or implied anywhere in this record.