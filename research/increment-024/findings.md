# External alternatives review — increment 024

2026-12-15. REVIEW_ONLY. No freeze or normative admission. Prior exact commit 924e62f1d2ddd102fceaac3cd02957fa3817823c passed workflow 49534908391, job 152508577367; log reports 175 unittest tests, OK.

14 alternatives screened using publisher pages, release indexes, selected specification excerpts or explicitly labeled search extracts. 10 direct source accesses; 4 search-only records. The version column is not a latest-version claim.

| Alternative | Version observed | Access | Proposed direction |
|---|---|---|---|
| AUTOSAR Classic | R26-11 listed; R25-11 historical | DIRECT_OVERVIEW | Compare constrained platform mapping; do not replace RTE or BSW. |
| AUTOSAR Adaptive | R26-11 and R25-11 listed in search extract | SEARCH_EXTRACT_ONLY | Compare service and execution semantics; direct page access failed. |
| AUTOSAR SOME/IP | Exact release not inspected | SEARCH_EXTRACT_ONLY | Evaluate communication mappings; do not claim protocol equivalence. |
| POSIX | 1003.1-2016 certification listed; 2024 text not retrieved | SEARCH_EXTRACT_ONLY | Keep POSIX optional; distinguish OS interfaces from semantic core and certification. |
| Eclipse S-CORE | Project overview; release not pinned | DIRECT_OVERVIEW | Evaluate reuse of implementations rather than duplicate a runtime. |
| Eclipse Automotive API Framework | Project overview; release not pinned | DIRECT_OVERVIEW | High overlap: assess exact interface releases before proposing competing APIs. |
| COVESA VSS | v5.0 release identified; tag content not retrieved | DIRECT_RELEASE_INDEX | Use versioned vocabulary mapping as candidate; inspect exact signal and unit definitions first. |
| Eclipse uProtocol | v1.6.0-alpha.6 identified as prerelease | DIRECT_RELEASE_INDEX | Evaluate publication, RPC and discovery against exact mature or explicitly experimental releases; no mapping asserted. |
| OMG DDS | 1.4 (March 2015) | DIRECT_VERSION_INDEX | Evaluate data delivery, ordering and QoS against normative text; no clause-level comparison yet. |
| ASAM XIL | 3.0.0 (30 September 2024) | DIRECT_VERSION_OVERVIEW | Assess test-provider mappings and evidence scope; do not duplicate test bench APIs without justification. |
| ASAM MDF | 4.3.0 mentioned in publisher search extract | SEARCH_EXTRACT_ONLY | Assess measurement identity, units and aggregation preservation; no file-format implementation approved. |
| ASAM SOVD | 1.0.0 (30 June 2022) on retrieved datasheet | DIRECT_VERSION_OVERVIEW | Evaluate metadata and service identity; retain product diagnostic authority. |
| FMI | 3.0.2 (27 November 2024) | DIRECT_SPEC_EXCERPT | Review virtual time, provider execution and model exchange boundaries; no solver equivalence. |
| OMG ReqIF | 1.2 (July 2016) | DIRECT_VERSION_INDEX | Compare Studio local exchange subset with exact schema and independent fixtures; no universal conformance. |

Exact URLs and requirement trace links are in alternatives.json. The directions are OAIF engineering hypotheses, not publisher conclusions. Prior claims of direct source inspection must not substitute for this register's actual access evidence. Failed direct access: AUTOSAR Adaptive and cross-standard pages, AUTOSAR release collection, POSIX 2024 text, MDF page, tagged VSS and uProtocol source. No PDF examined, no normative clauses comprehensively assessed, no external artifact copied. Project-level license descriptions do not establish artifact-specific rights.

Recommendation for review: use existing standards and implementations when applicable, keep OAIF semantic core independent of particular runtime/transport, retain optional mappings, require exact source revision and behavioral evidence before declaring equivalence or proposing genuinely missing interfaces. The 90 candidate requirements and 15 wording proposals remain unchanged. No conflict closed. Next conduct exact-version artifact and rights assessment, then refine the candidate SRS and acceptance plans.
