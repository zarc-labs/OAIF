# OAIF conformance levels

Status: PROPOSED / REVIEW ONLY / NON-NORMATIVE. No level defined here is held by any implementation,
including this repository's own checker, and no level is an approval. This document states what each
level would require and what evidence actually exists — the second half is the point of the file.

## 0. Naming collision, stated up front

This file is **not** about the 19 contract-declared profiles. Those are a data field:
`specification/profiles.md` and the `profiles` enum in `schemas/interface.schema.json` (19 values,
`embedded` … `diagnostics`), selected inside a contract to accumulate obligations. Reproduce with:
`python -c "import json;s=json.load(open('schemas/interface.schema.json',encoding='utf-8'));print(len(s['properties']['profiles']['items']['enum']))"`
→ 19.

This file is about **conformance levels** — how far an implementation's evidence reaches. The two are
orthogonal and neither implies the other. `specification/profiles.md:3` already states the boundary for
the first of them: "Profile selection alone is not certification."

`CHECK_NOT_IMPLEMENTED`: a wave-3 assertion should refuse any document that uses the word "profile"
for both notions in one sentence, and should pin the vocabulary of this file's levels to the ladder in
`oaif/register.py:148`. Proposed as part of the existing `OAIF2-011` composition/profile row; no new
requirement row is added here.

## 1. The ladder the levels sit on

There is one evidence ladder in this repository and it is not authored here: `oaif/register.py:148`
declares `EVIDENCE_LEVELS` as STRUCTURALLY_VALIDATED, SEMANTICALLY_VALIDATED,
REFERENCE_IMPLEMENTATION_EXECUTED, INDEPENDENT_IMPLEMENTATION_VERIFIED,
NATIVE_TARGET_INTEROPERABILITY_VERIFIED, PHYSICAL_HARDWARE_QUALIFIED, INDEPENDENTLY_APPROVED.
`oaif/register.py:155` makes the last four external by definition, and `oaif/tck.py:80` caps a kit
report at the first three. The mission states the same seven in order in
`governance/missions/oaif-3.0.0-global-sdv-mission.md` §18.

Levels below name which rungs they can occupy and which they can never occupy from inside this tree.

## 2. Level `contract-only` — what exists today

| Property | Value |
| --- | --- |
| Rungs it can reach | STRUCTURALLY_VALIDATED, SEMANTICALLY_VALIDATED, REFERENCE_IMPLEMENTATION_EXECUTED |
| Rungs it can never reach | the four at `oaif/register.py:155`, by construction |
| Claim form | "admits/refuses these named documents; reproduces these named bytes" — never "conformant" unqualified |
| Occupied by | the reference checker `oaif/contract.py`; the canonicalisation corpus; the kit |

Actual evidence situation, all of it re-runnable:

- 20 kit cases, one per mission §18 activity, each with a pass fixture and a matched near-miss
  refusal; 48 fixture files. `python -m oaif.tck verify` → `status CONSISTENT`,
  `activities_declared 20`, `cases_found 20`, `checks_declared 20`, `problems []`.
- `python -m oaif.tck run` → `cases 20`, `outcomes {PASSED: 20}`, and — the number that bounds the
  level — `activities_closed_at_reference 9`, `activities_deferring_external_evidence 11`.
- 35 canonicalisation vectors, 22 accept / 13 refuse, pinned in `conformance/manifest.json:1` as
  profile `oaif-canonical-json/1`, `profile_version` 4.0.0.
- 918 value cases in the collection lane, printed by
  `python collection/dialect4/check_contracts.py` as
  "25 indexed declarations, 410 members, 918 value cases; no provider execution."
- 106 identifiers in `specification/core.md:110`, of which the kit references none by id: measured, zero
  `OAIF2-*` strings appear in any file under tck/cases/. That missing bridge is the subject of
  `conformance/statement-map.md` and is the level's largest honest weakness.

Refusal discipline is the level's real content, not a footnote. A near-miss refused for a reason other
than the rule the case names is scored `FORGED_PASS` (`oaif/tck.py:115`), exercised at
`tests/test_tck.py:792`.

## 3. Level `executable-standard` — defined, and unoccupied

| Property | Value |
| --- | --- |
| Rungs it would need | INDEPENDENT_IMPLEMENTATION_VERIFIED at minimum, plus NATIVE_TARGET_INTEROPERABILITY_VERIFIED for any binding claim |
| Claim form it would allow | "two implementations not sharing a codebase agree on these identifiers, under this corpus version" |
| Occupied by | **nobody.** No implementation of this repository has evidence at this level, including this repository |

Actual evidence situation:

- The kit defers externally on 11 of 20 activities. By deferred level: 5 defer to
  INDEPENDENT_IMPLEMENTATION_VERIFIED, 3 to NATIVE_TARGET_INTEROPERABILITY_VERIFIED, 3 to
  PHYSICAL_HARDWARE_QUALIFIED. Reproduce with
  `python -c "import json,glob,collections;print(collections.Counter(json.load(open(p,encoding='utf-8'))['external']['level'] for p in glob.glob('tck/cases/*.json') if json.load(open(p,encoding='utf-8'))['external']))"`.
  The three hardware-deferred ones are `TCK-TIME_DOMAINS`, `TCK-RESOURCE_CONSTRAINTS`,
  `TCK-PERFORMANCE_MEASUREMENT`. Their intent is a placeholder for evidence this repository cannot
  produce, and they are carried as declared gaps. They are not silently promoted to passing status by
  the fact that their fixtures execute.
- 0 of 120 binding-catalog rows are `DEVICE_EXERCISED`; `fully_qualified` is 0; every row's
  `qualification_state` is `NOT_ASSESSED_BY_REFERENCE_TOOL` (`python -m oaif binding-catalog`).
- All 13 `sdk/*/manifest.json` records say `toolchain.status: GENERATED_NOT_COMPILED` and
  `measured_on_this_host: false`. Six languages ship a round-trip program
  (`C`, `C_PLUS`, `JAVASCRIPT`, `PYTHON`, `RUST`, `TYPESCRIPT`); seven ship a declaration only. No
  compilation is recorded anywhere.
- There is no second implementation in the tree. The differential canonicaliser at
  `tests/test_canonicalisation_differential.py` is written in this repository by the same author as the
  reference tool — `specification/requirements.md` says so in the `OAIF2-003` row — so it is not
  independent-implementation evidence however much it agrees.

Consequence, stated plainly: a lane cannot be promoted into `executable-standard` by adding fixtures.
It requires an external party, and `oaif/register.py:155` refuses the claim until one is named. The
acquisition roles in `governance/compatibility.json` and the witness / scorer role designed at
`research/independent-conformance-program-design-2026-12-21.md:67` §3 are the place that name would arrive;
all are `VACANT`. The programme document this sentence cited until 2026-12-24 — `interop-programme.md`, in this
directory — is not a tracked path and was never written: WP-13 records it PARTIAL at
`governance/relocation/wp-accounting-4.0.0.md:157`, and no stub was created here to make the citation resolve.

## 4. Level `diagnostic` — weaker by design, and the most-abused one

| Property | Value |
| --- | --- |
| Rungs it asserts | none. It is not a rung on the ladder |
| Claim form | "this tool reported these reason strings for this input" |
| Occupancy | available; carries no conformance weight at all |

`specification/core.md:83` decides why this level must never be read as conformance: *"The refusal is
the normative result; the diagnostic is not."* The reference checker stops at the first rule it
reaches, so a document violating two rules yields one reason, and which one depends on evaluation
order. Two conformant implementations may name different rules for one invalid document.

Actual evidence situation: reason strings exist and are pinned per case as `expected_refusal` (for
example `TCK-TIME_DOMAINS` pins the token `must agree`), and the interoperability matcher reports
`qualification_evidence: NOT_VERIFIED` (`oaif/interop.py:246`) with `runtime_conformance:
NOT_ASSESSED` in the same record. So diagnostic output exists and is explicitly non-qualifying. The
gate is a wording gate: a diagnostic result MAY be published, and MUST NOT be described as evidence
that a rule was verified.

## 5. Cross-level rules

1. **No level is a superset claim.** `contract-only` passing does not partially satisfy
   `executable-standard`; the rungs are not proportional credit, they are different evidence sources.
2. **A level is stated with its tuple.** Every claim names contract revision, grammar version,
   document shape and conformance corpus version, and the tuple must resolve to exactly one row of
   `governance/compatibility.json` or it is refused under that file's fail-closed rule.
3. **Higher levels never relax lower ones.** `executable-standard` requires everything `contract-only`
   requires, plus the external party. `diagnostic` is not a level below `contract-only`; it is a
   different axis and cannot be used to excuse a `contract-only` refusal.
4. **Deferrals stay visible.** A level's description MUST list the activities that defer externally
   rather than reporting only the executed subset. `oaif/tck.py:213` derives the activity list from the
   mission rather than restating it, which is what makes a silent drop impossible in the kit and
   possible in prose — this document is where that risk lives.
5. **Self-declaration only, until a body exists.** See `conformance/clause.md` §5 and
   `conformance/ics-proforma.md`.

## 6. What this file deliberately does not do

It proposes no new TCK fixtures. Adding one is a four-way coupling — a mission §18 bullet, a check in
`oaif/tck.py:736`, a digest pin, and a matched refusal must arrive in the same commit, because
`oaif/tck.py:359` refuses a fixture file no input names, `oaif/tck.py:455` refuses a case file the
register does not list, and `oaif/tck.py:463` refuses a fixture tree no case names. The proposals for
the three weakest levels are recorded in `conformance/statement-map.md` §6 instead of being created.
