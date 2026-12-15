# Semantic metamodel discovery index — review increment

Status REVIEW ONLY. This is a conservative common discovery layer, not a
universal wire schema, native ABI, normative registry or compatibility
proof. Refs #56–60 and #92; source 0741c52b534628dc2db5bd291031c0db177e5a1f.

The index links all 13 registered draft profiles, six unregistered
model catalogues and 24 operation-specific outcome mappings.
Symbols are qualified by model and space: types, units, quantities, floating
formats, rounding modes and operations are not interchangeable. Synthetic
dependency examples are not registered interfaces and cannot be profile
relation targets. Every relationship returns NOT_PROVEN for compatibility.
The original registry metadata and checks are preserved; profile limitations
are explicit. Every outcome operation has one review owner for navigation,
not new contract authority. Seven registry/model files are Git-blob pinned;
the existing registry supplies specification/vector references, not new
individual byte pins for those files. Pins do not establish rights or authenticity.

The compiler rejects missing or duplicate profile mappings, unknown or
synthetic references, malformed family inventories, unclassified operation
mappings and changes to review-only status. It returns isolated snapshots.
Specialized compilers still validate domain semantics; this index does not
replace them or independently prove explanatory relationships. The standalone
test verifies actual blob identities and computes SHA-256; a Python check
compares committed bytes. 227 isolated JavaScript campaign cases passed
against retrieved parsed source models. Exact byte verification and new
checkout CI remain required.

## Consumer semantic closure boundaries

The ZARC #1301 candidate c862d4c5dcd3abfe755fa63a966c1307f5e3bf22
uses service_descriptor.c blob 07321cc701d9dd379d3b38e158a90968e2ac00ee
and interop_profile.c blob 0f02b37631ae62a925125df318f0f6cd67e88a5c.
OAIF governed_service.py blob 91380c05c4fdbf38c546af71269ae8070ef72b8a
and negotiated.py blob a38568ac3cfc23d6eda9efc646988c120a12ee16
remain separate draft implementations. Native expiry dispositions and
refusal accounting can change state, and native preconditions apply
only to READY. No blanket translation to immutable governed outcomes is
valid. A native provider binding is not two-endpoint exact digest negotiation;
roles and direction remain additional local gates. These incompatibilities
remain open for explicit, independently reviewed adapter design.

Run node conformance/check-semantic-index.mjs or standalone unittest
discovery. Existing contracts, product pins and approval gates are
unchanged. Universal production composition still requires normative schema
design, consumer verification and qualification. No release authorization
or admission follows from discovery.
