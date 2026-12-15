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

Current authority remains ZARC. No tag, release, rights clearance,
normative registry entry, product pin or publication authorization changes.
