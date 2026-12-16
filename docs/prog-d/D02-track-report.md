# Programme D — Track D02 report: semantic foundation completion

Date: 2026-12-16. Branch `prog-d/d02-semantic-foundation`, base `origin/main`
`8b700b6` (includes merged PR #126). Draft, review-only, non-normative. No
owner approval, normative admission, certification or release is claimed or
implied. All work is new files inside the declared ownership
(`docs/prog-d/D02-ownership.json`), plus the append-only disposition ledger
rule.

## Scope delivered

Three provider-independent paired review models completing semantic
foundation areas that were not covered at base commit `8b700b6`:

1. Namespace and identifier semantics (`d02-namespace-review-01`): explicit
   namespace declaration, token grammar, monotonic identifier revisions,
   exact-revision resolution, terminal retirement, no implicit global search.
2. Versioning policy semantics (`d02-versioning-review-01`): three-component
   version grammar, comparison, change classification (patch/minor/major),
   compatibility, non-decreasing published-sequence admission.
3. Capability and quality semantics (`d02-capability-review-01`): declared
   capabilities with modes, review-status quality ladder
   (UNREVIEWED -> SELF_DECLARED -> QUALIFIED), up-only annotation, terminal
   retirement. Quality labels are review standing only — not certifications,
   measurements or admission decisions.

Each model ships: Python + Node implementations (mirroring the existing
`storage_ownership_review` pair conventions), hand-written vectors written
before implementation, a `metamodel/check_d02_*_review.mjs` vector check, a
`conformance/check_d02_*_review.mjs` validator that additionally cross-checks
the new draft IDL (status tables, event field shapes, grammar examples,
pointer shapes), a draft `idl/draft-*.json` following existing IDL
conventions, and `tests/test_d02_*` covering Python vectors, Node vectors via
subprocess, conformance validators, review scope/pins, negative cases and
semantic invariants (namespace isolation, quality ladder ordering).

Validity semantics are exercised inside every model as explicit refusal
statuses (`INVALID`, `UNKNOWN_NAMESPACE`, `UNDEFINED`, `REVISION_MISMATCH`,
`DOWNGRADE_REFUSED`, `MODE_MISMATCH`, `NON_MONOTONIC`, ...) with a no-mutation
guarantee verified by the vector checks.

## Audit table (plan §6.2 targets)

| Plan target | State at base 8b700b6 | Implemented by D02 | Remaining |
|---|---|---|---|
| Portable type definitions | Covered: `idl/draft-portable-type-model-v1/v2.json`, `conformance/portable_types.mjs`, `check-portable-types.mjs` | Not touched (already covered) | None for this track |
| Ownership | Covered: `metamodel/storage-ownership-review-01` pair | Not touched (already covered) | None for this track |
| Identifiers | Partial: `identity` portable type, token grammars inside models | D02 namespace model adds qualified identifiers with revisions | Canonical identifier registry semantics remain open |
| Namespaces | Not covered | D02 namespace/identifier model pair + `idl/draft-namespace-model-v1.json` + checks + tests | Cross-namespace aliasing/export semantics remain open (out of scope, recorded) |
| Versioning | Not covered (no version-policy model at base) | D02 versioning model pair + `idl/draft-versioning-policy-v1.json` + checks + tests | Prerelease/build ordering and version-range negotiation remain open (dependency track) |
| Structured data | Covered: portable-type record/sequence/map/array/bitfield kinds | Not touched (already covered) | None for this track |
| Common outcomes | Covered: `outcome-review-01`, `conformance/common_outcomes.mjs` | Not touched (already covered) | None for this track |
| Validity | Partial: refusal statuses inside existing models | D02 models add explicit validity/refusal tables cross-checked against IDLs | Formal validity theory for the canonical metamodel remains open |
| Quality | Partial: `quality` enum in portable types, clock-quality review | D02 capability model adds the review-status quality ladder with up-only annotation | Measured quality, confidence and SLA semantics deliberately out of scope |
| Capabilities | Not covered | D02 capability model pair + `idl/draft-capability-model-v1.json` + checks + tests | Capability negotiation and entitlements remain open |
| Provider independence | Existing models provider-independent | D02 models assume no vendor, runtime, transport or toolchain | Ongoing review obligation |

## Gate totals (verbatim)

### Baseline (pristine `origin/main` 8b700b6, detached worktree, before any D02 commit)

`python -m unittest discover -s tests -p "test_*.py"`:

```
Ran 252 tests in 202.152s
FAILED (errors=1)
```

The single error is pre-existing and outside D02 ownership:
`test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers`
fails with `FileNotFoundError: [WinError 2]` because the `cc` compiler is not
on PATH on this host (`gcc`, `g++` and `c++` exist; `cc` does not). Standalone
re-run in the pristine worktree reproduces the identical error, so it is an
environment gap, not a load flake and not a D02 regression:

```
Ran 2 tests in 47.061s
FAILED (errors=1)
```

### Post-change (branch head after D02 implementation commit)

`python -m unittest discover -s tests -p "test_*.py"`:

```
Ran 270 tests in 310.496s
FAILED (errors=1)
```

The single error is the identical pre-existing baseline failure,
`test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers`
(`FileNotFoundError`, `cc` not on PATH), reproduced standalone at the pristine
base. The 18 new D02 tests (252 -> 270) all pass; there are no new failures
and no D02-owned file is implicated.

### Node gates

```
node conformance/check-observations.mjs   -> exit 0 :: JavaScript review vectors passed: 38
node conformance/check-binary32.mjs       -> exit 0 :: Binary32 JavaScript vectors passed: 17
```

New D02 validators (all exit 0):

```
node metamodel/check_d02_namespace_review.mjs    -> {"vectors":8,"steps":31}
node metamodel/check_d02_versioning_review.mjs   -> {"cases":25}
node metamodel/check_d02_capability_review.mjs   -> {"vectors":6,"steps":24}
node conformance/check_d02_namespace_review.mjs  -> {"schema":"oaif.d02-namespace-conformance/1","scope":"REVIEW_ONLY","vectors":8,"steps":31,"statuses_exercised":["BAD_FIRST_REVISION","DUPLICATE","DUPLICATE_REVISION","INVALID","OK","RETIRED","REVISION_MISMATCH","STALE_REVISION","UNDEFINED","UNKNOWN_NAMESPACE"],"idl_statuses":10,"status":"PASS","normative_admission":false,"independent_qualification":"NOT RUN"}
node conformance/check_d02_versioning_review.mjs -> {"schema":"oaif.d02-versioning-conformance/1","scope":"REVIEW_ONLY","cases":25,"status":"PASS","normative_admission":false,"independent_qualification":"NOT RUN"}
node conformance/check_d02_capability_review.mjs -> {"schema":"oaif.d02-capability-conformance/1","scope":"REVIEW_ONLY","vectors":6,"steps":24,"statuses_exercised":["DOWNGRADE_REFUSED","DUPLICATE","INVALID","MODE_MISMATCH","NO_CHANGE","OK","RETIRED","UNDEFINED"],"idl_statuses":8,"status":"PASS","normative_admission":false,"independent_qualification":"NOT RUN"}
```

Namespace and capability status tables are fully exercised (10/10 and 8/8
statuses appear in vectors); versioning status tables are fully covered by
the 25 cases.

### Governance gates (must keep exiting 2)

```
python -m governance.release_readiness --require-production                 -> exit 2
python -m governance.draft_admission --require-production                   -> exit 2
python -m governance.release_readiness --require-production --commit <head> -> exit 2
python -m governance.draft_admission --require-production --commit <head>   -> exit 2 (report shows "tracked_paths": 404)
```

No validator, approval gate or rejection behavior was weakened; no controlled
or blob-pinned file was modified.

## Honest NOT RUN gaps

- Emulator, hardware and browser checks: NOT RUN (no emulators installed; not
  applicable to these pure review models).
- Formal verification / proof of model equivalence beyond shared vectors:
  NOT RUN. Equivalence is evidenced by identical hand-written vectors passing
  in both languages, not by proof.
- Physical clock accuracy, physical qualification, formal release: deferred,
  NOT RUN, as always.
- CPython 3.12 CI matrix: NOT RUN here (host is CPython 3.14.10 with pinned
  deps importable: attrs 26.1.0, jsonschema 4.26.0); CI remains the authority.
- `cc`-dependent native consumer test: fails at baseline on this host because
  `cc` is not on PATH (see baseline section); recorded, not fixed (outside
  ownership).

## Integration items (for the integrator; D02 does not touch these files)

1. `governance/local-tree-disposition.json`: D02 appended 28 entries
   (27 `COMPLETE` + 1 `RETAIN` for the ownership JSON) after the final
   pre-existing entry (the two `governance/2026-12-16-*` entries from bf7bd5f),
   plus one `RETAIN` entry for `docs/prog-d/D02-track-report.md` in the report
   commit. Merge-time conflicts resolve by union of entries. Total entries
   after D02: 405.
2. `governance/semantic-metamodel-index-review.json` and
   `conformance/semantic_index.mjs`: the three new IDLs
   (`idl/draft-namespace-model-v1.json`, `idl/draft-versioning-policy-v1.json`,
   `idl/draft-capability-model-v1.json`) are not registered in the semantic
   metamodel index; adding them requires editing pinned/controlled evidence,
   so it is left to the owner/integrator.
3. `registry/draft-interfaces.json`: no new registry identity is claimed by
   D02; if the owner wants the new models represented there, that is a
   controlled edit outside this track.
4. Generator wiring (D07): the new IDLs follow existing conventions but no
   generator consumes them; D07 owns generator wiring if desired.
5. `requirements/draft-increment-01/review-evidence-index.json`: D02 files are
   new and unpinned; if the owner wants them pinned as review evidence, that
   is a controlled edit outside this track.
6. Baseline environment gap: `tests/test_counter_sdk_review.py` requires a
   `cc` compiler that is absent on this host (pre-existing failure at 8b700b6,
   reproduced standalone); CI or host toolchain naming should be reconciled by
   the owner.

## Boundaries

Draft/review-proposal status only. Owner review gate stands. Nothing in this
track admits, approves, certifies or releases anything.