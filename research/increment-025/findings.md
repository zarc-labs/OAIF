# External mapping review — increment 025

2026-12-15. REVIEW_ONLY. Prior commit a2e61ae6c833fea4e4615e8396c8298e5c035bdb passed workflow 49535385637, job 152510183869; retrieved log reports 176 unittest tests, OK.

The fourteen previously screened alternatives have an explicit proposed reuse/mapping direction, next evidence requirement and unresolved rights/equivalence/necessity state. This is a review matrix, not a qualified mapping. Four publisher pages were reopened: the versioned FMI 3.0.2 specification, DDS 1.4 version page, XIL 3.0.0 overview and ReqIF 1.2 artifact index. Three selected FMI sections were reviewed; the other sources support only version-level scope assessment. The ReqIF XSD could not be retrieved. No PDF or complete normative clause survey was conducted.

| Review topic | Source | Proposed mapping |
|---|---|---|
| MAP-025-01 | FMI 3.0.2 §2.4.3 | Candidate OAIF quantity catalog has a different dimension basis and exact rational domain. Explicitly map angle semantics, quantity identity and relative/absolute conversions; do not infer equivalence from unit names. |
| MAP-025-02 | FMI 3.0.2 §4.2.1, fmi3DoStep | Preserve requested and reached virtual times and applicable event/termination dispositions. No inference of elapsed wall time, remote completion or product qualification. |
| MAP-025-03 | FMI 3.0.2 §2.2.7.4 | Treat state support as optional; keep simulation rollback distinct from durable persistence and no-heap qualification. |
| MAP-025-04 | OMG DDS 1.4 publisher version page | Reuse assessment is justified; local FIFO fixtures do not establish DDS QoS compatibility. Normative clauses and provider evidence remain outstanding. |
| MAP-025-05 | ASAM XIL 3.0.0 publisher datasheet | Prefer a scoped test-provider mapping; version mismatch must not imply interoperability. Full API deliverables not accessed. |
| MAP-025-06 | OMG ReqIF 1.2 normative artifact index | Preserve Studio's local profile boundary; no external XML validation or native relation mapping established. |

Six planned verification scenarios are not executed. Three new candidate wording and acceptance proposals (C003, C043, C071) preserve the original source and release allocation. Together with the previous 15 unchanged proposals, there are 18 review alternatives; no candidate baseline edit. No conflict formally closed.

The FMI publisher licensing notice distinguishes documentation and code terms; the referenced license file is on a mutable branch. XIL's publisher lists full-standard member access. Neither observation grants artifact-specific clearance. Exact artifact rights, independent review, broader standards comparison, production caller evidence and stakeholder validation remain open. No new interface is yet established as necessary and no external source is incorporated.
