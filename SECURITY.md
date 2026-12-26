# Security

## Reporting a suspected vulnerability

Report suspected vulnerabilities privately through this repository's **private
vulnerability reporting** intake:
<https://github.com/zarc-labs/OAIF/security/advisories/new>.

That intake exists; this sentence is no longer written as a condition. Measured
on 2026-12-20:

```
$ gh api repos/zarc-labs/OAIF/private-vulnerability-reporting --jq .enabled
true
```

Re-run that exact command before relying on this section. Private vulnerability
reporting is a repository setting held on the platform, not a property of the
bytes in this tree, so it can change without any commit here.

Do not post secrets, private vehicle data, proof-of-exploitation details or
sensitive information in public issues.

## There is no published private contact fallback

This file formerly told a reporter to contact the maintainer privately through
"the repository's published contact channel". No such channel exists. The pointer
has been removed rather than filled in, and the gap is named below.

Checked on 2026-12-20: `README.md`, `SECURITY.md`, `SUPPORT.md`,
`CONTRIBUTING.md` and `CODEOWNERS` publish no security address, mailbox or named
escalation role, and the `zarc-labs` org profile publishes no contact address
(`gh api orgs/zarc-labs --jq .email` returns nothing). `CODEOWNERS` contains
exactly one routing entry, `* @zarc-labs/maintainers`, which is a closed
review-routing team mention and not a private intake.

What follows from that:

- **Private vulnerability reporting is the only private intake that exists today.**
  If it is disabled when you need it, this repository has no working private
  fallback. That absence is a known gap pending an owner decision on a published
  contact route. It is recorded here deliberately instead of being covered with an
  address nobody has authorised.
- [GitHub abuse reporting](https://github.com/contact/report-abuse) remains
  available, because GitHub handles it independently of this project. Measured
  2026-12-20: `gh api repos/zarc-labs/OAIF/community/profile --jq
  .content_reports_enabled` returns `true`.
- Opening a public issue is **not** a private channel. Use it only for material
  that is already safe to publish.

## Platform security settings, as measured

Measured 2026-12-20 with `gh api repos/zarc-labs/OAIF --jq
.security_and_analysis`:

| setting | state |
| --- | --- |
| `dependabot_security_updates` | enabled |
| `secret_scanning` | enabled |
| `secret_scanning_push_protection` | enabled |
| `secret_scanning_non_provider_patterns` | disabled |
| `secret_scanning_validity_checks` | disabled |

Two of the five scanning sub-settings are disabled. Do not read the enabled rows
as coverage of the disabled ones.

Observed platform state, recorded without diagnosis: this file is on the default
branch (`gh api repos/zarc-labs/OAIF/contents/SECURITY.md` resolves, size 559
bytes at the revision this text replaced), yet
`gh api repos/zarc-labs/OAIF/community/profile` returns no `security_policy`
field and a `files` object with no `security` entry, with `health_percentage`
87. In other words GitHub was not registering this file as a security policy when
measured. No cause is claimed here and no fix for the registration is asserted;
the discrepancy is reported so a later reader knows the difference between this
document existing and the platform surfacing it.

## Triage and response

The statements below are scoped to what this tree can actually do. They name no
security team, no on-call rotation and no reviewer, because none is staffed or
published here.

What a report received through the intake above will get:

- A recorded disposition in the advisory, stating which revision of this tree the
  finding was checked against, rather than a silent close.
- If a finding is confirmed and changes this repository, the change lands as a
  commit and the freeze manifest `governance/baseline-4.0.0.json` is re-pinned, so
  a reporter can compare the pinned SHA-256 and byte count of any file named in the
  report instead of taking the response's word for it.
- Where a finding is not confirmed, the advisory says whether it was not
  reproducible against the pinned tree or out of scope under the list below.

What this project does **not** claim:

- **No response-time SLA is asserted, and none can be.**
  `governance/release-gates.json` records candidate `4.0.0` as
  `FROZEN_REVIEW_CANDIDATE` with `production_qualification: NOT_RUN`, and 10 of its
  15 gates read `NOT_*` or `BLOCKED`; `release_authorization` has read `GRANTED` since the owner
  decision of 2026-12-26 at `governance/owner-decisions-2026-12-26.md`, which authorises a tag and
  qualifies nothing and publishes nothing. A triage window would describe a supported product that does not
  exist, so the gates are stated as the reason no window is offered.
- No bug bounty, no paid or volunteer on-call role, no embargo commitment, no
  CVE-numbering authority and no safe-harbour promise is offered here. Saying so
  is not a refusal; it is the current state.

For a specification and authoring candidate with no deployed runtime, the
following are **not** security issues in this repository:

- A finding that requires a deployed OAIF runtime, vehicle bus, ECU or production
  gateway to reach. Nothing published here runs in a vehicle.
- The state of the platform settings tabulated above, which are repository
  administration rather than defects in the specification or the checker.
- An unmet release gate that `governance/release-gates.json` already records as
  unmet, including absent independent review and absent qualification.
- Hardening absent from examples/ or generated synthetic content.

Send findings that do depend on a deployed runtime to whichever implementer
deployed it; this candidate cannot remediate them.

## Standing limits of this candidate

This candidate runs authoring checks locally and does not provide production
vehicle access. Treat imports and generators as untrusted; do not run unreviewed
code. No supported production release or guarantee is claimed.

Dependency advisories and pinned CVEs. A security advisory does not move a pin automatically. What happens on a pinned CVE is the landing sequence CONTRIBUTING.md already records for any dependency change -- the pin edit is committed, the freeze record is regenerated from an earlier settled run, and the consolidated verdict measures the result -- and whether the pin may move at all is an owner decision under freeze change control, because the tree is a frozen review candidate; opening a Dependabot pull request is a proposal, not acceptance. Advisory-driven pin movement has occurred in this tree: the requirements-verification.txt header records that versions match the campaign "except where a security advisory moves a pin above the version that campaign recorded", and the mcp rows carry the five advisories that moved that pin. Two recorded facts a reader should not assume away: the Dependabot configuration disables scheduled version-update pull requests during the freeze and applies no labels; security-only changes remain subject to the same main-branch review and re-pin procedure (.github/dependabot.yml); and the verification runner image is ubuntu-24.04 in .github/workflows/verify.yml and .github/workflows/publish.yml, measured at this revision -- refreshing it is likewise a frozen-input change under the same owner decision. Known gap, narrowed by the reporting and triage sections above: This file now points at a concrete intake -- the private vulnerability reporting URL recorded above, measured enabled -- and at a recorded triage and disposition path, but no mailbox, no on-call role and no response-time SLA is recorded anywhere in the tree; each of those three is stated absent above rather than filled by invention, and the gap that remains is recorded as pending an owner decision.

Privacy. The tool handles no personal data. Measured at this revision: the authoring checker reads only operator-supplied interface-definition documents (contracts, plans, reports, envelopes, offers and requirements named on its command line) and this repository's own committed specification, schema, example and governance files; the digest index hashes only files under the repository root; no module in oaif/ reads user identity, home-directory or network state (the single environment read is the MPI test slice's OMPI_COMM_WORLD_SIZE); the checker's own commands open no network connection, and the native test slices in tools/native.py bind their peers to loopback or in-process transports only (bindings/README.md). Repository policy here and in SUPPORT.md directs contributors away from real vehicle data, secrets and restricted supplier definitions; inputs are expected to be synthetic interface definitions, and no telemetry or remote service is contacted.

