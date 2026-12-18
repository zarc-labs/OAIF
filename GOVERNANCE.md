# Governance

This document summarizes the governance records that already exist in this
repository. It introduces no new policy.
`governance/authority-index.json` (schema `oaif.governance-authority-index/1`,
gated by `tests/test_authority_index.py`) is the authoritative statement of
**which register governs which question** and of the precedence between them;
the files linked below remain the authoritative records for their own content.

## Authority and status

- Project direction is **approved**: `governance/project-policy-decision.json`
  (schema `oaif.project-policy-decision/1`, date 2026-12-14, status
  `APPROVED_PROJECT_DIRECTION`). Name: Open Automotive Interface Framework
  (OAIF); architecture: vendor-neutral implementation-independent
  specifications and conformance.
- The direction is **not** a blanket license grant, trademark clearance,
  normative contract admission, API rename, certification or release approval
  (`README.md`). Execution flags in the policy decision record
  `production_qualified: false`, `publication_authorized_for_specific_revision:
  false`, `normative_admission: false`; current contract authority remains
  `zarc-labs/ZARC`.
- Outstanding gates recorded in the policy decision: trademark/name clearance,
  individual rights and normative contract admission, actual administration
  enforcement, independent semantic and conformance review, production artifact
  scope and qualification, immutable release and consumer compatibility, and
  the exact-revision publication decision. The per-decision state is tracked in
  `governance/admission-readiness.json`.

## Ecosystem roles

Per `README.md`: OAIF's proposed role is the authority for reviewed,
rights-cleared public interoperability definitions. That is a target, not a
recorded state: review is recorded only for the draft surfaces, and rights
clearance is `NOT_RECORDED` (see
`governance/authority-index.json`, which makes `publication_authorization`
authoritative for no register, and `LICENSING.md`).
ZARC is the reference implementation and
runtime platform and retains its present contract authority until an approved
cutover; ZARC-Studio is engineering workbench, simulation orchestration and
digital twin tooling. OAIF must remain independently consumable and testable
without either product checkout. The controlling transition is ZARC #1231,
coordinated through ZARC #1219.

## Licensing

- Default for eligible new code and specifications: Apache-2.0, per the
  2026-12-15 licensing amendment (`governance/licensing-policy-amendment.json`,
  `LICENSE`). Eligibility requires per-artifact rights and provenance
  verification.
- Existing product contracts, licenses (including the MIT-licensed review
  candidate `0.1.0-candidate.1`) and published versions remain unchanged until
  separately cleared and explicitly migrated (`README.md`).

## Contribution and review model

Per `CONTRIBUTING.md` and the policy decision:

- Contributions use the Developer Certificate of Origin (DCO 1.1); a sign-off
  is not an independent rights clearance or cryptographic signature.
- Focused pull requests target `pre-main`; promotion to `main` is by PR.
- Branch protection is **applied on both `main` and `pre-main`** and was
  re-read live on 2026-12-18 (commands and values in
  `governance/branch-protection-enforcement.json`, `reverified_2026_12_18`):
  required workflow context "Required consolidated verification verdict" with
  `strict: true` (current base), `required_approving_review_count: 1`,
  `require_code_owner_reviews: true`, `dismiss_stale_reviews: true`,
  `require_last_push_approval: false`, `required_conversation_resolution: true`,
  `allow_force_pushes: false`, `allow_deletions: false`. No rulesets exist.

### What is configured but NOT achievable (measured 2026-12-18)

Configuration is not capability. Three of the claims above are unenforced or
unenforceable in practice, and this document states that plainly rather than
implying otherwise:

1. **An independent approval is NOT ACHIEVABLE TODAY.** The organization has
   one human member and the repository has one author account
   (`gh api orgs/zarc-labs/members` → `["NewtonRedRing"]`; contributors
   `NewtonRedRing 424`, `dependabot[bot] 6`). The merged pull requests reviewed
   in this campaign carry **zero reviews** and were merged by their own author:
   `gh api repos/zarc-labs/OAIF/pulls/180/reviews` → `[]`, `.../pulls/182/reviews`
   → `[]`, `.../pulls/183/reviews` → `[]`, each with `author == merged_by ==
   NewtonRedRing` (measured 2026-12-18T15:49Z). The `required_approving_review_count: 1`
   setting is satisfied only by the author's own approval, or bypassed by
   administrator merge; neither is an independent review. No sentence in this
   repository may be read as asserting that independent review has occurred.
2. **The administrator-bypass prohibition is NOT applied.** `enforce_admins`
   reads `false` on both branches while `policy_source.approved_policy` above
   prohibits administrator bypass. This is a recorded, deliberate deviation, not
   an oversight — see `deviation_from_approved_policy` and the owner-posture
   decision in `governance/branch-protection-enforcement.json`.
3. **The DCO is enforced on pull requests, not on direct pushes.**
   `web_commit_signoff_required` reads `true` (`gh api repos/zarc-labs/OAIF`,
   measured 2026-12-18T15:49Z and re-read 2026-12-18T19:40Z). The retracted reading
   originates in `governance/decision-records/2026-12-18-002-governance-reality-reconciliation.md`,
   whose `measured_blocker` line states that "`web_commit_signoff_required` true
   covers web-authored commits"; that record is immutable and keeps its wording as
   authored, so the correction lives here. That reading is **retracted**: the setting
   makes GitHub
   run a DCO status check on every pull request and require a `Signed-off-by:`
   trailer on each of its commits regardless of how the commit was authored, which
   is why command-line-authored branches in this campaign had to be rebuilt with
   `git rebase --signoff` before their pull requests could merge. Four limits are
   real, and each was read rather than inferred:
   - The check is not retroactive, so a head pushed while the setting was off
     shows no DCO check-run and reads as compliant.
   - Enforcement is GitHub-side only. There is no DCO application configuration in
     `.github/` (`ls .github` → `ISSUE_TEMPLATE PULL_REQUEST_TEMPLATE.md
     dependabot.yml workflows`; no `dco.yml`) and branch-level
     `required_signatures` reads `false` on both branches (`gh api
     repos/zarc-labs/OAIF/branches/main/protection/required_signatures` →
     `{"enabled": false}`, re-read 2026-12-18T19:40Z), so a consumer that clones
     outside GitHub has no equivalent gate.
   - `enforce_admins` reads `false` (item 2 above), so an administrator can merge
     past a failing DCO check.
   - The requirement is on the pull-request path only, but that path is the only
     one open to a non-administrator: "Require a pull request before merging" is
     enabled on both branches, so a direct push is rejected outright. Read that
     from the `required_pull_request_reviews` block of `gh api
     repos/zarc-labs/OAIF/branches/<branch>/protection`. The similarly-named
     `required_pull_request` key is absent from that response and returns `null`
     for every branch; a probe built on it reports the requirement as missing and
     must not be relied on.
   Sign-off coverage in the 15 most recent commits was 4 at `ec01cf3d`
   (`git log -15 --format=%B origin/pre-main | grep -ci signed-off-by` → 4, measured
   2026-12-18T15:49Z), 8 at `3f0c8b1` (measured 2026-12-18T19:53Z) and 8 again at the
   live `pre-main` tip `49fe37d`, which is where `w3/codeowners` landed; the count
   moves with every commit, so re-run the command rather than trusting any of these
   numbers.

The settings that would make each remaining claim true were recorded as
`ADMIN_ACTION_REQUIRED` items with exact commands in
`governance/decision-records/2026-12-18-002-governance-reality-reconciliation.md`
and in that record's PR body. That record is immutable, so the earlier sentence
"They have not been applied" is **superseded by this table**, and each row was
re-read (not inferred) on 2026-12-18T19:40Z:

| Recorded action | Live measurement | State |
|---|---|---|
| team grant on this repository (`PUT orgs/zarc-labs/teams/maintainers/repos/zarc-labs/OAIF -f permission=maintain`) | `push: true`, `maintain: false`, `admin: false` (`gh api orgs/zarc-labs/teams/maintainers/repos`) | APPLIED at write, not at the recorded `maintain` role; this grant is what makes the 27 CODEOWNERS rules resolve |
| DCO sign-off required | `web_commit_signoff_required: true` (`gh api repos/zarc-labs/OAIF`) | APPLIED on 2026-12-18 under owner instruction; not one of record 002's commands |
| second human team membership (`PUT orgs/zarc-labs/teams/maintainers/memberships/<second-human-username>`) | team members: 1 (`NewtonRedRing`); org members: 1 | NOT APPLIED, and not applicable while the organization has a single member |
| `enforce_admins` | `{"enabled": false}` on `main` and on `pre-main` | NOT APPLIED |
| `required_signatures` | `{"enabled": false}` on `main` and on `pre-main` | NOT APPLIED |
| private vulnerability reporting (`PATCH repos/zarc-labs/OAIF/private-vulnerability-reporting`) | `enabled: true` (`gh api repos/zarc-labs/OAIF/private-vulnerability-reporting`) | APPLIED |

Three of the six recorded actions are now applied; the document assumes nothing
about the remaining three. Each unapplied item is an administrator act, recorded as
a deviation here and in `governance/branch-protection-enforcement.json`. Note that
`governance/maintenance-review-model.json` still carries the pre-application
wording (private reporting described as unavailable, and the maintainer team
described as unroutable) because its blob is pinned by
`tests/test_consolidated_evidence.py`: that file is corrected only by an owner pin
refresh, and the discrepancy is reported rather than edited around.

`governance/admission-readiness.json` records `branch_protection` for both branches
as `ENFORCED EXCEPT ADMINISTRATOR BYPASS`, with the measured fields, the measurement
date and the `enforce_admins` limitation written into the record itself. That value
was `ADMINISTRATION REQUIRED` until 2026-12-18 and was **stale in the understating
direction**: the file was deliberately not refreshed earlier because it is a
byte-pinned release-scope anchor
(`governance/semantic-release-scope-review.json` → blob
`3ad1c0c34bca155f97ead4cb216c41d5fdcebff5`) whose correction requires an
owner-approved pin regeneration — see "Stop-and-report" in decision record 002. That
regeneration was authorized for issue #204 and executed by decision record 006, which
declares the anchor's successor blob and restricts the drift to the `branch_protection`
object alone. An anchor is therefore corrected by a declared successor validated in
`tests/test_semantic_release_scope.py`, never by weakening a gate or rewriting a pin
that functions as history.
- A merge does not admit a normative contract or authorize a production
  release.

## Tree-usage census methodology

This tree is **import-wired**: usage is expressed as module and target
identifiers, not as filename tokens. A census that greps for a file's path or
basename therefore reports false negatives here and must not be used as a
deletion signal. A 2026-12-17 path-token census classified 59 of 61 non-test
paths (96.7%) as unreferenced in error.

Before any path in this repository is judged unreferenced, resolve usage through
all three of:

1. **Dotted module imports** — `from conformance.binary32 import convert`
   references `conformance/binary32.py` with no filename token; intra-package
   imports between sibling `governance/` modules are invisible to a path scan.
2. **Module invocations** — `python -m conformance.check_numeric_native`
   (for example `.github/workflows/standalone-review.yml`) omits the `.py`
   extension, so the basename never appears.
3. **Build and test target name lists** — `CMakeLists.txt` names sources and
   CTest cases (`add_library(oaif_review_numeric STATIC bindings/c/review_numeric.c)`,
   `add_test(NAME c_consumer ...)`), and `unittest discover -s tests -p "test_*.py"`
   makes every test module live by construction with no explicit referrer.
   Generated artifacts are additionally named by a computed key rather than a
   literal path.

For every precedence question other than path disposition, consult
`governance/authority-index.json`; the sentence below is the index's
`tracked_path_disposition` rule.

`governance/local-tree-disposition.json` is **authoritative** over any census
output: it classifies every tracked path with a disposition and purpose, and
`tests/test_local_tree_disposition.py` fails on any path missing from it or any
stale row. Where a census and the ledger disagree, the ledger is correct. Changing
a disposition, removing a path, or amending a dated review register or a reviewed
successor chain is an owner decision requiring re-review, not a census result.

## Ownership

- Repository ownership: `CODEOWNERS` assigns **all 27 rules** to the
  organization team `@zarc-labs/maintainers`. It does **not** assign paths to
  `@NewtonRedRing`, and the organization **does** have a team. Both of those
  statements were false here until 2026-12-18 and are re-recorded from the live
  repository.
- **The owner string resolves.** `gh api repos/zarc-labs/OAIF/codeowners/errors`
  returns `{"errors": []}` — **0** errors — measured 2026-12-18T19:35Z with
  `gh api repos/zarc-labs/OAIF/codeowners/errors --jq
  '[.errors[]|{line,kind}]|length'` → `0` and `--jq
  '[.errors[].kind]|unique'` → `[]`. All 27 rules resolve to
  `@zarc-labs/maintainers`. The sentence this bullet carried until this
  correction — **"the owner string is currently inert … no path in this
  repository has an effective code owner"** — is **retracted by this one**.
- **Before state, retained as a dated observation rather than silently deleted.**
  Measured 2026-12-18T15:47Z, the same endpoint returned **27 errors**, every one
  `Unknown owner` on a `@zarc-labs/maintainers` line, and the cause was a
  **missing repository grant**: `gh api orgs/zarc-labs/teams/maintainers/repos`
  returned `0` repositories. That diagnosis was correct and is what an
  administrator subsequently acted on. It is superseded by the bullet above and by
  the grant re-measured in the bullet below.
- The team and its grant, re-measured 2026-12-18T19:35Z: `gh api
  orgs/zarc-labs/teams` → one team `{slug: "maintainers", id: 21239784,
  privacy: "closed"}`, with `gh api
  orgs/zarc-labs/teams/maintainers/members` → `["NewtonRedRing"]` (one member,
  re-measured same timestamp); `gh api repos/zarc-labs/OAIF/teams` → that same team with
  `permission: "push"`; `gh api orgs/zarc-labs/teams/maintainers/repos` →
  `zarc-labs/OAIF` with `push=true, maintain=false, admin=false`, and `gh api
  orgs/zarc-labs/teams/maintainers/repos/zarc-labs/OAIF` → HTTP 204 (access
  present). The write grant is what cleared the errors; no rule in `CODEOWNERS`
  was changed to obtain it. One earlier probe remains misleading and is corrected
  here: `gh api repos/zarc-labs/OAIF/teams/maintainers` still returns HTTP 404
  even now that the grant exists, so that 404 was never sound evidence of a
  missing grant. The file carried 66 lines and 27 owner rules at the measured
  revision `3f0c8b1`, not the "43-line file" previously stated; this correction
  changes comment lines only, so the 27 rules and their owner tokens are
  unchanged. Those rules point at 20 real tracked directories (19
  top-level plus `.github/workflows/`) and 6 root files, all of which exist in
  the tree. Diagnosis, the exact administrator command and the honest statement
  that the errors would and would not clear are recorded in
  `governance/decision-records/2026-12-18-002-governance-reality-reconciliation.md`
  (finding OAIF-G01, state `ADMIN_ACTION_REQUIRED` — a state this record
  supersedes for the resolution half of the finding only).
- Even after the grant, code-owner review cannot be *independent* in this
  organization: the team has exactly one member, who is also the sole org member
  and the sole author of the merged pull requests (see "What is configured but
  NOT achievable" above).
- Work-track ownership: the Programme D/E tracks record per-track
  responsibility, branch and owned new paths in
  `docs/track-reports/*-ownership.json` (Programme D and E tracks)
  (schema `oaif.track-ownership/1`), each `REVIEW_ONLY` with
  `normative_admission: false`.

## Versioning and namespaces

- Versioning: SemVer 2.0.0. The single authoritative product-version declaration
  is the `VERSION` in the `project(OAIFReview ...)` call of the top-level
  `CMakeLists.txt`; it declares the OAIF interface library version `1.0.0`, the
  value previously recorded only as a target in
  `governance/project-policy-decision.json` (`target_product_version`, an
  owner-decision record preserved verbatim). Every other product version derives
  from that line or is validated against it by
  `tests/test_semantic_release_scope.py`; no second hand-numbered product version
  site may be added.
- Version namespaces. Three unrelated `1.0.0`-valued identities coexist and must
  be named explicitly rather than renumbered: write the product version as
  **OAIF interface library 1.0.0**; write the specification identity as
  **oaif/1.0.0** (the frozen contract revision in `idl/`, `registry/` and the
  `...@1.0.0` contract version identities, never renumbered by a product bump);
  and keep the review candidate identity **`0.1.0-candidate.1`** verbatim as the
  immutable artifact name it is. Schema `$id`s, `x-oaif-*` keys and `v1`/`v2`
  series names belong to the specification namespace and are out of scope for a
  product release.
- Namespace policy: `oaif_` C prefix, `oaif::` C++, `oaif/` headers; existing
  identifiers are preserved until a reviewed compatible migration — no
  automatic rename (policy decision).
- Namespace *identity* policy. The root of the OAIF namespace tree, the
  reserved/partner/open/illustrative segments, the scoped-uniqueness rule and the
  delegation model are declared in `idl/namespace-authority-v1.json`; the schema
  `$id` scheme and the statement that `urn:oaif` is an unregistered,
  repository-local token are declared in `idl/schema-identity-v1.json`. Both are
  `REVIEW_ONLY` with `normative_admission: false`: they name no registry, obtain
  no registration, allocate nothing to any third party, and are machine-checked by
  `python -m unittest tests.test_namespace_authority tests.test_schema_identity`
  and `node conformance/check_namespace_authority.mjs`. The ZARC-side independent
  verification of the profile drafts' derivation claim stays `NOT_RECORDED`
  (`governance/zarc-derivation-register-v1.json`); that is an external act.

## Specification corrigenda

A defect found in a byte-frozen surface is recorded, not silently repaired.
`governance/specification-corrigenda.json` (schema
`oaif.specification-corrigenda/1`, gated by
`tests/test_specification_corrigenda.py`, finding OAIF-C09) is the register for
that: each entry names the pinned blob it describes, quotes the defective line at
its recorded position, states the correct semantics with the arithmetic re-derived
from the underlying definition, and names the non-frozen successor surfaces that
carry the corrected executable expectation. The frozen bytes stay exactly as
reviewed, because the digest pin in
`governance/semantic-release-scope-review.json` is the evidence that the reviewed
bytes are the published bytes; editing them to fix a defect would invalidate that
evidence without an owner re-pin decision. An owner pin refresh is therefore the
only route to correcting the frozen text itself, and until then the successor
surface is the executable one. The register's `normative_admission`,
`compliance_claimed` and `publication_authorized` flags are all false: a corrigendum
records that a claim is wrong, which is not a claim that the corrected text is
admitted, conformed to, or publishable.

## Publication

Publication occurs only after all applicable qualification, rights, independent
review and release authorization gates pass (policy decision `execution`
block). The production preflight (`python -m governance.release_readiness
--require-production`) and the draft admission matrix
(`python -m governance.draft_admission --require-production`) exit 2 while
production is blocked; the standalone verification workflow asserts these
refusals on every run.