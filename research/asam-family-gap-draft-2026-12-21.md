# ASAM family completion — ODS / OpenLABEL / OpenCRG draft row-proposals and binding-scope drafts — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT research record plus three DRAFT row-proposals and three DRAFT binding-scope
sketches**, authored 2026-12-21 in branch `gap/issue-352-asam-family` at
`9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main at branch creation). Filed as OAIF
issue #352 ("ASAM family completion: ODS, OpenLABEL, OpenCRG catalog rows + binding drafts").
This record admits nothing: `bindings/catalog.json` is a frozen byte surface pinned by
`governance/baseline-4.0.0.json`, catalog extension is an owner act (freeze-manifest event), and
`specification/core.md:5` places RFC 2119 terms under "subject to normative approval". No
licence-encumbered bytes are committed here; only public bibliographic facts (name, family,
publisher role) are referenced, sourced from the industry survey and the repository's own dated
reference audit. Nothing in this record is an admission, a mapping decision, a qualification, a
conformance claim or an approval.

## What this record is not

No ASAM affiliation, membership or endorsement is implied. The ASAM ODS, OpenLABEL and OpenCRG
normative texts were **not read** — they are member/purchase-gated per the repository's own dated
licence audit (part 3 below) — so every scope sketch here comes from the survey anchor and the gap
report, not from clause-level surveys. No version, edition or revision of any of the three is
asserted; all editions are `NOT_VERIFIED` in this record. No licence is claimed cleared, and no
licence terms are quoted as more than what the dated audit already measured.

## 1. Absence probes and positive controls at the PR's base revision

The issue measured at `6724cbac`. The PR base is `9540a15524f90bdb5ca38d59b2279185bed06eec`
(origin/pre-main at branch creation, 2026-12-21); the probes were re-run there so the record is
pinned to the revision it ships on. The catalog census holds at the new base: 120 entries,
73 `EXECUTABLE_SLICE`, 47 `PLANNED_NOT_TESTED`, 0 qualified. Probe form, as the issue prescribes:
count of term in `json.dumps(catalog)`. Command and output, measured 2026-12-21 in the worktree
of this branch:

```sh
python - <<'EOF'
import json
c=json.load(open('bindings/catalog.json',encoding='utf-8'))
s=json.dumps(c)
for term in ["ODS","OpenLABEL","OpenCRG","SOME/IP","ISO 15118","container","ASAM"]:
    print(term, s.count(term))
EOF

ODS 0
OpenLABEL 0
OpenCRG 0
SOME/IP 6
ISO 15118 5
container 7
ASAM 44
```

The three AB probes return zero; the issue's positive controls reproduce exactly
(`SOME/IP` -> 6, `ISO 15118` -> 5, `container` -> 7). The zero is therefore a measurement, not a
broken probe. A broader control shows the probe is not blind to the ASAM token itself: `ASAM`
matches 44 times at this base. The issue's premise is factually TRUE at both the filed and the PR
base revision; no premise correction is needed.

## 2. Current state — the ASAM legs that exist, and the unmapped remainder

ASAM rows in `bindings/catalog.json` at `9540a15` (row ids and states read directly from the
register):

| Row id | Name | Layer | State | Profile | exercise_kind |
| --- | --- | --- | --- | --- | --- |
| `XCP` | ASAM XCP | measurement | EXECUTABLE_SLICE | `xcp_can_u32` | NATIVE |
| `A2L` | ASAM MCD-2 MC / A2L | measurement | EXECUTABLE_SLICE | `a2l_description_u32` | NATIVE |
| `MDF` | ASAM MDF | measurement | EXECUTABLE_SLICE | `mdf_channel_u32` | NATIVE |
| `ODX` | ASAM ODX | diagnostic | EXECUTABLE_SLICE | `odx_dop_u32` | NATIVE |
| `OTX` | ASAM OTX | diagnostic | PLANNED_NOT_TESTED | null | null |
| `SOVD` | ASAM SOVD | diagnostic | PLANNED_NOT_TESTED | null | null |
| `OSI` | ASAM OSI | simulation | EXECUTABLE_SLICE | `osi_sensor_view_u32` | NATIVE |
| `OPENSCENARIO` | ASAM OpenSCENARIO / OpenDRIVE | simulation | EXECUTABLE_SLICE | `openscenario_u32` | NATIVE |
| `FLEXRAY` | FlexRay / FIBEX | vehicle_network | PLANNED_NOT_TESTED | null | null |

The measurement family (MDF/XCP/A2L) and the OpenX simulation leg (OSI, OpenSCENARIO/OpenDRIVE)
are spanned; **ODS, OpenLABEL and OpenCRG have no row at all** — not a planned row, not even a
prose mention. This matches the gap report's AB-01..AB-03 records verbatim in substance
(GAP-REPORT §3, lines 165–167 of the 2026-12-21 gap study):

- **AB-01 ASAM ODS** — test-data infrastructure interface; "a portable-description precedent
  OAIF's measurement family (MDF/XCP/A2L present) does not span". Actionability: owner (catalog
  extension = frozen-surface change) + agent draft.
- **AB-02 ASAM OpenLABEL** — OpenX family, sensor/label annotation; "OAIF has ONNX/DLPack/Arrow
  but no annotation-schema target". Owner + agent.
- **AB-03 ASAM OpenCRG** — OpenX family, road surface; minor, simulation completeness. Owner + agent.

Survey anchors (`industry-sdv-stack-survey-2026-12-21.md` of the same gap study; the survey's own
NON-CLAIMS list is not asserted here): "ODS: open test-data management server standard" (Layer 6,
ASAM MDF/MF4/ODS/MCD item, survey line 96); "OpenLABEL: sensor/label annotation" inside the ASAM
OpenX family item (survey line 102); OpenCRG named in the same OpenX family item (survey line 100)
and characterised as "road surface" by the gap report's AB-03. The survey's precedent list item 3
records the ASAM MCD family as "portable, tool-interoperable description standards with conformance
tooling" — the family precedent this record's rows extend.

## 3. Licence status per standard — all member/purchase-gated; clearance is a prerequisite

Measured grounds, taken only from the repository's dated audit `research/reference-audit-2026-12-20.md`
(no new fetches were made for this record):

- The audit's rights table (lines 350, 353) records that ASAM's License Terms page, measured http
  200 on 2026-12-20 with title "License Terms", states that ASAM products "constitute intellectual
  property belonging to ASAM e.V." and are licensed to purchasers or members. That determination
  was written for the FIBEX and OTX rows but is a property of ASAM products as a class; it applies
  to ODS, OpenLABEL and OpenCRG identically **as a presumption only** — this record makes no
  per-standard rights determination beyond it.
- The audit's `SOVD` row note (line 354) records the concrete member-gated download pattern:
  "ASAM SOVD v 1.0.0 (Free of charge for members)" beside a "(Free of charge)" release — i.e. ASAM
  separates member-free downloads from other distribution in practice.
- The gap report §9 wall census (as quoted by issue #366) records "ASAM normative tables
  member-gated (SOVD, OTX, FIBEX rows)" among the measured access walls.

**Per-standard note (all three share one posture):** ODS, OpenLABEL and OpenCRG normative texts are
treated as **member/purchase-gated until proven otherwise**; no public/open redistribution right
has been measured for any of them, so **licence clearance is a hard prerequisite** for any row
admission that would cite edition-specific structures, and a hard prerequisite for any future
slice whose scope text would transcribe schema or clause content. The licensing-tier strategy for
ASAM membership belongs to issue #366's work (licence tiers; not edited here — cross-reference
only). No licence claim is made anywhere in this record, and no licence-encumbered byte was
fetched or committed.

Reference-URL honesty: the three standards' ASAM detail-page slugs were **not** measured for this
record (ASAM has moved slugs before — the audit's corrections table records four, e.g.
`/detail/odx/` -> `/detail/mcd-2-d/`). The row proposals below therefore cite only
`https://www.asam.net/standards/`, which the audit measured http 200 on 2026-12-20 (line 285), and
flag the per-standard detail slug as an admission prerequisite.

## 4. DRAFT row-proposals — for owner review; NOT admitted, NOT in the catalogue

All three are proposed as `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`: no executable slice exists,
no rights-cleared text is held, and the catalogue's own gate refuses unsupported states. Layer and
id are proposals — the `layer` field is free text and the observed vocabulary includes
`measurement`, `data` and `simulation`. The catalogue's existing ASAM rows all use regions
`["global", "Europe"]`; the same is proposed here.

### 4.1 ODS — ASAM ODS (test-data management)

```json
{
  "id": "ODS",
  "name": "ASAM ODS",
  "layer": "measurement",
  "regions": ["global", "Europe"],
  "reference": "https://www.asam.net/standards/",
  "state": "PLANNED_NOT_TESTED",
  "evidence_basis": "NO_SLICE_RECORDED",
  "profile": null,
  "profile_version": null,
  "scope": "DRAFT. No executable OAIF binding qualified in this candidate. Scope from the survey anchor (industry-sdv-stack-survey-2026-12-21, Layer 6 ASAM MDF/MF4/ODS/MCD item) only: ODS is ASAM's open test-data management server standard, the portable-description precedent the MCD family established and the measurement family's (MDF/XCP/A2L present) unmapped remainder. The ODS normative text was not read (member/purchase-gated per the reference audit of 2026-12-20); no edition is asserted. The ASAM detail-page slug is unmeasured; the index above is the measured citation. A future row must state that its data-model description is transcribed from a rights-cleared, edition-identified copy held under an explicit redistribution right, and that no ODS server, database, client session, network exchange or test-data workflow is implied until a slice is built and tested.",
  "qualification": "Obtain the rights-cleared ODS text and edition, probe for a pinned host-side ODS data-model artifact, then qualify a single-uint32 descriptor projection against an independent ODS implementation; no server or conformance claim is established by a slice",
  "qualification_state": "NOT_ASSESSED_BY_REFERENCE_TOOL",
  "exercise_kind": null
}
```

Layer note for the owner: `measurement` places the row beside MDF/XCP/A2L, matching AB-01's
framing of ODS as the measurement family's unmapped test-data leg; a distinct `test_data` layer is
equally admissible since `layer` is free text. Owner's call; this record proposes, not decides.

### 4.2 OpenLABEL — ASAM OpenLABEL (sensor/label annotation)

```json
{
  "id": "OPENLABEL",
  "name": "ASAM OpenLABEL",
  "layer": "data",
  "regions": ["global", "Europe"],
  "reference": "https://www.asam.net/standards/",
  "state": "PLANNED_NOT_TESTED",
  "evidence_basis": "NO_SLICE_RECORDED",
  "profile": null,
  "profile_version": null,
  "scope": "DRAFT. No executable OAIF binding qualified in this candidate. Scope from the survey anchor (industry-sdv-stack-survey-2026-12-21, Layer 6 ASAM OpenX family item) only: OpenLABEL is the OpenX family's sensor/label annotation format, the annotation-schema target the data layer's serialisation formats (JSON, CBOR, protobuf, Arrow, ...) and the ai_hpc rows (ONNX, DLPack) do not cover. The OpenLABEL normative text and schema were not read (member/purchase-gated per the reference audit of 2026-12-20); no edition is asserted. The ASAM detail-page slug is unmeasured; the index above is the measured citation. A future row must state that its annotation-schema description is transcribed from a rights-cleared, edition-identified copy held under an explicit redistribution right, and that no annotation tool, sensor rig, ground-truth pipeline, dataset or perception-model training exercise is implied until a slice is built and tested.",
  "qualification": "Obtain the rights-cleared OpenLABEL text and schema edition, then qualify a single-uint32 label-class projection against an independent annotation toolchain; no annotation-conformance or dataset claim is established by a slice",
  "qualification_state": "NOT_ASSESSED_BY_REFERENCE_TOOL",
  "exercise_kind": null
}
```

Layer note: `data` groups the row with the register's schema/serialisation-format family, per
AB-02's "annotation-schema target" framing; `ai_hpc` is the alternative if the owner weighs the
perception-training adjacency over the schema character. Owner's call.

### 4.3 OpenCRG — ASAM OpenCRG (road surface)

```json
{
  "id": "OPCRG",
  "name": "ASAM OpenCRG",
  "layer": "simulation",
  "regions": ["global", "Europe"],
  "reference": "https://www.asam.net/standards/",
  "state": "PLANNED_NOT_TESTED",
  "evidence_basis": "NO_SLICE_RECORDED",
  "profile": null,
  "profile_version": null,
  "scope": "DRAFT. No executable OAIF binding qualified in this candidate. Scope from the survey anchor (industry-sdv-stack-survey-2026-12-21, Layer 6 ASAM OpenX family item) and the gap report AB-03 only: OpenCRG is the OpenX family's road-surface description standard, the minor simulation-completeness leg beside OSI and OpenSCENARIO/OpenDRIVE. The OpenCRG normative text was not read (member/purchase-gated per the reference audit of 2026-12-20); no edition is asserted. The ASAM detail-page slug is unmeasured; the index above is the measured citation. A future row must state that its surface-model description is transcribed from a rights-cleared, edition-identified copy held under an explicit redistribution right, and that no vehicle dynamics, tire model, road-geometry semantics, simulator or driving exercise is implied until a slice is built and tested.",
  "qualification": "Obtain the rights-cleared OpenCRG text and edition, then qualify a single-uint32 surface-parameter projection against an independent CRG reader; no road-surface or dynamics claim is established by a slice",
  "qualification_state": "NOT_ASSESSED_BY_REFERENCE_TOOL",
  "exercise_kind": null
}
```

## 5. Binding-scope drafts — what an executable slice would bind at the OAIF contract level

Each sketch below is **DRAFT** and obeys the register's single-slice convention verbatim
(`bindings/README.md:19`): "Each implemented candidate reference profile carries **exactly one
read-only uint32 property or event**, in a validated, exact-pinned OAIF contract, WITHOUT
specialized profiles or facets." Profile ids below are proposals; none is implemented, none is
registered, and no host artifact has been probed for any of them (that probe is itself an
admission prerequisite, recorded as such in each row's qualification text). Native-slice tests
will need CI-exported headers per `README.md:101-102` where a native toolchain is involved; agent
verification for such a future slice is repo-parses plus PR CI, never a local build.

### 5.1 ODS — candidate profile `ods_descriptor_u32` (NATIVE, model-kind)

- **Contract-level shape:** a repository-authored minimal ODS data-model description (model
  elements and attributes as an in-memory projection) carrying one read-only uint32 in a single
  attribute slot; encode/decode round-trip of that slot through the projection; refusal of
  out-of-domain values, unknown attribute names and non-canonical width declarations.
- **Explicit non-goals:** no ODS server, database, client session, SQL or network exchange; no
  measurement-object semantics, no channel/sequence composition, no ODS API conformance; no
  vendor test-data migration.
- **Prerequisites:** rights-cleared, edition-identified ODS text; a probed pinned host artifact
  (none is known to exist — the survey names ODS as a server standard, and no Python ODS
  implementation was probed for this record); the measured detail-page slug for the row.
- **Honesty:** an ODS slice that binds only a repository-authored descriptor projection proves an
  exercise ran against a self-authored document — exactly the ceiling the register already records
  for `ODX` and `A2L` ("HOST_BINDING_ONLY" prose), and no more.

### 5.2 OpenLABEL — candidate profile `openlabel_label_u32` (MODEL, model-kind)

- **Contract-level shape:** a repository-authored minimal annotation document whose one
  load-bearing field is a single uint32 label-class identifier; strict producer/consumer
  representation (the register's canonical-refusal discipline applies); round-trip through the
  projection with refusal of out-of-domain identifiers and unknown members.
- **Explicit non-goals:** the published OpenLABEL schema is **not** the binding target (it is
  member/purchase-gated and unprobed); no sensor data, 3D geometry, timestamp or frame semantics;
  no annotation-tool interoperability; no dataset, ground-truth or perception-model training
  exercise.
- **Prerequisites:** rights-cleared OpenLABEL schema edition; if the owner admits the row, the
  future slice must say whether it projects the published schema or a repository-authored analogue
  — the register's `OSI` row is the precedent for the honest wording in either case.

### 5.3 OpenCRG — candidate profile `opcrg_surface_u32` (NATIVE, model-kind)

- **Contract-level shape:** a repository-authored minimal CRG surface record carrying one uint32
  surface parameter (e.g. a single elevation or parameter-row value) in the exact-pinned OAIF
  contract; encode/decode round-trip with strict refusal of out-of-domain values and trailing
  data.
- **Explicit non-goals:** no CRG file-format completeness (the CRG binary/text encodings are
  unprobed), no road-geometry or curvature semantics, no vehicle or tire model, no simulator
  coupling; the register's `OPENSCENARIO` row already names "no road surface model" as a non-goal
  — this row would be the family's completion of that note, not a dynamics capability.
- **Prerequisites:** rights-cleared OpenCRG text and edition; a probed pinned CRG reader artifact
  (none probed for this record); the measured detail-page slug for the row.

## 6. Admission path — owner-gated, recorded for the record

1. Owner decides licence tier per issue #366's strategy (ASAM membership tier) and clears the
   three standards' texts; the measured detail-page slugs are fetched and recorded.
2. Owner admits the three rows into `bindings/catalog.json` (frozen-surface change) and, if
   desired, promotes a row's state only after a real slice exists — the gate refuses unsupported
   states by design.
3. Any row admission or slice addition changes tracked files, so the freeze manifest must be
   republished (`governance/baseline-4.0.0.json`, campaign-status re-measure, republish as LAST
   commit) — never by direct edit.

This tranche changes no catalog state, no baseline status field and no gated file; it adds one
research record only.

## 7. Non-claims

No conformance, qualification, certification or acceptance is claimed for ODS, OpenLABEL or
OpenCRG, or for any existing ASAM row referenced above. No ASAM affiliation or membership. No
licence cleared, purchased or verified; no edition asserted. No runtime, discovery or wire
protocol added. Scope sketches are survey-derived, not clause-level. Every probe above carries its
command, output and the revision `9540a15524f90bdb5ca38d59b2279185bed06eec`; re-measure with the
quoted `json.dumps` probe at any revision to refresh the count.