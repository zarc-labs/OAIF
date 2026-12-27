# Owner decision — OAIF 5.0.0 deep cleanup

Date: 2026-12-27
Actor: PROJECT_OWNER
Status: OWNER_SCOPE_APPROVAL

The project owner authorizes a deep structural cleanup of the OAIF repository for a contract-only 5.0.0 candidate.

Approved repository boundary:
- OAIF remains the authority for normative contract language, schemas, declarative mappings, portable vectors, evidence pointers, provenance and release governance.
- Runtime engines, production SDKs, middleware, drivers, hardware integration, deployment and product qualification are external realizations.
- Experimental, native/runtime, peer, research-working and superseded collection material may be relocated to OAIF-verification/archive/oaif-legacy/ and removed from the OAIF working tree after byte-preserving transfer and reference cleanup.
- Git history and the controlled archive remain the recovery path for retained provenance.

This is scope authorization for cleanup. It is not a fabricated independent review, legal rights clearance, interoperability result, or final release authorization. Final release authorization must name the exact release commit SHA after cleanup and required evidence review.
