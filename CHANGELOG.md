# Changelog

A history of what has actually been published from this repository, and of what has not. Every
statement below is derived from Git objects and hosted records that a reader can re-derive; the
commands are listed at the bottom of this file.

This file records releases and the content waiting to become one. Design rationale belongs in
specification/, decision records in `GOVERNANCE.md`, and the measured position of every open gap
in `docs/known-limitations.md`.

## Conventions

- Release headings use the version string the repository shipped (or did not ship) under, the date
  it was published where a publication exists, and the commit the tag resolves to.
- A heading with no publication date under it names a reference, not a release. Where no GitHub
  Release exists for a version, this file says so instead of implying one.
- Entries describe externally visible change to the contract, the schemas, the tool surface, the
  binding program or the governance records. Regeneration of a derived record is noted as
  regeneration, not as a change of substance.
- No entry in this file names a reviewer, an approver or a sign-off. None is recorded anywhere in
  this repository (see `GOVERNANCE.md`).

## [Unreleased] — the 4.0.0 review candidate

The OAIF 4.0.0 identity exists in committed records and in the package version, **not** in a tag or
a GitHub Release. `oaif/__init__.py:25` reads `__version__ = "4.0.0"`; `git tag -l '*4*'` returns no
release-shaped reference. `governance/release-gates.json:6-7` marks the gate states in that file
`self_attested: true` / `external_pinned_record: false`, and its `status` field reads
`FROZEN_REVIEW_CANDIDATE`. Nothing below was published.

The freeze decision that fixed this candidate is dated 2026-12-19 in
`governance/design-freeze.md:3` and is recorded there as owner-directed and explicitly "not an
approved normative standard or production release".

### Added

- An independent offline contract grammar and its own SDK trees under collection/dialect4/,
  reached by `python collection/dialect4/check_contracts.py` without the historical
  reference validator (`a7c6830`).
- A portable contract-only verification boundary, separating the checks that run from a checkout
  with the authoring dependencies from those that still need a pinned historical source validator
  (`a459c4a`).
- A portable conformance corpus and a Rust representation inside the independent dialect
  (`1595e05` group, `feat(dialect4): add Rust SDK and portable conformance corpus`).
- Unicode code-point cardinality on the independent data declarations, and lower cardinality bounds
  on the offline declarations (`fc1a129`, `5465af5`).
- Measured engineering identifier syntax and uniqueness in the 4.0.0 dialect: a closed vocabulary of
  identifier-syntax classes, an accept/reject corpus, and a field-level mapping over the ordinary
  engineering document schemas, with the equivalence result stated as soundness plus
  completeness-within-declared-caps rather than as language equality (`93f83da`).
- A capability matrix and the gate that derives it, which the semantics specification had cited but
  nothing produced (`7555736`).
- A per-run settled-verdict ledger row and the evidence-retention record that travels inside the CI
  evidence bundle (`9392f44`, `a825917`).
- Portable case exports intended for consumption by external simulation labs (`a81e73e`).

### Changed

- The version authority was moved from 3.0.0 to 4.0.0 across every identity site, in one change
  rather than by scattered edits (`c962627` group,
  `governance: migrate the OAIF version authority from 3.0.0 to 4.0.0`).
- Non-normative reference implementations were isolated under a test-fixtures area, so the study
  suite shares only pure synthetic arithmetic with the historical validator (`c962627`, `a7c6830`).
- Legacy source-validator CI legs now check out an exact pinned revision instead of following a
  moving branch (`ci(collection): pin the legacy source validator checkout`).

### Corrected

Several claims in the committed records were found not to match the tree they describe, and the
records were moved to the measured position rather than the assertion being kept:

- A manifest citation pointed at a file that does not exist, and a specification clause number was
  wrong; both were corrected (`a5c0a4c`).
- SDK `compile_commands` named files the generator does not emit; they now name files it does
  (`833ded3`).
- Two measured claims in the independent-dialect identifier-syntax notes were restated to what the
  measurement shows (`6d67c78`).
- The intake state list and a superseded freeze-record citation were dated and corrected
  (`3eefc2f`).
- Stale citations left by the capability-matrix gate were repaired alongside it (`7555736`).

### Not done in this candidate

- No fully qualified binding exists. All 120 entries in `bindings/catalog.json` remain in the
  qualification backlog; see `docs/known-limitations.md`.
- No register row is qualification-complete. 475 of 476 read `NOT_RUN` at `b3ee4be`, and 476 of 477 at
  the tip this entry lands on, the remaining row reads
  `BLOCKED_EXTERNAL`, and `QUALIFIED` counts 0.
- No rights clearance or independent review is recorded, and nothing of this line is published yet.
  `governance/release-gates.json` reads `rights_clearance: NOT_RECORDED` and `independent_review: NOT_RUN`;
  `release_authorization` reads `GRANTED` since the owner decision of 2026-12-26 at `governance/owner-decisions-2026-12-26.md`, which authorises a `v4.0.0` tag and creates none.
- One gate moved on 2026-12-24: `normative_admission` reads `APPROVED`, by the owner decision recorded at
  `governance/adr/normative-admission-2026-12-24.md` with the `decisions` entry that gate's `planned_method` field prescribes. It admits the
  candidate's specification set and authorises no release.

## [3.0.0] — tagged, never published

Tag object `1ffb4759d2ac4b617117cea832369ca5490dd888`, an annotated tag created 2026-12-22,
resolving to commit `ecc5732910b31f8d948769e92dbae208250ad9d4` (dated 2026-12-21). **No GitHub
Release was created for this version.** The tag exists as a fixed reference point only.

The 3.0.0 line carried the global binding program and the mission section numbering that the
register vocabulary and the conformance kit still cite: `tck/kit.json` names its activity source as
`governance/missions/oaif-3.0.0-global-sdv-mission.md section 18`, and
`governance/completion-register.json` records 476 rows at `b3ee4be` against that section 20 and 21
vocabulary, and 477 at the tip this entry lands on: the extra row is the classification obligation
`OAIF2-106`, added by `5759358` and first carried by a rebuilt register in this wave.
`governance/design-freeze.md` records the 4.0.0 candidate as a clean-sheet review baseline and states
that no legacy support is required; historical API migration and backwards compatibility with the
earlier tree are out of scope (`specification/architecture.md:100`).

## [1.0.0] — 2026-12-18 — the only published release

Tag object `3ddcf0054d429db7dd034725ee8e94c7d607147b`, an annotated tag created 2026-12-18,
resolving to commit `234a1cda7b0d42c626701588124e78bac6c4bc66` (dated 2026-12-18).

Published as a GitHub Release on 2026-12-18, titled **"OAIF interface library 1.0.0 — engineering /
conformance candidate"**, not marked as a prerelease, targeting `234a1cda` directly. It carries
seven assets: `oaif-release-manifest.json`, `oaif-release-manifest.provenance.json`,
`oaif-release-sbom.spdx.json`, `publication-checklist.json`, `publication-checklist-report.json`,
`release-readiness.json` and `SHA256SUMS`.

The release title itself scopes the candidate to engineering and conformance use. The work landed on
the line immediately before it was the P3 remediation wave, whose commits state the position the
release inherited: release claims were scoped rather than widened
(`fix: scope release claims and land the remediation wave green on pre-main`), and cross-language
and binding claims that the evidence did not support were refused rather than documented
(`fix: refuse unearned cross-language and binding claims`), together with repairs to the version
domain (`test: gate the version domain against its own contract`), governance-record truthfulness
(`docs: scope the tag census claims to release-shaped refs and finish record 002`), the status
surface, bindings/SDK, oracle provenance and review coverage (pull requests #184-#190 as recorded in
the merge history).

## References kept instead of releases

`git tag -l` returns 41 references at this revision. 36 of them live under `archive/`, of which 35
match `archive/2026-12-1*/`; they name superseded working heads, pre-restructure snapshots, rescues
and dependency-rebase points rather than releases. Three further non-archive references
(`oaif-3000-merged-46d523c`, `rescue/native-pre-provenance-fix`, `rescue/premerge-422ed0f`) and one
non-tag ref (`refs/archive/freeze-wave2-old-head`, at `3d5248d2`) are recovery markers; none of the four
carries a GitHub Release, and no recovery marker's name contains a published version number. The other
two non-archive tags are `v1.0.0` and `v3.0.0`, which are the published versions themselves and are
described below rather than here. They are enumerated so that a reader who finds them does not read one
as an unreleased version.

Correction, dated 2026-12-23, keeping the superseded wording visible: this section said "Four further
non-archive references" and then named three, and its closing clause about published version numbers
appeared to cover the whole non-archive set. Measured again, `git tag -l | grep -vc '^archive/'` returns
**5**, and the five are the three markers above plus `v1.0.0` and `v3.0.0`. A further 30 refs live under
`refs/rescue/` (`git for-each-ref refs/rescue | wc -l`), none of them a tag, which is why they were
absent from a census taken with `git tag -l`.

Second correction, also dated 2026-12-23, and this one about the qualifier rather than the count. The
sentence above says `git tag -l` returns 41 references "at this revision", and that is not a true thing
to say about a tag list: `git tag -l` does not read the checked-out commit, so no tag census can be
pinned to a revision. The figures on this page are pinned to `b2e702d7` because that is where the
*commit counts* were read, and commit counts genuinely move with the revision; the tag counts moved for
a different reason, which is that the clone changed under them. Both the "41 references" and the "36
under `archive/`" above were **local** measurements of one clone, and this repository's own standard
for a claim about publication state is remote — `governance/verification.md` re-measures a HEAD with
`git ls-remote origin refs/heads/main` rather than inferring publication from a local ref, and the same
standard applies here. A reader who wants the published census has to ask the remote.

Measured 2026-12-23, peeled refs excluded (`git ls-remote --tags origin | grep -v '\^{}'`), against
`zarc-labs/OAIF`: **43 published tags — 41 under `archive/`, and two that are not, `v1.0.0` and
`v3.0.0`**. Of those 41, 7 are `archive/2026-12-23/*`, minted after the paragraph above was written,
which is most of the distance from 36 to 41. In the same clone, `git tag -l` now returns **48**
references — 43 under `archive/`, 5 not — and 43 + 5 = 48 while 41 + 2 = 43 because **five refs are
local-only and have never been pushed**: `archive/2026-12-19/oaif-role-views-my-resolved-merge`,
`archive/superseded-2026-12-19/oaif-pr208-onnx-soname`, `oaif-3000-merged-46d523c`,
`rescue/native-pre-provenance-fix`, `rescue/premerge-422ed0f`. Note what that list contains: the three
recovery markers this section enumerates by name are themselves among the local-only five, so this
page has been describing unpublished refs in the voice of a published census. Nothing exists on the
remote that the local clone lacks (`comm -13` of the two sorted name sets returns no rows). There is no
`v4.0.0` tag in either census — `git ls-remote --tags origin | grep -c 'refs/tags/v4\.0\.0'` returns
`0` where the same form for `v3.0.0` returns `1` — and `gh release list -R zarc-labs/OAIF` still prints
exactly one row, `v1.0.0`. Publishing those five refs, or any `4.0.0` tag, is an owner act and is not
proposed here; the release is a declaration only.

So the sentence a reader should carry from this section is not a single count. It is: **43 published,
48 local, 5 of them local-only, one GitHub Release, no `v4.0.0`** — with the two figures kept apart
because they answer different questions, one about the estate and one about somebody's clone.

Third correction, dated 2026-12-24, and this one about the remote rather than the wording. The census above
is a dated observation of `zarc-labs/OAIF` taken 2026-12-23, and the estate has moved since. Re-measured on
2026-12-24 with the same probe — `git ls-remote --tags origin | grep -v '\^{}'`, peeled refs excluded, which
agrees ref-for-ref with `gh api repos/zarc-labs/OAIF/git/refs/tags --paginate --jq '.[].ref'` — the remote
carries **46 published tags: 43 under `archive/`, one under `rescue/`, and `v1.0.0` and `v3.0.0`**. The
published `archive/` set splits 18 at `archive/2026-12-18/`, 17 at `archive/2026-12-19/`, 7 at
`archive/2026-12-23/` and one at `archive/superseded-2026-12-19/`, which is the whole 43 with none counted
twice. Three of the five refs the paragraph above names as "local-only and have never been pushed" are now
published — `archive/2026-12-19/oaif-role-views-my-resolved-merge`,
`archive/superseded-2026-12-19/oaif-pr208-onnx-soname` and `rescue/native-pre-provenance-fix` — and two
remain local to this clone: `oaif-3000-merged-46d523c` and `rescue/premerge-422ed0f`. Reproduce with
`comm -23 <(git tag -l | sort) <(git ls-remote --tags origin | grep -v '\^{}' | sed 's|.*refs/tags/||' | sort)`
→ those two names, against the empty result of the same command with `comm -13`: the clone is still a
superset of the estate, and 48 against 46 is a gap of two refs rather than five.

So the owner-act sentence above is overtaken by events rather than by argument: publication of those three
refs has happened. This record does not say who pushed them, because nothing in-tree records it, and a
published ref is not a release — none of the three carries a GitHub Release, and `gh release list
-R zarc-labs/OAIF` re-run on 2026-12-24 prints exactly one row, `v1.0.0`. Minting a `4.0.0` tag remains an
owner act and remains undone: `git ls-remote --tags origin | grep -v '\^{}' | grep -c 'refs/tags/v4\.0\.0'`
→ 0 against the same form for `v3.0.0` → 1.

The sibling records that repeat the 2026-12-23 figures — row R2 of `governance/maturity-model.md`, the tag
paragraph of `governance/verification.md`, and the tag row of
`governance/relocation/release-acceptance-matrix-4.0.0.md` — are left as they stand: each is a dated
observation, and this lane read one remote at one moment. A reader who needs the estate's current census
re-runs the probe above rather than trusting any of the four.

Carried sentence, re-derived: **46 published, 48 local, 2 of them local-only, one GitHub Release, no
`v4.0.0`** — the same two questions, with the estate's answer moved by three publications.

The commit counts on this page are equally revision-bound and have moved: read at
`b2e702d79866ad94709fb7c55e52c2c57d22b25c` they were 1,632 on the line and 49 since `ecc57329`; at the
candidate tip `b3ee4be` they are **1,747** and **164** (`git rev-list --count b3ee4be`,
`git log --oneline ecc57329..b3ee4be | wc -l`); and 1,752 with 169 while this entry was written, five
commits past `b3ee4be`. The 49 and 1632 figures are kept above as the values their own revision produced
rather than rewritten, because a count that silently follows the tip is a count nobody can check.

## Re-deriving every figure above

```sh
# PUBLISHED state — ask the remote, and exclude peeled refs. Measured 2026-12-23.
git ls-remote --tags origin | grep -v '\^{}' | wc -l                  # 43 published tags
git ls-remote --tags origin | grep -v '\^{}' | grep -c 'refs/tags/archive/'    # 41 under archive/
git ls-remote --tags origin | grep -v '\^{}' | grep 'refs/tags/archive/2026-12-23/' | wc -l  # 7
git ls-remote --tags origin | grep -v '\^{}' | grep -c 'refs/tags/v4\.0\.0'    # 0: no v4.0.0 tag
git ls-remote --tags origin | grep -v '\^{}' | grep -c 'refs/tags/v3\.0\.0'    # 1 (positive control)
# Re-measured 2026-12-24 from this worktree, after three of the local-only refs were published. The 43/41/7
# figures above are the 2026-12-23 observation and are kept as that day's reading.
git ls-remote --tags origin | grep -v '\^{}' | wc -l                  # 46 published tags
git ls-remote --tags origin | grep -v '\^{}' | grep -c 'refs/tags/archive/'    # 43 under archive/
git ls-remote --tags origin | grep -v '\^{}' | grep -c 'refs/tags/rescue/'     # 1 under rescue/
gh release list -R zarc-labs/OAIF               # exactly one row, v1.0.0 (re-run 2026-12-24)

# CLONE state — these do not depend on the checked-out revision. 48 / 43 / 35 as measured 2026-12-23;
# the same three commands returned 41 / 36 / 35 at b2e702d7, and that earlier pair is the record the
# section above carries rather than being overwritten here.
git tag -l | wc -l                              # 48 local (41 at b2e702d7)
git tag -l 'archive/*' | wc -l                  # 43 local archive (36 at b2e702d7)
git tag -l 'archive/2026-12-1*' | wc -l         # 35, unchanged; 34 of the 35 are published
git tag -l | grep -vc '^archive/'               # 5 non-archive tags: 3 markers, v1.0.0, v3.0.0
git tag -l '*4*' | grep -x 'v4.0.0'             # no match: no 4.0.0 tag exists

# The two censuses, diffed. 2026-12-23 measured 5 local-only and nothing the other way; 2026-12-24 measures
# 2 local-only and still nothing the other way. First list is local-only, second is empty.
git tag -l | sort > /tmp/local.txt
git ls-remote --tags origin | grep -v '\^{}' | sed 's|.*refs/tags/||' | sort > /tmp/pub.txt
comm -23 /tmp/local.txt /tmp/pub.txt            # 2026-12-24: oaif-3000-merged-46d523c, rescue/premerge-422ed0f
comm -13 /tmp/local.txt /tmp/pub.txt            # nothing: the clone is a superset of the estate

git rev-parse v1.0.0 v1.0.0^{commit}            # tag object, then the commit it peels to
git rev-parse v3.0.0 v3.0.0^{commit}
git for-each-ref --format='%(refname:short) %(taggerdate:iso-strict) %(*objectname)' \
    refs/tags/v1.0.0 refs/tags/v3.0.0
git rev-list --count HEAD                       # 1752 while this entry was written; 1632 at b2e702d7
git rev-list --count b3ee4be                    # 1747 at the candidate tip
git log --oneline ecc57329..HEAD | wc -l        # 169; 49 at b2e702d7, 164 at b3ee4be
git for-each-ref refs/rescue | wc -l            # 30 rescue refs, none of them a tag
```

The counts on this page were read at commit `b2e702d79866ad94709fb7c55e52c2c57d22b25c`. A later
revision may disagree, and this file changes only when its own bytes are re-derived from the
revision it describes.
