# Governed service lifecycle — review proposal

Contract draft.oaif.governed-service/1, revision 1.0.0. Separate from
service-lifecycle/1; no production readiness, hardware control or safety
qualification. A registry has a fixed configuration identity, unique service
IDs, declared mandatory dependencies, and a positive deadline per service.
Dependencies must resolve and form a directed acyclic graph. The registry
owns immutable configuration and service state. All services start STOPPED.
Allowed transitions are those of draft.oaif.service-lifecycle/1 with the
additional STARTING to STOPPED cancellation. READY requires all mandatory
dependencies READY. A transition that removes readiness cascades degradation
to dependent READY services; restoration never automatically promotes them.

A request identifies the configuration, service, target, request start and
completion timestamps in the same externally supplied monotonic domain.
It must declare true preconditions. Completion before start or older than
the last accepted completion is invalid. The declared deadline is inclusive.
Malformed, incompatible, invalid-transition, dependency and deadline
refusals preserve state. The result distinguishes these causes.
Accepted events and automatic degradation are recorded in an immutable
sequence; caller must persist or reset explicitly outside this model.
Recovery is explicit: FAILED to STOPPED, STOPPED to STARTING, then READY.
No automatic restart, resource admission, external time trust or authorization
is inferred. A new configuration requires explicit registry creation.
