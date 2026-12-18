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
The owner has since authorized the release act for an engineering /
conformance candidate version only; that authorization records no admission,
clearance, certification or production claim. See
[governance/production-qualification.md](../governance/production-qualification.md)
for the measured release surface.
