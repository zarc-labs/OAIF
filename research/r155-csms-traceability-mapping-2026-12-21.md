# UNECE R155 CSMS traceability mapping — DRAFT adjacency note, recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT mapping note**, authored 2026-12-21 in branch `gap/issue-359-r155-csms-draft`
at `9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main). Filed as OAIF issue #359
("UNECE R155 CSMS traceability mapping for freeze/evolve evidence"). This note maps OAIF's
existing Freeze/Evolve evidence artifacts against the evidence-duty structure of UNECE R155
as publicly summarized. It is an **evidence-structure comparison only**: it makes no claim
that OAIF complies with UNECE R155, that any CSMS described here is qualified or certifiable,
or that any obligation, catalog row or normative content is admitted. Admission of any
obligation, catalog row or crosswalk entry is an owner-only act reserved under
`governance/release-gates.json` (`normative_admission: NOT_APPROVED`) and CODEOWNERS
(`@zarc-labs/maintainers`). There is no UNECE/WP.29 affiliation, endorsement or relationship.

## 1. Method and measured census

All in-tree figures below were measured at `9540a15524f90bdb5ca38d59b2279185bed06eec`
(origin/pre-main), not at the `6724cbac` revision issue #359 was filed against. The issue's
probes were re-run at this revision and hold; one count moved (the freeze manifest grew from
412 to 415 pinned rows between the two revisions) and is recorded below. Re-measurement
commands are in section 7.

AB-14 probe, serialized `bindings/catalog.json` (case-insensitive substring over `json.dumps`):

| Probe | Hits at `9540a15` | Role |
| --- | --- | --- |
| `R155` | 0 | AB-14 gap probe |
| `155` | 0 | AB-14 gap probe |
| `SOME/IP` | 6 | positive control (issue-recorded value, reproduced) |
| `ISO 15118` | 5 | positive control (issue-recorded value, reproduced) |
| `zzznotatechnology` | 0 | negative control (probe is not vacuous) |

`specification/references.md`: `R155` → 0, `155` → 0 (same revision).

Census at the same revision:

- Catalog: 120 entries — 73 `EXECUTABLE_SLICE`, 47 `PLANNED_NOT_TESTED`; all 120 carry
  `qualification_state: NOT_ASSESSED_BY_REFERENCE_TOOL` (0 qualified).
- Requirement candidates: 105 proposed obligations `OAIF2-001`..`OAIF2-105` in
  `specification/requirements.md`; none normatively admitted — RFC 2119 terms in
  `specification/core.md:5` are "subject to normative approval", and
  `governance/release-gates.json` records `normative_admission: NOT_APPROVED`.
- Freeze manifest: `governance/baseline-4.0.0.json`, 415 pinned rows (issue #359 recorded 412
  at `6724cbac`; the manifest has since been republished over later tranches), status
  `FROZEN_REVIEW_CANDIDATE`, `source_revision: ef67627bdb223504d13cdf5c7089b34f4f66c870`.
- Completion register: `governance/completion-register.json` evidence ladder (counts block):
  `INDEPENDENTLY_VERIFIED: 0`, `gate_ready: 0`, `hardware_qualified: 0`,
  `software_verified: 105`, `implemented: 219` of `total: 476`;
  `qualification_status: QUALIFIED: 0, NOT_RUN: 475`.
- GAP-REPORT §3 (AB-14, gap study of 2026-12-21), quoted: "**UNECE R155 (CSMS) traceability
  semantics** — Survey Layer 4: forces requirement→interface→implementation traceability. No
  catalog/requirement anchor (`155` → 0). OAIF's freeze/evolve verbs are adjacent but not
  mapped to R155 evidence duties | Owner". §4, quoted: "Security lifecycle evidence | GSDV-50,
  GSDV-79 | ISO 21434, R155, Uptane | Refine + deferred; TARA-on-interfaces unmapped".

## 2. Public-source anchors for R155 — and their limits

The regulation text has NOT been read for this note. The GSDV-50 blocker
`EXTERNAL_SPECIFICATION_REQUIRED` stands: no edition of the regulation is held in-tree, and
nothing below cites a clause number, paragraph or verbatim normative text beyond the public
summaries listed here. Facts are anchored at the level of public summaries:

- **Instrument.** UN Regulation No. 155, "cyber security and cyber security management
  system" — a UN WP.29 vehicle regulation under the 1958 Agreement; the public text is
  published at `https://unece.org/sites/default/files/2023-02/R155e%20%282%29.pdf`
  (retrieved 2026-12-21; existence and title only, full text not read).
- **Duties at summary level.** The regulation makes a documented Cyber Security Management
  System (CSMS) a precondition of vehicle type approval; a public summary of the official
  text records that "the Approval Authority or its Technical Service shall verify that the
  vehicle manufacturer has a Cyber Security Management System in place" (search-excerpt
  level; the full clause was not read). Public summaries describe lifecycle duties in terms
  of: risk identification and analysis, documented cyber-security case and information
  packages, cyber-threat monitoring and response, mitigation, and re-assessment on change.
  Annex 5 of the regulation is described in public vendor summaries as an enumerated
  cyber-threat/attack-vector list (one summary counts 69 vectors; vendor-summary level, not
  verified against the official text).
- **Application dates.** Public summaries record entry into force in January 2021 and EU
  application via Regulation (EU) 2019/2144 from 6 July 2022 (new vehicle types) and
  7 July 2024 (all new registrations). Summary-level; not re-derived here.
- **Survey anchor.** The gap study's industry survey (Layer 4,
  `inputs/industry-sdv-stack-survey-2026-12-21.md`): "UNECE WP.29 R155 (CSMS) / R156 (SUMS) ·
  Type-approval obligations for cyber- and software-update management; indirectly force
  traceability requirement → interface → implementation. Relevance: MEDIUM-HIGH." The survey's
  NON-CLAIMS items are not asserted anywhere in this record.

## 3. The adjacency mapping — evidence structure only

Each row below pairs a R155 evidence duty (summary-level, section 2) with the OAIF artifact
whose structure is adjacent. "Adjacent" means: the OAIF artifact exhibits the same evidence
*shape* (a pinned, reproducible, refusal-on-drift record of what was assessed). It does not
mean the artifact discharges the duty, was produced for that purpose, or would be accepted by
any Approval Authority or Technical Service. No row is a compliance mapping.

| R155 evidence duty (public-summary level) | OAIF adjacent artifact | Adjacency, and its hard limit |
| --- | --- | --- |
| Configuration control of the assessed design; documented baseline | Freeze manifest `governance/baseline-4.0.0.json` (415 path/size/SHA-256 pins) + `python -m oaif baseline-verify` | Same shape: a deterministic, reproducible, drift-refusing inventory pinned to a revision. Limit: the manifest is "an integrity record, not a signature" (`governance/design-freeze.md`) and its status is `FROZEN_REVIEW_CANDIDATE` — a review candidate, not an assessed type. |
| Reproducibility of what was assessed | OAIF2-052 (`specification/core.md:154`): a frozen inventory record MUST be reproducible from the tracked bytes it names and MUST be written only by its declared generator | Same refusal discipline (digest disagreement ⇒ refusal). Limit: an OAIF candidate obligation, not normatively admitted. |
| Change-management / impact analysis on the assessed design | OAIF2-026 (`specification/core.md:128`): conservative change classification reporting `NOT_PROVEN` rather than inferring undemonstrated compatibility; the Evolve verb's `compare`/`offer`/`requirement`/`match` review records | Same shape: every change classified, nothing auto-approved. Limit: review records, not an assessed change-approval process. |
| Verification activities evidenced per artifact | `governance/verification.md` per-run ledger; consolidated CI verdicts (freeze manifest cites settled run 50700709095, 925 test methods, revision `1d35c55d`); completion-register `verification_status` ladder | Same shape: claims bound to named runs and revisions. Limit: `INDEPENDENTLY_VERIFIED: 0` — every verification in the ladder is author-side; R155-type assessment requires authority-side verification, which OAIF has none of. |
| Re-assessment on change; continuing monitoring | Evolve verb (`specification/future-interoperability.md` decision procedure step 7: repeat mapping and qualification for affected pairs) | Same shape: change re-enters qualification. Limit: a design procedure text, not operating monitoring/response telemetry, which R155's lifecycle duties include and OAIF has no semantics for. |
| Traceability requirement → interface → implementation (survey characterization) | `specification/requirements.md` OAIF2 register ↔ `bindings/catalog.json` rows ↔ evidence columns of `governance/completion-register.json` | Same shape: three-layer register with explicit per-row evidence. Limit: none of the 105 obligations is admitted, all 120 catalog rows are `NOT_ASSESSED_BY_REFERENCE_TOOL`, and no R155 anchor exists in either register (section 1 probes). |

Verbs explicitly out of the mapping: Specify and Validate produce contracts and checker
reports that carry no assessment evidence of their own; Bind produces review records whose
qualification field reads `NOT_ASSESSED_BY_REFERENCE_TOOL`. Freeze and Evolve are the only
verbs whose artifacts have the evidence-record shape R155 duties gesture at, which is why the
mapping table above names them.

## 4. What this mapping deliberately does not cover

- **Threat semantics.** No TARA, no attack-vector enumeration, no Annex-5-style threat
  taxonomy. AB-11's probe state (`21434` → 0 in catalog) applies equally here; the GAP-REPORT
  §4 note "TARA-on-interfaces unmapped" stands.
- **Software-update management.** R156/SUMS duties (software update management system,
  update assurance) are adjacent to but distinct from R155's CSMS duties. Issue #354
  ("Update-lifecycle interface semantics: Uptane, UNECE R156 SUMS, ISO 24089") remains open
  and has no in-tree draft at this revision; the update-management leg of the R155/R156
  evidence structure is left to that track and is not mapped here.
- **Hardware and HIL obligations.** Anything requiring physical vehicles, HIL rigs or
  authority-side assessment is hardware/authority-dependent and is never recorded as a
  simulated pass anywhere in this note.
- **ISO/SAE 21434 clause structure.** Referenced by GSDV-50 as a required external
  specification; not held, not mapped.

## 5. GSDV-50 / GSDV-79 recorded status, quoted

From `research/global-sdv-coverage-2026-12-18/coverage-obligations.csv` at this revision,
verbatim:

- **GSDV-50** "Security lifecycle evidence" (P0, MAP):
  `RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]`
  (linked candidate OAIF2-029). Its dispositions.md entry names the blockers this note
  inherits: "The 21434 and UNECE R155/R156 editions, an authorised pipeline for
  signed-artifact verification, and a reviewer".
- **GSDV-79** "Secure communication requirements" (P0, NEW):
  `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]`
  (linked candidate `UNMAPPED`). Blockers per dispositions.md: the selected security-standard
  editions on file and an independent reviewer.

This note changes neither disposition. It records that the R155 evidence duties they name are
the same duties section 3 maps structurally, and that all three blockers of GSDV-50 (external
specification, licensing, independent assessment) remain exactly as recorded.

## 6. Owner review checkpoint — admission reserved

- This note is a DRAFT awaiting owner review. Review routing: `@zarc-labs/maintainers`
  (CODEOWNERS). No review, approval, admission or acceptance is recorded by this file.
- Reserved to the owner, and NOT done here: any catalog row or `specification/references.md`
  entry naming R155; admission of any obligation touching R155 evidence; any decision to
  state R155 relevance publicly; any acquisition of the regulation text into-tree (which
  would engage GSDV-50's licensing blocker); any CSMS, type-approval or qualification claim.
- Structural ceiling: OAIF names certification as a non-goal
  (`specification/architecture.md`, Non-goals: no "ISO certification, production release"
  claim), and `governance/release-gates.json` records no admission campaign scheduled. This
  note therefore cannot and does not move any gate state.

## 7. Re-measurement

Run from the repository root at the revision under test:

```
python - <<'EOF'
import json
cat = json.load(open('bindings/catalog.json', encoding='utf-8'))
s = json.dumps(cat)
for t in ('R155', '155', 'SOME/IP', 'ISO 15118', 'zzznotatechnology'):
    print(t, '->', s.upper().count(t.upper()))
print('entries:', len(cat['entries']))
r = open('specification/references.md', encoding='utf-8').read()
print('references.md R155 ->', r.count('R155'))
bm = json.load(open('governance/baseline-4.0.0.json', encoding='utf-8'))
print('baseline rows:', len(bm['files']), 'status:', bm['status'])
cr = json.load(open('governance/completion-register.json', encoding='utf-8'))
c = cr['counts']
print('gate_ready:', c['gate_ready'], 'independently_verified:', c['independently_verified'], 'qualification QUALIFIED:', c['qualification_status']['QUALIFIED'])
EOF
```

Expected at `9540a15`: R155 → 0, 155 → 0, SOME/IP → 6, ISO 15118 → 5,
zzznotatechnology → 0, entries → 120, baseline rows → 415,
gate_ready → 0, independently_verified → 0, QUALIFIED → 0. Re-running the same block at the
tip of this tranche's branch yields baseline rows → 416 (the republish adds one pinned file,
this note itself; a freeze manifest cannot pin its own future bytes). All other figures hold
at either revision.