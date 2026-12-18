# Programme D — Track D06 report: profile and capability negotiation

- Branch: `prog-d/d06-profile-negotiation` (base `origin/main` `8b700b6`)
- Status: REVIEW_ONLY draft. No normative admission, approval, certification
  or release authorization is claimed anywhere in this track.
- Ownership: `docs/track-reports/negotiated-admission-ownership.json` (committed first, `2d0b8c5`).
  New files only, plus the mandated append-only disposition-ledger entries.

## 1. Audit table (plan §6.6 targets → current state → implemented → remaining)

| §6.6 target | State at base 8b700b6 | Implemented by D06 | Remaining (integration/owner) |
|---|---|---|---|
| Profile declarations | Only `metamodel/compatibility_review.*` registry-style descriptors and `specifications/draft-negotiated-admission-profile.md` prose; no declarative profile schema | `metamodel/profile_declaration_model.{mjs,py}` catalog schema (`oaif.profile-declaration-catalog/1`): profile id/revision, capability id/version/requires/representations/resources, profile depends/excludes, strict validation | Register the model in `registry/draft-interfaces.json` and `requirements/draft-increment-01/profile-families.json` (forbidden files — owner integration) |
| Capability selection | `compose()` in `compatibility_review.*` selects features against a registry | `select_capabilities()`: validated selection, transitive intra-profile requirement expansion, structured refusals (`INVALID_SELECTION`, `UNKNOWN_PROFILE_REVISION`, `UNKNOWN_CAPABILITY`) | Owner review of the selection semantics |
| Feature negotiation | Endpoint revision/digest/feature negotiation in `conformance/negotiated.py` and `compatibility_review.mjs negotiate()` | `negotiate()`: provider/consumer endpoints over the same catalog; capability, version, representation, resource and combination dimensions; deterministic failure order | Cross-track alignment with the negotiated-admission model (owner) |
| Compatibility dimensions | Single-shot status codes only | Five-dimension matrix (`capability`, `version`, `representation`, `resource`, `combination`) returned with every negotiation outcome, each dimension COMPATIBLE/INCOMPATIBLE | None within ownership |
| Representation compatibility | Shared-representation intersection inside `negotiate()` of `compatibility_review.mjs` | Per-selected-capability representation intersection against the consumer's acceptable representation set; `NO_SHARED_REPRESENTATION` refusal; vectors cover shared, partial and disjoint cases | None within ownership |
| Dependency composition | `compose()` exact-revision dependency composition (pinned file, not editable) | `compose()` transitive `depends` closure over profile refs with exclusion conflict detection (`INCOMPATIBLE_COMBINATION`); negotiation closure includes both sides' depends closures; vectors cover transitive, multi-root, exclusion and unknown-profile cases | None within ownership |
| Resource requirements | None | Capability resource annotations (`kind`/`amount`) aggregated per negotiation and checked against the consumer budget; `RESOURCE_BUDGET_MISSING` and `RESOURCE_UNSATISFIED` refusals with required/available details; six dedicated vectors incl. exact boundary and zero-budget cases | None within ownership |
| Explicit unsupported-feature behavior | Negotiation refusals existed but were model-specific | Every refusal is a structured outcome: status from a 12-value vocabulary plus non-empty details (plus matrix where evaluable). Tests assert no silent default: unsupported features, unknown profiles/revisions, invalid endpoints and invalid catalogs all return structured refusals, never `None`/`OK`/bool defaults | None within ownership |
| Vendor neutrality | Negotiation logic referenced OAIF observation-envelope validator in tests | Model carries no implementation-specific assumptions; tested purely with two abstract profile declarations (`alpha.telemetry`, `beta.controller`); a test scans all D06 files for forbidden implementation/registry tokens | None within ownership |

## 2. Deliverables (all new files inside ownership)

- `metamodel/profile_declaration_model.mjs` / `.py` — review-only model pair (validate catalog, `select_capabilities`, `compose`, `negotiate`).
- `conformance/check_profile_negotiation.mjs` / `.py` — conformance checkers emitting an identical canonical JSON summary.
- `test-vectors/d06-abstract-catalog-v1.json` — abstract vendor-neutral catalog (4 profiles).
- `test-vectors/d06-negotiation-vectors-v1.json` — 14 negotiation + 5 selection + 4 composition vectors.
- `test-vectors/d06-resource-requirement-vectors-v1.json` — 6 resource-requirement vectors.
- `tests/test_negotiated_admission_profile_negotiation.py` — 14 tests (vectors, structured refusals, immutability, vendor neutrality, review-only status, cross-language consistency).
- `docs/track-reports/negotiated-admission-ownership.json`, this report.
- Disposition ledger: 10 append-only entries (range `entries[376]..entries[385]`); no existing entry modified or removed.

## 3. Gate totals (verbatim)

### 3.1 Baseline (pristine `origin/main` 8b700b6 + untracked D06 work-in-progress, before any D06 commit)

```
Ran 252 tests in 257.521s
FAILED (errors=1)
```

The single error is pre-existing and outside D06 ownership:
`test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers`
fails with `FileNotFoundError: [WinError 2]` because the test invokes a `cc`
compiler that is not on this host's PATH (host has `gcc`/`c++` 16.2.0 MinGW
only). Standalone re-run (load-flake rule): `Ran 2 tests in 40.084s`,
`FAILED (errors=1)` — reproduces, so it is an environment gap, not a load
flake and not a D06 regression. `tests/test_counter_sdk_review.py` is
blob-pinned in the review-evidence index, so it cannot be edited from this
track; recorded as an integration/environment item below.

### 3.2 Post-change full unittest suite

Integrator re-run on head `277bc28` (background, full log captured):

```
Ran 266 tests in 299.885s
FAILED (errors=1)
```

266 = 252 baseline tests + 14 D06 tests; all 14 D06 tests pass. The single
error is the same pre-existing environment gap recorded in §3.1:
`test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers`
raises `FileNotFoundError: [WinError 2]` because it invokes a `cc` compiler
absent from this host's PATH (gcc/c++ 16.2.0 MinGW present; the pinned test
cannot be edited from this track). No new failures; no D06 regression.
Run performed under heavy concurrent host load (17 parallel Programme D/E
tracks); attribution follows the load-flake rule (standalone baseline
re-run in §3.1 confirms the error is environmental).

### 3.3 Node conformance gates

```
$ node conformance/check-observations.mjs
JavaScript review vectors passed: 38

$ node conformance/check-binary32.mjs
Binary32 JavaScript vectors passed: 17
```

### 3.4 D06 area gates

```
$ node conformance/check_profile_negotiation.mjs        (exit 0)
$ python conformance/check_profile_negotiation.py       (exit 0)
{"composition_vectors":4,"format":"oaif.d06-negotiation-check/1","invalid_catalogs":39,"invalid_endpoints":7,"negotiation_vectors":14,"normative_admission":false,"refusal_outcomes":17,"resource_vectors":6,"selection_vectors":5,"status":"PASS"}
```

Both checkers emit byte-identical summaries; every positive and negative
vector (14 negotiation, 5 selection, 4 composition, 6 resource) passes, plus
39 invalid-catalog refusals and 7 invalid-endpoint refusals.

### 3.5 Governance gates (must keep refusing production)

```
$ python -m governance.release_readiness --require-production --commit 277bc285dbf0d1712b107ad2a0e2289e51dd8354
RR_EXIT=2

$ python -m governance.draft_admission --require-production --commit 277bc285dbf0d1712b107ad2a0e2289e51dd8354
DA_EXIT=2
```

Both still exit 2 (production requirement not met). No validator, approval
gate or rejection behavior was weakened; no controlled/generated file was
edited except the mandated append-only disposition entries.

## 4. Honest NOT RUN gaps

- Renode/QEMU/emulators: NOT RUN (not installed; never installed per brief).
- Hardware, browser and physical-clock checks: NOT RUN.
- Formal release, physical qualification, owner acceptance: deferred/owner-gated; NOT RUN.
- Pinned-dependency install (`python -m pip install --require-hashes ... -r tests/requirements.txt`): NOT RUN as an install step — all five pinned dependencies (attrs, jsonschema 4.26.0, referencing, rpds-py, typing-extensions) were already importable on host Python 3.14.10, so the suite ran against them directly; CI CPython 3.12 hash-pinned install remains unverified here.
- Baseline failure above (`cc` compiler missing) is an environment gap, not a D06 result.

## 5. Integration items (forbidden/pinned files — owner action required)

1. `registry/draft-interfaces.json` (forbidden): register the D06 profile-declaration/negotiation model as a draft interface if the owner admits it.
2. `requirements/draft-increment-01/profile-families.json` (forbidden): add the D06 profile family entry.
3. `requirements/draft-increment-01/review-evidence-index.json` (blob-pinned): add `metamodel/profile_declaration_model.{mjs,py}`, the checkers, vectors and tests if the owner admits them as consolidated evidence.
4. `tests/test_counter_sdk_review.py` (blob-pinned): invokes `cc`/`c++`; on hosts without a `cc` shim the installed-native-consumers test errors. Owner may consider a compiler-discovery fix in that pinned file (outside D06 ownership).
5. Cross-track: align D06 negotiation outcomes with the existing negotiated-admission model (`conformance/negotiated.py`, pinned) at integration time.
6. Disposition-ledger merge: this PR appends `entries[376]..entries[385]` (10 entries); resolve merge conflicts by union of entries.