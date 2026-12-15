# Draft typed observation envelope, revision 1.0.0

Contract: draft.oaif.observation-envelope/1. Review only; distinct from
draft.oaif.observation/1, which remains unchanged. This is a read-only
synthetic interoperability profile, not a vehicle signal dictionary.

An envelope contains contract, revision, producer, stream, quantity,
build, configuration, epoch, clock_domain, sequence, clock, status, unit,
and, when available, value_ppm. Correlation is optional. Identifiers are
case-sensitive ASCII tokens as defined by observation/1. Build and
configuration are opaque identifiers, not authentication. Only unit "1"
and an integer value_ppm in [0,1000000] are defined here.

Clock is {quality, timestamp_ms, uncertainty_us} for synchronized or
holdover; {quality,timestamp_ms} for local; and {quality:"lost"} for lost.
Timestamp and uncertainty bounds are [0,2^53-1]. Lost clock requires
unavailable observation; it cannot carry a measurement. Other unavailable
observations omit value_ppm. Explicit source loss is never represented as
synchronized. All other fields are refused, except optional correlation.

A projection adapter maps clock-quality/1 outcomes to clock objects.
INVALID refuses; LOST has no timestamp or uncertainty. Synchronized and
holdover preserve both values without narrowing. The envelope does not
prove freshness. A separate consumer freshness policy compares a usable
timestamp only to a declared reference in the same domain and epoch:
future timestamps are refused, and age > max_age_ms is stale. Local
time may be compared only within its declared local domain. Lost refuses
freshness. This policy does not infer a trusted clock from a label.

A sequencing context explicitly registers a (producer, stream, epoch,
clock_domain, quantity, unit, build, configuration) tuple. Sequence must
strictly increase. Usable timestamps must not regress relative to the
last usable timestamp, even after a lost reading. Loss does not reset
the prior timestamp. An unavailable observation can advance sequence.
A context cannot be automatically reallocated by a received record.
Duplicate context registration refuses; explicit replacement requires
a new epoch, retaining retired epochs in that stream context. Epochs
are unique within producer/stream for the life of this bounded review
registry. Exhaustion and durable restart policy remain outside scope.
Rejected observations preserve all sequencing state.
