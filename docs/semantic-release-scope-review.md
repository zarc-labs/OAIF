# Semantic artifact scope — 1.0.0 release preparation

Status REVIEW ONLY / BLOCKED. The historical experimental candidate and
governance.release_readiness preflight remain unchanged. This inventory
adds a prospective, revision-bound scope review for the current semantic
material, not a production package or an admission engine.

There are 28 distinct review artifact paths: 22 registry-referenced
specifications, vectors, schemas and IDL files, and six unregistered review
catalogues, plus four registry, index, policy and admission anchors.
Shared source paths are listed once with every referring profile.
Every artifact has rights clearance NOT_RECORDED, license conclusion
NOASSERTION and normative admission false. No license grant or third-party
rights are inferred from a path, prior publication, code or test result.
This is not a full production SBOM or approval to redistribute.
Implementations, dependencies, generated bindings, notices and production
packaging require separate scope and review.

The standalone Python test checks exact committed source bytes at the
reference and candidate revisions, Git blob identities, complete registry
and review-model coverage, and the existing blocked release preflight.
Run python -m unittest discover -s tests -p test_semantic_release_scope.py.
The scope and pin syntax were reconciled using retrieved GitHub metadata;
the exact-checkout test remains NOT RUN.

Current authority remains ZARC. No contract-rights clearance, normative
registry entry, product pin or publication authorization changes. Measured
2026-12-18 at the revision of the 1.0.0 version declaration: `gh api
repos/zarc-labs/OAIF/releases` lists 0 releases and `git ls-remote --tags
origin` lists 11 non-version `archive/2026-12-18/**` work-in-progress rescue
refs, so no version tag or GitHub Release existed at that measurement either.
The owner then authorized the release act, scoped to an engineering /
conformance candidate version only, and that act has since been executed:
re-measured afterwards, `gh api repos/zarc-labs/OAIF/releases` lists **1**
release (`488208468`, 7 unsigned assets staged by the non-publishing
draft-checklist workflow; flagged `prerelease: true` when records 004 and 005
measured it and `prerelease: false` at the 2026-12-18T22:21Z re-measurement, the
platform flag having been cleared at 20:51:04Z) and the
release-shaped tag filter resolves **`v1.0.0`** (tag object
`3ddcf0054d429db7dd034725ee8e94c7d607147b`) at
`234a1cda7b0d42c626701588124e78bac6c4bc66`. Neither the authorization nor the
execution records any admission, clearance, certification or production claim,
and this scope review's own `REVIEW_ONLY / BLOCKED` status is unchanged by them:
the attached artifacts stay non-normative and unsigned, and the platform's
pre-release label is a listing flag rather than an assurance state. See
[governance/production-qualification.md](../governance/production-qualification.md)
for the measured release surface and
[governance/decision-records/2026-12-18-004-release-act-execution.md](../governance/decision-records/2026-12-18-004-release-act-execution.md)
for the execution evidence.
