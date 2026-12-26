# Owner decisions of 2026-12-26 — G-4 reversed, `v4.0.0` authorized, and what that grant does not buy

Status: a governance record carrying one owner decision and refusing to carry several. The owner's
instruction is named verbatim in §1. The text of this file is `DELEGATED_AGENT`-authored on that
instruction, and the decision inside it is the owner's act, recorded with actor `PROJECT_OWNER` in the
`decisions` entry of `governance/release-gates.json`. Nothing here is an independent review, an audit,
an attestation, a sign-off, a qualification, a conformance result or a signature, and it names no human
reviewer, approver or review date, because none was supplied and none acted. No reviewer, approver or
review date is recorded here; none was supplied.

## 1. The instruction this decision stands on

The owner's instruction of 2026-12-26, verbatim: **"fix and Release 4.0.0 OAIF"** followed by **"After
the use several agents to finish the zarc and zarc studio realization"**. Read against the standing
delegation recorded in `governance/owner-decisions-2026-12-24.md` §1, that instruction was put to the
owner as a choice between four recorded courses, each named with the gate state it presupposed, and the
owner chose, verbatim: **"Flip G-4 and tag v4.0.0 stable"**.

The facts the owner was shown before choosing, all measured rather than quoted from a record:

- `governance/release-gates.json` carried fifteen gates and no `PASS`; `release_authorization` read
  `NOT_GRANTED` under owner decision G-4 of 2026-12-23, and `gate_state_provenance` read
  `self_attested: true` with `external_pinned_record: false`.
- `python -m oaif register-verify` on the tree this record lands on reports `total: 477`,
  `gate_ready: 0`, `remaining: 224`, `independently_verified: 0`, `QUALIFIED: 0` and external blockers
  of 34 external specifications, 14 independent assessments, 13 licensing authorizations, 7 physical
  hardware items and 3 OEM or supplier access routes.
- The remote carried **zero tags and zero GitHub Releases**, which no governance record had noted as
  having happened; the local clone still carries 47 tags, and the records that enumerate published tags
  (`governance/relocation/release-acceptance-matrix-4.0.0.md`, `governance/maturity-model.md`) are stale
  against the remote. `governance/evidence-retention.md` states that "the bytes travel with the tags that
  name them", which the measurement contradicts: `governance/baseline-2.0.0.json` and
  `governance/baseline-3.0.0.json` are reachable from `main` ancestry alone.
- `main` requires the context `Required consolidated verification verdict`, `strict` status checks, and
  one approving review with `enforce_admins: false`. The only human contributor to this repository is the
  owner, so the approving review of a pull request the owner authored cannot come from anyone else
  without an owner act on the protection itself.

## 2. What this decision moves

One gate. `release_authorization` moves from `NOT_GRANTED` to `GRANTED`, with the decision record this
file is, and `governance/release-gates.json` gains a `decisions.release_authorization` entry naming it.
`tests/test_release_gates.py::test_granted_gates_require_decision_records` is what makes that pairing
enforceable rather than decorative: an admission-shaped value without an in-tree record path, a non-agent
actor and a bare `YYYY-MM-DD` date is red there, so the grant is checked, not asserted.

The consequence the owner authorized is specific: the release lane may produce a `v4.0.0` tag and a
GitHub Release at the approved protected `main` commit, and the candidate is no longer handed back
unreleased. Owner decision G-4's second clause -- "Advance the candidate; no tag, no release" -- is
reversed as to its second clause only. The rest of G-4, which states that the wave hands back the tag and
records no reviewer, stands as the history it describes.

## 3. What this decision does not move, and cannot

A grant is a decision, not an artifact. The following states stay exactly as they are, because each one
reports whether something *exists* rather than whether it is permitted, and no owner instruction creates
the missing thing:

| Gate | State after this record | Why a grant cannot move it |
| --- | --- | --- |
| `rights_clearance` | `NOT_RECORDED` | No rights-clearance campaign, method or artifact is recorded anywhere in the tree. |
| `independent_review` | `NOT_RUN` | There is no independent reviewer; the sole human contributor authored the candidate. |
| `independent_implementations` | `NOT_RUN` | No second implementation of the contract by another party exists. |
| `external_binding_qualification` | `NOT_RUN` | No external binding qualification run is recorded. |
| `hardware_and_runtime_qualification` | `NOT_RUN` | No hardware admission exists; nothing in this repository can boot a target. |
| `production_qualification` | `NOT_RUN` | No production qualification method is recorded. |
| `security_and_trust_qualification` | `NOT_RUN` | No trust-and-safety campaign has been run. |
| `supply_chain_integrity` | `NOT_RUN` | Pins exist; no integrity process gates them. |
| `consumer_cutover` | `NOT_AUTHORIZED` | The owner's instruction of 2026-12-26 names a release, not a consumer migration, and 224 obligations remain open. |
| `global_binding_completion` | `BLOCKED` | `fully_qualified: 0` in `governance/baseline-4.0.0.json`, read from the catalog. |

`normative_admission` (`APPROVED`, 2026-12-24), `owner_design_direction` (`RECORDED`),
`binding_reference_slice_campaign` (`LOCAL_PASS`) and `design_baseline_freeze`
(`OWNER_DIRECTED_CANDIDATE_FREEZE`) are untouched by this record.

## 4. The residual risk the owner accepted

The published surface keeps disclaiming what it does not assert. `oaif/status.py` copies gate values
verbatim from `governance/release-gates.json`, and its `NOT_ASSERTED` tuple continues to name
"release authorization" as a claim the *published record* refuses to make, because the publication route
this repository uses is deliberately separated from the release decision: `tests/test_status.py` keeps
`release_authorization` in `SEPARATION_GATES`, and a granted release is still not publishable on that
route. The release therefore lives in this record and in the tag, not in a normative page that tells a
consumer the estate is approved.

Also unremedied, and disclosed rather than repaired by this decision:

- Every gate state remains **self-attested**. `gate_state_provenance.external_pinned_record` stays
  `false`; the states are enforced by expected-value dicts in the same editable tree, and a signed or
  externally pinned gate record does not exist. Producing one is an owner act that is still outstanding.
- The `v4.0.0` tag will be **unsigned**. No signing key or trust anchor is recorded in this repository.
- No gate is `PASS`. `gate_ready: 0` in the completion register is the release's honest headline, and the
  release notes say so.
- The freeze record cannot cite a verdict on its own tip: `verdict_at_source_revision` stays `false` and
  `verdict_revision_relation` reads `STRICT_ANCESTOR_OF_FROZEN_REVISION`, which
  `governance/relocation/release-acceptance-matrix-4.0.0.md` records as criterion A14 being structurally
  unclosable by sequencing rather than a defect this fold leaves in place.
- Historical materials are not retired by this record. There is nothing to delete -- the remote already
  carries zero tags and zero releases -- and the disposition question the A11 criterion asks (preserve
  unrelabeled, rather than remove) is untouched by the tag this decision authorizes.

## 5. What the release consists of, and where its evidence lands

The authorized procedure, in the order the records state it: settle the consolidated verdict on the
candidate at `8db90fd9` -- named exactly in `governance/verification.md` -- merge the reviewed candidate to
`main`, verify the resulting protected `main` head from its own hosted run, then create `v4.0.0` at that
exact commit and publish the release. Nothing in this file pre-records the tag, the commit it names or the
run that attests it, because none of them exists yet; each is added by a dated section here after it
settles, in the append-only form `governance/owner-decisions-2026-12-23.md` uses for its own corrections.

Measured against: the reconstruction-branch candidate tree this record lands on -- the commit that carries
this record is part of the release fold itself, and this file's own wording is inside the surface that
fold re-pins. The settled green consolidated verdict this record relies on is run 51862812834 at
`8db90fd96fa2784e4e66ad38554f1f92163fd499`, `Ran 1143 tests in 240.791s` then `OK`, ledgered in
`governance/verification.md`.
