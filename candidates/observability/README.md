# Synthetic observation declaration candidate

This standalone, non-normative example uses OAIF Edition 6 types and members to describe a fictional source descriptor and a read-only authored scenario observation. It is not a new selected profile, release member, native transport, observation discovery implementation, or live vehicle integration.

The fixture uses 32-bit logical sequence counters and a nominal declared flow budget; it deliberately does not claim equivalence to every Studio recording value, physical timestamps, a measured retention lifetime, or a DLT/OTLP mapping. A source descriptor is one fictional record, not a discovery protocol or a complete inventory.

The portable JSON vectors in schema-vectors.json apply zero or more JSON patch operations to a fresh declaration.json and compare the schema validation result. Local verification used Python jsonschema 4.26.0 and the OAIF main edition6/bundle.schema.json blob f92a4d8bb96bdc4303cf2cd8b7002fc59bbffe8f: one positive declaration and five refusal vectors passed. This is JSON Schema validation only; the separately pinned OAIF semantic verifier, normative admission, external implementation and transport tests are not claimed. The candidate contains no executable runtime code.
