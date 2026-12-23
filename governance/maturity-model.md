# Maturity model: Draft, Candidate, Release Candidate, Recommendation

> **Informative as to the assessment, normative as to the ladder's shape — and nothing more.** This
> ladder admits nothing. It is a measuring instrument this lane proposes; only a CCB decision under
> `governance/change-control.md` may adopt it, and only the owner may move a version up it.

**Recorded:** 2026-12-22, actor `DELEGATED_AGENT`, baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c`.
**Review status:** `NOT_RECORDED`.

## 1. Two rules the ladder is built on

1. **Every criterion is a measurement with a printed command, or it is not a criterion.** "Mature",
   "robust" and "well-reviewed" appear nowhere below. Each row names the artifact and the value that
   clears it, so a reader can check the claim without asking this repository's permission.
2. **Advancement depends on evidence and review, and the deciding body may decline.** That is the shape
   of the W3C Recommendation Track, which the directive names as the reference pattern: implementation
   experience and wide review gate advancement, and the Team is not obliged to advance a document that
   has the votes but not the evidence. `SECONDARY_ONLY — known from the owner's directive text, not from
   the primary source`: the W3C Process Document was not fetched here, so no stage name, window or
   quorum of theirs is quoted as a rule. What is borrowed is the *dependency*, not the vocabulary.

OAIF's level is never self-declared. The `candidate` label this tree already carries
(`status: FROZEN_REVIEW_CANDIDATE`) names a **freeze state**, not a maturity level: it says the bytes are
fixed for review, and `specification/interoperability.md:308` defines it as "A proposed OAIF 4.0.0
baseline under review, not an approved normative standard or production release". The two axes are
orthogonal, and reconciling them is ADR-0004's job.

## 2. The ladder

### 2.1 Draft → Candidate

| # | Criterion | Clears when |
| --- | --- | --- |
| D1 | One identity, one meaning | no two schema documents declare the same identity token with conflicting `required` sets, or the conflict is resolved by a recorded owner decision |
| D2 | Structure authority exists | every normative structure has a schema in `schemas/` named by a `normative` row in `governance/normative-status.json` |
| D3 | Obligations are traceable | every obligation row is cited by at least one test method, and every `def test_` in `tests/test_*.py` is cited by name (the C-1 condition) |
| D4 | Bytes are frozen | a freeze manifest carries one `(path, size, sha256)` row per tracked file and `python -m oaif baseline-verify` is green against it |
| D5 | Limits are written down | a non-claims register states what the artifact does not provide, in the same document a reader would otherwise over-read |
| D6 | No blocking conflict open | no `conflict`-class CR is `SUSPENDED` or `OPEN` against a path the release surface contains |

### 2.2 Candidate → Release Candidate

| # | Criterion | Clears when |
| --- | --- | --- |
| C1 | **Two independent implementations of the portable conformance suite** | two implementations, from different organisations and not sharing the reference checker's code, each run the suite and each produce a machine-readable result set; disagreements are dispositioned, not averaged |
| C2 | Wide review happened | at least three reviewing parties outside the authoring team filed findings against the release surface, each finding linked to a CR and a disposition |
| C3 | Normative admission recorded | `normative_admission` moves from `NOT_APPROVED` to a granted state naming a human actor and a decision record |
| C4 | Terms approved | every term used inside an obligation statement carries `Approved` in `governance/terminology.md` |
| C5 | Evidence reaches a target, or the limit is declared | at least one catalog row per profile family carries `evidence_basis: DEVICE_EXERCISED`, **or** the release states that no target-reaching evidence exists and no binding is qualified |
| C6 | Conformance machinery published | a conformance clause, an implementer conformance statement proforma and an errata route exist and are referenced from the specification |
| C7 | Rights closed | `rights_clearance` is recorded for the specification, the schemas and every dependency row `NOTICE` marks `NOT_RECORDED` |
| C8 | Register dispositions complete | no completion-register row has an empty `disposition` |

### 2.3 Release Candidate → Recommendation

| # | Criterion | Clears when |
| --- | --- | --- |
| R1 | Gate clean | no unresolved CR affects the proposed release (`governance/change-control.md` §6), evaluated as a list of named CRs, empty |
| R2 | Immutable publication | a release tag exists whose target is the frozen revision, and the published artifact digests are enumerated in the release record |
| R3 | Provenance and signing | `supply_chain_integrity` moves off `NOT_RUN`: the release is built from a signed record a third party can verify without trusting this tree |
| R4 | Implementation report | the C1 implementations still agree at the released revision, and every erratum raised since C1 is dispositioned |
| R5 | Authorization recorded | `release_authorization` moves from `NOT_GRANTED` to a dated owner decision naming the revision |
| R6 | Known-limitations and migration published | a reader can see what the release cannot do and how to move to it |

## 3. Assessment of the current `4.0.0` candidate against this ladder

Verdict up front, because it is the honest one: **the artifact is a `Draft` on this ladder, not a
`Candidate`.** It clears D2, D3, D4 and D5; it fails D1 and D6, and D1's failure is the one that makes
the token `oaif/4.0.0` ambiguous. It clears **none** of the eight Candidate→Release-Candidate criteria
and **none** of the six Recommendation criteria. A `4.0.0` Recommendation is not near, and describing
the current state as "candidate awaiting release" would overstate it.

| Criterion | Met? | Evidence |
| --- | --- | --- |
| D1 one identity, one meaning | **not met** | `schemas/interface.schema.json:1456` and `collection-4.0.0/dialect4/schema.json:7` both declare `const "oaif/4.0.0"` with disjoint `required` sets; both rows are marked suspended in `governance/normative-status.json`; fork F-4 open |
| D2 structure authority exists | met (with a gap) | 15 `*.schema.json` + `schemas/profiles.json` carry `normative` rows; the gap is that dialect 4 has no field for `$defs/outcome`, `facets` or `profiles`, so one structure has two authorities |
| D3 obligations traceable | **met** | `python -m unittest tests.test_traceability` → "Ran 10 tests … OK"; census at this record's baseline: `949` methods across `70` `tests/test_*.py` modules, all cited by name. Re-measured 2026-12-23: `1,011` `def test_` across `75` modules, and the traceability gate that forces every one of them into an obligation row is green in the newest settled consolidated verdict (run 51241348220 at `7f3c9ff6eaf08198f46935c2b05c7613f5269b58`, `Ran 1008 tests`, `OK`); the three methods missing from that figure post-date its checkout |
| D4 bytes frozen | **met at baseline, red after this lane's commit** | `python -m oaif baseline-verify` → `files_verified: 559`, exit 0 before this lane added files; the new un-pinned paths are expected per C-2b and are reported, not repaired. Re-measured 2026-12-23 at `446e1dd`: `git ls-files | wc -l` returns 630 and the manifest carries 629 rows — tracked minus itself, which `oaif/baseline.py:304` implements as `p for p in tracked_paths() if p != MANIFEST` — so the criterion holds structurally while its counts move with every lane |
| D5 limits written down | **met** | `specification/assurance.md` non-claims register; `specification/architecture.md:241` refuses an invented decision log |
| D6 no blocking conflict open | **not met** | CR-2026-12-001 is `SUSPENDED` with `blocks_release: true` (`governance/change-control.md` §9) |
| C1 two independent implementations | **not met** | `governance/release-gates.json`: `independent_implementations: NOT_RUN`; the only implementation in the tree is the one under review |
| C2 wide review happened | **not met** | `independent_review: NOT_RUN`; no CR in this campaign has a human `approver`; zero ADRs were ratified before 2026-12-22 |
| C3 normative admission recorded | **not met** | `normative_admission: NOT_APPROVED`, and its `planned_method` field says an admission "would be recorded as a decisions entry in this file naming a human actor and an in-tree record path" |
| C4 terms approved | **not met** | `governance/terminology.md` §4: zero rows `Approved`; the `Under Review → Approved` edge needs a human approver that is `VACANT` |
| C5 evidence reaches a target | **not met** (alternative branch also unmet) | `python -m oaif binding-catalog` → `device_exercised_slices: 0`, `fully_qualified: 0`, `completion: BLOCKED`; the honest-declaration alternative is partially met only, because `governance/tool-qualification.md` now states the limit while the release record itself does not |
| C6 conformance machinery published | **not met at this baseline** | `conformance/` holds vectors and a manifest; no clause, ICS proforma or errata route is tracked yet — W2-C is authoring them in this wave, and an artifact is not a gate |
| C7 rights closed | **not met** | `rights_clearance: NOT_RECORDED`; `NOTICE` records no licence fact for 53 `requirements-verification.txt` rows and all 6 `requirements.txt` rows |
| C8 register dispositions complete | **not met** | 396 of 476 completion-register rows have an empty `disposition`; 475 of 476 read `qualification_status: NOT_RUN` (command in `governance/tool-qualification.md` §2) |
| R1 gate clean | **not met** | D6's blocking CR, plus 5 further CRs open with `approver: NOT_RECORDED` |
| R2 immutable publication | **not met** | `git tag` → 41 tags; `git tag \| grep -i "4\.0\.0"` returns nothing (exit 1). Release-shaped tags present are `v1.0.0` and `v3.0.0` |
| R3 provenance and signing | **not met** | `supply_chain_integrity: NOT_RUN`; `CONTRIBUTING.md` records `required_signatures` is `false` on both protected branches |
| R4 implementation report | **not applicable in form, not met in substance** | there is nothing to report on: C1 has no implementations, so the criterion cannot be evaluated; recorded as not met rather than waived, because "not applicable" would launder the gap |
| R5 authorization recorded | **not met** | `release_authorization: NOT_GRANTED`, `consumer_cutover: NOT_AUTHORIZED` |
| R6 limitations and migration published | **met in part** | limitations: `specification/assurance.md`, `governance/contract-only-scope.md`; migration: not authored in this lane (`docs/` belongs to another lane) |

Tally, reproducible from this table: 4 of 6 Draft criteria met, 0 of 8 Candidate criteria met, 1 of 6
Recommendation criteria met in part and 0 outright.

## 4. What the shortest path actually is

Not in order of ease, but in order of dependency:

1. **Close D1.** The owner decides the identity question (fork F-4). Nothing else about maturity is
   meaningful while `oaif/4.0.0` names two incompatible grammars.
2. **Fill the board.** C2, C3 and C4 all require a human in a role that is `VACANT`. No amount of
   authoring substitutes; this is the `AWAITING_OWNER_APPOINTMENT` wall the whole wave runs into.
3. **Get one independent implementation** (C1). Everything about "candidate" in the standards sense
   begins there; today the specification and its only checker are the same codebase reviewing itself,
   which is exactly what `governance/release-gates.json`'s `self_attested: true` records.
4. C8 is the cheapest real win: 396 empty dispositions are bookkeeping, not research — re-measured in
   the register this record ships with, 396 of 476 rows read `disposition: ""` and the other 80 split
   REFINE_EXISTING 31, DEFERRED_NEEDS_EVIDENCE 22, NEW_REQUIREMENT 21, MAPPED_TO_EXISTING 5,
   REJECTED_JUSTIFIED 1 — but filling them is no longer a byte problem. The 267-byte headroom this row
   cited against `oaif/register.py:1633` was measured against the cap that owner decision F-8 (`e3b7d5e`, 2026-12-22) decoupled the bound from `MAX_BYTES`, replacing the derived `MAX_BYTES * 3 // 4` = 786,432 replaced; measured 2026-12-23 at `446e1dd`: the register is 789,049 B, **210,951 B inside** `oaif/register.py:1637 PUBLICATION_LIMIT = 1_000_000`.
   What C8 needs is the owner's disposition policy and a `register-build`, in that order: `disposition`
   is a row field the generator copies, so a filled disposition is authored in the source record and
   regenerated, never edited into the published JSON.

## 5. Intended checks (`CHECK_NOT_IMPLEMENTED`, wave 3)

* that a document's stated maturity level is one this file's criteria can reproduce from the gate record
  (assert: no artifact says `Recommendation` while `release_authorization` is `NOT_GRANTED`);
* that `FROZEN_REVIEW_CANDIDATE` is never used where a maturity level is meant, and vice versa;
* that each criterion's clearing command still runs and its expected value is recorded per level.
