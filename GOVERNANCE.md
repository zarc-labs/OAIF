# Governance

The normative artifact inventory is release.json. VERSION is the sole source of product release identity. Each release decision applies to an exact repository revision and distribution inventory.

A technical check is evidence of only what it measures. An independent reviewer, rights decision maker and publication owner must record their own decisions; no automated check or author can substitute for those actions.

Reviewer, rights and publication decisions are recorded in release.json under `decisions`, and each decision must name the exact repository revision it covers. A decision recorded against no revision is not a decision. release.json `evidence.machineChecked` names the only blocks a tool recomputes. Outside those blocks a count survives only with a `derivation` that reproduces it from the corpus, and an area whose total had no derivation carries its scope statement and no number.

Portions of this repository were authored by delegated agents, some recorded under a maintainer identity in git history. Git authorship is therefore not evidence of independent review, and `provenance.reviewers` in release.json is the record of whether human review exists.

Changes must preserve the contract-only project boundary and demonstrate reproducible conformance. See RELEASE_CHECKLIST.md for promotion conditions.
