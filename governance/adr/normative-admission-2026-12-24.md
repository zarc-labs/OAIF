# ADR-0006 — Normative admission of the 4.0.0 candidate's specification set

**Status:** Applied by owner decision on 2026-12-24. Text is agent-authored; the decision is the owner's.
**Date:** 2026-12-24 · **Decision holder:** `PROJECT_OWNER` · **Text authored by:** `DELEGATED_AGENT`
**Artifact:** `governance/release-gates.json` gate `normative_admission`
**Supersedes:** the `NOT_APPROVED` reading of that gate, which was the measured state until this record.

## Context

The gate register carried `normative_admission: NOT_APPROVED` since the candidate was frozen, and the
standing question in `research/normative-admission-readiness-2026-12-21.md` was when that value would
change. The register's own `planned_method` field said an admission would be recorded as a `decisions`
entry naming an actor and an in-tree record path, and `test_granted_gates_require_decision_records` in
tests/test_release_gates.py refuses the state without one. This record is that path.

The specification set the decision reaches is the one the frozen candidate carries: the normative prose
under specification, the schema set under schemas, and the dialect-4 record grammar in
collection/dialect4/schema.json — every path the
derivation register `governance/normative-status.json` classifies as `normative`, together with the
obligation register whose rows the traceability gate joins to clauses. Nothing outside that revision's
tracked bytes is admitted by this record, and no later edit to those files inherits the decision.

## Decision

**The project owner's answer, given 2026-12-24, was: "Apply to the candidate now."**

Recorded mechanically as exactly one change of one value: the key `normative_admission` in
`governance/release-gates.json` moves from `NOT_APPROVED` to `APPROVED`, with a `decisions.normative_admission`
entry naming `PROJECT_OWNER` as actor, 2026-12-24 as the date and this file as the record. The candidate
stays `FROZEN_REVIEW_CANDIDATE`; it is a review candidate, not a release.

## What the decision does not do

Every other gate in the register stays as measured, and this record changes none of them:

| Gate | State after this record | What that means |
| --- | --- | --- |
| `release_authorization` | `NOT_GRANTED` | owner decision G-4 of 2026-12-23 stands: no release is authorised, no `v4.0.0` tag, no GitHub Release |
| `rights_clearance` | `NOT_RECORDED` | no rights or licence-clearance act is recorded anywhere in the tree |
| `independent_review` | `NOT_RUN` | nothing outside this repository has reviewed the admitted text |
| `production_qualification` | `NOT_RUN` | no production or end-of-line qualification exists for any part of it |
| `hardware_and_runtime_qualification` | `NOT_RUN` | no device, target or runtime is qualified |
| `consumer_cutover` | `NOT_AUTHORIZED` | no consumer is authorised to cut over to this text |
| `global_binding_completion` | `BLOCKED` | the binding catalog completion gate is unchanged |

An admitted specification set is therefore a text whose obligations are the candidate's own, published
against a frozen revision, with no release, no rights position, no external review and no qualification
behind it. A reader who needs any of those must find a separate record for it; none is created here, and
no tag, release, signature or announcement follows from this file.

### Dated correction, 2026-12-26, on the `release_authorization` row

The row above records the state as this decision settled it on 2026-12-24 and is not rewritten: on that date
`release_authorization` read `NOT_GRANTED` under owner decision G-4 of 2026-12-23, and nothing in this file
moved it. The owner's decision of 2026-12-26 at `governance/owner-decisions-2026-12-26.md` reversed the no-tag
clause of G-4 alone and moved that gate to `GRANTED`, with a `decisions.release_authorization` entry naming that
record. What the grant covers is a `v4.0.0` tag and a GitHub Release at the approved protected `main` commit.
What it supplies is a decision and no evidence, so every other row of the table above keeps the state written
there, the gate record stays self-attested with `external_pinned_record: false`, and any tag the release lane
makes will be unsigned. No tag and no GitHub Release for `4.0.0` exist at this writing, and this correction
admits nothing beyond what this file already admitted.

## Evidence the owner relied on, and its limit

The owner relied on the consolidated hosted verification verdicts recorded in the run ledger of
governance/verification.md — the `Required consolidated verification verdict` job of this repository's own
workflow, whose most recently settled run, revision and test count are the `last_settled_verdict_run`,
`last_settled_verdict_revision` and `last_settled_verdict_tests` fields of
`governance/baseline-4.0.0.json`.

Those verdicts are pipeline self-tests. They report that this repository's own suite passed on one
revision of this repository, run on the repository's own pinned interpreter by the repository's own
workflow, using the repository's own expected-value constants. `governance/baseline-4.0.0.json` states in
its own `verdict_at_source_revision` field that the cited verdict is not at the frozen revision, and
`governance/release-gates.json` states in `gate_state_provenance` that every gate value here is
self-attested because no signed or externally pinned gate record exists. A green verdict is not an
independent review, not conformance, not certification and not a qualification, and it did not become one
by being relied on here. The admission is the owner's judgement about the text; the verdicts are this
repository's account of its own tests.

## Authorship and the no-human-reviewer rule

`DELEGATED_AGENT` wrote this record and made the edit, on the owner's instruction of 2026-12-24; the
commit carries that delegated identity as author. `PROJECT_OWNER` holds the decision, and the register's
`decisions` entry names that role, not a person. No name, reviewer field, approver field, review date,
signature or sign-off appears in this record or may be inferred from it: agent-authored text is not an
independent human review, and this file does not become one by being committed. The routing handle
`@zarc-labs/maintainers` appears in the register as review routing per CODEOWNERS and is not a person, an
appointee or an endorser.

## Consequences

* The published surface must carry the new value verbatim, together with this record's path, date and
  actor token, and must keep disclaiming everything still undecided; that is the `oaif/status.py` side of
  this fold, and the publication boundary in the Pages publish workflow admits an evidenced admission
  on the committed `decisions` entry alone.
* Every repository claim that the gate is un-admitted becomes a false live claim and is corrected by dated
  addendum rather than by rewriting the records that were true when written. Dated measurements — the
  research assessments of 2026-12-21 and 2026-12-23, the earlier ADRs, the run ledger — are left as they
  were measured.
* `governance/completion-register.json` and `governance/normative-status.json` are derived and are
  regenerated after this record, not by hand; until they are, their `normative_admission` rows trail the
  gate they read.
* Reversal: this record can only be withdrawn by another owner decision recorded the same way. An agent
  edit that removes the `decisions` entry, or a gate value with no record behind it, fails
  test_granted_gates_require_decision_records in tests/test_release_gates.py.
* Nothing here asserts affiliation with, endorsement by, liaison with, or participation of any standards
  body, regulator or third party; no patent position is stated or implied; no certification is claimed.

## Addendum, 2026-12-24, at the fold that published this decision

This record admits the specification set **as the frozen candidate carried it**. The fold that published it
edits two paths the derivation register classifies as normative -- `specification/core.md` and the
`R3` basis in `governance/adr/derive-normative-status.py` -- and by the rule above those edits inherit the
admission for nothing: they restate a citation of a gate value, they are not new obligation text, and the
admitted bytes remain the frozen revision's. `governance/normative-status.json` and
`governance/completion-register.json` are regenerated over this record by their own generators, which is why
their `normative_admission` rows move in this fold rather than in the commit that decided it.
