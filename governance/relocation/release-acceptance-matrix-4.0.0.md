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

**Re-measured 2026-12-23 at the reconstruction tip.** The revision this paragraph names is the one this page is
committed on, and the tip moved: `ff74a03` tracks 653 paths, where `03ff3826` tracked 633 and `1b7d024` tracked
645. Nothing above is rewritten as though it had been measured there — a dated row belongs to its date — but every
count in the rows and in the reproduction section carries a dated sibling for this tip, and the two statements that
are false of this tree rather than merely old are corrected in place and named in the section that follows the
corrections block. No verdict is claimed at `ff74a03`: the consolidated run that would carry one is the push this
wave makes, so the verdict citations above stay attached to the revision that actually ran, and
`governance/baseline-4.0.0.json` will keep reading `verdict_at_source_revision: false` — A14's structural note is
unchanged by any of this.

**Status vocabulary.** `MET` means the criterion holds at the proposed revision with the evidence reachable from
this tree. `PARTIAL` means in-scope work exists and is verified but a stated limb does not hold. `BLOCKED` means
an owner act, not engineering, is the only thing that moves it. `NOT APPLICABLE WITH JUSTIFICATION` is unused:
no criterion in this set is inapplicable to a contract-and-reference-implementation repository.

## The matrix

| ID | Criterion (owner's wording, abbreviated) | Status | Decisive evidence at `03ff3826` | Remaining action |
|---|---|---|---|---|
| A01 | Artifact accounting, line-level inspection, dispositions | PARTIAL | The line-level census this row asked for is now published for the current tip: `governance/relocation/review-census-<sha7>.csv`, one row per tracked path except the three derived records it cannot pin, over `(path, git_blob_sha1, bytes, lines, format, method, trailing_whitespace_lines, marker_candidates)`, gated by eleven methods in `@identity tests/test_review_census.py` that read HEAD's blobs rather than the checkout, so a record not regenerated fails even when the working copy is fresh. Measured 2026-12-23 while authoring: 644 tracked paths against 633 manifest rows, the re-pin being this wave's last commit, and the census then covering every path but itself and the freeze manifest. Both figures moved at the re-publication, which is recorded rather than smoothed over: at `1b7d024` the tree tracks 645 paths, the manifest holds 644 rows and the census holds 642, because the live census family and `governance/normative-status.json` joined the exemption list -- the record is named for the revision it measures, so publishing a new one renames a tracked path and forces the register to be rewritten in the same commit, and the register's blob is the blob the census would have pinned. `tools/review_census.py`'s Exclusions section carries the reason and the cost; `test_census_covers_every_tracked_path` pins the exemption set against a typed expectation so it cannot quietly widen. Measured at ff74a03, where this row is being re-read: the live census still names 484b15b and holds 645 rows for a tree that tracks 653 paths, 380 of those rows carry a blob id the tree no longer holds, and 123 of them name a path under collection-4.0.0/ that owner decision G-2 renamed -- so the record is stale in exactly the shape its own gate refuses, and the re-publication this wave makes is what closes it. The regenerated record will hold 650 rows against 653 tracked paths: 484b15b..HEAD changes 427 paths, and the rename that publishes the new record removes one tracked path and adds one, so the count is stable across it | The human half: a disposition and a reviewer behind each marker candidate, which no agent may record |
| A02 | No valid engineering work silently lost | PARTIAL | `governance/relocation/relocation-register.csv`: 99 rows, dispositions EXTERNALIZE 73 / ARCHIVE 20 / PRESERVE 4 / CONSOLIDATE 2, none REMOVE, `review_status: NOT_RECORDED` on all 99. The archive this row pointed at does not exist and never did; see the correction bullet below and `governance/verification.md`'s dated correction. Measured again at ff74a03: 201 rows -- EXTERNALIZE 73, MIGRATE 102, ARCHIVE 20, PRESERVE 4, CONSOLIDATE 2, none REMOVE, review_status NOT_RECORDED on all 201. The 102 MIGRATE rows are owner decision G-2's full ledger of the collection rename, and the 22 native rows of that population carry G-3's own wording; the row count moved by record-keeping, not by any disposition an agent gained authority to make. Loss accounting for the same tip, measured rather than asserted: git diff --name-status -M 2f2a57f HEAD reports 181 A, 252 M, 44 R and 11 D, and each of the 11 deletions is traced -- 10 carry a register row whose proposed_destination is a tracked path under collection/ (git rename detection scored them below threshold because owner decision G-2 rewrote their embedded pointers, which is why they surface as D and not R), and the 11th, `governance/baseline-3.0.0.json`, is dispositioned SUPERSEDED rather than relocated, with its blob and byte count in the A11 row below | Record the review the register declares absent — an owner act, since `independent_review` is `NOT_RUN` and the approver role `VACANT`; the archive limb is closed as unrecoverable, not as resolved |
| A03 | Migrated contract identity, mapping, preserved evidence | PARTIAL | 45 tracked files under collection/dialect4; 30 carry the quoted identity string `"oaif/4.0.0"`, of which 25 are the contract documents and all 25 declare it as their `format`; source revision recorded at `CHANGELOG.md:96`. **The per-contract mapping this row asked for has landed:** `governance/relocation/dialect4-contract-crosswalk.md` and its `.json` sibling carry one row per contract with its blob, field counts and semantic pairings, governance/relocation/dialect4-contract-crosswalk.json's `measured_at_revision` names the revision it was read from, and 12 gates in `@identity tests/test_contract_crosswalk.py` re-derive each contract's projection from the tracked bytes, check it against the predecessor blob at the recorded revision, and refuse a perturbed field mapping | The residual is A04's: the crosswalk documents two grammars, it does not merge them, and 25 contract rows re-tokening depends on Q3 of the F-4 request |
| A04 | One authoritative normative grammar | PARTIAL (read **BLOCKED** when this register was published; that was a false premise, corrected in the A04 bullet of the correction block below. Re-read the same day: the residue is part engineering, part owner decision) | Owner fork F-4 was answered on 2026-12-22: row F-4 of `governance/owner-decisions-2026-12-22.md` directs a union grammar, demotes neither artifact, and names four capability classes that must have a declared carrier. `grammar/DECISION.md` carried the drafting-time status until it was corrected on 2026-12-23 at its new section 8. **The detector this row listed as unwritten is written:** four gates in `tests/test_artifact_classes.py` census every JSON document in the tree for an identity `const`, tie the pair to the two `SUSPENDED` register rows, prove no record conforms to both grammars, and carry their own anti-vacuity control; the census was shown to fail by planting an untracked third claimant at the repository root, which two gates named by path before the file was removed. Both claimants to `oaif/4.0.0` remain tracked and unresolved | Write the union grammar — but four questions in F-4's text do not determine it (carrier kind, union shape, token ownership, file placement), and they are filed as `governance/relocation/owner-decision-request-F-4-implementation.md`. The detector was agent-completable and is done; choosing among those four is not |
| A05 | Contracts traceable; no duplicate authorities | PARTIAL | `governance/completion-register.json`: 477 rows at this tip (476 at `b3ee4be`), requirement_reference distributed 276 mission / 149 `specification/requirements.md` / 36 research / 15 `governance/release-gates.json`; the `test_traceability.py` suite keeps the OAIF2 identifier sequence contiguous. Measured again 2026-12-23: `python -m unittest tests.test_traceability` reports `Ran 10 tests … OK` with the three new identity-census gates cited from the existing OAIF2-076 row, so no new obligation identifier was needed | The duplicate authority this row described is A04's, and its cause was measured wrong above: two grammar claimants are live not because a decision is outstanding but because the decided union grammar is unwritten. Land A04's residual and this row's limb closes with it |
| A06 | No hardware-dependent production realization; examples non-normative | PARTIAL | 22 files match tools/native* since owner decision G-3 on 2026-12-23 -- the 21 modules that moved plus tools/native_headers.py, which already lived there; tools/ as a whole tracks 24, and oaif/ tracks 32 modules and 0 native ones. The row's earlier wording said "21 modules match tools/native*", which counted the lane and not the glob and is corrected rather than dated; two `CDLL` call sites, tools/native_accelerator.py:44 and tools/native_column.py:39 — re-measured at this tip, both line numbers unchanged by the move; the phrase "non-normative" occurs once across twelve `specification/*.md` files; `governance/normative-status.json` classifies `examples/README.md` informative, and `specification/*.md` holds zero `Example` headings | The F-1 quarantine that the row at `governance/owner-decisions-2026-12-22.md:27` shows is open landed on 2026-12-23 at commit 017cc5b under owner decision G-3; what this row still owes is the out-of-tree runner for the quarantined lane and the dependency review the contract-only scope row names, not the move. The example-marker action published with this row is retracted below: it named no defect |
| A07 | Central version authority; explicit contract revisions | PARTIAL | `VERSION` read by `tools/version_sync.py`, whose `--check` exits 0; release identity bound at `oaif/__init__.py:25`; grammar identity declared separately at `oaif/__init__.py:33`; the catalog token is gated, not free: `tests/test_version_authority.py:623` compares it to `"oaif.binding-catalog/" + GRAMMAR` and `schemas/binding-catalog.schema.json:16` pins it as a `const` | Nothing agent-completable remains as this row was written; the retraction is below. The open version-authority work is A10's re-derivation and the F-1 boundary, not this token |
| A08 | Claimed representations trace to authoritative declarations | PARTIAL | `bindings/catalog.json`: 120 entries, 120 carry a reference; `test_model_bindings.py` gates checked-in artifacts against exact regeneration | Nothing agent-completable remains for the 120; the limitation sentences stay where `bindings/README.md` puts them |
| A09 | Portable conformance evidence; uncovered semantics recorded | PARTIAL | `tck/kit.json`: 20 activities, 20 cases, a 7-rung ladder; `governance/completion-register.json` evidence_level: SEMANTICALLY_VALIDATED 73, REFERENCE_IMPLEMENTATION_EXECUTED 105, blank 298; qualification_status NOT_RUN 475. Measured at ff74a03, where the register holds 477 rows: 73 / 106 / 298 and qualification_status NOT_RUN 476 with the one BLOCKED_EXTERNAL. The regeneration this wave owed the record has now run, and it reproduces those four figures with the whole `counts` block byte-identical across every build; what it changed took two builds to see. The first build, run against the merged tree, reported 0 rows naming `oaif/native.py` and 107 naming `tools/native.py` -- a net loss of 181 derived `implementation_location` pointers (290 gone, 109 repointed), because `module_paths()` enumerated only the package and the three import patterns matched only the `oaif` dotted prefix, so the graph stopped at the boundary owner decision G-3 had moved. Commits 91e36ce and 0d8b7a5 widen both -- the second inside the file's existing line budget, so the line citations this corpus carries into `oaif/register.py` keep resolving to the statements they name; the published register now carries 1,966 location tokens where the register committed at `ff74a03` carried 1,575 and the graph-blind build carried 1,394. Token by token against `ff74a03`: `oaif/native.py` 135 to 0 and `oaif/native_pins.py` 87 to 0, against 613 tokens spread over all 21 moved modules -- `tools/native.py` 0 to 131, `tools/native_pins.py` 0 to 26 and the nineteen remaining lane leaves 0 to 24 each -- while the four package modules reached *through* the lane return to exactly their pre-move counts (`oaif/__init__.py` 98, `oaif/profile_registry.py` 85, `oaif/value.py` 100, `oaif/wire.py` 123). The register names more locations after the move than before it because the pre-move graph credited two native paths where this one credits twenty-one; no count moved, so the fix changes what a row names, not what it claims. Six `evidence` lists changed -- 5 tokens removed, 8 added: three pre-move paths replaced by their tracked twins in the two native capability rows, two methods renamed in an earlier fold (`test_ns_the_pending_owner_annotation_survives`, `test_identity_claimants_are_the_rows_the_register_suspends`), and three methods the tests gained after the register was last built (two in `tests/test_version_authority.py`, the hardware-import guard in `tests/test_release_gates.py`). No row was added or removed, so `tests/test_traceability.py:202` no longer has a cited token with no definition, and 0 occurrences of a pre-move native path survive in the artifact. The file is 809,658 B against `oaif/register.py:1641 PUBLICATION_LIMIT = 1_000_000` -- the bound the owner set independently on 2026-12-22, not a multiple of `oaif/contract.py:38 MAX_BYTES` -- so 190,342 B of headroom; the dashboard and the qualification plan this same build writes came back byte-identical. Reproduce: `python -c "import os,json,collections;r=json.load(open('governance/completion-register.json',encoding='utf-8'));c=collections.Counter(x for row in r['rows'] for x in row['implementation_location']);print(len(r['rows']),sum(c.values()),os.path.getsize('governance/completion-register.json'),c['tools/native.py'])"` -> `477 1966 809658 131` at the revision this push publishes, with `git grep -c -F oaif/native.py governance/completion-register.json` -> no match as the native-path control. The row counts here are the shape of the gap, not a claim that re-deriving it changes what has been qualified | Rungs 4 through 7 need independent implementations and hardware, which `governance/release-gates.json` records as NOT_RUN; the 298 blank evidence levels are a register gap, not a pass |
| A10 | Documentation coherence and currency | PARTIAL | `CHANGELOG.md` records the unreleased line as unreleased and now re-derives its own revision-bound figures as dated siblings rather than following the tip silently: 1,752 commits on the line and 169 since `ecc57329` at `31e88e3` (`git rev-list --count HEAD`, `git log --oneline ecc57329..HEAD \| wc -l`), 1,747 and 164 at `b3ee4be`, 1,632 and 49 at the `b2e702d7` the section originally read; its references section states 41 tags, 5 non-archive (`git tag -l \| grep -vc '^archive/'`), 30 `refs/rescue` (`git for-each-ref refs/rescue \| wc -l`) and corrects the "four further references / three named" wording in place; `docs/release-notes.md` corrected at line 17 to cite `oaif/__init__.py:26`; `docs/known-limitations.md` §9 states the identity fork as measured (two `const` declarations at `/properties/format`, roots closed with `additionalProperties: false`, no record conformant to both) rather than as "disjoint required sets"; `governance/maturity-model.md` D3 and D4 carry dated re-measures at this tip instead of the baseline figures restated as current | The citation residue D1's own consequence paragraph names is unadjudicated: a census of path-shaped citations in tracked markdown returns 65 strings with no file behind them, and they are a mixture of relative references, prose examples such as `vectors/OAIF-CAN-0nn.json` and genuine gaps. Deciding which of the 65 are examples rather than pointers is authoring, not measurement, so it is stated here rather than quietly resolved. Re-measured at ff74a03, on the publisher's own rule -- every inline-code span in the 149 tracked markdown files that matches the path-ish shape, contains a slash and a dot, and names nothing on disk -- the residue is **112**, and that is a second census, not a growth of the first: the 65 came from the narrower shape D1's paragraph scanned. Neither figure is adjudicated, and the row does not claim one is |
| A11 | History, issue trace and previous evidence preserved unrelabeled | PARTIAL | 41 tags, of which `v1.0.0` and `v3.0.0` are the only release-shaped ones; exactly one GitHub Release, `v1.0.0`; no `v4.0.0` tag; dated citation chain in `governance/evidence-retention.md`. **The disposition this row asked for is filed:** `governance/evidence-retention.md` §"Prior release freeze manifests, and where their bytes are" records `governance/baseline-2.0.0.json` (blob `39550d49ac6d0b301f5c6668523440fb1fbcd7c6`, 34,127 bytes, last carried at `df640e0^`, present in the trees of 17 of the 41 tags) and `governance/baseline-3.0.0.json` (blob `86244a16e4e8a75b05ff13da706c0e4a9f9f38e5`, 77,029 bytes, last carried at `f6dee63^`, present in 4 tag trees including `v3.0.0`), both as SUPERSEDED rather than removed or restored, with the nine commands that reproduce every figure in that table | No agent-completable limb remains. The unfinished limb is the release itself, which is owner-held: `governance/release-gates.json` reads `release_authorization: NOT_GRANTED`, and this row's evidence deliberately does not relabel either deleted manifest as an asset of the 4.0.0 candidate |
| A12 | Standards relationships and limitations documented | PARTIAL | `governance/attributes/regulatory-register.md` (170 lines), `governance/attributes/sotif-mapping.md` (118), `specification/references.md` (80), research/third-party-inventory-2026-12-20/README.md (145) with its CycloneDX document | `rights_clearance` reads NOT_RECORDED in `governance/release-gates.json`; reading restricted text is an owner act |
| A13 | No unresolved separation work or acceptance gaps; WP criteria traceable | PARTIAL | The layer, inventory and function gates pass inside the cited verdict. **The accounting this row asked for is filed:** `governance/relocation/wp-accounting-4.0.0.md` accounts all 31 of the owner's identifiers with the in-tree carrier, the state, the named residual and a non-claim per row. Measured at `b3ee4be` the tree carried 23 distinct ids (`git grep -o -E "WP-[0-9]{2}" b3ee4be -- '*.md' \| sed 's/.*://' \| sort -u \| wc -l` → 23) and numbers 04, 07, 11, 12, 13, 17, 18 and 23 appeared nowhere; at the tip this wave publishes the same scan over the working tree returns **31**, which is the accounting document closing the name gap rather than eight packages gaining work | Land the F-1 boundary check, which is open on an owner precondition rather than on engineering (`oaif/__main__.py:13` and `oaif/vocabulary.py:46` import the campaign facade at module scope, and the readers cannot be widened before that coupling is decided -- see `governance/owner-decisions-2026-12-22.md` §4) -- **that clause is false of this tree and is corrected here rather than dated**: owner decision G-3 decided the coupling the same day, commit 017cc5b cut both module-scope edges (the only package-side read of the lane is now the function-local import at `oaif/__main__.py:27` (it read 26 until the typed-boundaries annotation of 2026-12-24 added one line to that header), and `oaif/vocabulary.py:54` builds its native block from `NATIVE_PROFILES` through `oaif/catalog.py`), and the readers were widened in the same wave, recursively, with the two guards in `tests/test_layer_contract.py` that prove the widening is not inert. What the boundary check still owes is not an owner precondition inside this repository but the two external acts `governance/contract-only-scope.md` keeps naming: an out-of-tree runner somebody appoints and a dependency review for the quarantined lane, which is why that file still reads "not yet satisfied"; the union grammar of F-4, which needs four owner answers filed in `governance/relocation/owner-decision-request-F-4-implementation.md`; and the owner dispositions behind the 31 WP rows, none of which an agent may record |
| A14 | Acceptance evidence corresponds to the proposed revision | PARTIAL | `governance/baseline-4.0.0.json`: `verdict_at_source_revision` false, `verdict_revision_relation` STRICT_ANCESTOR_OF_FROZEN_REVISION. The third field this row cited, `self_attested` true, is **not a field of that manifest** -- measured at ff74a03 the manifest's keys are `counts, files, format, last_settled_verdict_revision, last_settled_verdict_run, last_settled_verdict_tests, source_revision, status, verdict_at_source_revision, verdict_revision_relation`, and `self_attested: true` with `external_pinned_record: false` sits in `governance/release-gates.json` under `gate_state_provenance`; the row conflated the two records, and both readings say the same thing about the claim | Nothing. See the structural note below: the manifest pins itself, so it can never cite a verdict at its own tip |
| A15 | Disposition and governance decisions recorded; no unsupported claims | PARTIAL | `governance/release-gates.json` states 15 gates, of which the non-green ones are listed below; `bindings/catalog.json` contains `DEVICE_EXERCISED` 0 times | Owner acts only, as recorded 2026-12-23: reviewer identity, normative admission, rights clearance, release authorization, and any `4.0.0` tag. Of those five, normative admission is no longer outstanding: the owner's answer of 2026-12-24 is recorded at `governance/adr/normative-admission-2026-12-24.md` and carried in `governance/release-gates.json`. That discharges the admission limb and no other -- no reviewer identity, rights clearance, release authorization or tag exists, and an admitted specification set is not a reviewed one |

## Four rows of this register were wrong, corrected 2026-12-23

Published on 2026-12-23 with A04 as `BLOCKED` and with three remaining actions that named no defect. Each
is retracted here by name, with the measurement that retracted it, and the row text above carries the
correction rather than a silent rewrite.

* **A02's archive limb was a false premise, and its pointer was wrong too.** The row asked to "resolve the
  missing archive named at governance/verification.md:790"; the number is left unquoted by this correction because it names a claim about a past tree rather than pointing into this one -- the row itself goes on to say that, and the rows the folds above it have inserted since move it again; the claim actually stands at `:795` of that
  file as published at `31e88e3` (`git show 31e88e3:governance/verification.md | grep -n
  rescue-F-uncommitted` → `795:`), and the claim itself is untrue. No such file exists in the tree, no such
  file has ever been added in any revision, and no such blob exists in the object store: `git log --all
  --diff-filter=A --name-only -- '*.patch'` returns nothing where the same form against `'*review-register*'`
  returns one added path, and `git ls-files '*.patch' | wc -l` returns 0. Recovery material in this
  repository is refs, not files -- 41 tags (36 under `archive/`, 2 under `rescue/`), 30 `refs/rescue` and
  one `refs/archive/freeze-wave2-old-head` -- so the 21 modules the campaign owns (`ls oaif/native*.py | wc -l`
  returns 21, all present in this tree) were never at risk of the loss this limb implied, and the uncommitted
  state it claims was snapshotted is simply unretrievable. `governance/verification.md` carries the same
  retraction with its commands; the limb is closed as *unrecoverable and never existed*, which is not the
  same disposition as "resolved".
  Dated 2026-12-23, at the reconstruction tip: that parenthetical is false of this tree -- the same `ls`
  returns 0 there, because owner decision G-3 moved the 21 modules to tools/ at commit 017cc5b, where
  `git ls-files 'tools/native*' | wc -l` returns 22 (the 21 plus the header-fetch helper that already lived
  there). Nothing in the bullet's conclusion turns on which directory holds them: no module was lost on
  either side of the move, and the recovery material above was already refs rather than files.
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
  literal is already bound twice over: `tests/test_version_authority.py:623` asserts
  `catalog["format"] == "oaif.binding-catalog/" + GRAMMAR`, and `schemas/binding-catalog.schema.json:16`
  pins the same string as a `const` that the artifact validates against. A third mechanism would guard a
  drift no reader can introduce silently. Converting the checked-in catalog into a generated artifact is a
  design change to a shipped file, not a residual of this criterion, and it is not what this row asked for.
* **A06's example-marker action was false.** It asked that one example-normativity marker be adopted and
  applied, after measuring that the phrase "non-normative" occurs once across twelve
  `specification/*.md` files. Measured again on 2026-12-23: `specification/*.md` contains zero headings
  matching `^#.*[Ee]xample` (`grep -rn "^#.*[Ee]xample" specification/*.md | wc -l` returns 0), so there is
  no example section in the normative prose to mark, and `governance/normative-status.json` already carries
  `examples/README.md` as `informative` with its basis naming the label at `collection/README.md:14`.
  The single occurrence in `docs/examples-guide.md:4` is the caution that explains the split, which is the
  thing the action claimed was missing. A06's real residue is the F-1 quarantine, and it stays open.
  Dated 2026-12-23, later the same day: that residue was the F-1 quarantine, and owner decision G-3 closed
  that half at commit 017cc5b; what the row now owes is the dependency review and the out-of-tree runner, so
  the present tense above is the state of the revision it was written against.

## The tag figures on this page were a local census, corrected 2026-12-23

Rows A10 and A11 and the A02 bullet above state 41 tags, 36 under `archive/`, 2 under `rescue/`. Those
figures are **kept** as what the clone held when this register was written against `03ff3826`; they are
not rewritten here, because a dated row's assertion belongs to its date. What is corrected is the claim
they were answering. They came from `git tag -l`, which reads a clone rather than a revision, so they
describe publication state no better than `git tag` describes the remote -- and the header of this
register says "Every count below was measured at that revision", a sentence that cannot be true of a tag
list. Two things followed from reading a clone as an estate.

Measured 2026-12-23, published state from the remote with peeled refs excluded
(`git ls-remote --tags origin | grep -v '\^{}'`): **43 tags -- 41 under `archive/`, plus `v1.0.0` and
`v3.0.0`**, and 7 of those 41 are `archive/2026-12-23/*`, minted after this register was authored, which
is most of the 36-to-41 movement in `archive/`. Local state in the same clone (`git tag -l`): **48 tags,
43 under `archive/`, 5 not**. Five refs are local-only and have never been pushed --
`archive/2026-12-19/oaif-role-views-my-resolved-merge`,
`archive/superseded-2026-12-19/oaif-pr208-onnx-soname`, `oaif-3000-merged-46d523c`,
`rescue/native-pre-provenance-fix`, `rescue/premerge-422ed0f` -- so both of the `rescue/` refs the A02
bullet counts as recovery material are local-only, and the recovery that bullet describes is preserved in
a clone rather than published to an estate. Nothing on the remote is absent locally.

A11's conclusions survive the correction, and this does not soften any of them: there is still exactly
one GitHub Release (`gh release list -R zarc-labs/OAIF` prints the single `v1.0.0` row), there is still no
`v4.0.0` tag on either side (`git ls-remote --tags origin | grep -c 'refs/tags/v4\.0\.0'` returns 0 where
the `refs/tags/v3\.0\.0` control returns 1), and R2 in `governance/maturity-model.md` stays **not met**.
What changes is that the row cannot say "41 tags" and mean the estate. Pushing any of the five local-only
refs, or minting a `4.0.0` tag, is an owner act; this register proposes neither, and 4.0.0 remains a
declaration only.

## Measured a fourth time, 2026-12-23, at the revision this register now sits on

The previous block measured at `ff74a03`. The reconstruction has since been published: `main` and `pre-main`
both carry `bfe25451c`, and this page is one of the files in that tree. Two things became true at that revision
that were not true at `ff74a03`, and one statement in the block above is false of this tree; each is recorded
here as a dated sibling rather than by rewriting the earlier rows.

**What changed in kind:** `bfe25451c` is the second revision of this wave whose consolidated run reaches the test
suite, and the first where the suite reaches a single failure. `Verify the frozen inventory through the CLI` —
step 13 of `verify.yml`, which runs before the suite and whose exit 2 skips everything after it — reported
`success` in run `51433849023`. Measured step by step across the three runs in this lineage: at `521eff86a`
(`51420982135`) step 13 passed and the suite ran to `Ran 1056 tests in 194.316s`, `FAILED (failures=15)`; at the
next content tip `d24d55585` (`51431577552`) step 13 itself failed — the review census had been renamed without
regeneration over the relocation — and steps 14 through 17 were `skipped`, so that run carried no suite result at
all; at `bfe25451c` step 13 passes again and the suite reports `Ran 1056 tests in 276.101s`, `FAILED (failures=1)`.
The 15 failures at `521eff86a` are therefore 1 fewer only in count — 14 of them are closed, and the one that
remains is named, and it is the owner-gated surface assertion, not a defect:

```
FAIL: test_published_surface_stays_inside_its_early_warning_margin (test_status.StatusRecordChecks…)
AssertionError: 437 not less than or equal to 409 : the published surface is 437 files against the
512 cap, past the 409 early-warning ceiling; a directory citation was added rather than a file one
```

so 1,055 of the 1,056 methods the tree defines pass at the published revision, and the one that does not is the
subject of `governance/relocation/owner-decision-request-F-11-surface-budget.md`, which stays
`AWAITING_OWNER_DECISION`. The pre-main twin `51433855638` concluded the same way. The wheel/sdist build,
reproducibility and installed-scope steps remain `skipped` — they are `needs:`-gated on the suite step, so this
verdict says nothing about artifact reproducibility, and no row above should be read as saying it does.

**Figures re-measured at `bfe25451c`, with the command in the reproduction section:**

| Quantity | at `ff74a03` | at `bfe25451c` | how read |
|---|---|---|---|
| tracked paths | 653 | **653** | `git ls-files \| wc -l` |
| freeze-manifest file rows | 647 | **652** | `len(baseline-4.0.0.json["files"])` — tracked minus the manifest, which excludes itself |
| manifest citation | — | `source_revision e199296`, run `51399055929`, 1048 tests, verdict revision `c2bd654`, `verdict_at_source_revision false`, `STRICT_ANCESTOR_OF_FROZEN_REVISION` | the re-pin moved `source_revision` only; the cited green verdict stays attached to the revision that actually ran it |
| live review census | `review-census-484b15b.csv`, 645 rows, 380 rows naming a blob the tree no longer held | **`review-census-6da3690.csv`, 650 rows**, 0 rows disagreeing with `git ls-tree -r HEAD`, 2 commits of lag | the census is named for the content commit it measures; the regeneration is what step 13 now attests |
| normative-status coverage | 649 rows, red against its own gate: 127 tracked paths with no row, 123 rows keying an untracked path | **653 rows, 0 missing, 0 stale, and all 653 still `review_status: NOT_RECORDED`** | the claim above is false of this tree; `derive-normative-status.py` was re-run, and the count moved while the consent did not |
| completion register | 477 rows, 1,966 location tokens, 809,658 B | **477 rows**, `register-verify` passes (it is now inside the executed suite rather than run only by hand) | same command |
| relocation register | 201 rows: EXTERNALIZE 73 / MIGRATE 102 / ARCHIVE 20 / PRESERVE 4 / CONSOLIDATE 2, none REMOVE, `NOT_RECORDED` on all 201 | **201 rows, same six totals** — but the tokens now name their authority: 102 read `MIGRATE (OWNER DECISION G-2 LANDED 2026-12-23)`, 21 `EXTERNALIZE (OWNER DECISION G-3 QUARANTINE ACCEPTED 2026-12-23)`, 1 `PRESERVE (OWNER DECISION G-3: SURVIVOR)`, and `NOT_RECORDED` on all 201 | `csv.DictReader` over `disposition` |
| test methods defined | 1055 | **1056** — and 1,056 is what CI reports as executed, which it never had before | the anchored `def test_` census |
| published surface | 437 files / 8,140,017 B | **437 files**, from the assertion quoted above. The byte limb was **not** re-measured at this revision: the file assertion is the one that fires first, and the byte figure carried in the F-11 ledger is `58c3cfc`'s | `tests/test_status.py:440` |
| citation residue (A10) | 112 under the publisher's shape rule; 65 under D1's narrower scan | **191 under a third rule** — `PATHISH_RX.fullmatch` over inline spans in tracked markdown, which admits identity tokens such as `oaif/4.0.0` and `oaif.release-gates/4` that are not pointers at all | stated as a rule difference, not as growth. `citation_state` over the same corpus returns `file` 1,367, `directory` 41, `absent` 1,109, and `absent` is not residue: it is prose that is not path-shaped. None of the three figures is adjudicated, and this row still does not claim one is |
| published tags / releases | 43 remote tags, 41 archive, 0 `v4.0.0`, 1 GitHub Release | **46 remote tags, 41 under `archive/` and 5 not, `refs/tags/v4\.0\.0` 0, exactly one GitHub Release (`v1.0.0`)** | `git ls-remote --tags origin`, peeled refs excluded, re-measured on the remote |
| WP identifiers named | 31 | **31** | `grep -rohE "WP-[0-9]{2}" --include=*.md . \| sort -u \| wc -l` |

**No row of the matrix above changes status.** A01 through A15 remain `PARTIAL`, and the reason is not that the
engineering half is unfinished — it is that every remaining limb in that set is an act the directive reserves:
the disposition and reviewer behind each census marker (A01), the relocation review behind `independent_review:
NOT_RUN` with the approver role `VACANT` (A02), the four undetermined questions in F-4's text (A03, A04, A05),
the out-of-tree runner and the dependency review for the quarantined lane (A06, A13), the published-surface
budget (A15's owner list and the one failing test), `rights_clearance NOT_RECORDED` (A12), the release itself
under `release_authorization: NOT_GRANTED` (A11), and A14's structural inability to cite its own commit. Per the
directive, no percentage is stated anywhere in this file as a substitute for the table.

## Measured a fifth time, 2026-12-24, at the revision the published-surface answer settles green on

The fourth block measured at `bfe25451c`, where the consolidated verdict was red on one method -- the
published-surface assertion owner decision F-10 added -- and F-11 was still `AWAITING_OWNER_DECISION`. Both are
closed at `c7258b27f6c2018dfa38f95a8e28171391310914`, which `main` and `pre-main` both carry: re-measured with
`git ls-remote --heads origin`, which returns that SHA for each, not inferred from the local refs that pushed it.
F-11 is answered by `governance/owner-decisions-2026-12-24.md`, an agent act under the owner's standing delegation
of the same date rather than an independent review; it moves one multiplier in `oaif/status.py` and nothing else, and
§5 of that record re-affirms the two refusals the delegation did not unlock. Every figure below is stated against the
revision that measured it, because the records that answer a wave necessarily trail the wave they answer.

| Quantity | at `bfe25451c`, the fourth block | at `c7258b2`, this block | how read |
|---|---|---|---|
| consolidated verdict | `failure` on both branches, one failing method, and the wheel/sdist build, the reproducibility measurement and the installed-scope smoke `skipped` behind their `needs:` gate | **`success` on both branches**: `51574905266` (job `159402385457`) and `51574904359` (job `159402381300`), 24 of 24 steps recorded `success` in each, `Ran 1056 tests in 193.786s` then `OK` and `Ran 1056 tests in 192.239s` then `OK` | each job's own downloaded log, with the failure patterns counted separately against a same-block positive control |
| artifact reproducibility | untested, not passing -- the fourth block says so of itself | **measured**: wheel 314859 B and sdist 815397 B at the `main` job (identities printed as discarded, not uploaded), census `wheel members=38 epoch-builds byte-identical=True epoch-shift changes bytes=True sdist files=124 sdist byte-identical=False` | the step that the red verdict never reached, read from its own lines |
| published surface | 437 files, over the 409 early-warning line, byte limb unmeasured because the file assertion fires first | **296 files / 6,811,614 B**, inside both lines: the file half against 409 and the byte half against 8,388,608, the 4/5 of a `MAX_SITE_BYTES` now re-based to 10,485,760 by the F-11 answer | `python -c` over `oaif.status.build('c7258b27f6c2018dfa38f95a8e28171391310914')`, the same public entry the assertion calls |
| Pages publication | an over-margin surface went live beside a red verdict, because the ceiling is an assertion the publisher does not enforce | **live surface replaced from an inside-margin tree**: `51574905108`, derive job `159402385097` (16 steps) and deploy job `159402573904` (3 steps), both `success` | the run's own job list and step conclusions |
| freeze-manifest citation | run `51399055929`, 1048 tests, verdict revision `c2bd654`, `source_revision` 71 commits past the cited run | **run `51574905266`, 1056 tests, verdict revision `c7258b2`**, `verdict_at_source_revision` false, `verdict_revision_relation` `STRICT_ANCESTOR_OF_FROZEN_REVISION`, the three provenance cells of `governance/evidence-retention.md` moved in the same commit as the re-pin | `git show <tip>:governance/baseline-4.0.0.json` |
| test methods | 1056 defined, 1056 executed | **1056 defined and 1056 executed** -- this fold lands records, ledger rows and prose, and adds or removes no method | the anchored `def test_` census beside the suite line |
| tags and releases | 46 remote tags, 41 archived, no `v4.0.0`, one GitHub Release | **the reserved limbs unchanged**: `refs/tags/v4\.0\.0` absent, `release_authorization` NOT_GRANTED under owner decision G-4, exactly one GitHub Release (`v1.0.0`), `governance/release-gates.json` still its 15 gates with the same non-green states -- while the tag census moved without this fold: **71 remote tags, 66 under `archive/`**, read 2026-12-24, against the 46 and 41 the fourth block read on its own date | `git ls-remote --tags origin` and `gh release list`, re-measured on the remote |
| generated records | census `review-census-6da3690.csv`, 650 rows, and a status register covering 653 paths | **re-keyed over this answer**: one committed census named for the content revision it measures, the status register re-derived, and `review_census --check`, `derive-normative-status --check`, `baseline-verify` and `register-verify` each rc=0 at the tip this fold pushes | the four committed checkers, run in the fold that lands them |

**No row of the matrix changes status.** A01 through A15 remain `PARTIAL`, and the reason is the one the fourth block
gives: every remaining limb is an act this directive reserves to a human role -- reviewer identity and disposition,
the relocation review behind `independent_review: NOT_RUN` with the approver role `VACANT`, rights clearance, the
release itself under `release_authorization: NOT_GRANTED`, and A14's structural inability to cite its own commit,
which the section below this one argues rather than schedules. A green hosted verdict is what the pipeline did at a
revision; it is not a review, an admission, a qualification or a release decision, and it does not make the publisher
refuse at the early-warning line -- the question F-11 §7 leaves open stays open, answered as open rather than by
silence.

### Corrected the same day, at the tip this fold actually pushes

The row above says `review_census --check`, `derive-normative-status --check`, `baseline-verify` and
`register-verify` each return 0 at the tip this fold pushes. Measured at the tip the fold had staged
before that row was written -- `5f22893` -- the assertion was false for one of the four:
`governance/adr/derive-normative-status.py` returned 1 in `--check` mode, because the committed register
published 653 rows where the tree tracked 654 paths and no row keyed the census this fold renamed. The
cause is the ordering rule this register states for itself. The generator takes its key set from
`git ls-files`, which reads the index, and both re-key commits ran it between removing the superseded
census and adding its replacement, so at each of those two moments the index held no census path at all.
`tests/test_normative_status.py` asserts that the register's key set equals the tracked set in both
directions, so the hosted suite would have failed the fold on exactly this row; the correction is a
correction rather than a retraction of a published record only because neither tip was ever pushed.

The repair is three commits. `386e492` regenerates the register (654 rows, informative 551, 265 B
larger) and carries the F-11 record's figures across that growth. `11ae010` re-keys the census to
governance/relocation/review-census-386e492.csv -- 651 rows, 78,566 B, byte-for-byte the same length as
the record it replaces, because its rows carry fixed-width digests and decimal sizes and the file does
not cite itself -- and re-derives the register against a staged index. `6ff9454` re-pins the freeze
manifest (653 pinned paths, 112,542 B, `source_revision` at the re-key commit) with the cited verdict
carried rather than moved: run 51574905266, 1056 tests, at `c7258b27f6c2018dfa38f95a8e28171391310914`,
because these three commits add records and no test method, and no verdict dispatched after them has
settled to be citable -- a red or in-flight run is not a citation.

Measured at the tip this push carries: the published surface is 296 files and 6,830,889 B through the
same public builder the assertion calls, inside the 409-file line and inside the 8,388,608 B line owner
decision F-11 records; the anchored `def test_` census is 1056 and the tracked set is 654 paths; the
re-keyed census stays off the published surface, which is why a rename moves no byte here while the
register's growth moves the whole difference; and all four committed checkers return 0, re-read at that
tip rather than inferred from the repair commit.

What the correction does not buy is the same list as before it: no row of this matrix changes status, the
reviewer, approver, rights and relocation-review limbs stay unfilled, `release_authorization` stays
NOT_GRANTED under owner decision G-4, `v4.0.0` stays untagged, and the fifth block's own argument -- that
a green hosted verdict measures what a pipeline did at a revision rather than performing a review -- is
precisely why this fold answers a red checker by repairing the record and not by moving a bound.

### Measured a sixth time, 2026-12-24, at the first cited tip whose own verdict settled

The block above closes by carrying the citation rather than moving it, on the ground that "no verdict
dispatched after them has settled to be citable". That was true of the tree `6ff9454` sat on and it stopped
being true at 12:03Z the same day: the push that landed `0465fe1b08496d7e7fd18fd94925af04e52840eb`
dispatched run 51580181265 on `main` and 51580183863 on `pre-main`, and both settled `success`. The sentence
stands as the dated observation it was; this block is what replaced it, and `governance/verification.md:611`
and `:612` carry the two rows, having stood at `:603` and `:604` when this block was written at `e5c77bd` before the fold at `93fd556` put eight rows above them. Every figure below was read at the cited revision in a detached worktree with
no uncommitted bytes, or from the remote -- not from the dirty tree this fold writes in.

| Quantity | the fifth block, at `c7258b2` | this block, at `0465fe1` | how read |
|---|---|---|---|
| consolidated verdict | `51574905266` and `51574904359`, 24 of 24 steps, `Ran 1056 tests in 193.786s` and `192.239s` | 51580181265 (job `159420047644`) and 51580183863 (job `159420057884`), 24 of 24 steps in each, `Ran 1056 tests in 185.270s` then `OK` and `Ran 1056 tests in 180.017s` then `OK`, with `FAIL: `, `ERROR: `, `FAILED (` and `##[error]` each counting 0 against `Ran 1056 tests in` as the positive control and the `999.999s` form as the negative control | each job's own downloaded log, 2,728,568 B and 2,728,307 B |
| what that verdict ran | the last green tree before this fold's register repair -- 654 register rows over 654 tracked paths, and a census named review-census-6402fdb.csv | the repaired lineage: 654 rows over 654 tracked paths again, with the register keying the census the tree actually carries, and the suite's own `test_ns_the_register_covers_every_tracked_path` passing at that revision | `git ls-tree -r --name-only` and the committed register read at `c7258b2` and at the cited revision |
| citation lag | set at 3 by the twelfth move | **12, and closed by this fold**: the four manifests that cited that run -- `1a22861`, `5f22893`, `6ff9454`, `0465fe1` -- measured 3, 6, 9 and 12 commits past it, one tail of three per fold, because a citation lengthens with every commit a fold writes while its own verdict is still in flight | `git rev-list --count` between each manifest commit and the revision that manifest cites |
| published surface | 296 files / 6,811,614 B | **296 files / 6,830,889 B** -- the same file count, 19,275 B heavier, inside the 409-file line by 113 files and inside the 8,388,608 B line by 1,557,719 B | `oaif.status.build('0465fe1b08496d7e7fd18fd94925af04e52840eb')` in that clean worktree, the same public entry the assertion calls |
| the four committed checkers | claimed rc=0 at a tip the fold had not yet reached, and one of the four read 1 | **all four rc=0 at `0465fe1`, read where nothing is uncommitted**: `tools/review_census.py --check`, `governance/adr/derive-normative-status.py --check`, `python -m oaif baseline-verify`, `python -m oaif register-verify` | run in that worktree, four separate exit statuses, this fold's dirty tree deliberately not used |
| test methods | 1056 defined, 1056 executed | **1056 defined at `0465fe1`** by the anchored census and 1056 executed by the cited run; the records this fold adds define no method and retire none | the census in that worktree beside the cited suite line |
| reserved limbs | `v4.0.0` absent, one GitHub Release, 71 remote tags / 66 archived, NOT_GRANTED | unchanged and re-measured on the remote the same hour: `git ls-remote --tags origin` returns 71 with 66 under `archive/` and `refs/tags/v4\.0\.0` returning 0, `gh release list` returns one entry (`v1.0.0`), and `governance/release-gates.json` still reads `release_authorization` NOT_GRANTED under owner decision G-4 | the remote and the committed gate record, not the local refs |
| live Pages surface | replaced from `c7258b2` by 51574905108 | replaced again from the inside-margin tree at this revision: 51580181416, its derive job at 16 steps and its deploy job at 3, both `success`, beside the measured-coverage run 51580181403 and the dynamic push gate 51580178779 | that run's job list and per-step conclusions |

**No row of the matrix changes status**, and a sixth block makes that harder rather than easier to argue away:
A01 through A15 stay `PARTIAL` because each unmet limb is an act this directive reserves to a human role --
reviewer identity and disposition, the relocation review behind `independent_review: NOT_RUN` with the approver
role `VACANT`, rights clearance, and the release itself under `release_authorization: NOT_GRANTED` -- while A14
cannot cite its own commit at any distance, which is what the section below argues. What this block does settle
is the shape of the chain rather than its strength: a freeze record can now name the newest settled green
consolidated verdict that exists instead of the newest one that happens to predate a backlog, so a fold inherits
the length of one tail rather than the sum of several, and the distance the relation field describes is generator
geometry rather than drift.

Three things this block does not buy are named rather than left implicit. The first is the fifth block's own
closing sentence: it said the broken tips were never pushed, and that remains true of them *as tips* -- no ref
ever named them and no workflow ever ran at them, which `gh api .../actions/runs?head_sha=<full sha>` answers
with 0, 0 and 0 for `67ba334`, `3c1c346` and `5f22893` against 7 for `0465fe1` as the same-block control -- but
they are reachable from `main` now, because the repair landed downstream of them in a linear history, which is
what "never a tip, never attested, always an ancestor" means. The second is F-11's seventh section: the
publisher still does not refuse at the early-warning line, and the ceiling remains an assertion the suite owns
rather than a bound `oaif/status.py` enforces. The third is reproducibility of the sdist, which the cited run
again prints as non-reproducible at a fixed epoch (815425 bytes against 815417) while its two epoch wheels agree
byte-for-byte at digest b40a008632f2753fd68675bbda412334. This fold also carries the dated re-derivation of
two pointers that had drifted onto wrong lines -- `docs/mapping-guide.md:163` and
`governance/platforms/middleware-capability-matrix.md:119`, both aimed into this register's own text -- and one
more in `governance/relocation/wp-accounting-4.0.0.md:104`, whose target moved because this block exists.

```sh
git rev-list --count c7258b27f6c2018dfa38f95a8e28171391310914..0465fe1b08496d7e7fd18fd94925af04e52840eb   # 12, the lag this fold closes
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159420047644/logs | grep -c 'Ran 1056 tests in 185.270s'   # 1, the cited suite line
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159420047644/logs | grep -c 'Ran 1056 tests in 999.999s'   # 0, the same-block negative control
git ls-remote --tags origin | grep -c 'refs/tags/v4\.0\.0$'   # 0, the reserved tag still unissued
```

### Measured a seventh time, 2026-12-24, at the tip the citation fold pushed -- and it was red

The sixth block closes by noting that a freeze record can now name the newest settled green consolidated
verdict rather than the newest one that happens to predate a backlog. The fold it describes then pushed
`fe1b8885e28f7715576fccbccf5856d6e0958c17`, and the two runs that push dispatched settled `failure` at 12:25Z: 51583862266 on `main` (job
`159432293782`, `Ran 1056 tests in 179.348s`) and 51583867965 on `pre-main` (job `159432310316`, `Ran 1056
tests in 193.773s`). One method, three subTests, one cause: `governance/evidence-retention.md` cited three
lines of source with backticked `path:line` tokens, and
`test_record_names_only_paths_and_urls_the_tree_can_show` resolves each literal as a file and does not strip
the suffix. The publication law that decides which files reach the site reads the same suffix as prose -- which
is why the surface grew by bytes alone and not by files -- so the two rules disagree about the colon, and a
record that has to satisfy both writes "line 297 of `oaif/baseline.py`".

| Quantity | the sixth block, at `0465fe1` | this block, at `fe1b888` | how read |
|---|---|---|---|
| consolidated verdict | 51580181265 and 51580183863, both `success`, 24 of 24 steps | **both `failure`**, 18 of 24 steps each, one failing step and five skipped | the two job logs, 2,656,865 and 2,657,104 bytes |
| what the red consists of | -- | 3 subTests of one prose gate in one record; `ERROR: ` counting 0 and `##[error]` counting 1 in each | counted per pattern against `Ran 1056 tests in` as the same-block control |
| what the run could not measure | the full build limb set, all executed | **no wheel, no sdist, no reproducibility line, no installed smoke** -- steps 15-17 skipped behind the refusal | the step census of each job |
| what the run still proved | 653 files verified, STRICT_ANCESTOR_OF_FROZEN_REVISION | the same, from step 13 at this tip, plus a published 199,684-byte bundle from the always-run archive limb | the verifier outcome block inside each log |
| citation | moved to 51580181265 at `0465fe1` | **unchanged, deliberately** -- a verdict that settled `failure` is not citable | `test_fi_cited_verdict_records_a_green_conclusion_in_its_ledger_row` |
| published surface | 296 files / 6,830,889 B | 296 files / 6,851,084 B at the pushed tip, and 6,864,419 B at the tip this fold writes | the same public builder `oaif/status.py` exposes, read in a clean tree for the former |
| live Pages surface | replaced from `0465fe1` by 51580181416 | replaced again from `fe1b888` by 51583862350 (derive 16 steps, deploy 3, both `success`) **while its own verdict stayed red** | the Pages run's two jobs, read on the remote |
| this register's own wording | the fifth block's claims carried | two dated corrections: the deictic "the tip this fold pushes" in `governance/verification.md` named the wrong revision at three sites, and the sentence below said "one commit" where the tail measures three | `git rev-list --count 0465fe1b08496d7e7fd18fd94925af04e52840eb..fe1b8885e28f7715576fccbccf5856d6e0958c17` returns 3 |

**No row of the matrix changes status**, for the same reason the fifth and sixth blocks gave: every unmet limb
is an act this directive reserves to a human role. What the red does change is the sequencing claim, and it
changes it in the conservative direction -- the fold that carries the citation onto a green verdict can itself
be refused by the prose it writes, so a green tip is a measurement the next fold inherits rather than an
assurance this fold holds. The repair lands beside these rows, in the same record that states the rule it
broke, and the surface figures move with it.

Three things this block does not buy. It does not make `fe1b8885e28f7715576fccbccf5856d6e0958c17` citable, and as this block was written the
record still named 51580181265 at
`0465fe1b08496d7e7fd18fd94925af04e52840eb`: the next green verdict had to be dispatched and settled
before anything downstream could cite it, and the eighth block below is that verdict read after it landed.
It does not retire the sixth block, which stays as the dated measurement it was. And it does not touch the
reserved limbs: `v4.0.0` stays untagged, `release_authorization` stays NOT_GRANTED under owner decision G-4,
no reviewer, approver or relocation-review disposition is recorded anywhere in this fold, and the Pages
surface that now renders a red-verdict revision carries no more authority than the assertion the suite owns.

```sh
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159432293782/logs | grep -c 'FAILED (failures=3)'   # 1, the red on main
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159432310316/logs | grep -c 'ERROR: '              # 0, so the three are failures and not errors
git rev-list --count 0465fe1b08496d7e7fd18fd94925af04e52840eb..fe1b8885e28f7715576fccbccf5856d6e0958c17   # 3, the generator tail this fold's citation sits behind
```

### Measured an eighth time, 2026-12-24, at the tip the repair fold pushed -- and it was green

The seventh block was written against a verdict that had just come back red, and it closed by saying that a
green tip is "a measurement the next fold inherits rather than an assurance this fold holds". The push that
landed `b4380ef35212963072b6472d92da90629e7e2854` on `main` dispatched 51587102929 and 51587108048, and both settled `success` within four minutes of
each other at 12:45Z, so this block is that inherited measurement. Every figure below came from the two jobs'
own logs, from the remote run, artifact and Pages endpoints, or from a clean detached worktree at the cited
revision; none of it came from the tree this fold writes in, which is why the surface column can say that the
number the seventh block stated for its own tip held.

| Quantity | the seventh block, at `fe1b888` | this block, at `b4380ef` | how read |
|---|---|---|---|
| consolidated verdict | **both `failure`**, 18 of 24 steps each, one failing step and five skipped | 51587102929 (job `159443117918`) and 51587108048 (job `159443134416`), both `success`, 24 of 24 steps in each, `Ran 1056 tests in 188.206s` then `OK` and `Ran 1056 tests in 162.837s` then `OK` | each job's own downloaded log, 2,728,361 B and 2,728,389 B |
| what the refusal had been | 3 subTests of `test_record_names_only_paths_and_urls_the_tree_can_show`, on three `path:line` tokens in one record | that gate is one of the 1056 and passed; the `FAIL: `, `ERROR: `, `FAILED (` and `##[error]` patterns each count 0 in both downloads, against `Ran 1056 tests in` counting 1 as the positive control and `Ran 999.999 tests` counting 0 as the negative control | counted per pattern in each log, in the same block as its control |
| what the suite walked | 1056, with three subTests refused | the identical set: 1,056 test ids recovered from each download, and the symmetric difference between the two triggers and against the red tip is empty -- the repair moved three outcomes, not the population | name sets diffed across the three downloads |
| what the red could not measure | no wheel, no sdist, no reproducibility line, no installed smoke | all of it again, and one cross-trigger datum the earlier folds never had: the wheel is 314,859 B at sha256 `b40a008632f2753fd68675bbda412334` on both epoch builds of both triggers, while each sdist pair keeps equal payloads in unequal archives (815,364 B and 815,355 B on `main`, 815,437 B and 815,433 B on `pre-main`, 124 members each) | the steps 15-17 that the red skipped, read inside each log |
| what the run still proves | 653 files verified, STRICT_ANCESTOR_OF_FROZEN_REVISION | the same verifier block at this tip: `files_verified` 653, `release_eligibility` BLOCKED, `attested_scope` TRACKED_FILES_ONLY, counts 120 / 73 / 15 / 8 / 50 / 47 / 0 | the outcome JSON line inside each log |
| evidence retained | 199,684-byte bundle from the always-run archive limb, no build artifacts beside it | artifact `17769165503` at 199,319 B and `17768168239` at 199,288 B, both unexpired, both carrying the digest index `864fda73b1f3321f` over 29 artifacts -- unchanged from the red and from `0465fe1`, because no fold in this lineage touches the indexed artifact groups | the run's artifact list and the index line in each log |
| citation | held at 51580181265 at `0465fe1`, deliberately, because a red is not citable | moved to 51587102929 at `b4380ef35212963072b6472d92da90629e7e2854`, which is the same act the seventh fold performed a verdict earlier rather than a new authority: the manifest cites the newest settled green consolidated verdict that exists | `test_fi_cited_verdict_records_a_green_conclusion_in_its_ledger_row` |
| published surface | 296 files / 6,851,084 B at the pushed tip, and 6,864,419 B claimed for the tip that fold would write | 296 files / 6,864,419 B read in a clean detached worktree at `b4380ef35212963072b6472d92da90629e7e2854` -- the seventh block's stated figure, confirmed at its own tip rather than trusted -- and 6,878,841 B at the tip this fold writes | the same public builder `oaif/status.py` exposes, read in a clean tree for the former |
| live Pages surface | replaced from `fe1b888` by 51583862350 **while its own verdict stayed red** | replaced from `b4380ef35212963072b6472d92da90629e7e2854` by 51587103009, both jobs `success`, this time behind a green verdict rather than around one | the Pages run's two jobs, read on the remote |
| this register's own wording | two dated corrections | one, below: the sentence that said the next green verdict "has to be dispatched and settled before anything downstream can cite it" is now a dated observation, and the tail did not shrink -- the fold that carries this citation writes content, a census re-key and this manifest, in that order | `git rev-list --count b4380ef35212963072b6472d92da90629e7e2854..HEAD` at the tip |

**Where the disposition quoted above actually lives, restated at this block.** The `release_eligibility` in the
"what the run still proves" row is a key of the verifier's outcome line inside a hosted job log, not a key of
the committed freeze record: that manifest has no such key. Its top-level fields, read out of the record
rather than typed into this sentence, are `format`, `status`, `source_revision`, the
`last_settled_verdict_run` / `last_settled_verdict_tests` / `last_settled_verdict_revision` triple,
`verdict_at_source_revision`, `verdict_revision_relation`, `counts` and `files`. Where the freeze record does
keep a disposition it keeps it as `status`, at the value `FROZEN_REVIEW_CANDIDATE` the manifest writer returns;
`release_eligibility` BLOCKED beside `files_verified` and `attested_scope` is what `verify()` computes and
prints, and the verifier's output is not a field of the document it reads. `governance/tool-qualification.md`
carries the original correction rather than this paragraph introducing one. Nothing in this row or this
register is an approval, a review, a qualification or a release decision.

**No row of the matrix changes status.** The green is a pipeline verdict over 1,056 self-tests of this
repository's own records; every unmet limb of A01-A15 is an act this directive reserves to a human role or to an
external artifact -- an owner signature, a qualification on reference implementations, a hardware or toolchain
run -- and none of those came into existence because two runs concluded `success`. `v4.0.0` stays untagged,
`release_authorization` stays NOT_GRANTED under owner decision G-4, no reviewer, approver or relocation-review
disposition is recorded anywhere in this fold, and the Pages surface keeps no authority beyond the assertion the
suite owns.

What this block does buy is currency and one new datum. The freeze record now cites a revision that carries the
prose the record states about it, so the citation and the tree agree for the first time in this lineage rather
than merely descending from one another; and the wheel's identity across both triggers at one revision is a
reproducibility claim that no earlier fold could make, because the earlier red runs never built. What it does
not buy is a shorter tail: the cited verdict stays one generator tail behind the manifest that names it, for the
reason the section below states as arithmetic rather than as a backlog.

```sh
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159443117918/logs | grep -c 'Ran 1056 tests in 188.206s'   # 1, the green on main
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159443134416/logs | grep -c '##[error]'                     # 0, with the line above as its control
git rev-list --count b4380ef35212963072b6472d92da90629e7e2854..HEAD   # 1 read at this content commit, 3 once the re-key and the re-pin land: the tail, measured at whatever tip carries this line
```

### Measured a ninth time, 2026-12-24, at the tip the citation fold's repairs settled green on

The eighth block cited `b4380ef` because that was the newest settled green consolidated verdict when it
was written, and the citation then travelled forward across three tips without moving: the tip the
citation fold pushed settled red, the tip the capability fold pushed settled red, and a verdict that
settled `failure` is not citable. This block measures the tip that settled green again. Every figure below
came from a hosted job log read at that job's own id rather than from the tree this fold writes -- the
verdict legs are job `159476837559` of run 51597221355 and job `159476862415` of its same-revision
sibling 51597229297, and the published-surface figures are from job `159476836492` of the Pages run
51597221310 -- which is why the surface row can state a hosted census instead of a worktree reading.

| Quantity | the eighth block, at `b4380ef` | this block, at `6fe1a3f12` | how read |
|---|---|---|---|
| consolidated verdict | 51587102929 and 51587108048, both `success`, 24 of 24 steps each, `Ran 1056 tests` | 51594283605 and 51594293201 `failure` at the citation fold's tip and 51594780155 `failure` at the capability fold's tip, then **51597221355 and 51597229297 both `success` with 24 of 24 steps each**, reading `Ran 1061 tests in 290.819s` and `Ran 1061 tests in 189.311s` then `OK` | each job's own downloaded log, 2,729,679 B and 2,730,004 B |
| what the red band consisted of | one prose gate, three subTests, repaired before this block | the same three names in every one of the three reds -- the snapshot's derived counts, the citation owed to every defined test function, and the second version authority -- one `failure` step and five `skipped` behind it, and exactly one error-annotation line per download, which is that step's terminator rather than a fourth finding | counted per pattern per download, against `Ran 1061 tests in` as the same-block positive control |
| test methods | 1056 defined and 1056 executed | **1061 defined and 1061 executed**, and the executed set is the defined set rather than a subset that agrees in size: the module-and-method pairs recovered from the green log have an empty symmetric difference against the anchored census | the downloaded log beside the census in the tree at the cited revision |
| what the build legs prove | wheel 314,859 B, one cross-trigger identity | wheel 316,680 B at `307dcadf7fc0defc6750ea48817ad4cb` on both epoch arms and `ff4f42058759b44cdd72a20e731ac14a` on the shifted arm, and **all three arms byte-identical across the two triggers**, with the sdist still differing -- 821,395 B and 821,403 B against 821,331 B and 821,330 B -- over 48 members on each side | the reproducibility step's own lines in each log |
| digest index | `864fda73b1f3321f`, carried unchanged across four tips because no fold touched an indexed path | **`e5210ffbeccaa539`**, the first move in this band, over the same 29 artifacts, the same 8,885 B and the same groups of 1 binding, 16 schemas and 12 specification -- one commit between the red tip and this one edits a specification row, and that edit is the citation the rule required | the digest-index line each verdict job prints |
| freeze-manifest citation | moved to 51587102929 at `b4380ef`, the fourteenth move | **moved to 51597221355 at `6fe1a3f125e2f5660cda755f07a350963e9c1842` with 1061 tests, the fifteenth move**, with the three provenance cells of `governance/evidence-retention.md` travelling in the same fold and `verdict_at_source_revision` still false beside `verdict_revision_relation` STRICT_ANCESTOR_OF_FROZEN_REVISION | `git show <tip>:governance/baseline-4.0.0.json` |
| published surface | 296 files / 6,864,419 B read in a clean detached worktree at the cited revision | **340 files built, 340 verified against the record, two independent builds agreeing, and the served census reading 339 files over 7,575,512 B** -- a hosted figure at the cited revision rather than a local one | the derive leg's own output lines in job `159476836492` |
| what Pages holds | replaced from `b4380ef` by 51587103009 while the verdict was green | replaced from `6fe1a3f12` by 51597221310, both jobs `success`, artifact `17772982410` at 1,818,749 B, and the declaration scan reports candidate state FROZEN_REVIEW_CANDIDATE across 8 published files with no affirmative decision found | the Pages run's jobs, artifact listing and declaration step |

**No row of the matrix changes status, and this block adds no assurance the eighth block lacked.** The
green is a pipeline verdict over 1061 self-tests of this repository's own records; every unmet limb of
A01-A15 is an act this directive reserves to a human role or to an external artifact, and none of those
came into existence because two runs concluded `success`. `v4.0.0` stays untagged, `release_authorization`
stays NOT_GRANTED under owner decision G-4, and no reviewer, review date, approver or relocation-review
disposition is recorded anywhere in this fold. What the move buys is currency: the record names the newest
settled green consolidated verdict in its lineage instead of one four tips behind it, and it is the first
citation in this band whose own verdict ran the suite that includes the citation rule the record now
states. What it does not buy is a shorter tail -- the cited revision stays behind the manifest that names
it. The ordering law is content, then the register re-derivation whenever the register needs it, then the
census re-key and status record, then the manifest, because a generator that reads committed bytes cannot
share a commit with them and a manifest cannot cite its own writing. This fold's register verifies
unchanged and contributes no commit, so its own tail is three and the two governance restatements that
landed before its content make the distance five -- the figure the control line in this block's fence
measures at whatever tip carries it.

```sh
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159476837559/logs | grep -c 'Ran 1061 tests in 290.819s'   # 1, the cited suite line
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159476837559/logs | grep -c 'Ran 1061 tests in 999.999s'   # 0, the same-block negative control
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159476836492/logs | grep -c 'files 339 bytes 7575512'      # 1, the hosted surface census
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159466981808/logs | grep -c -F 'FAILED (failures=3)'       # 1, one leg of the red band
git rev-list --count 6fe1a3f125e2f5660cda755f07a350963e9c1842..HEAD                                     # 5 at the manifest commit, and whatever the tip has accumulated since
```

### Measured a tenth time, 2026-12-24, at the tip the citation fold itself published

The ninth block cited `6fe1a3f12` because that was the newest settled green consolidated verdict when it was
written. That citation has now travelled once, and this time it moved because the runs it would otherwise have
been asked to name came back green rather than red: the citation fold's own publication 03167fa94 dispatched
51602253978 on `main` and 51602263351 on `pre-main`, and both settled `success` with 24 of 24 steps. Every
figure below is read from a hosted job log at that job's own id -- `159493633677` and `159493665192` for the
two verdict legs, `159493633265` for the published-surface derive -- so the surface row states a hosted census
rather than a worktree reading.

| Quantity | the ninth block, at `6fe1a3f12` | this block, at `03167fa94` | how read |
|---|---|---|---|
| consolidated verdict | 51597221355 and 51597229297 both `success`, 24 of 24 steps each | **51602253978 and 51602263351 both `success`, 24 of 24 steps each**, `Ran 1061 tests in 194.479s` and `Ran 1061 tests in 175.379s`, each followed by `OK` | each job's own downloaded log, 2,729,972 B and 2,729,796 B |
| test methods | 1061 defined, 1061 executed, symmetric difference empty | **the same 1061** -- this fold adds no test module, so the population is unchanged and the agreement claim from the ninth block carries forward rather than being re-earned | the suite line against the census at the cited revision |
| digest index | `e5210ffbeccaa539`, the first move in this band | **`e5210ffbeccaa539875ff592578a28b41280d4213c4fff748eb38a6facbc4a6f`, unmoved**, over the same 29 artifacts and 8,885 B -- a fold that edits governance prose and the census key touches no indexed binding, schema or specification file | the digest-index line each verdict job prints |
| build legs | wheel 316,680 B identical across triggers, sdist differing | **wheel 316,680 B at `307dcadf7fc0defc6750ea48817ad4cb` on both epoch arms and `ff4f42058759b44cdd72a20e731ac14a` shifted, identical on both triggers again**, sdist 821,316 / 821,344 B beside 821,289 / 821,275 B | the reproducibility step's own lines |
| freeze-manifest citation | moved to 51597221355 at `6fe1a3f125e2f5660cda755f07a350963e9c1842`, the fifteenth move | **moved to 51602253978 at `03167fa945e227411d4afa687521196cede7f597`, the sixteenth move**, with `verdict_at_source_revision` still false beside `verdict_revision_relation` STRICT_ANCESTOR_OF_FROZEN_REVISION | `git show <tip>:governance/baseline-4.0.0.json` |
| published surface | 339 files over 7,575,512 B | **340 files built, 340 verified against the record, two builds agreeing, served census 339 files over 7,599,053 B** -- 23,541 B more, which is the size of the prose this fold wrote | the derive leg's own output lines in job `159493633265` |
| what Pages holds | replaced from `6fe1a3f12` by 51597221310 | **replaced from `03167fa94` by 51602253924, both jobs `success`, artifact `17774099510` at 211,178 B for the evidence archive and the declaration scan still reporting candidate state FROZEN_REVIEW_CANDIDATE across 8 published files with no affirmative decision found** | the Pages run's jobs and its declaration step |

**No row of the matrix changes status in either fold this block covers.** At `03167fa94` the fold added ledger
rows and moved provenance cells. The fold carrying this block records the owner's normative admission, and the
one matrix row that touches it, A15, keeps its `PARTIAL` status: its residual-action cell now names normative
admission as discharged and reviewer identity, rights clearance, release authorization and any tag as still
outstanding. The green is a pipeline verdict over this repository's own records;
every unmet limb of A01-A15 remains an act this directive reserves to a human role or to an external artifact,
`v4.0.0` stays untagged, `release_authorization` stays NOT_GRANTED under owner decision G-4, and no reviewer,
review date, approver or relocation-review disposition is recorded anywhere in this fold. What the sixteenth
move buys is only that the record names the newest settled green verdict in its own lineage -- and the tail
does not shorten. The distance from the cited revision to the manifest that names it is the ordering this file
states, and this fold carries more content legs than the two governance restatements the fifteenth move named:
the admission record and its gate value, the surface that publishes it, the citation move itself, and the
register, census and manifest legs that follow them, so the count below is larger than five at any tip that
carries this block and is read by its own line rather than asserted here.

```sh
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159493633677/logs | grep -c 'Ran 1061 tests in 194.479s'   # 1, the cited suite line
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159493633677/logs | grep -c 'Ran 1061 tests in 999.999s'   # 0, the same-block negative control
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159493633265/logs | grep -c 'files 339 bytes 7599053'      # 1, the hosted surface census
git rev-list --count 03167fa945e227411d4afa687521196cede7f597..HEAD                                     # read, not asserted: the legs enumerated above
```

## Why A14 cannot be closed by sequencing

An earlier draft of this register claimed the `--revision` flag on `oaif baseline-build` would let a wave push
content, wait for a green verdict at that tip, then pin a manifest citing that run and revision and read
`verdict_at_source_revision: true`. That claim is retracted. `oaif/baseline.py:297` refuses to pin a tree with
uncommitted bytes, and `oaif/baseline.py:304` excludes the manifest from its own inventory, so the commit that
adds the manifest always trails the revision the cited verdict ran on -- by one generator tail, which every fold in this lineage has measured as three commits (`git rev-list --count` across the four manifests that cited one run returns 3, 6, 9 and 12) rather than the single commit an earlier draft claimed here. The measurement `governance/relocation/release-readiness-scaffold.md`
recorded as C-02 -- that a freeze record cannot cite itself -- is confirmed independently and stands; the field
that records it is `verdict_revision_relation`, and its value `STRICT_ANCESTOR_OF_FROZEN_REVISION` is the accurate
statement, not a deficiency to schedule away.

## Gate states this register does not move

Every one of these is copied from `governance/release-gates.json` at the proposed revision, together with that
file's own provenance that `self_attested` is true and `external_pinned_record` is false:
`owner_design_direction` RECORDED, `design_baseline_freeze` OWNER_DIRECTED_CANDIDATE_FREEZE,
`binding_reference_slice_campaign` LOCAL_PASS, `global_binding_completion` BLOCKED,
`normative_admission` APPROVED, `rights_clearance` NOT_RECORDED, `independent_review` NOT_RUN,
`independent_implementations` NOT_RUN, `external_binding_qualification` NOT_RUN,
`hardware_and_runtime_qualification` NOT_RUN, `production_qualification` NOT_RUN,
`security_and_trust_qualification` NOT_RUN, `supply_chain_integrity` NOT_RUN,
`consumer_cutover` NOT_AUTHORIZED, `release_authorization` NOT_GRANTED.

One value in that list is not what it was when this section was first written. `normative_admission` reads `APPROVED` by the owner decision of 2026-12-24 at `governance/adr/normative-admission-2026-12-24.md`, with the `decisions` entry this gate's own `planned_method` field prescribed: actor `PROJECT_OWNER`, date `2026-12-24`, record path that file. The heading still holds in the sense it was written in -- this register moves no gate, and the act that moved this one was the owner's, recorded where the schema demanded. Nothing else in that list changed on 2026-12-24, and `release_authorization` read `NOT_GRANTED` under owner decision G-4 of 2026-12-23 until the dated note below.

Dated 2026-12-26, on the one value above this section can no longer state in the present tense. The list at the
head of this section is a copy of `governance/release-gates.json` at the revision it was written against and is
not rewritten; this paragraph is the correction beside it. `release_authorization` now reads `GRANTED`, by the
owner decision of 2026-12-26 recorded at `governance/owner-decisions-2026-12-26.md` with a
`decisions.release_authorization` entry naming that record, which reverses the no-tag clause of owner decision
G-4 of 2026-12-23 and nothing else in it. The section heading still holds in the sense it was written in: this
register moved no gate, and the act that moved this one was the owner's. What the grant bought is permission for
the release lane to make a `v4.0.0` tag and a GitHub Release at the approved protected `main` commit. It supplied
no evidence, so `rights_clearance`, `independent_review`, `independent_implementations`,
`external_binding_qualification`, `hardware_and_runtime_qualification`, `production_qualification`,
`security_and_trust_qualification`, `supply_chain_integrity` and `consumer_cutover` keep the states listed above;
the gate record is still self-attested with `external_pinned_record: false` and no externally pinned record; and
any tag the lane makes will be unsigned, because no signing key or trust anchor is recorded in this repository.
No `v4.0.0` tag and no `4.0.0` GitHub Release exists at the revision this paragraph lands on, so no row of the
matrix above moves, and A11's release limb closes on a published artifact rather than on a decision.

## What this register does not establish

- It is not a review. No reviewer, review date or signature is recorded here, and none exists anywhere in this repository. `normative_admission` is the only gate this register's own measurement moved: recorded 2026-12-24 in `governance/release-gates.json` as the owner's act with agent-authored text, it is a decision about the specification set, not a review of this register, and it grants no release authority,
  and the 99 relocation rows and the rows of `governance/normative-status.json` stay exactly as recorded. That
  register carries 655 rows at the tip this record lands on -- one more than the 654 counted in the content leg that wrote this sentence, because the fold's own census re-key renames a tracked path and the status record keys on the tracked set, which is the mechanism and not a discrepancy -- against 560 at `b3ee4be`, 636 at `31e88e3` and 643 at the tip the earlier reading of this line named
  (`git show <rev>:governance/normative-status.json | python -c "import json,sys;print(len(json.load(sys.stdin)['rows']))"`)
  -- the increase being the paths the wave added plus the whole-tree walk that replaced the
  `schemas/*.schema.json`-scoped census -- and every one of them still reads `review_status: NOT_RECORDED`.
  Measured again at ff74a03: 649 rows, and the register is **red against its own coverage gate at this tip** -- 127
  tracked paths carry no row and 123 rows key a path the tree no longer tracks, the two sets being the collection
  relocation and the native quarantine seen from the side of a record that has not been re-derived. The
  classification is complete again only after `governance/adr/derive-normative-status.py` is re-run, which is the
  same act the census re-publication forces, because that register is keyed on the tracked path set. No row gains
  a reviewer from it: the regeneration writes `NOT_RECORDED` for all 653 rows, and this bullet is the place a
  reader learns that the count, not the consent, is what moved.
- It does not qualify anything. `governance/completion-register.json` has 477 rows at this tip (476 at
  `b3ee4be`); 476 read
  `qualification_status` NOT_RUN and one reads BLOCKED_EXTERNAL; none reads QUALIFIED.
- It does not certify conformance to any standard. A mapping to a standard's surface is a mapping;
  `specification/architecture.md` lists ISO certification among the explicit non-goals.
- It does not establish that anything shipped. There is no `v4.0.0` tag and no `4.0.0` GitHub Release; the
  identity lives in `oaif/__init__.py:25` and in committed records, and `governance/design-freeze.md` calls the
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

Run these at the tip this register lands on. The values in the comments were read at `31e88e3` mid-wave,
and where a figure moved between the revision this register was published against (`03ff3826`) and that
one, both are kept rather than the older one erased. The figures marked ff74a03 are the third such reading,
taken at the reconstruction tip this page is being re-measured against; the census and manifest lines carry
their pre-regeneration value and the value the regeneration must produce, because the second is a claim about
a commit this wave has not made yet and is stated as one.

```bash
git ls-tree -r --name-only 2f2a57f | wc -l                         # 483 tracked at the baseline
git ls-files | wc -l                                               # 633 at 03ff3826, 644 at 31e88e3, 645 at 1b7d024, 653 at ff74a03
git diff --name-only --diff-filter=A 2f2a57f HEAD | wc -l          # 161 added at 31e88e3; 151 at 03ff3826; 181 at ff74a03
git diff --name-only --diff-filter=D 2f2a57f HEAD | wc -l          # 1 removed at 31e88e3; 11 at ff74a03, all traced in the A02 row
git diff --name-status -M 2f2a57f HEAD | cut -f1 | sort | uniq -c  # 181 A, 252 M, 44 R, 11 D at ff74a03
python -c "import json;print(len(json.load(open('governance/baseline-4.0.0.json',encoding='utf-8'))['files']))"  # 633 rows at 31e88e3, 647 at ff74a03; the re-pin lands it at tracked minus one
python -c "import json;print(len(json.load(open('governance/completion-register.json',encoding='utf-8'))['rows']))"        # 476 at b3ee4be, 477 at this tip
python -c "import json;print(len(json.load(open('governance/normative-status.json',encoding='utf-8'))['rows']))"           # 560 at b3ee4be, 636 at 31e88e3, 645 at 1b7d024, 649 at ff74a03 -- 4 short of the tracked set until it is re-derived
git diff --name-status -M 2f2a57f HEAD | grep -c '^D'; git log --all --diff-filter=A --name-only -- 'governance/baseline-3.0.0.json' | head -1   # 11 deletions, and the prior freeze manifest's own history
python - <<'PY'   # which tracked paths the classification register has not re-keyed: 127 missing, 123 stale at ff74a03
import json,subprocess
rows=json.load(open('governance/normative-status.json',encoding='utf-8'))['rows']
tracked=subprocess.run(["git","ls-files"],capture_output=True,text=True).stdout.split()
print(len(set(tracked)-set(rows)), len(set(rows)-set(tracked)))
PY
ls governance/relocation/review-census-*.csv | wc -l               # 1: the gate refuses two committed censuses
python -c "import glob;p=sorted(glob.glob('governance/relocation/review-census-*.csv'));print(p[0], sum(1 for _ in open(p[0],encoding='utf-8'))-1)"  # 645 rows at review-census-484b15b.csv until the citation fold replaced it; 650 at whichever census is committed, which is 653 tracked paths minus the three records the gate exempts. Read dynamically because the gate keeps exactly one committed census, named for the content commit it measures, and a pinned file name here would break on the next re-pin
rev=$(basename $(ls governance/relocation/review-census-*.csv) .csv | sed 's/.*-//')   # the revision the committed census measures; 484b15b before 2026-12-23, then 23eff30, dca7be1, c8e512c
git rev-list --count "$rev"..HEAD; git diff --name-only "$rev" HEAD | wc -l   # how far the committed census lags: it names blobs, so the lag is the census commit to HEAD
python -c "import csv;r=list(csv.DictReader(open('governance/relocation/relocation-register.csv',encoding='utf-8')));print(len(r),{k:[x['disposition'] for x in r].count(k) for k in set(x['disposition'] for x in r)})"   # 99 rows at 31e88e3; 201 at ff74a03
python -c "import json;t=json.load(open('tck/kit.json',encoding='utf-8'));print(len(t['activities']),len(t['cases']),len(t['ladder']))"                 # 20 20 7
python -c "import json;print(len(json.load(open('bindings/catalog.json',encoding='utf-8'))['entries']))"        # 120
git ls-files 'collection/dialect4/*' | wc -l                 # 45 migrated files
git ls-files 'collection/dialect4/contracts/*' | wc -l       # 25 of them are contract documents
git grep -l '"oaif/4.0.0"' HEAD -- collection/dialect4 | wc -l      # 30 at ff74a03, the current-root form of the line below
git grep -l '"oaif/4.0.0"' 03ff3826 -- collection-4.0.0/dialect4 | wc -l   # 30 files carry the quoted identity, read at the older revision
git ls-files 'oaif/native*' | wc -l; git ls-files 'tools/native*' | wc -l; git ls-files tools | wc -l; git ls-files 'oaif/*.py' | wc -l   # 0 / 22 / 24 / 32 at ff74a03 -- the quarantine, read as a path census
grep -rn CDLL tools --include='*.py' | wc -l                        # 2 real call sites, both named in the A06 row
git tag | grep -cE '^v'                                            # 2 release-shaped tags; 41 was the clone's total then, 48 now
git tag -l | wc -l                                                 # 48 local (41 at 03ff3826) -- clone state, not publication
git tag -l | grep -vc '^archive/'                                  # 5 non-archive tags: 3 markers, v1.0.0, v3.0.0
git ls-remote --tags origin | grep -v '\^{}' | wc -l                # 43 PUBLISHED (measured 2026-12-23, re-measured at ff74a03)
git ls-remote --tags origin | grep -v '\^{}' | grep -c 'refs/tags/archive/'   # 41 under archive/ published
git ls-remote --tags origin | grep -v '\^{}' | grep -c 'refs/tags/v4\.0\.0'   # 0; v3.0.0 control returns 1
gh release list -R zarc-labs/OAIF                                  # exactly one row: v1.0.0
git ls-remote --heads origin                                       # main and pre-main both at c2bd654, which is an ancestor of this tip
git for-each-ref refs/rescue | wc -l                               # 30 recovery refs, none of them a tag
git log --all --diff-filter=A --name-only -- '*.patch' | wc -l      # 0: no patch archive has ever been added
git cat-file -s $(git rev-parse f6dee63^:governance/baseline-3.0.0.json) # 77029
git cat-file -s $(git rev-parse df640e0^:governance/baseline-2.0.0.json) # 34127
grep -rohE "WP-[0-9]{2}" --include=*.md . | sort -u | wc -l         # 31 identifiers named at this tip; 23 at b3ee4be
python -m tools.version_sync --check; echo "rc=$?"                 # rc=0
python -c "import re,pathlib;print(sum(len(re.findall(r'^\s*def\s+(test_[A-Za-z0-9_]+)\s*\(',p.read_text(encoding='utf-8'),re.M)) for p in sorted(pathlib.Path('tests').glob('test_*.py'))))"   # 1056 test methods at the revision this push publishes, 1055 at ff74a03 (1048 at 31e88e3, 1017 at 03ff3826)
python -c "import json,collections;r=json.load(open('governance/completion-register.json',encoding='utf-8'));c=collections.Counter(x for row in r['rows'] for x in row['implementation_location']);print(len(r['rows']),sum(c.values()))"   # 477 rows, 1966 location tokens
gh run view 51259521928 -R zarc-labs/OAIF --log | grep -E "Ran [0-9]+ tests in | OK$" | tail -2
```

One caution that cost a correction: the version_sync line above is not the load-bearing one; the method census is,
and it is the census `tests/test_spec_claims.py` publishes. A plainer `grep` for the text `def test_` over the same
80 modules returns 1,061 at ff74a03 (1,054 at `31e88e3`, 1,023 at `03ff3826`), and the six extras are prose that
quotes the pattern rather than methods discovery collects -- `tests/test_capability_matrix.py:20` and `:56`,
`tests/test_evidence_classes.py:34`, `tests/test_spec_claims.py:235`, and `tests/test_traceability.py:25` and
`:198`; all six still quote it at this tip, which is the point of naming them. Widen that glob to every Python module,
every `*.py` in the tests tree, and the same grep returns 1,069, the further eight being a fixture module that defines methods no loader
collects -- `@identity tests/evidence_class_samples.py` -- so the glob belongs in the command as much as the figure does. The
gate's anchored form, which requires `def`, a `test_` name and an open parenthesis in one line, is the figure this
register states.

## Related

- [`verification.md`](../verification.md) — the per-run ledger this register's verdict citations resolve against.
- [`evidence-retention.md`](../evidence-retention.md) — how long the cited verdict stays retrievable, the dated citation chain, and the §"Prior release freeze manifests, and where their bytes are" disposition A11 asks for.
- [`release-gates.json`](../release-gates.json) — the gate states section 12 may not move.
- [`release-readiness-scaffold.md`](release-readiness-scaffold.md) — the earlier measurement this register is dated against.
- [`wp-accounting-4.0.0.md`](wp-accounting-4.0.0.md) — the 31-identifier accounting A13 names, with the carrier, state, residual and non-claim per row.
- [`owner-decision-request-F-4-implementation.md`](owner-decision-request-F-4-implementation.md) — the four questions A04 and A05 cannot be closed without, filed rather than answered.
- [`dialect4-contract-crosswalk.md`](dialect4-contract-crosswalk.md) — the per-contract A03 evidence, with the counts and the revision it was measured at.
- [`../../conformance/errata.md`](../../conformance/errata.md) — the empty register four tracked documents cite, authored so the pointers resolve; A10's citation residue is stated there and here.
- [`../../docs/release-notes.md`](../../docs/release-notes.md) — what a note about this revision may and may not say.
