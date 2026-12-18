# 2026-12-18-004 — Release-act execution evidence for the OAIF 1.0.0 engineering / conformance candidate

```json
{
  "schema": "oaif.release-act-execution-evidence/1",
  "record": "governance/decision-records/2026-12-18-004-release-act-execution.md",
  "date": "2026-12-18",
  "status": "ACCEPTED",
  "status_meaning": "the measured execution evidence below is recorded; this record authorizes nothing, admits nothing and qualifies nothing",
  "record_type": "EVIDENCE",
  "authorizes": false,
  "normative_admission": false,
  "production_publication_authorized": false,
  "normative_publication_authorized": false,
  "release_act_executed": true,
  "released_revision": "234a1cda7b0d42c626701588124e78bac6c4bc66",
  "released_tree": "d84433dd8fb2cc293eb0ae29562f5a9b59cb697b",
  "provenance": {
    "record_type": "DELEGATED_AGENT",
    "token": "DELEGATED_AGENT_RELEASE_EXECUTION_2026-12-18",
    "authority": "governance/decision-records/2026-12-18-003-release-act-authorization.md, which itself rests on the owner directives of 2026-12-18 (chat). Release-act authorization, verbatim: \"Go ahead — authorise the release act: fix the stale tag wording, land wave 1 on pre-main, then cut the 1.0.0 engineering/conformance candidate tag with the staged artifacts.\" Broader delegation, verbatim: \"I am autherizing everything and you can take recommneded decisions on behalf of me\". Executed by a delegated agent; no human reviewer identity is recorded.",
    "disposition_rule": "this record carries no reviewer, approver, sign-off or acceptance-date field, per the estate standing rule and the pattern of records 001, 002 and 003",
    "identity_note": "the annotated tag object's tagger field is taken from the executing host's Git configuration and is the agent identity ZARC Labs Agent <52220055+NewtonRedRing@users.noreply.github.com>; the owner authorization and both DELEGATED_AGENT tokens are carried in the tag message body, which is the part that survives independently of host configuration. The tag object is unsigned: required_signatures is false on main and no signing authority was exercised, so no verified signature may be inferred from the existence of the tag."
  },
  "authorization_condition_check": {
    "condition": "record 003 authorizes the tag only at a main commit whose Required consolidated verification verdict run completed successfully at that exact full 40-hex revision",
    "promoted_main_tip_before_act": "234a1cda7b0d42c626701588124e78bac6c4bc66",
    "promotion_method": "server-side fast-forward of refs/heads/main from ec01cf3d0096f680360e07fe974ad17ef9d1705a; ancestry proven before the update with git merge-base --is-ancestor (17 commits, 110 files, +9287/-643); main and pre-main both re-measured on the remote afterwards",
    "verdict_run": {
      "id": "50343601355",
      "name": "Standalone review verification",
      "event": "push",
      "head_sha": "234a1cda7b0d42c626701588124e78bac6c4bc66",
      "status": "completed",
      "conclusion": "success",
      "verdict_job_id": "155302925986",
      "verdict_job_name": "Required consolidated verification verdict",
      "verdict_job_conclusion": "success",
      "all_jobs_success": true,
      "job_names": ["verify", "Native review build and installed consumers on Windows (coverage only)", "terminology", "Required consolidated verification verdict"],
      "url": "https://github.com/zarc-labs/OAIF/actions/runs/50343601355"
    },
    "supporting_pre_main_run": {
      "id": "50343046574",
      "name": "Standalone review verification",
      "head_sha": "234a1cda7b0d42c626701588124e78bac6c4bc66",
      "conclusion": "success",
      "verdict_job_id": "155301061507",
      "verdict_job_conclusion": "success"
    },
    "not_cited_as_verification": "no queued or in-flight run is cited anywhere in this record; every run id above was re-read as completed with a job-level conclusion before this record was written"
  },
  "executed_acts": [
    {
      "act": "annotated tag",
      "name": "v1.0.0",
      "tag_object_sha": "3ddcf0054d429db7dd034725ee8e94c7d607147b",
      "points_at": "234a1cda7b0d42c626701588124e78bac6c4bc66",
      "signed": false,
      "remote_remeasurement": "git ls-remote --tags origin after the push resolves refs/tags/v1.0.0 to 3ddcf0054d429db7dd034725ee8e94c7d607147b and refs/tags/v1.0.0^{} to 234a1cda7b0d42c626701588124e78bac6c4bc66; the release-shaped filter git ls-remote --tags origin | grep -cE 'refs/tags/(v?[0-9]|pre-|release)' moves from 0 to 2 lines (the tag object and its peeled commit)",
      "message_carries": "the owner authorization verbatim, the DELEGATED_AGENT_RELEASE_2026-12-18 token, the measured revision/tree/run/job identities, the artifact list and the what-this-is-not scope",
      "url": "https://github.com/zarc-labs/OAIF/releases/tag/v1.0.0"
    },
    {
      "act": "GitHub Release",
      "release_id": 488208468,
      "tag": "v1.0.0",
      "title": "OAIF interface library 1.0.0 — engineering / conformance candidate",
      "draft": false,
      "prerelease": true,
      "prerelease_reason": "1.0.0 is a candidate identity, not an approved normative or production release; the platform prerelease flag keeps it from being read as the latest stable release",
      "target_commitish": "234a1cda7b0d42c626701588124e78bac6c4bc66",
      "assets_count": 7,
      "assets": [
        {"name": "oaif-release-manifest.json", "size_bytes": 145089},
        {"name": "oaif-release-sbom.spdx.json", "size_bytes": 451271},
        {"name": "oaif-release-manifest.provenance.json", "size_bytes": 1360},
        {"name": "publication-checklist.json", "size_bytes": 344},
        {"name": "publication-checklist-report.json", "size_bytes": 2709},
        {"name": "release-readiness.json", "size_bytes": 138613},
        {"name": "SHA256SUMS", "size_bytes": 573}
      ],
      "url": "https://github.com/zarc-labs/OAIF/releases/tag/v1.0.0"
    },
    {
      "act": "status site publish",
      "workflow": ".github/workflows/publish-status-site.yml",
      "run_id": "50344382323",
      "head_sha": "234a1cda7b0d42c626701588124e78bac6c4bc66",
      "status": "completed",
      "conclusion": "success",
      "jobs": [
        {"id": "155305052608", "name": "Status-site generator verification", "conclusion": "success"},
        {"id": "155305053614", "name": "build", "conclusion": "success"},
        {"id": "155305284100", "name": "deploy", "conclusion": "success"}
      ],
      "live_remeasurement": "https://zarc-labs.github.io/OAIF/status.json reports revision 234a1cda7b0d42c626701588124e78bac6c4bc66, current_authority zarc-labs/ZARC, candidate_version 0.1.0-candidate.1 and every admission decision NOT RECORDED; the published page still states that no normative specification or production release is approved, which remains true of this candidate",
      "url": "https://github.com/zarc-labs/OAIF/actions/runs/50344382323"
    }
  ],
  "staged_artifact_measurement": {
    "produced_by": ".github/workflows/release-staging.yml, dispatched with revision=234a1cda7b0d42c626701588124e78bac6c4bc66",
    "run_id": "50343667874",
    "job": {"id": "155302553565", "name": "stage", "conclusion": "success"},
    "artifact_id": 17247219037,
    "artifact_name": "oaif-draft-release-staging-234a1cda7b0d42c626701588124e78bac6c4bc66",
    "downloaded_and_verified": "SHA256SUMS re-checked locally against the downloaded set: all six files OK",
    "manifest": {
      "schema": "oaif.release-manifest/1",
      "status": "DRAFT_REVIEW_ONLY",
      "source_commit": "234a1cda7b0d42c626701588124e78bac6c4bc66",
      "source_tree": "d84433dd8fb2cc293eb0ae29562f5a9b59cb697b",
      "content_digest": "24c6a38ef2a8438f328e278763e0ee4b1447696590218e3637e7230170d5abdc",
      "file_count": 609,
      "normative_admission": false,
      "production_publication_authorized": false,
      "rights_clearance": "NOT_RECORDED",
      "source_authentication": "NOT VERIFIED"
    },
    "release_readiness_artifact": "release-readiness.json is the recorded exit-2 BLOCKED output of python -m governance.release_readiness --require-production at this revision; it is published because it states the blockers, not because it clears them",
    "honesty": "these are draft, non-normative, unsigned review artifacts. Staging them is not signing them, and attaching them to a Release is not a statement that any gate they describe has passed."
  },
  "immutability": {
    "rule": "a published ref is never re-targeted",
    "consequence": "v1.0.0 and release 488208468 stay at 234a1cda7b0d42c626701588124e78bac6c4bc66 permanently. Post-release work moves main forward without moving the tag, so git describe on later main commits renders as v1.0.0-<n>-g<sha>; that gap is the accurate description of the relationship, not a defect to repair by re-pointing the tag.",
    "repair_path": "a defect found after the act is published as a later tag, never by moving this one"
  },
  "does_not_claim": [
    "no normative admission: all eight decisions in governance/admission-readiness.json remain NOT RECORDED with evidence null, and this record changes none of them",
    "no contract-rights, license, contributor-terms, namespace or trademark clearance; SPDX conclusions remain NOASSERTION and the manifest reports rights_clearance NOT_RECORDED",
    "no independent-conformance certification: the in-tree checks are review checks authored in this repository and no independent implementation run is recorded anywhere",
    "no production qualification or commercial-service readiness; production-qualification.md keeps its NOT QUALIFIED / NOT AUTHORIZED FOR PRODUCTION RELEASE status",
    "no verified signature or authenticated source: the tag object is unsigned, required_signatures is false on both protected branches, and the manifest reports source_authentication NOT VERIFIED",
    "no transfer of contract authority from zarc-labs/ZARC to OAIF; the synchronized release group remains NOT_FORMED and no consumer cutover follows",
    "no inclusion of the kilometres-to-miles correction: fix/p3-numeric-conformance (branch head 8fa3f6527baac9a2fa8e56000152b1f3b5e0d8e0, -v2 vectors with -v1 byte-frozen) stays outside this revision by the exclusion named in record 003"
  ],
  "residual_gates_open": [
    "enforce_admins is false on both protected branches against the approved no-bypass policy",
    "required_signatures is false, so the released commit and the tag carry no verified signature",
    "the maintainers team has one member, so no review of this release is independent of the author",
    "governance/admission-readiness.json branch_protection anchor remains deliberately unrefreshed pending an owner-approved anchor regeneration, which leaves the published site understating applied enforcement"
  ]
}
```

## What this record is

Record 003 is the authorization. This record is the **execution evidence** for
the three acts it authorized, and it exists because an authorization cannot be
its own proof: the release surface is remote state, so each claim below was
re-measured against GitHub after the act rather than copied from the command
that performed it.

## Measured before-and-after

| Surface | Measured for record 003 | Measured for this record |
| --- | --- | --- |
| `gh api repos/zarc-labs/OAIF/releases` | 0 | 1 (`v1.0.0`, prerelease, 7 assets) |
| release-shaped tag filter on `git ls-remote --tags origin` | 0 | `v1.0.0` tag object `3ddcf005` plus its peeled commit |
| `git ls-remote --heads origin` | main `ec01cf3d`, pre-main `c7e3acd` | main == pre-main == `234a1cda` at the moment of the act |
| `Required consolidated verification verdict` at the released revision | queued | run `50343601355`, job `155302925986` success |
| Status site revision | `4155359` | `234a1cda` |

The promotion was a fast-forward: ancestry was proven before the ref update, so
nothing was discarded, and `delete_branch_on_merge` is `false` on this repository,
so `pre-main` survives the promotion.

## What changes in the repository text

Several records asserted, in the present tense, that no version tag and no
GitHub Release exist. That was true when measured and is false now, so
`governance/production-qualification.md`, the `CHANGELOG.md` preamble,
`docs/semantic-release-scope-review.md` and the `README.md` version paragraph are
reconciled to the state above. Records 001, 002 and 003 are **not** rewritten:
their assertions are dated and scoped to the instant they were measured, and
record 003's `release_performed: false` remains correct, because a decision
record cannot perform a release — the tag object and the Release do that, and
this record is the evidence that they exist.

## Limits

This record proves that three mechanical acts happened at one green revision. It
carries no admission, clearance, certification, signature or production
meaning, and it cannot be read forward to a normative or production publication,
which remains unauthorized and gated on the eight `NOT RECORDED` decisions.
