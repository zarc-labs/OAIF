# Representation limits (WP-06, §8's document-the-limits mandate)

Every limit below is tied to **the target that cannot express it**, in the shape the repository already
models. The 13 `sdk/*/manifest.json` records carry per-construct `mappings`, `losses` and `not_expressed`
tables with the columns `construct`, `declared_by`, `disclosed_loss`, `disposition` (`EXACT` / `LOSSY`)
and `target`; `sdk/C/manifest.json` is the reference instance. Measured across all 13: 105 `EXACT` and
55 `LOSSY` mapping rows, and four `not_expressed` limbs repeated 13 times each -- `profiles`, `facets`,
`extensions`, `description`. Reproduce:
`python -c "
import json,glob,collections
n=collections.Counter();d=collections.Counter()
for f in glob.glob('sdk/*/manifest.json'):
    m=json.load(open(f,encoding='utf-8'))
    for x in m['not_expressed']: n[x['limb']]+=1
    for x in m['mappings']: d[x['disposition']]+=1
print(dict(n)); print(dict(d))"`

This file applies that discipline to the two grammars and to the target languages and external standards
each grammar aims at. Dispositions are the same four tokens: `EXACT`, `LOSSY`, `NOT_EXPRESSED`,
`REFUSED`. `REFUSED` is used where the source constructs an value the target cannot hold and the tooling
stops rather than approximating -- which is the honest disposition and the one `project.py` actually
implements.

Nothing here certifies equivalence. Where a limit is unknown because a source document was never opened
in this environment, the row says so with the external-source marker rather than guessing.

## 1. Limits of dialect 3 as a representation of intent

| ID | Construct | Declared by | Target that cannot express it | Disposition | Disclosed loss |
| --- | --- | --- | --- | --- | --- |
| L-1 | `access: read` | every D3 property member (205/205) | dialect-4 declaration (`dialect4/schema.json`, no such key under any name) | `NOT_EXPRESSED` | The value is read as a gate (`collection/dialect4/project.py:48`) and then discarded. A D4 document is mute about writability; the boundary survives only as a refusal at projection time, so a D4-only consumer cannot see it |
| L-2 | `$defs/outcome` (12 values) | `$defs/member` `outcomes`, 1..12 unique | dialect 4 entirely | `NOT_EXPRESSED` | Structural fact S1: `outcomes` is absent from the `event` and `stream` branches, so the vocabulary is unreachable for the 205 event members even inside dialect 3. 0 of 25 contracts use it |
| L-3 | `facets.timing` / `.delivery` / `.distribution` / `.adaptation` / `.compute` / `.state` | `$defs/facets:697` | dialect 4; all 13 language SDKs | `NOT_EXPRESSED` | 13/13 manifests: "Facet fields rule timing, delivery, resource and trust obligations over a declaration. No language type expresses them." Projection refuses the key outright (`collection/dialect4/project.py:9`) |
| L-4 | `profiles` (19 values) | `:1499-1510` | dialect 4; all 13 SDKs | `NOT_EXPRESSED` | 13/13 manifests: "A profile is a declaration about deployment, not about a value type, so no target-language declaration holds it." |
| L-5 | `extensions` / `required_extensions` | `:1531-1552` | dialect 4; all 13 SDKs | `NOT_EXPRESSED` | 13/13 manifests: an unknown mandatory extension is refused by the checker before any SDK is generated, so no target ever sees one |
| L-6 | Member-level `unit` / `range` | `$defs/member` property/event/stream branches | dialect 4 (no unit or bounds field on an interaction) | `LOSSY` | Expressible only by introducing a named `number` type and pointing the interaction at it. `collection/dialect4/project.py:47` restricts an observation to `kind, type, access` + optional `description, availability`, so a member-level bound is `REFUSED`, not converted |
| L-7 | 12 declared scalar bases (`int8`…`uint64`, `float16`…`bfloat16`, `decimal`, `rational`) | `$defs/namedType` scalar branch | `PRIMITIVES` = 6 (`collection/dialect4/model.py:15`); D4 `number` admits 5 (bool excluded) | `REFUSED` | 9 of 14 bases have no D4 representation. `collection/dialect4/project.py:23` passes `base` through unvalidated and `collection/dialect4/model.py:282` refuses it with `unsupported representation`. Corpus uses 2 bases (`rational` 56, `uint64` 10), so the loss is latent, not observed -- which is precisely the accident-of-data condition §11 forbids resting on |
| L-8 | `tensor` with `layout: opaque` | `$defs/namedType` tensor branch | every target, including dialect 4 (no tensor form) | `REFUSED` | `oaif/contract.py:1048-1064` refuses an opaque layout outright because the contract profile gives a tensor no binding field. Consequence: **no** OAIF contract can declare a binding-defined tensor layout today; the capability is declared and unusable at the same time (OAIF-QA-002) |
| L-9 | `external` type + `$defs/artifactRef` (uri, version, sha256) | `$defs/namedType` external branch | dialect 4 (no key, no concept) | `NOT_EXPRESSED` | The only construct in either grammar that can name an external artifact with a digest is the one the newer grammar cannot state. This is why WP-08's manifest schema has to carry external normative references *outside* the contract grammar |
| L-10 | `stream` kind | `$defs/member` branch 5 | dialect 4 (`sample_series` is a bounded finite series, not an open stream) | `REFUSED` | `collection/dialect4/project.py:58` raises `unsupported legacy interaction`. 0 of 410 members use it, so no contract is currently stuck |
| L-11 | Digest hex case | `$defs/artifactRef.sha256` `^[0-9a-f]{64}$`; `conformance/manifest.json` rule `sha256-lowercase-hex` | any producer that emits uppercase | `LOSSY` | Not a normalisation but a refusal: an uppercase digest is invalid, so identity comparison across producers is case-significant. Recorded because a hash is data, and a grammar that treats it as a string without stating its case rule leaves the question open |
| L-12 | Type and member count ceilings (1..128 members, 0..128 types, 1..128 union variants, ≤32 extensions) | `interface.schema.json` `maxProperties` | dialect 4, which declares `minProperties: 1` on interactions and **no** maximum on any inventory | `NOT_EXPRESSED` | D3 caps inventory size; D4 caps none. A 200-member contract is D4-legal and D3-invalid, so a merge of two large contracts is refused asymmetrically |
| L-13 | Input census `MAX_BYTES` 1 MiB, `MAX_DEPTH` 48, `MAX_NODES` 50 000 | `oaif/contract.py:38-40` | dialect 4 `read_json` (`collection/dialect4/model.py:61-68`), which checks duplicate keys and nothing else | `NOT_EXPRESSED` | Only the type-graph depth ceiling (64) is shared. D4 has no byte, document-nesting or node-count bound |

## 2. Limits of dialect 4 as a representation of intent

| ID | Construct | Declared by | Target that cannot express it | Disposition | Disclosed loss |
| --- | --- | --- | --- | --- | --- |
| L-14 | `identity` lexical bound | `collection/dialect4/schema.json:9-12` (pattern only) | itself -- no `maxLength`, and `IDENT` (`collection/dialect4/model.py:26`) has no length term | `LOSSY` | Unbounded-length identities are legal, unlike D3's 240. A D4 identity can therefore be **inexpressible in D3**, so the projection is not closed under the reverse direction |
| L-15 | `revision` numeric bound | `collection/dialect4/schema.json:13-16` | itself -- components uncapped | `LOSSY` | `99999999999.0.0` is D4-valid, D3-invalid (D3 caps each component at 9 digits, the token at 32 chars) |
| L-16 | `unit` label grammar | `collection/dialect4/model.py:287` | itself | `LOSSY` | D4 admits prose: measured live, the unit `metres per second!` is accepted by `Contract` and refused by `check_unit` (`oaif/contract.py:675-686`). The projection *widens* a constraint, which is the one direction a "lossless projection" claim cannot cover |
| L-17 | `ACTION_STATES` / `ACTION_TRANSITIONS` | `collection/dialect4/model.py:17-24` | 0 of 25 contracts; no schema field | `NOT_EXPRESSED` | Declared in Python and consumed only by a test fixture (`collection/test_fixtures/dialect4/behavior.py:9,25`). The repository's only state machine appears in no normative declaration |
| L-18 | Syntax classes (26 classes, 9 alphabets) | `syntax-classes.json`, `SYNTAX_FORMAT = oaif.syntax-classes/4.0.0` | dialect 3; and the source schemas it measures | `NOT_EXPRESSED` | Its own `narrowing_policy.agreed_upper_bounds` is `OPEN` and `status` is `DRAFT_REPRESENTATIONAL`: "Every source pattern in this vocabulary declares a shape with no maximum length." So the classes bound shape but invent per-part caps, and every cap is a representational bound, not an agreed limit |
| L-19 | `min_chars` / `max_chars` | text branch; `collection/dialect4/model.py:268` | dialect 3; and external schemas that count UTF-16 code units | `NOT_EXPRESSED` | `collection/dialect4/README.md:10` states they are code-point counts, "not UTF-16 code-unit counts or grapheme counts", and `:9` disclaims "equivalence to external schemas using character counts" |
| L-20 | `unique` on a list | list branch | dialect 3; and the fixed-length `array` form in D4 itself | `NOT_EXPRESSED` | `collection/dialect4/README.md:24` measures the source side: of 25 `uniqueItems` arrays, **none** declares `maxItems` and 16 declare `minItems: 1`, so uniqueness is declared only on the variable-length form |
| L-21 | CSV local table convention | `file_formats.py`; `collection/dialect4/README.md:14` | third-party automotive measurement formats | `NOT_EXPRESSED` | `collection/dialect4/README.md:14` verbatim: it "is not a claim of compatibility with third-party automotive measurement formats". Sorted struct-field headers, one JSON value per present cell, blank for absence |
| L-22 | OAIF-local XML representation | `file_formats.py`; `collection/dialect4/README.md:57` | any external XML schema | `NOT_EXPRESSED` | "XML represents exact string values without numeric conversion" -- so it is not an XML Schema, not namespace-conformant and not substitutable for an OEM format |
| L-23 | Python SDK output | `sdk.py`; `collection/dialect4/README.md:15` | exactness without the checker | `LOSSY` | "Python and Rust representations require the semantic checker" -- the emitted TypedDicts do not enforce bounds |
| L-24 | Rust SDK output | `sdk.py` | dependency-free bounds enforcement | `LOSSY` | Emits "dependency-free structs, enums, aliases and interaction descriptors"; bounds are checked by `Contract`, not by the type |
| L-25 | ECMAScript SDK output | `sdk-js-runtime.mjs` | tagged-choice representation | `LOSSY` | Generated checker enforces the syntax classes and value bounds, but only against the emitted declaration, not the contract source |
| L-26 | Tagged choices in the Python SDK | `sdk.py`; `collection/dialect4/README.md:15` | a typed Python representation | `NOT_EXPRESSED` | `collection/dialect4/README.md:15`: "tagged choices remain dictionary representations pending a richer emitter" -- a named, self-declared limit |
| L-27 | Transport | every SDK and both grammars | any network binding | `NOT_EXPRESSED` | "None implements network transport" (`collection/dialect4/README.md:15`); "The model has no device, transport or remote execution authority" (`:12`) |

## 3. Limits against external authorities

Every row here is bounded by what was **not** opened in this environment. The rules for the markers are
in `SHARED-WAVE2.md`; no citation below is invented and no clause number is guessed.

| ID | Target | OAIF construct it cannot express | Marker | Acquisition owner |
| --- | --- | --- | --- | --- |
| L-28 | ITU-T SG21 SDV recommendation | the OAIF type algebra has no mapping to any recommendation data model in this tree | `NOT_OBTAINED` — source document not available in this environment | standards liaison role (W2-F platforms lane) |
| L-29 | GB 44495-2024 / GB 44496-2024 clause text | regional safety-domain field bounds cannot be checked against clause numbers nobody has read | `NOT_OBTAINED` — source document not available in this environment | regional liaison role. The repository already refuses to author a grammar on unopened national standards at `bindings/catalog.json:1761`; this file keeps that boundary |
| L-30 | CAAM atomic-service and device-abstraction catalogues (reported as 501 and 343 entries) | no contract can declare a service-catalogue identity that has no field and no verified count | `SECONDARY_ONLY` — known from the owner's directive text, not from the primary source | standards liaison role |
| L-31 | AUTOSAR CAPI 1.0 artifacts | `external`/`artifactRef` (L-9) is the only D3 shape that could cite one and D4 has no counterpart | `NOT_OBTAINED` — source document not available in this environment | platforms lane (W2-F) |
| L-32 | Eclipse S-CORE 1.x | as L-31; plus no verified version token | `NOT_OBTAINED` — source document not available in this environment | platforms lane (W2-F) |
| L-33 | COVESA VSS / VISS | VSS expresses signal trees with unit and datatype metadata; OAIF has no signal-tree construct and `unit` is lexical only (L-16, `oaif/contract.py:675-686` pins no UCUM registry) | `NOT_OBTAINED` — source document not available in this environment | attributes lane (W2-E) |
| L-34 | ISO 26262-8, ISO/SAE 21434 | no clause, work-product or integrity-level field exists in either grammar | `NOT_OBTAINED` — source document not available in this environment | authority lane (W2-A) |
| L-35 | UCUM edition and code set | `unit` is a lexical check only; `specification/core.md` §3 (via the comment at `oaif/contract.py:56-66`) states the edition and code set are "not pinned here" | `NOT_OBTAINED` — the pinned edition is a repository decision, not a document acquisition | attributes lane (W2-E) |

Two of these limits are already admitted by the repository in its own words and are quoted rather than
restated: `collection/dialect4/README.md:47` lists as still pending "additional datatype/interaction/profile
semantics, independently reviewed standard mappings, agreed upper bounds for the unbounded engineering
source formats, and external interoperability evidence. Nothing in this increment grants release or
qualification."

## 4. Limits of this file's own method

| ID | Limit | Basis |
| --- | --- | --- |
| L-36 | No row above is verified by CI on this branch | The dialect-4 grammar runs only under `.github/workflows/verify-collection-4.yml`, scoped to the `4.0.0` branch. Reproduce the citation-exposure figure: `grep -oE "model\.py:[0-9]+|project\.py:[0-9]+|schema\.json:[0-9]+|README\.md:[0-9]+|syntax-classes\.json|file_formats\.py|sdk-js-runtime\.mjs" grammar/representation-limits.md | wc -l` → **28** dialect-4 citations in this file, plus 1 spelled with its full collection/ prefix. All of them are `UNCHECKED-CITATION`: `tests/test_architecture_inventory.py:42-43` recognises only `oaif, schemas, tests, specification, governance, research, bindings, conformance, .github` as citation roots, so none of the 28 will ever be verified by the citation gate |
| L-37 | Dispositions are measured against the two *declared* grammars, not against a reference implementation of either | "Soundness of the projection" is a property of `project.py`, which is a hand-written subset emitter, not of a general D3→D4 transformation. There is no general transformation |
| L-38 | Counts of contract usage are counts of the shipped corpus | 0 structural uses of `facets` does not mean the construct is unusable; it means nobody has written one. The dispositions above distinguish `NOT_EXPRESSED` (no target field) from `REFUSED` (target stops) precisely so the two are not conflated |
| L-39 | The `losses`/`not_expressed` shape was copied, not its registry | `sdk/*/manifest.json` declares `format: oaif.sdk/4.0.0` and is machine-checked. This file is prose. There is no schema for a representation-limit table, and this lane does not create one (schemas/ holds exactly one owned file, WP-08's) |

## 5. Intended check, not implemented in this wave

`CHECK_NOT_IMPLEMENTED:` wave 3 should assert that every `L-*` row whose disposition is `LOSSY` or
`NOT_EXPRESSED` names a target that exists in the tree or carries one of the three external-source
markers, so a limit cannot be closed by quietly deleting its row. Assertion text for an existing
`OAIF2-*` row: `assertFalse([r for r in limits if r.disposition in {"LOSSY","NOT_EXPRESSED"}
and not (r.target_resolves_in_tree or r.marker in EXTERNAL_SOURCE_MARKERS)])`.
