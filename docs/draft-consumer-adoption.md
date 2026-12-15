# Review-only consumer handoff and migration sequence

Both downstream repositories currently pin the same original synthetic
candidate. The recorded consumer adoption review checks remote source
equality at the pinned revisions. Reproduce existing parity locally:

    python -m governance.build_consumer_handoff --commit <OAIF-commit> --zarc ../ZARC --studio ../ZARC-Studio

A consolidated successful OAIF review run now produces a proposed draft
handoff JSON binding the exact OAIF commit, registry, contracts and draft
archive digest. It does not update either product or supersede the
original candidate pins. Use it as review input for adapters and offline
compatibility experiments. The artifact status is
PROPOSED_REVIEW_HANDOFF_NOT_CONSUMED.

1. Independently review semantics, representation and rights for each selected contract.
2. Develop product-specific read-only adapters against the proposed handoff.
3. Exercise matching, incompatible and rollback cases in each product using the same pinned bytes.
4. Retain product authority until an explicitly authorized immutable OAIF release and verified consumer cutover.
5. Record exact three-repository revisions and actual execution evidence.

No product runtime compatibility, normative contract admission or
publication is established by this metadata.
