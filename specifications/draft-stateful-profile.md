# Draft stateful semantic profiles 1.0

Review proposals only; no normative admission, release, vehicle-control
authority, API/ABI or rights approval. Inspired by the existing OAIF native
surface review of ZARC time_sync.h, record_identity.h and service_descriptor.h,
rechecked at ZARC e4ffab66eacf9847247d71adc8dc61fd8aaafeb2. These are new
portable proposals, not a byte-compatible mapping of product internals.

## Clock quality (draft.oaif.clock-quality/1)

All time values are nonnegative integers in [0, 2^53-1], milliseconds for
timestamps and holdover duration, microseconds for uncertainty. Drift is
0..1000000 ppm. A synchronization anchor contains domain, epoch, local
anchor, reference anchor, base uncertainty, source uncertainty, maximum
drift, accuracy limit and holdover duration. Base uncertainty must be at
least the source bound. Accuracy and holdover limits are positive.

Project a reading using elapsed local milliseconds, never using a host
clock. Uncertainty growth is ceil(elapsed_ms * drift_ppm / 1000) microseconds.
A source-loss indication is sticky for an anchor. Quality is synchronized
when source not lost and uncertainty <= accuracy limit; otherwise holdover
while elapsed <= holdover duration. Beyond that duration in degraded state,
or on local regression or timestamp/uncertainty overflow, quality is LOST
with no usable time. Regression or loss of usable time latches LOST for the
anchor; only a new externally authorized anchor can restore usability.
New anchors require externally managed unique epochs. Invalid samples
return INVALID with unchanged state. A label is not proof of clock trust.

## Record sequencing (draft.oaif.record-sequence/1)

An admitted observation (draft observation 1.0) is scoped to one producer
and explicitly selected epoch. Sequence increases strictly; timestamp
does not regress within the selected clock domain. A gap is allowed but
does not prove delivery completeness. Initial sequence may be any valid
value. Reject wrong producer, epoch or domain, invalid records, duplicates
and regressions without altering state. A new epoch is an external explicit
lifecycle action, not inferred from a received record. This local review
state is neither durable replay protection nor authentication.

## Service lifecycle (draft.oaif.service-lifecycle/1)

A registry declares unique service identifiers and dependencies; missing
dependencies, duplicate dependency entries, self-dependency and dependency
cycles are invalid. Initial state STOPPED. Valid requested transitions:
STOPPED->STARTING, STARTING->READY or FAILED, READY->DEGRADED or STOPPED
or FAILED, DEGRADED->READY or STOPPED or FAILED, FAILED->STOPPED.
READY requires every transitive mandatory dependency READY. On any accepted
transition away from READY, dependent READY services that no longer satisfy
readiness become DEGRADED, transitively. Preconditions must be true and
elapsed must not exceed the declared positive deadline; otherwise reject
without changing state. Timeout does not implicitly initiate hardware
actions. This is a review-only state machine, not a vehicle execution policy.

## Compatibility (draft.oaif.compatibility/1)

Each endpoint declares the exact contract ID, a set of supported
(major, minor) integer pairs, offered features and required features.
All features required by either side must be offered by both. Choose the
lexicographically greatest exact common revision; refuse if none or if
contract IDs differ. No fallback to a revision outside the intersection.
The selected feature set is the intersection. This profile does not
assert that identical version labels establish identical semantics;
registry identity and approved mappings remain separate gates.

## Verification

The standalone Python implementation models these rules without product
checkouts. Shared fixtures are review vectors, not a qualified independent
implementation. The proposal does not assert compatibility with current
ZARC structures. More independent language implementations and encoding
profiles are required before admission.
