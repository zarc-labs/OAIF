"""OAIF candidate reference authoring checker, not a runtime.

Two version categories are declared here as two constants, because they answer two different
questions and a release bump must be able to move one without moving the other. ``__version__`` is
the release category: which candidate of this repository is packaged, frozen and announced.
``GRAMMAR_IDENTITY`` is the normative grammar category: which dialect of the namespace token
``oaif.<kind>/<identity>`` this implementation emits and refuses, which is also what a schema
``$id`` major segment and an emitted ``profile_version`` carry. A patch release speaks the grammar
it shipped with, so the two values agree at a grammar boundary and diverge everywhere else; they are
written separately so that no reader, and no gate, can mistake one for a derived form of the other.

A third category arrived on 2026-12-23 with owner decision G-1
(``governance/owner-decisions-2026-12-23.md``), recorded below as ``INTERFACE_GRAMMAR_IDENTITY``.

The release literal is generated from the repository's root ``VERSION`` file by
``tools/version_sync.py`` and is not edited independently. This module stays the packaged authority
because a root file cannot ship in the distribution: packaging pins exactly one package and the
release-artifact gate refuses a non-Python member inside it, so the runtime has nothing outside the
wheel to read. The grammar constant has no such generator: it changes in the commit that changes the
grammar, and the version-authority suite reports any identity site that disagrees with it.

See ``docs/versioning.md`` for the full category table, the bump procedure, and the limits of what
this declaration claims.
"""
__version__ = "4.0.0"

# Normative grammar identity, declared exactly once. Every ``oaif.<kind>/<identity>`` format token,
# every schema ``$id`` major segment and every ``profile_version`` in this candidate reads this
# constant or a name bound from it; none of them reads ``__version__``. A site that does is coupling
# the grammar to a release and the version-authority suite refuses it. Since owner decision G-1 it is
# also the sole claimant to the *bare* token ``oaif/<identity>``, which the dialect record language in
# ``collection-4.0.0/dialect4/schema.json`` declares for its own records.
GRAMMAR_IDENTITY = "4.0.0"
# The bare-major form the grammar identity is written in when a surface carries a major rather than
# a full dialect: a schema ``$id`` segment, and the format value of a record addressed by major.
GRAMMAR_MAJOR = GRAMMAR_IDENTITY.split(".")[0]
# The compatibility grammar's own bare identity, declared exactly once. Before owner decision G-1 the
# interface document grammar and the dialect record grammar both declared ``oaif/4.0.0`` at
# ``/properties/format`` while requiring disjoint keys, so no record in the repository conformed to
# both and the published ``schemas/interface.schema.json`` validated none of the 25 declarations in the
# corpus it is named after. G-1 split the tokens: the dialect language keeps ``oaif/4.0.0`` and is
# normative, and the interface language speaks ``oaif/3.0.0`` -- the value those 25 records, and that
# corpus's own ``manifest.json`` ``contract_dialect``, had already carried.
#
# This figure is deliberately NOT derived from ``GRAMMAR_IDENTITY``. It names bytes that are already
# published and already committed, so a grammar bump must not move it: a ``4.0.0``-to-``5.0.0`` change
# would otherwise relabel a compatibility grammar nobody re-validated, which is the conflation section
# 4 of the reconstruction directive forbids. It is not the release literal either, and a release bump
# must not move it. It reaches exactly two kinds of site: the ``/properties/format`` const of
# ``schemas/interface.schema.json``, and records that document validates -- the 25 under
# ``collection-4.0.0/contracts/``, the published examples, and the technology-compatibility fixtures
# written in the same language. No ``oaif.<kind>/`` qualified token may be composed from it, and the
# version-authority suite refuses one that is.
INTERFACE_GRAMMAR_IDENTITY = "3.0.0"
