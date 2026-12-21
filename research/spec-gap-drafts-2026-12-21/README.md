# Self-declared spec-gap drafts — drafted 2026-12-21

Provenance: DELEGATED_AGENT_SPEC_GAP_DRAFTS_2026-12-21

> **DRAFT — NOT ADMITTED.** Normative admission is reserved to the owner (core.md:5 "subject to
> normative approval"); the release-gate actor constraint (tests/test_release_gates.py:215)
> structurally prevents agent admission.

Status: **draft proposals**, authored 2026-12-21 in branch `gap/issue-363-spec-gap-drafts` at base
`6724cbacfdce9e04fba6f257abe58d9b85117a29` (origin/pre-main), answering OAIF issue #363. No
normative file, schema, governance record or catalog row is edited by this record, and nothing here
is admitted, implemented, verified, qualified or approved. Every line reference below was measured
in this worktree at the base revision; where issue #363 cites a line that has shifted, the measured
location is given instead.

## What OAIF declares about itself, and what this record drafts

OAIF's specification names structural gaps about itself. Three are actionable as drafts; a fourth
is a deliberate design property and is left as it is:

| Gap | Declared at (measured) | Anchor | Draft here |
| --- | --- | --- | --- |
| Liveness/supervision primitives | `specification/architecture.md:208-212` ("Resource and liveness non-claims") | GSDV-46, `research/global-sdv-coverage-2026-12-18/coverage-obligations.csv:47`, `UNMAPPED`, `RECORDED_NEW_REQUIREMENT` | [liveness-supervision-primitives-draft.md](liveness-supervision-primitives-draft.md) |
| Decision register | `specification/architecture.md:241` ("What is not modelled") | none — spec-stated absence | [decision-register-draft.md](decision-register-draft.md) |
| Match-result schema | `specification/interoperability.md:275-280` (issue #363 cites 276-280; measured span 275-280, "the candidate publishes no separate match-result schema" at :277) | OAIF2-034 offer/match domain, `specification/requirements.md:40` | [match-result-schema-draft.md](match-result-schema-draft.md) |
| Future-fit guarantee | `specification/future-interoperability.md:50` ("future compatibility is earned, not presumed") | — | none — deliberate non-goal, not drafted |

## The three drafts

1. **Match-result schema** — a proposed `match-result` record shape (fields, semantics, validation
   rules) that reuses the existing shared enum set (`match_reason`, `match_disposition`,
   `match_status`) so the one-set invariant asserted by
   `tests/test_interop_matching_semantics.py:419-431` is preserved rather than forked.
2. **Liveness/supervision primitives** — a minimal declarative vocabulary (heartbeat observation,
   health states, fault domains, watchdog-policy metadata, degraded state, recovery reporting)
   stated as contract/review-record semantics only, inside the Specify · Validate · Bind · Freeze ·
   Evolve boundary (`README.md:14-16`). No runtime, discovery or wire protocol: that is a
   deliberate non-goal of the candidate, and the drafts must not imply otherwise.
3. **Decision register** — a forward-only register structure with provenance rules: entries carry
   `DELEGATED_AGENT` tokens and never human reviewer, approver or decision-maker identities; no
   retroactive back-filling of pre-existing decisions, because reconstructing them would be
   invention (the declaring text's own reasoning, `specification/architecture.md:241`).

## Shared non-claims

- No normative admission. `specification/core.md:5` states the RFC 2119 terms are "subject to
  normative approval", and `governance/release-gates.json:13` records
  `normative_admission: NOT_APPROVED`. Admission of any text here is an owner act.
- No conformance, qualification, certification or release claim of any kind.
- No human reviewer, approver, decision-maker or signer is named or implied anywhere in this
  record or its three drafts.
- The liveness drafts make no runtime claim: `specification/architecture.md:212` states "A reader
  must not infer liveness support from OAIF", and nothing here changes that.
- The future-fit "gap" is a deliberate design property (`specification/future-interoperability.md:50`)
  and is not closed by any draft here.
- GSDV-46's row disposition stays as recorded (`RECORDED_NEW_REQUIREMENT`, `UNMAPPED`); assigning
  or changing it is an owner act requiring a named authority (`specification/architecture.md:212`).
  GSDV-27 stays rejected unless the owner reopens it.

## What admitting any of these would require (owner acts, listed so the boundary is explicit)

- Edits to `specification/*.md`, `schemas/*.schema.json` or `oaif/interop.py` behavior.
- For the match-result draft: coordination with `tests/test_interop_matching_semantics.py`, whose
  enum-equality assertions would have to include any new schema consumer, and the full suite.
- For the decision-register draft: creation of the register file itself and its first entries, plus
  a freeze-manifest republish (the manifest pins every tracked file; `governance/baseline-3.0.0.json`
  is outside this record's edit scope).
- A freeze-manifest republish for this record's own files, as the landing act after the drafts merge.

## Measured line references (this worktree, base `6724cba`)

| Citation | What it carries |
| --- | --- |
| `specification/architecture.md:208` | "Resource and liveness non-claims" section heading |
| `specification/architecture.md:210` | bounded-execution no-claim paragraph |
| `specification/architecture.md:212` | liveness delegated paragraph; GSDV-46 citation; "A reader must not infer liveness support from OAIF" |
| `specification/architecture.md:241` | "What is not modelled. No decision register exists." |
| `specification/interoperability.md:79` | "Provider offer matching review and its closed vocabulary" section |
| `specification/interoperability.md:226` | "Declared matching vocabularies" |
| `specification/interoperability.md:244` | "Result statuses and candidate dispositions" |
| `specification/interoperability.md:253` | "Refusal reason codes" |
| `specification/interoperability.md:275-280` | the match-result schema gap declaration |
| `specification/core.md:5` | RFC 2119 terms "subject to normative approval" |
| `specification/future-interoperability.md:50` | "future compatibility is earned, not presumed" |
| `specification/requirements.md:40` | OAIF2-034 row |
| `tests/test_release_gates.py:215-216` | the `assertNotIn("agent", record["actor"].lower())` constraint (:215) and its message "an agent-authored record is not an independent human approval" (:216); issue #363 cites :215 |
| `tests/test_interop_matching_semantics.py:419-431` | the enum one-set invariant assertions |
| `research/global-sdv-coverage-2026-12-18/coverage-obligations.csv:47` | GSDV-46 row |
| `schemas/interface.schema.json:756` | the `monotonic` ordering kind (a value-series ordering, not a clock) |
| `README.md:14-16` | Specify · Validate · Bind · Freeze · Evolve and the no-discovery boundary |
| `oaif/interop.py:71-77` | match constants and the three closed sets |
| `oaif/interop.py:78-83` | the `REASONS` tuple (13 members) |
| `oaif/interop.py:328` | `_offer_candidate` — the per-candidate record shape |
| `oaif/interop.py:400-431` | `match_offers` — the emitted result envelope |
| `governance/release-gates.json:13` | `normative_admission: NOT_APPROVED` |
| `governance/design-freeze.md:3` | the owner-directed decision-record precedent |