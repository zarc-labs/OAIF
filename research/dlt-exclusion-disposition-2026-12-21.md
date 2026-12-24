# DLT exclusion disposition — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **recorded disposition**, authored 2026-12-21 in branch `wave4/catalog-dispositions`
under the owner delegation of 2026-12-21 ("Fully implement every requirements from all repos.
Make sure to take every recommended decision on behalf of me"), registered as decision **D-01** in
the campaign's delegated-decision register. No human reviewer, approver or decision-maker is named
or implied anywhere in this record.

This file disposes one technology question. It does not implement, verify, qualify, approve or
enable anything, and enabling DLT is explicitly **not** the disposition taken here.

## The decision

**DLT (AUTOSAR Log and Trace, and the `dlf` file format) is a deliberate exclusion from the
baseline this estate ships — not an oversight.** It is recorded here as an admitted gap with the
named next action below. No DLT logging transport is added to any repository by this decision.

## Measured grounds in this repository (OAIF, at `5c582a988b7b6e1f9401709612879024a53254c2`)

Every absence below was measured with a positive control run in the same block, so an empty result
is a measurement and not a broken probe:

1. **No catalogue row.** A case-insensitive word-boundary probe for `dlt` and `dlf` over the `id`
   and `name` of every row of `bindings/catalog.json` (120 rows) returns no entry. Positive
   control: the same probe form finds the `LIN` and `FLEXRAY` rows in the same file.
2. **No test file.** The same probe over `tests/test_*.py` (68 files at this revision) returns no
   hit. Positive control: the probe form finds `json_u32` in `tests/test_wire_encoding.py` and
   `tests/test_wire_interop.py`.
3. **No implementation.** A case-insensitive repo-wide probe (excluding `.git` and `__pycache__`)
   for `dlt` matches exactly one file, `oaif/native_description.py`, and every match in that file
   is a false positive of substring matching: `FidlTypeCollection` and `FidlTypeDef` contain the
   case-insensitive run `dlT`. There is no DLT token in the file, and none anywhere else in the
   repository. Positive control: the same probe finds `dds` in `oaif/dds_types.py` and `JSON` in
   dozens of files. A prior campaign note that described `oaif/native_description.py` as
   "DLT-shaped" is corrected by this record: it is a Franca/ReqIF description module, and the
   apparent hit was `Fidl**T**ype`.

## Cross-repository grounds (measured 2026-12-21, cited so the disposition is not OAIF-only)

- **ZARC** disables DLT explicitly rather than omitting it:
  `src/runtime/core/bindings/commonapi/commonapi.ini:6` reads `dlt=false`, and
  `src/runtime/core/bindings/commonapi/vsomeip.json:9` -- a ZARC path, not one in this repository reads `"dlt": "false"`. (The campaign
  register cites the second path as `bindings/commonapi/vsomeip.json`; the measured full path
  carries the `src/runtime/core/` prefix. Same file, corrected citation.)
- **ZARC-Studio**: a text-only (`grep -I`) case-insensitive probe for `dlt`/`dlf` over the
  working tree returns zero hits. Positive control: the same probe finds `oaif` in
  `architecture/boundaries.json` and `CHANGELOG.md`. An earlier binary-inclusive scan matched
  `evidence/**/*.png` and `lab/assets/*.hdr`; binary bytes are not text hits and are not counted.

An explicit negative in a sibling configuration reads as a disposition, not as an omission. Three
repositories independently agree on the absence.

## Why this record and not a catalogue row

`bindings/catalog.json` is a frozen byte surface: `governance/baseline-4.0.0.json` pins its
`sha256`, and its state vocabulary (`schemas/binding-catalog.schema.json`) allows exactly
`EXECUTABLE_SLICE` and `PLANNED_NOT_TESTED`. Recording DLT as `PLANNED_NOT_TESTED` would claim a
planned implementation-and-test campaign, which contradicts this decision: DLT is excluded, not
planned. Recording it as anything else would require a schema change, which is a normative act on
a frozen surface. The honest home for a deliberate exclusion is therefore this dated disposition
record, in the research layer where the estate's other dated dispositions live
(research/global-sdv-coverage-2026-12-18/dispositions.md,
`research/reference-audit-2026-12-20.md`). `tests/test_catalog_dispositions.py` locks the measured
absence so a future change cannot silently reverse the exclusion without updating this record.

## Named next action

If DLT re-enters scope in a future baseline revision, the row that re-admits it must arrive with:
(a) a catalogue entry whose own measured scope states what the slice carries, (b) an
implementation-and-test campaign in the same change, because `EXECUTABLE_SLICE` means the
repository includes mandatory executable tests, and (c) a superseding dated disposition record
that cross-references this one. Until then, the estate-side explicit `dlt=false` configuration and
this record are the whole of the DLT disposition, and nothing in this repository may claim DLT
support, absence-of-support beyond this measurement, or a DLT qualification.

## What this record does NOT claim

No conformance, qualification, approval, release-readiness or production claim is made or implied.
The absence measurements above are measurements of this tree at the revisions cited, not of every
past revision, and they settle no question about DLT as a technology.