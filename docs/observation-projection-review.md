# Review-only observation envelope to observation projection

This is a proposed, explicitly scoped adapter experiment for G01, G02 and
part of G03 in the cross-contract gap review. It does not revise or register
either contract, allocate a namespace, authorize a receiver, establish
independent qualification, or resolve the corresponding requirements conflicts.

An external caller must establish one dedicated legacy consumer lane for the
exact producer, stream, quantity, build, configuration, epoch, clock domain
and unit. The input context is a declaration, not authentication. The adapter
checks it exactly against an admitted envelope, returns that context with the
projected record, and refuses mismatches. Consumers must retain the context and
not mix records from different lanes. The adapter itself is stateless and does
not prove freshness, sequencing, durable restart, or producer allocation.

Only synchronized and local clocks map. Synchronized uncertainty must fit
the legacy unsigned 32-bit bound; otherwise the adapter refuses without
narrowing. Holdover and lost are not aliases for synchronized or local.
Correlation is refused because the target has no corresponding required
semantic field. Available zero remains available zero; unavailable remains
unavailable with no fabricated value. Refusal has no projected record and
does not modify the source or context. No reverse mapping or claim of
general profile equivalence is made.

The Python and JavaScript implementations use the existing profile validators.
Both execute the same 15 explicit review cases through the supplemental
semantic campaign and standalone unittest workflow. Separate coding within
this project is not independent implementer review. No ZARC or Studio runtime
compatibility or normative admission follows.
