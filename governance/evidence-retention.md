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

The freeze record `governance/baseline-4.0.0.json` is the single current verdict provenance authority:

| Freeze field | Value |
| --- | --- |
| `last_settled_verdict_run` | See freeze manifest |
| `last_settled_verdict_tests` | See freeze manifest |
| `last_settled_verdict_revision` | See freeze manifest |

The manifest also carries the counts and the size and SHA-256 of each frozen tracked artifact
(other than itself). The run ledger in `governance/verification.md` records settled verdicts
with their tested revisions and outcomes. A settled ancestor verdict is never evidence that
later changes passed. Current values must be read from the manifest, not from copied numbers.
The active provenance and publication gate is `tests/test_evidence_retention.py`.

The [historical re-pin narrative](https://github.com/zarc-labs/OAIF/blob/06ed12f9ae10484b0d16552fcd9044c7ce4f4658/governance/evidence-retention.md) remains in source
history; it is not an additional live baseline or a replacement for durable evidence storage.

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
