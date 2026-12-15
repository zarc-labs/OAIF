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

The draft resource measurement and diagnostic correlation proposals use the distinctions observed in selected host, runtime-memory and diagnostic source files. They are original portable proposals, not byte-compatible product contracts. Exact adapter semantics and actual runtime caller qualification remain pending.
