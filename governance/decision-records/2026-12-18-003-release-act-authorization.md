# 2026-12-18-003 — Release-act authorization for the OAIF 1.0.0 engineering / conformance candidate

```json
{
  "schema": "oaif.release-act-authorization/1",
  "record": "governance/decision-records/2026-12-18-003-release-act-authorization.md",
  "date": "2026-12-18",
  "status": "ACCEPTED",
  "status_meaning": "the authorization below is recorded and in force; this record is the authority for one scoped release act, it performs nothing and it admits nothing",
  "normative_admission": false,
  "release_performed": false,
  "release_performed_meaning": "a decision record cannot perform a release; the executed acts are the annotated tag object and the GitHub Release, each of which carries its own measured evidence",
  "release_act_authorized": true,
  "release_scope": "OAIF interface library 1.0.0 as an engineering / conformance candidate version, with staged draft release artifacts attached",
  "normative_publication_authorized": false,
  "production_publication_authorized": false,
  "provenance": {
    "record_type": "DELEGATED_AGENT",
    "token": "DELEGATED_AGENT_RELEASE_2026-12-18",
    "authority": "owner directives of 2026-12-18 (chat). Delegation, verbatim: \"I am autherizing everything and you can take recommneded decisions on behalf of me\". Release-act authorization, verbatim: \"Go ahead — authorise the release act: fix the stale tag wording, land wave 1 on pre-main, then cut the 1.0.0 engineering/conformance candidate tag with the staged artifacts.\" Executed by a delegated agent; no human reviewer identity is recorded.",
    "disposition_rule": "this record carries no reviewer, approver, sign-off or acceptance-date field, per the estate standing rule and the pattern of records 001 and 002",
    "identity_note": "an annotated tag's tagger field is taken from the executing host's Git configuration and is the agent identity used for the commit; the owner authorization and the DELEGATED_AGENT_RELEASE_2026-12-18 token are carried in the tag message body, which is the part that survives independently of host configuration"
  },
  "measured_at_revision": "c7e3acdfe467aa8f13fe4f41e1652d255e7d6eab",
  "evidence_sources": [
    "governance/decision-records/2026-12-18-001-release-claim-scoping.md",
    "governance/decision-records/2026-12-18-002-governance-reality-reconciliation.md",
    "governance/admission-readiness.json",
    "governance/project-policy-decision.json",
    "governance/production-qualification.md",
    "governance/branch-protection-enforcement.json",
    ".github/workflows/release-staging.yml",
    "live GitHub measurement of zarc-labs/OAIF on 2026-12-18 (see live_state_measured_below)"
  ],
  "live_state_measured_below": {
    "main_tip": "ec01cf3d0096f680360e07fe974ad17ef9d1705a",
    "pre_main_tip": "c7e3acdfe467aa8f13fe4f41e1652d255e7d6eab",
    "remote_tags_total": 11,
    "remote_version_tags": 0,
    "github_releases": 0,
    "codeowners_errors": 0,
    "main_protection_required_context": "Required consolidated verification verdict",
    "main_protection_enforce_admins": false,
    "main_protection_required_signatures": false,
    "maintainers_team_members": 1,
    "open_issues": 8,
    "repository_description": "empty",
    "repository_homepage": "empty"
  },
  "authorizes": [
    "cutting one annotated tag for the OAIF interface library version 1.0.0 at the exact promoted main commit, labelled an engineering / conformance candidate",
    "creating one GitHub Release at that tag and attaching the staged draft release artifacts produced by .github/workflows/release-staging.yml for the same exact revision",
    "publishing the generated status site for that revision through .github/workflows/publish-status-site.yml"
  ],
  "does_not_authorize": [
    "any normative admission: all eight decisions in governance/admission-readiness.json remain NOT RECORDED with evidence null",
    "any contract-rights, license, contributor-terms, namespace or trademark clearance; unresolved SPDX conclusions remain NOASSERTION",
    "any independent-conformance certification: the in-tree checks are review checks authored in this repository",
    "any production qualification or commercial-service readiness claim",
    "any transfer of contract authority from zarc-labs/ZARC to OAIF; the synchronized release group remains NOT_FORMED",
    "moving or re-cutting any already published tag or release: the estate rule is that a published ref is never re-targeted",
    "any administrator action that remains unmeasured here, in particular enforce_admins, required_signatures and the production-qualification gates"
  ],
  "staged_artifacts": {
    "produced_by": ".github/workflows/release-staging.yml (workflow_dispatch at the exact released revision)",
    "set": [
      "release manifest (deterministic, double-built and byte-compared)",
      "review SBOM (SPDX 2.3, double-built)",
      "unsigned source provenance for the manifest",
      "validated draft publication checklist plus its validation report",
      "production readiness report",
      "SHA-256 checksums"
    ],
    "honesty": "these are draft, non-normative, unsigned review artifacts. Staging them is not signing them, and attaching them to a Release is not a statement that any gate they describe has passed."
  },
  "conditions": [
    "the tag is cut only at a main commit whose Required consolidated verification verdict run completed successfully at that exact full 40-hex revision",
    "the candidate release must not be described as admitted, certified, cleared, production-qualified or independent-verified in the tag message, the release body, the CHANGELOG or the status site",
    "the pre-integration branch fix/p3-numeric-conformance (the kilometres-to-miles vector correction published as -v2 test vectors with the -v1 files byte-frozen) is NOT part of this authorization and was not merged; its v1 freeze and its seven new tracked paths remain outside the 1.0.0 tree"
  ],
  "residual_gates_open": [
    "enforce_admins is false on both protected branches against the approved no-bypass policy",
    "required_signatures is false, so release commits and the tag carry no verified signature",
    "the maintainers team has one member, so no review obtained here can be independent of the author",
    "governance/admission-readiness.json branch_protection anchor remains deliberately unrefreshed pending an owner-approved anchor regeneration"
  ],
  "not_claimed": [
    "no version tag and no GitHub Release existed when this record was written (measured: 11 archive/2026-12-18/** work-in-progress rescue refs, 0 refs matching a release shape, 0 releases)",
    "this record performs no release; the release act is evidenced by the tag object and the GitHub Release themselves",
    "no admission, rights, namespace, trademark, licensing, independent-review, conformance or production decision is recorded, granted or implied",
    "no consumer cutover follows; ZARC retains contract authority"
  ]
}
```

## What was authorized

On 2026-12-18 the owner authorized the release **act**, in these words:

> Go ahead — authorise the release act: fix the stale tag wording, land wave
> 1 on pre-main, then cut the 1.0.0 engineering/conformance candidate tag with
> the staged artifacts.

That sentence authorizes three mechanical acts and nothing else: land the
remediation wave on `pre-main`, cut one annotated `1.0.0` tag for the
**engineering / conformance candidate** at the promoted `main` commit, and
attach the staged draft artifacts to one GitHub Release. It is deliberately
narrower than an admission decision. Records 001 and 002 stay in force
unchanged: `1.0.0` remains a candidate identity, not a claim about
normative status, rights, certification or production readiness.

## Why the release surface needed re-measurement first

The stale wording this wave repairs was itself a measurement problem. Two
sentences in the repository asserted an absolute "no tags exist" state. Both
became false the moment the estate rescue pass published eleven
`archive/2026-12-18/**` work-in-progress refs. The claim that matters — no
**version** tag and no GitHub **Release** — is what the corrected text now
states, and it was re-measured for this record rather than carried forward:

```
git ls-remote --tags origin                                   → 11 refs
git ls-remote --tags origin | grep -cE 'refs/tags/(v?[0-9]|pre-|release)' → 0
gh api repos/zarc-labs/OAIF/tags                              → 11
gh api repos/zarc-labs/OAIF/releases                          → 0
```

The same re-measurement corrected one finding in record 002: `CODEOWNERS`
errors are now **0**, not 27. Granting `zarc-labs/maintainers` write access
resolved every previously unknown owner, so the required code-owner review
route now resolves to a real team. That is an enforcement improvement, not a
clearance: the team still has a single member, so a review obtained here
cannot be independent of the author.

## What the candidate release says about itself

The tag message and the release body carry the same scoping sentence in both
places, so a reader who never opens a governance file still learns what the
version is not. The status site, README, SECURITY.md, SUPPORT.md,
GOVERNANCE.md and CHANGELOG.md keep their existing disclaimers, and
`tests/test_semantic_release_scope.py` keeps the displayed product version
pinned to the single `CMakeLists.txt` authority.

## Limits of this record

This record is the authorization only. It does not claim that any tag exists,
that any artifact is signed, or that any gate has closed. The measured
`residual_gates_open` list stays open until an administrator and the owner act
on it. If a later release is to be published as normative or production, that
requires a separate authorization; nothing here can be read forward to it.
