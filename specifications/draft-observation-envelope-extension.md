# Draft observation envelope extension: provenance chains, restarts and clock uncertainty

Status: REVIEW PROPOSAL, not normative or an approved API/ABI.
Provisional identifier: `draft.oaif.observation-envelope-extension/1`,
revision 1.0.0. Independent semantic and rights review remain pending. This
proposal registers the Programme D track D04 envelope extension that is already
implemented as review models; it extends the identity and clock semantics of
`draft.oaif.observation-envelope/1` without editing that contract. No product
implementation is copied or re-licensed and no existing product authority is
changed.

## Extension contract

An extended envelope carries the required fields `contract`, `revision`,
`producer`, `stream`, `quantity`, `build`, `configuration`, `epoch`,
`clock_domain`, `sequence`, `clock`, `status`, `unit` and `provenance`, with
optional `restart` and `value_ppm`. The identity tuple is
(producer, stream, quantity, build, configuration, epoch, clock_domain).

## Obligations

- `provenance` is a required chain of at most 16 links; each link records a
  producer and a configuration digest. Digests are syntactic only: 64 lowercase
  hex characters, no expected-pin comparison, no authentication, trust or
  durability claim.
- A `restart` annotation, when present, carries `previous_epoch` and
  `restart_id`; a restart whose `previous_epoch` equals the record's own epoch
  is refused.
- `clock.uncertainty_us` is an explicit unsigned microsecond uncertainty
  bounded by 2^53 - 1; `value_ppm`, when present, is bounded by 1000000.
- Out-of-range fields, unknown fields, broken chains and identity mismatches
  are refused with explicit outcomes; the model never repairs input.
- Physical clock accuracy remains target-specific qualification and is out of
  scope here.

## Review evidence

The reference implementations are `conformance/observation_extensions.py` and
its JavaScript mirror `conformance/observation_extensions.mjs`. The fixture
`test-vectors/d04-observation-provenance-v1.json` defines 18 vectors covering
minimal acceptance, chain length bounds, digest syntax refusals, restart
annotations and uncertainty bounds, each with per-language expected outcomes.

Run `python -m unittest tests.test_d04_observation_extensions`. These
implementations were authored within one programme, so agreement is review
evidence, not independent organizational conformance. No transport, signature
or runtime guarantee is established here.