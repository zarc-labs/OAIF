# Draft negotiated contract admission, revision 1.0.0

Contract draft.oaif.negotiated-admission/1. Review only. Endpoints declare a
contract ID and a list of supported exact revisions, each with a semantic
digest, representation identifiers, offered features and required features.
A revision is eligible only when its registry digest agrees on both sides,
a representation is shared, and every required feature is mutually offered.
Select the greatest numerical revision, then lexicographically first shared
representation. No implicit version conversion. A successful result owns
the selected contract, revision, digest, representation and feature set.
An externally supplied local registry must identify exact admitted
review validators; this proposal demonstrates only the observation-envelope
validator. Reject mismatched contract or revision, incompatible features,
unrecognized representation or digest, and invalid records. Negotiation
does not authenticate endpoints or grant actuation authority. No product
or production admission follows. The local demonstration uses parsed
values rather than a standardized transport.
