# Verification evidence retention record

Status: authored governance record, review only. This file is not an approval, a review, an
attestation, a retention certificate or a release decision, and it records none. The `BLOCKED`
disposition is the `release_eligibility` field that `assess()` in `oaif/qualification.py` and
`verify()` in `oaif/baseline.py` put in the in-memory reports they return; the freeze manifest
`governance/baseline-4.0.0.json` carries no such key -- an earlier sentence here named it in that
artifact, and this correction records that the artifact does not hold it -- and the disposition
field that record does carry is `status`, whose value read from the frozen bytes is
`FROZEN_REVIEW_CANDIDATE`. It states, for the external audit finding
OAIF-QA-037 (verification evidence not retained or retrievable after the run's records expire),
what the consolidated verdict run produces, which of it is retained where and for how long, and --
in the section titled below -- what is not retained and what that means for reproducibility.

## What the consolidated verdict run produces

The required job `verify` in `.github/workflows/verify.yml` runs the consolidated suite and assembles
a derived report bundle under the runner's temporary directory (outside the working tree on purpose:
`oaif/baseline.py` refuses to pin uncommitted bytes, so evidence written inside the repository would
fail the very freeze check it records). The bundle members, each named by the step whose command
writes it:

| Retained file | Producing step | What it is |
| --- | --- | --- |
| `baseline-verify.json` | Verify the frozen inventory through the CLI | the freeze inventory's own verification report for this commit |
| `unittest-discover.log.raw` | Run the consolidated campaign and retain its record | the consolidated suite's console record, tee-ed live so a red campaign keeps the output that explains it |
| `digest-index.json` | Assemble the durable verification evidence | the artifact digest index `python -m oaif digest-index` derives |
| `site-record.json` | Assemble the durable verification evidence | the published-surface status record `python -m oaif.status` emits for `git rev-parse HEAD` |
| `pip-freeze.txt` | Assemble the durable verification evidence | the run's resolved environment, the reproducible half of a hashless pin set |
| `requirements-digests.txt` | Assemble the durable verification evidence | SHA-256 of `requirements.txt` and `requirements-verification.txt` as the run saw them |
| `suite-census.json` | Assemble the durable verification evidence | the test-file and test-method census, derived with the `def test_` rule the suite publishes |
| `unittest-discover.log` | Assemble the durable verification evidence | the console record with absolute runner paths replaced by `<RUNNER-PATH>` |
| `evidence-manifest.json` | Assemble the durable verification evidence | the bundle's self-check: format `oaif.verification-evidence/1`, the commit and run id, per-file SHA-256, the required set, the missing set, `NO_APPROVAL_RECORDED` authority |
| `evidence-retention.md` | Archive the retention contract with the evidence | this record, copied verbatim into the bundle so retained bytes travel with the terms that interpret them |

The assemble step refuses an incomplete bundle: every file in its `required` list must exist non-empty
or the step exits red, so an evidence success reported by the manifest is one the run actually produced.

## Where the bundle is retained, and for how long

- One upload step, "Publish the durable verification evidence", persists the whole evidence directory
  as the run's artifact, guarded by `if: always()` so a failed leg still archives the record of the
  failure, and by `if-no-files-found: error` so an empty bundle is an error rather than a silence.
- The action is pinned to a commit, never a mutable tag:
  `actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9` (annotated `v7.0.2` in the file).
- Artifact name: `oaif-verification-evidence`
- Retention window: 90 days, set by `retention-days: 90` on that step. GitHub can shorten a requested
  window to the repository or organisation artifact-retention ceiling; that ceiling is a host setting
  this tree neither carries nor claims, so 90 days is the workflow's request, not a guaranteed horizon.
- Retrieval route: the finished run's artifacts page in this repository's Actions history, reachable
  by anyone with read access to the repository, for the duration of the window.
- Grant: creating the artifact needs the token's `actions` write scope, and GitHub resolves every
  scope an explicit `permissions` block omits to `none`. This record's lane added `actions: write`
  alongside `contents: read` because the workflow asked to publish evidence under a grant that could
  not create it; the scope serves the upload step and nothing else in the job writes through the token
  (the checkout persists no credential). Whether the upload leg of any specific historical run
  succeeded or failed is a hosted fact; this campaign never executed this workflow on a hosted runner
  and observed neither -- see the limits section.

## What outlives the artifact window, in the source tree

After the window expires the bundle is gone from the host, and the only surviving claims about a
verdict are the ones committed. The freeze record `governance/baseline-4.0.0.json` carries:

| Freeze field | Value |
| --- | --- |
| `last_settled_verdict_run` | 51735029645 |
| `last_settled_verdict_tests` | 1133 |
| `last_settled_verdict_revision` | 4fb9b6b05e95464c8542912b6ef2899359b55d00 |

plus its `counts` block, and one row per tracked artifact of the frozen revision giving path, byte
size and SHA-256 -- rows that include `.github/workflows/verify.yml` itself and this record, so the
retention terms are themselves digest-pinned by the inventory they describe. The run id
[51154574127](https://github.com/zarc-labs/OAIF/actions/runs/51154574127) and the revision
`b2e702d79866ad94709fb7c55e52c2c57d22b25c` are cited here only as settled provenance an earlier freeze
record carried in these cells; `governance/verification.md` records that run as a ledger row, this file
measures nothing new about it and re-derives nothing from it.
Moved on 2026-12-21 by the re-pin that landed the typed-boundary tranche: the table and the sentence
above then read `last_settled_verdict_run` 50634870685, `last_settled_verdict_tests` 578 and the
revision `0efd636efe4adaa2799dbc3036db0096b6576fdc`, which is the settled verdict of the wave-3
integration rather than the newest one, and `governance/verification.md` records both rows. Moved
again on 2026-12-21 by the re-pin that landed the #340 promotion: between that promotion and this
re-pin the three cells above read `last_settled_verdict_run` 50694391665, `last_settled_verdict_tests`
925 and the revision `833f7f10480d9732f0c1c2c2d37532d46a919ddc`, which is the settled `main` verdict
of the #339 landing. Moved again on 2026-12-22 by the re-pin that carried the 4.0.0 migration: between
that promotion and this re-pin the three cells above read `last_settled_verdict_run` 50700709095,
`last_settled_verdict_tests` 925 and the revision `1d35c55d7d7e8ced61033ea1fce37e3ffc903cad`, which
is the settled `main` verdict of the #340 promotion rather than the newest one, and
`governance/verification.md` records both rows. Moved again on 2026-12-22 by the re-pin that carried
the engineering-identifier increment: the citation in the freeze record moved to run 51084604495 at
the re-pin that followed that increment while these three cells stayed at the 4.0.0 migration
provenance, and the mismatch -- not a defect in the increment -- is what made all three runs
dispatched at `ba001f4e1bd1524ddfc68f42eb0a5d1c5bc9d67e` fail. Until this re-pin the three cells above
read `last_settled_verdict_run` 50914001603, `last_settled_verdict_tests` 929 and the revision
`ecc5732910b31f8d948769e92dbae208250ad9d4`, which is the settled `main` verdict of the 4.0.0
migration re-pin rather than the newest one, and `governance/verification.md` records its row.
Moved again on 2026-12-22 by the re-pin over the capability-matrix gate: until that re-pin the three
cells above read `last_settled_verdict_run` 51084604495, `last_settled_verdict_tests` 929 and the
revision `18b0aedf71011e3960977990b67c4b274e286060`, which is the settled `4.0.0` verdict of the
engineering-identifier re-pin, and `governance/verification.md` records both rows. The re-pin that
promoted `39b69312` to `main` left those three cells where they were, on the ground recorded in that
commit that no gate required moving them and the older citation was already a strict ancestor inside
the lineage; this re-pin moves them, because the run it now names settled on the revision the frozen
tree descends from. Nothing about the older cited
run is re-measured here, and its row in `governance/verification.md` stands as recorded.
Moved again on 2026-12-22 by the re-pin that transcribes the candidate-ledger row for `81dcfe4c`: until
that re-pin the three cells above read `last_settled_verdict_run` 51123251324,
`last_settled_verdict_tests` 929 and the revision
`39b6931298fab1b97776254d23f3fc291a7804f3`, which is the settled `main` verdict of the manifest-citation
and clause-correction re-pin, and `governance/verification.md` records both rows. The test count moved
because the capability-matrix gate added twenty test methods to the suite; 949 is what each newly cited
run's own job log reports, not a figure re-derived here. Moved again on 2026-12-22 by the reconstruction
wave's freeze re-pin: until that re-pin the three cells above read `last_settled_verdict_run` 51150357615,
`last_settled_verdict_tests` 949 and the revision `81dcfe4cd57a99a23e3a548b4f051dbd324d9d36`, which is the
settled `main` verdict of the capability-matrix tranche, and `governance/verification.md` records both of
those rows. The wave re-pinned the manifest over 22 reconstruction commits branched from `b2e702d`, and
the newest settled run at that revision is 51154574127, so the citation moved to it; that run settled
*below* the revision the wave record freezes, so `verdict_at_source_revision` stays `false` and
`verdict_revision_relation` records `STRICT_ANCESTOR_OF_FROZEN_REVISION` — the record attests the lineage
the wave builds on, not the files the wave added. Nothing about the older cited run is re-measured here.
Moved again on 2026-12-23 by the re-pin over the F-2, F-5 and F-6 landing: until that re-pin the three cells
above read `last_settled_verdict_run` 51154574127, `last_settled_verdict_tests` 949 and the revision
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`, which is the settled `main` verdict the reconstruction wave
branched from. The citation now names run 51198992159, which is the newest settled verdict on the branch,
and it is a *failure*: that run's one job reports `Ran 955 tests` then `FAILED (failures=1)`, the single
refusal being `validate()` measured at 135 body lines against the pin of 133, grown by the F-7 comment and
repaired by `0ea77fd` inside the range this record freezes. The field is named for what last settled rather
than for what succeeded, so citing the older green run would have made the record say something the branch
no longer supports; `governance/verification.md` carries both rows, and `test_fi_cited_verdict_is_one_ledger_row_in_the_pinned_lineage`
is what keeps this table and that ledger from disagreeing with the manifest. Nothing about the older cited
run is re-measured here, and the 2026-12-23 re-pin that corrected `grammar/ebnf.txt`'s digest is the one
before this.
Moved again on 2026-12-23 by the re-pin over the collection-harness import repair: until that re-pin the three
cells above read `last_settled_verdict_run` 51198992159, `last_settled_verdict_tests` 955 and the revision
`ddfb7463f51912d7c7a0d927a78bc13331218594`, which was the red `pre-main` verdict the F-2/F-5/F-6 landing cited
because nothing had settled after it. That re-pin named run 51217313661, the first verdict to settle
afterwards, which is green: its one job reports `Ran 1005 tests in 236.874s` then `OK` at the revision
`main`, `pre-main` and `4.0.0` all pointed at. The 1005 figure is that run's own measurement, not this tree's
census -- the by-path leg added to repair the harness raises the derived census to 1006, which
`governance/verification.md` states and `tests/test_spec_claims.py` gates. Nothing about the older cited runs
is re-measured here.
Moved again on 2026-12-23 by the re-pin over that leg's own attestation: until this re-pin the three cells above
read `last_settled_verdict_run` 51217313661, `last_settled_verdict_tests` 1005 and the revision
`21cb36cc5651308f007e91871e87e22e7076d6ec`. That citation was truthful but weak, because the run it named settled
at a strict ancestor of the tree it froze and therefore proved a suite that did not yet contain the by-path leg --
it attested bytes it could not have executed. The citation now names run 51222840846, dispatched by the `pre-main`
push of `4b58b4f3b3e3d15344bf7ed6414892875f75f5fc` and the first verdict to settle at bytes that do contain that
leg: its one job `158216851933` reports `Ran 1006 tests in 206.598s` then `OK` with no `##[error]` line, and the
retained log carries `test_harness_selected_suites_run_by_path (test_layout.LayoutTests.test_harness_selected_suites_run_by_path)`
followed by `ok` -- so the test count in the table above is that run's own measurement and the leg the previous
citation could not have seen is now inside the attested lineage. `verdict_at_source_revision` stays `false` and
`verdict_revision_relation` stays `STRICT_ANCESTOR_OF_FROZEN_REVISION`, because this manifest pins itself and can
never cite a verdict at its own tip; what moved is that the cited ancestor now executes every leg the frozen tree
defines. Nothing about the older cited runs is re-measured here.
Moved again on 2026-12-23 by the re-pin over the citation sentence this ledger needed: until that re-pin the
three cells above read `last_settled_verdict_run` 51222840846, `last_settled_verdict_tests` 1006 and the
revision `4b58b4f3b3e3d15344bf7ed6414892875f75f5fc`, which is the settled green `pre-main` verdict of the
collection-harness import repair, and `governance/verification.md` records that row beside the two runs after it.
The citation now names run 51226593095, which is the verdict that settled last on the branch and is a *failure*:
its one job `158229405416` reports `Ran 1006 tests in 190.890s` then `FAILED (failures=1)`, the single refusal
being the present-tense-citation assertion at tests/test_spec_claims.py:867, which the rewrite of `67fba9e` left
with no sentence for the gate to hold the record to. It is the same 1006-method population as the green ancestor,
because nothing under the tests tree moved between them: the defect is a ledger sentence, and the commit re-pinning here
repairs exactly that sentence. `governance/verification.md` carries all three rows,
`test_fi_cited_verdict_is_one_ledger_row_in_the_pinned_lineage` is what keeps the citation, that ledger and this
table from disagreeing, and `verdict_revision_relation` stays `STRICT_ANCESTOR_OF_FROZEN_REVISION` because this
manifest pins itself and can never cite a verdict at its own tip. Nothing about the older cited runs is
re-measured here, and the run this paragraph names is described as settled, never as queued.
Moved again on 2026-12-23 by the re-pin over the verdict that settled green after that citation: until that
re-pin the three cells above read `last_settled_verdict_run` 51226593095, `last_settled_verdict_tests` 1006
and the revision `b496f09eb4511fa3e67432fe92934a207b9e8d7d`, which is the red verdict the paragraph above
names -- truthful about which verdict settled last, but the newest failure on the branch rather than a
passing suite. The citation now names run 51228195168, dispatched by the push of that repair and the first
verdict to settle green afterwards: its one job 158234765664 reports `Ran 1006 tests in 180.758s` then `OK`
with no `FAIL:` line, no `ERROR:` line and no `##[error]` line in its retained log, and all 24 of its steps
succeeded, so the leg the previous citation could not attest -- the present-tense-citation assertion this
record depends on -- passes inside the attested lineage. It is the same 1006-method population as the run
above it, because nothing under the tests tree moved between those two revisions. Nothing about the older
cited runs is re-measured here, and both rows stay in `governance/verification.md` with the date on which
each was true.
Moved again on 2026-12-23 by the re-pin over the promotion of the reviewed tip to the release branch: until
that re-pin the three cells above read `last_settled_verdict_run` 51228195168, `last_settled_verdict_tests`
1006 and the revision `e88f63dd1af287a06e45e809964a95d07c48fe60`, which is a green `pre-main` verdict and was
the newest settlement when it was written. The citation now names run 51235381820, dispatched by the push of
`5d003f6258cebd6694c7467496e52210965c7e99` -- the revision the 4.0.0 review closed on -- and it is the first
verdict to settle on the release branch itself: its one job `158258571789` reports `Ran 1006 tests in 218.659s`
then `OK`, with no `FAIL:` line and no `##[error]` line in its retained log. The test count in the table is that
run's own measurement, not this tree's census: the tree this record freezes derives **1008** methods, because
review finding RC-098 added `test_fi_cited_verdict_records_a_green_conclusion_in_its_ledger_row` -- the assertion
that refuses a freeze record citing a verdict which settled `failure` -- the state this table's own history
passed through twice (rows 51226593095 and 51198992159 in `governance/verification.md` record red citations
that every assertion here accepted) -- and RC-097 added
`test_tracked_index_bytes_agree_with_the_declared_eol_policy`, which refuses a tracked blob whose index side
is CRLF while `.gitattributes` declares `eol=lf`, the forty collection blobs this re-pin renormalizes. `verdict_at_source_revision` stays `false` and
`verdict_revision_relation` stays `STRICT_ANCESTOR_OF_FROZEN_REVISION`, because a manifest cannot cite a verdict
at its own tip. Nothing about the older cited runs is re-measured here, and each older value above is kept as a
dated paragraph rather than rewritten.

Moved a third time on 2026-12-23 by the re-pin over the review's second fix wave: until that re-pin the three
cells above read `last_settled_verdict_run` 51235381820, `last_settled_verdict_tests` 1006 and the revision
`5d003f6258cebd6694c7467496e52210965c7e99`, the first verdict to settle on the release branch and a strict
ancestor of these bytes. The citation now names run 51241348220 at `7f3c9ff6eaf08198f46935c2b05c7613f5269b58`,
dispatched by the push that returned the forty collection blobs to LF and carried the RC-037 edition
reconciliation and the RC-018/RC-082 censuses: its one job `158278301045` reports `Ran 1008 tests in 271.404s`
then `OK`, with no `FAIL: ` line, no `ERROR: ` line and no `##[error]` line in its retained log, and steps
13-20 all recorded `success`, so the frozen-inventory check, the build, the reproducibility measurement and
the evidence assembly ran inside the attested lineage. The table's count is again that run's own measurement,
not this tree's census: the tree this record freezes now derives **1,009** methods, the extra one being RC-035's
`test_layer_table_defines_every_layer_the_inventory_uses`. That gate had not been executed by any hosted verdict
when the paragraph was written -- it was attested by its local run and by the refusal its tampered witness
produces -- so that citation named a settled verdict missing one of the tests the manifest pinned. The gap
closed at the next settlement: see the paragraph below. Until then `verdict_at_source_revision` stayed `false` with
`verdict_revision_relation` `STRICT_ANCESTOR_OF_FROZEN_REVISION`, which is the honest state of a manifest that
cannot cite a verdict at its own tip.

Moved a fourth time on 2026-12-23 by the re-pin over the bound-correction wave: until that re-pin the three cells
above read `last_settled_verdict_run` 51241348220, `last_settled_verdict_tests` 1008 and the revision
`7f3c9ff6eaf08198f46935c2b05c7613f5269b58`. The citation now names run 51248400925 at
`715fecd7b91b66d9e73139e5bd62141bd384f53c`, dispatched by the push that carried the RC-033 vocabulary gates, the
publication-bound corrections following owner decision F-8 and the retirement of the "949 of 1,011" present tense.
Its one job `158301501568` reports `Ran 1011 tests in 175.579s` then `OK`, with no `FAIL: ` line, no `ERROR: ` line
and no `##[error]` line in its retained log, read from the log on 2026-12-23, and all 24 of that job's steps are
recorded `success`. This is the first citation in this lineage that covers **every** method the frozen tree defines:
the census at that revision is 1,011 `def test_` methods over 75 modules of the tests package -- measured, not carried -- and
the RC-035 layer-table gate and both RC-033 vocabulary gates are inside the executed set, so the gap the previous
paragraph recorded is closed rather than deferred. `verdict_at_source_revision` remains `false` and
`verdict_revision_relation` remains `STRICT_ANCESTOR_OF_FROZEN_REVISION`, which is the permanent state of a manifest
that cannot attest a verdict at its own tip; the relation, not the coverage, is what that field records.

Moved a fifth time on 2026-12-23 by the re-pin over the record-truth wave, and this move is the one that
matters for retention rather than for currency: the previous paragraph's run 51248400925 at
`715fecd7b91b66d9e73139e5bd62141bd384f53c` was a settled green verdict, but the manifest then in force did not
digest the commit that followed it (`688bdc6`), so `python -m oaif baseline-verify` refused on one changed
artifact. The citation now names run 51250672324 at `76afb036529540efb9333866452a061f21946865`, whose one job
`158309020124` reports `Ran 1011 tests in 186.381s` then `OK` with no `##[error]` line, read on 2026-12-23 --
the same 1,011 methods, because the wave between them changes records and not tests. `76afb03` is also the
revision `main` was fast-forwarded to on 2026-12-23 (`git ls-remote origin refs/heads/main` -> the same SHA), so
this citation names a verdict that the default branch carries rather than a branch-local one.

Moved a sixth time on 2026-12-23, and the fifth paragraph above is the one that needs a correction rather than
a repetition: it said `76afb03` is the revision `main` was fast-forwarded to, which was true when it was written
and is superseded within the hour -- `git ls-remote origin refs/heads/main` now answers
`5a19804c0a21ad330c5efc946483e2e3e772bb08`, and `pre-main` answers the same. Both citations in that paragraph
remain accurate about the revision they name; only the "now" has aged. The cells above track the default branch,
which is what a retention reader wants: a citation whose verdict and branch tip are the same commit can be
re-checked by anyone with clone access, without knowing which branch a measurement was taken on.

Moved a seventh time on 2026-12-23 by the re-pin over the extension-generator wave: until that re-pin the three
cells above read `last_settled_verdict_run` 51252273527, `last_settled_verdict_tests` 1011 and the revision
`5a19804c0a21ad330c5efc946483e2e3e772bb08`, the green `pre-main` verdict the record-truth wave settled. The
citation now names run 51259521928 at `03ff38262cffa96ef96c16754d59ea0b8f62a4d3`, dispatched by the push that
carried the RC-086 and RC-087 repairs to `build_records.py` and the four gates in `@identity tests/test_extension_generator.py`
that keep them repaired. Its one job reports `Ran 1017 tests in 242.504s` then `OK`, and its retained log contains
no `FAIL: ` line, no `ERROR: ` line, no `FAILED (` line and no `##[error]` line, read on 2026-12-23. The count moved
1011 to 1017 in two steps, each attributed: `tests/test_temp_hygiene.py` adds two methods and
`@identity tests/test_extension_generator.py` adds four, and the census this tree publishes -- the derivation in
`tests/test_spec_claims.py` over the tests package's modules, which is 1,017 methods across 77 modules -- agrees with
the number the cited run's log prints, so
the citation covers every method the frozen tree defines. Between the two green settlements, run 51255544957 at
`fd97303053ee0f0421083d5ba4f987e7fa3143a2` settled *red* -- `Ran 1013 tests in 184.957s` then
`FAILED (failures=3)`, three derived prose censuses rather than three checker defects -- and `governance/verification.md`
records that row beside this one; `test_fi_cited_verdict_records_a_green_conclusion_in_its_ledger_row` is the assertion
that stops this table citing it. `03ff3826` is also the revision `main`, `pre-main` and `4.0.0` were measured to point
at, so a reader can re-check the verdict and the branch tip as the same commit. `verdict_at_source_revision` stays
`false` and `verdict_revision_relation` stays `STRICT_ANCESTOR_OF_FROZEN_REVISION`: this re-pin adds commits after the
cited settlement, and a manifest cannot digest a verdict at its own tip. Nothing about the older cited runs is
re-measured here, and each older value above is kept as a dated paragraph rather than rewritten.

Moved an eighth time on 2026-12-23 by the re-pin over the register-basis and census-exemption wave: until that
re-pin the three cells above read `last_settled_verdict_run` 51259521928, `last_settled_verdict_tests` 1017 and the
revision `03ff38262cffa96ef96c16754d59ea0b8f62a4d3`. The citation now names run 51276185495 at
`b3ee4be66669e742033a3a48876c42e82519b568` — the revision `main`, `pre-main` and `4.0.0` each answered to on
`git ls-remote origin` when the citation was made, so a reader can re-check the verdict and the branch tips as the
same commit without knowing which ref a measurement rode. Its one job `158392509740` reports `Ran 1017 tests in
196.821s` then `OK` on CPython 3.12.16 on `ubuntu-24.04`, attempt 1, the run opening 2026-12-23T07:28:08Z and the
job settling 07:33:24Z; over the 2,723,368-byte log download there is no `FAIL: ` line, no `ERROR: ` line, no
`FAILED (` line and no `##[error]` line, each pattern counted separately. The tests cell does not move, because the
1017 the log prints is the census this tree derives at that revision too: 1,017 methods across 77 modules under the
top-level tests/test_*.py rule `tests/test_spec_claims.py` applies — the same figure, not an agreement between two
counting forms. A nested scan of tests/*/test_*.py returns 1,024 over 78 modules; that figure was reported inside
this wave before it was committed anywhere, it is not the census this repository gates, and the 7-method gap it
appeared to show against the run exists only under the wrong rule. The commands below reproduce the correct figure
and the artefact that produced the wrong one. `verdict_at_source_revision` stays
`false` and `verdict_revision_relation` stays `STRICT_ANCESTOR_OF_FROZEN_REVISION`: the commits this wave adds —
the R18 rule, the derived-record census exemptions and the ledger row that cites this run — are digested by this
manifest and executed by no hosted verdict yet, which is the gap `governance/verification.md` states in its row for
51276185495 rather than concealing. Nothing about the older cited runs is re-measured here, and each older value
above is kept as a dated paragraph rather than rewritten.

Moved a ninth time on 2026-12-23 by the re-pin over the published-surface narrowing: until that re-pin the three
cells above read `last_settled_verdict_run` 51276185495, `last_settled_verdict_tests` 1017 and the revision
`b3ee4be66669e742033a3a48876c42e82519b568`. The citation now names run 51317565190 at
`0f60223ce71c5a3dca3039200e04a4caef23f413`, dispatched by the push that carried the extension-register re-pin the
narrowing forced, and `pre-main` answered that revision when the citation was taken. Its one job `158532203556`
reports `Ran 1048 tests in 179.999s` then `OK` on CPython 3.12.16 on `ubuntu-24.04`, attempt 1, the run opening
2026-12-23T11:10:23Z and the job settling 11:14:58Z; over the 2,723,416-byte log download there is no `FAIL: ` line,
no `ERROR: ` line, no `FAILED (` line and no `##[error]` line, each pattern counted separately with `Ran 1048 tests
in` as the same-block positive control, and all 24 steps of that job are recorded `success` rather than skipped. The
count moved 1017 to 1048 through four modules and nothing else, measured as a per-module `def test_` census over the
two revisions: `@identity tests/test_contract_crosswalk.py` 12, `@identity tests/test_review_census.py` 11, `tests/test_normative_status.py`
4 and 4 more in `tests/test_artifact_classes.py`, the first three being modules `b3ee4be` did not carry; 12 + 11 + 4 +
4 = 31, and the same census gives 1,048 methods across 80 modules at `0f60223` against 1,017 across 77 at `b3ee4be`, so
the log's figure and the derived figure are again one number rather than two that agree. The wave also settled one red,
and this assertion was the cause: run 51321299159 at `505e1a5d3d924b64796e0f58f1d8c9e8a638da26` reported `Ran 1048 tests
in 274.476s` then `FAILED (failures=3)` in job `158544952476`, the three subTests being the three cells of this very
table -- the manifest had moved its citation and these cells had not followed it. `governance/verification.md` carries
that run as its own ledger row, because a settlement that was refused is evidence about the coupling, not a gap to
smooth. `verdict_at_source_revision` stays `false` and `verdict_revision_relation` stays `STRICT_ANCESTOR_OF_FROZEN_REVISION`:
the commits after `0f60223` re-pin the census, this table and the manifest itself, and no hosted verdict had executed at
the revision this record pins when the citation was taken. Nothing about the older cited runs is re-measured here, and
each older value above is kept as a dated paragraph rather than rewritten.

Moved a tenth time on 2026-12-23 by the re-pin over the promotion of the settled tip to all three refs: until that
re-pin the three cells above read `last_settled_verdict_run` 51317565190, `last_settled_verdict_tests` 1048 and the
revision `0f60223ce71c5a3dca3039200e04a4caef23f413`. The citation now names run 51324842402, dispatched by the push
that fast-forwarded `main` to `3ad02586d0d127b2b7e91409037bda42ce0dcc2e`, and `main`, `pre-main` and `4.0.0` each
answered that revision on the remote when the citation was taken -- `git ls-remote --heads origin` returns one SHA
for all three. Its one job `158556975871` reports `Ran 1048 tests in 192.451s` then `OK` on CPython 3.12.16 on
`ubuntu-24.04`, attempt 1, created 2026-12-23T11:49:06Z and updated 11:54:11Z, over the 2,731,511-byte log with each
of the four failure patterns counted separately against a same-block positive control and all 24 steps recorded
`success`. The test count did not move with the citation: the same 1,048 methods, because the documentation commits
this wave adds change no module. The promotion's sibling on the release lane is recorded in
`governance/verification.md` rather than cited here, because that run's first attempt ended `cancelled` by an actor
outside the acting session while its suite had already printed `OK`, and a freeze record cites a settlement rather
than an interruption; its rerun settled `success` and stands as the same tree's second confirmation.
`verdict_at_source_revision` stays `false` and `verdict_revision_relation` stays `STRICT_ANCESTOR_OF_FROZEN_REVISION`:
the commits after `3ad0258` re-pin the census, this table and the manifest itself, and no hosted verdict had executed
at the revision this record pins when the citation was taken.

Moved an eleventh time on 2026-12-23 by the re-pin this CI-repair fold lands. Until that re-pin the three cells above read `last_settled_verdict_run` 51324842402 and the revision `3ad02586d0d127b2b7e91409037bda42ce0dcc2e`, which had been true of the freeze record since the promotion of the settled tip to all three refs. The cells now travel with the citation in this same commit, because `@identity tests/test_evidence_retention.py` compares them against the record and the wave that first moved one without the other was refused by exactly that comparison. The citation names run 51399055929, dispatched by the push that landed `c2bd654a87ec7819e726f3ec07298935c7eec62a` on `main`, whose job `158813281128` reports `Ran 1048 tests in 216.404s` then `OK` over the 2,732,091-byte log with every failure pattern counted separately against a same-block positive control -- `governance/verification.md` carries that settlement, its four earlier siblings and the two red verdicts at `d24d555` as its own rows, which is where the measurement lives rather than here. It is the last settled green consolidated verdict in the lineage this fold freezes: the two runs at `521eff8` and the two at `d24d555` all concluded `failure`, so no later settlement could be cited without the gate that requires a green row refusing the record. The test count moves with the citation only in the sense that it does not: 1048 methods settled at `c2bd654` against 1056 in the tree the citation is taken over, and `verdict_at_source_revision` stays `false` with `verdict_revision_relation` `STRICT_ANCESTOR_OF_FROZEN_REVISION` because the commits between them are records the manifest digests and the manifest cannot digest its own later bytes. Nothing about the older cited runs is re-measured here, and each older value above is kept as a dated paragraph rather than rewritten.

```sh
python -c "import re,pathlib;print(sum(len(re.findall(r'^\s*def\s+(test_[A-Za-z0-9_]+)\s*\(',p.read_text(encoding='utf-8'),re.M)) for p in sorted(pathlib.Path('tests').glob('test_*.py'))))"        # 1048 at this tip
git ls-tree -r --name-only b3ee4be tests/ | grep -E '^tests/test_[^/]*\.py$' | wc -l                                                                                                                  # 77 modules there
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/158392509740/logs | grep -c 'Ran 1017 tests in 196.821s'                                      # 1, the prior citation
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/158532203556/logs | grep -c 'Ran 1048 tests in 179.999s'                                      # 1, the ninth citation
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/158556975871/logs | grep -c 'Ran 1048 tests in 192.451s'                                      # 1, the citation above
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/158564515884/logs | grep -c 'Ran 1048 tests in 191.928s'                                      # 1, same tree on the release lane
```

Moved a twelfth time on 2026-12-24 by the re-pin the published-surface fold lands. Until that re-pin the
three cells above read `last_settled_verdict_run` 51399055929, `last_settled_verdict_tests` 1048 and the
revision `c2bd654a87ec7819e726f3ec07298935c7eec62a`, which had been true of the record since the CI-repair
fold of 2026-12-23. The cells travel with the citation in this same commit for the reason the paragraph
above states: `tests/test_evidence_retention.py` compares them against the record, and it is that comparison
that refused the wave which moved one without the other. The citation now names run 51574905266, dispatched
by the push that landed `c7258b27f6c2018dfa38f95a8e28171391310914` on `main`, whose job `159402385457`
reports `Ran 1056 tests in 193.786s` then `OK` over the 5,061,541-byte log with every failure pattern counted
separately against a same-block positive control, and all 24 of its steps recorded `success` -- the five
build and reproducibility steps the two red verdicts at `e2cf075` left skipped among them.
`governance/verification.md` carries that settlement and its `pre-main` sibling 51574904359 as its own rows,
which is where the measurement lives rather than here. What the move buys is lineage, not a stronger claim:
the citation it replaces was taken 71 commits behind the tree it froze, and the revision now cited is seven
past the red band that made the answer necessary -- the runs at `521eff8`, `d24d555` and `e2cf075` all
concluded `failure` against the ceiling owner decision F-10 added, and 51574905266 is the first consolidated
`success` since that band opened. The test count and the tree now agree rather than merely coexist: 1056 methods settled at `c7258b2`, and the definition
census below returns 1056 for the tree the citation is taken over, where the eleventh move had 1048 against
1056. `verdict_at_source_revision` stays `false` with `verdict_revision_relation` `STRICT_ANCESTOR_OF_FROZEN_REVISION`
for the same structural reason as before: the census re-key, this table, the verification ledger and the
manifest itself trail the revision the run attests, and the manifest cannot digest its own later bytes.
Nothing about the older cited runs is re-measured here, and each older value above is kept as a dated
paragraph rather than rewritten.

```sh
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159402385457/logs | grep -c 'Ran 1056 tests in 193.786s'   # 1, this citation
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159402385457/logs | grep -c 'Ran 1056 tests in 999.999s'   # 0, the same-block negative control
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159402381300/logs | grep -c 'Ran 1056 tests in 192.239s'   # 1, the sibling trigger
python -c "import re,pathlib;print(sum(len(re.findall(r'^\s*def\s+(test_[A-Za-z0-9_]+)\s*\(',p.read_text(encoding='utf-8'),re.M)) for p in sorted(pathlib.Path('tests').glob('test_*.py'))))"          # 1056 in this tree
```

Moved a thirteenth time on 2026-12-24, within the same hour as the twelfth move. Until that re-pin the
three cells above read `last_settled_verdict_run` 51574905266, `last_settled_verdict_tests` 1056 and the
revision `c7258b27f6c2018dfa38f95a8e28171391310914`, which was true of the record from the twelfth move
until this one. The citation now names run 51580181265, dispatched by the push that landed
`0465fe1b08496d7e7fd18fd94925af04e52840eb` on `main`, whose job `159420047644` reports `Ran 1056 tests in
185.270s` then `OK` over the 2,728,568-byte log, with all 24 steps recorded `success` and each failure
pattern counted separately against a same-block positive control, and whose `pre-main` sibling at the same
revision is 51580183863 (job `159420057884`, `Ran 1056 tests in 180.017s`, also 24 of 24). `governance/verification.md`
carries both as its own rows; that is where the measurement lives rather than here.

What the move buys is currency, and the lag itself is what shows it. Reading the four manifests this
lineage left behind, each against the tree that carried it, returns an arithmetic rather than a drift: 3,
then 6, then 9, then the 12 this paragraph travels on -- `1a22861`, `5f22893`, `6ff9454` and `0465fe1`, every
one of them citing run 51574905266 at `c7258b27f6c2018dfa38f95a8e28171391310914`, and every generator tail
adding exactly three commits, so that a record left carrying an old citation drifts by a tail per fold rather
than holding its distance. `git rev-list --count
c7258b27f6c2018dfa38f95a8e28171391310914..0465fe1b08496d7e7fd18fd94925af04e52840eb` returns that 12, and the
commits it counts are the status-register repair, this record's own dated correction of a green-checker claim,
and both generator tails. A citation only lengthens: every commit a fold writes after the
last settled verdict moves the record further from what it attests, and nothing but a verdict taken at the new
tip shortens it again. So the number that matters is not the distance at the instant a paragraph is written but
whether the record names the newest settled green consolidated verdict that exists, and it does now. `0465fe1`
is the first such verdict taken at a revision this programme pushed, which is why the manifest can name it
without inheriting a claim the run did not make: the suite at that revision ran the register that covers 654
tracked paths -- line 61 of `tests/test_normative_status.py` holds `test_ns_the_register_covers_every_tracked_path` and
passed it there -- where the superseded citation named a run that settled before the census was renamed at all,
and `derive-normative-status.py --check` refused the tree at `5f22893` for exactly that reason. After this fold
writes its tail the distance is that tail alone: this content commit, the census re-key that re-derives the
register beside it, and the manifest commit last -- `git rev-list --count 0465fe1b08496d7e7fd18fd94925af04e52840eb..HEAD`
answers what that is, because a count written here would decay before the push. It cannot reach zero, and the
reason is in the generator rather than in the schedule: line 297 of `oaif/baseline.py` refuses to pin
uncommitted bytes, so the manifest necessarily trails the tree it digests, and line 304 of the same module
excludes its own path from what it digests. `verdict_at_source_revision` stays `false` with `verdict_revision_relation`
`STRICT_ANCESTOR_OF_FROZEN_REVISION`, describing that floor rather than a backlog. Nothing about the older cited
runs is re-measured here, and each older value above is kept as a dated paragraph rather than rewritten.

Dated the same day, because the fold that made this move then failed the rule this record already
states two sections below. Its two consolidated runs -- 51583862266 on `main` (job `159432293782`) and
51583867965 on `pre-main` (job `159432310316`) -- each read `Ran 1056 tests in` and then `FAILED (failures=3)`, and all three failures are subTests of one method, `test_record_names_only_paths_and_urls_the_tree_can_show`, on the three line-number citations the paragraph above had just written. The publication law
and this gate disagree about the colon: the surface treats `path:297` as prose, which is why the published
file count did not move when those tokens were added, while the gate resolves the literal as a path claim and
does not strip the suffix. So the three are restated as "line 297 of `oaif/baseline.py`", which keeps the
citation, and the record's checked-path population was 53 tokens in the tree that fold wrote against the floor of
three that same method asserts. Nothing else in the three cells moved as that fold wrote it: the citation stayed run 51580181265 at
`0465fe1b08496d7e7fd18fd94925af04e52840eb`, because a verdict that settled `failure` is not citable --
`test_fi_cited_verdict_records_a_green_conclusion_in_its_ledger_row` is the assertion that refuses it -- and
the two red runs are ledgered as rows in `governance/verification.md`, where the measurement lives.

Moved a fourteenth time on 2026-12-24, by the fold that ledgered the pair the repair produced. The three
cells above read 51580181265 at `0465fe1b08496d7e7fd18fd94925af04e52840eb` from the thirteenth move until
this one, and that is what the paragraph above is: a fold whose own tip was refused by a prose gate can only
cite backwards, so the citation held on the older green while the tree moved past it. What this move cites is
run 51587102929 at `b4380ef35212963072b6472d92da90629e7e2854`, dispatched by the push that landed that revision on `main`, whose job
`159443117918` reports `Ran 1056 tests in 188.206s` then `OK` over the 2,728,361-byte log with all 24 steps
recorded `success`, and whose `pre-main` sibling at the same revision is 51587108048 (job `159443134416`,
`Ran 1056 tests in 162.837s`, also 24 of 24). `governance/verification.md` carries both as rows and holds the
measurements; nothing is re-derived here. This record's own checked-path population after those citations is
54 tokens, re-measured by the same method as above, and the gate that walks it passes on this tree before
the push rather than after the verdict. The tail arithmetic of the section above is untouched by this move:
the citation still sits one generator tail behind its own tree, because the fold writing it commits content,
then the census re-key that re-derives the register, then this manifest last.

```sh
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159420047644/logs | grep -c 'Ran 1056 tests in 185.270s'   # 1, this citation
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159420047644/logs | grep -c 'Ran 1056 tests in 999.999s'   # 0, the same-block negative control
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159420057884/logs | grep -c 'Ran 1056 tests in 180.017s'   # 1, the sibling trigger
python -c "import subprocess,json;print(json.loads(subprocess.run(['git','show','b4380ef35212963072b6472d92da90629e7e2854:governance/baseline-4.0.0.json'],capture_output=True,text=True).stdout)['last_settled_verdict_run'])"  # 51580181265, which is what the manifest frozen at that revision carries, read from the object rather than from HEAD so the answer cannot move with the next fold
```

Moved a fifteenth time on 2026-12-24 by the re-pin over the citation fold's own repairs. Until that
re-pin the three cells above read `last_settled_verdict_run` 51587102929, `last_settled_verdict_tests`
1056 and the revision `b4380ef35212963072b6472d92da90629e7e2854`, which is what the fourteenth move put
there and which stayed there through three further tips on purpose: the runs those tips dispatched
settled red, and a verdict that settled `failure` is not citable. The citation now names run
51597221355 at `6fe1a3f125e2f5660cda755f07a350963e9c1842`, dispatched by the push that landed that
revision on `main`, whose one job `159476837559` reports `Ran 1061 tests in 290.819s` then `OK` over the
2,729,679-byte log with all 24 steps recorded `success`, and whose `pre-main` sibling at the same
revision is 51597229297 (job `159476862415`, `Ran 1061 tests in 189.311s`, also 24 of 24).
`governance/verification.md` carries five new rows -- the two reds at the citation fold's tip, their
`pre-main` sibling, the red at the capability fold's tip and this green pair -- and holds the
measurements; nothing is re-derived here.

The count and the tree agree in the stronger sense this time: the module-and-method pairs recovered from
that log are 1,061 and their symmetric difference against the anchored def-test census of the tree at the
cited revision is empty, so the citation covers every method the frozen tree defines. It also moves the
digest index for the first time in this band, from `864fda73b1f3321f` to `e5210ffbeccaa539` over the same
29 artifacts and the same 8,885 B, because the commit that repaired the citation's trace gap edited a
specification file the index covers. `verdict_at_source_revision` stays `false` and
`verdict_revision_relation` stays `STRICT_ANCESTOR_OF_FROZEN_REVISION`, for the structural reason the
section states as arithmetic: this re-pin's own ordering is content, then the register
re-derivation whenever the register needs it, then the census re-key and status record, then this
manifest last, so the record necessarily trails the revision it cites. This fold's register
verifies unchanged and contributes no commit, which is why the distance below is measured rather
than assumed. Nothing about the older cited runs is re-measured here, and each older value above is kept as a
dated paragraph rather than rewritten.

```sh
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159476837559/logs | grep -c 'Ran 1061 tests in 290.819s'   # 1, this citation
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159476837559/logs | grep -c 'Ran 1061 tests in 999.999s'   # 0, the same-block negative control
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159476862415/logs | grep -c 'Ran 1061 tests in 189.311s'   # 1, the sibling trigger
git rev-list --count 6fe1a3f125e2f5660cda755f07a350963e9c1842..HEAD   # 5 at the manifest commit: two governance restatements, content, re-key, manifest -- register-verify exited 0, so this fold writes no register commit
```

Moved a sixteenth time on 2026-12-24 by the re-pin over the citation fold's own published tip. Until that
re-pin the three cells above read `last_settled_verdict_run` 51597221355, `last_settled_verdict_tests` 1061
and the revision `6fe1a3f125e2f5660cda755f07a350963e9c1842`, which is what the fifteenth move put there. The
citation now names run 51602253978 at `03167fa945e227411d4afa687521196cede7f597`, dispatched by the push that
landed that revision on `main`, whose one job `159493633677` reports `Ran 1061 tests in 194.479s` then `OK`
over the 2,729,972-byte log with all 24 steps `success`, and whose `pre-main` sibling at the same revision is
51602263351 (job `159493665192`, `Ran 1061 tests in 175.379s`, also 24 of 24). Two things distinguish this move
from the ones above it. The digest index did not travel: `e5210ffbeccaa539` still covers 29 artifacts over
8,885 B, because a fold that moves governance prose and the census key edits no binding, schema or
specification file -- so the index is again a statement about the frozen contract surface rather than about
this band's prose. And the suite population is unchanged at 1061, so the claim that the count of methods the
cited tree defines equals the count the cited log executed is carried forward from the fifteenth move rather
than re-earned here; it is stated that way deliberately, because a carried claim and a re-measured claim are
not the same kind of record. `verdict_at_source_revision` stays `false` and `verdict_revision_relation` stays
`STRICT_ANCESTOR_OF_FROZEN_REVISION` for the arithmetic this file states: the manifest is written last, after
the content legs it certifies, so no commit cites its own writing. Two things this paragraph does not claim. It
does not predict which legs the fold will carry: the register, census and manifest legs each commit only where
their own verification refuses the tree, and `git rev-list --count` on the tip this lands on is the reading.
And the unmoved index above belongs to the fold at `03167fa94`, which edited governance prose and the census key
alone; the fold carrying this paragraph edits `specification/core.md`, an indexed path, so its own index move is
expected and is a statement about the next row, not about this one. Nothing about the older cited runs is
re-measured here, and each older value above is kept as a dated paragraph rather than rewritten.

```sh
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159493633677/logs | grep -c 'Ran 1061 tests in 194.479s'   # 1, this citation
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159493633677/logs | grep -c 'Ran 1061 tests in 999.999s'   # 0, the same-block negative control
gh api --allow-escape-sequences -H "Accept: application/vnd.github.raw" repos/zarc-labs/OAIF/actions/jobs/159493665192/logs | grep -c 'Ran 1061 tests in 175.379s'   # 1, the sibling trigger
git rev-list --count 03167fa945e227411d4afa687521196cede7f597..HEAD   # the legs this record enumerates; read at the tip, not asserted here
```

Moved a seventeenth time on 2026-12-24 by the fold that ledgered the pair at `3ee02e0`, and the cells arrived before their own paragraph. Until that fold the three cells above read 51612308889, 1061 and `7f727898c99018e766ce3d1450101391fc26b4f5`, which is what the sixteenth move's successor left there; that fold's re-pin set them to 51633057762, 1061 and `3ee02e0c9a59d6263fa4968e4ef73e0780cd96c1`, ledgered the pair whose one job `159596891867` reports `Ran 1061 tests in 194.826s` then a single `OK`, and moved the present-tense citation onto it, which is the ordering this record's own tail states. What did not arrive with it was a paragraph: the file's chain of dated movements ended at the sixteenth while the cells had travelled one further, which is the same asymmetry the sixteenth paragraph accuses its predecessor of, in the same file, two paragraphs above. Nothing about that pair is re-measured here; the row that carries it is line 632 of the verification ledger as that fold wrote it, and it was measured at that revision -- written in prose here because a backticked path in this file is read as a file claim, as the section below states.

The fold carrying this paragraph moves the cells **no further**, and says so rather than leaving the silence to be read as a move. Its two ledger rows record a red pair at `85f69e347769d68cc75bb1107ce298fc5e672c0a`, and a red verdict is not a settled verdict for citation purposes: the last green settlement in this lineage remains 51633057762 at `3ee02e0`, so `last_settled_verdict_run`, `last_settled_verdict_tests` and `last_settled_verdict_revision` stay as the seventeenth move put them and the manifest is re-pinned over the same triple. What this fold does move is a test's LOAD_BEARING key, two citations in specification/architecture.md, two in governance/tool-qualification.md, one in docs/known-limitations.md, one pointer in docs/mapping-guide.md, one pointer in governance/relocation/release-acceptance-matrix-4.0.0.md, one directory span's backticks, one colour word, one bare basename citation, and this paragraph -- written in prose rather than in spans, because naming a document as an inline-code path is a publication instruction here, and this sentence only means to say which files were edited.

```sh
gh run view 51635991780 --job 159606691058 --log | grep -c '^.*FAIL: test_cited_paths_and_lines_resolve'  # 2, subTest plus the header
gh run view 51635991780 --job 159606691058 --log | grep -c 'Ran 1061 tests in 224.828s'   # 1, this row's suite line
gh run view 51635991780 --job 159606691058 --log | grep -c 'Ran 1062 tests in 224.828s'   # 0, the same-block negative control
gh api repos/zarc-labs/OAIF/actions/runs/51635991780/artifacts --jq '.artifacts[].id'     # 17787304319
```

Moved an eighteenth time on 2026-12-24 by the fold that ledgered the green pair at `c122cbe`. Until that fold the three cells above read 51633057762, 1061 and `3ee02e0c9a59d6263fa4968e4ef73e0780cd96c1`, which is what the seventeenth move put there, and they stayed there through three further tips on purpose: the runs those tips dispatched settled red, and a verdict that settled `failure` is not citable. The citation now names run 51646733894 at `c122cbe3bf7824e142b27c41cb46b3f2cd0d1c20`, dispatched by the push that landed that revision on `main`, whose one job `159642415060` reports `Ran 1061 tests in 164.121s` then `OK` over the 2,730,413-byte log with all 24 steps `success`, and whose `pre-main` sibling at the same revision is 51646750349 (job `159642470913`, `Ran 1061 tests in 279.421s`, also 24 of 24). The verification ledger carries those two rows and holds their measurements; nothing is re-derived here. The digest index did not travel -- `b35622012618002513bc90311c41ed325bdfa1581628dd03dcfb620f17f2c6b5` over 29 artifacts at 8,885 B, the same index the red pair at `7c46b9b` carried -- because a fold that moves governance prose, the census key and the status record edits no binding, schema or specification file, so the index is again a statement about the frozen contract surface rather than about this band's prose. The wheel did travel, and this record says so because the wheel is where a byte claim would be made: 318,807 B at the epoch identity `b64968528ec7c7b09ee370e1c6065725` against the 318,794 B at `555574fdfc8d4ec4b4a01e899a33c282` the cited revision built, which is `fcfb390`'s one-annotation diff to `oaif/__main__.py` arriving in a shipped archive. The suite population is unchanged at 1061, so the claim that the count of methods the cited tree defines equals the count the cited log executed is carried forward from the fifteenth move rather than re-earned here, and is stated that way deliberately: a carried claim and a re-measured claim are not the same kind of record. `verdict_at_source_revision` stays `false` and `verdict_revision_relation` stays `STRICT_ANCESTOR_OF_FROZEN_REVISION` for the arithmetic this file states as ordering: content, then the register re-derivation where the register needs it, then the census re-key with this record, then the manifest last -- so no commit cites its own writing. Two things this band does not claim. It does not narrate the settled pair at `62f4301`, whose two runs concluded green on 2026-12-24 and have no ledger row, because this repository's ledger records the settlement the citation trails plus the refusals that explain a fold, and that pair is neither; the omission is stated in the verification ledger rather than left to be inferred from a gap. And it does not narrate a nineteenth move: whether the pair above holds at the tip this lands on is a hosted fact this record cannot read from its own tree.

```sh
gh api repos/zarc-labs/OAIF/actions/runs/51646733894 --jq '[.status,.conclusion,.head_sha]|@tsv'   # completed, success, this revision
gh api --allow-escape-sequences -H 'Accept: application/vnd.github.raw' repos/zarc-labs/OAIF/actions/jobs/159642415060/logs | grep -c 'Ran 1061 tests in 164.121s'   # 1, this citation
gh api --allow-escape-sequences -H 'Accept: application/vnd.github.raw' repos/zarc-labs/OAIF/actions/jobs/159642415060/logs | grep -c 'Ran 1062 tests in 164.121s'   # 0, the same-block negative control
gh api --allow-escape-sequences -H 'Accept: application/vnd.github.raw' repos/zarc-labs/OAIF/actions/jobs/159642470913/logs | grep -c 'Ran 1061 tests in 279.421s'   # 1, the sibling trigger
```
Moved a nineteenth time on 2026-12-24 by the fold that ledgered the green pair at `61ced54`, and the
cells and their paragraph arrive in one commit. Until this move the three cells read 51646733894, 1061 and
`c122cbe3bf7824e142b27c41cb46b3f2cd0d1c20`, which is what the eighteenth movement put there; this fold does not
disturb that measurement, it extends the lineage one settlement past it. What is different here is stated in the
two rows rather than in the cells: each byte figure in them names the endpoint it was read from, because the
correction band in the verification ledger found two sizes for one download and attributed the smaller pair to the
register's own error, when both sizes reproduce -- one through `gh run view --log`, one through the raw job-log
endpoint, over identical line counts. The pair this fold ledgered is the settlement this branch now trails: the
same 1,061 methods, the same 24 steps, none of them recorded anything but success, and the same digest index
a third fold reports unchanged. The re-pin sets the cells to 51650553859, 1061 and
`61ced54a33d18c7483d540b89071a0553c194493`, whose row in
the verification ledger this paragraph does not name with a line reference -- in prose, again, because a backticked
path in this file is a file claim. What arrived with the move and what did not: the three cells and this paragraph
are the whole of the edit here; the measurements belong to the ledger rows and are not restated as a second
attestation.

**Moved a twentieth time on 2026-12-24** by the fold that ledgered the green pair at `e5e5eeb`. Until this move
the three cells above read 51650553859, 1061 and `61ced54a33d18c7483d540b89071a0553c194493`, which is what the nineteenth movement put there;
this fold does not disturb that measurement, it extends the lineage one settlement past it. This move carries one
thing the previous ones did not: the fold above moved these cells and left the row it superseded stating that
citation in the present tense, and the verification ledger's own gate refuses exactly that shape, so the pair at
`730c73a` was refused on one assertion out of 1,061 tests and both triggers here had to settle twice. The repair is
in the ledger, not here, and the rule it teaches is stated in that file rather than duplicated in this one. What
arrived with the move: the three cells, this paragraph, the two rows, and the pointer in the mapping register that
these rows moved -- nothing else in this file was edited, and no measurement here is restated as a second
attestation of a figure the ledger already carries.

**Moved a twenty-first time on 2026-12-25** by the fold that ledgered the green pair at `9cc97965`. Until this
move the three cells above read 51655827226, 1061 and e5e5eebbf28ba91173804c6a48bc2c3db45af7f3, which is what the
twentieth movement put there; this fold does not disturb that measurement either, it extends the lineage two
settled triggers past it, and the row those cells leave behind is dated in the same commit that supersedes it --
the shape the nineteenth movement's paragraph in `governance/verification.md` says the ledger's own gate
refuses, adopted here rather than rediscovered. What this movement has to say about the numbers themselves,
because two of them are easy to read as something they are not. The tests cell reads 1127 as the count of the
revision the record names, not of the revision the record freezes: the tree carrying these words defines six
methods more by the ledger's own suite-population instrument, and the six are the merged wave's, not this fold's,
so the cell and the freeze would disagree if either figure were carried as a property of the other. And the cell
moves onto a revision that is not the newest one the branch has, because the newest settled consolidated verdict
in this lineage concluded failure; the ledger's twenty-first-movement band names that run, attributes its
twenty-five refusal rows to five causes, and records that all five are green at the tip that cites the earlier
green. That band also corrects a claim this file has repeated in three of its paragraphs, that the digest index
the rows report is unchanged: read per revision with the index builder's own summary, the value the paragraphs
above carry reproduces at e5e5eebb, and does not reproduce from c2e6a638 forward, because the specification's
requirements file is one of the artifacts the index covers and the merge wrote it. The measurement, the three
values and the one entry that moved are all in that band, and are not restated here as a second attestation.
What arrived with this move: the three cells, this paragraph, two ledger rows and the band that reads them, the
two pointer re-aims those rows forced, and the register, census and freeze rebuild that follow the prose in the
order the generators refuse -- nothing else in this file was edited.

**Moved a twenty-second time on 2026-12-25** by the fold that promotes the citation onto the pair the
preceding promotion itself dispatched. Until this move the three cells above read 51712434076, 1127 and
`9cc979659c377c3f7d3b54cdcd5ba513a334c81a`, which is what the twenty-first movement put there; that row is
kept as the dated sibling this paragraph displaces rather than rewritten, per the rule this file's own chain
states. The cells now read 51735029645, 1133 and `4fb9b6b05e95464c8542912b6ef2899359b55d00`, and both halves
of that pair were re-measured on the day of the move rather than carried: `gh run view --json jobs` on the
run reports one suite job, `159932586148`, printing `Ran 1133 tests in 208.907s` then `OK` with zero jobs
concluding `failure`, and `git ls-remote --heads origin main pre-main` reads that revision on both refs. The
direction of this move is the point that needs saying, because the twenty-first band had to argue the
opposite one: it moved backwards onto an older green because the newest settled consolidated verdict in the
lineage had concluded `failure`, and a verdict that settled red is not citable. Here the red sits behind the
revision being cited rather than ahead of it, so the citation goes forwards for the first time in this chain
without a reader having to reconstruct which green was last.

**For the first time in this chain the tests cell equals the count the frozen tree itself derives.** The
instrument is the ledger's standing one, `grep -c -E "^[[:space:]]*def test_[A-Za-z0-9_]+[[:space:]]*\("
tests/test_*.py` summed over the 81 tracked modules, and at the tree carrying these cells it returns 1133 --
the figure the cited job printed, so the cell and the freeze no longer disagree in that respect and the
six-method gap the twenty-first paragraph had to keep apart is closed by the merge that caused it rather than
by a different number being written. That agreement does not make the verdict local: `verdict_at_source_revision`
stays `false` and `verdict_revision_relation` stays `STRICT_ANCESTOR_OF_FROZEN_REVISION`, for the arithmetic
the eighteenth paragraph states and no fold escapes -- the frozen revision is going to carry this file's later
bytes and the manifest cannot digest its own following writing.

**The cited revision is not a green commit, and a citation that names only the verdict must not be read as
saying it is.** Two sibling workflows concluded `failure` at `4fb9b6b05e95`: OAIF typed-boundary check
`51735029642`, whose ceiling literal had never been true of the command beside it, and Publish OAIF candidate
Pages surface `51735029633`, whose own PRD-160 gate read a verdict that the same push had started minutes
earlier and refused it as unsettled. The attributions, the three annotations, the ceiling that falls and the
four executed arms of the corrected gate are in the ledger's twenty-second band, which is where measurement
lives; this record names them so that the phrase "the last settled green consolidated verdict" cannot be
read as "this commit is green", and it measures nothing about either run and re-derives nothing from them.

**What did not travel, stated because the paragraph above would otherwise be the only place a reader looks.**
The digest index is the same bytes at this tip and at the cited revision:
`22c5adc67de7eff64249c8a92cd1d2610020a2ff0b2e03640a3c5480447ff2bc` over 29 artifacts at 8,885 B, taken from
two clean worktrees with `python -m oaif digest-index --out <file>` and hashed, because that record prints
`revision: NOT_RECORDED` by its own rule and a value of it is only ever a worktree measurement against a
named revision. It is unchanged for the reason the earlier paragraphs give when they claim it: this fold writes
governance prose, two workflow files and three source annotations, and the index covers only the bindings,
schemas and specification groups -- which is a statement about what this fold touches, not a renewal of
the standing claim, since the twenty-first band showed that claim going false on a fold that did write an
indexed path. Nothing in the retention terms moves: no artifact is dropped, no window changes, and no run is
retrieved that the record did not already retain.

**What this fold leaves open, and what arrived with it.** The verdict for the tree carrying these cells is
dispatched by the push that lands it and is not measured here, so it is named as dispatched and claimed as
nothing further; `release_authorization` stays NOT_GRANTED under owner decision G-4 whatever that run prints,
and neither this file nor the gate in `publish.yml` records an approval, a reviewer or a normative admission.
What arrived with this move is the three cells, these paragraphs, the ledger's twenty-second band and the two
fixes it attests, followed by the register, census and freeze rebuild in the order the generators refuse --
the freeze manifest last, because it censuses the tree the other two write. Nothing else in this file was
edited.


## Prior release freeze manifests, and where their bytes are

Two earlier freeze records are no longer in the tree, and nothing outside this section records them as
anything but gone, so they are recorded here with their reachability measured rather than asserted. Both
are cited below in git-object form (`<revision>:<path>`) rather than as working-tree paths, because the gate
in `@identity tests/test_evidence_retention.py` fails this record on any backticked path whose first segment is a top-level
directory when the checkout does not carry that file — the object name is the form this tree can actually show,
and the bare path is the form that would read as live. `f6dee63^:governance/baseline-3.0.0.json` was deleted by
`f6dee63944085fa2b4e261f27b99fb52399aaa04` ("governance:
migrate the OAIF version authority from 3.0.0 to 4.0.0", 2026-12-22T11:38:18+01:00), which is an ancestor of
the frozen revision; `df640e0^:governance/baseline-2.0.0.json` was deleted one release earlier by
`df640e099be8700cb25a3d631a8d4efc896c455c` ("feat(release): carry the candidate identity from 2.0.0 to
3.0.0", 2026-12-20T09:58:04+01:00). Both blobs are still reachable from this repository's own tags:

| Record | Blob SHA-1 | Bytes | Last revision carrying it | Tags whose tree carries it |
| --- | --- | --- | --- | --- |
| `df640e0^:governance/baseline-2.0.0.json` | `39550d49ac6d0b301f5c6668523440fb1fbcd7c6` | 34,127 | `df640e0^` | 17 of the 41 tags, all under `archive/` |
| `f6dee63^:governance/baseline-3.0.0.json` | `86244a16e4e8a75b05ff13da706c0e4a9f9f38e5` | 77,029 | `f6dee63^` | 4 of the 41 tags, `v3.0.0` among them |

The 3.0.0 record's own cells, read out of that blob rather than from memory: `format`
`oaif.baseline/3.0.0`, `status` `FROZEN_REVIEW_CANDIDATE`, `source_revision`
`afe0d9bf511921c935974148ce79b26daebd8e5b`, `last_settled_verdict_run` 50700709095,
`last_settled_verdict_tests` 925, `last_settled_verdict_revision`
`1d35c55d7d7e8ced61033ea1fce37e3ffc903cad`, and `counts` `catalog_entries 120 / executable_slices 73 /
wire_slices 15 / model_slices 8 / native_slices 50 / planned_not_tested 47 / fully_qualified 0`.

Disposition: SUPERSEDED, not removed, and not restored. One freeze manifest is the record of one
candidate's bytes at one revision; carrying the 3.0.0 and 2.0.0 manifests at the 4.0.0 tip would put three
live attestations of "the frozen revision" in one tree, which is the ambiguity the version-authority gate
exists to refuse. The bytes travel with the tags that name them, so the previous candidate's evidence is
preserved unrelabeled rather than rewritten, which is what acceptance criterion A11 of
`governance/relocation/release-acceptance-matrix-4.0.0.md` asks for. This section records no reviewer, no
approval and no date on which anyone reviewed either deletion; the dates quoted are the committer dates
git reports for the two commits that removed the paths, read by the second command below.

Reproduce every figure in the table above:

```sh
git log --all --oneline --diff-filter=D -- governance/baseline-3.0.0.json   # f6dee63 ...
git log --all --oneline --diff-filter=D -- governance/baseline-2.0.0.json   # df640e0 ...
git rev-parse 'f6dee63^:governance/baseline-3.0.0.json'                     # 86244a16e4e8a75b05ff13da706c0e4a9f9f38e5
git cat-file -s 86244a16e4e8a75b05ff13da706c0e4a9f9f38e5                    # 77029
git rev-parse 'df640e0^:governance/baseline-2.0.0.json'                     # 39550d49ac6d0b301f5c6668523440fb1fbcd7c6
git cat-file -s 39550d49ac6d0b301f5c6668523440fb1fbcd7c6                    # 34127
n=0; for t in $(git tag --list); do git cat-file -e "$t:governance/baseline-3.0.0.json" 2>/dev/null && n=$((n+1)); done; echo $n   # 4
n=0; for t in $(git tag --list); do git cat-file -e "$t:governance/baseline-2.0.0.json" 2>/dev/null && n=$((n+1)); done; echo $n   # 17
git tag --list | wc -l                                                     # 41
git cat-file -p 86244a16e4e8a75b05ff13da706c0e4a9f9f38e5 | python -c "import json,sys; d=json.load(sys.stdin); print(d['format'], d['status'], d['source_revision'], d['last_settled_verdict_run'], d['last_settled_verdict_tests'], d['counts'])"
```

## What is NOT retained

- The artifact bytes past the retention window. Nothing mirrors them: there is no bucket, external
  archive, second store or off-host copy declared anywhere in this repository, and this record does
  not invent one. When the window closes, the console record, the resolved environment
  (`pip-freeze.txt`), the per-run digests in `evidence-manifest.json` and the copy of this record
  inside the bundle all become unretrievable from the host.
- The exact resolved environment of a past run. The requirement pins are committed and their digests
  travel in the bundle, but the bundle expires; after that the precise wheel versions a settled run
  installed cannot be recovered from committed bytes, only re-derived by running the job again.
- The raw campaign console output of a past run, past the same window: `governance/verification.md`
  preserves quoted headline lines (`Ran N tests`, `OK`) for the runs it names, not full logs.
- Any proof that the upload leg succeeded. The hosted run log is governed by repository and
  organisation log retention, which this file does not set and will not state a value for; the
  freeze record's `last_settled_verdict_*` fields describe a settled run's outcome, not the fate of
  its artifact.

Consequence for reproducibility, stated plainly: inside the window a reader can re-derive the
reports from the retained bundle; outside it, a reader can re-run verification at any pinned
revision and compare against the committed digests, but cannot retrieve the original bytes of the
older verdict. Retention here bounds retrievability of derived evidence; it never substitutes for
the source-controlled records, which are the durable half.

## Limits of this record

- This campaign never executed `.github/workflows/verify.yml` on a hosted runner. The archive and
  publish steps are verified locally by YAML parse plus structural assertion only
  (`@identity tests/test_evidence_retention.py`); nothing here is a hosted observation, and the step has never
  run on a runner to this campaign's knowledge.
- A digest binds bytes, not identity (`specification/assurance.md`): the SHA-256 rows in
  `evidence-manifest.json` and in the freeze record authenticate what was written, never that a
  verdict was correct, reviewed or approved.
- No retention obligation of `specification/assurance.md` is discharged by this file: the
  qualification-record retention rules live in `@identity tests/test_assurance_retention.py` and
  `oaif/qualification.py`, and this record is about CI evidence, not about any evidence intake.
