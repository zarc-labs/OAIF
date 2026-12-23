# OAIF errata register

Status: PROPOSED / REVIEW ONLY / NON-NORMATIVE. **Zero rows.** No erratum has been raised, accepted,
rejected or published against anything in this repository, and nothing below may be read as though one
had. This file defines the route by which an erratum would be recorded; it does not record one, and an
empty register is not a claim that the artifact is free of defects.

**Recorded:** 2026-12-23, actor `DELEGATED_AGENT`. **Review status:** `NOT_RECORDED` — no reviewer,
approver or sign-off is named here or anywhere else in this repository, and an agent-authored route is
not an independent review (`GOVERNANCE.md`, `governance/decision-model.md` §4).

## 1. What this register is, and what four documents already assume

Four tracked documents point here, and each expects a different thing from it:

| Citer | What it expects | Where |
| --- | --- | --- |
| `conformance/clause.md` §8 | that `OAIF-E-N` identifiers exist as a named set a conformance claim can state its consumption of | `conformance/clause.md:145` |
| `conformance/ics-proforma.md` §3.11 | a list of consumed `OAIF-E-N` ids, else the literal `NONE_PUBLISHED` | `conformance/ics-proforma.md:79` |
| `conformance/statement-map.md` §2.2 | the allocation rule for the `OAIF-E-N` prefix | `conformance/statement-map.md:55` |
| `governance/platforms/executable-standards-policy.md` §6 | the place a real external-representation dispute "gets recorded when one exists" | `governance/platforms/executable-standards-policy.md:169` |

Until this file existed, every one of those pointers was dangling: `git ls-files | grep -ci errata`
returned `0`, and the same search through every revision — `git log --all --diff-filter=A --name-only --
'conformance/errata.md'` — returned nothing, against a control form returning one added path for
`'*review-register*'`. So the identifiers `OAIF-E-N` were cited as though published, in a clause that
makes a conformance claim depend on them, with no artifact behind the citation.

## 2. Identifier form and allocation

An erratum identifier is `OAIF-E-` followed by a positive decimal integer with no leading zeros. The
sequence is monotonic and **never reused**: a withdrawn erratum keeps its identifier and changes state,
because a consumer that recorded `OAIF-E-7` must be able to ask what became of `OAIF-E-7` and get one
answer.

Allocation is not this file's act and not an agent's. An identifier is minted only when a decision
record under `governance/change-control.md` admits a finding as an erratum; until then the finding lives
as a CR or an issue and carries no `OAIF-E-` id. That keeps the register's contents downstream of the
decision body rather than a way of pre-empting it. `governance/release-gates.json` records
`independent_review: NOT_RUN` and the approver role `VACANT`, so on today's tree no identifier can be
minted at all — the register being empty is therefore a statement about the board, not about the
artifact's correctness.

## 3. The row shape

One table per erratum, fields as below. The shape is fixed here so that the first real row cannot be
authored into whatever form was convenient at the time, and so a consumer can tell an incomplete row
from a complete one:

| Field | Content | Why it is required |
| --- | --- | --- |
| `id` | `OAIF-E-N` | what a claim cites |
| `raised` | date, and the raised-by role name rather than a person | the ownership register keeps person slots `VACANT` by design |
| `affects` | the exact path or identifier changed, plus the revision it was changed at | a conformance claim is scoped by revision (`conformance/clause.md` §8) |
| `observable` | whether behaviour changes: `BEHAVIOUR_CHANGE` or `EDITORIAL` | this is the value that decides whether an existing claim must be restated |
| `state` | `OPEN`, `ACCEPTED`, `REJECTED_JUSTIFIED`, `WITHDRAWN` | the four dispositions the change-control vocabulary already uses, so one finding does not need two state machines |
| `decision` | the CR id that admits it | an erratum with no CR is a rumour |
| `claim_effect` | what a prior conformance claim must now say | the restatement duty in `conformance/clause.md` §8 is unenforceable without it |

No row of this table exists yet. A plausible-looking example row — an invented signature against an
invented clause — is exactly what `governance/platforms/executable-standards-policy.md` §6 refuses for
the same reason this file refuses one: the artifact would then be evidence for a dispute that never
happened.

## 4. What consumers read today

- An ICS section 3.11 is completed `NONE_PUBLISHED`. That value is truthful, not a placeholder: no
  erratum is published, so no erratum was consumed.
- A conformance claim under `conformance/clause.md` §8 states the same empty set. When a row with
  `observable: BEHAVIOUR_CHANGE` is admitted against an identifier a claim asserts, that claim MUST be
  restated rather than annotated — §8's own words — and the `claim_effect` field is where the restated
  text is recorded.
- `conformance/statement-map.md` may cite the prefix as defined; it may not cite an instance, and none
  exists to cite.

## 5. Reproducing the empty state

```
git ls-files | grep -ci errata                       # 1: this file, and no other
git ls-files conformance | wc -l                     # 42: the register joined the set this gate counts
grep -rEn "OAIF-E-[0-9]" . --exclude-dir=.git | grep -vc "conformance/errata.md"   # 0: no instance
grep -rln "OAIF-E" . --exclude-dir=.git | grep -vc "conformance/errata.md"         # 3: citers of the form
```

The third command is the assertion this file's status line rests on: outside these pages, nothing in the
tree carries a digit-suffixed identifier, so there is no allocated erratum anywhere. The fourth counts
documents citing the identifier *form* — `conformance/ics-proforma.md`, `conformance/statement-map.md`
and `governance/relocation/wp-accounting-4.0.0.md` — which is a different question, and three is the
answer to it. Inside this file the same pattern matches three illustrative occurrences of `OAIF-E-7`, in
§2's non-reuse sentence and in §5's own description of them; an occurrence in prose is not a row.
`conformance/clause.md` cites the path without the identifier form, so it appears in the fourth count and
not in the third.

## 6. Non-claims

This register is not a defect tracker, a security advisory feed, an issue list or a change log; those
routes exist elsewhere (`governance/change-control.md`, the repository's issues). It records no review,
no approval and no date on which anyone reviewed anything. It admits nothing, qualifies nothing and
changes no value in `governance/release-gates.json`. Authoring the route does not satisfy the errata
limb of any maturity criterion by itself: a route with no instances shows only that a future instance has
somewhere to go.
