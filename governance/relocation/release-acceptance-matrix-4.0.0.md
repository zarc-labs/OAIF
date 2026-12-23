# Release acceptance matrix — OAIF 4.0.0

Status: this register answers section 12 of the owner's reconstruction directive. It is a description of a
revision, and it is not an approval, a review, a sign-off, a qualification, a conformance result or a release
decision, and it records none of those. Every gate it names stays in the state `governance/release-gates.json`
puts it in.

**Provenance of the criterion text.** The fifteen criteria are reproduced verbatim from the owner's directive
section 12 ("Mandatory final acceptance matrix (WP-22)"), which the repository received as a prompt rather than
as a committed file. They are quoted here so a reader can audit this register against the instruction it answers
without holding the prompt. The wording is the owner's; nothing in this file makes a criterion stricter or looser.
The directive also states, verbatim, that "No blanket percentage may substitute for this table" — so no
percentage appears anywhere below — and that "A successful CI run is necessary where applicable but not
sufficient."

**Revisions referenced.** Baseline: `2f2a57f`, the revision the reconstruction started from. Verdict revision:
`03ff38262cffa96ef96c16754d59ea0b8f62a4d3`, the revision the cited green run executed and the tip `main`,
`pre-main` and `4.0.0` carried when this register was written. Every count below was measured at that revision
and is reproducible from the commands in the last section, and none is carried from an earlier document. One
figure moves by the act of reading this page: a file census at the revision carrying this register returns one
more tracked path than the verdict revision does, because this file is that addition. Where a row depends on such
a count it states both, which is the only form a self-referential register can honestly take.

**Status vocabulary.** `MET` means the criterion holds at the proposed revision with the evidence reachable from
this tree. `PARTIAL` means in-scope work exists and is verified but a stated limb does not hold. `BLOCKED` means
an owner act, not engineering, is the only thing that moves it. `NOT APPLICABLE WITH JUSTIFICATION` is unused:
no criterion in this set is inapplicable to a contract-and-reference-implementation repository.

## The matrix

| ID | Criterion (owner's wording, abbreviated) | Status | Decisive evidence at `03ff3826` | Remaining action |
|---|---|---|---|---|
| A01 | Artifact accounting, line-level review, dispositions | PARTIAL | `governance/baseline-4.0.0.json` carries one row per tracked file: 633 rows while the tree tracks 634, the gap being the manifest's own exclusion at `oaif/baseline.py:304`. 483 files were tracked at `2f2a57f`; 152 have been added and 1 removed since, the last of the additions being this register | Extend the line-level review census over the files added since `2f2a57f` |
| A02 | No valid engineering work silently lost | PARTIAL | `governance/relocation/relocation-register.csv`: 99 rows, dispositions EXTERNALIZE 73 / ARCHIVE 20 / PRESERVE 4 / CONSOLIDATE 2, none REMOVE | Record the review the register declares absent; resolve the missing archive named at `governance/verification.md:790` |
| A03 | Migrated contract identity, mapping, preserved evidence | PARTIAL | 45 tracked files under collection-4.0.0/dialect4; 30 carry the quoted identity string `"oaif/4.0.0"`, of which 25 are the contract documents and all 25 declare it as their `format`; source revision recorded at `CHANGELOG.md:96` | Publish per-contract field and semantic mapping rather than a declared structural projection |
| A04 | One authoritative normative grammar | PARTIAL (read **BLOCKED** when this register was published; that was a false premise, corrected below) | Owner fork F-4 was answered on 2026-12-22: row F-4 of `governance/owner-decisions-2026-12-22.md` directs a union grammar, demotes neither artifact, and names four capability classes that must have a declared carrier. `grammar/DECISION.md` carried the drafting-time status until it was corrected on 2026-12-23 at its new section 8. Both claimants to `oaif/4.0.0` remain tracked, and the duplicate-`format`-const detector listed as `CHECK_NOT_IMPLEMENTED` is unwritten | Write the union grammar with a carrier for each of the four named classes, then the detector that refuses a second claimant. Engineering remains; no owner act does |
| A05 | Contracts traceable; no duplicate authorities | PARTIAL | `governance/completion-register.json`: 476 rows, requirement_reference distributed 276 mission / 149 `specification/requirements.md` / 36 research / 15 `governance/release-gates.json`; the `test_traceability.py` suite keeps the OAIF2 identifier sequence contiguous | The duplicate authority this row described is A04's, and its cause was measured wrong above: two grammar claimants are live not because a decision is outstanding but because the decided union grammar is unwritten. Land A04's residual and this row's limb closes with it |
| A06 | No hardware-dependent production realization; examples non-normative | PARTIAL | 21 modules match `oaif/native*.py`; two `CDLL` call sites, `oaif/native_accelerator.py:44` and `oaif/native_column.py:39`; the phrase "non-normative" occurs once across twelve `specification/*.md` files; `governance/normative-status.json` classifies `examples/README.md` informative, and `specification/*.md` holds zero `Example` headings | Land the F-1 quarantine the row at `governance/owner-decisions-2026-12-22.md:27` shows is open. The example-marker action published with this row is retracted below: it named no defect |
| A07 | Central version authority; explicit contract revisions | PARTIAL | `VERSION` read by `tools/version_sync.py`, whose `--check` exits 0; release identity bound at `oaif/__init__.py:22`; grammar identity declared separately at `oaif/__init__.py:28`; the catalog token is gated, not free: `tests/test_version_authority.py:568` compares it to `"oaif.binding-catalog/" + GRAMMAR` and `schemas/binding-catalog.schema.json:16` pins it as a `const` | Nothing agent-completable remains as this row was written; the retraction is below. The open version-authority work is A10's re-derivation and the F-1 boundary, not this token |
| A08 | Claimed representations trace to authoritative declarations | PARTIAL | `bindings/catalog.json`: 120 entries, 120 carry a reference; `test_model_bindings.py` gates checked-in artifacts against exact regeneration | Nothing agent-completable remains for the 120; the limitation sentences stay where `bindings/README.md` puts them |
| A09 | Portable conformance evidence; uncovered semantics recorded | PARTIAL | `tck/kit.json`: 20 activities, 20 cases, a 7-rung ladder; `governance/completion-register.json` evidence_level: SEMANTICALLY_VALIDATED 73, REFERENCE_IMPLEMENTATION_EXECUTED 105, blank 298; qualification_status NOT_RUN 475 | Rungs 4 through 7 need independent implementations and hardware, which `governance/release-gates.json` records as NOT_RUN; the 298 blank evidence levels are a register gap, not a pass |
| A10 | Documentation coherence and currency | PARTIAL | `CHANGELOG.md` records the unreleased line as unreleased; `docs/release-notes.md` corrected at line 17 to cite `oaif/__init__.py:22`; `docs/known-limitations.md` carries the gaps | Re-derive at HEAD the historical figures `CHANGELOG.md:150-151` and `governance/maturity-model.md:78` pin to their own revisions |
| A11 | History, issue trace and previous evidence preserved unrelabeled | PARTIAL | 41 tags, of which `v1.0.0` and `v3.0.0` are the only release-shaped ones; exactly one GitHub Release, `v1.0.0`; no `v4.0.0` tag; dated citation chain in `governance/evidence-retention.md` | File a disposition row for `governance/baseline-3.0.0.json`, deleted at `f6dee63`; its blob is still reachable at 77,029 bytes |
| A12 | Standards relationships and limitations documented | PARTIAL | `governance/attributes/regulatory-register.md` (170 lines), `governance/attributes/sotif-mapping.md` (118), `specification/references.md` (80), `research/third-party-inventory-2026-12-20/README.md` (145) with its CycloneDX document | `rights_clearance` reads NOT_RECORDED in `governance/release-gates.json`; reading restricted text is an owner act |
| A13 | No unresolved separation work or acceptance gaps; WP criteria traceable | PARTIAL | The layer, inventory and function gates pass inside the cited verdict; 23 distinct `WP-nn` identifiers appear in markdown at this revision, and numbers 04, 07, 11, 12, 13, 17, 18 and 23 of the owner's 31 appear nowhere | Land the F-1 boundary check, then account for the eight absent WP identifiers or record why the owner's list does not apply |
| A14 | Acceptance evidence corresponds to the proposed revision | PARTIAL | `governance/baseline-4.0.0.json`: `verdict_at_source_revision` false, `verdict_revision_relation` STRICT_ANCESTOR_OF_FROZEN_REVISION, `self_attested` true | Nothing. See the structural note below: the manifest pins itself, so it can never cite a verdict at its own tip |
| A15 | Disposition and governance decisions recorded; no unsupported claims | PARTIAL | `governance/release-gates.json` states 15 gates, of which the non-green ones are listed below; `bindings/catalog.json` contains `DEVICE_EXERCISED` 0 times | Owner acts only: reviewer identity, normative admission, rights clearance, release authorization, and any `4.0.0` tag |

## Three rows of this register were wrong, corrected 2026-12-23

Published on 2026-12-23 with A04 as `BLOCKED` and with two remaining actions that named no defect. Each
is retracted here by name, with the measurement that retracted it, and the row text above carries the
correction rather than a silent rewrite.

* **A04 was not blocked.** The row read: "`grammar/DECISION.md:187` records `AWAITING_OWNER_DECISION` for
  section 2 across all three candidate branches, and owner decision F-4 is written into
  `governance/owner-decisions-2026-12-22.md` as the fork that decides which grammar is authoritative."
  The second clause contradicted the first and I did not read it. Row F-4 of that file states the owner's
  answer -- define a union grammar, demote neither artifact, and give the 5-state action lifecycle, the
  primitive vocabulary, the lexical regexes and the syntax classes each a declared carrier -- and the same
  file says so twice in prose (":60 F-4 is decided and not implemented, and one record still says
  otherwise", ":89 F-4 (decided, unimplemented)"). `grammar/DECISION.md` was the record still saying
  otherwise, and it now carries a dated section 8 instead of a stale status. A04 is therefore PARTIAL with
  engineering remaining, and A05's duplicate-authority limb is the unwritten union grammar, not an
  unmade decision. This is the failure mode the directive names: treating a lagging record as the state of
  the world.
* **A07's remaining action was false.** It asked that the `oaif.binding-catalog/4.0.0` token written at
  `bindings/catalog.json:2` be "derived from its own authority instead of authored as a literal". The
  literal is already bound twice over: `tests/test_version_authority.py:568` asserts
  `catalog["format"] == "oaif.binding-catalog/" + GRAMMAR`, and `schemas/binding-catalog.schema.json:16`
  pins the same string as a `const` that the artifact validates against. A third mechanism would guard a
  drift no reader can introduce silently. Converting the checked-in catalog into a generated artifact is a
  design change to a shipped file, not a residual of this criterion, and it is not what this row asked for.
* **A06's example-marker action was false.** It asked that one example-normativity marker be adopted and
  applied, after measuring that the phrase "non-normative" occurs once across twelve
  `specification/*.md` files. Measured again on 2026-12-23: `specification/*.md` contains zero headings
  matching `^#.*[Ee]xample` (`grep -rn "^#.*[Ee]xample" specification/*.md | wc -l` returns 0), so there is
  no example section in the normative prose to mark, and `governance/normative-status.json` already carries
  `examples/README.md` as `informative` with its basis naming the label at `collection-4.0.0/README.md:14`.
  The single occurrence in `docs/examples-guide.md:4` is the caution that explains the split, which is the
  thing the action claimed was missing. A06's real residue is the F-1 quarantine, and it stays open.

## Why A14 cannot be closed by sequencing

An earlier draft of this register claimed the `--revision` flag on `oaif baseline-build` would let a wave push
content, wait for a green verdict at that tip, then pin a manifest citing that run and revision and read
`verdict_at_source_revision: true`. That claim is retracted. `oaif/baseline.py:297` refuses to pin a tree with
uncommitted bytes, and `oaif/baseline.py:304` excludes the manifest from its own inventory, so the commit that
adds the manifest is always one commit past the revision the cited verdict ran on. The measurement `governance/relocation/release-readiness-scaffold.md`
recorded as C-02 -- that a freeze record cannot cite itself -- is confirmed independently and stands; the field
that records it is `verdict_revision_relation`, and its value `STRICT_ANCESTOR_OF_FROZEN_REVISION` is the accurate
statement, not a deficiency to schedule away.

## Gate states this register does not move

Every one of these is copied from `governance/release-gates.json` at the proposed revision, together with that
file's own provenance that `self_attested` is true and `external_pinned_record` is false:
`owner_design_direction` RECORDED, `design_baseline_freeze` OWNER_DIRECTED_CANDIDATE_FREEZE,
`binding_reference_slice_campaign` LOCAL_PASS, `global_binding_completion` BLOCKED,
`normative_admission` NOT_APPROVED, `rights_clearance` NOT_RECORDED, `independent_review` NOT_RUN,
`independent_implementations` NOT_RUN, `external_binding_qualification` NOT_RUN,
`hardware_and_runtime_qualification` NOT_RUN, `production_qualification` NOT_RUN,
`security_and_trust_qualification` NOT_RUN, `supply_chain_integrity` NOT_RUN,
`consumer_cutover` NOT_AUTHORIZED, `release_authorization` NOT_GRANTED.

## What this register does not establish

- It is not a review. No reviewer, review date or approval is recorded here or anywhere else in this repository,
  and the 99 relocation rows and the 560 rows of `governance/normative-status.json` stay exactly as recorded.
- It does not qualify anything. `governance/completion-register.json` has 476 rows; 475 read
  `qualification_status` NOT_RUN and one reads BLOCKED_EXTERNAL; none reads QUALIFIED.
- It does not certify conformance to any standard. A mapping to a standard's surface is a mapping;
  `specification/architecture.md` lists ISO certification among the explicit non-goals.
- It does not establish that anything shipped. There is no `v4.0.0` tag and no `4.0.0` GitHub Release; the
  identity lives in `oaif/__init__.py:22` and in committed records, and `governance/design-freeze.md` calls the
  state FROZEN_REVIEW_CANDIDATE.
- It does not establish durability of the evidence it cites. `governance/evidence-retention.md` records a
  90-day artifact window with no off-host mirror.
- It does not assert liaison, endorsement, patents, participation, affiliation or certification, and no row above
  should be read as doing so.
- It does not supersede `governance/relocation/release-readiness-scaffold.md`. That scaffold measured C-01 and C-02
  and marked C-03 through C-14 NOT_OBTAINED at `b2e702d`, against a fourteen-criterion numbering of the directive
  that this register's fifteen-row section 12 supersedes in wording but not in measurement. Its C-02 conclusion is
  confirmed above and its measurements stay as written; this register is the dated successor for the slots it left
  empty, not a rewrite, and `release-readiness-scaffold.md` carries the pointer.

## Reproducing the figures on this page

Run these at `03ff38262cffa96ef96c16754d59ea0b8f62a4d3`. Each prints a number this table states.

```bash
git ls-tree -r --name-only 2f2a57f | wc -l                         # 483 tracked at the baseline
git ls-files | wc -l                                               # 633 at 03ff3826, 634 at this register
git diff --name-only --diff-filter=A 2f2a57f 03ff3826 | wc -l      # 151 added by the verdict revision
git diff --name-only --diff-filter=D 2f2a57f 03ff3826 | wc -l      # 1 removed
git show 03ff3826:governance/baseline-4.0.0.json | python -c "import json,sys;print(len(json.load(sys.stdin)['files']))"  # 632 pinned rows then
python -c "import json;print(len(json.load(open('governance/completion-register.json',encoding='utf-8'))['rows']))"        # 476
python -c "import csv;r=list(csv.DictReader(open('governance/relocation/relocation-register.csv',encoding='utf-8')));print(len(r),{k:[x['disposition'] for x in r].count(k) for k in set(x['disposition'] for x in r)})"   # 99 rows
python -c "import json;t=json.load(open('tck/kit.json',encoding='utf-8'));print(len(t['activities']),len(t['cases']),len(t['ladder']))"                 # 20 20 7
python -c "import json;print(len(json.load(open('bindings/catalog.json',encoding='utf-8'))['entries']))"        # 120
git ls-files 'collection-4.0.0/dialect4/*' | wc -l                 # 45 migrated files
git ls-files 'collection-4.0.0/dialect4/contracts/*' | wc -l       # 25 of them are contract documents
git grep -l '"oaif/4.0.0"' 03ff3826 -- collection-4.0.0/dialect4 | wc -l   # 30 files carry the quoted identity
ls oaif/native*.py | wc -l                                         # 21 campaign modules
grep -rn CDLL oaif --include='*.py' | wc -l                        # 2 real call sites
git tag | grep -cE '^v'                                            # 2 release-shaped tags of 41
git cat-file -s $(git rev-parse f6dee63^:governance/baseline-3.0.0.json) # 77029
python -m tools.version_sync --check; echo "rc=$?"                 # rc=0
python -c "import re,pathlib;print(sum(len(re.findall(r'^\s*def\s+(test_[A-Za-z0-9_]+)\s*\(',p.read_text(encoding='utf-8'),re.M)) for p in sorted(pathlib.Path('tests').glob('test_*.py'))))"   # 1017 test methods
gh run view 51259521928 -R zarc-labs/OAIF --log | grep -E "Ran [0-9]+ tests in | OK$" | tail -2
```

One caution that cost a correction: the last-but-one line is the census `tests/test_spec_claims.py` publishes. A
plainer `grep` for the text `def test_` returns 1,023 at this revision, and the six extras are prose that quotes
the pattern rather than methods discovery collects -- `tests/test_capability_matrix.py:20` and `:56`,
`tests/test_evidence_classes.py:34`, `tests/test_spec_claims.py:235`, and `tests/test_traceability.py:25` and
`:198`. The gate's anchored form, which requires `def`, a `test_` name and an open parenthesis in one line, is the
figure this register states.

## Related

- [`verification.md`](../verification.md) — the per-run ledger this register's verdict citations resolve against.
- [`evidence-retention.md`](../evidence-retention.md) — how long the cited verdict stays retrievable, and the dated citation chain.
- [`release-gates.json`](../release-gates.json) — the gate states section 12 may not move.
- [`release-readiness-scaffold.md`](release-readiness-scaffold.md) — the earlier measurement this register is dated against.
- [`../../docs/release-notes.md`](../../docs/release-notes.md) — what a note about this revision may and may not say.
