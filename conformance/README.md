# OAIF conformance

This directory contains portable contract vectors and expected structural or
semantic results. A passing vector demonstrates the behavior of the OAIF
reference validator for that vector. It does not certify an external runtime,
protocol, SDK, device, supplier, or product.

`manifest.json` identifies the conformance corpus. Vectors are deterministic and
implementation-independent.

## Semantic cases

Each semantic-cases.json row pairs an operation and input with an exact result. Validate checks the input contract. Canonical reads the source as strict JSON. Compare, binding and value use examples/temperature.json as the reference. Compose resolves embedded_speed, ai_perception, fleet_events and external_observation from examples. Gates checks the candidate gate record. REFUSE denotes invalid input. NOT_PROVEN and UNRESOLVED preserve distinct review outcomes.
