# 2026-12-18-001 — Release claim scoping for the OAIF 1.0.0 candidate

```json
{
  "schema": "oaif.release-claim-scoping-decision/1",
  "record": "governance/decision-records/2026-12-18-001-release-claim-scoping.md",
  "date": "2026-12-18",
  "status": "ACCEPTED",
  "status_meaning": "the delegated scoping decision below is recorded and in force; no admission, clearance or release is approved by this status",
  "normative_admission": false,
  "release_performed": false,
  "publication_authorized": false,
  "provenance": {
    "record_type": "DELEGATED_AGENT",
    "token": "DELEGATED_AGENT_DECISION_2026-12-18",
    "authority": "owner directive of 2026-12-18 (chat), verbatim: \"I am autherizing everything and you can take recommneded decisions on behalf of me\"; executed by a delegated agent; no human reviewer identity is recorded",
    "disposition_rule": "this record carries no reviewer, approver, sign-off or acceptance-date field, per the estate standing rule and the pattern of governance/branch-protection-enforcement.json and governance/codename-cutover-decision-2026-12-18.json"
  },
  "measured_at_revision": "4155359ecc98006adcce46b82df97165c318ad76",
  "evidence_sources": [
    "governance/admission-readiness.json",
    "governance/project-policy-decision.json",
    "governance/semantic-release-scope-review.json",
    "governance/release_sync_manifest.py",
    "governance/release_readiness.py",
    "governance/branch-protection-enforcement.json",
    "governance/production-qualification.md",
    "https://zarc-labs.github.io/OAIF/ (status.json, revision 4155359)"
  ],
  "enforced_by": "tests/test_release_claim_scoping.py",
  "blocked_decisions": [
    {
      "name": "contract-rights",
      "state": "NOT RECORDED",
      "evidence": null,
      "blocking_scope": "per-artifact redistribution and individual rights clearance for every path in the release matrix; the readiness report measures normative_admitted 0 and rights_cleared 0 of 158 review rows at the measured revision",
      "clears_only_by": "owner decision supported by per-artifact rights and provenance verification (LICENSING.md); an agent cannot self-clear rights"
    },
    {
      "name": "public-namespace",
      "state": "NOT RECORDED",
      "evidence": null,
      "blocking_scope": "the public OAIF name, oaif_/oaif::/oaif/ identifier namespaces and the interface library 1.0.0 product identity under that namespace",
      "clears_only_by": "owner decision after namespace and trademark review; namespace policy is fixed by the project policy decision and cannot be changed by a release act"
    },
    {
      "name": "trademark-clearance",
      "state": "NOT RECORDED",
      "evidence": null,
      "blocking_scope": "clearance of the name Open Automotive Interface Framework (OAIF) in the intended classes and jurisdictions",
      "clears_only_by": "external trademark counsel search and opinion accepted by the owner; no such search exists in this repository"
    },
    {
      "name": "license-and-contributor-terms",
      "state": "NOT RECORDED",
      "evidence": null,
      "blocking_scope": "the 2026-12-15 Apache-2.0 licensing amendment applies prospectively to eligible new material; a DCO sign-off is not an independent rights clearance, and the candidate's MIT notice is not a blanket grant",
      "clears_only_by": "owner decision with legal review of contributor terms and per-artifact license conclusions; unresolved SPDX conclusions remain NOASSERTION"
    },
    {
      "name": "semantic-and-compatibility-review",
      "state": "NOT RECORDED",
      "evidence": null,
      "blocking_scope": "independent semantic review of the draft contracts and consumer compatibility; governance/release_readiness.py records the historical classifications as review inputs only",
      "clears_only_by": "a reviewer independent of the author; the CODEOWNERS maintainers team has a single member, so self-review cannot satisfy this gate"
    },
    {
      "name": "independent-conformance",
      "state": "NOT RECORDED",
      "evidence": null,
      "blocking_scope": "execution of the conformance material by an implementation independent of the drafting repository; the in-tree checks are review checks, not a qualification campaign",
      "clears_only_by": "an independent implementation body running the conformance suite against published artifacts; no such run is recorded anywhere"
    },
    {
      "name": "release-authorization",
      "state": "NOT RECORDED",
      "evidence": null,
      "blocking_scope": "any tag, GitHub Release or publication act: production_qualified false and publication_authorized_for_specific_revision false in governance/project-policy-decision.json; the --require-production preflights exit 2",
      "clears_only_by": "an explicit owner release decision after all other gates pass; the owner delegation of 2026-12-18 scopes claims, not the release act itself"
    },
    {
      "name": "consumer-cutover",
      "state": "NOT RECORDED",
      "evidence": null,
      "blocking_scope": "transfer of contract authority from zarc-labs/ZARC to OAIF; current contract authority remains zarc-labs/ZARC and the synchronized release group is NOT_FORMED",
      "clears_only_by": "coordinated owner decisions in ZARC (#1231, coordinated through #1219) and ZARC-Studio after compatibility checks; no OAIF-side act can perform it"
    }
  ],
  "not_claimed": [
    "no admission decision is recorded, granted or implied by this record",
    "no security, privacy, safety, trade-legal, sustainability, commercial or service decision exists in this repository's admission register at all; their absence is itself unmeasured, not cleared",
    "no tag, GitHub Release or release asset of a release shape exists; this record creates none (re-measured 2026-12-18: the remote carries 11 non-release `archive/2026-12-18/**` work-in-progress rescue snapshot refs, 0 version tags and 0 GitHub Releases — see governance/decision-records/2026-12-18-002-governance-reality-reconciliation.md)",
    "this record is not a publication act and authorizes none"
  ]
}
```

## Decision

On 2026-12-18 the owner delegated all recommended release-readiness
decisions ("I am autherizing everything and you can take recommneded
decisions on behalf of me", chat, 2026-12-18). The one decision that
delegation can honestly produce is a **claim scoping** decision, recorded
here as `DELEGATED_AGENT_DECISION_2026-12-18`:

> **OAIF interface library 1.0.0 is an engineering / conformance candidate
> version. It is not a claim of normative admission, not a legal or
> trademark clearance, not an independent-conformance certification, and
> not a statement of production or commercial service readiness.**

The version declaration in `CMakeLists.txt` (single product-version
authority, PR #180) and the `[1.0.0]` CHANGELOG entry are therefore read,
by every consumer of OAIF, strictly as the engineering candidate named in
this record. Nothing in this repository may assert more without the named
clearing authority acting first.

## What this decision does NOT decide

The delegated authority was deliberately **not** used to:

1. record, fabricate or "clear" any of the eight admission decisions in
   `governance/admission-readiness.json` — there is no security review,
   no trade-legal clearance and no working-group admission to record, and
   inventing one in a repo about to ship would be the worst possible
   artifact;
2. create a tag, GitHub Release or release asset (measured 2026-12-18:
   `git ls-remote --tags origin` returned nothing and
   `gh api repos/zarc-labs/OAIF/tags` was empty; `gh release list` is
   empty — 0 version tags, 0 releases. Re-measured the same day at
   `ec01cf3d` the tag list is no longer empty: 11
   `archive/2026-12-18/**` rescue snapshot refs exist, and filtering for a
   release shape (`git ls-remote --tags origin | grep -cE
   'refs/tags/(v?[0-9]|pre-|release)'`) still yields 0. The operative claim —
   no release tag and no GitHub Release — is unchanged, the absolute "no tags"
   wording is not);
3. flip `normative_admission`, `production_qualified`,
   `publication_authorized_for_specific_revision` or
   `release_approval` anywhere;
4. form the synchronized release group (remains `NOT_FORMED`, verbatim
   reason in `governance/release_sync_manifest.py`: "No release
   authorization, admitted normative contract inventory or merged
   consumer increment exists, so no group identity can be formed.");
5. refresh the blob-pinned `governance/admission-readiness.json`
   `branch_protection` block (owner-approved anchor regeneration required;
   see the do-not-refresh decision already recorded in
   `governance/branch-protection-enforcement.json`).

## The eight NOT RECORDED admission decisions (measured)

Verbatim from `governance/admission-readiness.json` at `4155359`:
`"normative_admission": false`, and every one of the eight decisions
below carries exactly `{"state": "NOT RECORDED", "evidence": null}`.
The blocking scope and clearing authority per decision are in the JSON
block above (`blocked_decisions`).

**Premise discrepancy, recorded honestly.** The tasking for this record
named a different set of eight (security, privacy, safety, trade legal,
sustainability, commercial, service, WG dependency) and referenced
`governance/admission-decisions.json`, `governance/release-blockers.json`
and a 35-record decision archive. None of those exist in OAIF at
`4155359`; the real register is `governance/admission-readiness.json`
with the eight decisions named above, and the release blockers live in
`governance/project-policy-decision.json` (`execution` block),
`governance/semantic-release-scope-review.json` (status
`REVIEW_ONLY_BLOCKED`) and `governance/release_sync_manifest.py`. The
premised security/privacy/safety/trade-legal/sustainability/commercial/
service/WG decisions are **not recorded because no such register exists**
— that is a further honesty finding, not a cleared gate.

Related measured blocker values, verbatim from
`python -m governance.release_readiness --commit 4155359…
--require-production` (exit 2): `"status": "BLOCKED"`,
`"normative_admitted": 0`, `"rights_cleared": 0`, 158 review rows;
and `python -m governance.draft_admission --require-production` also
exits 2.

## Live published-surface measurement (2026-12-18)

Surfaces fetched or read live, with every sentence that asserts — or
could be read as asserting — admission, certification, legal clearance
or production readiness:

1. **Status site** `https://zarc-labs.github.io/OAIF/index.html`
   (generated at `4155359`, matches the committed generator).
   "Status: project direction approved (APPROVED_PROJECT_DIRECTION,
   2026-12-14); no normative specification or production release is
   approved." It lists all eight decisions as `NOT RECORDED` under
   "Recorded admission decisions", states "No approved runtime, SDK
   release, signed artifacts, or certification" and renders
   `branch_protection` as `ADMINISTRATION REQUIRED`. **Honest** given the
   `NOT RECORDED` state; the branch-protection line is now *stale-low*
   (understates the enforcement applied per
   `governance/branch-protection-enforcement.json`) because the pinned
   anchor was deliberately not refreshed.
2. **Status API** `https://zarc-labs.github.io/OAIF/status.json`:
   `normative_admission: false`, eight `NOT RECORDED` decisions,
   `production_qualified: false`,
   `publication_authorized_for_specific_revision: false`,
   `current_authority: zarc-labs/ZARC`. **Honest.**
3. **README.md:6**: "Status: project direction approved; no normative
   specification or production release is approved." README.md:11:
   "no tag, GitHub Release or release asset exists, and publication
   remains blocked." **Honest in substance, absolute in wording**: re-measured
   the same day the repository carries 11 non-release `archive/2026-12-18/**`
   snapshot tags, so the README sentence needs a release-shape qualifier. The
   README itself is outside this record's file set and is reported to the lead.
4. **CHANGELOG.md:231 ff.** (`## [1.0.0] - 2026-12-18`): opens "First
   product release of the frozen interface baseline" — borderline
   wording — but immediately qualifies: it "declares the OAIF interface
   library version 1.0.0", and its "What 1.0.0 does NOT claim" block
   states all eight decisions remain `NOT RECORDED`, "No certification,
   no production qualification and no publication authorization" and
   "No tag and no GitHub Release are created by this version
   declaration." (amended to "No version tag and no GitHub Release are created
   by this version declaration" by decision record 002, which re-measured the
   tag census) **Honest as qualified.** The header preamble restates
   the same. Repaired by record 002 rather than left as-is.
5. **governance/production-qualification.md:11**: "Existing tag
   `pre-1.0.0` points to `088d70c2e30953c09c46e988a8ce422d35174402`;
   GitHub lists it as a prerelease with no attached release assets.
   Preserve it." **Factually false against the live repository**:
   measured 2026-12-18, OAIF had no version tag and no release (the same-day
   re-measurement found 11 non-release `archive/2026-12-18/**` rescue refs
   alongside 0 version tags and 0 releases); the commit
   exists in history but no tag points at it. It overstates the release
   surface by asserting a prerelease tag exists. This file is owned by
   the concurrent specifications/governance agent this hour, so it is
   **reported, not edited**. Fix for the owner: delete or correct the
   tag sentence (evidence: `git ls-remote --tags origin | grep -cE
   'refs/tags/(v?[0-9]|pre-|release)'` → 0). Repaired by decision record 002,
   which also records the reviewed successor blob of this file's own pin chain.
6. **specifications/README.md:3** ("Version: 1.0.0 · Status: DRAFT —
   registry of review proposals, not a normative admission") and the
   per-draft DRAFT banners (e.g. `specifications/draft-common-vocabulary.md:3`
   "Status: DRAFT — review proposal, not normatively admitted").
   **Honest**, though the specification-namespace `1.0.0` sits next to
   the product `1.0.0`; GOVERNANCE.md's namespace rule keeps them named
   apart. Report only (files owned elsewhere).
7. **SUPPORT.md:24**: "No support obligation, warranty, certification or
   production readiness is [claimed]." **Honest.**
8. **SECURITY.md:9**: "no normative admission or production release is
   approved." **Honest.**
9. **Repository metadata**: GitHub description and homepage are empty
   (`gh api repos/zarc-labs/OAIF`); no claim surface there. **Honest.**

**Conclusion:** no published OAIF surface overclaims admission,
certification, legal clearance or production readiness, with the single
exception of finding 5 — a false *tag-existence* claim in
`governance/production-qualification.md:11`, which belongs to another
agent's scope this hour and is reported to the owner instead of edited.

## Enforcement

`tests/test_release_claim_scoping.py` (executed by the standalone review
workflow) fails CI if: the record's machine block gains a
reviewer/approver/sign-off/acceptance-date field, its decision set
diverges from `governance/admission-readiness.json`, the index drops the
record row, the naming convention for this directory is violated, or the
README banner sentence disappears. A state change in any admission
decision therefore cannot pass CI silently against this record; it
requires a superseding record (`status: SUPERSEDED` on this row plus a
new numbered record).

## Limitations

- This record scopes claims; it clears nothing. All eight decisions remain
  `NOT RECORDED` with `evidence: null` verbatim.
- The live-site measurement is point-in-time (2026-12-18); the gate
  covers repository surfaces only, since CI cannot trust network fetches.
- The finding at `governance/production-qualification.md:11` stays open
  until the owning owner/agent corrects it.

## Amendments (2026-12-18, later the same day)

This record's **decision** is unchanged and stays in force: the OAIF
interface library `1.0.0` remains an engineering / conformance candidate and
nothing here records an admission, clearance or production claim. Three of
its point-in-time observations were overtaken by events and are corrected in
place, as amendments rather than by rewriting the dated findings above:

1. **Finding 5 is closed.** `governance/production-qualification.md:11` no
   longer tells a maintainer to preserve an unfetchable `pre-1.0.0` ref; it
   now states the measured tag and release counts and keeps commit
   `088d70c2e30953c09c46e988a8ce422d35174402` as the durable pointer.
2. **"0 tags, 0 releases" was true only for the instant it was measured.**
   The estate rescue re-published eleven `archive/2026-12-18/**` WIP
   snapshot tags, so the accurate statement is *no version tag and no GitHub
   Release*. The `not_claimed` row and the surface findings are reworded to
   that effect; the substance — this record creates no release surface — is
   unchanged.
3. **The README and status-site quotations above are pre-correction text.**
   `README.md` line 11 now says a version declaration "by itself creates no
   tag, GitHub Release or release asset", and its status-site determinism
   sentence is qualified the way `governance/build_status_site.py` already
   qualifies it: commit-derived content is byte-identical across rebuilds,
   with the live open-issue snapshot the single unpinned exception.

Separately, the owner issued the release authorization this record listed as
missing: on 2026-12-18 the owner authorized the release **act** for a 1.0.0
engineering / conformance candidate, with staged artifacts. That authorization
does not touch this record's machine block or any of the eight `NOT RECORDED`
admission decisions, which stay `NOT RECORDED` with `evidence: null`; it is
recorded in its own numbered record because a release act and an admission
decision are different authorities. Publishing to a normative or production
release remains unauthorized.

