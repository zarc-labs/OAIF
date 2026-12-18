# Contributing to OAIF

OAIF accepts contributions for review under the approved project direction in
[governance/project-policy-decision.json](governance/project-policy-decision.json).
This direction is prospective and does not change the license of any existing
file or grant rights to third-party material.

## Provenance and contribution sign-off

Use the Developer Certificate of Origin (DCO 1.1) process:
https://developercertificate.org/. Sign off each contribution with your own
name and email using `git commit -s` only if you can make the DCO certification.
A sign-off is not an independent rights clearance or a cryptographic signature.
Do not sign on behalf of another contributor.

**Enforcement state of this requirement, measured 2026-12-18.** The DCO is a
repository convention that no mechanism in this repository currently enforces on
every contribution path:

- `web_commit_signoff_required` reads `true` (`gh api repos/zarc-labs/OAIF`),
  which GitHub applies to commits authored through the web interface.
- No DCO application is configured: `.github/` contains `ISSUE_TEMPLATE`,
  `PULL_REQUEST_TEMPLATE.md`, `dependabot.yml` and `workflows` and no `dco.yml`.
- `required_signatures` reads `false` on both protected branches
  (`gh api repos/zarc-labs/OAIF/branches/main/protection/required_signatures`).
- History disagreed with the rule when measured: `git log -15 --format=%B | grep
  -ci signed-off-by` → **4 of the last 15 commits** at `ec01cf3d`
  (2026-12-18). The count moves with every commit, so re-run it.

So a command-line commit without `Signed-off-by:` can reach and merge into
`pre-main` today. Do not describe the DCO here as automatically checked.

Before admission, identify the origin, applicable license, copyright and
redistribution rights of every affected artifact. Under the [licensing amendment](governance/licensing-policy-amendment.json), use
Apache-2.0 for eligible new code and specification prose after the responsible
rights holder confirms eligibility. Preserve original licenses and notices for
existing material. Do not copy restricted specifications or private product
material.
Unresolved rights block normative admission.

## Review and integration

Target `pre-main` with focused pull requests. Preserve published identifiers,
versions, provenance and authentic evidence. Include actual verification results,
compatibility and migration impact, and any limitations. Request one independent
approval and the standalone verification check; resolve review conversations.
Promote reviewed changes from `pre-main` to `main` by PR.

Branch protection **is** applied on `main` and `pre-main` as of 2026-12-18:
required context "Required consolidated verification verdict" with a current
base, one required approving review, required code-owner review, dismiss-stale,
required conversation resolution, force-push and deletion prohibited. The live
values and the commands used to read them are in
`governance/branch-protection-enforcement.json` (`reverified_2026_12_18`).

Two limits on that sentence are part of the requirement, not footnotes:

1. **An independent approval is not obtainable today.** The organization has one
   human member and merged pull requests in this campaign carry zero reviews
   with `author == merged_by`
   (`gh api repos/zarc-labs/OAIF/pulls/180/reviews` → `[]`, likewise #182 and
   #183; measured 2026-12-18T15:49Z). Additionally, `gh api
   repos/zarc-labs/OAIF/codeowners/errors` reports 27 `Unknown owner` errors —
   every rule in `CODEOWNERS` is unresolved because the `@zarc-labs/maintainers`
   team holds no grant on this repository — so required code-owner review
   currently routes to nobody. Requesting a review here is a request to the sole
   maintainer, which is not an independent review; do not represent it as one.
2. `enforce_admins` reads `false` on both branches, so an administrator can
   merge without an approval, without the verdict check and without an
   up-to-date base. This is a recorded deviation from the approved policy, not a
   claim that the bypass is prohibited.

Do not claim that a DCO check, a signature requirement or an independent review
is enforced until you have read the corresponding setting and confirmed it, and
do not infer review from a green CI run.

A merge does not admit a normative contract or authorize a production release.
