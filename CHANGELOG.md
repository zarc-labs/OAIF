# Changelog

All notable changes to this repository are documented here. Dates and commits
are taken from this repository's actual Git history; no release is fabricated.

OAIF has **no approved public release**. The project direction is approved
(`governance/project-policy-decision.json`, status `APPROVED_PROJECT_DIRECTION`,
2026-12-14), but no normative specification or production release is approved
(see `README.md`). The only published artifact identity is the synthetic,
non-normative review candidate `0.1.0-candidate.1`
(`candidates/0.1.0-candidate.1/`, MIT-licensed byte-pinned review copy); it is
not a version release. Target product version `1.0.0` is recorded in the policy
decision as a goal, not achieved.

## [Unreleased]

### Added

- Dedicated regression test for the cross-language observation exchange entry
  point (`tests/test_exchange_observations.py`), covering the entry-point
  result contract, shared-vector agreement between the Python and JavaScript
  admission rules, and both refusal paths (2026-12-17).
- Consolidated CI gates in the standalone review workflow: a `terminology` job
  that verifies the D01 controlled terminology layer against the candidate
  register, and a `Required consolidated verification verdict` job that fails
  when any consolidated verification job does not succeed (2026-12-17).
- Root `CHANGELOG.md`, `SUPPORT.md` and `GOVERNANCE.md` hygiene documents,
  derived strictly from existing authoritative material (2026-12-17).

## Historical milestones (from Git history)

- **2026-12-14** — Project bootstrap (`1c74e05`, "Bootstrap OAIF project scope
  without publishing normative contracts"); approved project policy decision
  recorded; pinned interface candidates inventoried; synthetic exchange review
  candidate `0.1.0-candidate.1` added (`309b821`).
- **2026-12-15** — Owner-approved licensing amendment: Apache-2.0 default for
  eligible new code and specifications
  (`24727ee`, `9cf8ec0`, `governance/licensing-policy-amendment.json`);
  interface discovery increments recorded; Programme D semantic and profile
  review increments developed.
- **2026-12-16** — Programmes D01–D09 and E08 review increments integrated
  (`62eb4d5`, `a5360a2`, PR #137 `f91799e`); D01 normative terminology review
  layer recorded (`requirements/draft-increment-01/normative-terminology-review-2026-12-16.json`).
- **2026-12-17** — CI model consolidated to single verification on push to
  main (`291a647`); community surfaces, counter fixture parity and interop
  campaign naming fixes (`7647534b`, issues #138–#140); portability/encoding
  and compiler-fallback fix waves (`5b58976`, `d42c11b`); Apache-2.0 SPDX
  header added to the standalone review workflow (`4240dbc`).