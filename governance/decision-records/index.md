# OAIF decision records — index

This directory holds the release-facing decision records of the
repository in Markdown form with a machine-readable JSON block. It was
created on 2026-12-18 by record 001; earlier decisions live as JSON
records directly under `governance/` (for example
`governance/project-policy-decision.json`,
`governance/codename-cutover-decision-2026-12-18.json`,
`governance/branch-protection-enforcement.json`) and remain the
authoritative originals.

Conventions (enforced by `tests/test_release_claim_scoping.py`):

- File name: `YYYY-MM-DD-NNN-slug.md`, `NNN` zero-padded, monotonic.
- Machine block fields: `schema`, `date`, `status`,
  `normative_admission`, `provenance`. Status vocabulary:
  `ACCEPTED` (in force) or `SUPERSEDED` (replaced by a later record;
  the superseding record is linked in the Notes column).
- **Never** a reviewer, approver, sign-off or acceptance-date field or
  line: delegated records carry the provenance token and cite the owner
  authorisation sentence and date instead (estate standing rule).
- Recording a decision here scopes claims; it admits nothing normative.

| Record | Date | Status | Subject |
| --- | --- | --- | --- |
| [2026-12-18-001-release-claim-scoping.md](2026-12-18-001-release-claim-scoping.md) | 2026-12-18 | ACCEPTED | Scopes the 1.0.0 claim set to an engineering / conformance candidate; enumerates the eight `NOT RECORDED` admission decisions with blocking scope and clearing authority; reports the live published-surface measurement. |
