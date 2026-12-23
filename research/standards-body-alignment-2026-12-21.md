# Standards-body alignment tracker — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **tracking record**, authored 2026-12-21 in branch `gap/issue-346-368-ecosystem-tracking`
at `6724cbacfdce9e04fba6f257abe58d9b85117a29` (origin/pre-main). Filed as OAIF issue #368
("Standards-body alignment tracker: SDV Alliance, AUTOSAR, COVESA, Eclipse SDV WG, W3C WoT, OPC
Foundation, IDTA, ASAM"). It records OAIF's in-tree position relative to eight standards bodies:
which catalog rows and crosswalk entries touch each body, where each body's surface is moving per
the verified industry survey, and what is unmapped. It records position, not relationships: no
membership, affiliation, endorsement or conformance claim is made or implied for any body. All
catalog changes remain owner acts; no catalog row was added or changed by this record.

## Method and measured census

Industry facts come from the verified industry survey
(`inputs/industry-sdv-stack-survey-2026-12-21.md` of the 2026-12-21 gap study) and are not
re-derived here. Nothing beyond the survey is asserted; anything beyond it would be marked
UNVERIFIED, and the survey's NON-CLAIMS items are not asserted anywhere in this record.

Catalog census: case-insensitive substring probes over the serialized `bindings/catalog.json`
(120 entries) at `6724cbac`. Positive controls run in the same block: `some/ip` returns 6 hits
and `iso 15118` returns 5 hits (reproducing issue #368's recorded positive controls), while the
synthetic token `zzznotatechnology` returns zero hits, so the probe is not vacuous. Crosswalk
anchors are line numbers in `specification/references.md` at the same revision.

| Body | Catalog rows touching it (measured) | Crosswalk anchors |
| --- | --- | --- |
| SDV Alliance | 0 | none |
| AUTOSAR | 5: `AUTOSAR-CLASSIC` (:159, PLANNED), `AUTOSAR-ADAPTIVE` (:177, PLANNED), `AUTOSAR-FO` (:195, EXECUTABLE), `SCORE` (:298, prose), `OEMIF-OS-MIDDLEWARE` (:1943, prose) | :17 |
| COVESA | 4: `IFEX` (:213, EXECUTABLE), `VSS` (:230, EXECUTABLE), `VISS` (:247, PLANNED), `USERVICES` (:264, PLANNED); plus `YORIITO` (:352, PLANNED) naming VSS value/availability/metadata semantics | :14, :15, :16, :32 |
| Eclipse SDV WG | 6: `ZENOH` (:823, EXECUTABLE), `UPROTOCOL` (:281, PLANNED), `SCORE` (:298, PLANNED), `ECLIPSE-AAF` (:316, PLANNED), `VISS` (:247, Kuksa prose), `OEMIF-OS-MIDDLEWARE` (:1943, prose) | :18, :19, :20 |
| W3C WoT | 1: `WOT` (:1030, EXECUTABLE — TD 1.1) | :31 |
| OPC Foundation | 1: `OPCUA` (:857, EXECUTABLE) | :26 |
| IDTA | 0 | none |
| ASAM | 9: `FLEXRAY`/FIBEX (PLANNED), `ODX` (EXECUTABLE), `OTX` (PLANNED), `SOVD` (:717, PLANNED), `XCP` (EXECUTABLE), `A2L` (EXECUTABLE), `MDF` (EXECUTABLE), `OSI` (EXECUTABLE), `OPENSCENARIO` (EXECUTABLE) | :27 |

The `SCORE` and `OEMIF-OS-MIDDLEWARE` AUTOSAR/Eclipse hits are prose mentions inside other rows'
measured-ground text, not rows of those bodies; the counts above say so. The Eclipse SDV WG
section cross-links the companion record research/eclipse-platform-mapping-2026-12-21.md
(issue #346), which carries the per-row tracking and mapping drafts for the four planned Eclipse
platform rows.

## SDV Alliance

- **Body surface (survey).** Co-founded by AUTOSAR, COVESA, Eclipse SDV and SOAFEE; continuing
  cross-body integration and blueprint work (survey Layer 6). SOAFEE itself is Arm-led
  (architecture blueprints for cloud-native vehicle computing; SDV Alliance member).
- **OAIF touchpoints.** None measured: zero catalog rows name the SDV Alliance, and
  `specification/references.md` carries no entry for it. The nearest in-tree anchors are the
  SOAFEE crosswalk entry (:34) and the four founding bodies' sections below.
- **Movement to watch.** Cross-body integration work is the survey's recorded direction; no
  dated artefact or version is recorded in the survey for the Alliance itself.
- **Gap.** No in-tree alignment evidence exists for this body. Any membership, participation or
  alignment statement is an owner-only act; none is made here.

## AUTOSAR

- **Body surface (survey).** AUTOSAR Partner e.V.; Classic (statically configured, signal-oriented)
  and Adaptive (ARA: service-oriented, POSIX, SOME/IP, IPC, network management, OTA-capable)
  platforms; interface contracts as ARXML. Cadence recorded at capture as "verified twice yearly: R23-11,
  R24-11," — that figure is wrong on its own evidence and is corrected to **annual** by the 2026-12-23
  second-read bullet below.
  **R25-11 latest (published 2025-11)** — superseded on 2026-12-23, see the amendment below. SOME/IP is mandatory in Adaptive; open reference
  implementation vsomeip (COVESA). Open-source tooling: openDuT (Eclipse).
- **OAIF touchpoints.** Five catalog rows (table above): `AUTOSAR-CLASSIC` and `AUTOSAR-ADAPTIVE`
  are `PLANNED_NOT_TESTED`; `AUTOSAR-FO` is an `EXECUTABLE_SLICE` exercising a SOME/IP request
  built and dissected by the pinned scapy 2.8.0 automotive message model. Crosswalk :17 records
  that the AUTOSAR entry point is a rolling portal, so an admitted binding must pin a release
  rather than the portal.
- **Movement to watch.** R25-11 is the latest published release per the survey; the next cadence
  point is not recorded in the survey and would be UNVERIFIED here. (Overtaken 2026-12-23: the next
  cadence point *is* recorded in this tree — see the provenance row in the amendment below — and the
  figure was R26-11, not a future unknown.)
- **Amendment, 2026-12-23 (review finding RC-037).** The "latest published release" figure in the two
  bullets above is the outlier among the captures this wave produced, and it is superseded here
  rather than deleted: `research/reference-provenance-2026-12-21.md:90` records row 17 as
  `VERIFIED-EDITION` / `R26-11 (Classic and Adaptive)` and quotes the publisher's own wording from
  two sub-pages (`autosar.org/standards/classic-platform`: "Current Release AUTOSAR Classic Release
  R26-11"; `autosar.org/standards/adaptive-platform`: "Current Release ... AUTOSAR Adaptive Release
  R26-11"); `bindings/catalog.json:1954` lists `R26-11` among "Edition tokens read from a fetched
  document"; research/oem-interface-evaluation-2026-12-20/oem-interface-evaluation.json carries
  `"exact_version": "R26-11"` in its AUTOSAR block; and
  `governance/platforms/platform-capability-matrix.md:135` repeats the token while stating that no
  platform version is asserted beyond the editions the catalog read. `governance/compatibility.json`
  already quarantines the same row as "an AUTOSAR platform edition, not a CAPI edition, and this lane
  did not re-read it". So the disagreement is between two dated captures taken on 2026-12-21, not
  between a read and a guess, and the capture that quoted the publisher is the one this record ignored.
- **Re-read attempted, 2026-12-23.** `autosar.org/standards` was fetched again: its readable text
  names the Classic Platform, Adaptive Platform and Foundation sections and their links and carries
  **no release token at all**, which is precisely the limitation the provenance row's own limitation
  column recorded ("the cited portal (autosar.org/standards/) names no edition"). This amendment
  therefore does not newly establish a current edition from the publisher; it establishes that the
  sub-page quotations are the only publisher-read edition evidence in the tree and that the R25-11
  figure above was survey-captured and never re-read. Nothing is admitted by it:
  `specification/references.md:17` stays `NOT_VERIFIED` and gated, crosswalk :17's rule that an
  admitted binding pins a release rather than the rolling portal stands unchanged, and the edition a
  future binding pins remains an owner-verified input rather than a value this record adopts.
- **Second publisher read, 2026-12-23 (late), and the cadence correction.** The sub-pages, not the
  portal, were read: `autosar.org/standards/classic-platform` renders a "Current Release" heading whose
  adjacent link filters `category:R26-11` with anchor text "AUTOSAR Classic Release R26-11";
  `autosar.org/standards/adaptive-platform` renders the same heading with "AUTOSAR Adaptive Release
  R26-11" first and then R25-11, R24-11, R23-11 in descending order; and the release-event page dates the
  2026 event to 2026-12-03 for a release named `-11`. Two consequences. First, the edition figure is now
  publisher-read twice, two days apart, so the supersession above no longer rests on one capture. Second,
  **the "twice yearly" cadence in the body bullet is wrong on the evidence that bullet itself lists**:
  R23-11, R24-11 and R25-11 are all November releases, and four consecutive `-11` releases across four
  years is an **annual** cadence — the sentence claimed a verification the tokens do not show. Corrected
  at the source bullet, which keeps the original wording as dated text. A probe note for whoever gates
  this figure: a bare token grep on the Adaptive page returns **two** releases, so it cannot tell current
  from recent; the disambiguation is the "Current Release" heading and list order. Full record with
  reproduction commands: research/publisher-rereads-2026-12-23.md. Admission status is unchanged — this
  is observation, and `specification/references.md:17` still reads `NOT_VERIFIED` pending an owner act.
- **Gap.** The survey ranks ARXML interface/service templates (+ SOME/IP bindings) as OAIF's most
  direct competitive frame — high overlap, weaker portability/tool-independence. An ARXML↔OAIF
  crosswalk draft is the obvious next mapping exercise; it is not filed here and remains an
  owner-admission proposal. `AUTOSAR-CLASSIC`/`AUTOSAR-ADAPTIVE` stay planned.

## COVESA

- **Body surface (survey).** Connected Vehicle Systems Alliance; hosts VSS (Vehicle Signal
  Specification — semantic signal catalogue, signal-level not interface-contract-level), vsomeip,
  VDATA, VIWFriendly. Co-founded the SDV Alliance. A COVESA group named "SDV-X" is UNVERIFIED
  per the survey and is not asserted here.
- **OAIF touchpoints.** Four catalog rows (table above): `IFEX` and `VSS` are `EXECUTABLE_SLICE`
  (VSS: exact restricted synthetic read-only uint32 vspec leaf/branch projection and round-trip
  assessment); `VISS` and `USERVICES` are `PLANNED_NOT_TESTED`. `YORIITO` (:352) names VSS value,
  availability and metadata semantics in its planned scope. Crosswalk anchors :14 (IFEX), :15
  (VSS), :16 (uServices), all edition `NOT_VERIFIED`.
- **Movement to watch.** The survey positions VSS as a complementary potential input source
  (data semantics, not service contracts); no dated VSS edition is recorded in the survey.
- **Gap.** uServices and VISS movement (both planned rows) is unmapped; the survey records no
  uServices edition. "SDV-X" stays unasserted.

## Eclipse SDV WG

- **Body surface (survey).** Portfolio consolidated 2024–2026 around Eclipse S-CORE (VDA-initiated
  MoU June 2025, 11 automakers; **S-CORE 1.0 released 2026**). Current projects per the survey:
  S-CORE, OpenSOVD (ISO 17978 diagnostics; launched 2025), Kuksa, Zenoh (1.9.0 "Longwang"),
  iceoryx, Ankaios, Pullpiri, Open Vehicle API, Automotive API Framework, CANought, Leda,
  openDuT, Muto, SDV-LVL (incubating), SDV Landscape, LMOS, AutoSD integration. Kanto survives
  under Eclipse IoT. "Eclipse SDS" survival is UNVERIFIED and is not asserted here.
- **OAIF touchpoints.** Six catalog rows (table above), including the four planned platform rows
  tracked in the companion record research/eclipse-platform-mapping-2026-12-21.md (issue #346).
  Crosswalk anchors :18 (AAF), :19 (S-CORE), :20 (uProtocol), all edition `NOT_VERIFIED`.
- **Movement to watch.** S-CORE 1.0 (2026) and OpenSOVD are the survey's strongest adoption
  magnets in this layer; the survey records that OAIF's S-CORE and SOVD rows are both planned.
- **Gap.** Measured zero catalog hits for `opensovd` and for `iso 17978` (positive controls
  above), so the diagnostic SOVD row (`SOVD`, :717, `PLANNED_NOT_TESTED`) names neither ISO 17978
  nor OpenSOVD — reproducing issue #368's recorded finding. `ankaios`, `iceoryx`, `leda`,
  `pullpiri` and `sdv-lvl` are absent from the catalog entirely; the watch-list in the companion
  record covers them. Kuksa has no row of its own and appears only in the `VISS` row's prose.

## W3C WoT

- **Body surface (survey).** WoT WG; Thing Description models device "things": endpoints,
  interactions (properties/actions/events), bindings. **TD 1.1 is Reference-track; the 2025
  re-chartered WG is advancing Thing Description 2.0 plus a Binding Registry.** The survey ranks
  TD as the closest general-purpose analogue to a semantic interface-contract model with
  pluggable bindings; no automotive domain profile exists.
- **OAIF touchpoints.** One catalog row: `WOT` (:1030, `EXECUTABLE_SLICE`) — "WoT TD 1.1 one
  read-only uint32 property with synthetic non-routable example URI, exact model assessment; no
  real discovery/authentication". Crosswalk anchor :31, edition `NOT_VERIFIED`.
- **Movement to watch.** TD 2.0 + Binding Registry (2025 re-charter) is the body's recorded
  direction; no release date for TD 2.0 is recorded in the survey.
- **Gap.** Measured zero catalog hits for `td 2.0`, `thing description 2` and `binding registry`.
  TD 2.0 + Binding Registry is listed below as an owner-admission proposal, not a catalog change.

## OPC Foundation

- **Body surface (survey).** Information-model + service-modelling standard (companion
  specifications, address spaces, pub/sub). **OPC UA FX (Field eXchange)** extends to field level
  with deterministic pub/sub over TSN — an active multi-vendor programme through 2025–2026. The
  survey ranks OPC UA as the strongest non-automotive precedent for a semantic interface framework
  with bindings and companion-spec profiles; automotive adoption is peripheral
  (manufacturing/robotics) — a positioning analogue rather than a competitor.
- **OAIF touchpoints.** One catalog row: `OPCUA` (:857, `EXECUTABLE_SLICE`) — "One address-space
  variable written by a client and read back by the server over unsecured opc.tcp loopback; no
  companion models, subscriptions, methods or security policies". Crosswalk anchor :26 (OPC UA
  Companion Specifications), edition `NOT_VERIFIED`.
- **Movement to watch.** The OPC UA FX programme is the body's recorded active direction; no FX
  version or date is recorded in the survey.
- **Gap.** Measured zero catalog hits for `opc ua fx` and `field exchange`. The row's own prose
  records that no companion models, subscriptions, methods or security policies are exercised.
  OPC UA FX is listed below as an owner-admission proposal.

## IDTA

- **Body surface (survey).** Industrial Digital Twin Association (VDMA-led; Spec 0005 etc.);
  standardised digital-twin submodel exchange for Industry 4.0, increasingly discussed for
  automotive value chains (Catena-X uses AAS-based semantics). AAS submodel templates are
  semantic interface-ish at asset level, relevant for the around-vehicle/cloud leg.
- **OAIF touchpoints.** None measured: zero catalog rows name IDTA or the Asset Administration
  Shell, and `specification/references.md` carries no entry for either.
- **Movement to watch.** AAS adoption in automotive value chains (Catena-X) is the survey's
  recorded direction; no dated artefact beyond Spec 0005 is recorded in the survey.
- **Gap.** Measured zero catalog hits for `aas` and `asset administration`. AAS (IDTA) is listed
  below as an owner-admission proposal; the whole body is currently unmapped in-tree.

## ASAM

- **Body surface (survey).** ASAM e.V. MCD family: ODX (MCD-2 D; ISO 22901-1), OTX
  (ISO 22901-2), XCP (MCD-1), A2L (MCD-2 MC). Also FIBEX (network description), MDF/MF4
  (measurement data formats), ODS (open test-data management), and the OpenX family (OpenDRIVE,
  OpenSCENARIO — 2.x line evolving toward a SysML-v2-derived DSL, OpenLABEL, OSI, OpenCRG). The
  survey cites ISO 17987 as the LIN standard, not XCP (survey NON-CLAIMS correction), and records
  that ODX/OTX are the strongest existing example of an ISO-standardised, schema-governed,
  vendor-neutral interface/data description with conformance tooling.
- **OAIF touchpoints.** Nine catalog rows (table above): ODX, XCP, A2L, MDF, OSI and OPENSCENARIO
  are `EXECUTABLE_SLICE`; OTX, SOVD and FLEXRAY/FIBEX are `PLANNED_NOT_TESTED`. Crosswalk anchor
  :27 (ASAM standards portal), edition `NOT_VERIFIED` — the portal is not one document.
- **Movement to watch.** OpenSCENARIO's 2.x evolution toward a SysML-v2-derived DSL and the
  harmonised traffic-participant model across OpenX are the survey's recorded directions; no
  dated release is recorded in the survey.
- **Gap.** Measured zero catalog hits for `openlabel` and `opencrg`, and zero word-boundary hits
  for `ods` (the six `ods` substring hits all fall inside other words). ODS, OpenLABEL and OpenCRG
  are listed below as owner-admission proposals. The `SOVD` row's ISO 17978 / OpenSOVD absence is
  recorded under Eclipse SDV WG above.

## Unmapped surfaces — owner-admission proposals (not catalog changes)

Each item below is recorded as a proposal for the catalog owner to consider; none is a catalog
row, a planned row or an admission. All are measured absent from `bindings/catalog.json` at
`6724cbac` (positive controls in the Method section).

1. **W3C WoT TD 2.0 + Binding Registry** — the 2025 re-chartered WG's target surface; zero hits.
   A future row or crosswalk entry would need the WG's own pinned artefacts; the survey records no
   TD 2.0 release.
2. **OPC UA FX (Field eXchange)** — deterministic pub/sub over TSN at field level; zero hits.
   Active multi-vendor programme per the survey; no FX version recorded.
3. **AAS (IDTA) submodel templates** — asset-level semantic exchange for the digital-twin/value
   -chain leg; zero hits; no references.md entry.
4. **ASAM ODS / OpenLABEL / OpenCRG** — test-data management, sensor/label annotation and road
   -surface description; zero hits for `openlabel` and `opencrg`.
5. **DDS-TSN** — the OMG artefact mapping DDS onto IEEE 802.1 TSN (v1.0, 2023); zero hits. Not
   one of the eight tracked bodies (OMG), listed here because issue #368 names it as unmapped.
   The crosswalk already carries OMG DDS (:22) and OMG DDS-XTypes (:23) but no DDS-TSN entry.

## Refresh procedure

This tracker is a dated record. A refresh is a new dated record under research/ following the
same convention (Provenance token, Status line, measured census with positive controls), pinned
to the revision it measures; the survey is re-run as the industry anchor before any refresh
asserts movement. Dated refreshes do not silently rewrite this file's measured counts, which are
pinned to `6724cbac`.

## What this record does NOT claim

- No membership, affiliation, endorsement, participation or alignment claim with any of the eight
  bodies (or with SOAFEE, OMG or any other body named in passing).
- No conformance, qualification, approval or certification claim for any row, crosswalk entry or
  unmapped surface.
- No catalog row was added, changed or admitted; the frozen byte surface is untouched.
- Survey UNVERIFIED items stay UNVERIFIED ("SDV-X", "Eclipse SDS" survival, and every other
  NON-CLAIMS item); nothing beyond the survey is asserted.
- No reviewer, approver or signer identity is named or implied anywhere in this record.