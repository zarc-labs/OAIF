# Production qualification — baseline evidence and open gates

Status: **NOT QUALIFIED / NOT AUTHORIZED FOR PRODUCTION RELEASE**.

Baseline: `95b7604f235c10a25fb16bbd111d4be4e2e87de1` (main, 2026-12-14).
This record supports #25, #24, #23 and #16 without changing normative authority.

## Observed baseline

- Recursive repository tree: 29 tracked files, not truncated. The OAIF-local disposition ledger records provisional roles and retention recommendations; coverage is not equivalent to exhaustive semantic or legal review.
- The `pre-1.0.0` prerelease that this baseline recorded pointed to commit `088d70c2e30953c09c46e988a8ce422d35174402`. **No version tag and no GitHub Release is published for this repository.** The estate-wide tag purge of 2026-12-18 removed `pre-1.0.0`, and because deleting a tag also deletes the GitHub Release attached to it, the prerelease listing recorded here is gone with it. Re-checked again on 2026-12-18T15:48Z: `gh api repos/zarc-labs/OAIF/releases` → `0`, and `git ls-remote --tags origin` resolves **11 refs, none of them a version tag** — all 11 are non-version `archive/2026-12-18/**` WIP snapshot tags (`gh api repos/zarc-labs/OAIF/tags --jq '.[].name'`), and filtering those out leaves 0 (`git ls-remote --tags origin | grep -cE 'refs/tags/(v?[0-9]|pre-|release)'` → **0**). An earlier revision of this line asserted that the tag and release lists were both empty; that absolute wording became false the moment the archive refs were pushed, so it is restated here as *no version tag*, which is the claim that matters. There is therefore no release ref to preserve; the durable pointer to that revision remains the **commit** `088d70c2`, which is still reachable in history. Publishing a `1.0.0` tag is an owner release action and is not authorized here; product 1.0.0 is a possible future version, not authorized.
- [Standalone main run 49399874245](https://github.com/zarc-labs/OAIF/actions/runs/49399874245) succeeded at the baseline commit. Job 152046451854 reports 49 tests, two byte-identical review ZIP builds, checksum verification, isolated archive inspection, and artifact upload. Artifact 16813505505 is a non-normative review bundle, not a production deliverable.
- Tested environment: CPython 3.12 on Ubuntu 24.04 with the workflow's hash-pinned verification dependencies. No other supported production platform is established.
- At the baseline the main and pre-main branch metadata reported protected=false with no required status contexts, and the detailed branch protection read returned HTTP 403 for the integration. **That observation no longer describes the live repository and no enforcement is inferred from it in either direction.** Re-read 2026-12-18T15:47Z with an administrator-scoped token: `gh api repos/zarc-labs/OAIF/branches/pre-main/protection` and `.../branches/main/protection` both return `required_status_checks.strict: true` with context `["Required consolidated verification verdict"]`, `require_code_owner_reviews: true`, `required_approving_review_count: 1`, `dismiss_stale_reviews: true`, `required_conversation_resolution: true`, `allow_force_pushes: false`, `allow_deletions: false`; `gh api repos/zarc-labs/OAIF/rulesets` → `0`. The genuinely unmet parts remain: `enforce_admins: false` on both branches (contradicting the approved policy's no-admin-bypass element), `required_signatures: false`, and 27 unresolved `CODEOWNERS` rules (`gh api repos/zarc-labs/OAIF/codeowners/errors`) that make the required code-owner review route to nobody. Full values in `governance/branch-protection-enforcement.json`.
- A local clone attempt failed because the execution environment could not resolve github.com. Independent fresh-checkout testing and full semantic audit remain outstanding.

## Production gate disposition

| Gate | State | Evidence or required next action |
| --- | --- | --- |
| Version/history preservation | BASELINE OBSERVED | No version tag and no GitHub Release is published (11 non-version `archive/2026-12-18/**` snapshot tags exist; re-measured 2026-12-18T15:48Z), so there is no release ref to retain; preserve the recorded commit identities and the independently versioned contract IDs, and obtain explicit version approval before any tag is created. |
| Product scope/platforms | BLOCKED | Approve admitted normative contract inventory and actual supported environments. |
| Candidate source package reproducibility | REVIEW ONLY PASS | Baseline workflow; existing experimental schema only. |
| Production package, generated bindings, documentation, release notes, SBOM, provenance and checksums | BLOCKED | Establish approved normative scope and redistribution rights before building production artifacts. Do not invent bindings or dependencies. |
| Offline verification and positive/negative/boundary checks | REVIEW ONLY PASS | Baseline synthetic review workflow; independent production contract verification still required. |
| Full-tree structural closure | OPEN | Provisional local file dispositions; complete full source review, dependency/caller analysis and fresh-checkout testing. |
| Branch policy enforcement | PARTIALLY APPLIED — NOT INDEPENDENT | Applied and re-read 2026-12-18 on both branches: 1 required approving review, required code-owner review, required context "Required consolidated verification verdict" with `strict`, resolved conversations, force-push and deletion prohibited. Outstanding and administrator-owned: `enforce_admins` is `false` against the approved no-bypass policy, and all 27 `CODEOWNERS` rules are unresolved `Unknown owner` errors, so required code-owner review routes to nobody. Even with both fixed, `gh api orgs/zarc-labs/teams/maintainers/members` returns one member, so a review obtained here cannot be independent of the author. |
| Rights, namespace, trademark, contributor/license terms and independent normative review | BLOCKED | Record authorized decisions with exact artifact scope and evidence in a reviewed admission transition. Existing candidate MIT notice is not a blanket grant. |
| Downstream immutable pins and compatibility | BLOCKED | Coordinate ZARC #1231, #1229 and ZARC-Studio #477; preserve current ZARC authority. |
| Publication authorization | BLOCKED | Obtain explicit authorized release decision after applicable mandatory gates pass. |

No production, safety-critical, certification or normative claim follows from a review test pass. Do not close the four issues solely on the basis of this record.

## Subsequent project direction (2026-12-14)

The [project policy decision](project-policy-decision.json) records user approval of the 1.0.0 target, prospective governance, licensing and contribution policy, and preparation of production artifacts and consumer migration. Publication is conditional on applicable gates, not an authorization for a specific revision. The baseline observations above remain historical evidence. Promotion PR #37 merged at `d11a49b60495e3e5b11370abdfa7abcff0c778ed` following a successful 52-test standalone run 49407356562. No production qualification is inferred.
