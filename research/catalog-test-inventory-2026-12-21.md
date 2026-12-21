# Binding-catalogue test-coverage inventory — measured 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **measurement record**, authored 2026-12-21 in branch `wave4/catalog-dispositions` at
`5c582a988b7b6e1f9401709612879024a53254c2` plus this branch's own additions. It answers one
question for the campaign orchestrator: which rows of `bindings/catalog.json` (120 entries) have
no test file behind them, and is the FlexRay/FIBEX row (decision D-05) part of a systematic silent
defect or of a declared backlog. No claim here is a qualification, conformance or approval claim.

## Method, and why the method can be believed

The probe reads `tests/test_*.py` (68 files at this revision — the surface `python -m unittest
discover -s tests` collects, the surface CI's `Required consolidated verification verdict` runs)
and classifies every catalogue row on two tiers:

- **Strict tier.** A row is test-referenced when any test file contains, at a word boundary and
  case-sensitively, its `profile` literal (e.g. `json_u32`) or its exact `id` (e.g. `CAN-CLASSIC`).
  The profile literal is the identity of an executable slice's exercise, so this tier is the
  reliable one for `EXECUTABLE_SLICE` rows.
- **Loose tier.** Adds the row's `name` split into tokens of ≥4 characters or 3-character acronyms,
  matched case-insensitively. This tier measures *mention*, not exercise, and is reported only to
  separate "never mentioned" from "mentioned but not exercised".

Positive controls run in the same block as every absence quoted below:

- strict probe finds `json_u32` in `tests/test_wire_encoding.py` and `tests/test_wire_interop.py`;
- strict probe finds `ifex_event_u32` literally in `tests/test_model_bindings.py`;
- a synthetic token `zzznotatechnology` matches zero files, so the probe is not vacuous.

## Result (measured 2026-12-21)

| Measure | Value |
| --- | --- |
| catalogue entries | 120 |
| `EXECUTABLE_SLICE` | 73 |
| `PLANNED_NOT_TESTED` | 47 |
| strict-tier test-referenced | 72 of 73 executable, 0 of 47 planned |
| strict-tier zero rows | 48 = all 47 planned rows + `WIT-WASI` |
| loose-tier zero rows (never mentioned in any test file) | 12, all `PLANNED_NOT_TESTED` |

### The one executable row the strict probe misses: `WIT-WASI`, and why it is not a gap

`WIT-WASI` (`EXECUTABLE_SLICE`, profile `wit_property_u32`, exercise kind `MODEL`) has no literal
mention in any `tests/test_*.py` file. It is nevertheless exercised: `tests/test_model_bindings.py`
iterates `models.PROFILES` — `for profile,(kind,_) in models.PROFILES.items()` and
`for profile in models.PROFILES` — and `wit_property_u32` is a member of `models.PROFILES`
(measured by import at this revision), so `test_all_restricted_model_projections` and
`test_checked_in_artifacts_match_exact_projection` run plan/export/assert-exact-projection over it,
against the checked-in `examples/bindings/models/wit_property_u32.plan.json`. The positive control
in the same file (`ifex_event_u32` appears literally at `tests/test_model_bindings.py:40`) shows
the file names sibling model profiles explicitly and this one only through the registry iteration.
This is the method warning the campaign keeps recording: a probe that greps for a name when the
artifact is dispatched by a table returns false negatives. **Zero executable slices lack test
coverage.**

### The 47 strict-tier zero rows are the declared backlog, not a silent defect

All 47 `PLANNED_NOT_TESTED` rows have zero strict-tier test references. That is exactly what the
catalogue's own state means: `bindings/README.md` defines `PLANNED_NOT_TESTED` as "a technology
target still needs an implementation and test campaign; no executable compatibility is claimed",
and `oaif/catalog.py` refuses any planned row claiming an exercised evidence basis. The state is
the record; the absence of tests is the declared content of the state.

Of the 47, **12 are never mentioned in any test file at all** (loose tier, measured above):
`AUTOSAR-CLASSIC`, `VISS`, `USERVICES`, `UPROTOCOL`, `AIDL`, `FLEXRAY`, `LWM2M`, `LORAWAN`, `SYCL`,
`OPENCL`, `CHADEMO`, `3GPP-V2X`. The other 35 planned rows are mentioned incidentally (for example
`AUTOSAR-ADAPTIVE` via "ARXML" in `tests/test_contract_facets.py`, and the fourteen `OEMIF-*`
evaluation-scope rows via the words "oem"/"interface" in `tests/test_oem_interface_evaluation.py`).
Mention is not exercise, and this record does not upgrade any mention to coverage.

### FlexRay / FIBEX (decision D-05)

The `FLEXRAY` row is one of the 12 never-mentioned rows, and the honest disposition is the one the
catalogue already carries: OAIF has **no FlexRay or FIBEX implementation** — a case-insensitive
probe for `flexray`/`fibex` over `oaif/*.py`, `tests/`, `tck/`, `conformance/`, `sdk/`, `examples/`
and `extensions/` returns zero hits (positive control: the same probe form finds `franca` in
`oaif/native_description.py` and `dds` in `oaif/dds_types.py`). The row is recorded
`PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`, with `profile: null`, `exercise_kind: null`, a scope
field carrying the measured 2026-12-20 reference-audit grounds (the retired flexray.com host, the
ASAM MCD-2 NET licence position, the outstanding FlexRay publisher and hardware inputs) and a
named qualification action. A test asserting FlexRay behaviour against a repository with no
FlexRay implementation would assert nothing, so none is written; instead
`tests/test_catalog_dispositions.py` locks the row's recorded state and the measured absence, so
the entry cannot silently gain a state it has not earned, and any future implementation must move
the row, the catalogue census and this record together.

## What this record does NOT do

It fixes nothing. Triaging the 47-row backlog (which planned targets get an implementation-and-test
campaign, in what order, under which licence clearances) is a campaign decision, and
`research/reference-audit-2026-12-20.md` already carries the per-row rights/access grounds. The
inventory above is the measured input to that triage.