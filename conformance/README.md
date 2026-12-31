# OAIF conformance

This directory contains portable contract vectors and expected structural or
semantic results. A passing vector demonstrates the behavior of the OAIF
reference validator for that vector. It does not certify an external runtime,
protocol, SDK, device, supplier, or product.

`manifest.json` identifies the conformance corpus. Vectors are deterministic and
implementation-independent.

## Execution status (measured at 6.0.1)

This corpus is portable and deterministic, but it is **not executed by the edition 6
workflow**. `.github/workflows/edition6.yml` reads `edition6/` only. The runner for the files
in this directory is the edition 5 harness in the external verifier repository, and
`.github/workflows/production-readiness.yml` triggers that harness only on branch `IF_5_0_0`.
A PR targeting `pre-main` runs neither. Treat the counts below as measured locally, and state
the command when quoting them.

| Corpus | Rows | What a row asserts | Runner |
| --- | --- | --- | --- |
| `manifest.json` + `vectors/` | 37 (23 ACCEPT, 14 REFUSE) | byte-exact canonicalization under `oaif-canonical-json/1`, pinned as `octets` and `sha256` of each vector file | `edition5/review.py` from the pinned verifier |
| `semantic-cases.json` | 38 | `validate`, `canonical`, `compare`, `compose`, `binding`, `value`, `gates` operations against an exact result | `edition5/review.py` |
| `projection-cases.json` | 57 | metadata acceptance or refusal against `bindings/projections.json` | `edition5/review.py` |
| `evolution-cases.json` | 7 | compatibility verdicts for paired contracts | `edition5/review.py` |

Measured at this revision: all 37 `manifest.json` `octets` and `sha256` pins match the shipped
vector bytes exactly, and every vector's `vector`, `outcome` and `profile` fields agree with its
manifest row. That was verified with a repository-local replay of the pin comparison; it is a
byte-integrity check, not an assertion that an independent implementation produces the same
bytes.

The edition 6 executable vector surface is `edition6/cases.json`, run by
`python verifier/edition6/check.py test edition6` from an OAIF checkout that has the pinned
verifier repository under `verifier/` with `jsonschema==4.23.0` and `rfc8785==0.1.4` installed.
At this revision that command reports 238 vectors and two comparison checks passing, and its
observations are the file the review archive consumes. `manifest.json` keeps `status` at
`PROPOSED / REVIEW ONLY / NON-NORMATIVE`; the vectors are real, the normative status is not,
and neither statement here changes the other.

## Semantic cases

Each semantic-cases.json row pairs an operation and input with an exact result. Validate checks the input contract. Canonical reads the source as strict JSON. Compare, binding and value use examples/temperature.json as the reference. Compose resolves embedded_speed, ai_perception, fleet_events and external_observation from examples. Gates checks the candidate gate record. REFUSE denotes invalid input. NOT_PROVEN and UNRESOLVED preserve distinct review outcomes.

## Projection metadata

For each case in projection-cases.json, select the unique target in bindings/projections.json and validate input against its metadata_schema using JSON Schema Draft 2020-12. When the target declares consistency_rules, every rule must also hold for the input; the field names a rule references are metadata field names of that same target. ACCEPT_METADATA means the input is schema-valid and every declared consistency rule holds. REFUSE_METADATA means schema validation fails or some consistency rule is violated. A verifier must also refuse omission of any required field from a positive input.

Semantic case identifiers are stable. Add cases to the corresponding requirement's positive_vectors or negative_vectors list. Each case belongs to exactly one list and its result must match both the declared operation and the expected outcome for that side.
