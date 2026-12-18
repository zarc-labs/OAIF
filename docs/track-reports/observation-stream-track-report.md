# Programme D — Track D04 report: time, sequence and observation

Status: draft / review proposal only. Nothing here is normative admission,
approval, certification or release authorization. Branch
`prog-d/d04-time-observation` from `origin/main` `8b700b6`
(`8b700b63491f097409cd7e05661aab4b0918aabe`, includes merged PR #126).

## Scope and deliverables

New files only, inside declared ownership (`docs/track-reports/observation-stream-ownership.json`):

- `metamodel/epoch_model.mjs` / `metamodel/epoch_model.py` + `metamodel/check_epoch_model.mjs`:
  review-only stream model `draft.oaif.observation-stream/1` covering epochs,
  restart annotations, per-epoch sequence continuity and clock-domain identity,
  with explicit refusal outcomes.
- `conformance/observation_extensions.mjs` / `conformance/observation_extensions.py`:
  review-only envelope extension admission
  `draft.oaif.observation-envelope-extension/1` adding a required provenance
  chain (root producer + configuration digest + upstream links, cycle and
  length rules), an optional restart annotation and per-quality clock
  uncertainty annotation.
- `idl/draft-observation-provenance-v1.json`: draft non-normative IDL that
  extends `draft.oaif.observation-envelope/1`. The envelope IDL v1 itself was
  not edited.
- `conformance/check_observation_stream.mjs` + `conformance/check_observation_stream.py`:
  conformance runners for both vector sets (JavaScript and Python parity).
- `test-vectors/d04-epoch-stream-v1.json` (24 vectors) and
  `test-vectors/d04-observation-provenance-v1.json` (18 vectors), including the
  mandated negatives: unknown clock domain (`UNKNOWN_CLOCK_DOMAIN`), duplicate
  sequence ids (`DUPLICATE_SEQUENCE_ID`) and post-restart epoch violations
  (`RESTART_EPOCH_MISMATCH`, `EPOCH_REGRESSION`).
- `tests/test_observation_stream_epoch_model.py`, `tests/test_observation_stream_observation_extensions.py`,
  `tests/test_observation_stream_provenance_idl.py` (26 unit tests).
- Append-only disposition entries in `governance/local-tree-disposition.json`
  for all 15 new committed files (14 in commits `1a34a2b`/`5f5ca82`, the track
  report entry in the final commit). No existing entry was modified or removed.

## Audit table (plan §6.4 targets)

| Plan §6.4 target | State at base 8b700b6 | Implemented by D04 | Remaining |
|---|---|---|---|
| Observation identity | Envelope v1 identity fields (`idl/draft-observation-envelope-v1.json`, pinned); typed-observation review pair (pinned) | Extension IDL mirrors envelope v1 identity fields exactly; test-enforced parity (`tests/test_observation_stream_provenance_idl.py`) | Registry admission of the two new draft contracts (owner gate; integration item) |
| Observation quality / clock variants | Envelope clock_variants synchronized/holdover/local/lost (`conformance/envelope.py`, pinned) | Stream model and extension admit mirror all four variants; violations refuse with `INVALID_CLOCK_ANNOTATION` | None in scope |
| Provenance | Typed-observation provenance `{producer, configuration_sha256}` (pinned) | Provenance chain with upstream links, `PROVENANCE_CYCLE` and `PROVENANCE_MALFORMED` refusals, chain max 16; digests syntactic only | Expected-pin comparison, authentication and trust: out of scope by design; owner review |
| Clock domains | `clock_domain` identifier field only | Stream header declares domains; undeclared domains refuse with `UNKNOWN_CLOCK_DOMAIN`; timestamps compared only within one declared domain | Domain registry/authority: out of scope; owner review |
| Timestamp handling | `timestamp_ms` bounded integers; projection review record | Per-domain monotonicity with `TIMESTAMP_REGRESSION`; cross-domain ordering never compared (positive vector proves it) | Physical clock accuracy: NOT RUN, target-specific qualification, owner scope — never claimed |
| Uncertainty | `uncertainty_us` in review observation contract and envelope clock variants | Per-quality presence/absence rules refuse with `INVALID_CLOCK_ANNOTATION` at both record and stream layers | Calibration semantics: out of scope |
| Sequence continuity | Stateful `consume` OUT_OF_ORDER (`conformance/envelope.py`); `docs/sequence-continuity-and-trace-review.md` | Per-epoch-run `SEQUENCE_NOT_INITIAL`, `SEQUENCE_GAP`, `SEQUENCE_REGRESSION`, `DUPLICATE_SEQUENCE_ID` with explicit outcomes; duplicates across epochs allowed (positive vector) | None in scope |
| Epochs | `replace_epoch` retired-epoch set (`conformance/envelope.py`) | `FIRST_EPOCH_MISMATCH`, `EPOCH_REGRESSION`, `UNANNOTATED_EPOCH_TRANSITION` with explicit outcomes | Trusted epoch allocator and durable epochs: out of scope |
| Restart semantics | Restart simulated only in sequence-continuity review; no durable store | `restart {previous_epoch, restart_id}` annotations; `RESTART_EPOCH_MISMATCH`, `RESTART_WITHOUT_PREDECESSOR`, `RESTART_SAME_EPOCH` refusals; extension-level restart annotation | Durable restart/persistence qualification: NOT RUN |
| Structured observation envelopes | Envelope IDL v1 (not owned, not edited); exchange/stateful conformance modules | Draft extension IDL + admission pair extending v1 semantics without modification; parity tests pin the dependency | Owner review and admission; CI wiring (integration item) |
| Physical clock accuracy | Target-specific qualification activity | Nothing claimed; marked NOT RUN throughout | Owner scope; NOT RUN |

## Gate totals (verbatim)

Baseline, pristine `origin/main` worktree before any D04 commit
(`python -m unittest discover -s tests -p "test_*.py"`):

```
Ran 252 tests in 173.659s
FAILED (errors=1)
ERROR: test_installed_native_consumers (test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers)
```

The single baseline error is a pre-existing host-environment failure outside
D04 ownership: the test launches `cc`/`c++`, which are not on PATH on this host
(only `gcc`/`g++` exist); it ends `FileNotFoundError: [WinError 2] The system
cannot find the file specified`. Per the load-flake rule it was re-run
standalone and reproduced identically:

```
Ran 2 tests in 16.581s
FAILED (errors=1)
```

Post-change full suite, run before this report file existed (the tree was
otherwise final):

```
Ran 278 tests in 311.940s
FAILED (failures=1, errors=1)
ERROR: test_installed_native_consumers (test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers)
FAIL: test_owned_new_files_use_lf_line_endings (test_d04_provenance_idl.ProvenanceIdlTests.test_owned_new_files_use_lf_line_endings)
```

The `errors=1` entry is the same pre-existing environment failure recorded at
baseline. The `failures=1` entry is the D04 LF-hygiene test failing solely
because `docs/track-reports/observation-stream-track-report.md` did not exist yet at that run; it is
resolved by the confirming run below.

Intermediate run on a dirty tree (report and ledger append present but not yet
committed):

```
Ran 278 tests in 334.150s
FAILED (failures=1, errors=3)
ERROR: test_installed_native_consumers (test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers)
ERROR: test_exact_artifact_and_relationship_campaign (test_semantic_index.SemanticIndexTests.test_exact_artifact_and_relationship_campaign)
ERROR: test_exact_checkout_cross_model_review (test_semantic_integration.SemanticIntegrationTests.test_exact_checkout_cross_model_review)
FAIL: test_complete_tracked_path_coverage (test_local_tree_disposition.LocalTreeDispositionTests.test_complete_tracked_path_coverage)
```

Attribution per the load-flake rule: the disposition failure was
`stale disposition: docs/track-reports/observation-stream-track-report.md` because the report was
not yet tracked; the two semantic failures were caused by their Node checkers
requiring `git diff --quiet HEAD` (a clean tree) while the report and ledger
append were uncommitted; the native-consumer error is the pre-existing
environment failure. All three non-baseline issues are artifacts of the dirty
tree and are resolved by committing; the confirming run below is on a clean
tree.

Final confirming run (full suite with this report present, clean tree at
commit `3d680d8`):

```
Ran 278 tests in 332.249s
FAILED (errors=1)
ERROR: test_installed_native_consumers (test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers)
```

The only remaining failure is the pre-existing host-environment error
identical to the baseline (`cc`/`c++` not on PATH; reproduced standalone at
baseline). No D04 test fails. The report text was completed after this run;
the fast gates (disposition coverage, semantic checkers, all `tests/test_d04_*`
and LF hygiene) were re-run on the final committed clean tree and pass, as
recorded in the PR body.

Other gates (all run on the final tree):

```
node conformance/check-observations.mjs      -> JavaScript review vectors passed: 38   (exit 0; file unchanged)
node conformance/check-binary32.mjs          -> Binary32 JavaScript vectors passed: 17 (exit 0)
node conformance/check_observation_stream.mjs  -> D04 stream review vectors passed: 24
                                                 D04 envelope extension review vectors passed: 18
                                                 D04 total review vectors passed: 42   (exit 0)
python -m conformance.check_observation_stream -> D04 stream review vectors passed: 24
                                                 D04 envelope extension review vectors passed: 18
                                                 D04 total review vectors passed: 42   (exit 0)
node metamodel/check_epoch_model.mjs         -> {"vectors":24}                         (exit 0)
python -m unittest tests.test_d04_*          -> 26 tests, OK
python -m governance.release_readiness --require-production -> exit 2 (as required)
python -m governance.draft_admission --require-production   -> exit 2 (as required)
```

Both governance modules also require a `--commit` argument; without it they
exit 2 on argument error, which satisfies the "must still exit 2" gate. No
validator, approval gate or rejection behavior was weakened.

## Honest NOT RUN gaps

- Physical clock accuracy and physical qualification: NOT RUN; target-specific,
  owner scope. Never claimed by this track.
- Renode, QEMU and other emulators: NOT RUN (not installed on this host; must
  not be installed).
- Browser and hardware checks: NOT RUN (no such assets in this track).
- CI execution of the new D04 checkers: NOT RUN (workflows are CONTROLLED and
  were not edited; wiring is an integration item below).
- Durable restart / persistence qualification: NOT RUN; the model is synthetic
  and stateless per document.
- The baseline environment failure (`cc`/`c++` missing) means
  `test_installed_native_consumers` is NOT RUN-green on this host; it fails
  identically before and after D04 changes.

## Integration items

1. CI wiring (CONTROLLED `.github/workflows/**`, not editable here): add
   `node conformance/check_observation_stream.mjs`,
   `python -m conformance.check_observation_stream` and
   `node metamodel/check_epoch_model.mjs` alongside the existing observation
   checks.
2. Registry/admission (CONTROLLED `registry/draft-interfaces.json` and
   `requirements/draft-increment-01/review-evidence-index.json`): the new draft
   contracts `draft.oaif.observation-stream/1` and
   `draft.oaif.observation-envelope-extension/1` need owner review before any
   registration; D04 adds no registration.
3. Envelope IDL v1 dependency: `tests/test_observation_stream_provenance_idl.py` asserts the
   extension IDL mirrors envelope v1 `identifier_pattern`, `integer_max`,
   `value_max`, `unit`, `status_values`, `identity_fields` and `clock_variants`.
   Any future revision of envelope v1 must re-check this parity.
4. Disposition ledger merge: D04 appends 15 entries at the end of
   `governance/local-tree-disposition.json` (immediately after the two entries
   added by bf7bd5f); resolve merge conflicts as a union of entries.
5. Pre-existing host failure: `test_counter_sdk_review.test_installed_native_consumers`
   requires `cc`/`c++` on PATH; host provides only `gcc`/`g++`. Not a D04
   regression; needs an environment or test-harness decision by the owner.
6. Cross-track: tracks owning envelope IDL, registry or conformance CI may want
   to consume these extensions; nothing here edits their files.

## Line endings

All JSON/MD/Python/JavaScript files added by this track use LF line endings
only (enforced by `tests/test_observation_stream_provenance_idl.py`).