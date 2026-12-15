# Future capability design review — increment 016

Date: 2026-12-15. REVIEW_ONLY. No freeze, implementation qualification, normative admission or release authorization.

The ten remaining unmapped requirements target future releases. Each now has a candidate architectural scope, provider boundary, proposed metadata fields, existing candidate family dependencies, three planned verification scenarios and unresolved evidence needs. These design cards do not establish that the interfaces are necessary or sufficient, or that any external standard cannot meet them. Control and deployment are descriptive only; no physical action, device update or authorization path is implemented.

| Requirement | Proposed family | Design boundary |
|---|---|---|
| OAIF-REQ-C036 | candidate.hardware | Read-only provider descriptor with operation identities, ranges, units and operating constraints. |
| OAIF-REQ-C037 | candidate.control | Metadata-only record of operation identity, applicable safety and authorization obligations and refusal reasons. |
| OAIF-REQ-C039 | candidate.persistence | Distinguish accepted, committed and durable acknowledgments with explicit failure/recovery scope. |
| OAIF-REQ-C040 | candidate.configuration | Exact revision, quantity/unit, range and update-policy metadata; no live calibration writes. |
| OAIF-REQ-C041 | candidate.deployment | Separate identity, verification, activation and recovery dispositions; no update execution. |
| OAIF-REQ-C042 | candidate.execution | Describe ordering scope, completion semantics, concurrency and resource/timing limits without choosing scheduler. |
| OAIF-REQ-C043 | candidate.simulation | Explicit simulation clock, epoch and progression policy, with pause/reset rules distinct from wall clock. |
| OAIF-REQ-C045 | candidate.accelerator | Declare supported operation identities, input/output domains and resource constraints without requiring vendor runtime. |
| OAIF-REQ-C046 | candidate.offboard | Distinguish connectivity from data freshness and operation completion; declare unavailable behavior. |
| OAIF-REQ-C047 | candidate.engineering | Preserve artifact ID, revision, digest, source and transformation provenance through supported exchanges. |

## Evidence and integration

GitHub Actions run 49527053934 at 3490f01f349cd5d9c973fe3878a59a3b62235400 completed successfully, job 152481245674. The retrieved log reports 156 unittest tests, OK. This is prior-commit CI evidence, not proof of the new artifacts or independent qualification. The new test checks card structure, trace identity, scope and planned verification IDs only; the 30 scenarios are not executed provider tests.

All 90 requirements and 13 registered contract identities remain unchanged. Exact external standards comparison, complete source and caller audit, detailed semantics, actual provider fixtures, independent review and rights are outstanding. Future profiles remain optional; this increment does not expand the provisional 1.0.0 scope.
