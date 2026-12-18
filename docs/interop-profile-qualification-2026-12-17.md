# Portable simulation, observation and engineering interoperability profile qualification

Status: REVIEW_INPUT_ONLY. 2026-12-17. Issue #59.
No normative admission, rights clearance, external certification or release
authorization follows from this document. Every profile listed here remains
DRAFT in `registry/draft-interfaces.json` (or is an unregistered review model)
and every downstream product authority is unchanged.

## Purpose

Qualify which OAIF review artifacts are testable, portable interoperability
candidates for virtual ECU providers, observations, digital twins, diagnostics
and engineering exchange, using only artifacts inside the OAIF repository. No
product checkout, vendor source or restricted material is required to execute
any check named below.

## Qualification method

A profile is qualified as a portable interop candidate only when all of the
following hold at the exact recorded revision:

1. A review-only specification exists under `specifications/` (or a review
   model under `idl/` and `metamodel/`).
2. Machine-readable review vectors exist under `test-vectors/` with status
   `REVIEW_ONLY` and explicit per-language expected outcomes.
3. At least one executable check runs standalone from a clean OAIF checkout
   (Python unittest, Node ESM or C11/C++11) without product source.
4. Rights clearance is honestly `NOT_RECORDED`; nothing is claimed as cleared.
5. Product internals, vendor copies and product-only material are excluded.

## Qualified review candidates (non-normative)

### Observation interoperability

- `draft.oaif.observation/1` — read-only observation profile:
  `specifications/draft-observation-profile.md`,
  `test-vectors/draft-observation-v1.json`,
  checks `conformance/check-observations.mjs`,
  `tests/test_observation_profile.py`.
- `draft.oaif.observation-envelope/1` — typed envelope:
  `specifications/draft-observation-envelope-profile.md`,
  `test-vectors/draft-observation-envelope-v1.json`,
  checks `tests/test_observation_envelope_profile.py`.
- `draft.oaif.observation-stream/1` — epochs, restarts, sequence continuity,
  clock domains: `specifications/draft-observation-stream.md`,
  `test-vectors/d04-epoch-stream-v1.json`,
  `tests/test_observation_stream_epoch_model.py`, model `metamodel/epoch_model.py`.
- `draft.oaif.observation-envelope-extension/1` — provenance chains, restarts,
  clock uncertainty: `specifications/draft-observation-envelope-extension.md`,
  `test-vectors/d04-observation-provenance-v1.json`,
  `tests/test_observation_stream_observation_extensions.py`.
- `draft.oaif.envelope-json/1` — canonical JSON representation:
  `specifications/draft-envelope-json-profile.md`,
  `test-vectors/draft-envelope-json-v1.json`,
  checks `conformance/check-envelope-json.mjs`.

### Simulation interoperability (virtual ECU / digital twin semantics)

- `draft.oaif.governed-service/1` and `draft.oaif.service-lifecycle/1` —
  governed service configuration, lifecycle transitions and outcome history:
  `specifications/draft-governed-service-profile.md`,
  `test-vectors/draft-governed-service-v1.json`,
  `tests/test_governed_service_profile.py`,
  `conformance/check_stateful_service.mjs`.
- D05 availability/dependency composition:
  `metamodel/availability_dependency_model.py`,
  `test-vectors/d05-dependency-unavailability-v1.json`,
  `tests/test_stateful_service_availability_dependency.py`.
- D05 service discovery and refusals:
  `metamodel/service_discovery_model.py`,
  `test-vectors/d05-discovery-refusals-v1.json`,
  `tests/test_stateful_service_service_discovery.py`.
- D05 cross-language interop scenario and governed communication:
  `conformance/stateful-service-interop/participant_node.mjs`,
  `conformance/stateful-service-interop/participant_python.py`,
  `test-vectors/d05-interop-scenario-v1.json`,
  `test-vectors/d05-service-lifecycle-v1.json`,
  `tests/test_stateful_service_interop.py`, `tests/test_stateful_service_governed_communication.py`.
- `draft.oaif.negotiated-admission/1` — admission negotiation:
  `specifications/draft-negotiated-admission-profile.md`,
  `test-vectors/draft-negotiated-admission-v1.json`,
  `tests/test_negotiated_admission_profile.py`.

### Engineering exchange and diagnostics

- `draft.oaif.resource-measurement/1` and `draft.oaif.diagnostic-correlation/1`:
  `specifications/draft-measurement-diagnostic-profiles.md`,
  `test-vectors/draft-resource-measurement-v1.json`,
  `test-vectors/draft-diagnostic-correlation-v1.json`,
  `tests/test_measurement_diagnostic_profiles.py`.
- Numeric and physical-quantity semantics:
  `specifications/draft-numeric-semantics.md`,
  `test-vectors/d03-fixed-point-v1.json` (and the five further D03 family
  fixtures), `conformance/numeric_semantics_vectors.py`,
  `tests/test_numeric_semantics_vectors.py`;
  `idl/draft-physical-quantity-model-v1.json`,
  `tests/test_physical_quantity_model.py`.
- Engineering exchange delivery record: the synthetic candidate
  `candidates/0.1.0-candidate.1/delivery.json` is preserved unchanged as the
  only published review artifact; it is consumed by both products under their
  existing pins (see `docs/draft-consumer-adoption.md`).

## Exclusions

- Product internals, vendor copies and product-only material are excluded from
  every profile above; no ZARC or ZARC-Studio source is required, copied or
  referenced as normative input.
- The existing synthetic candidate is preserved exactly; nothing replaces it.
- Runtime transport, hardware timing, physical clock accuracy and durability
  are out of scope for all listed profiles.

## External standards mapping status

Mapping directions to established standards were screened in
`research/increment-024/findings.md` (14 alternatives) and
`research/increment-025/findings.md` (FMI 3.0.2, OMG DDS 1.4, ASAM XIL 3.0.0,
OMG ReqIF 1.2). These are proposed reuse/mapping directions with unresolved
rights, equivalence and necessity state — **not qualified mappings**. No
external standard is incorporated, and no mapping is approved here.

## Rights and provenance

All listed artifacts carry `rights_clearance: NOT_RECORDED` in the registry or
review fixtures. Artifact-specific rights and licensing clearance, public
namespace clearance and independent semantic review remain open gates recorded
in `governance/draft_admission.py` open_gates. This document does not clear
any rights.

## Verdict

The profiles above are QUALIFIED_AS_REVIEW_INPUT for portable simulation,
observation and engineering interoperability review: their scope is documented,
their schema and semantic tests execute standalone from OAIF alone, and their
rights state is honestly recorded. Normative profile qualification, approved
mappings and consumer cutover remain owner-gated and are NOT RUN.

## Machine-readable artifact references

The block below is validated by `tests/test_interop_profile_qualification.py`;
every referenced path must exist in the repository at the recorded revision.

```oaif-qualification-artifacts
{
  "specifications": [
    "specifications/draft-observation-profile.md",
    "specifications/draft-observation-envelope-profile.md",
    "specifications/draft-observation-stream.md",
    "specifications/draft-observation-envelope-extension.md",
    "specifications/draft-envelope-json-profile.md",
    "specifications/draft-governed-service-profile.md",
    "specifications/draft-negotiated-admission-profile.md",
    "specifications/draft-measurement-diagnostic-profiles.md",
    "specifications/draft-numeric-semantics.md",
    "specifications/draft-numeric-profile.md"
  ],
  "test_vectors": [
    "test-vectors/draft-observation-v1.json",
    "test-vectors/draft-observation-envelope-v1.json",
    "test-vectors/d04-epoch-stream-v1.json",
    "test-vectors/d04-observation-provenance-v1.json",
    "test-vectors/draft-envelope-json-v1.json",
    "test-vectors/draft-governed-service-v1.json",
    "test-vectors/draft-negotiated-admission-v1.json",
    "test-vectors/draft-resource-measurement-v1.json",
    "test-vectors/draft-diagnostic-correlation-v1.json",
    "test-vectors/d03-fixed-point-v1.json",
    "test-vectors/d05-dependency-unavailability-v1.json",
    "test-vectors/d05-discovery-refusals-v1.json",
    "test-vectors/d05-interop-scenario-v1.json",
    "test-vectors/d05-service-lifecycle-v1.json"
  ],
  "models_and_checks": [
    "metamodel/epoch_model.py",
    "metamodel/availability_dependency_model.py",
    "metamodel/service_discovery_model.py",
    "conformance/numeric_semantics_vectors.py",
    "conformance/check-observations.mjs",
    "conformance/check-envelope-json.mjs",
    "conformance/check_stateful_service.mjs",
    "conformance/stateful-service-interop/participant_node.mjs",
    "conformance/stateful-service-interop/participant_python.py",
    "idl/draft-physical-quantity-model-v1.json",
    "candidates/0.1.0-candidate.1/delivery.json",
    "research/increment-024/findings.md",
    "research/increment-025/findings.md"
  ],
  "tests": [
    "tests/test_observation_profile.py",
    "tests/test_observation_envelope_profile.py",
    "tests/test_observation_stream_epoch_model.py",
    "tests/test_observation_stream_observation_extensions.py",
    "tests/test_envelope_json_profile.py",
    "tests/test_governed_service_profile.py",
    "tests/test_negotiated_admission_profile.py",
    "tests/test_measurement_diagnostic_profiles.py",
    "tests/test_numeric_semantics_vectors.py",
    "tests/test_physical_quantity_model.py",
    "tests/test_stateful_service_availability_dependency.py",
    "tests/test_stateful_service_service_discovery.py",
    "tests/test_stateful_service_interop.py",
    "tests/test_stateful_service_governed_communication.py"
  ]
}
```