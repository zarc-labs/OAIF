# OAIF 4.0.0 — controlled design baseline

**Decision:** Owner-directed freeze of the complete clean-sheet review candidate, 2026-12-19. This is a fixed engineering reference point, **not an approved normative standard or production release**. No legacy support is required. Previous Git history remains intact.

> As easy to understand as a datasheet, as easy to edit as a configuration file, as precise as an engineering standard, and as portable as an open interface.
>
> Simple by default. Powerful when needed. Extensible by design. Independent forever.

## What is frozen

- One semantic contract, expressed in controlled YAML for people and deterministic JSON for machines; profiles and composition express specialized needs.
- Specifications, all schemas and profile definitions, reference authoring checker, examples, binding catalog, requirements and verification trace, dependencies, tests, and governance.
- Every tracked artifact is pinned by path, byte size and SHA-256 in [baseline-4.0.0.json](baseline-4.0.0.json). The manifest excludes itself; the exact Git commit/tree pins the manifest. The manifest is an integrity record, not a signature, and must be obtained from a trusted revision. CI verifies the full tracked file inventory and all hashes. Run `python -m oaif baseline-verify` to check the artifact bytes offline.
- Prior hosted CI evidence for the landed revisions listed below: one row per landed revision, naming the settled runs recorded for it and reading each figure from that run's own job log. The table is a summary of the landings it enumerates, not one row per settled run — measured on 2026-12-20, `governance/verification.md` holds settled in-lineage push runs that have no row of its own either, so neither document is exhaustive and the per-run ledger there is the fuller record. Each later change requires its own CI result; a prior run cannot attest to later changes.

| Merged revision | Settled run(s) | Test methods reported |
| --- | --- | --- |
| `932cdee7d47ff94adbf844ca27daca90bb932a30` | run 50425732087 (`main`), 50426015758 (`pre-main`) | 87 |
| `50a202412b31791ecbf24b37971e425f9de465ce` | run 50428520058 | 158 |
| `a6baa63647535c7dfe6986216a8b746963253cad` | run 50432398814 | 176 |
| `711aa5efeac5fb12594b1fc7866410d7ef9a03da` | run 50433326353 | 183 |
| `19bc8a52847cee428c30a2029c249f405f07a810` | run 50434999172 | 205 |
| `beff1eed362a4e069cb304caf077cb6dc6f8745f` | run 50437848213 | 207 |
| `91ee66a34aff93a8c37b2c6ec41d7387bf01b736` | run 50438604183 | 209 |
| `6e72b8bace246a6a2699219bb60d5803a1641aa8` | run 50439560122 | 210 |
| `9010e0daac51e5dde79b184f0f91e932f5c32476` | run 50443346924 (`pre-main`), 50443649360 (`main`) | 211 |
| `eb13d1b58255692efd59f9bc05216fd3713722ec` | run 50479716678 (`pre-main`), 50479745799 (`main`) | 426 |
| `9fedd057edb2d2a7e799dfa4d34f5c1c2d926434` | run 50486234170 (`pre-main`), 50486247927 (`main`) | 426 |
| `b1d721e348dc8dc9dfbd6c7882aa7d2bedc3ef2e` | run 50521179948 (`pre-main`), 50521253871 (`main`) | 503 |
| `7bbb1e49154ac7ad8de3b6b069b14d4da4d27aca` | run 50523490798 (`pre-main`), 50523527879 (`main`) | 508 |
| `8fcb287e21dae3fbe30e9f6a0f45bc653fc6441c` | run 50524505704 (`pre-main`), 50524537100 (`main`) | 508 |
| `73f293296198088fc2fa6034ed0243cfb2b29f54` | run 50530619798 (`pre-main`), 50530665227 (`main`) | 508 |
| `4ed1ef930a335d58cc54138ddb0fc0205252e1a9` | run 50533687397 (`pre-main`), 50533725583 (`main`) | 508 |
| `c071ddf18bcafaa94663b8ec06dd10e113f70736` | run 50534684327 (`pre-main`) | 508 |
| `1635aede103b2c77c02c3c53629b531d5c26f610` | run 50535563026 (`pre-main`), 50535818018 (`main`) | 508 |
| `40492e75846ef4f650565cff8275cbdeac9a1fd8` | run 50536929780 (`pre-main`), 50536967491 (`main`) | 508 |
| `b3c08d5bb539807e5af48d8fc1fd7854a5eab4ee` | run 50538127478 (`pre-main`), 50538154206 (`main`) | 508 |
| `f7cda354e099d6aff147eda0c09ce04316bf0b87` | run 50539407721 (`pre-main`), 50539425776 (`main`) | 508 |
| `f4a3571cc2cf59c9d276fcbfabd27fae8b021646` | run 50540374378 (`pre-main`), 50540407374 (`main`) | 514 |
| `b4fb8d9440deac82afd9fe97eddfcd5581a1009b` | run 50551865548 (`pre-main`), 50551933233 (`main`) | 551 |
| `02753d8d63fcf219393ca31e1faf582eb343d764` | run 50553561866 (`pre-main`), 50553924545 (`main`) | 551 |
| `c9b66177312b0ad3120b80486e63ab7a8066b8c9` | run 50559281000 (`pre-main`), 50559288286 (`main`) | 567 |
| `86a90c4e23d0191a651a1726c0ecb0ff4f37f0a4` | run 50559998390 (`pre-main`), 50559985624 (`main`) | 567 |
| `cf5d0b3eff45b561a86120d235439ef40c1d3cb3` | run 50563964991 (`pre-main`), 50563987866 (`main`) | 571 |
| `c6965405a964c31c2531bd214cc4fa578bf07a1a` | run 50567506561 (`pre-main`), 50570168931 (`main`) | 571 |
| `833f7f10480d9732f0c1c2c2d37532d46a919ddc` | run 50694394714 (`pre-main`), 50694391665 (`main`) | 925 |
| `1d35c55d7d7e8ced61033ea1fce37e3ffc903cad` | run 50700720878 (`pre-main`), 50700709095 (`main`) | 925 |
| `39b6931298fab1b97776254d23f3fc291a7804f3` | run 51123251356 (`pre-main`), 51123251324 (`main`, attempt 2) | 929 |
| `81dcfe4cd57a99a23e3a548b4f051dbd324d9d36` | run 51148981359 (`pre-main`), 51150357615 (`main`) | 949 |

Two bounds on the `39b69312` row, stated rather than left to be inferred. First, this table is not
continuous: the landed revisions between `1d35c55d` and that revision settled on hosted CI
but were not transcribed here as they landed, so that sequence lives in `git log` and in the
freeze manifest's `source_revision` and `last_settled_verdict_*` fields rather than in this
table. Second, run `51123251324` is recorded at attempt 2 because attempt 1 terminated
`cancelled` when the job reached its `timeout-minutes: 10` ceiling during a stalled
dependency-install step; the attempt named above completed the same commit, and 929 is the
test-method count that attempt's own log reports.

Three bounds on the `81dcfe4c` row, the candidate this record now describes. The 949 figure is 929
plus the twenty tests of `tests/test_capability_matrix.py`, and each cited run reports it from its own
job log: `Ran 949 tests in 250.581s` then `OK` on `pre-main`, `Ran 949 tests in 251.604s` then `OK` on
`main`, both on CPython 3.12.16 and Node `v22.23.5`. Second, the freeze manifest committed at that
revision pins `source_revision` `7655defe769832cbecb73f7ee8384d3afffc9af1` and cites run `51123251324`
at `39b6931298fab1b97776254d23f3fc291a7804f3` as `last_settled_verdict_run`, so the runs named in the
row settled on the commit that carries the manifest rather than on the revision that manifest freezes;
`verdict_at_source_revision` is `false` and `verdict_revision_relation` is
`STRICT_ANCESTOR_OF_FROZEN_REVISION` for that reason, which is the lag `governance/verification.md`
documents as design rather than drift. Third, the re-pin that transcribes this row lands after this
commit by necessity -- `oaif/baseline.py:298` refuses to pin uncommitted bytes -- so the newest
revision on the lane is again absent from this table, and its identity is readable from
`governance/baseline-4.0.0.json` and `git log` rather than from the row above.

## What is not frozen as qualified

| Scope | Status |
| --- | --- |
| Representative binding targets | 120 |
| Reference slices | 73 (15 wire, 8 model, 50 native) |
| Targets without executable reference slices | 47 |
| Independently fully qualified targets | 0 |
| Normative admission, rights, independent implementation, external/hardware/production qualification | Blocked or not run |
| Release authorization | Granted by the owner decision of 2026-12-26 at `governance/owner-decisions-2026-12-26.md`, which reverses the no-tag clause of the owner decision of 2026-12-23; no `v4.0.0` tag and no GitHub Release exist at this writing, and the grant qualifies nothing |
| Downstream consumer cutover | Not authorized |

Future compatibility is an extensibility obligation, not a claim that unknown standards can be mapped without assessment. A data slice is not equivalence of units, optional availability, behavior, lifecycle, authorization, timing, security, or safety. A native stack exercise is not system or device qualification. AI, robotic, deterministic, high-performance, embedded and connected profiles require target-specific requirements and proof.

## Remaining qualification

Use `python -m oaif binding-catalog --remaining` for the target-specific residual work. Use the evidence-intake workflow for every candidate binding. Evidence intake currently admits PASS, FAIL, NOT_RUN and PLANNED -- the four states of `CAMPAIGN_STATES` in `oaif/qualification.py`, which `@identity tests/test_assurance_evidence.py` pins to the campaign state enum of `schemas/qualification.schema.json`; PASS and FAIL are the only executed-and-observed states, NOT_RUN and PLANNED the pending ones (`specification/assurance.md:68` requires planned, measured and not run to stay distinguishable); conditional not-applicable judgments require separate approved review policy. File intake fails closed on platforms without no-follow support. The boundary of that refusal is the matrix below, one row per host identifier (`sys.platform`); each present or absent cell states how it was measured, `tests/test_qualification.py::test_as_platform_matrix_agrees_with_this_host_measurement` re-measures the running host's row on every suite run, and a host with no measurement reads as not measured rather than as passing. No row is a claim of platform support: Windows is not supported for secure intake, and it may be claimed only after equivalent Windows intake assurance tests pass.

| Host | `os.O_NONBLOCK` and `os.O_NOFOLLOW` | How this row was measured | Intake assurance boundary |
| --- | --- | --- | --- |
| `linux` | present | Re-derived on the running host by `@identity tests/test_qualification.py`; hosted consolidated verdicts ran on `ubuntu-24.04` (settled run 50559998390, recorded in [verification.md](verification.md)) | intake byte measurement exists only on the recorded Linux runners; the refusal shape is pinned on every host by the simulated-absence regression in `@identity tests/test_qualification.py`; no platform-support claim |
| `win32` | absent | Measured 2026-12-20 locally in this tree (CPython 3.14.10 on win32): both flags are absent and `oaif.qualification.file_identity` refuses before reading bytes | fail-closed refusal only; equivalent Windows intake assurance: not measured; Windows is not supported |
| `darwin` | not measured | not measured; no darwin run of this tree is recorded in this repository | not measured; no platform-support claim |

Independent evidence review, rights clearance, approved native and device environments, and appropriate performance, safety and security assessments are required before promotion. Consumer use in ZARC or other projects is not authorized by this freeze.

No blanket claim of complete world coverage, proprietary OEM compatibility, or future conformance is made. The representative catalog is not an exhaustive registry of worldwide standards or OEM interfaces.

## Change control

Do not silently edit the frozen candidate. Proposed corrections or new qualifications must identify the frozen revision, document impact and evidence, regenerate the manifest in a reviewed change, and produce a newly identifiable candidate revision with successful CI. Once a normative version is published, changes require a new version. Release authorization and any signed approval remain independent gates; a candidate freeze does not grant them.

### Selected binding evidence

For SDV-24, `release_eligibility` stays `BLOCKED` in the output of `assess_binding_set()` in `oaif/qualification.py`.
The manifest has no such key. Its `status` remains `FROZEN_REVIEW_CANDIDATE` after this correction.
This is not an approval. Run `python -m oaif qualification-assess --binding-set selection.json`
with a JSON object containing `targets` (distinct catalog IDs), `contract_sha256` (the common digest)
and `reports` (a mapping of target ID to report). Supply files explicitly using
`--artifact TARGET:ID=PATH`. Missing targets, incomplete evidence, mismatched pins and self-attested peers
remain gaps. No execution of the checker grants independent qualification.
