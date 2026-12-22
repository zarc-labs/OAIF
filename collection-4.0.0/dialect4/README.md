# Independent OAIF 4.0.0 offline authoring dialect

This development increment is a **separate grammar**, not a version-number substitution on the 3.0 parser. It has a published structural schema, independent semantic checker, explicit subset projection, two local data representations, generated Python and ECMAScript authoring SDK artifacts, and an executable 4.0 pure calculation contract.

## Semantics

- A document identifies format, global identity, revision and purpose, and defines named types and interactions. Closed keys; no implicit defaults in this dialect.
- Types: exact rational/unsigned integer strings, booleans, bounded UTF-8 text, bounded lowercase hex octets, symbolic enums with distinct codes, bounded lists, closed records (explicit required/optional presence), and tagged choices. A bounded type graph must be acyclic.
- Numeric bounds use exact rationals with canonical reduced strings; units are labels, not evidence of physical interpretation or dimensional equivalence.
- Observation and notification members carry a typed value; calculation members declare a request, result and named errors. The model has no device, transport or remote execution authority.
- The explicit projection admits the precise declaration subset present in the 25 collection documents and refuses unknown legacy keys, profiles, facets, write operations and other unsupported constructs. Projection proves representation only, not equality of application-specific semantic profiles or independently qualified bindings.
- JSON preserves exact representation. The local CSV table convention uses sorted struct field headers, a JSON value in each present cell, and a blank cell for absence; it is not a claim of compatibility with third-party automotive measurement formats.
- Python SDK generates TypedDict and type aliases; tagged choices remain dictionary representations pending a richer emitter. JavaScript SDK exports the declaration, interaction lookup and an independent offline exact-value checker using BigInt arithmetic. The Python representation aliases require the semantic checker; JavaScript performs value checking against the emitted declaration. Neither implements network transport.
- The independent study contract exposes four local arithmetic calculations through the 4.0 public request/result checker, reusing the existing tested computation functions. The prior cooperative action is not silently projected.

## Commands

```sh
python collection-4.0.0/dialect4/cli.py project collection-4.0.0/contracts/vehicle_domain_01.json
python collection-4.0.0/dialect4/cli.py validate collection-4.0.0/dialect4/study-contract.json
python collection-4.0.0/dialect4/cli.py python-sdk collection-4.0.0/dialect4/study-contract.json
python collection-4.0.0/dialect4/cli.py javascript-sdk collection-4.0.0/dialect4/study-contract.json
python collection-4.0.0/dialect4/test_dialect4.py
```

The tests require the existing JSON Schema dependency and Node, and exercise the whole 410-member projected declaration collection. Still pending: additional datatype/interaction/profile semantics, independent binding proofs, target-specific SDKs, full application behavioral completeness and externally reviewed standard mappings. Nothing in this increment grants release or qualification.

## Materialized collection

`contracts/` contains the exact 25 projected native 4.0.0 declarations, indexed by `collection-index.json`. Regenerate with `python collection-4.0.0/dialect4/generate_collection.py`; verify byte-for-byte agreement with `--check`. They are an explicit structural projection, not a normative release or application behavior proof.
