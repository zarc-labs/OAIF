# Declared clock interval comparison — review increment 028

2026-12-15. REVIEW ONLY. No registered contract, normative admission or product authority change. Prior commit f5bca0bc6147e97689676b2c913c09e5e68fb6cf passed workflow 49536687694, job 152514741679; retrieved log reports 182 unittest tests, OK.

This experiment addresses OAIF-VP-027-C083 and partially relates to C014, C016 and C083. The earlier clock fragment projection preserves domain identity; this separate experiment compares two closed local intervals via explicitly supplied common-reference mappings. It neither replaces the earlier stateful clock nor imports downstream diagnostic algorithms.

Exact fields, ASCII domain/epoch; canonical unsigned decimal strings 0..2^53-1; null interval explicitly unavailable. Both cross-context mappings required, matching source and common reference identity; same context uses local coordinates only and refuses supplied mappings.

Translate each endpoint by reference_anchor-local_anchor; expand by declared error bound. Whole input interval must lie inside validity. No clipping, saturation, extrapolation or implicit rounding; intermediate arithmetic exact.

INVALID for malformed structure before availability; UNAVAILABLE for absent interval; INCOMPATIBLE for unsupported mapping context; left then right validity/range refusal; BEFORE/AFTER only for strictly disjoint closed intervals; OVERLAP for touching or intersecting intervals, not equality or concurrency proof.

Constant error bounds are caller declarations, not measured uncertainty or calibration evidence. They must already cover the entire validity window; no drift or frequency model is implemented. No physical synchronization, time-source trust, cross-epoch continuity, or event causality is established. Same-context ordering is only coordinate ordering; overlapping intervals do not establish equal timestamps. Lost/unavailable data cannot establish order. The model accepts only synthetic microsecond strings; mappings from existing ms/us profiles and quality vocabularies require separately reviewed conversions.

38 shared fixture rows cover positive, refusal and exact-boundary cases. All passed the actual JavaScript function body in the connector runtime before commit; Python and Node CLI suite are added to CI but not executed at creation. Independent implementations by separate authors and physical-clock evidence remain absent. The historical verification plan and evidence register are unchanged; partial experiment evidence is documented here only. All candidate requirements remain NOT_VERIFIED.
