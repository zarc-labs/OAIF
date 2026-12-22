# ADR-0003 — Approver names versus the no-human-reviewer rule

**Status:** Proposed (agent-authored), **explicitly not owner-ratified.**
**Date:** 2026-12-22 · **Decider:** `DELEGATED_AGENT` · **WP served:** WP-02, WP-03, WP-05
**Artifacts affected:** `governance/decision-model.md`, `governance/change-control.md`,
`governance/terminology.md`, `governance/ipr-policy.md`

## Context

Two instructions in force during this campaign are in direct conflict.

* **The work-package text.** WP-03 asks for "named membership", a change-class → approval matrix, and
  "approvals recorded with approver name and date". WP-05 asks for "named approvers".
* **The standing campaign rule**, restated in `SHARED-WAVE2.md`: "Never record or infer a human reviewer,
  approver, sign-off or review date. An empty field is honest." The same brief adds that agent-authored
  work is not an independent review, and `architecture-02-target.md` §9 says "No reviewer, approver or
  sign-off is recorded here, and none can be: agent-authored work is not an independent review."

Both cannot be satisfied. There are no humans in this environment whose approval could be recorded, and an
invented one is not an omission but a fabrication — in a governance document, where it would be relied on
as evidence of review that never happened. The repo's own precedent for the choice is
`specification/references.md`, which records two reported defects as unfounded "rather than corrected,
because correcting a citation that is absent would invent one".

## Options considered

1. **Write plausible names** — a maintainer, a chair, a regional liaison per region. Rejected: fabricated
   identities in a document whose entire purpose is recording who accepted what.
2. **Use placeholders** (`<name>`, `TBD`, `alice@example.com`). Rejected: a placeholder reads as pending
   data entry, so the document looks complete, and the campaign's own standard is that absence must be
   loud rather than silent.
3. **Refuse the work package** — ship nothing that mentions approval. Rejected: the process design is the
   actual deliverable, and it does not need names to be concrete.
4. **Specify roles completely, leave persons structurally absent, and mark every artifact that needs a human
   signature as not complete.** Chosen.

## Decision

**Roles are the deliverable; persons are structurally absent.**

1. Every role is defined concretely — holds, limits, appointment route, removal route, quorum contribution
   — in `governance/decision-model.md` §2. A role definition carries no personal data and is fully
   reviewable without any.
2. Every person slot reads `VACANT`. The one routing handle that the repository already publishes
   (`@zarc-labs/maintainers` in `CODEOWNERS:2`) is cited as routing, never as a person.
3. Every approval-shaped field in a CR reads `NOT_RECORDED`, and `governance/change-control.md` §2 makes a
   CR with a filled human field invalid rather than complete.
4. Where an action genuinely happened in this reconstruction, the actor is `DELEGATED_AGENT` and the date is
   the real date, 2026-12-22. Agent actions are recorded as agent actions and never presented as human
   acceptance — which is why `governance/change-control.md` §6 refuses to let an agent-accepted CR clear a
   release gate.
5. Any artifact that requires a human signature to be effective is marked **`AWAITING_OWNER_APPOINTMENT`**
   and listed as owner-gated rather than counted as done: the decision model (§8, all five regional
   liaisons), the CCB membership (§1 of change-control), term approvals (§4 of terminology, all rows), the
   IPR declaration mode (§7 of ipr-policy), and CR-2026-12-004 itself.

## Consequences

* The deliverables satisfy the *intent* of WP-02/03/05 — a reader can see exactly who would decide what —
  while violating their literal wording about names. That violation is the point and is reported as such.
* Several artifacts are **not complete** and must not be counted as closed by wave 3. They are structurally
  incomplete pending a human act, and the marker says so on the face of each document.
* The approach makes the vacancy measurable rather than invisible: `governance/terminology.md` §5 has to
  state that no term can be approved, which in turn exposes that the specification's normative prose
  already depends on unapproved terms. A named-approver version of these documents would have hidden that.
* Self-reference risk: this ADR is itself an agent-authored governance decision about how approvals are
  recorded. It is `Proposed`, not `Accepted`, and adopting it is a D7/owner act.
* `CHECK_NOT_IMPLEMENTED` for wave 3: no governance document may contain a human approver name or review
  date while any role remains `VACANT`; the positive control is a seeded name failing the assertion.
