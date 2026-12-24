# FlexRay/FIBEX and ISO 11783/ISOBUS slice plans — DRAFT, recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT binding-completion record**, authored 2026-12-21 in branch
`gap/issue-343-flexray-fibex-isobus` at `9540a15524f90bdb5ca38d59b2279185bed06eec`
(origin/pre-main). Filed as OAIF issue #343 ("Bind FlexRay/FIBEX and ISO 11783/ISOBUS planned
targets to executable slices"). This record changes no catalog state: both rows stay
`PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` with `profile: null` and `exercise_kind: null`, and
admission of any slice, profile or row change is **owner-gated**. Nothing here is a qualification,
conformance, adoption or approval claim. Per the campaign's hard constraint, **no licence-encumbered
FIBEX or ISO 11783 bytes, schemas or copied text appear in this record or anywhere in this
tranche**; only public bibliographic facts and the catalogue's own measured audit grounds are
referenced, and both licence prerequisites are recorded as measured, **external-blocked**, not
decided.

## Measured catalog state at `9540a15`

Re-measured on this branch (the issue body was pinned to `6724cbac`, when main == pre-main;
pre-main had since moved to `9540a15` and main was still at `6724cba` at that measurement):
The two refs were rejoined on 2026-12-23, when `main`, `pre-main` and `4.0.0` each moved to
`3ad02586d0d127b2b7e91409037bda42ce0dcc2e` -- `git ls-remote --heads origin` from any checkout of that
date. Nothing in the facts below depends on which of them a reader stands on.

- `git diff 6724cbac..HEAD -- bindings/catalog.json` is empty: the catalogue is unchanged between
  the issue's pinned revision and this branch's base, so every catalog fact the issue body states
  still holds here.
- Entry census (Grep count over `bindings/catalog.json`): 120 entries, 47 `PLANNED_NOT_TESTED`,
  73 `EXECUTABLE_SLICE`. Re-measure with
  `grep -c '"state": "PLANNED_NOT_TESTED"' bindings/catalog.json` (47) and the matching
  `EXECUTABLE_SLICE` probe (73) at this revision.
- `vehicle_network` carries 11 rows; re-measure with
  `grep -c '"layer": "vehicle_network"' bindings/catalog.json`.

| Row id | Catalog anchor at `9540a15` | State | Evidence basis | profile | exercise_kind |
| --- | --- | --- | --- | --- | --- |
| `FLEXRAY` | `bindings/catalog.json:508` | `PLANNED_NOT_TESTED` | `NO_SLICE_RECORDED` | `null` | `null` |
| `ISOBUS` | `bindings/catalog.json:579` | `PLANNED_NOT_TESTED` | `NO_SLICE_RECORDED` | `null` | `null` |

Row fields: `FLEXRAY` — name "FlexRay / FIBEX", reference
`https://www.asam.net/standards/detail/mcd-2-net/`, qualification prose "Right-cleared network
descriptions, slots, cycles and frame timing". `ISOBUS` — name "ISO 11783 / ISOBUS", reference
`https://www.aef-online.org/`, qualification prose "Agricultural vehicle functions,
task/controller semantics, hardware". Both `scope` fields carry the 2026-12-20 audit grounds
quoted in the sections below. The sibling `J1939` row (`bindings/catalog.json:543`) is already
`EXECUTABLE_SLICE` with profile `j1939_tp_bam_u32`, which matters for the ISOBUS design below.

## Industry anchors and their limits

Survey-sourced anchor (FIBEX): the verified industry survey
(`inputs/industry-sdv-stack-survey-2026-12-21.md` of the 2026-12-21 gap study) at lines 86–88
records **FIBEX** as an ASAM XML network description for fieldbuses/multi-ECU networks (derived
from OTL) carrying E2E/timing/frame descriptions, contract relevance **MEDIUM**, explicitly
"network-topology data description, not semantic service contracts". The survey also ranks the
ASAM MCD family (which includes FIBEX) as precedent #3 for portable, tool-interoperable
description standards. FlexRay itself appears in the survey only as an AUTOSAR ClassicPlatform bus
name (line 13). These anchors are not re-derived here; the survey's NON-CLAIMS list items are not
asserted anywhere in this record.

**Correction to the package brief's premise.** The tasking prompt stated that the survey anchors
for *both* rows live in the industry survey. A case-insensitive probe for
`ISOBUS|11783|agricultur` over `inputs/industry-sdv-stack-survey-2026-12-21.md` returns **zero
hits** (positive control in the same probe family: `FIBEX` matches at line 86, so the probe is not
vacuous). The ISOBUS anchors live instead in `inputs/oaif-coverage-inventory-2026-12-21.md:36` (study input, never committed here)
(vehicle_network family listing "ISO 11783 / ISOBUS (P)") and in the gap report's §2
vehicle_network table (`GAP-REPORT.md:87` (study output, never committed here): "ZARC has ISOBUS virtual-verification workflows; OAIF
row unplanned-for-test"). The FIBEX half of the premise holds; the ISOBUS half is sourced from the
coverage inventory and gap report, not the survey.

GAP-REPORT §2 (vehicle_network, `GAP-REPORT.md:86–87`) — the issue's cited anchors: FlexRay/FIBEX
is "Agent (slice) + External (FIBEX licence text is member-gated)"; ISO 11783/ISOBUS is
"Agent + External (ISO catalogue access)". Both are network-description targets under the issue's
framing, not semantic service contracts.

## ZARC peer evidence (measured at `d72a26ab`)

`git -C ../ZARC ls-tree -r --name-only d72a26ab0dd58f952e36434b551605e1d34c30ae -- <paths>` (read-only, run
from a checkout of zarc-labs/OAIF with a sibling clone of zarc-labs/ZARC at ../ZARC) confirms every
peer path the issue cites exists at that revision, which was checked on 2026-12-23 to be reachable on the
zarc-labs/ZARC remote (`gh api repos/zarc-labs/ZARC/commits/d72a26ab` resolves):

- `src/engineering/simulation/communication_flexray.py` — module docstring: "Bounded FlexRay
  static-slot observation contract, not a controller or PHY" (SPDX Apache-2.0 header). Its `Slot`
  bounds a frame id to 1..2047, a channel to A/B, a cycle repetition to the set
  (1, 2, 4, 8, 16, 32, 64) and a payload size to whole words in 2..254; `StaticSchedule` refuses
  unallocated slots and overlapping static slots. This is a schedule-observation contract, not a
  FlexRay controller or PHY.
- `src/engineering/simulation/isobus_gateway.py` — "Synthetic read-only ISOBUS gateway mappings;
  no implement control or bus I/O" (SPDX Apache-2.0). Its `Mapping`/`Gateway` bound a PGN to
  0..0x3FFFF, enforce the PDU1/PDU2 destination rules, a source address bound of 0..253, a
  single-frame payload bound of 1..8 bytes, and an authorization + version gate on `observe`.
- `src/runtime/core/bindings/flexray/` — exists as a directory; at `d72a26ab` it carries
  `observer.hpp` (the issue cites the path; the tree listing shows the one member).
- Tests: `tests/simulation/test_communication_flexray.py`, `test_flexray_dimensions.py`,
  `test_isobus_gateway.py`, `test_isobus_dimensions.py` — all present at `d72a26ab`.

The peer code is **cited, not copied**: ZARC is a separate repository, and every landed OAIF slice
is self-contained in this repository. The peers are constructibility evidence for the two designs
below (GAP-REPORT §2: "an OAIF slice is constructible against a known-good peer"), never runtime
dependencies.

## OAIF-side measured absence (why no slice exists yet)

- `research/catalog-test-inventory-2026-12-21.md` (decision D-05): `FLEXRAY` is one of the 12
  planned rows never mentioned in any test file; a case-insensitive probe for `flexray`/`fibex`
  over `oaif/*.py`, tests/, tck/, conformance/, `sdk/`, examples/ and extensions/
  returned zero hits at that record's revision (positive control recorded there: the same probe
  form finds `franca` and `dds`).
- `tests/test_catalog_dispositions.py` `FlexRayDispositionLock` locks the row's recorded state and
  that measured absence. Its scan surface is `oaif/*.py` and `tests/test_*.py` only
  (`tests/test_catalog_dispositions.py:33–36, 78–93`), so this research/ record naming
  FlexRay/FIBEX/ISOBUS does not trip the lock; but any future test file or oaif/ module carrying
  a FlexRay-shaped token **must** move the row, the catalogue census, the README and the inventory
  record together, exactly as the lock's failure messages state. The lock names no ISOBUS row.
  Measured on this branch: a case-insensitive probe for `isobus|11783` over tests/ returns zero
  hits, and the row id itself appears in no test file; the inventory's 12-never-mentioned list does
  not include `ISOBUS` because the loose tier's `iso` token matches `tests/test_interop_matching_semantics.py`,
  `tests/test_environment_record.py` and `tests/test_architecture_inventory.py` — mentions of ISO
  standards generally, not of ISOBUS. Mention is not exercise (the inventory's own rule), so the
  ISOBUS row has no test behind it; its catalog scope prose at `bindings/catalog.json:590` is the
  measured grounds.
- `oaif/register.py:225` maps `ISOBUS` to the "Commercial vehicles" mission domain via
  `TARGET_DOMAIN`; `FLEXRAY` has no such override and derives its domain from its layer.
- Per `bindings/README.md:15`, `python -m oaif binding-catalog --remaining` partitions the 47-row
  `implementation_backlog`; both rows are members. (The command was not run here: the campaign's
  no-local-builds directive limits non-git local commands to the freeze-manifest pair; the
  partition membership is measured from the catalogue rows' own state fields instead.)

## Slice-design DRAFT — `FLEXRAY` (proposed profile id `flexray_static_slot_u32`, NATIVE)

**Not applied. Draft only; admission owner-gated.** Design constrained by
`bindings/README.md:19`: exactly one read-only uint32, no specialized profiles or facets.

1. **Representation.** The observation travels as the leading payload bytes of one static-segment
   frame inside a **repository-authored bounded static-slot schedule description** — a plain data
   structure in this repository, in the manner of the landed `dbc_signal_u32` and
   `a2l_description_u32` slices (repository-authored description text, no external schema import).
   The parameter domains used (frame id 1..2047, channel A/B, cycle repetition, whole-word payload
   sizes) are **public bibliographic FlexRay facts**, independently corroborated by the ZARC peer's
   `Slot` bounds at `d72a26ab`; no FIBEX XML/XSD is ingested, no ASAM schema byte is committed, and
   no normative text is reproduced.
2. **Exercise.** One in-process exchange: a schedule carries the uint32 in a declared static slot;
   an observer recovers the payload at the declared (channel, frame id, cycle) position; the
   exchange repeats deterministically over the declared cycle set.
3. **Refusal cases (mirroring the peer's contract shape).** Unallocated slot, overlapping static
   slot, out-of-range frame id, odd (non-whole-word) payload size, cycle outside the declared
   repetition — each must be refused, per the repository's exactness rule for binary/text profiles.
4. **Peer posture.** Self-contained in-repo producer/consumer like every landed NATIVE slice; the
   ZARC `StaticSchedule` is constructibility evidence only.
5. **Non-claims.** No FlexRay controller, PHY, bus timing, global time (GT), media redundancy,
   cluster startup, E2E profile, or FIBEX parsing/import surface. Frame *timing* and any
   hardware-obligation limb (FlexRay-capable controller or authorised simulation host) are
   **hardware-dependent** and are never a simulated pass; they stay in the qualification prose,
   out of the slice.

**Evidence path to admission (draft):** owner clears the ASAM licence tier → if FIBEX descriptors
are in scope for the row, the licensed text is obtained out-of-band by the owner and never
committed here → the profile, tests and a freeze-manifest event land → the row, the catalogue
census, the README and `FlexRayDispositionLock` move together in that event.

## Slice-design DRAFT — `ISOBUS` (proposed profile id `isobus_tp_u32`, NATIVE)

**Not applied. Draft only; admission owner-gated.**

1. **Transport kinship (public bibliographic fact).** ISO 11783 is built on the SAE J1939 family;
   its transport-layer multiplexing mechanics are the J1939-21 TP.CM/TP.DT pattern already
   exercised in-repo by the landed `j1939_tp_bam_u32` slice (can-j1939 2.0.12 over python-can 4.6.1
   virtual bus, `bindings/catalog.json:543`). The draft slice therefore needs **no new pin**.
2. **Exercise.** Carry one uint32 as the leading payload bytes over the already-pinned stack in the
   transport forms ISOBUS multi-frame PGNs rely on: the single-frame form and the segmented
   TP.CM/TP.DT form, with byte-for-byte reassembly at the peer, repeat determinism, and an
   oversized-payload refusal — structurally parallel to, and not a duplicate of, the J1939 slice's
   broadcast case.
3. **Hard boundary (external-blocked limb).** The ISO 11783 PGN table itself is normative
   11783-2 content. Until ISO catalogue access lands, **every PGN the slice uses must be recorded
   as a review-scoped proprietary identifier and never presented as an 11783 PGN**; a slice
   claiming 11783 PGN semantics, task/controller semantics, VT/TEU, device variables or the ISOBUS
   file transfer is **external-blocked**, exactly as the row's own measured grounds state
   (`bindings/catalog.json:590`: authoring the 11783 PGN table in this repository "is not a
   reference exercise against a published implementation").
4. **Peer posture.** The ZARC `Gateway`/`Mapping` observe contract at `d72a26ab` (PDU1/PDU2 rules,
   single-frame bound, authorization gate) is the known-good peer for the mapping layer — cited,
   not copied; the in-repo slice stays self-contained.
5. **Non-claims.** No VT/TEU, task controller, implement control, ISOBUS database, physical bus,
   baud rate, or AEF conformance; hardware obligations (ISOBUS-capable ECU or authorised bench) are
   **hardware-dependent**, never a simulated pass.

**Evidence path to admission (draft):** owner obtains the ISO 11783 edition and AEF database
access → the PGN scope is re-drafted against the published table out-of-band → profile, tests and
freeze-manifest event land → row, census and README move together.

## External prerequisites, recorded per row (measured, not decided)

### FLEXRAY

| Prerequisite | Measured ground (2026-12-20 audit, quoted from the row/record) | Status |
| --- | --- | --- |
| ASAM licence tier for FIBEX normative content | ASAM license page measured http 200, title "License Terms": ASAM products "constitute intellectual property belonging to ASAM e.V. and protected by copyright law", acquired "as purchasers or by becoming ASAM members" (`research/reference-audit-2026-12-20.md:350`; `bindings/catalog.json:519`); MCD-2 NET v4.1.2 listed "Free of charge for members" | **external-blocked** (member-gated) |
| FlexRay specification from its current publisher | `flexray.com` and `www.flexray.com` measured http 403, resolving to a domain-parking page (`bindings/catalog.json:519`) | **external-blocked** |
| FlexRay-capable controller or authorised simulation host | qualification-prose limb; hardware-dependent | **hardware-dependent**, never a simulated pass |

### ISOBUS

| Prerequisite | Measured ground (2026-12-20 audit, quoted from the row/record) | Status |
| --- | --- | --- |
| ISO 11783 edition | `iso.org` measured http 403 under both user agents (`bindings/catalog.json:590`) | **external-blocked** |
| AEF ISOBUS database / conformance access | `aef-online.org` measured http 200 with membership-framed navigation ("Core Members", "AEF ISOBUS Database", "Conformance Test", "Plugfest"); access not obtained (`bindings/catalog.json:590`) | **external-blocked** |
| ISOBUS-capable ECU or authorised bench | qualification-prose limb; hardware-dependent | **hardware-dependent**, never a simulated pass |

No licence position is decided or assumed here; the above records the measurements as they stand.

## Row-proposal DRAFTS (NOT applied to `bindings/catalog.json`)

The catalogue's own gate refuses a planned row claiming an exercised evidence basis
(`research/catalog-test-inventory-2026-12-21.md:62`), so these proposals keep `state`,
`evidence_basis`, `profile`, `profile_version` and `exercise_kind` untouched and propose only the
`scope`/`qualification` prose that a future admission event would carry. Nothing below is edited
into the catalogue by this tranche.

- **FLEXRAY** — proposed `scope` addendum (once a slice lands under a cleared licence): name the
  repository-authored static-slot schedule description, the single uint32 in the declared static
  payload, the refusal cases, and the explicit noncoverage (controller, PHY, timing, E2E, FIBEX
  parsing); proposed `qualification` refinement keeps the hardware limbs (slots/cycles/frame timing
  on authorised hardware) and the ASAM licence tier as admission prerequisites. Until then the row
  stays exactly as measured at `bindings/catalog.json:508`.
- **ISOBUS** — proposed `scope` addendum (once transport-form slice lands): name the pinned
  can-j1939 transport forms, the review-scoped proprietary PGN status of every identifier used, and
  the explicit noncoverage (11783 PGN semantics, VT/TEU, task controller, file transfer, physical
  bus); proposed `qualification` refinement keeps ISO catalogue access, AEF access and the bench
  limb as admission prerequisites. Until then the row stays exactly as measured at
  `bindings/catalog.json:579`.

## What this record does NOT do

It flips no catalog row, admits no slice, adds no dependency, runs no build or test, reproduces no
licence-encumbered FIBEX or ISO 11783 content, and claims no qualification, conformance, adoption
or approval. The two designs are drafts pending owner admission; the licence and catalogue-access
prerequisites are recorded as measured external-blocked facts, not decisions. Any future admission
must move the row, the catalogue census, the README and the disposition locks together, as a
freeze-manifest event.