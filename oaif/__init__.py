"""OAIF candidate reference authoring checker, not a runtime.

Two version categories are declared here as two constants, because they answer two different
questions and a release bump must be able to move one without moving the other. ``__version__`` is
the release category: which candidate of this repository is packaged, frozen and announced.
``GRAMMAR_IDENTITY`` is the interface grammar category: which dialect of the namespace token
``oaif.<kind>/<identity>`` this implementation emits and refuses, which is also what a schema
``$id`` major segment and an emitted ``profile_version`` carry. A patch release speaks the grammar
it shipped with, so the two values agree at a grammar boundary and diverge everywhere else; they are
written separately so that no reader, and no gate, can mistake one for a derived form of the other.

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

# Interface grammar identity, declared exactly once. Every ``oaif.<kind>/<identity>`` format token,
# every schema ``$id`` major segment and every ``profile_version`` in this candidate reads this
# constant or a name bound from it; none of them reads ``__version__``. A site that does is coupling
# the grammar to a release and the version-authority suite refuses it.
GRAMMAR_IDENTITY = "4.0.0"
# The bare-major form the grammar identity is written in when a surface carries a major rather than
# a full dialect: a schema ``$id`` segment, and the format value of a record addressed by major.
GRAMMAR_MAJOR = GRAMMAR_IDENTITY.split(".")[0]
