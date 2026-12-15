# Source audit increment 022 — 2026-12-15

Review only. Prior OAIF commit 4f5ac24dbe75d3d1870bae5e8a571761fe275677 passed workflow 49533465239, job 152503531002; the retrieved log reported 170 unittest tests, OK. No claim for subsequent CI.

Focused audit: 10 files (9 full content, 1 selected sections). Sources pinned to exact Git blob identities. Downstream execution and exhaustive caller discovery remain outstanding.

| Finding | Observation | Follow-up |
|---|---|---|
| MEASUREMENT_AGGREGATION | Process lifetime RSS, traced Python allocations and supplied sampled maxima describe different populations and aggregation intervals. Shared byte units do not establish equivalence. | Require aggregation basis, scope, interval, collector limitations and provenance; do not promote sampled maxima to continuous bounds. |
| DOMAIN_COUNTER_EVIDENCE | Whole-interface and power-domain observations differ from process-attributed resource measurements. Source counter width, identity, sampling windows and declared bounds affect comparability. | Preserve declared source scope and counter interpretation; qualify conversions and exclude unsupported attribution. |
| DIAGNOSTIC_METADATA | ZARC diagnostic identity distinguishes record quality from clock synchronization and checks source/epoch provenance consistency; OAIF review correlates membership with different quality labels. | Keep separate dimensions and preserve unmapped semantics. Do not equate group completeness with diagnostic validity. |
| DECLARED_CLOCK_MAPPING | ZARC finite capture collection has caller-pinned clock anchors, interval comparisons, reference identity and loss completeness. OAIF current diagnostic correlation does not establish cross-clock ordering. | Evaluate a separately scoped read-only interval mapping, distinguishing declared calibration from independently validated measurement. |
| REQUIREMENTS_EXCHANGE_BOUNDARY | Studio's CSV and local ReqIF profiles exchange a limited set of requirement fields and declared links, while local review history and authoritative baseline evidence have separate identity. ReqIF native relations and external vendor mappings are outside its profile. | Define format/version and supported field/link subset, preserve original controlled records separately and record excluded fields. No universal ReqIF compliance claim. |
| SCHEMA_MIGRATION_AUTHORITY | Studio document migration uses registered integer version steps and explicit validation. This is not equivalent to OAIF exact semantic contract revision admission or the shared engineering registry's version declarations. | Keep product migration ownership; require explicit source/target identities and independently reviewed loss disposition. |

Six proposed requirement wording and acceptance refinements are recorded alongside the exact original wording, source finding and unchanged target allocation. These are review alternatives only, not edits to the candidate baseline or accepted conflict resolutions. All remain NOT_VERIFIED. No new requirement count or normative contract change. The structural test checks local pins, trace and original wording; it does not prove semantic sufficiency or execute proposed acceptance scenarios.

ReqIF review is limited to the inspected Studio implementation and does not establish compliance with an external specification. Independent standards assessment, stakeholder validation, full source/caller audit, rights and approval remain open. No product authority changed.
