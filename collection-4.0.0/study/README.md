# Offline engineering study contract - OAIF 4.0.0 candidate

The [contract](contract.json) declares four synchronous operations, one cooperative action, a read-only state property and progress event. Inputs, outputs, errors, state and progress are native OAIF value types. The non-normative executable reference fixture resides in `../test_fixtures/source_study/`. This does not claim independent binding conformance, production vehicle support, or any of the broader roadmap issues closed.

| Member | Exact semantics |
| --- | --- |
| convert | Affine or scale conversion within length, mass, energy, temperature and dimensionless categories. Values are canonical rational strings. Refuse incompatible units or results outside the representation bounds. |
| summarize | Count, minimum, maximum and exact arithmetic mean of 1–128 samples carrying one declared unit; no interpolation or statistical confidence claim. |
| compare | Candidate minus baseline, in the same declared unit. No ratio, score, or engineering suitability decision. |
| coverage | Count and exact fraction of uniquely labeled planned cases whose IDs appear in the observed subset; sort missing IDs lexicographically. No evaluation of outcome quality. |
| analyze_batch | Accept 1–32 uniquely labeled in-memory sample sets. Caller invokes one step per case, receives progress, and retrieves the result only after successful completion. Terminal failure or cancellation does not expose a successful partial result. |
| state | Local synthetic study state: idle, running, succeeded, failed or cancelled. |
| progress | Explicit completed and total counts; an in-process snapshot, no network delivery guarantee. |

The provider refuses unknown operations, noncanonical numbers, unknown fields, oversized sequences, duplicate or empty labels, subset violations, unsupported conversions and out-of-range results. The native declaration dialect remains 3.0.0; the contract revision is 4.0.0. Numeric ranges are representation limits, not operational limits or authority.

The local action implements the declared state transitions: start accepts only from idle; step succeeds after the final case or fails with a declared error; cancel ends a running action between steps; reset from a terminal state returns to idle. Callers must serialize interactions. No background scheduling or physical actuation. Progress is returned synchronously by the methods; there is no event transport implementation.

## Traceability (partial)

- ST-N02 architecture comparison: exact metric difference only.
- ST-N14 hardware selection: bounded unit-neutral metric computation only; no selection recommendation.
- ST-N17 operational design domain coverage: abstract identifier-set coverage only, not ODD/safety validation.
- ST-N24 scenario exploration: coverage arithmetic only, no scenario generation.
- ST-N26 independent simulation correlation: basic measurement summary and difference only.
- FUT-WP-ST-11, FUT-WP-ST-13: reusable offline engineering calculations; not full fulfillment.

In a full repository checkout, with the existing authoring dependencies installed:

```sh
python collection-4.0.0/test_fixtures/source_study/test_study.py --oaif-root /path/to/oaif-main-ecc57329
```

All examples are synthetic. No external devices, networks, runtime, certification or qualification are involved.

Example CLI (synthetic samples):

```sh
python collection-4.0.0/test_fixtures/source_study/cli.py --oaif-root /path/to/oaif-main-ecc57329 summarize collection-4.0.0/study/example-summary.json
```

Expected result: count 3, minimum -1 m, maximum 2 m, mean 1/2 m. The CLI returns code 2 for a typed or malformed input error and does not start any external process or operate any vehicle.
