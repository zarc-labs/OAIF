# Portable measurement and diagnostic metadata — review proposals

Two new review contracts, not mappings to existing product schemas:
draft.oaif.resource-measurement/1 and draft.oaif.diagnostic-correlation/1,
both revision 1.0.0. These proposals are informed by inspection of
ZARC at e4ffab66eacf9847247d71adc8dc61fd8aaafeb2:
src/engineering/simulation/host_resources.py, host_domain_observations.py,
runtime_memory.py, diagnostic_identity.py and diagnostic_collection.py.
Those sources distinguish host measurements from ECU evidence, supplied
samples from actual measurement, and metadata-only capture from payload.
No source code or product-specific fields are incorporated automatically.

## Resource measurement

A record declares measurement, scope, origin, quantity, unit, clock_domain,
epoch, interval_start, interval_end, status, and value where available.
Scopes: host-process, host-domain, target, supplied-samples. Origins:
observed, supplied. Supplied-samples requires supplied; target evidence
must not be inferred from host scopes. Quantities and units are explicitly
paired: memory-peak/B, storage-read/B, storage-write/B, cpu-time/ns,
energy/uJ, network-received/B, network-sent/B. This profile permits
nonnegative mathematical integers at most 2^53-1. Intervals use ns in
their declared domain and epoch, with start <= end. Available requires
value and forbids reason; unavailable requires an enumerated reason and
forbids value. Absence is not zero. Origin and scope are declarations,
not independent measurement assurance. No budget or acceptance claim.

Counter delta takes two observations of the same monotonic counter with
identical scope, origin, quantity, unit, clock domain and epoch. Both must
be available and of a counter quantity (not memory peak). Windows must
not overlap (first end <= second start); value regression or identity
change refuses. The resulting difference is an exact review value, not
a physical measurement guarantee. Wrap and reset require new context.

## Diagnostic correlation

A review allocation maps each correlation identifier to a nonempty
unique set of expected producer identifiers. A record is metadata-only:
correlation, producer, epoch, clock_domain, timestamp_ms, quality,
build_sha256 and configuration_sha256. Exact lowercase digests and
bounded integer timestamps are required. Quality is valid, degraded,
unknown or unavailable. A correlation group admits at most one record
per allocated producer. Unknown groups, unexpected producers, duplicate
records and malformed data refuse the collection without a result.
The group result enumerates received and missing producers in stable
ASCII order. COMPLETE means all allocated producers supplied metadata,
not diagnostic validity, temporal alignment or system acceptance.
No payload, cross-clock comparison, command, authentication or protected
data handling is defined. The caller must independently verify provenance
and clock calibration.

These are review-only portable proposals. Product adapters, exact semantic
equivalence, rights, independent implementation and runtime qualification
remain unestablished.
