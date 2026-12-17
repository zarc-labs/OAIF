# Operation-scoped common outcome vocabulary — review increment 1

> **Specification:** OAIF-STD-002 · **Version:** 1.0.0 · **Status:** DRAFT — review only · **Contract:** unregistered · See [`README.md`](README.md) for the specification registry.

Status: REVIEW ONLY. Refs #57, #58, #59, #85–89. This is an unregistered
descriptive mapping, not a normative error code assignment, safety
classification, transport, product ABI, or authority to recover a system.

The catalogue identifies 24 operations and 94 operation/outcome pairs from
10 pinned source files. Each entry retains its original local outcome
(including Boolean values), operation identity, source commit, path and
blob. A name such as OK, INVALID, LOST, UNAVAILABLE or REFUSED is not a
global semantic identity. The result is a separate description, never
a replacement for the source result or a returned measurement. Unknown
operation/outcome pairs refuse mapping. Pending PR sources are pinned
review inputs, not main releases.

The description separates decision (accepted/refused/indeterminate),
category, result presence, permitted state effect, availability, declared
quality, severity and recovery guidance. Result presence denotes usable
operation output apart from status and returned state; a Boolean admission
decision is not a data payload. A clock LOST event MAY change the state
and has no usable timestamp. HOLDOVER MAY carry usable but degraded time.
A compatible quantity conversion of unavailable input preserves absence;
a freshness or counter-delta check without a usable observation is
indeterminate. A structurally unproven compatibility mapping is not proof
of incompatibility. Diagnostic correlation success is collection success,
not diagnostic validity or complete producer coverage. A successful
governed service transition MAY include cancellation or cascade degradation;
the OK status alone cannot identify which. Deadline refusals are distinct
from cancellation and do not imply automatic timeout actions.

Severity is advisory (unassessed, information, warning), not a safety
integrity, hazard or system-level diagnostic classification. Recovery is
limited to caller decision, correcting input or reviewing context; no
automatic retry, restart, authorization or state change is implemented.
A bounded diagnostic context accepts only ASCII correlation, producer,
service identifiers and up to eight caller-supplied known cause references.
It does not prove a causal chain, copy arbitrary messages or log payloads.

The evidence checker compares caller-supplied result-presence and
state-change facts with the declared mapping. It cannot observe or prove
state preservation by itself; actual operation tests MUST establish the
facts. Refused/indeterminate outcomes in this catalogue forbid a result
and require unchanged state. Accepted stateful outcomes MAY change state,
not necessarily on every call. No exceptions are normalized by matching
exception text; especially, structured serialization TypeError is not
silently treated as one particular refusal reason. Float success flags
(inexact, underflow) and inspect classes remain in the original result.

Two review consumers use the same machine-readable catalogue in Python
and JavaScript. Run node conformance/check-common-outcomes.mjs and
python -m unittest discover -s tests -p test_common_outcome_model.py.
Existing standalone discovery includes these checks; the registry-driven
report does not yet include this unregistered increment. Python tests
exercise governed transitions (including cancellation), clock, measurement
and numeric sources. The pending quantity, float and type branch source
comparisons were executed separately at pinned commits in an isolated
JavaScript evaluation, not by the main CI checkout. General diagnostic
transport, independent qualification, integration into product bindings,
rights and normative admission remain outstanding.
