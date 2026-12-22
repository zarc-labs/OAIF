# ADR-0002 — Authority resolution order, including external executable standards

**Status:** Proposed (agent-authored), not ratified.
**Date:** 2026-12-22 · **Decider:** `DELEGATED_AGENT` · **WP served:** WP-01
**Artifact:** `governance/authority-model.md` §4–§5

## Context

Two sentences in the tree already point at this problem and stop short of solving it.
`specification/core.md:5`: "Any contradiction blocks admission until resolved." `governance/README.md`:
"A discrepancy blocks admission." Blocking admission is a consequence, not a rule for a reader holding
two documents that disagree right now.

The disagreement is not hypothetical. Measured at this baseline:

* `schemas/interface.schema.json:1458` and `collection-4.0.0/dialect4/schema.json:7` both declare
  `const "oaif/4.0.0"`, with `required` sets `['format','id','version','description','members']` and
  `['format','identity','revision','purpose','types','interactions']`. No document satisfies both and no
  artifact declares a winner. Dialect 4 is a second complete grammar, not a schema variant:
  `PRIMITIVES` and the five-state action lifecycle sit at `collection-4.0.0/dialect4/model.py:15-18`, and
  its own syntax vocabulary at `:76`.
* `governance/capability-matrix.json` and `governance/architecture-coverage.json` are authored inputs with
  no writer in the tree (`oaif/register.py:77` reads the matrix; `tests/test_evidence_classes.py:167`
  admits the class of problem). Authored records that look generated are a distinct hazard: a reader
  assumes a pipeline keeps them honest, and nothing does.
* The repository also has generated artifacts that must not be authorities: `sdk/` (32 rows, all
  `REGENERATE`), `governance/completion-register.json` and `governance/completion-dashboard.md`.
* And it cites external executable standards nobody has opened. `specification/references.md` records the
  consequence itself: nearly every relevant row reads `NOT_VERIFIED`, "No licensed standard's text was read
  in producing this register, and no clause-level citation appears in it", and two reported defects were
  answered as "unfounded rather than corrected, because correcting a citation that is absent would invent
  one".

## Options considered

1. **A single linear precedence** — prose over schema over code. Simple, and wrong: it makes a schema
   that accepts an illegal document authoritative over prose that forbids it, or the reverse, depending
   on which end of the list you like.
2. **Schema first** (the validator is the truth). This is what a machine-readable culture drifts toward;
   it deletes every obligation the schema cannot express, including the cross-document and
   ordering-dependent ones `specification/core.md:95` requires of a registered extension.
3. **External standards first** — an ISO or AUTOSAR text outranks OAIF prose wherever they meet. This is
   what a downstream reader might assume already, and it is unverifiable here: the texts are not in the
   tree, and treating an unread document as superior is authority by reputation.
4. **Domain-split precedence plus suspension plus a mapping gate for external claims.** Chosen.

## Decision

**Domain-split, not linear, with suspension as the conflict state and an admission gate for external
authority.**

1. **Structural validity is the schema's; semantic obligation is prose's.** A schema that accepts what
   prose forbids is under-specified and prose governs; a schema that refuses what prose requires is a
   defect in the schema. Neither is a tie-break of the other in general, and pretending they are is how
   a validator quietly rewrites a specification.
2. **Generated and executable artifacts never resolve anything.** They restate. `oaif/vocabulary.py:212`
   is the precedent this rule generalises: the generator refuses to touch a file that is not already its
   own canonical output, because a generator that also reformats turns a one-line change into an
   unreviewable diff. `specification/core.md:5` already demotes the checker — "not a substitute for the
   specification" — and `specification/core.md:89` already says the refusal, not the diagnostic, is the
   normative result.
3. **Two equal claimants to one identity token are both suspended**, not ranked. Neither is operative for
   conformance; a reader may conform to one only by naming which; nobody may repair the suspension by
   recency, by which one the tool implements, or by byte count; only a recorded owner decision naming the
   surviving identity closes it. Suspension was chosen over picking a winner because each existing
   artifact holds a capability the other cannot express, so any choice today is a semantic loss the wave
   has no authority to take.
4. **External executable standards have no direct authority.** An external document overrides OAIF prose
   only through a declared, edition-pinned, admitted mapping plus an alignment obligation stated in a
   normative document — and today no such mapping exists, because no external text has been opened here.
   A conflict with an external body is therefore a standards-tracking CR, never a silent override. This is
   the same stance `bindings/catalog.json` takes in its Korean TTA row, which refuses to author a grammar
   on standards it could not retrieve.

## Consequences

* F-4 becomes actionable rather than existential: the candidate can be reviewed while both grammars are
  suspended, and a reader cannot accidentally treat `oaif/4.0.0` as settled.
* External alignment is now visibly gated: a claim like "OAIF conforms to SOVD" fails this rule until a
  mapping CR names an edition, which is the outcome the evidence rules in `specification/assurance.md`
  already demand of a pin.
* The rule assigns responsibility for authored-but-generation-looking records: they are `informative` and
  their authority is their own basis fields, so `governance/capability-matrix.json`'s all-null
  `status` column is preserved behaviour rather than an oversight.
* Cost: suspension needs a decider, and the decider is `VACANT`. The rule therefore ships with an open
  blocking CR (CR-2026-12-001) instead of a resolution, which is the honest state and not a completion.
* `CHECK_NOT_IMPLEMENTED` for wave 3: two schema documents declaring the same identity `const` with
  non-equal `required` sets must both be marked suspended, and no release record may cite either as
  authoritative while suspended.
