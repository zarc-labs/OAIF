# Requirements engineering execution

Status: preparation authorized by OAIF-121–140; no SRS approval, freeze, normative admission or release authorization. Read with [foundational-decisions.json](foundational-decisions.json) and [requirements-engineering-decisions.json](requirements-engineering-decisions.json). The following sequencing is an engineering proposal, not evidence that these activities have been executed.

| Workstream | Initial deliverables | Review gate |
| --- | --- | --- |
| Source and stakeholder research | Dated source register, geographic and stakeholder coverage, source access/rights limitations | Separate observed facts, inferred needs and validated stakeholder input |
| Pinned repository and caller audit | OAIF, ZARC and Studio revision/tree IDs, per-file audit, interface/caller dispositions | Actual source review; no duplicate authority or unsupported completeness claims |
| Problem and interface analysis | Problem/needs catalogue, capability and interface classification, alternatives and gaps | Justified necessity, scope and ownership; no restricted material copied |
| Requirements derivation | Structured candidate requirements, applicability, dependencies, release allocation, acceptance criteria | Map all 140 decisions or explicitly justify exclusion; no arbitrary requirement count |
| Quality and consistency | Conflict log, coverage matrix, dependency and trace validation, independent review | All release-scope requirements traceable/verifiable; material unresolved issues remain open |
| Baseline approval | Exact revision, manifest, generated human-readable SRS, approval record | Explicit owner approval after independent review; freeze only the approved revision |
| Implementation | Dependency-aware work packages against approved revision | Reviewed PRs, actual evidence, controlled changes; external qualification remains separate |

## Initial research coverage

Survey OEMs and tiers; hardware/semiconductors; proprietary and open software; standards; execution environments; communication; embedded and real-time computing; SDV and E/E architecture; AI; simulation; engineering, measurement and diagnostics; safety/security; regulation; academia; lifecycle economics; legacy migration; repository interfaces; and cross-domain gaps. Cover all relevant regions with a documented sampling method; do not claim exhaustive coverage of every company or inaccessible proprietary specification.

## Data authority

Use a structured baseline and generated views, with stable decision, need, requirement, clause, verification and source identities. Keep candidate and approved states distinct. The exact filenames, schema and allocation are engineering proposals until reviewed; retain source provenance and explicit exclusions. A requirements freeze is not proof of implementation or normative contract admission.

Next deliverable: a research source register and pinned audit coverage report, followed by candidate needs and measurable requirements. Ask the owner only about material unresolved findings, rather than repeating general policy questions.
