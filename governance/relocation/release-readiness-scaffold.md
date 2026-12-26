# WP-22 release readiness scaffold

Measured 2026-12-22 at baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c`. This is a **scaffold**: it
records the measured position against each acceptance criterion and the specific blocker, and it claims
no readiness, no approval and no reviewer.

A dated pointer, added 2026-12-23: [`release-acceptance-matrix-4.0.0.md`](release-acceptance-matrix-4.0.0.md) is
the successor register for the slots this file leaves empty. It was written from the owner's re-issued directive
section 12, which states **fifteen** criteria (A01–A15) rather than the fourteen this lane was given, and it
carries the criterion text verbatim, so "`C-03 … C-14` NOT_OBTAINED" is no longer the active description of the
gap -- it was a statement about this environment, and section 1 below stays accurate about what was available when
it was written. Nothing measured here is rewritten: the C-02 finding is independently confirmed in that register,
and the baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c` named above is not the revision that register measures.

## 1. Provenance of the fourteen criteria — read this first

Only **two** of the owner's fourteen final acceptance criteria were available to this lane as quotable
text, and both came from the task instruction rather than from a document in this repository:

- **C-01** — "no production hardware-dependent realization remains in OAIF"
- **C-02** — "acceptance evidence corresponds to the exact proposed release revision"

The directive's §19 body is not committed anywhere in the tree:
`grep -rn "hardware-dependent realization" --include=*.md .` returns **0** files. So **C-03 … C-14 are
`NOT_OBTAINED — criterion text not available in this environment; acquisition owner: the owner (directive
§19)`.** They are left as empty slots with a loud marker. Writing plausible wording for them is the single
thing in this deliverable that would be fabrication, and §20 forbids it. Filling a slot in is a one-line
edit; leaving a invented sentence in is not.

The repository does have its own acceptance instrument, and it is **eleven**, not fourteen:
`oaif/register.py:306-311 ACCEPTANCE_CRITERIA`, described at `:304-305` as "Section 21's eleven bullets, in
the order the mission states them", and refused on change by `oaif/register.py:1039`. `tests/test_release_gates.py`
adds **15** named gates. Neither list is §19's. The analogue column below is a bridge for wave 3, **not** a
restatement of any criterion.

## 2. Measured status

| # | Criterion (verbatim where obtained) | Measured status | Evidence path | Specific blocker |
| --- | --- | --- | --- | --- |
| C-01 | "no production hardware-dependent realization remains in OAIF" | **NOT MET** | tools/native* — 21 modules / 7,100 lines as the path this row measured, moved out of the package on 2026-12-23 by owner decision G-3; `oaif/dds_types.py:17-18`; `tests/peers/automotive_abi.c:16-17`; `governance/contract-only-scope.md:28,41` | The native lane is live in the active tree: 13 of 21 modules import a vendor SDK or a denylisted `ctypes`/`socket`/`subprocess` at 63 sites, 6 of them at **module** scope (tools/native_abi.py:10, tools/native_accelerator.py:11-12, tools/native_ceremony.py:15, tools/native_column.py:15,18, `oaif/dds_types.py:17-18` — the line numbers are unchanged by the move, measured at this tip). Dated 2026-12-23: the words "and on the importable package path" and the sentence naming `oaif/__main__.py:13` and `oaif/vocabulary.py:46` as module-scope importers of `native` were true of the revision this row measured and are false of this one — owner decision G-3's quarantine at commit 017cc5b moved the lane to tools/, pyproject.toml binds packages = ["oaif"] so nothing there ships in a wheel, and the two package-level edges were repaired in the same commit; the module-scope host-import census is now pinned as data at tests/test_release_gates.py:161 (9 entries, 4 of them tools/native*), and the reader this row called blind now has two guards of its own, added in tests/test_layer_contract.py on 2026-12-23. The row stays NOT MET because the hardware-dependent realization is still in the tree and still has no out-of-tree runner or dependency review. The repo's own wording at `contract-only-scope.md:41` is "**not yet satisfied**" |
| C-02 | "acceptance evidence corresponds to the exact proposed release revision" | **NOT MET, and not attainable by a rebuild** | `governance/completion-register.json`; `governance/baseline-4.0.0.json`; `governance/release-gates.json` | Two independent reasons. (a) **Nothing is qualified:** `qualification_status` is `NOT_RUN` for **475 of 476** rows, the 476th being `BLOCKED_EXTERNAL` — reproducible with `python -c "import json,collections;print(collections.Counter(r['qualification_status'] for r in json.load(open('governance/completion-register.json',encoding='utf-8'))['rows']))"`. (b) **The freeze record cannot cite itself:** `verdict_at_source_revision = false`, `verdict_revision_relation = "STRICT_ANCESTOR_OF_FROZEN_REVISION"`, and `source_revision = 4a418f0d…` is the **parent** of `b2e702d`, so the record that certifies a tree is committed one revision after the tree it names. `governance/release-gates.json` closes it: `self_attested: true`, `external_pinned_record: false`. Producing the external pinned record is an owner act |
| C-03 | `NOT_OBTAINED` | `NOT_ASSESSED` | — | criterion text not in this environment |
| C-04 | `NOT_OBTAINED` | `NOT_ASSESSED` | — | criterion text not in this environment |
| C-05 | `NOT_OBTAINED` | `NOT_ASSESSED` | — | criterion text not in this environment |
| C-06 | `NOT_OBTAINED` | `NOT_ASSESSED` | — | criterion text not in this environment |
| C-07 | `NOT_OBTAINED` | `NOT_ASSESSED` | — | criterion text not in this environment |
| C-08 | `NOT_OBTAINED` | `NOT_ASSESSED` | — | criterion text not in this environment |
| C-09 | `NOT_OBTAINED` | `NOT_ASSESSED` | — | criterion text not in this environment |
| C-10 | `NOT_OBTAINED` | `NOT_ASSESSED` | — | criterion text not in this environment |
| C-11 | `NOT_OBTAINED` | `NOT_ASSESSED` | — | criterion text not in this environment |
| C-12 | `NOT_OBTAINED` | `NOT_ASSESSED` | — | criterion text not in this environment |
| C-13 | `NOT_OBTAINED` | `NOT_ASSESSED` | — | criterion text not in this environment |
| C-14 | `NOT_OBTAINED` | `NOT_ASSESSED` | — | criterion text not in this environment |

## 3. The measured substrate the fourteen must eventually sit on

### 3.1 Eleven register criteria, open counts

From `governance/external-qualification-plan.md:249-268`, cross-checked against
`oaif/register.py:306-311`:

| Criterion | Rows not satisfied | Rows not assessed |
| --- | --- | --- |
| `semantics_specified` | 179 | 0 |
| `implementation_exists` | 20 | 0 |
| `integration_established` | 34 | 0 |
| `normal_behavior_verified` | 33 | 0 |
| `refusal_behavior_verified` | 22 | 0 |
| `dependencies_and_rights_documented` | 193 | 0 |
| `documentation_matches_implementation` | 0 | **476** |

`documentation_matches_implementation` is closed by no machine: the plan says so at `:266-268` — it needs
"a person reading the code against the prose", which this campaign may not record.

### 3.2 Fifteen release gates, none externally pinned

`governance/release-gates.json`, `status: FROZEN_REVIEW_CANDIDATE`, `candidate_version: 4.0.0`. Recorded
values: `owner_design_direction RECORDED`, `normative_admission APPROVED` (moved 2026-12-24 by `governance/adr/normative-admission-2026-12-24.md`), `rights_clearance NOT_RECORDED`,
`independent_review NOT_RUN`, `independent_implementations NOT_RUN`, `external_binding_qualification NOT_RUN`,
`hardware_and_runtime_qualification NOT_RUN`, `production_qualification NOT_RUN`,
`security_and_trust_qualification NOT_RUN`, `supply_chain_integrity NOT_RUN`,
`release_authorization GRANTED` (moved 2026-12-26 by `governance/owner-decisions-2026-12-26.md`, which tags nothing), `consumer_cutover NOT_AUTHORIZED`,
`binding_reference_slice_campaign LOCAL_PASS`, `global_binding_completion BLOCKED`,
`design_baseline_freeze OWNER_DIRECTED_CANDIDATE_FREEZE`. **Zero** are `SATISFIED`.

### 3.3 Evidence ladder, `governance/external-qualification-plan.md:276-286`

`STRUCTURALLY_VALIDATED 0`, `SEMANTICALLY_VALIDATED 73`, `REFERENCE_IMPLEMENTATION_EXECUTED 105`,
`INDEPENDENT_IMPLEMENTATION_VERIFIED 0`, `NATIVE_TARGET_INTEROPERABILITY_VERIFIED 0`,
`PHYSICAL_HARDWARE_QUALIFIED 0`, `INDEPENDENTLY_APPROVED 0`, `UNDECLARED 298`. The top four rungs are
empty and, per `oaif/register.py:1567`, they "belong to parties outside this repository".

### 3.4 Verification reach at the candidate

`governance/baseline-4.0.0.json:counts` = `catalog_entries 120, executable_slices 73, wire_slices 15,
model_slices 8, native_slices 50, planned_not_tested 47, fully_qualified 0` — note that the directive's
73/47 figures are real *here* (as counts), which is why `SHARED-WAVE2.md` item 2 warns against reproducing
them as `bindings/catalog.json` tokens; the catalog's `qualification_state` is `NOT_ASSESSED_BY_REFERENCE_TOOL`
for all 120 entries. Consolidated CI on this branch executes **every method the suite defines**:
`.github/workflows/verify.yml:213` is `unittest discover -s tests`, which reaches 1,011 `def test_` over
75 modules at `446e1dd` (2026-12-23) after owner decision F-6 folded the collection's suites into tests/; only the 14 `source_study` fixtures in collection/test_fixtures/ run outside discovery, from
from `.github/workflows/verify-collection-4.yml`, which fires only on push/PR to `4.0.0`. Measured on the
native suites: 954 `def test_` across 71 modules in tests/, of which 90 are native — so **C-01 and the
verification reach are coupled**: honouring the boundary by deletion would also move 90 methods out of the
census (see `relocation-plan.md` §3.3).

## 4. Honest summary

Of fourteen criteria, two are quotable and both are **NOT MET**; twelve have no text in this environment and
are recorded as such. No criterion can be closed by authoring, because the four that would need a machine —
independent review, independent implementations, native-target interchange, physical hardware qualification —
have zero rows on those rungs and are owned outside this repository. `WP-21` is the only one of this lane's
four work packages that changes the tree's shape; the other three are registers that make wave 3 mechanical.
This scaffold should be re-measured, not re-worded, when §19's text arrives.
