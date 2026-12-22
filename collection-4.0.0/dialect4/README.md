# Independent OAIF 4.0.0 offline authoring dialect

This development increment is a **separate grammar**, not a version-number substitution on the 3.0 parser. It has a published structural schema, independent semantic checker, explicit subset projection, four local data representations, generated Python and ECMAScript authoring SDK artifacts, and an executable 4.0 offline study contract with calculations, a cooperative action and a finite sample series.

## Semantics

- A document identifies format, global identity, revision and purpose, and defines named types and interactions. Closed keys; no implicit defaults in this dialect.
- Types: exact rational/signed and unsigned integer strings, booleans, bounded UTF-8 text, bounded lowercase hex octets, symbolic enums with distinct codes, bounded lists, fixed arrays, nullable types, bounded maps, closed records (explicit required/optional presence), and tagged choices. A bounded type graph must be acyclic.
- Optional `min_length` on text and lists declares a lower bound (UTF-8 bytes for text, elements for lists). When absent no positive minimum is imposed. The semantic model rejects a minimum above the declared upper limit. Python model and generated ECMAScript checker apply the same bound; Python/Rust type representations alone do not enforce it. This provides a bounded representation for ordinary engineering fields. It does not establish equivalence to external schemas using character counts; identifier syntax and collection uniqueness are addressed in the section below, as a disclosed narrowing rather than a language equality.
- Optional `min_chars` and `max_chars` on text specify Unicode code-point counts independently of the UTF-8 byte limit. They are not UTF-16 code-unit counts or grapheme counts. The model rejects contradictory byte and character bounds, and portable corpus construction generates a valid witness for combined bounds. The semantic model and generated ECMAScript value checker agree on these counts. Identifier syntax, list uniqueness and unbounded external schema cardinalities are addressed below; those cardinalities remain representational and their agreed upper bounds stay open.
- Numeric bounds use exact rationals with canonical reduced strings; units are labels, not evidence of physical interpretation or dimensional equivalence.
- Observation and notification members carry a typed value; calculation members declare a request, result and named errors. Local actions declare goal, typed feedback and terminal result/error with the cooperative_study_v1 lifecycle. Sample series declare typed samples and a finite capacity, insertion order and refusal-on-full semantics. The model has no device, transport or remote execution authority.
- The explicit projection admits the precise declaration subset present in the 25 collection documents and refuses unknown legacy keys, profiles, facets, write operations and other unsupported constructs. Projection proves representation only, not equality of application-specific semantic profiles or independently qualified bindings.
- JSON preserves exact representation. The local CSV table convention uses sorted struct field headers, a JSON value in each present cell, and a blank cell for absence; it is not a claim of compatibility with third-party automotive measurement formats.
- Python SDK generates TypedDict and type aliases; tagged choices remain dictionary representations pending a richer emitter. JavaScript SDK exports the declaration, interaction lookup and an independent offline exact-value checker using BigInt arithmetic. Rust SDK generation emits dependency-free structs, enums, aliases and interaction descriptors and is compiled by the regression suite. Python and Rust representations require the semantic checker; JavaScript performs value checking against the emitted declaration. None implements network transport.
- The independent study contract declares four arithmetic calculation interfaces and a cooperative action. Their non-normative test providers reside in `../test_fixtures/dialect4/`; the authoring checker does not execute them.

## Engineering identifier syntax

`syntax-classes.json` is a closed vocabulary of 26 identifier-syntax classes over 9 named character alphabets, measured from the twelve ordinary engineering document schemas in the ZARC and ZARC-Studio repositories and pinned there by Git blob SHA. A text type declares `syntax` to resolve one class; the model refuses an unknown class name, and the generated ECMAScript checker enforces the same shape.

The classes declare **shape**, not length. Every measured source pattern is unbounded, so each class is a deliberate narrowing rather than a language equality. Soundness — a class never admits a value the source pattern refuses — is proved over 91,000 generated witnesses; completeness holds within the declared per-part caps over 18,200 constructed witnesses; and a value that exceeds the declared cap is shown to be regex-valid and class-refused, so the narrowing is disclosed instead of hidden. `component_id` and `interface_id` are proved exhaustively over all 1,000 witnesses each. A perturbation control widens one alphabet and requires the comparison to catch the widened value, so the instrument can fail; it found a real defect during authoring, namely a segmented path matcher that admitted a trailing separator the source pattern refuses, and `test_segmented_paths_refuse_a_trailing_separator` pins the fix.

Optional `unique` on a list refuses repeated canonical element representations. None of the 25 measured `uniqueItems` arrays declares an upper bound (`maxItems`), and 16 declare `minItems: 1`, so uniqueness is declared on the variable-length list form only; the fixed-length array form does not carry it.

`engineering-contract.json` is a hand-authored independent declaration, not a projection, covering all 26 classes, the measured sensitivity enum and six unique collections. Its corpus `engineering-conformance-corpus.jsonl` carries 64 accept/reject cases: 26 syntax refusals that are each class-specific rather than generic, and 6 duplicate refusals. `test_engineering.py` replays the whole corpus through the generated ECMAScript module and requires agreement.

`engineering-document-mapping.json` is the complete field-level mapping: 297 field paths across the 12 source schemas, each recording its source constraint, a syntax disposition, a bound disposition and an explicit `agreed_bound`. Array elements are recorded as their own field paths, so an element constraint such as `design:/designs[]/interface_ids[]` carries its pattern separately from the `uniqueItems` array that contains it. 51 text fields and 29 list fields are unbounded in the source and 127 fields carry no constraint at all. Of the 25 measured `uniqueItems` collections only 3 have a pattern-constrained element (`interface_ids`, `derived_from`, `depends_on`); the other 22 place no pattern on their elements. That includes 11 of the 12 collections whose field name ends in `_ids`, so the suffix is a naming convention in this source and not a constraint — imposing identifier syntax on those 11 would be an undeclared narrowing, and is not done. **No agreed upper bound is invented** — every one is recorded as `OPEN` for an owner or standards decision.

Regenerate the two measured artifacts with `python collection-4.0.0/generate_engineering.py --zarc-root <ZARC checkout> --studio-root <Studio checkout>`, and add `--check` to detect drift. That lane is not portable: it needs the source schemas, which live outside this repository. The committed artifacts are therefore the deliverable, their recording is pinned by blob SHA, and `test_layout.py` and `test_engineering.py` re-derive the census from those artifacts rather than re-measuring the sources.

## Commands

The independent collection checks run from the repository root with `python collection-4.0.0/run_checks.py --portable` and require no legacy validator. They already require the existing JSON Schema dependency, Node and Rust; the engineering ECMAScript mirror gate introduces no new dependency. The full candidate checks also retain legacy source regression checks and require the separately pinned reference checkout (`--oaif-root`). The commands below target this dialect directly. The format identifier is `oaif/4.0.0`; contract revisions are separate metadata and must not be used to select the parser.

```sh
python collection-4.0.0/dialect4/cli.py --version
python collection-4.0.0/dialect4/cli.py project collection-4.0.0/contracts/vehicle_domain_01.json
python collection-4.0.0/dialect4/cli.py validate collection-4.0.0/dialect4/study-contract.json
python collection-4.0.0/dialect4/cli.py python-sdk collection-4.0.0/dialect4/study-contract.json
python collection-4.0.0/dialect4/cli.py javascript-sdk collection-4.0.0/dialect4/study-contract.json
python collection-4.0.0/dialect4/cli.py rust-sdk collection-4.0.0/dialect4/study-contract.json
python collection-4.0.0/dialect4/cli.py conformance collection-4.0.0/dialect4/study-contract.json
python collection-4.0.0/dialect4/test_dialect4.py
```

The tests require the existing JSON Schema dependency, Node and Rust, and exercise the whole 410-member projected declaration collection. `conformance-corpus.jsonl` is a deterministic, portable set of accept/reject value cases for every role in the independent study contract, including declared errors; regenerate or verify it with `generate_conformance.py`, which also covers the engineering identifier contract. The `conformance` command also exports the corpus for any of the 25 independent projected contracts; the regression checks 820 value cases across them, plus 34 study cases and 64 engineering identifier cases. The 820-member and study pins are fixed by `check_contracts.py` and are unchanged. Virtual simulation labs consume these declarative cases externally. OAIF defines interfaces and contracts; it does not implement a simulator, vehicle runtime, or device control. The local study code is a reference test fixture only, not a normative implementation. Still pending: additional datatype/interaction/profile semantics, independently reviewed standard mappings, agreed upper bounds for the unbounded engineering source formats, and external interoperability evidence. Nothing in this increment grants release or qualification.

## Materialized collection

`contracts/` contains the exact 25 projected native 4.0.0 declarations, indexed by `collection-index.json`. Regenerate with `python collection-4.0.0/dialect4/generate_collection.py`; verify byte-for-byte agreement with `--check`. They are an explicit structural projection, not a normative release or application behavior proof.

## Cooperative studies, sample series and additional file representations

The `../test_fixtures/dialect4/behavior.py` reference fixture exercises the declared independent 4.0 action with caller-driven steps and typed feedback. Start only from idle; terminal success, failure and cancellation are distinct; result is exposed only on success; terminal reset returns to idle. The finite sample series accepts typed synthetic records in insertion order, returns paged immutable-by-copy views, refuses overflow and append after close, and reports the end condition explicitly. No scheduling or transport guarantee is implied.

`file_formats.py` provides an OAIF-local XML tree and JSON-lines representation alongside JSON and CSV. XML represents exact string values without numeric conversion; JSON-lines preserves one declared value per line. These are local representation adapters, not external standard or OEM binding claims.

Run `python collection-4.0.0/dialect4/test_behavior.py` to verify lifecycle, series, extended types, file codecs and SDK evidence.
