# Programme D — Track D05 report: service and communication semantics

Date: 2026-12-16. Branch `prog-d/d05-service-communication`, base `origin/main` `8b700b63491f097409cd7e05661aab4b0918aabe` (includes merged PR #126).

Status: REVIEW ONLY. This track adds draft/review-proposal evidence. No normative specification, production release, certification, admission or approval is claimed or authorized. Owner review gate stands; nothing here was merged by this track.

## 1. Scope delivered

Plan §6.5 target: complete service lifecycle, discovery, request/response behavior, publication/subscription behavior, dependencies, common outcomes, availability and governed communication contracts, using multiple separately implemented software participants for interoperability testing.

New assets (all NEW files inside declared ownership; see `docs/track-reports/stateful-service-ownership.json`):

- Four two-language metamodel review pairs, each with Python + Node ESM implementations, a Node checker, and review assets (README.md, model.json, vectors.json):
  - `metamodel/service_discovery_model.{mjs,py}` + `metamodel/service-discovery-review-01/` + `metamodel/check_service_discovery_review.mjs` — registration, exact-identity discovery refusals (UNKNOWN_SERVICE, UNSUPPORTED_REVISION, UNAVAILABLE, DUPLICATE_ENTRY), recursive dependency-composed availability (DEPENDENCY_UNKNOWN, DEPENDENCY_UNAVAILABLE, CYCLIC_DEPENDENCY including self-dependency).
  - `metamodel/publication_subscription_model.{mjs,py}` + `metamodel/publication-subscription-review-01/` + `metamodel/check_publication_subscription_review.mjs` — bounded broker, per-topic strictly increasing sequences, duplicate-publication refusal, FIFO poll, late-subscriber semantics, capacity FULL refusal, terminal subscriber close with discarded count.
  - `metamodel/availability_dependency_model.{mjs,py}` + `metamodel/availability-dependency-review-01/` + `metamodel/check_availability_dependency_review.mjs` — declared dependencies, intrinsic availability, recursive effective availability with cycle detection, governed invoke outcomes (request identity, inclusive logical deadline, distinct dependency causes).
  - `metamodel/governed_communication_model.{mjs,py}` + `metamodel/governed-communication-review-01/` + `metamodel/check_governed_communication_review.mjs` — exact contract compatibility (COMPATIBLE / INCOMPATIBLE_REVISION / UNKNOWN_CONTRACT), one-mode channels, terminal OPEN -> CLOSED lifecycle, session identity/deadline/settlement governance (NOT_DUE, DEADLINE_EXCEEDED, TIMED_OUT), mode governance (MODE_NOT_GOVERNED), duplicate publication refusal.
- Two separately implemented local interop participants (`conformance/stateful-service-interop/participant_python.py`, `conformance/stateful-service-interop/participant_node.mjs`) speaking `oaif.d05-interop/1` JSON-lines frames over local stdio subprocess fixtures. Each supports a `--peer` pure-relay mode, so participants exchange frames participant-to-participant as well as driver-to-participant. No sockets, no network services, no external infrastructure.
- Two conformance gates: `conformance/check_stateful_service.mjs` (Node driver) and `conformance/check_stateful_service.py` (Python companion). Each replays all review vectors and track vectors through its own language implementations, then runs the shared scenario in two phases (direct host in the other language; peer relay through the local participant host).
- Track vectors: `test-vectors/d05-discovery-refusals-v1.json`, `test-vectors/d05-dependency-unavailability-v1.json`, `test-vectors/d05-service-lifecycle-v1.json`, `test-vectors/d05-interop-scenario-v1.json`.
- Tests: `tests/test_stateful_service_service_discovery.py`, `tests/test_stateful_service_publication_subscription.py`, `tests/test_stateful_service_availability_dependency.py`, `tests/test_stateful_service_governed_communication.py`, `tests/test_stateful_service_test_vectors.py`, `tests/test_stateful_service_interop.py`.
- `governance/local-tree-disposition.json`: append-only disposition entries for every new committed path (no existing entry modified or removed).

Naming note: the brief illustrates `metamodel/service-discovery-model.{mjs,py}`; this track follows the repository convention for importable Python modules (underscore filenames, e.g. existing `metamodel/communication_review.py`), with hyphenated review-01 asset directories. `conformance/check_service_d05.{mjs,py}` matches the brief exactly.

## 2. Audit table (plan §6.5)

| Target | State at base 8b700b6 | Implemented by D05 | Remaining |
|---|---|---|---|
| Service lifecycle | `conformance/governed_service.py` + `idl`/spec draft (pinned, unchanged); branching-service review pair | Governed channel lifecycle (terminal close, LIFECYCLE_VIOLATION) in governed-communication pair; participant CREATED -> RUNNING -> STOPPED terminal lifecycle exercised in interop | Lifecycle semantics tied to registered draft contracts; owner-gated admission |
| Discovery | Static exact-revision discovery inside communication-review-01 | Dedicated service-discovery pair: registration refusals, distinct discovery refusal causes, dependency-composed resolution; track vectors | Dynamic discovery, discovery protocol, reachability: out of review scope; external mapping review outstanding |
| Request/response | Single local request RPC experiment in communication-review-01 | Governed sessions (identity, inclusive deadline, settlement kinds, terminal rules) + participant invoke with duplicate/deadline/availability refusals, cross-language | Wire bindings, transport, negotiated admission remain pinned/existing assets |
| Publication/subscription | Bounded FIFO subscription experiment in communication-review-01 | Bounded broker pair (duplicate publication refusal, late subscribers, capacity refusal, terminal close) + participant pub/sub exchange in both relay and direct modes | Cross-topic ordering guarantees, flow control, durable delivery: not claimed |
| Dependencies | `idl/dependency`, dependency negotiation conformance (pinned) | Availability/dependency composition pair (missing/unavailable/transitive/cyclic causes, governed invoke) | Resource admission and failure policy remain out of scope |
| Common outcomes | outcome-review pair, common_outcomes models (pinned) | Outcome vocabulary reused consistently across models, gates and participants; refusal codes distinct and asserted | Outcome catalog admission is owner-gated |
| Availability | Governed-service READY/dependency gating (pinned) | Effective availability composition with cycle detection; participant UNAVAILABLE/DEPENDENCY_UNAVAILABLE outcomes | Measured availability, physical qualification: NOT RUN |
| Governed communication contracts | `specifications/draft-governed-service-profile.md`, compatibility review (pinned) | Governed-communication pair (contract compatibility, mode governance, channel lifecycle) + two-language interop over local fixtures | Contract registration in `registry/draft-interfaces.json` is an integration item (pinned file, not edited) |
| Multiple separately implemented participants | demo_interop (Python driver + Node consumer helper) | Two full participants in Python and Node ESM, each with host and relay roles; both gates drive cross-language phases | CI registry wiring for the d05 demo is an integration item; `demo_interop.py` not modified |

## 3. Gate totals (verbatim)

Baseline (pristine `origin/main` worktree state, before any track commit):

```
Ran 252 tests in 202.496s
FAILED (errors=1)
```

The single baseline error is `tests/test_counter_sdk_review.py::CounterSDKReviewTests::test_installed_native_consumers`, `FileNotFoundError: [WinError 2]` when launching `cc` (and the same for `c++` consumers): this host's MinGW bin provides `gcc`/`c++`/`g++` but no `cc` executable on PATH. Standalone re-run (per the load-flake attribution rule) reproduced the identical standalone failure:

```
Ran 2 tests in 14.469s
FAILED (errors=1)
```

This is a pre-existing environment failure at the base commit, outside track D05 ownership, and is not a regression from this track. All other 250 baseline tests passed.

Dependency install attempt (`python -m pip install --require-hashes --only-binary=:all: --no-deps -r tests/requirements.txt`): FAILED with "THESE PACKAGES DO NOT MATCH THE HASHES FROM THE REQUIREMENTS FILE" on host Python 3.14.10. However attrs, jsonschema, referencing, rpds-py and typing-extensions are all importable on this host, so dependency-dependent checks were executed; none were skipped for missing dependencies.

Area gates (this track):

```
$ node conformance/check_stateful_service.mjs            -> status PASS; interop cases 12, frames 82, phases [direct-python-host, relay-node-host-to-python-peer]
$ python -m conformance.check_service_d05           -> status PASS; interop cases 12, frames 82, phases [direct-node-host, relay-python-host-to-node-peer]
$ node conformance/check_stateful_service.mjs --vectors  -> PASS; review counts:
    service-discovery {registrations: 5, discoveryCases: 5, resolutionCases: 7}
    publication-subscription {brokers: 3, steps: 24, invalidInitializations: 3}
    availability-dependency {graphs: 2, steps: 22}
    governed-communication {channels: 3, steps: 23, compatibilityCases: 3}
    track counts: d05-discovery-refusals-v1 {5,5,7}; d05-dependency-unavailability-v1 {graphs: 4, steps: 36}; d05-service-lifecycle-v1 {channels: 3, steps: 23, compatibilityCases: 3}
$ node metamodel/check_service_discovery_review.mjs      -> {"registrations":5,"discoveryCases":5,"resolutionCases":7}
$ node metamodel/check_publication_subscription_review.mjs -> {"brokers":3,"steps":24,"invalidInitializations":3}
$ node metamodel/check_availability_dependency_review.mjs  -> {"graphs":2,"steps":22}
$ node metamodel/check_governed_communication_review.mjs   -> {"channels":3,"steps":23,"compatibilityCases":3}
$ python -m conformance.interop_campaign                -> Review interoperability checks passed: 22 (current path; renamed from demo_interop, see addendum)
```

COMMON Node gates:

```
$ node conformance/check-observations.mjs -> JavaScript review vectors passed: 38
$ node conformance/check-binary32.mjs     -> Binary32 JavaScript vectors passed: 17
```

D05 test files (both language implementations agree on every vector):

```
$ python -m unittest tests.test_d05_service_discovery tests.test_d05_publication_subscription tests.test_d05_availability_dependency tests.test_d05_governed_communication tests.test_d05_test_vectors
Ran 16 tests in 3.173s
OK
$ python -m unittest tests.test_d05_interop
Ran 6 tests in 34.083s
OK
```

Post-change full unittest discovery (integrator re-run on head `6fe4527`,
background, full log captured):

```
Ran 274 tests in 191.314s
FAILED (errors=1)
```

274 = 252 baseline tests + 22 D05 tests; all 22 D05 tests pass. The single
error is the same pre-existing environment gap recorded in the baseline
section: `test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers`
(`FileNotFoundError` — no `cc`/`c++` on this host's PATH). No new failures;
no D05 regression.

Governance gates (integrator re-run): `python -m governance.release_readiness
--require-production` → exit 2; `python -m governance.draft_admission
--require-production` → exit 2.

## 4. Honest NOT RUN gaps

- Hash-pinned dependency install on Python 3.14.10: NOT RUN successfully (pip hash mismatch); installed dependency versions were used and all dependency-dependent checks executed.
- `tests/test_counter_sdk_review.py::test_installed_native_consumers`: fails at baseline and after this track due to missing `cc`/`c++` executables on this host's PATH (environment gap, pre-existing; standalone re-run reproduced). Not fixed by this track (outside ownership).
- Renode/QEMU/emulators: NOT installed per brief; NOT RUN (not required by D05 scope).
- External specification mapping (Eclipse uProtocol, DDS, AUTOSAR/SOME/IP) for the new d05 pairs: NOT RUN; the existing communication-review-01 screening stands, no new version-pinned external mapping or rights assessment was performed for D05.
- Browser, hardware, physical clock accuracy, physical qualification, independent qualification, product execution: NOT RUN / out of scope; report fields `product_execution` and `independent_qualification` remain `NOT RUN` in every d05 gate output.
- Network services: deliberately not used; all interop fixtures are local stdio subprocess pipes. No distributed, multi-host or failure-injection interoperability evidence is claimed.
- CI (GitHub Actions) execution of the d05 gates: PENDING (runs on the PR; not observed by this track beyond local execution).

## 5. Integration items

1. `governance/local-tree-disposition.json`: 40 append-only entries appended after the `governance/interface-census-scope-review-2026-12-16.md` entry (entries 377-416 of the array). Merge-time conflicts resolve by union of entries (integrator handles). No existing entry was modified or removed.
2. No blob-pinned or CONTROLLED/GENERATED file was edited. The new draft contract identities used in test-vector headers (`draft.oaif.d05-service-discovery/1`, `draft.oaif.d05-availability-dependency/1`, `draft.oaif.d05-governed-communication/1`, `draft.oaif.d05-interop-scenario/1`) and the interop protocol `oaif.d05-interop/1` are review proposals only; registering them in `registry/draft-interfaces.json` and the evidence index is an owner-gated integration step (pinned files, deliberately not edited).
3. Registry wiring for the d05 interop demo into `conformance/demo_interop.py` (now `conformance/interop_campaign.py`; see addendum) or a CI workflow is an integration item; the file was not modified at track time and still passes unchanged (22 checks).
4. Requirements linkage: the new pairs cite candidate requirements C004, C005, C019, C020, C023, C024, C075, C084, C085, C086, C087, C088 as candidate links only (gap G11 remains OPEN_REVIEW_REQUIRED); any promotion to reviewed evidence is owner-gated.
5. The pre-existing `cc`/`c++` PATH gap breaks `test_installed_native_consumers` for every track on this host; an environment fix (cc shim or PATH addition) is outside all track ownerships.
## Addendum (2026-12-17): community-surfaces rename

`conformance/demo_interop.py` was renamed to `conformance/interop_campaign.py` by the community-surfaces wave (issues #138/#139/#140; 100% rename similarity — file content unchanged, 22 checks still pass). The command and path references above now show the current name; at track time the file was `conformance/demo_interop.py`. The current path is `conformance/interop_campaign.py` (import sites updated: `tests/test_stateful_service_interop.py`, `tests/test_interop_campaign.py`). `docs/track-reports/stateful-service-ownership.json` read-only-input paths and its interop note were updated in the same wave to carry the unchanged-guarantee forward to the renamed file. The registry-wiring integration item (point 3) is unchanged by the rename.
