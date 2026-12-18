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

The categories below are the intended survey frame for research increments. They are a plan, not measured coverage: no increment has yet produced a sampled, category-by-category stakeholder survey, and nothing recorded in `research/**` is direct stakeholder input.

OEMs and tiers; hardware/semiconductors; proprietary and open software; standards; execution environments; communication; embedded and real-time computing; SDV and E/E architecture; AI; simulation; engineering, measurement and diagnostics; safety/security; regulation; academia; lifecycle economics; legacy migration; repository interfaces; and cross-domain gaps. Cover all relevant regions with a documented sampling method; do not claim exhaustive coverage of every company or inaccessible proprietary specification.

### What the recorded evidence supports

Measured over the four dated research registers, against the counts asserted by `tests/test_research_source_provenance.py` and `tests/test_source_traceability_coverage.py`:

| Register | Records | Review level recorded | Retrieval date | Licence assessed |
| --- | --- | --- | --- | --- |
| `research/increment-01/sources.csv` | 22 | `PUBLIC_SEARCH_RESULT_SCREENING` | per row (`accessed`) | no |
| `research/increment-02/sources.json` | 12 | `PUBLIC_SEARCH_RESULT_SCREENING` | register-level date | no |
| `research/increment-03/sources.json` | 8 | `PUBLIC_SEARCH_RESULT_SCREENING` | register-level date | no |
| `research/increment-04/sources.json` | 5 | `PROJECT_PAGE_READ` | per row (`access_date`) | no |

That is 47 screened source records from one screening date, not a sample of stakeholders. Each register records `No direct stakeholder interviews` among its limitations, so no row is validated stakeholder demand: needs derived from them stay `INFERRED_FROM_APPROVED_DIRECTION_AND_PUBLIC_SCOPE` and `PENDING_DIRECT_STAKEHOLDER_VALIDATION`, and only 63 of 90 candidate requirements carry any research-source link at all (`requirements/draft-increment-01/source-traceability.json`). Licences and access conditions were not assessed for any record, which `research/source-provenance.json` records as `NOT_RECORDED` per source rather than as a clearance.

### Sampling method and its limits

The method actually used was a single-pass convenience sample: maintainers ran public web searches for known automotive interface, standards, regulator and vendor topics, kept the result pages that matched a topic, and read project or publication overview pages. There was no sampling frame, no weighting, no repeat observation and no request to any organization, so the sample cannot support claims about how widely a need is held, how representative a region is, or how many of the 18 frame categories are covered. Absence of a category from the registers is unknown coverage, not a finding of no relevance.

### Review-level vocabulary

- `PUBLIC_SEARCH_RESULT_SCREENING` — the search result text and at most a landing page were read; no clause, version or full document was opened.
- `PROJECT_PAGE_READ` — a project or product overview page was read; the underlying specification text, version and rights were not.
- `VERSION_PUBLICATION_INDEX_READ` — a versioned publication index was read; the clause content was not.
- `CLAUSE_TEXT_REVIEWED` — clause-level text was read against a pinned version. No source in any increment reaches this level.

Region and stakeholder-category coverage claims must cite a register and its review level. A claim that a domain is "covered" requires records at `CLAUSE_TEXT_REVIEWED` or validated stakeholder input, neither of which exists today.

## Data authority

Use a structured baseline and generated views, with stable decision, need, requirement, clause, verification and source identities. Keep candidate and approved states distinct. The exact filenames, schema and allocation are engineering proposals until reviewed; retain source provenance and explicit exclusions. A requirements freeze is not proof of implementation or normative contract admission.

Next deliverable: a research source register and pinned audit coverage report, followed by candidate needs and measurable requirements. Ask the owner only about material unresolved findings, rather than repeating general policy questions.
