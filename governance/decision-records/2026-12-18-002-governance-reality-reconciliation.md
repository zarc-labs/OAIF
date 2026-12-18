# 2026-12-18-002 — Governance state re-recorded against measured reality

Extends `2026-12-18-001-release-claim-scoping.md`; it does not supersede it.
Record 001 remains `ACCEPTED` and in force. This record exists because a
read-only re-measurement of the live estate at `ec01cf3d` on 2026-12-18 found
governance records whose assertions no longer matched the repository they
describe, and found eight admission gates that were recorded as `NOT RECORDED`
without saying **who** must act, **with what artifact**, or **what measurable
fact blocks them today**. It closes nothing.

```json
{
  "schema": "oaif.governance-reality-reconciliation/1",
  "record": "governance/decision-records/2026-12-18-002-governance-reality-reconciliation.md",
  "date": "2026-12-18",
  "status": "ACCEPTED",
  "status_meaning": "the measurements and the claim scoping below are recorded and in force; no admission, clearance, review, approval or release is authorized by this status",
  "normative_admission": false,
  "release_performed": false,
  "publication_authorized": false,
  "gates_closed": 0,
  "provenance": {
    "record_type": "DELEGATED_AGENT",
    "token": "DELEGATED_AGENT_MEASUREMENT_2026-12-18",
    "authority": "delegated implementation agent on branch fix/p3-governance-records of zarc-labs/OAIF; owner delegation of 2026-12-18 (chat), verbatim: \"I am autherizing everything and you can take recommneded decisions on behalf of me\"; executed by a delegated agent; no human reviewer identity is recorded",
    "disposition_rule": "this record carries no reviewer, approver, sign-off or acceptance-date field, per the estate standing rule; every actor below is an actor CLASS, not a named person",
    "measurement_mode": "read-only remote measurement only: gh api GET requests, git ls-remote, wc -l and greps. No repository setting, branch protection, team permission, tag, release or Pages state was read-modified or written by this record."
  },
  "measured_at_revision": "ec01cf3d0096f680360e07fe974ad17ef9d1705a",
  "measurement_window_utc": "2026-12-18T15:47Z to 2026-12-18T15:57Z",
  "extends": "governance/decision-records/2026-12-18-001-release-claim-scoping.md",
  "admission_gates": [
    {
      "name": "contract-rights",
      "state": "NOT RECORDED",
      "evidence": null,
      "actor_class": "legal counsel (per-artifact rights opinion) + org owner (acceptance of that opinion)",
      "evidence_artifact_required": "a per-artifact rights register covering every path in the release matrix, each row carrying identified origin, applicable license, copyright holder, confirmed redistribution right and the counsel or holder statement that establishes it, accepted by an owner decision record. LICENSING.md requires per-artifact verification; an aggregate 'we believe this is Apache-2.0' is not that artifact.",
      "measured_blocker": "governance/release_readiness.py measures normative_admitted 0 and rights_cleared 0; unresolved SPDX conclusions remain NOASSERTION; the candidate's MIT notice is explicitly not a blanket grant",
      "achievable_today": false,
      "why_not": "An agent cannot author a rights opinion about material it does not own. Fabricating the register would be the precise failure mode record 001 was written to prevent."
    },
    {
      "name": "public-namespace",
      "state": "NOT RECORDED",
      "evidence": null,
      "actor_class": "org owner, informed by legal counsel",
      "evidence_artifact_required": "an owner decision record fixing the public identity set (name 'Open Automotive Interface Framework', short form OAIF, prefixes oaif_, oaif::, oaif/) as reserved and published, with the namespace policy in GOVERNANCE.md marked admitted rather than proposed.",
      "measured_blocker": "the namespace exists only as declared intent; GOVERNANCE.md still words it 'no automatic rename (policy decision)' and the product identity is carried by a version declaration with no published release behind it",
      "achievable_today": false,
      "why_not": "Requires the owner's act, which the 2026-12-18 delegation was explicitly scoped not to spend on admission (record 001, 'What this decision does NOT decide')."
    },
    {
      "name": "trademark-clearance",
      "state": "NOT RECORDED",
      "evidence": null,
      "actor_class": "external trademark counsel + org owner",
      "evidence_artifact_required": "a counsel search and written opinion for 'OAIF' and 'Open Automotive Interface Framework' in the intended classes and jurisdictions, plus the owner's acceptance of that opinion recorded as a decision.",
      "measured_blocker": "no search, opinion or acceptance exists anywhere in this repository or its registers",
      "achievable_today": false,
      "why_not": "External professional work; cannot be produced inside the repo. NOT_ACHIEVABLE_TODAY."
    },
    {
      "name": "license-and-contributor-terms",
      "state": "NOT RECORDED",
      "evidence": null,
      "actor_class": "legal review accepted by the org owner; enforcement by a repository administrator",
      "evidence_artifact_required": "final contributor-terms text (DCO 1.1 or a CLA) with the enforcement mechanism named and configured, plus per-artifact license conclusions closing the NOASSERTION rows.",
      "measured_blocker": "the DCO is mandated by CONTRIBUTING.md but is unenforced on the command-line path: web_commit_signoff_required true covers web-authored commits, no dco.yml exists in .github/, required_signatures false on both branches, and only 4 of the last 15 commits carried a Signed-off-by trailer at ec01cf3d (git log -15 --format=%B | grep -ci signed-off-by; the count moves with every commit, so re-run it)",
      "achievable_today": false,
      "why_not": "Two different actors are needed: counsel/owner for the terms, administrator for the mechanism. The measurement above is the honest current state, not a partial pass."
    },
    {
      "name": "semantic-and-compatibility-review",
      "state": "NOT RECORDED",
      "evidence": null,
      "actor_class": "a reviewer independent of the author (person or body outside the single-member org)",
      "evidence_artifact_required": "a review record per draft contract naming an independent reviewer principal, the exact revision reviewed, the findings and their disposition.",
      "measured_blocker": "independence is arithmetically unavailable: orgs/zarc-labs/members -> 1 human (NewtonRedRing), teams/maintainers/members -> 1, contributors NewtonRedRing 424 + dependabot[bot] 6, and merged PRs #180, #182 and #183 each carry 0 reviews with author == merged_by. Cross-repo semantic overlap is also thin and unreviewed: OAIF's 26 local outcome tokens share only 4 with ZARC's 9-member enum zarc_result (OK, INVALID, INCOMPATIBLE, UNAVAILABLE; union 33), and OAIF holds 1 of the 16 interface schema files the consumers actually ship.",
      "achievable_today": false,
      "why_not": "NOT_ACHIEVABLE_TODAY with this membership. Adding a second human reviewer is an org-owner action; this record refuses to dress a self-review up as an independent one."
    },
    {
      "name": "independent-conformance",
      "state": "NOT RECORDED",
      "evidence": null,
      "actor_class": "an independent implementing body (a second implementation of the same contracts)",
      "evidence_artifact_required": "a conformance execution report from an implementation not authored in this repository, against pinned published artifacts, including negative and boundary cases.",
      "measured_blocker": "only in-tree review checks exist; no external implementation run is recorded anywhere, and there is no published artifact to run against because there is no version tag or release (0 version tags, 0 releases measured 2026-12-18T15:48Z)",
      "achievable_today": false,
      "why_not": "Depends on release-authorization and on an external body; both absent. This gate cannot be closed by writing a better in-tree checker."
    },
    {
      "name": "release-authorization",
      "state": "NOT RECORDED",
      "evidence": null,
      "actor_class": "org owner (explicit release decision), executed by a repository administrator",
      "evidence_artifact_required": "a dated owner release decision naming the exact revision and artifact set, plus the tag/release/asset publication record it authorizes.",
      "measured_blocker": "project-policy-decision.json execution still has production_qualified false and publication_authorized_for_specific_revision false; both --require-production preflights exit 2; CHANGELOG.md and GOVERNANCE.md describe 1.0.0 as a version declaration only",
      "achievable_today": false,
      "why_not": "The live surface already proves non-authorization: gh api repos/zarc-labs/OAIF/releases -> 0 and no version tag exists. Publishing one here would be the act this gate forbids."
    },
    {
      "name": "consumer-cutover",
      "state": "NOT RECORDED",
      "evidence": null,
      "actor_class": "coordinated org owners of ZARC and ZARC-Studio, on coordinated release decisions in ZARC #1231 (through #1219) and the Studio equivalents",
      "evidence_artifact_required": "matching consumer-side decision records that move contract authority to OAIF at pinned immutable revisions, plus three-repository revision pins and actual execution evidence per governance/consumption-pin-manifest.json required_consumer_steps.",
      "measured_blocker": "authority remains zarc-labs/ZARC by every consumer's own record: both consumers still pin OAIF 9040bd3f0000dbefe908f42ac562205a54b2f9c0 in docs/oaif-review-pin.json:4 at their live main tips (ZARC 389270685037..., Studio 80f760370520..., re-read 2026-12-18T15:49Z), that pin is 508 OAIF commits behind HEAD (git rev-list --count 9040bd3f..HEAD) while ZARC itself moved 812 commits and Studio 1102 commits since 2026-12-14, and OAIF carries 1 of the 16 schema files both consumers distribute (16/16 byte-identical between interfaces/schemas/** and contracts/zarc-interfaces/**)",
      "achievable_today": false,
      "why_not": "No OAIF-side act performs it. The measured pin staleness is the opposite of a cutover: the consumers have not moved at all, and each touched its pin file exactly once (ZARC 170c3fbb, Studio 6c085691, both 2026-12-14)."
    }
  ],
  "admin_action_required": [
    {
      "finding": "OAIF-G01",
      "gap": "all 27 CODEOWNERS rules report Unknown owner, so required code-owner review routes to nobody",
      "command": "gh api -X PUT orgs/zarc-labs/teams/maintainers/repos/zarc-labs/OAIF -f permission=maintain",
      "consequence": "grants the closed team a role on the repository; expected to clear all 27 errors. It does NOT create review independence: the team has one member who is also the sole author.",
      "performed_by_this_record": false
    },
    {
      "finding": "OAIF-G02",
      "gap": "no independent approver exists",
      "command": "gh api -X PUT orgs/zarc-labs/teams/maintainers/memberships/<second-human-username> -f role=member",
      "consequence": "the precondition for ever satisfying 'one independent approval' honestly; until then every claim of independent review must stay negated.",
      "performed_by_this_record": false
    },
    {
      "finding": "OAIF-G05",
      "gap": "enforce_admins false while the approved policy prohibits administrator bypass",
      "command": "gh api -X PUT repos/zarc-labs/OAIF/branches/<branch>/protection ... enforce_admins.enabled=true",
      "consequence": "with one human and required_approving_review_count 1 this makes every PR unmergeable. Must follow the second-reviewer action, never precede it. Already adjudicated as option-3-keep-current-state in governance/branch-protection-enforcement.json.",
      "performed_by_this_record": false
    },
    {
      "finding": "OAIF-G08",
      "gap": "DCO mandate without a signature or bot mechanism",
      "command": "gh api -X PUT repos/zarc-labs/OAIF/branches/<branch>/protection/required_signatures -f enabled=true",
      "consequence": "rejects commits lacking a verified cryptographic signature, which is stricter than the DCO and would reject most existing history on future operations. Owner decision, not a documentation fix; alternatively install a DCO check app, which is a third-party grant.",
      "performed_by_this_record": false
    },
    {
      "finding": "OAIF-G12",
      "gap": "SECURITY.md links private vulnerability reporting while the feature is disabled",
      "command": "gh api -X PATCH repos/zarc-labs/OAIF/private-vulnerability-reporting",
      "consequence": "enables the confidential intake form; SECURITY.md and governance/maintenance-review-model.json then need their NOT_VERIFIED/disabled wording replaced by a dated read-back. Requires enabling Discussions or sponsor settings depending on plan.",
      "performed_by_this_record": false
    }
  ],
  "stop_and_report": [
    {
      "finding": "OAIF-G03 / X10 and part of OAIF-G05",
      "target": "governance/admission-readiness.json",
      "requested": "add actor class, required evidence artifact and measured blocker to each of the eight gate rows, and correct branch_protection away from ADMINISTRATION REQUIRED",
      "not_done": true,
      "blocking_gates": [
        "tests/test_admission_readiness.py:36 asserts each decision dict equals exactly {\"state\": \"NOT RECORDED\", \"evidence\": null}, so any truthful enrichment of a gate row fails CI",
        "tests/test_admission_readiness.py:37-42 asserts branch_protection equals exactly {main: ADMINISTRATION REQUIRED, pre-main: ADMINISTRATION REQUIRED, ...}, a value measured false on 2026-12-18 (both branches are protected)",
        "tests/test_semantic_release_scope.py check_pin requires HEAD bytes of governance/admission-readiness.json to equal the release-scope anchor blob 3ad1c0c34bca155f97ead4cb216c41d5fdcebff5 (governance/semantic-release-scope-review.json anchors); git hash-object confirms HEAD is still that blob, so ANY byte change fails",
        "five further governed records pin that same blob (governance/2026-12-16-exact-main-review-register.json, governance/branch-protection-enforcement.json, governance/semantic-release-scope-review.json, requirements/draft-increment-01/review-evidence-index.json, requirements/draft-increment-01/review-trace-reconciliation-029.json)"
      ],
      "assessment": "This is the stop-and-report condition: the gate asserts a value that the live repository contradicts, so leaving it byte-identical preserves a false claim. The file was therefore NOT edited and no gate was weakened or deleted. The truthful per-gate content requested by OAIF-G03 lives in the admission_gates array of this record instead, which is additive and breaks nothing.",
      "owner_action_required": "owner-approved regeneration of the release-scope anchor: re-pin governance/semantic-release-scope-review.json anchors to the corrected admission-readiness bytes, then update the branch_protection block and the tests/test_admission_readiness.py expected dictionary in the same reviewed change. Until then the stale ADMINISTRATION REQUIRED value is understated, not overstated: it claims less enforcement than exists."
    }
  ],
  "not_claimed": [
    "no admission gate is closed, cleared, advanced or scheduled by this record; gates_closed is 0",
    "no tag, GitHub Release or release asset of a release shape exists or is created here; the only refs on the remote are 11 non-release archive/2026-12-18/** work-in-progress rescue snapshots (re-measured 2026-12-18: gh api repos/zarc-labs/OAIF/git/refs/tags -> 11, gh api repos/zarc-labs/OAIF/releases -> 0, git ls-remote --tags origin -> 11 archive refs, 0 version-shaped)",
    "no approval, clearance, reviewer identity, review date or satisfied gate is recorded here; every actor above is an actor class, not a person who acted",
    "no repository setting was changed by this record; every command in admin_action_required is unexecuted",
    "this record is not a publication act and authorizes none"
  ]
}
```

## Why these records were wrong

Every finding fixed on this branch has the same shape: a record stated a fact
about the live estate, the estate moved, and nothing in CI re-measured the fact.
The gates here are deliberately weak in exactly one place — a governance
document's prose about GitHub is checked by no test, because a test cannot be
trusted to reach the network. The mitigation adopted is to write the measuring
**command** next to every measured value, so the next reader can re-check in one
line instead of trusting a sentence.

## Measurements recorded (commands and dates)

All between 2026-12-18T15:47Z and 15:57Z, against `ec01cf3d`, read-only.

| Fact | Command | Result |
| --- | --- | --- |
| CODEOWNERS rules unresolved | `gh api repos/zarc-labs/OAIF/codeowners/errors --jq '[.errors[]\|{line,kind}] \| length'` | **27**, kinds `["Unknown owner"]`; file has exactly 27 rules (43 non-empty lines, first rule at `:11`) |
| Team exists | `gh api orgs/zarc-labs/teams` | `slug maintainers`, `id 21239784`, `privacy closed` |
| Team has no repo grant | `gh api orgs/zarc-labs/teams/maintainers/repos --jq 'length'` | **0** |
| Team absent from repo | `gh api repos/zarc-labs/OAIF/teams/maintainers` | **HTTP 404** |
| Root cause | — | missing repository write grant, **not** handle form and **not** path form: the org-slug/team-slug handle is correct and all 20 referenced directories (19 top-level plus `.github/workflows/`) and 6 referenced root files exist in the tracked tree |
| Would the errors clear without admin action | — | **No.** Nothing inside `CODEOWNERS` is genuinely wrong, so no edit to it can resolve 27 `Unknown owner` errors. The file was annotated, not rewritten. |
| Org membership | `gh api orgs/zarc-labs/members --jq '[.[].login]'` | `["NewtonRedRing"]` — one human |
| Team membership | `gh api orgs/zarc-labs/teams/maintainers/members --jq '[.[].login]'` | `["NewtonRedRing"]` — one member |
| Contributors | `gh api 'repos/zarc-labs/OAIF/contributors?anon=1'` | NewtonRedRing 424, dependabot[bot] 6 |
| Branch protection is applied | `gh api repos/zarc-labs/OAIF/branches/{main,pre-main}/protection` | both: `strict true`, context `["Required consolidated verification verdict"]`, `require_code_owner_reviews true`, `required_approving_review_count 1`, `dismiss_stale_reviews true`, `require_last_push_approval false`, `required_conversation_resolution true`, `allow_force_pushes false`, `allow_deletions false` |
| Rulesets | `gh api repos/zarc-labs/OAIF/rulesets --jq 'length'` | 0 |
| Admin bypass still open | same, `.enforce_admins.enabled` | **false** on both branches |
| Signatures off | `gh api repos/zarc-labs/OAIF/branches/main/protection/required_signatures` | `{"enabled": false}` (same for pre-main) |
| Tags | `gh api repos/zarc-labs/OAIF/tags`; `git ls-remote --tags origin` | **11 refs, 0 version tags** — all `archive/2026-12-18/**`; `grep -cE 'refs/tags/(v?[0-9]\|pre-\|release)'` → 0 |
| Releases | `gh api repos/zarc-labs/OAIF/releases --jq 'length'` | 0 |
| Web sign-off | `gh api repos/zarc-labs/OAIF --jq .web_commit_signoff_required` | **true** (changed since the review baseline, where it was false) |
| DCO bot config | `ls .github` | `ISSUE_TEMPLATE PULL_REQUEST_TEMPLATE.md dependabot.yml workflows` — **no `dco.yml`** |
| Sign-off in history | `git log -15 --format=%B \| grep -ci signed-off-by` | **4 of 15** at `ec01cf3d`; the figure is revision-bound and re-counted by any later commit |
| Real PR reviews | `gh api repos/zarc-labs/OAIF/pulls/{180,182,183}/reviews` | `[]` on all three; `author == merged_by == NewtonRedRing` on all three |
| Private vuln reporting | `gh api repos/zarc-labs/OAIF/private-vulnerability-reporting` | `{"enabled": false}` |
| Community health | `gh api repos/zarc-labs/OAIF/community/profile` | `health_percentage 87`, `issue_template null` |
| GOVERNANCE.md length | `wc -l GOVERNANCE.md` | **136** at `ec01cf3d` before this wave (record 001-era text and `branch-protection-enforcement.json` both still say 119); **214** after this wave's corrections |
| Consumer pins | `gh api repos/zarc-labs/{ZARC,ZARC-Studio}/contents/docs/oaif-review-pin.json?ref=main` | both still pin OAIF `9040bd3f0000dbefe908f42ac562205a54b2f9c0` (line 4) |
| Consumer tips | `gh api repos/zarc-labs/ZARC/commits/main --jq .sha` | ZARC `3892706850379f6778a637a692e417006647ab05`; Studio `80f7603705200dae1499c56911008b54a870ee57` |
| Pin staleness | `git rev-list --count 9040bd3f..HEAD` | **508** OAIF commits behind |
| Consumer movement | `gh api 'repos/zarc-labs/<r>/commits?since=2026-12-14T00:00:00Z'` (paginated) | ZARC **812**, Studio **1102** commits since 2026-12-14 — the brief's "one commit each since 2026-12-14" is true **only of the pin file** (ZARC `170c3fbb`, Studio `6c085691`, both 2026-12-14), not of repository activity |
| Shared schema coverage | `gh api repos/zarc-labs/ZARC/git/trees/389270685037?recursive=1` joined to the Studio tree on relative path | ZARC `interfaces/schemas/**` = 16 JSON, Studio `contracts/zarc-interfaces/**` = 16 JSON, **16/16 byte-identical by blob**; OAIF holds **1 of 16** (`engineering-exchange/delivery.json` == `candidates/0.1.0-candidate.1/delivery.json`, blob `d7fc54c0f0013a63def86912b30d84865991aadb`) |
| Outcome overlap | `enum zarc_result` at `src/runtime/core/include/zarc/core.h:23` vs `idl/draft-common-outcome-model-v1.json` `local` values | ZARC 9 members; OAIF 26 string tokens (28 values with 2 boolean rows); **intersection 4** (`OK`, `INVALID`, `INCOMPATIBLE`, `UNAVAILABLE`), union 33 |
| Cutover counts | `python -c "import json;d=json.load(open('governance/codename-cutover-decision-2026-12-18.json'));print(len(d['renames']),len(d['preserved_immutable_vectors']))"` | **104 19** (sum 123); `ls test-vectors/ \| grep -cE '^(d\|e)[0-9]{2}-.*-v1\.json$'` → **19**, and 19 also at the map's own revision `5c43591` |
| Track-report readers | grep census over `*.py`, `*.cmake`, `*.txt`, `*.yml` | 20 files: **4 read**, **16 with zero readers**; `numeric-semantics-ownership.json` has none |

## What changed in the prose, and what did not

Re-recorded: `GOVERNANCE.md` (Ownership; contribution/review model; new "What is
configured but NOT achievable" section), `CODEOWNERS` (header annotation only —
no rule changed), `CONTRIBUTING.md` (DCO and review sections), `SECURITY.md`
(draft-not-normative wording; disabled private reporting), `CHANGELOG.md`
(the `[1.0.0]` lead sentence no longer calls 1.0.0 a product release),
`governance/production-qualification.md` (version-tag and branch-protection
observations), `governance/branch-protection-enforcement.json`
(`reverification_2026_12_18`), `governance/consumption-pin-manifest.json`
(observation basis and remote re-verification),
`governance/maintenance-review-model.json` (channel measurements),
`docs/codename-rename-map.md` (106/17 → 104/19), `docs/README.md` (track-report
informational status), `docs/standards/naming-exceptions.json` (owner field),
and the absolute tag census in `governance/decision-records/2026-12-18-001-release-claim-scoping.md`
(finding 1 item 2, findings 3/4/5 and its `not_claimed` row are restated as
*no version tag / no GitHub Release*, with the 11 `archive/2026-12-18/**` refs
recorded; record 001 stays `ACCEPTED` and in force — only its stale measurement
wording is corrected, which is why it is not `SUPERSEDED`).

Unchanged on purpose: `governance/admission-readiness.json` (see
`stop_and_report`), `specifications/*`, `conformance/*`, `metamodel/*`, `idl/*`,
`.github/workflows/*`, and every live GitHub setting.

## Enforcement

No test enforces the prose of `GOVERNANCE.md`, `CONTRIBUTING.md` or
`SECURITY.md` against the live estate; a CI job cannot be trusted to reach the
network. The durable part of this record is therefore the command column above:
each measured claim can be re-derived in one line, and `tests/test_release_claim_scoping.py`
continues to gate this directory's naming convention, index rows and the absence
of fabricated disposition fields.

## Limitations

- Point-in-time: GitHub settings were read by one delegated agent with an
  administrator-scoped token on 2026-12-18; nothing here is a subscription to
  that state.
- Record 001's finding 4 judged the CHANGELOG lead sentence "honest as
  qualified"; this wave disagrees about the first five words and rewrote them.
  This wave also corrects record 001's tag census wording, which asserted an
  empty tag list ("0 tags") that the `archive/2026-12-18/**` rescue
  re-publication made false; its decision content, gate enumeration and status
  are untouched and record 001 stays `ACCEPTED`.
- `governance/build_consumption_pins.py` still shells into sibling checkouts and
  silently degrades to `NOT_VERIFIED_SIBLING_ABSENT`; that file belongs to another
  agent this wave, so the required change is reported in
  `governance/consumption-pin-manifest.json` (`consumer_observations_method`)
  rather than made here.
