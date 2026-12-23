# Open-issue gap assessment, 2026-12-23 — all 91 open issues at `3ad02586`

Provenance: `DELEGATED_AGENT`, under the standing owner delegation. This record files no reviewer,
approval, sign-off or qualification, and it changes no catalog, register or gate state. Every issue
number, verdict and proving path below was measured against a committed revision; nothing here is a
claim that any owner-held gate has been satisfied.

## How this record was produced

Seven read-only adjudication passes examined the 91 open issues by family, each returning one of
`DELIVERED / PARTIAL / NOT-IMPLEMENTED / OWNER-GATED / TRACKER / FALSE-PREMISE / NOT-VERIFIABLE`
with the ref that proves it, plus the residual that remains. The bodies were read verbatim from a
dump of the live tracker (`289,492` bytes), not from a paraphrase. Two families (the 36
`[OAIF-4.0 VD-*]` rows) and the `#411` finding were then **re-verified independently in the main
session** rather than taken on the sub-agent's word; those rows are marked *re-verified*.

Every verdict was measured at `3ad02586d0d127b2b7e91409037bda42ce0dcc2e`, the revision that
`main`, `pre-main` and `4.0.0` all pointed at on 2026-12-23 (`git ls-remote --heads origin`).
Promotion of the documentation wave to `8428d5e9128232d615bc0a6741455181471a0a22` during this
assessment changes none of the facts below: it moves three prose records and one research note.

## Population

| Family | Count | Disposition |
| --- | --- | --- |
| `[OAIF-4.0 VD-*]` candidate vehicle-data subprofiles | 36 | **FALSE-PREMISE** - already committed; closed 2026-12-23 |
| `[AUTO-NEXT EM-*/OA-*]` roadmap candidates | 33 | 32 PARTIAL, 1 OWNER-GATED |
| `[FUT-WP-OA-*]` future work packages | 12 | 11 PARTIAL, 1 OWNER-GATED |
| `[MAIN-REVIEW-*]` review findings | 4 | 1 NOT-IMPLEMENTED (fixed), 1 PARTIAL, 2 TRACKER |
| Epic `#448` and unbracketed trackers `#349 #353 #362 #366 #373` | 6 | 5 TRACKER, 1 OWNER-GATED |
| **Total** | **91** | 36 closed, 55 remain open with the residuals named below |

## `[OAIF-4.0 VD-*]` - 36 issues, all FALSE-PREMISE (re-verified in session)

Each body claims the 4.0.0 collection "may be missing" a vehicle-data subprofile. It does not. At
`3ad02586` the following holds for all 36, checked programmatically rather than by sampling:

- 36 distinct `_vd_NN` tags appear as **72** interaction names (observation + `_event` pair) across
  `collection-4.0.0/dialect4/contracts/vehicle_domain_01..04.json`, and the same 72 names appear as
  members in the predecessor `collection-4.0.0/contracts/vehicle_domain_01..04.json`.
- For every issue, the committed `TVD<nn>Data` field set is **set-identical** to the issue's own
  "Proposed declaration" field list: 0 missing, 0 extra, across all 36.
- Every issue number 449-484 is recorded by `number` and `url` in the matching
  `collection-4.0.0/trace/vehicle_domain_0*.json` item, with its standards families and
  `disposition: DRAFT_OBSERVATION_CONTRACT`.
- Machine enforcement is CI-resident: `collection-4.0.0/validate.py` refuses field/trace and
  field/declaration mismatch, `collection-4.0.0/dialect4/check_contracts.py` validates every indexed
  declaration, and `tests/test_dialect4.py::test_collection_projection_and_schema` pins the
  25-contract / 410-interaction census.

Landing commits, both ancestors of the tip: `485c913` (2026-12-22T00:33:57Z, "review clarity and
expand automotive domain coverage") added the members, their `_event` pairs and the trace rows about
**seven minutes** after the issues were opened (00:25:48Z-00:26:16Z); `15a3bd6` (2026-12-22T07:14:33Z,
"implement independent offline contract grammar and SDKs") added the dialect4 projection carrying the
same names. The issues were never reconciled against either commit.

Re-measure: `git grep -c '_vd_' -- collection-4.0.0/dialect4/contracts/vehicle_domain_0*.json`, and
the trace census over `collection-4.0.0/trace/vehicle_domain_0*.json` for `number` values 449-484.

**Closure posture.** These 36 were closed on 2026-12-23 with a per-issue comment naming the
interaction, the trace item and the two landing commits. The closure claims the *declaration* limb
only. DoD limbs 4 and 5 stay open and are owner/global, not per-domain: standards editions are
unpinned and rights unrecorded (`collection-4.0.0/standards-crosswalk.json` is `RESEARCH_ONLY` with
`rights: NOT_RECORDED` for all 31 families), the traces themselves say
`CANDIDATE_ONLY_NO_NORMATIVE_EQUIVALENCE`, and `manifest.json` keeps `qualification: NOT_ASSESSED` /
`approval: NOT_APPROVED`. Those limbs are tracked by `#448`, which stays open.

## `[AUTO-NEXT]` - 33 issues, 32 PARTIAL and 1 OWNER-GATED

`#415` (OA-N01 vehicle classification) is the only row whose residual is purely human: class,
powertrain, capability and provider-profile fields are all declared, and what remains is expert
semantics review plus VSS edition/rights. The other 32 have a **nameable field-dictionary gap
against their own Objective** - a machine-readable contract member exists but does not carry every
noun its Objective names. Representative rows (the full list is in the per-issue comments):

| Issue | Id | Gap named against its own Objective |
| --- | --- | --- |
| `#422` | OA-N05 | `TOAN05Data` has chemistry/cell-count/nominal-energy/pack-voltage only; no hierarchical cell-module-pack identity, topology or per-node V/I/T observation |
| `#420` | OA-N07 | session id, direction, energy and availability only; no roles, capability, authorization or external-constraint field |
| `#431` | OA-N17 | observation class/confidence/validity only; no covariance, frame or dimensions, so "refuse incompatible coordinate frames" is unrepresentable |
| `#436` | OA-N22 | calibration id, configuration digest, measurement ref, validation; no typed parameter value, bounds, scaling or unit field |
| `#433` | OA-N24 | passport/component/lifecycle/digest only; no composition, sustainability or visibility policy, and zero Catena-X crosswalk rows |
| `#441` | EM-N07 | chemistry profile, measurement ref, energy density, feasibility; the issue's primary deliverable (a solid-state feasibility record) has zero hits under `research/`, `governance/`, `specification/` |
| `#445` | EM-N11 | strongest row: five region-tagged standards families crosswalked, but editions unpinned, `rights: NOT_RECORDED`, `collection_mapping: NOT_VERIFIED`, no profile-comparison or rejection test |

Why none is DELIVERED, in the collection's own words: every trace row carries
`standard_mapping_status: CANDIDATE_ONLY_NO_NORMATIVE_EQUIVALENCE` and
`remaining: [... "Feature-specific acceptance on referenced work package; not closed by this
collection"]`; `collection-4.0.0/REVIEW-2026-12-22.md:17` states that "Domain experts **must** review
all 205 profiles for precision, field granularity, signal taxonomies, coordinate/clock conventions,
physical limits, applicability, uncertainty"; and no `OA-N*`/`EM-N*` identifier appears anywhere in
`specification/` or `governance/` (positive control: the same probe hits `OA-N13`, `OA-N14`,
`XR-N01`, `XR-N15`, `ST-N35`, `EM-N18` where those *are* reconciled).

**Deliberate non-action on field authoring.** Extending these dictionaries is technically feasible -
the generators and gates are all in-tree (`collection-4.0.0/generate_collection.py --check`,
`dialect4/check_contracts.py`, `validate.py`) - but it is not done in this wave, for two measured
reasons. First, the counts the fields participate in are pinned across the tree: 410 members,
869 types, 2,925 struct fields, 825 payload fields and 205 features are asserted in
`tests/test_authoring.py`, `tests/test_dialect4.py`, `check_contracts.py`,
`governance/relocation/dialect4-contract-crosswalk.json` and several published prose records, so any
field addition is a cross-record re-pin wave, not an edit. Second, and decisive, the unmet limb for
these rows is *review of field granularity* by a domain expert; an agent adding unreviewed fields
would widen the very surface the issue is waiting on and would read as progress while making the
remaining human work larger. This record therefore names the gap per issue (DoD limb 1, the
"baseline gap assessment" limb) and hands limb 3's semantics to the reviewer, which is what the
issue text itself asks for.

## `[FUT-WP-OA-*]` - 12 issues, 11 PARTIAL and 1 OWNER-GATED

Each of these has a capability-matrix row and a real in-tree implementation behind it, with the
residual recorded as a state token rather than a code gap. No `FUT-WP-OA-*` token exists in `oaif/`,
`schemas/`, `tests/`, `bindings/`, `specification/` or `governance/`; the machine-readable mirrors
are `collection-4.0.0/trace/foundation_oa.json` (status `DRAFT`) and `manifest.json`, which is a
tracker, not an implementation.

| Issue | Implemented today | What actually blocks it |
| --- | --- | --- |
| `#399` | `oaif/value.py`, `oaif/payload.py`, `tests/test_value_bounds.py` | no unit/dimension conversion; F-4 union grammar unimplemented; needs >=2 independent implementations |
| `#402` | `oaif/contract.py`, `oaif/outcome.py`, `oaif/wire.py`, `tests/test_behavior.py:68` | CAP-ACTIONS/OPERATIONS families `REFUSED`; no native peer exchange |
| `#403` | `oaif/semantics.py` continuity/backpressure rulings, `tests/test_semantics.py:381-403` | no stream through a real transport, no measured timing; `TCK-TIME_DOMAINS.json` is `PHYSICAL_HARDWARE_QUALIFIED` |
| `#404` | `tests/test_interop_records.py:143`, `oaif/tck.py:80` | no version-pair exchange or rollback demonstration; `oaif/tck.py:80` deliberately caps the kit at rung 3 |
| `#400` | `tests/test_model_bindings.py` (synthetic round-trip, no vendor claim) | third-party fixture rights and native tool pins are owner decisions |
| `#401` | `oaif/interop.py:63` trust postures, `tests/test_interop_records.py:396` | discovery exchange unbound; participants authored in-repo, so no independent peer |
| `#405` | 13 `sdk/*/manifest.json` `GENERATED_NOT_COMPILED`; 3 trees compiled in CI | 10 trees uncompiled; provider-side service bindings out of scope; `tests/test_sdk.py:142` deliberately forbids any tree stating a build fact |
| `#406` | 120 catalog rows = 73 `EXECUTABLE_SLICE` + 47 `PLANNED_NOT_TESTED` | all rows `NOT_ASSESSED_BY_REFERENCE_TOOL`; device exercise and rights are external |
| `#407` | plan and kit only | **OWNER-GATED**: every remaining limb needs an external assessor, toolchain pins and hardware |
| `#408` | `oaif/architecture.py:329 humanoid_system`, `MODELLED`, `interfaces_exercised 0` | no tactile/VLA/embodied artifacts; no domain conformance vectors |
| `#409` | `oaif/composition.py`, 46 tests, `grammar/ebnf.txt` | ontology/knowledge-graph/rules absent; `conformance/profiles.md:89` "There is no second implementation in the tree" |
| `#410` | `oaif/architecture.py:359 digital_twin`, assurance evidence tests | no twin-sync exchange or change-impact trace; `normative_admission: NOT_APPROVED` |

The estate-wide reason none closes: `governance/completion-register.json` reports
`independently_verified 0`, `hardware_qualified 0`, qualification `NOT_RUN 476` / `QUALIFIED 0`, and
the acceptance criterion `documentation_matches_implementation` is `NOT_ASSESSED` for all 477 rows.
That is a property of the frozen candidate, not of these twelve issues.

## `[MAIN-REVIEW-*]` - 4 issues

- **`#411` NOT-IMPLEMENTED at measurement, now fixed.** `tests/test_value_bounds.py` built its
  unquoted-number cases as a dict literal carrying both `-0` and `0`; the key repeated (Ruff F601),
  so the map held three entries while the loop ran four values and the negative-zero spelling was
  never exercised. Reproduced at the tip: the dict collapses to 3 keys and `git diff --stat
  ecc573291..HEAD -- tests/test_value_bounds.py` was empty across 193 commits. Implemented on branch
  `fix/issue-411-negative-zero-lexical-cases`: each case is now a distinct JSON source token with its
  own expected refusing location, the collapse itself is pinned as an assertion, no semantics were
  changed to make the test pass, and the AST census of duplicate literal dict keys over `tests/`,
  `oaif/` and `tools/` goes from 1 instance to 0. Measured: `python -m unittest
  tests.test_value_bounds` -> `Ran 18 tests ... OK`; the focused method alone -> `OK`; tamper control
  (claiming `-0` refuses at `source:`) -> `FAILED (failures=1)`, restored -> `OK`; suite method count
  unchanged at 1048, so no derived count record moves.
- **`#412` PARTIAL - one limb cannot be implemented as written.** Landed: the dangling
  `BUILD-EVIDENCE` citation was dropped (`a5c0a4c`), absence is now stated by the emitter
  (`oaif/sdk.py:675-680` -> "no build evidence is committed for this tree" in all 13
  `sdk/*/manifest.json`), and `tests/test_sdk.py:142 test_no_tree_states_a_build_fact` forbids any
  tree asserting a build fact. The issue's second limb asks for a **committed per-toolchain build
  evidence artifact**, which is exactly what that landed gate refuses; `.github/workflows/verify-sdk-compile.yml:34`
  compiles 3 of 13 trees and its green run exists only as ledger prose. Implementing the limb as
  written would break a deliberate gate, so it is reported as a conflict rather than forced green.
  The fourth limb (manifest evidence-reference resolution and an absent-evidence refusal) remains
  genuinely open and is agent-doable.
- **`#413` and `#414` TRACKER.** Both ask for a disposition ledger over historical audit candidates
  (65 and 47 respectively) and for the final count to be published in *another repository*
  (`zarc-labs/ZARC` issue `#1661`). A tree-wide probe for the `AUD-` identifier returns zero hits
  (positive controls in the same block: `#448` and `issues/1661` both hit), so no in-tree
  disposition artifact exists. The residue is owner/global acts plus a cross-repo post, and both
  bodies carry stale anchors - `governance/baseline-3.0.0.json` is no longer tracked, and AUD-0024 is
  already fixed by `#412`'s landed limbs.

## Epic `#448` and the five unbracketed trackers - 6 issues, all remain open

`#448` is the parent epic: `normative_admission: NOT_APPROVED`, `independent_review: NOT_RUN`,
`release_authorization: NOT_GRANTED`, the dashboard reads "0 of 477 rows satisfy every applicable
criterion", all 31 standards families carry `rights: NOT_RECORDED` / `conformance: NOT_ASSESSED`, and
no `v4.0.0` tag exists (only `v1.0.0` and `v3.0.0`). `#349` (OEM interfaces: 18 `OEMIF-*` rows, all
`PLANNED_NOT_TESTED`, sources measured `SOURCE_REFUSED 11 / UNREACHABLE 4 / NOT_FOUND 3 / BROWSER 2`),
`#353` (IDTA/Catena-X: zero catalog rows matching AAS/IDTA, positive control `SOME/IP` = 6 rows),
`#362` (22 of 80 coverage obligations still `RECORDED_DEFERRED_NEEDS_EVIDENCE`), `#366`
(**OWNER-GATED**: rights tiers, budget and legal posture are owner acts; `governance/ipr-policy.md:8`
review `NOT_RECORDED`, IPR role `VACANT`) and `#373` (charging/V2X: 9 rows, 3 `EXECUTABLE_SLICE`) are
external-access and owner-admission trackers with no closable in-tree remainder.

## What this record does NOT do

It closes nothing by itself - the 36 closures were each made against a committed interaction and
trace record with the proving path named in the issue comment. It flips no catalog row, admits no
slice, records no reviewer/approval/date, grants no qualification, and manufactures no owner-held
input. Where an issue's DoD asks for rights clearance, independent validation, a second
implementation, hardware, a cross-repo publication or a maintainer review, this record states the
blocker instead of writing around it. `governance/release-gates.json` and every `NOT_RUN` /
`NOT_RECORDED` / `NOT_GRANTED` token it holds are untouched.
