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

**Enforcement state of this requirement, measured 2026-12-18.** The DCO is checked
on the pull-request path and on nothing else:

- `web_commit_signoff_required` reads `true` (`gh api repos/zarc-labs/OAIF`,
  re-read 2026-12-18T19:53Z). GitHub therefore runs a DCO status check on every
  pull request and requires a `Signed-off-by:` trailer on each of its commits,
  however the commit was authored; command-line-authored branches in this campaign
  had to be rebuilt with `git rebase --signoff` before they could merge.
- No DCO application is configured in this repository: `.github/` contains
  `ISSUE_TEMPLATE`, `PULL_REQUEST_TEMPLATE.md`, `dependabot.yml` and `workflows`
  and no `dco.yml`, so the enforcement lives only in GitHub's own check.
- `required_signatures` reads `false` on both protected branches
  (`gh api repos/zarc-labs/OAIF/branches/main/protection/required_signatures`).
- The check is not retroactive: a head pushed while the setting was off produces no
  DCO check-run and reads as compliant.
- `enforce_admins` reads `false` on both branches, so an administrator can merge
  past a failing check; a non-administrator cannot push `main` or `pre-main`
  directly at all, because a pull request is required.
- History lags the rule: `git log -15 --format=%B origin/pre-main | grep -ci
  signed-off-by` → **8 of the last 15 commits** at the live tip `3f0c8b1`, and 4 of
  15 at the earlier `ec01cf3d` reading (2026-12-18). The count moves with every
  commit, so re-run it.

Do not describe the DCO as checked on a direct push or outside GitHub, and do not
describe a merged pull request as evidence that every commit in it was signed off.

An earlier revision of this file stated that a sign-off requirement was enforced on
"commits authored through the web interface" and that "a command-line commit without
`Signed-off-by:` can reach and merge into `pre-main` today". Both sentences are
**retracted** by the block above: the setting is not limited to web-authored commits,
and the pull-request requirement plus the DCO check close the command-line merge path
for anyone who is not an administrator.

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
   #183; measured 2026-12-18T15:49Z). The routing itself now works: `gh api
   repos/zarc-labs/OAIF/codeowners/errors` reports no errors and the
   `@zarc-labs/maintainers` team holds `push` on this repository (measured
   2026-12-18T19:35Z, correcting the 2026-12-18T15:47Z reading of 27
   `Unknown owner` errors that had made every rule in `CODEOWNERS` inert). That
   closes the routing defect and none of the independence defect: the team has a
   single member, so a required code-owner review resolves to the same person who
   authored the change. Requesting a review here is a request to the sole
   maintainer, which is not an independent review; do not represent it as one.
2. `enforce_admins` reads `false` on both branches, so an administrator can
   merge without an approval, without the verdict check and without an
   up-to-date base. This is a recorded deviation from the approved policy, not a
   claim that the bypass is prohibited.

Do not claim that a DCO check, a signature requirement or an independent review
is enforced until you have read the corresponding setting and confirmed it, and
do not infer review from a green CI run.

A merge does not admit a normative contract or authorize a production release.
