# Decision register — DRAFT structure and provenance rules, drafted 2026-12-21

Provenance: DELEGATED_AGENT_SPEC_GAP_DRAFTS_2026-12-21

> **DRAFT — NOT ADMITTED.** Normative admission is reserved to the owner (core.md:5 "subject to
> normative approval"); the release-gate actor constraint (tests/test_release_gates.py:215)
> structurally prevents agent admission.

Status: **draft proposal**, authored 2026-12-21 in branch `gap/issue-363-spec-gap-drafts` at base
`6724cbacfdce9e04fba6f257abe58d9b85117a29`, answering OAIF issue #363. This file drafts a register
structure and provenance rules. It creates no register file, records no decision, admits nothing,
and names no human reviewer, approver or decision-maker. No conformance, qualification or approval
claim is made.

## 1. The gap as declared

`specification/architecture.md:241` (measured):

> * **What is not modelled.** No decision register exists. The design decisions this file records
> were taken before the trace and gate machinery, and reconstructing a decision log for them would
> be invention, so the absence is stated rather than filled.

The declaring text supplies the draft's first rule: **forward only**. The absence is honest; the
fix is a register that starts now and never pretends to know earlier history.

## 2. What decision-bearing structures already exist (measured)

- **Release-gate decision records — human-gated, admission-bearing.** `governance/release-gates.json`
  carries a `gates` map and a `gate_evidence` map; a future `decisions` map (gate name →
  {`actor`, `date`, `record`}) is checked by
  `tests/test_release_gates.py::test_granted_gates_require_decision_records` (:198-216): the actor
  must not contain "agent" in any case (:215, "an agent-authored record is not an independent
  human approval"), the date must match `^\d{4}-\d{2}-\d{2}$` (:214), and the record path must
  exist in the tree. The `normative_admission` gate's own `planned_method` states an admission "would be
  recorded as a decisions entry in this file naming a human actor and an in-tree record path".
- **An owner-directed decision precedent — prose.** `governance/design-freeze.md:3`: "Decision:
  Owner-directed freeze of the complete clean-sheet review candidate, 2026-12-19." This is the
  shape of a decision recorded as owner-directed, with its date and its non-claim ("not an approved
  normative standard or production release").
- **Campaign delegated-decision tokens — external to the repo.** The 2026-12-21 research records
  carry `Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21` and reference decisions D-01/D-05 of
  "the campaign's delegated-decision register" (`research/dlt-exclusion-disposition-2026-12-21.md`),
  a register that lives outside this repository.
- **Commit provenance.** Recent commits carry `Provenance: DELEGATED_AGENT_...` trailers under the
  agent author identity; no human identity appears on agent-authored commits.

Nothing in the committed tree is a general engineering-decision register: the two structures above
cover gate admission (human-only) and one frozen decision (owner-directed prose). The gap at
:241 is real.

## 3. The forward-only rule

1. Entries begin at the register's creation date. **No entry is back-filled for any decision taken
   before it.** Reconstructing a decision log for pre-existing decisions "would be invention"
   (`specification/architecture.md:241`); the draft adopts that sentence as a rule, not a lament.
2. Pre-existing decision-bearing records (`governance/design-freeze.md`, the
  `release-gates.json` evidence map, dated research records) may be **linked** as context by a new
  entry; they are never restated, re-decided or absorbed as register entries.
3. Entries are immutable once recorded. A reversal is a **new entry** that links `supersedes`; the
  superseded entry is never edited or deleted. This follows the repository's own evolution rule:
  "Do not reuse removed IDs/codes" (`specification/interoperability.md`, Evolution section) and the
  immutability discipline applied to contracts.
4. The register's first entry, if the owner lands it, records the register's own creation: its
  date, its forward-only start, and its scope limits. This draft lands **no entries at all** — not
  even a genesis entry; populating the register is a landing act, listed in §7.

## 4. Proposed register structure

A proposed `governance/decision-register.json` (draft shape only — **not committed here**),
following the machine-checked governance conventions of `governance/release-gates.json`
(a `format` const, typed maps). Whether the register is JSON, Markdown, or both is an owner
decision at admission; the JSON skeleton below is the draft shape.

```json
{
  "format": "oaif.decision-register/1",
  "status": "DRAFT_NOT_ADMITTED",
  "forward_only_from": "YYYY-MM-DD",
  "entries": []
}
```

### 4.1 Entry fields

| Field | Type | Rule |
| --- | --- | --- |
| `id` | `DR-` + three digits | monotonic, unique, never reused (the repository's identifier-stability discipline) |
| `date` | `YYYY-MM-DD` | the same regex the release-gate decision records enforce (`tests/test_release_gates.py:214`) |
| `subject` | string | the question the entry decides |
| `decision` | string | what was decided, in one statement |
| `grounds` | array of citations | measurements and `file:line` references supporting the decision, in the style of the dated research records' "Measured grounds" sections |
| `provenance` | object (§5) | the actor token, campaign, branch and base revision |
| `record` | in-tree path | the committed record carrying the full reasoning, mirroring the release-gates `record` field convention |
| `supersedes` | `DR-` id or null | the entry this one reverses; never null-and-empty — a reversal always names its target |
| `scope` | string | what the decision does **not** decide; the non-claim half of every entry |

### 4.2 What the register is for

Engineering and design decisions taken **within** the frozen-candidate campaign: exclusions,
dispositions of research rows, draft landings, measurement verdicts, tooling choices — the class of
decision the 2026-12-21 records already take under delegated authority (D-01, D-05) but record only
in prose and in an external campaign register.

### 4.3 What the register is not for

- **Not gate admission.** A release-gate admission is recorded in the `release-gates.json`
  `decisions` map with a **human** actor, enforced by
  `tests/test_release_gates.py::test_granted_gates_require_decision_records`. The proposed register
  must never be cited as satisfying that gate, and no entry may flip any gate state.
- **Not normative admission.** `specification/core.md:5` reserves RFC 2119 force to normative
  approval; `governance/release-gates.json:13` records `normative_admission: NOT_APPROVED`. An
  entry that would admit specification text, a schema member or a checker behavior is refused — the
  register records decisions *about* the candidate, never admissions *of* it.
- **Not a history of the pre-register past.** §3 governs.

## 5. Provenance rules

1. **Every entry carries a `DELEGATED_AGENT` token** in `provenance.actor` — the estate's existing
   token style (`DELEGATED_AGENT_DECISIONS_2026-12-21` on the 2026-12-21 records; this draft family
   uses `DELEGATED_AGENT_SPEC_GAP_DRAFTS_2026-12-21`). The token names the delegation under which
   the decision was taken, not a person.
2. **No human reviewer, approver or decision-maker identity is ever recorded** — no name, no
   handle, no email, no signature. The dated research records state the rule for themselves
   ("No human reviewer, approver or decision-maker is named or implied anywhere in this record",
   `research/dlt-exclusion-disposition-2026-12-21.md:8`); the register generalizes it to every
   entry. Naming a human as approver of an agent-taken decision would invent an approval that did
   not occur.
3. **The actor constraint is directional and must not be blurred.** `tests/test_release_gates.py:215`
   refuses any gate-decision actor containing "agent" — an agent-authored record "is not an
   independent human approval". The proposed register inherits that logic from the opposite side:
   its entries are agent-provenanced **by construction**, and that is precisely why they can never
   serve as gate-admission records. A `DELEGATED_AGENT` token in this register is provenance, never
   approval; a human actor in the `release-gates.json` decisions map is the only shape that gate
   accepts, and only an owner may write it.
4. **Provenance binds to a revision.** Each entry's `provenance` names the branch and the base
   revision it was taken at, so an entry can be traced to the bytes it decided about — the same
   discipline the freeze manifest applies to files.

## 6. Relationship to existing records

| Existing record | Relationship to the proposed register |
| --- | --- |
| `governance/design-freeze.md` (owner-directed freeze, 2026-12-19) | pre-register; linkable as context, never an entry (§3.2) |
| `governance/release-gates.json` `decisions` map (future, human-gated) | the admission channel; the register never substitutes for it (§4.3) |
| `research/global-sdv-coverage-2026-12-18/dispositions.md` (recorded dispositions, 2026-12-20) | pre-register research judgements; linkable, never absorbed |
| `research/dlt-exclusion-disposition-2026-12-21.md` (D-01), `research/catalog-test-inventory-2026-12-21.md` (D-05) | the nearest precedent: decisions already taken under delegation, recorded as dated prose; the register would give future decisions of this class a structured home |
| Commit `Provenance:` trailers | the same token discipline at commit granularity; the register is its document granularity |

## 7. Non-goals and what admission would require

Non-goals: no register file is created by this draft; no entry is recorded; no pre-existing
decision is back-filled; no gate state, gate evidence or admission record is touched; no human
identity is named anywhere.

Admission would require, as owner acts: the register file at a chosen location and format; the
first (genesis) entry recording the forward-only start date; a decision on whether the
campaign's external delegated-decision register (D-01, D-05 and successors) migrates into it — and
if it does, that migration is itself a forward-only entry, not a back-fill; suite coordination if
any test is written to check the register (the natural check mirrors
`test_granted_gates_require_decision_records`: token shape, date regex, in-tree record path, and
the absence of human identities); and a freeze-manifest republish, since the register file would be
a newly tracked file the manifest must pin.

Until then `specification/architecture.md:241` stands as the honest record of the absence, and this
file is a proposal to fill it forward — nothing more.