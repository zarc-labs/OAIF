# OAIF — Open Automotive Interface Framework

**Frozen clean-sheet design candidate · Review only**

Candidate release version: [VERSION](../VERSION).

This file is a pointer, not a second project README. GitHub's community-profile API resolves this
repository's readme key to `.github/README.md`, so the maturity state is restated here in the words
the authoritative file uses. [`README.md`](../README.md) at the repository root is the single
authority for what this revision is, what it claims and what it does not; if the two files ever
disagree, `README.md` is right and `tests/test_cli_surface.py` refuses the disagreement.

Start there for the repository map, the command surface and the qualification posture. Then:

| Record | Purpose |
| --- | --- |
| [Root README](../README.md) | The authoritative project statement and status line for this revision |
| [Controlled baseline](../governance/design-freeze.md) | What is frozen, what is not, and what remains for release |
| [Contract-only architecture boundary](../governance/contract-only-scope.md) | OAIF versus provider and external lab responsibilities |
| [Completion dashboard](../governance/completion-dashboard.md) | The derived per-obligation completion record |
| [Verification ledger](../governance/verification.md) | Dated hosted-run evidence for this candidate |
| [Collection and repository map](../collection/README.md) | Scope, folder responsibilities and remaining admission criteria |
| [Independent 4.0.0 dialect](../collection/dialect4/README.md) | Grammar, types, declared behavior and commands |
| [Implementation tracker](https://github.com/zarc-labs/OAIF/issues/448) | Open feature and release criteria |

## Verify locally

The commands this revision publishes are the ones `README.md` names. The independent contract-only
lane needs only `requirements.txt` and `python collection/dialect4/check_contracts.py`; the broader
development checks run through `python collection/run_checks.py --oaif-root <source-checkout>`, which
uses the exact OAIF main revision `ecc5732910b31f8d948769e92dbae208250ad9d4` because those source
declarations retain the 3.0.0 grammar before projection. Its package version, examples, specifications
and earlier test records must not be read as 4.0.0 conformance evidence. Domain-specific behavior,
native technology bindings, production SDKs and independent qualification are not complete.
