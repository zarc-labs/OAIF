# ADR-0004 — Maturity ladder thresholds, and two axes instead of one

**Status:** Proposed (agent-authored), not ratified.
**Date:** 2026-12-22 · **Decider:** `DELEGATED_AGENT` · **WP served:** WP-20
**Artifact:** `governance/maturity-model.md`

## Context

The repository labels itself `FROZEN_REVIEW_CANDIDATE` (`governance/release-gates.json`, and
`specification/interoperability.md:308` defines it as "not an approved normative standard or production
release"). That word — *candidate* — is doing two unrelated jobs: it names a freeze state (the bytes are
fixed so they can be reviewed) and it hints at a maturity level (the document is on a track toward
Recommendation). Nothing distinguishes them, so "the 4.0.0 candidate" reads as if a release were merely
pending.

The measured state argues the other way. `governance/completion-register.json` has 477 rows at the tip
this record lands on (476 at `b3ee4be`), of which 476
read `qualification_status: NOT_RUN` and 396 have an empty `disposition`; `governance/release-gates.json`
recorded `normative_admission: NOT_APPROVED` at the measurement below -- a value the owner moved to
`APPROVED` on 2026-12-24 by `governance/adr/normative-admission-2026-12-24.md`, which changes this record's C3 reading and none of its arithmetic --
`independent_review: NOT_RUN`,
`independent_implementations: NOT_RUN`, `rights_clearance: NOT_RECORDED`, `supply_chain_integrity: NOT_RUN`,
`release_authorization: NOT_GRANTED` at that measurement -- a value the owner moved to `GRANTED` on
2026-12-26 by `governance/owner-decisions-2026-12-26.md`, which changes this record's R5 reading and none of
its arithmetic, and publishes no tag --; `python -m oaif binding-catalog` reports `fully_qualified: 0`,
`device_exercised_slices: 0`, `completion: BLOCKED`; and `git tag | grep -i "4\.0\.0"` returns nothing among
41 tags, the release-shaped ones being `v1.0.0` and `v3.0.0`.

A ladder was needed whose criteria are objective and whose thresholds are named. Options considered:

* **Borrow W3C's stages and windows verbatim.** Rejected — the W3C Process Document was not read here, so
  quoting its stage rules would be `SECONDARY_ONLY` content dressed as authority. The *pattern* (advancement
  depends on implementation evidence and wide review; the deciding body may decline) is what can be borrowed
  honestly.
* **Adopt the capability matrix's own vocabulary** (`PARTIALLY_IMPLEMENTED`, `VERIFIED`, …). Rejected: it
  measures code coverage per capability, not document maturity, and all 35 `CAP-*` rows carry
  `status: null`, so it asserts nothing today.
* **Soft thresholds** — "reviewed by the community", "sufficient implementations". Rejected: unfalsifiable,
  and it is the shape that lets a nearly-`NOT_RUN` record read as nearly-ready.

## Decision

**Four levels, three transition gates, every threshold a number with a printed command.**

| Threshold | Value | Why this number |
| --- | --- | --- |
| Independent implementations at Candidate → RC | **2**, from different organisations, neither sharing the reference checker's code | one external implementation proves only that the text is readable; two that disagree produce the findings the level is meant to summarise. The tree today has one implementation and it is the thing under review |
| Reviewing parties at wide review | **3**, each filing findings linked to a CR with a disposition | fewer than three cannot distinguish an oversight from a pattern, and a single approving reviewer is what §5 of the decision model already forbids for a merge |
| Terminology | **100 % of terms used inside an obligation statement `Approved`** | a partial list is the current failure mode in disguise: today zero terms are approved, so the criterion is met by nobody and says so |
| Target-reaching evidence | ≥1 catalog row per profile family with `evidence_basis: DEVICE_EXERCISED`, **or** an explicit declaration that none exists | a disjunction, because the honest alternative to hardware evidence is saying plainly that there is none; `DEVICE_EXERCISED` is legal at `schemas/binding-catalog.schema.json:63` and used zero times |
| Empty dispositions | **0** rows | 396 empty dispositions at `b3ee4be`, 397 at the tip this record lands on -- the extra one is `OAIF2-106`, whose disposition the owner has not issued; a register whose rows have no disposition cannot gate anything |
| Gate at RC → Recommendation | no unresolved CR affecting the release, evaluated as a named list, empty | a boolean would hide which CR blocks; the list is the deliverable |

Two further decisions are baked into the ladder:

1. **Freeze state and maturity level are separate axes, both recorded.** A tree can be frozen at `Draft`
   (this one) or unfrozen at `Release Candidate`. Documents must say which axis they mean, and the
   `CHECK_NOT_IMPLEMENTED` in §5 of the ladder enforces that no artifact claims a level a gate value
   contradicts.
2. **"Not applicable" may not launder a gap.** Where a criterion cannot be evaluated because an earlier one
   was never met, the assessment records **not met** with the reason. Only a criterion that does not apply
   to the artifact class at all may read `not applicable` — and R4 in the assessment is the worked example:
   there is no implementation report because there is no independent implementation, so it is not met.

## Consequences

* **The current 4.0.0 candidate is a Draft on this ladder, not a Candidate.** It clears 4 of 6 Draft
  criteria and fails D1 (dual `oaif/4.0.0` claimants) and D6 (CR-2026-12-001 suspended, `blocks_release:
  true`); it clears 0 of 8 Candidate criteria and 0 of 6 Recommendation criteria. This is the assessment the
  measured record supports and it is written up in full rather than summarised kindly.
* The label already in use in the tree becomes a claim this ladder contradicts. That is not a defect to fix
  by relabelling: it is the finding. Changing `FROZEN_REVIEW_CANDIDATE` touches
  `governance/release-gates.json`, which wave-1 lane 1 owns, so the ladder records the mismatch instead of
  editing it.
* The thresholds are strict enough that no near-term wave can reach Candidate. That is the intent: a ladder
  the current tree clears by rewording would tell a consumer nothing.
* Cost: two of the criteria (independent implementations, device evidence) cannot be met by authoring at all.
  They need work outside this repository, so the ladder's first effect is to convert "almost released" into a
  list of external prerequisites.
* `CHECK_NOT_IMPLEMENTED` for wave 3: that a stated level is reproducible from the recorded gate values, and
  that the word `candidate` in any artifact is qualified by which axis it names.

## Addendum, 2026-12-24

One gate value this record enumerated as measured has since moved: `normative_admission` reads `APPROVED`
by the owner decision recorded at `governance/adr/normative-admission-2026-12-24.md`. The decision reaches
the specification set and carries the `decisions` entry the gate register's own `planned_method` field
prescribes, so `governance/maturity-model.md` criterion C3 is met as a recorded decision and its text names
a role token rather than a natural person. Nothing in this addendum changes the counts, thresholds or
arithmetic above, all of which were read from the artifacts named in them and stand.
