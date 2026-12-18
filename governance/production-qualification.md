# Production qualification — baseline evidence and open gates

Status: **NOT QUALIFIED / NOT AUTHORIZED FOR PRODUCTION RELEASE**.

Baseline: `95b7604f235c10a25fb16bbd111d4be4e2e87de1` (main, 2026-12-14).
This record supports #25, #24, #23 and #16 without changing normative authority.

## Observed baseline

- Recursive repository tree: 29 tracked files, not truncated. The OAIF-local disposition ledger records provisional roles and retention recommendations; coverage is not equivalent to exhaustive semantic or legal review.
- The `pre-1.0.0` prerelease that this baseline recorded pointed to commit `088d70c2e30953c09c46e988a8ce422d35174402`. **No tag and no GitHub Release is currently published for this repository.** The estate-wide tag purge of 2026-12-18 removed `pre-1.0.0`, and because deleting a tag also deletes the GitHub Release attached to it, the prerelease listing recorded here is gone with it. Re-checked on 2026-12-18: `gh api repos/zarc-labs/OAIF/tags` and `gh api repos/zarc-labs/OAIF/releases` both return an empty list, and `git ls-remote --tags origin` resolves nothing. There is therefore no ref to preserve; the earlier instruction in this line named a ref that cannot be fetched. What is preserved instead is the **commit**: `088d70c2` remains reachable in history and is the durable pointer to that revision. Publishing a `1.0.0` tag is an owner release action and is not authorized here; product 1.0.0 is a possible future version, not authorized.
- [Standalone main run 49399874245](https://github.com/zarc-labs/OAIF/actions/runs/49399874245) succeeded at the baseline commit. Job 152046451854 reports 49 tests, two byte-identical review ZIP builds, checksum verification, isolated archive inspection, and artifact upload. Artifact 16813505505 is a non-normative review bundle, not a production deliverable.
- Tested environment: CPython 3.12 on Ubuntu 24.04 with the workflow's hash-pinned verification dependencies. No other supported production platform is established.
- Main and pre-main branch metadata reported protected=false and no required status contexts; ruleset listing was empty. Detailed branch protection read returned HTTP 403 for the integration. No enforcement is asserted.
- A local clone attempt failed because the execution environment could not resolve github.com. Independent fresh-checkout testing and full semantic audit remain outstanding.

## Production gate disposition

| Gate | State | Evidence or required next action |
| --- | --- | --- |
| Version/history preservation | BASELINE OBSERVED | No tag or GitHub Release is published, so there is no ref to retain; preserve the recorded commit identities and the independently versioned contract IDs, and obtain explicit version approval before any tag is created. |
| Product scope/platforms | BLOCKED | Approve admitted normative contract inventory and actual supported environments. |
| Candidate source package reproducibility | REVIEW ONLY PASS | Baseline workflow; existing experimental schema only. |
| Production package, generated bindings, documentation, release notes, SBOM, provenance and checksums | BLOCKED | Establish approved normative scope and redistribution rights before building production artifacts. Do not invent bindings or dependencies. |
| Offline verification and positive/negative/boundary checks | REVIEW ONLY PASS | Baseline synthetic review workflow; independent production contract verification still required. |
| Full-tree structural closure | OPEN | Provisional local file dispositions; complete full source review, dependency/caller analysis and fresh-checkout testing. |
| Branch policy enforcement | BLOCKED | Administrator must apply PR and actual verify context requirements on both branches, then verify settings. |
| Rights, namespace, trademark, contributor/license terms and independent normative review | BLOCKED | Record authorized decisions with exact artifact scope and evidence in a reviewed admission transition. Existing candidate MIT notice is not a blanket grant. |
| Downstream immutable pins and compatibility | BLOCKED | Coordinate ZARC #1231, #1229 and ZARC-Studio #477; preserve current ZARC authority. |
| Publication authorization | BLOCKED | Obtain explicit authorized release decision after applicable mandatory gates pass. |

No production, safety-critical, certification or normative claim follows from a review test pass. Do not close the four issues solely on the basis of this record.

## Subsequent project direction (2026-12-14)

The [project policy decision](project-policy-decision.json) records user approval of the 1.0.0 target, prospective governance, licensing and contribution policy, and preparation of production artifacts and consumer migration. Publication is conditional on applicable gates, not an authorization for a specific revision. The baseline observations above remain historical evidence. Promotion PR #37 merged at `d11a49b60495e3e5b11370abdfa7abcff0c778ed` following a successful 52-test standalone run 49407356562. No production qualification is inferred.
