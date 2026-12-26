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
   the primary source` **stood on this rule until 2026-12-23**, when the Process Document (18 August 2025
   edition) was fetched and the dependency read at the publisher: sections 6.3.1 name the stages, 6.2.2.1
   defines wide review as deliberately unquantified, 6.3.2 requires "independent interoperable
   implementations of each feature", and the summary before 6.3 states that "the Team will decline a request
   to advance in maturity stage and return the specification to a Working Group for further work if it
   determines that the requirements for advancement have not been met". Capture and quotations:
   research/w3c-process-2026-12-23.md. What is borrowed is still the *dependency*, not the vocabulary, and
   borrowing a dependency shape is not membership, liaison or endorsement; no stage of theirs is adopted as
   a stage of OAIF's.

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
| D2 | Structure authority exists | every normative structure has a schema in schemas/ named by a `normative` row in `governance/normative-status.json` |
| D3 | Obligations are traceable | every obligation row is cited by at least one test method, and every `def test_` in `tests/test_*.py` is cited by name (the C-1 condition) |
| D4 | Bytes are frozen | a freeze manifest carries one `(path, size, sha256)` row per tracked file and `python -m oaif baseline-verify` is green against it |
| D5 | Limits are written down | a non-claims register states what the artifact does not provide, in the same document a reader would otherwise over-read |
| D6 | No blocking conflict open | no `conflict`-class CR is `SUSPENDED` or `OPEN` against a path the release surface contains |

### 2.2 Candidate → Release Candidate

| # | Criterion | Clears when |
| --- | --- | --- |
| C1 | **Two independent implementations of the portable conformance suite** | two implementations, from different organisations and not sharing the reference checker's code, each run the suite and each produce a machine-readable result set; disagreements are dispositioned, not averaged. The independence half is the publisher's own test — "are there implementations created by people other than the authors of the specification?" (W3C Process 6.3.2) — and the number two is OAIF's, because that section states "no exhaustive list of requirements is provided" |
| C2 | Wide review happened | at least three reviewing parties outside the authoring team filed findings against the release surface, each finding linked to a CR and a disposition. **Three is OAIF's arithmetic, not a borrowed quorum**: the Process says the requirements for wide review are "not precisely defined" and that "receiving many detailed reviews is not necessarily the same as wide review" (6.2.2.1), so this ladder may set a number but may not imply one exists elsewhere |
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
and **none** of the six Recommendation criteria outright; the owner decision of 2026-12-26 records R5's decision limb and publishes no release. A `4.0.0` Recommendation is not near, and describing this state as
"released" or "Recommendation" would overstate it.

| Criterion | Met? | Evidence |
| --- | --- | --- |
| D1 one identity, one meaning | **met in this wave's tree; not at any published revision** | Until 2026-12-23, `schemas/interface.schema.json` (const at line 1456 then, 1459 now) and `collection/dialect4/schema.json:7` both declared `const "oaif/4.0.0"` and no record was conformant to both grammars, each root closing itself with `additionalProperties: false` while requiring a member the other never declares (`identity` versus `id`); this cell said their `required` sets were "disjoint" until 2026-12-23, which the token present in both lists contradicts. The pair is now pinned by `test_identity_token_has_exactly_the_declared_claimants` and `test_the_two_identity_claimants_admit_no_common_record`; the suspension rows it cites in `governance/normative-status.json` are the pre-G-1 state the re-publication moves. This cell read "fork F-4 open" until 2026-12-23: fork F-4 was answered on 2026-12-22 and is **unimplemented**, so the criterion still fails for the same observable reason but not because a decision is outstanding (see `grammar/DECISION.md` section 8). **Re-measured 2026-12-23 after owner decision G-1 and its implementation: the criterion's second limb is now the operative one.** G-1 split the bare tokens, and on this tree the observable that made the cell read "not met" is gone: a walk over every tracked `.json` for a `const` matching `oaif/<semver>` returns exactly one file per token -- `oaif/4.0.0` in `collection/dialect4/schema.json`, `oaif/3.0.0` in `schemas/interface.schema.json` -- and `python -m unittest tests.test_artifact_classes` reports `Ran 17 tests … OK`, including the census that pins one claimant per bare token. So D1 is **met in this wave's tree, not yet met at a published revision**: the retokening is uncommitted, no freeze manifest at any tip describes it, and `governance/normative-status.json` still carries the suspension rows until the re-publication this record's own D4 cell names. Read "met (implementation in tree; the dated records move with the re-pin)" at the revision this wave lands on, and not before it |
| D2 structure authority exists | met (with a gap) | 15 `*.schema.json` + `schemas/profiles.json` carry `normative` rows; the gap is that dialect 4 has no field for `$defs/outcome`, `facets` or `profiles`, so one structure has two authorities |
| D3 obligations traceable | **met** | `python -m unittest tests.test_traceability` → "Ran 10 tests … OK"; census at this record's baseline: `949` methods across `70` `tests/test_*.py` modules, all cited by name. Re-measured 2026-12-23: `1,011` `def test_` across `75` modules, and the traceability gate that forces every one of them into an obligation row is green in the newest settled consolidated verdict (run 51241348220 at `7f3c9ff6eaf08198f46935c2b05c7613f5269b58`, `Ran 1008 tests`, `OK`); the three methods missing from that figure post-date its checkout. Measured again 2026-12-23 at the tip this wave publishes: `1,044` methods across `80` modules (the rule is the one `tests/test_spec_claims.py` applies, not a text count -- see the census paragraph in `governance/verification.md`), and both `python -m unittest tests.test_traceability` and `python -m unittest discover -s tests -p test_traceability.py` report `Ran 10 tests … OK`, the twenty-three methods the wave added being cited from obligation rows that already existed (`OAIF2-003`, `-005`, `-052`, `-073`, `-076`, `-081`, `-093`, `-094`) except the one new obligation, `OAIF2-106`. Read a third time the same day, at the tip this record lands on: `1,048` methods across the same `80` modules, the four extra being the identity-token census in `tests/test_artifact_classes.py`, all four cited into `OAIF2-076` by subject rather than by a fresh identifier, and `python -m unittest tests.test_traceability` reporting `Ran 10 tests … OK` at that number |
| D4 bytes frozen | **met at baseline, red after this lane's commit** | `python -m oaif baseline-verify` → `files_verified: 559`, exit 0 before this lane added files; the new un-pinned paths are expected per C-2b and are reported, not repaired. Re-measured 2026-12-23 at `446e1dd`: `git ls-files | wc -l` returns 630 and the manifest carries 629 rows — tracked minus itself, which `oaif/baseline.py:304` implements as `p for p in tracked_paths() if p != MANIFEST` — so the criterion holds structurally while its counts move with every lane. Measured 2026-12-23 at `31e88e3`, mid-wave: `git ls-files | wc -l` returned 643 while the manifest still carried 633 rows, so `python -m oaif baseline-verify` exited 2 naming nine paths the freeze did not carry -- the state a re-pin exists for, reported here rather than repaired quietly. The freeze re-pin that closes this wave restores the invariant, and `tests/test_freeze_integrity.py` is the gate that says so. This cell predicted "643 tracked paths and 642 manifest rows" on 2026-12-23; that figure was read before the last three paths of the wave were staged, and the measured numbers at the tip this record ships on are 645 tracked and 644 rows -- re-run `git ls-files | wc -l` and `python -c "import json;print(len(json.load(open('governance/baseline-4.0.0.json'))['files']))"` against the manifest commit to see them move again |
| D5 limits written down | **met** | `specification/assurance.md` non-claims register; `specification/architecture.md:241` refuses an invented decision log |
| D6 no blocking conflict open | **not met — and since 2026-12-23 the reason is a vacancy, not a question** | CR-2026-12-001 is `SUSPENDED` with `blocks_release: true` (`governance/change-control.md` §9). The conflict it suspends is decided (owner decision G-1) and implemented in this tree, yet §6's fourth clause says a CR whose `approver` is `NOT_RECORDED` cannot close a gate, and this campaign records no human approver anywhere — so the row stays open until a human accepts it, and the dated sibling under §9 states the split rather than quietly closing it. Two rows sit behind the same wall: CR-2026-12-007 (`blocks_release: true`, an owner choice between shipping a normative checker and stating the limit) and CR-2026-12-008 (repaired here, unclosable here). D6 therefore fails while D1 passes, and that is the intended reading: a decided conflict is still an unaccepted change record |
| C1 two independent implementations | **not met** | `governance/release-gates.json`: `independent_implementations: NOT_RUN`; the only implementation in the tree is the one under review |
| C2 wide review happened | **not met** | `independent_review: NOT_RUN`; no CR in this campaign has a human `approver`; zero ADRs were ratified before 2026-12-22 |
| C3 normative admission recorded | **met in the recorded-decision limb; the natural-person limb is satisfied by a role token, not a name** | `normative_admission: APPROVED` since 2026-12-24 with a `decisions.normative_admission` entry naming actor `PROJECT_OWNER`, date `2026-12-24` and the in-tree record `governance/adr/normative-admission-2026-12-24.md` -- the shape the `planned_method` field described. The record's text is agent-authored under the owner's delegation and names a role rather than a natural person, so this row is met as a recorded decision and C2 wide review stays unmet on its own measurement independently of it |
| C4 terms approved | **not met** | `governance/terminology.md` §4: zero rows `Approved`; the `Under Review → Approved` edge needs a human approver that is `VACANT` |
| C5 evidence reaches a target | **not met** (alternative branch also unmet) | `python -m oaif binding-catalog` → `device_exercised_slices: 0`, `fully_qualified: 0`, `completion: BLOCKED`; the honest-declaration alternative is partially met only, because `governance/tool-qualification.md` now states the limit while the release record itself does not |
| C6 conformance machinery published | **met in part; the "referenced from the specification" limb now has its pointer, and the earlier reading was false at this tip** | `git ls-files conformance \| wc -l` returns 42 paths, and the non-vector documents are `README.md`, `clause.md`, `errata.md`, `ics-proforma.md`, `manifest.json`, `profiles.md`, `statement-map.md`, so the clause and ICS route W2-C was authoring has landed — which "no clause, ICS proforma or errata route is tracked yet", the text this cell carried until 2026-12-23, could not say at the revision that tracks them. The errata route landed the same day as an authored register with **zero rows**: `conformance/errata.md` fixes the `OAIF-E-N` form, the seven-field row shape and allocation-by-CR, and refuses to invent an example row, because an invented erratum would be evidence for a dispute that never happened; the four documents that cite it expect `NONE_PUBLISHED` and read it. `specification/core.md` §5 now names the clause, the proforma, the profiles and the errata register, closing the limb this cell called open on 2026-12-23 — measured before that edit, `grep -rln "clause\.md\|ics-proforma" specification/ \| wc -l` returned 0. Still not met outright, and not by wording: `independent_review` is `NOT_RUN` and no ICS has been received, evaluated or -- `normative_admission` is `APPROVED` since 2026-12-24 by `governance/adr/normative-admission-2026-12-24.md`, which reaches none of those limbs -- accepted — the body that would receive one does not exist (`conformance/clause.md` §5). An artifact is not a gate, and a pointer is not an admission |
| C7 rights closed | **not met** | `rights_clearance: NOT_RECORDED`; `NOTICE` records no licence fact for 53 `requirements-verification.txt` rows and all 6 `requirements.txt` rows |
| C8 register dispositions complete | **not met** | 397 of 477 completion-register rows have an empty `disposition` at the tip this record lands on, 396 of 476 at `b3ee4be`; 475 of 476 read `qualification_status: NOT_RUN` (command in `governance/tool-qualification.md` §2) |
| R1 gate clean | **not met** | D6's blocking CR, plus 5 further CRs open with `approver: NOT_RECORDED` |
| R2 immutable publication | **not met** | `git tag` → 41 tags; `git tag \| grep -i "4\.0\.0"` returns nothing (exit 1). Release-shaped tags present are `v1.0.0` and `v3.0.0`. Re-measured 2026-12-23, and the 41 above stands as what the clone held on 2026-12-22 rather than being quietly restated: `git tag -l \| wc -l` now returns **48**, and `git ls-remote --tags origin \| grep -v '\^{}' \| wc -l` returns **43** published. The row's command was the wrong instrument for its own claim — `git tag` reads a clone, not a revision and not the estate, so it cannot attest immutable *publication*, which is the thing R2 names. The published census is 43: 41 under `archive/` (7 of them `archive/2026-12-23/*`, minted after the figure above) plus `v1.0.0` and `v3.0.0`; the remaining 5 local refs are local-only and unpublished (`archive/2026-12-19/oaif-role-views-my-resolved-merge`, `archive/superseded-2026-12-19/oaif-pr208-onnx-soname`, `oaif-3000-merged-46d523c`, `rescue/native-pre-provenance-fix`, `rescue/premerge-422ed0f`). Still not met, and on two counts now: no `v4.0.0` tag (`git ls-remote --tags origin \| grep -c 'refs/tags/v4\.0\.0'` → 0 against the same form for `v3.0.0` → 1), and a ref that exists only in one clone is not published. Moving a ref onto the estate, or minting any `4.0.0` tag, is an owner act and is not proposed by this cell. **Re-measured 2026-12-25 at `2f8ad627`**, and the figures above decay exactly as this cell warns counts do: `git ls-remote --tags origin \| grep -v '\^{}' \| wc -l` now returns **46** published against `git tag -l \| wc -l` = 48 local, so the local-only set this cell named as five is now two — `oaif-3000-merged-46d523c` and `rescue/premerge-422ed0f` — and three refs it recorded as unpublished have since been moved onto the estate by folds outside this file: `archive/2026-12-19/oaif-role-views-my-resolved-merge`, `archive/superseded-2026-12-19/oaif-pr208-onnx-soname` and `rescue/native-pre-provenance-fix`. The control runs the other way as well: the set of published refs absent from this clone is empty, so no published object was lost locally. None of that moves this row's verdict: no `4.0.0` tag is published — `git ls-remote --tags origin \| grep -c 'refs/tags/v4\.0\.0$'` still returns 0 against 1 for the same form at `v3.0.0` — release_authorization stays NOT_GRANTED in governance/release-gates.json, and this correction mints no tag and publishes no ref. What it does change is the size of the second limb: the unpublished-ref count this cell carried as five rests on two refs today |
| R3 provenance and signing | **not met** | `supply_chain_integrity: NOT_RUN`; `CONTRIBUTING.md` records `required_signatures` is `false` on both protected branches |
| R4 implementation report | **not applicable in form, not met in substance** | there is nothing to report on: C1 has no implementations, so the criterion cannot be evaluated; recorded as not met rather than waived, because "not applicable" would launder the gap |
| R5 authorization recorded | **met in the recorded-decision limb; the release limb is unmet and this cell publishes nothing** | `release_authorization: GRANTED` since the owner decision of 2026-12-26 at `governance/owner-decisions-2026-12-26.md`, a dated decision naming the candidate revision — the shape this criterion names. It is a decision, not an artifact: no `v4.0.0` tag exists at this writing, `consumer_cutover: NOT_AUTHORIZED`, and R2's publication limb stands unmet on its own measurement |
| R6 limitations and migration published | **met in part** | limitations: `specification/assurance.md`, `governance/contract-only-scope.md`; migration: not authored in this lane (docs/ belongs to another lane) |

Tally, reproducible from this table: 4 of 6 Draft criteria met, 0 of 8 Candidate criteria met, 2 of 6
Recommendation criteria met in part (R5 and R6) and 0 outright.

## 4. What the shortest path actually is

Not in order of ease, but in order of dependency:

1. **Close D1.** The owner decides the identity question (fork F-4). Nothing else about maturity is
   meaningful while `oaif/4.0.0` names two incompatible grammars. *Amended 2026-12-23:* the decision is
   made — owner decision G-1 — and the split is implemented in this wave's tree, so this step is no longer
   a question for the owner. What is left of it is mechanical and ownerless: commit the split, re-publish the
   freeze manifest, review census and completion register behind it, and let `tests/test_freeze_integrity`
   say so. The step that *does* need a human moved to D6's row: someone must accept CR-2026-12-001, and
   choose between the two remedies CR-2026-12-007 prices.
2. **Fill the board.** C2, C3 and C4 all require a human in a role that is `VACANT`. No amount of
   authoring substitutes; this is the `AWAITING_OWNER_APPOINTMENT` wall the whole wave runs into.
3. **Get one independent implementation** (C1). Everything about "candidate" in the standards sense
   begins there; today the specification and its only checker are the same codebase reviewing itself,
   which is exactly what `governance/release-gates.json`'s `self_attested: true` records.
4. C8 is the cheapest real win: 396 empty dispositions are bookkeeping, not research — re-measured in
   the register this record ships with, 397 of 477 rows read `disposition: ""` (396 of 476 at `b3ee4be`; the
   added row is `OAIF2-106`, which inherits no disposition because none has been authored for it) and the other 80 split
   REFINE_EXISTING 31, DEFERRED_NEEDS_EVIDENCE 22, NEW_REQUIREMENT 21, MAPPED_TO_EXISTING 5,
   REJECTED_JUSTIFIED 1 — but filling them is no longer a byte problem. The 267-byte headroom this row
   cited against `oaif/register.py:1633` was measured against the cap that owner decision F-8 (`e3b7d5e`, 2026-12-22) decoupled the bound from `MAX_BYTES`, replacing the derived `MAX_BYTES * 3 // 4` = 786,432 replaced; measured 2026-12-23 at `446e1dd`: the register is 789,049 B, **210,951 B inside** `oaif/register.py:1637 PUBLICATION_LIMIT = 1_000_000`.
   What C8 needs is the owner's disposition policy and a `register-build`, in that order: `disposition`
   is a row field the generator copies, so a filled disposition is authored in the source record and
   regenerated, never edited into the published JSON.

## 5. Intended checks (`CHECK_NOT_IMPLEMENTED`, wave 3)

* that a document's stated maturity level is one this file's criteria can reproduce from the gate record
  (assert: no artifact says `Recommendation` while `release_authorization` is `NOT_GRANTED`, nor while no
   release tag exists — the 2026-12-26 owner decision moved the first condition and not the second);
* that `FROZEN_REVIEW_CANDIDATE` is never used where a maturity level is meant, and vice versa;
* that each criterion's clearing command still runs and its expected value is recorded per level.
