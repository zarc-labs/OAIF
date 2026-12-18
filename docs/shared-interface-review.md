# Downstream shared interface review increment

The latest static source-anchor increment reconciles the historical shared
record index with the pinned ZARC and Studio trees in the 15 December
discovery. It records exact blob identities for declared producer/consumer
or test paths, and literal reference lines for three selected source/test
files. The two moved simulation source paths are identified, and the absent
Studio test reference is replaced by a verified alternative test anchor,
not asserted to be the original file. Vendor copies are compared with the
current upstream blob identity. Candidate dispositions are preliminary.

Reproduce with local Git clones using
`python -m governance.verify_shared_record_anchors --zarc ../ZARC --studio ../ZARC-Studio`.
This requires the pinned commits. No runtime execution, exhaustive caller
analysis or rights clearance is inferred. The 22 ad-hoc record families
remain review inputs; product-specific material stays product-owned until
semantics, callers, portability and rights are individually resolved.

**Cross-repo execution status: `CROSS_REPO_EXECUTION: NOT_PERFORMED_IN_CI`.**
The command above is a local, reviewer-run procedure only. CI checks out this
repository alone, so `../ZARC` and `../ZARC-Studio` do not exist there, and no
committed evidence in this tree attests to a run against those pins: the
consumption-pin manifest records `NOT_VERIFIED_SIBLING_ABSENT` in that case (see
`tests/test_consumption_pin_manifest.py`) and `docs/draft-conformance-guide.md`
states the blocking scope. Blob identities quoted here are therefore *declared*
upstream identities that CI has never resolved, and nothing in this document
establishes independent or cross-repository verification. Evidence required to
close this: a CI job with authenticated checkouts of both sibling trees at the
pinned commits, the verifier's JSON report published as an artifact, and its
digest recorded beside the manifest entry it supports.

The draft resource measurement and diagnostic correlation proposals use the distinctions observed in selected host, runtime-memory and diagnostic source files. They are original portable proposals, not byte-compatible product contracts. Exact adapter semantics and actual runtime caller qualification remain pending.
