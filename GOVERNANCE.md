# Governance

How decisions are actually taken in this repository, described from the records that carry them.
This page is a map of the machinery, not an authority above it: where this page and a record
disagree, the record wins and this page is the defect.

Nothing on this page is an approval, a review, an attestation, an accreditation, a certification or
a release decision, and no reviewer, approver or sign-off is named anywhere in it. That is not an
omission to be filled in. Agent-authored and author-authored work is not an independent review, and
an empty field here reflects a decision that has genuinely not been taken by anyone.

## Who owns the tree

`CODEOWNERS` is two lines: a comment and a single rule.

```
* @zarc-labs/maintainers
```

Every path in the repository routes review to the same team. There is no per-directory ownership,
no secondary reviewer and no area owner recorded. A path-scoped approval and a whole-tree approval
are therefore the same act here, and the ownership file carries no distinction between them.

The authority for substantive direction is the owner. `governance/design-freeze.md:3` records the
baseline freeze as an "Owner-directed freeze", and the same phrase ends the record: the freeze is a
fixed engineering reference point, "**not an approved normative standard or production release**".
`governance/release-gates.json` routes `owner_design_direction` evidence to the same file and names
`@zarc-labs/maintainers` as the owner for review routing.

## The fifteen release gates

`governance/release-gates.json` is the single place a release-readiness claim is made. Its format is
`oaif.release-gates/4`, its `candidate_version` is `4.0.0` and its `status` is
`FROZEN_REVIEW_CANDIDATE`. It declares 15 gates. Their recorded states are:

| Gate | State |
| --- | --- |
| `owner_design_direction` | `RECORDED` |
| `normative_admission` | `APPROVED` (owner decision 2026-12-24, `governance/adr/normative-admission-2026-12-24.md`) |
| `rights_clearance` | `NOT_RECORDED` |
| `independent_review` | `NOT_RUN` |
| `independent_implementations` | `NOT_RUN` |
| `external_binding_qualification` | `NOT_RUN` |
| `hardware_and_runtime_qualification` | `NOT_RUN` |
| `production_qualification` | `NOT_RUN` |
| `security_and_trust_qualification` | `NOT_RUN` |
| `supply_chain_integrity` | `NOT_RUN` |
| `release_authorization` | `GRANTED` (owner decision 2026-12-26, `governance/owner-decisions-2026-12-26.md`; it authorises a tag and publishes none) |
| `consumer_cutover` | `NOT_AUTHORIZED` |
| `binding_reference_slice_campaign` | `LOCAL_PASS` |
| `global_binding_completion` | `BLOCKED` |
| `design_baseline_freeze` | `OWNER_DIRECTED_CANDIDATE_FREEZE` |

Two of the fifteen now carry a positive owner decision: `normative_admission` of 2026-12-24 and
`release_authorization` of 2026-12-26, the latter authorising a tag and publishing none. One each records a
direction, a locally-passing campaign, a blocked backlog and a freeze that is not a release. That is six; the
remaining nine are open on evidence — eight `NOT_*` clearance or qualification states plus `consumer_cutover:
NOT_AUTHORIZED` — and no gate reads `PASS`: a grant is a decision, not an artifact, and none of these states is
externally pinned.

### Every gate state is self-attested

This is the most important property of the table above, and the file declares it about itself rather
than leaving it to be inferred. `governance/release-gates.json:6-7` reads:

```json
"gate_state_provenance": { "self_attested": true, "external_pinned_record": false, … }
```

and the `limitation` field in the same block states the consequence in full: every gate state is
enforced only by expected-value dicts in `tests/test_release_gates.py`, in the same editable tree,
"so a single commit can move both the claim and the check together". The file draws the explicit
parallel to the freeze record's own `verdict_at_source_revision: false`, and concludes: "a signed or
externally pinned gate record does not exist yet, and producing one is an owner act that is still
outstanding. Until such a record exists, every gate claim here is self-attested."

Reading a gate state is therefore reading what this repository currently asserts about itself, not
reading third-party confirmation of it. `gate_evidence` in the same file names, per gate, the
artifact a future external record would have to cite; several of those evidence fields are `null`.

### Gates this repository cannot pass alone

Several gates are blocked on parties outside the tree, and `governance/release-gates.json` says so in
its own vocabulary rather than deferring indefinitely. `governance/external-qualification-plan.md` is
the record of what an external programme would have to be. `oaif/register.py:148-155` names rungs 4
through 7 of the evidence ladder `EXTERNAL_RUNGS` and refuses an unattributed claim of independent
verification from inside the repository; `governance/completion-register.json` consequently counts 0
rows at each of those four rungs.

## The verification boundary

`.github/workflows/verify.yml` is the only workflow that gates anything. Its required job is named
`Required consolidated verification verdict` (`.github/workflows/verify.yml:30`), it runs on
`pull_request`, `push` and `workflow_dispatch`, and it asks for `contents: read` plus `actions: write`
— the second scope exists solely so the evidence upload step can create an artifact.

`governance/verification.md` opens by refusing every inference a green job might invite:

> Nothing in this file is an independent review, an approval, an accreditation, a certification, a
> compliance determination or a claim of verified platform support. The checker is authored by the
> same project it exercises.

It records that repository protection, DCO, external license clearance, independent approval and
release approval are separate from this job and are not established by it, and that hardware,
external mappings, provider behaviour, safety certification, production readiness and consumer
adoption are not assessed by the checker at all.

A second workflow, `.github/workflows/shared-free-quality-review.yml`, exists and **gates nothing**.
`governance/verification.md:26-33` records it as a `workflow_dispatch`-only caller of the
organisation's shared read-only advisory review that writes a job summary and counts findings without
failing, so it cannot influence the consolidated verdict.

`.github/workflows/publish.yml` derives and deploys the Pages surface. It refuses to publish a
drifted freeze inventory and requires byte-identical regeneration, and it refuses to publish a
surface that does not declare its own candidate state. It publishes a view of the records; it decides
nothing.

## The freeze record and how a change reaches it

`governance/baseline-4.0.0.json` pins one `(path, size, sha256)` row per tracked file at a frozen
revision. `oaif/baseline.py:297` refuses to write the record over a dirty working tree —
specifically, `git status --porcelain --untracked-files=no` must be empty, because the manifest
digests bytes and pinning uncommitted bytes would record a state that no commit contains. That is
why a re-pin is always the last commit of a wave rather than the first.

A freeze record cites a settled hosted verdict run by three fields:
`last_settled_verdict_run`, `last_settled_verdict_tests`, `last_settled_verdict_revision`. Three rules
govern them, all recorded in the artifacts themselves:

- Only a **settled** run may be cited — one that completed, as opposed to a queued or in-flight run,
  which is never evidence (`.github/pull_request_template.md`, `governance/verification.md`).
- Each cited run's figures are read from that run's own job log, never re-derived here. The
  test-count figure moved 578 → 925 → 929 → 949 across successive re-pins because each run's log
  reported its own number, not because a count was recalculated.
- A cited run must already have its own row in the settled-run ledger in
  `governance/verification.md`, added before the record is regenerated.

`governance/baseline-4.0.0.json` is generated. `governance/completion-register.json`,
`governance/completion-dashboard.md`, `governance/capability-matrix.json` and
`governance/architecture-coverage.json` are generated too, by `python -m oaif register-build` and its
neighbours. None of them is edited by hand; a hand-edited derived record is a defect even when the
bytes it ends up with look right.

The completion register is capped: `oaif/register.py:1641` sets `PUBLICATION_LIMIT = 1_000_000` and
`oaif/register.py:1754` refuses a payload over it. This is a real design constraint on evidence, not a
formality: adding a row is a decision with a measured cost, and the register carries a ceiling precisely
so that growth is visible before it is silently accommodated.

Dated 2026-12-23, at the revision this wave publishes: those two line numbers moved by four. The
constant stood at `:1637` and the refusal at `:1750` at `446e1dd`, which is the revision the records
below and in the relocation register directory measured against. The four are net and attributable: the
quarantine commit `017cc5b` grew the `slice_module` branch at `oaif/register.py:559` from one line to
five, and `bb68ea6` changed three lines in place without moving anything; measured as
`git diff -U0 446e1dd 92a2f6f -- oaif/register.py`. `0d8b7a5` then restored the file to 1826 lines
exactly, so the citations still resolving are the ones this corpus means. A record here that quotes
`:1637` or `:1750` is quoting its own measurement revision and is left alone rather than rewritten; the
two in this paragraph are the present-tense rule, so they are the ones that had to move.

**Correction 2026-12-23.** This paragraph read "`oaif/register.py:1633` sets `PUBLICATION_LIMIT =
MAX_BYTES * 3 // 4` — 786,432 bytes — and `oaif/register.py:1746` refuses" until the bound moved: owner decision F-8 (`e3b7d5e`, 2026-12-22) decoupled the bound from `MAX_BYTES`, replacing the derived `MAX_BYTES * 3 // 4` = 786,432,
because a publication budget that follows a parser input census is one fact written twice. measured 2026-12-23 at `446e1dd`: the register is 789,049 B, **210,951 B inside** `oaif/register.py:1637 PUBLICATION_LIMIT = 1_000_000`, while
the retired cap it was measured against has already been passed — the same register is 2,617 B *over*
786,432 and publishes. Every record in this repository that cites a register-headroom figure inherits
that history; where one is quoted it is quoted dated, and the free space reproduce with `python -c "import os; s=os.path.getsize('governance/completion-register.json'); print(s, 1_000_000 - s)"`, because the figure
decays with every regen rather than with time.

## Evidence retention

`governance/evidence-retention.md` answers audit finding OAIF-QA-037 and is explicit that it is
"authored governance record, review only … not an approval, a review, an attestation, a retention
certificate or a release decision".

It lists the ten members of the CI evidence bundle, records that the assembly step refuses an
incomplete bundle, and states the retention terms: the bundle is uploaded once as the artifact
`oaif-verification-evidence` with `retention-days: 90` and `if-no-files-found: error`, guarded by
`if: always()` so a failed leg still archives the record of the failure. The upload action is pinned
to a commit rather than a mutable tag.

Ninety days is the workflow's *request*, not a guaranteed horizon: the host may shorten it to the
repository or organisation artifact-retention ceiling, and that ceiling is a setting this tree
neither carries nor claims.

What the record then states plainly, under "What is NOT retained": nothing mirrors the artifact bytes
past the window — "there is no bucket, external archive, second store or off-host copy declared
anywhere in this repository, and this record does not invent one". See
`docs/known-limitations.md`.

## What decides, in order

Where rules speak to the same declaration, `specification/core.md:87` fixes the precedence and states
that a lower number never relaxes a higher one: the structural schema, then the core specification,
then a declared profile's rules, then the contract's own facets, then the accumulation derived from a
composition graph's pins, then a profile a composition declares for itself. Levels three through six
only add obligations. An apparent conflict between a profile rule and a declared facet value "is a
contradiction and is refused, never resolved by choosing a reading."

The same document refuses to let a checker's behaviour become an authority: "The refusal is the
normative result; the diagnostic is not." Two conformant implementations may name different rules for
one invalid document, and neither reading is the specification's.

## Contribution practice that is actually enforced

`CONTRIBUTING.md` records commit sign-off, the measured platform state around it, dependency-update
rules and the public/private surface boundary. `.github/pull_request_template.md` asks the author to
state which settled verdict a documentation-only change reuses and why the pinned tree is unchanged
apart from prose, and requires `git commit -s` on every commit.

Changing a dependency pin is not an agent action in this repository. `requirements.txt`,
`requirements-verification.txt` and `pyproject.toml`'s declared dependencies move only on an owner
decision, and `governance/release-gates.json` leaves `rights_clearance` at `NOT_RECORDED` because that
decision has not been made.

## Deliberate absences

Three things a governance document in another repository would assert are absent here on purpose.

**No decision register.** `specification/architecture.md:241` states it: "No decision register exists.
The design decisions this file records were taken before the trace and gate machinery, and
reconstructing a decision log for them would be invention, so the absence is stated rather than
filled." There are no architecture decision records in this tree and no back-filled ones. The
decisions are in `specification/architecture.md` and in the dated records under governance/, where
they can be read against the revision they describe.

**No approval for the candidate.** The candidate calls itself `FROZEN_REVIEW_CANDIDATE` in three
places, and `release_authorization` reads `GRANTED` only since the owner decision of 2026-12-26 at
`governance/owner-decisions-2026-12-26.md`, which authorises a tag and records no review, no rights
position and no qualification. No completion percentage is asserted anywhere
in this repository; `governance/completion-dashboard.md` is a derived view of per-row states, not a
score.

**No external pinned gate record.** Named above, because it is the limitation every other gate claim
depends on. Producing that record is an owner act and is outstanding.

## Reading a claim from this repository

A statement that something is verified, admitted, qualified or approved should be traceable to a
named artifact and, where it cites a run, to a settled run id and a revision. If a claim cannot be
traced to a record that carries it, it is not a governance position of this repository regardless of
where it is written — including on this page.
