# Release notes: practice and template

The rules for writing a release note in this repository, and the shape a note takes when those rules are
satisfied. This is a practice document. It contains no release notes, records no approval, and authorises
no publication.

A release note here is a claim about a revision, so it inherits the constraints the records already place
on claims. `governance/release-gates.json:6-7` marks every gate state `self_attested: true` with
`external_pinned_record: false`, and its `limitation` field explains why: the checks live in the same
editable tree as the claims. A release note written in that tree carries the same property, and should say
so rather than sound like a third party wrote it.

## When a note may be written

A note describes a published artifact. Nothing in this repository's 4.0.0 line has been published, and the hosted
project carries no published artifact of any line: measured 2026-12-26, `GET /repos/zarc-labs/OAIF/releases` and
`GET /repos/zarc-labs/OAIF/tags` each return 0, while `git tag` lists 47 unpushed local names including `v1.0.0`
and `v3.0.0`. The earlier `v1.0.0` GitHub Release was removed on 2026-12-25 with the owner-authorized cleanup, which also removed all 46 historical remote tags; the current absence of a release is not evidence that none was ever published. Re-derive the current count using `gh api repos/zarc-labs/OAIF/releases --jq length`. The 4.0.0
identity lives in `oaif/__init__.py:25` and in committed records, and `governance/baseline-4.0.0.json` calls the
state `FROZEN_REVIEW_CANDIDATE`. Release authorization was granted by the owner decision of 2026-12-26 at
`governance/owner-decisions-2026-12-26.md`; that decision permits a `v4.0.0` tag and a GitHub Release to be
made, and neither had been made when this page was last rewritten.

The correct output while the tag and the release do not yet exist is therefore `CHANGELOG.md`, which records
unreleased content as unreleased. Once they exist, a note may describe them — and must take its identity
fields from the tag, the commit and the release record rather than from this paragraph. Writing notes before
those artifacts exist would create the one thing the records refuse: an impression that something shipped.

## What a note may cite

Every factual claim in a note must resolve to an artifact a reader can open at the revision the note
describes. Permitted sources:

| Claim type | Must cite | May not cite |
| --- | --- | --- |
| What changed | commits reachable from the tagged revision | a plan, an intention, or a draft under research/ |
| Test status | a **settled** hosted run id, its revision, and the `Ran N tests` figure read from that run's own log | a queued or in-flight run; a figure re-derived by hand |
| Byte identity | a path plus SHA-256 present in `governance/baseline-4.0.0.json` | a digest not carried in the freeze record |
| Coverage | a count re-derived from `bindings/catalog.json` or `governance/completion-register.json` at this revision | a figure quoted from older prose |
| Qualification | the register row's state and the evidence field it names | the word "qualified" — see below |
| Gate position | the state in `governance/release-gates.json`, plus its `self_attested` provenance | a green tick standing for the whole file |
| A standard's terms | a pinned edition and the rights basis for reading it | an edition nobody recorded, or a clause number nobody verified |

Two standing rules apply to all of them.

**Counts are revision-pinned and reproducible.** A note states the number, the artifact and the command that
re-derives it. `governance/completion-dashboard.md`'s own header models the discipline: "The numbers here
are a rendering: a row moves only when the register says it moves."

**An absent value is written as an absent value.** Where the repository's vocabulary has a token, use it:
`NOT_RECORDED`, `NOT_RUN`, `NOT_ASSESSED`, `BLOCKED_EXTERNAL`, `PENDING`, `NO_APPROVAL_RECORDED`.
`oaif/qualification.py:33` binds `NOT_RECORDED` for exactly this purpose, and
`oaif/qualification.py:193-194` refuses a recorded identity holding the sentinel — the vocabulary keeps
"nobody wrote this down" distinct from "this did not happen". Never leave a field blank to imply it was
never needed, and never fill one with a plausible value.

## What a note may never claim

These are refusals the artifacts already enforce, collected in one place so a note cannot reintroduce them.

- **An approval, a review, a sign-off or a review date.** None exists anywhere in this repository, and none
  can be created by a document about a release. Agent-authored and author-authored work is not an
  independent review. `independent_review` reads `NOT_RUN` in `governance/release-gates.json`, and
  `release_authorization` reads `GRANTED` there only since the owner decision of 2026-12-26 at
  `governance/owner-decisions-2026-12-26.md` — a decision that supplies no evidence and names no reviewer. A
  note repeats those states or says nothing about them.
- **A completion percentage.** Nothing in this repository asserts one, and the register publishes
  per-criterion counts instead. `governance/completion-register.json` has 477 rows at this tip (476 at
  `b3ee4be`), 476 of which read
  `NOT_RUN` for qualification and 0 of which reach `QUALIFIED`; a percentage computed from that would either
  read as total failure or hide the denominator. State the counts.
- **That a binding is qualified, or a device exercised.** The register reserves `QUALIFIED` for
  independently approved evidence and no row holds it. `DEVICE_EXERCISED` is defined at
  `oaif/catalog.py:22` and appears 0 times in `bindings/catalog.json`. `specification/interoperability.md:340`
  records that qualification intake answers at best `EVIDENCE_PRESENT_REVIEW_REQUIRED` and "never
  'qualified'", and that "changing a status string is not approval".
- **Formal compliance, certification, or conformance to a standard.** `specification/architecture.md:100`
  lists ISO certification among the explicit non-goals. A mapping to a standard's surface is a mapping, not a
  conformance result, and the catalog's `scope` field says "No row implies production certification."
- **Universal or cross-version compatibility.** `specification/core.md:26` records that the canonical
  representation is "a declared OAIF representation profile, not a claim of RFC 8785 compatibility" — a
  sentence worth quoting whenever a note mentions a format. A claim that a tool enumerates every violated rule
  "requires separate evidence that this specification does not provide" (`specification/core.md:89`).
- **That a build, compile or run happened.** All 13 SDK manifests read
  `toolchain.status = "GENERATED_NOT_COMPILED"` with `measured_on_this_host: false`, and the generator states
  the rule: "a build claim needs the toolchain to have run." Generated is not compiled.
- **Hardware, timing, safety or security behaviour.** `specification/architecture.md:210,212` make
  "Bounded execution: no claim is made" and "Liveness: delegated, not provided" standing non-claims, and
  `governance/verification.md` states that hardware, external mappings, provider behaviour, safety
  certification, production readiness and consumer adoption are not assessed by the checker at all.
- **That evidence is durable.** `governance/evidence-retention.md` records a 90-day artifact window, that
  nothing mirrors the bytes past it, and that 90 days is the workflow's *request* rather than a guaranteed
  horizon. A note citing a run should name the run and state that its logs may already be gone.
- **That a digest authenticates a verdict.** "A digest binds bytes, not identity … never that a verdict was
  correct, reviewed or approved" (`governance/evidence-retention.md`). A pin is an integrity statement.
- **That an ADR or decision record backs the change.** `specification/architecture.md:241` states no decision
  register exists, and reconstructing one "would be invention". Point at the dated record instead.
- **Retrospective scope.** A note describes the revision it names. `governance/design-freeze.md:3` records that
  the 4.0.0 candidate is a clean-sheet review baseline with no legacy support required, so a note must not
  imply migration guidance, compatibility promises or upgrade paths that the candidate does not offer.

## Where a note must say what it does not establish

Every normative document in this repository carries such a passage — `conformance/README.md` opens with
"Status: PROPOSED / REVIEW ONLY / NON-NORMATIVE", research/third-party-inventory-2026-12-20/README.md
states "It is not a rights clearance, not an approval, not qualification evidence and not release evidence",
and `governance/evidence-retention.md` says its own file "is not an approval, a review, an attestation, a
retention certificate or a release decision, and it records none". A release note follows the same habit: a
closing section naming what the note establishes and what it does not, written so a reader cannot accidentally
infer the difference.

## Template

```markdown
# OAIF <version> — <one-line characterisation>

Status: <FROZEN_REVIEW_CANDIDATE | PUBLISHED | …> as recorded in <artifact>.
This note is a description of a revision, not an approval, a review, a qualification or a release
decision, and it records none of those.

## Identity

- Tag: <tag or "no tag exists for this version">
- Commit: <40-hex>
- Freeze record: <path, or "none">
- GitHub Release: <url, or "none published">
- Released: <ISO date from the publication record, or "NOT_RECORDED — not published">

## What changed

<Externally visible change to contract, schemas, tool surface, binding program or governance records.
Each entry cites a commit reachable from the commit above. Regeneration of a derived record is labelled
regeneration.>

## Verification

- Settled verdict run: <id> at revision <40-hex>, relation to this revision:
  <STRICT_ANCESTOR_OF_FROZEN_REVISION | at-revision | NOT_RECORDED>
- Test methods reported by that run's own log: <N>
- `verdict_at_source_revision`: <value read from the freeze record>
- Evidence bundle: artifact `oaif-verification-evidence`, retained 90 days from the run, no off-host mirror
- Gate states: <list the non-green ones from governance/release-gates.json>

## Coverage at this revision

<Counts re-derived by the commands below, never restated from earlier prose. Name the artifact and the
command for each.>

## What this release does not establish

<Every refusal above that a reader might otherwise infer. Empty fields stay empty and named with the
repository's own token.>

## Known limitations carried forward

<Link to docs/known-limitations.md and name the section numbers that apply.>

## Reproducing the figures on this page

<Commands, as in CHANGELOG.md and docs/known-limitations.md.>
```

## Rules about the note itself

- A note is authored at or after the revision it describes, and its figures were measured at that revision.
  `oaif/baseline.py:297` refuses to pin uncommitted bytes; the same instinct applies to prose about bytes.
- A documentation-only change reuses an existing settled verdict and says which one, and why the pinned tree is
  unchanged apart from prose — `.github/pull_request_template.md:32`.
- A note never edits a generated artifact to agree with it. If `governance/completion-register.json` disagrees
  with a note, the note is wrong or the register needs its generator changed and re-run.
- Version numbers in a note come from the release authority, not from a restatement. Historical figures inside
  records — the v1.0.0 and v3.0.0 rows, dated register entries — are not retroactively updated to match a new
  release, because rewriting a dated record destroys the evidence it exists to carry.
- Never push, tag, or create a release as part of writing one. Those are owner acts.

## Related

- [`../CHANGELOG.md`](../CHANGELOG.md) — what has and has not been published, measured from Git.
- [`../GOVERNANCE.md`](../GOVERNANCE.md) — which gate a note may claim has moved.
- [`known-limitations.md`](known-limitations.md) — the gaps a note must carry forward instead of closing.
- [`../governance/evidence-retention.md`](../governance/evidence-retention.md) — how long the evidence a note
  cites stays retrievable.
