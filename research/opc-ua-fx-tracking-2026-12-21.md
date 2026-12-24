# OPC UA FX tracking record — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **tracking record**, authored 2026-12-21 in branch `gap/issue-356-dds-tsn-opcua-fx`
at `9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main). Filed as OAIF issue #356
("Contract-to-network binding standards: DDS-TSN mapping note + OPC UA FX tracking"), gap-study
finding AB-08 ("OPC UA FX (field-level, deterministic pub/sub over TSN) — industrial-HPC
convergence leg unmapped"). It records position, not relationships: no membership, affiliation,
endorsement or conformance claim is made or implied for the OPC Foundation or any vendor. No
catalog row was added or changed here.

## Absence probe (AB-08, at this branch's base)

Method: count of term in `json.dumps(catalog)` over `bindings/catalog.json` (120 entries),
positive controls in the same block. The issue body measured at `6724cbac`; this record re-measured
at its base `9540a155` with identical results.

| Probe | Hits | Note |
| --- | --- | --- |
| `FX` | 0 | the issue's headline probe; zero even as a raw substring (no incidental matches either) |
| `opc ua fx` | 0 | |
| `field exchange` | 0 | |
| `OPC UA` (positive control) | 1 | the single `OPCUA` row |
| `DDS` (positive control) | 9 | reproduces the issue's recorded control |
| `container` (positive control) | 7 | reproduces the issue's recorded control |

Re-measurement command (from the repository root, at the pinned revision):

```
python -c "import json,io;blob=json.dumps(json.load(io.open('bindings/catalog.json',encoding='utf-8')));print(blob.count('FX'),blob.lower().count('opc ua fx'),blob.lower().count('field exchange'));print(blob.count('OPC UA'),blob.count('DDS'),blob.count('container'))"
```

## Existing catalog row and crosswalk anchor (at `9540a155`)

- `OPCUA` row (`bindings/catalog.json:857`, "OPC UA and companion models",
  `EXECUTABLE_SLICE`, layer `industrial`): scope is "One address-space variable written by a
  client and read back by the server over unsecured opc.tcp loopback; no companion models,
  subscriptions, methods or security policies". There is no PubSub, no TSN, no field-level
  surface anywhere in the catalog.
- Crosswalk `specification/references.md:26` — "OPC UA Companion Specifications"
  (`NOT_VERIFIED`, "each companion specification is its own edition"). No FX entry.

The industrial-HPC convergence leg (AB-08) is therefore unmapped: the row is a loopback client/
server read, while the survey anchor describes FX as extending OPC UA to field level with
deterministic pub/sub over TSN.

## Dated public sources (fetched 2026-12-21; public sources only)

The survey anchor is "active multi-vendor programme through 2025–2026", with no FX version or
date recorded. The following public OPC Foundation sources were fetched on 2026-12-21 to date
the record beyond the survey. They are publisher statements about their own programme; the
licensed specification texts were **not** read, and nothing below is a claim about licensed
specification contents.

1. **OPC Connect, "Field Level Communications Corner – March 2025"** —
   <https://opcconnect.opcfoundation.org/2025/03/field-level-communications-corner-march-2025/>
   (fetched 2026-12-21). Reports "Completion of OPC UA FX Specifications RC V1.00.03" — a
   **release candidate** (not a published edition) revising Parts 10000-80 (UAFX Overview and
   Concepts), 10000-81 (Connecting Devices and Information Model), 10000-82 (Networking, LLDP
   modelling via OPC 10000-22), 10000-83 (Offline Engineering) and 10000-84 (Profiles). Also
   announces the FLC conference "Extending OPC UA to the Field, including TSN & 5G" at
   Hannover Fair, 2025-04-02.
2. **OPC Connect, "Field Level Communications Corner – June 2025"** —
   <https://opcconnect.opcfoundation.org/2025/06/field-level-communications-corner-june-2025/>
   (fetched 2026-12-21). Reports a live multi-vendor **Controller-to-Controller (C2C)** demo at
   SPS Italia 2025 (Parma): 16 controllers from different manufacturers on Ethernet/Ethernet-TSN
   switches, with OPC UA FX connections configured by connection managers; the page describes
   the demo's UAFX connections as carrying real-time and safety-critical data (publisher wording
   about their own demonstrator — not adopted as any OAIF claim). Records the FLC Architecture
   WG leadership transition toward "the OPC UA FX technical roadmap for Controller-to-Device
   (C2D) and Device-to-Device (D2D) interoperability", the FLC Prototyping WG preparing C2D
   prototyping and multi-vendor plug fests, and 2025 face-to-face meeting dates (March
   Washington D.C., June Festo, September NXP Austin, November Europe).
3. **OPC Foundation technical paper, "OPC UA for Field Level Communication – A Theory of
   Operations"** —
   <https://opcfoundation.org/wp-content/uploads/2020/11/OPCF-FLC-Technical-Paper-C2C.pdf>
   (URL path dated 2020-11; located via web search 2026-12-21, full text not re-read). Per the
   search-visible text: the specifications are identified with OPC UA FX (Field eXchange); the
   first FX release (Version 1) focuses on Controller-to-Controller; FX makes use of OPC UA
   PubSub without preventing the existing client/server mechanisms.

## Field-level PubSub / sub-variant status (as recorded from the above)

- **Transport model:** field-level exchange rides on **OPC UA PubSub** (alongside client/server),
  per source 3; the survey's anchor adds "deterministic pub/sub over TSN". TSN appears in the
  programme's own framing (source 2's demo infrastructure: Ethernet/TSN switches; source 1's
  conference title "including TSN & 5G").
- **C2C (Controller-to-Controller):** the most mature variant — specification parts revised in
  RC V1.00.03 (source 1, March 2025) and a 16-controller multi-vendor demo (source 2, June 2025).
- **C2D (Controller-to-Device) / D2D (Device-to-Device):** the recorded active roadmap as of
  June 2025 — architecture-WG roadmap and Prototyping-WG preparation (source 2). Not stated as
  complete by any source read here.
- **Edition status:** the latest recorded state is a **release candidate** (RC V1.00.03,
  March 2025); no published final edition is asserted by any source read here. Beyond these
  sources, FX version/edition detail is UNVERIFIED.
- **OAIF-side status:** zero catalog coverage (probe above); the only OPC UA surface is the
  loopback uint32 client/server row; GSDV-16 (QoS vocabulary) and GSDV-21 (real-time execution)
  remain refine-only (`research/global-sdv-coverage-2026-12-18/dispositions.md:531,536`), and GSDV-18/-19 are deferred needing licensed
  editions and (for TSN timing) hardware (`research/global-sdv-coverage-2026-12-18/dispositions.md:533-534`).

## Cross-reference to the standards-body tracker (no duplication)

`research/standards-body-alignment-2026-12-21.md` (issue #368, W6) already records **OPC UA FX**
as owner-admission proposal #2 (zero hits for `opc ua fx` and `field exchange` at `6724cbac`;
no FX version recorded in the survey). That tracker owns the body-level position; this record
adds the dated public-source status (parts, RC, C2C/C2D/D2D variants) and the AB-08 probe
reproduction, per the tracker's own refresh procedure (a refresh is a new dated record). Any
future catalog row or crosswalk entry remains an owner-admission proposal, not a change.

## What this record does NOT claim

- No catalog row, crosswalk entry or planned row was added, changed or admitted.
- No claim about licensed OPC UA FX specification contents (not read); RC V1.00.03 is recorded
  as a release candidate per its source, not as a published edition.
- No real-time, determinism or QoS performance claim. Vendor-demonstrator wording ("real-time
  data", "safety-critical data" in source 2) is attributed to the publisher and not adopted;
  hardware/timing obligations stay hardware-dependent (GSDV-19), never simulated passes.
- No qualification, conformance, certification or acceptance claim; no OPC Foundation or vendor
  affiliation, membership or endorsement.
- No reviewer, approver or signer identity is named or implied.