# Draft observation stream: epochs, restarts, sequence continuity and clock domains

Status: REVIEW PROPOSAL, not normative or an approved API/ABI.
Provisional identifier: `draft.oaif.observation-stream/1`, revision 1.0.0.
Independent semantic and rights review remain pending. This proposal registers
the Programme D track D04 observation-stream semantics that are already
implemented as review models; no product implementation is copied or re-licensed
and no existing product authority is changed.

## Stream document contract

A stream document is parsed synthetic JSON with exactly the fields `contract`,
`revision`, `producer`, `stream`, `clock_domains`, `first_epoch` and `records`.
Each record carries at least `epoch`, `sequence`, `clock_domain` and `quality`.
Sequences and timestamps are unsigned integers bounded by 2^53 - 1. Clock
quality is one of `synchronized`, `holdover`, `local`, `lost`.

## Obligations

- The first record's `epoch` must equal the declared `first_epoch`
  (FIRST_EPOCH_MISMATCH), and the first record must not carry a restart
  annotation (RESTART_WITHOUT_PREDECESSOR).
- Within one epoch, `sequence` starts at 0 (SEQUENCE_NOT_INITIAL) and then
  increases by exactly one per record: duplicates (DUPLICATE_SEQUENCE_ID),
  regressions (SEQUENCE_REGRESSION) and gaps (SEQUENCE_GAP) are refused, never
  silently repaired.
- An epoch transition requires a `restart` annotation whose `previous_epoch`
  equals the current epoch (UNANNOTATED_EPOCH_TRANSITION,
  RESTART_EPOCH_MISMATCH); a restart within the same epoch is refused
  (RESTART_SAME_EPOCH); a retired epoch cannot be reused (EPOCH_REGRESSION).
  After a restart the sequence begins at 0 again.
- A record whose `clock_domain` is not declared in `clock_domains` is refused
  (UNKNOWN_CLOCK_DOMAIN).
- Timestamps are only ever compared within one declared clock domain and must
  not regress within a domain for records of quality other than `lost`
  (TIMESTAMP_REGRESSION). Cross-domain ordering is never interpreted.
- The model is not a durable store, a trusted epoch allocator, a clock
  authority or a physical qualification claim. Physical clock accuracy remains
  target-specific qualification and is out of scope.

## Review evidence

The reference implementations are `metamodel/epoch_model.py` and its JavaScript
mirror `metamodel/epoch_model.mjs`; both admit or refuse the same synthetic
documents with explicit outcomes. The fixture
`test-vectors/d04-epoch-stream-v1.json` defines 24 vectors covering acceptance,
epoch transitions, sequence refusals, clock-domain refusals and quality
handling, each with per-language expected outcomes.

Run `python -m unittest tests.test_d04_epoch_model` and
`python -m unittest tests.test_d04_provenance_idl`. These implementations were
authored within one programme, so agreement is review evidence, not independent
organizational conformance. No transport, persistence or runtime guarantee is
established here.