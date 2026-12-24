# OAIF canonical representation conformance corpus

Status: PROPOSED / REVIEW ONLY / NON-NORMATIVE. Nothing in this directory is approved,
admitted, qualified or certified. No rights, trademark, conformance label or release
authorization is implied by its presence, and no reviewer, actor or decision date is
recorded here.

## What this is

A language-neutral set of derivation vectors under `conformance/vectors/`, one JSON document per
vector, for the canonical JSON representation OAIF declares in
[core specification §2](../specification/core.md). Each vector gives an input
document and the exact bytes this representation produces for it, plus the SHA-256 of
those bytes. A team implementing OAIF in Go, Rust, Java or C can score its own
canonicaliser against these vectors without adopting this repository, without installing
the verification requirements, and without reading a line of Python: the vectors are plain
JSON and the only thing a consumer needs is a JSON reader and SHA-256.

`tests/test_conformance_vectors.py` proves this by reading the whole corpus in an
interpreter with the `oaif` package blocked.

## What this is not

- Not a qualification, a conformance certificate, an approval or an admission decision.
- Not evidence that any implementation is correct in general: it covers the canonical
  representation of a document, and nothing about validation semantics, binding behaviour
  or runtime capability.
- Not a claim of RFC 8785 (JCS) compatibility. This is a declared OAIF representation
  profile; it differs from JCS in what it refuses and in how it escapes.
- Not a substitute for the specification. Where a vector and the normative text disagree,
  that is a defect to resolve, not a tie-breaker.
- Not complete: 35 vectors exercise the 6 stated rules, and 3 of the 106 statements
  (`OAIF2-003`, `OAIF2-050`, `OAIF2-068`) are the ones those vectors name; the remaining 103 statements
  name no canonicalisation vector at all. `conformance/vector-statement-map.json` records the relation
  per rule and per vector, and `tests/test_conformance_vectors.py` re-derives every figure in this
  bullet. They are not a fuzz corpus and they
  do not enumerate every input the reference checker refuses.
- Not the Technology Compatibility Kit, and not a rival to it. This corpus pins the
  canonical representation of a document and needs no implementation to exist; the kit under tck/
  pins one executable case per mission section 18 activity and carries a qualification
  ladder. Neither pass implies the other. The kit and its ladder are described in `oaif/tck.py`.

## The rules the vectors pin

| Rule | Meaning |
| --- | --- |
| `object-keys-sorted-by-code-point` | Object keys are emitted in ascending Unicode code point order, at every depth. No locale collation, no case folding. |
| `compact-separators-no-insignificant-whitespace` | `,` and `:` with no surrounding space, no line breaks, no indentation. |
| `utf8-no-ascii-escaping-beyond-json-required` | Text is UTF-8. Only the characters JSON itself requires are escaped: `"` and `\`, plus the C0 controls. Everything else, including non-ASCII, U+007F and the HTML-significant characters, is emitted raw. |
| `array-order-preserved` | Array element order is data and is never sorted. |
| `digest-input-has-no-trailing-newline` | The bytes hashed are the canonical bytes exactly, with no appended LF. |
| `sha256-lowercase-hex` | The digest is lowercase hexadecimal SHA-256. |

The escaping row is the one a second implementation is most likely to get wrong.
Go's `encoding/json` HTML-escapes by default, rewriting U+003C, U+003E and U+0026 as their
six-character Unicode escape forms: a reverse solidus, a lower-case `u`, then `003c`, `003e` or
`0026`. A Go canonicaliser using the default encoder therefore emits different bytes, and so a
different digest, for any contract containing one of them. `specification/core.md` §2 names them:
U+007F, U+2028, U+2029, `<`, `>` and `&` are emitted as raw UTF-8, and an implementation
MUST NOT apply HTML-safe escaping or escape the two line separators. These vectors are the
executable record of that normative stance. Vectors `OAIF-CAN-005` through `OAIF-CAN-009`
and `OAIF-CAN-013` pin it.

The reading pipeline an ACCEPT vector assumes, in order: strict JSON or restricted-YAML read
that rejects duplicate names, non-integer number tokens, nonstandard constants, integer tokens
beyond 2^53-1, lone surrogates, a byte order mark, non-UTF-8 input and excess nesting; then the
tree limits; then the six rules above.

## How to use it

1. Read `manifest.json`. It lists every vector with its file path, byte length and SHA-256, so
   the corpus itself is byte-identifiable; compare those digests before trusting anything else.
2. For each vector, take `input`. Mode `inline_text` is the exact document text; `inline_hex` is
   the exact document bytes as hexadecimal; `tracked_file` names a file in this repository with
   its `source_sha256` so you can fetch just that file.
3. Produce the canonical bytes with your implementation.
4. Compare, in this order: the byte string (`expected.canonical_hex`), then its length, then the
   SHA-256 (`expected.sha256`). A digest match with a byte mismatch means your ordering rule
   differs somewhere the digest hides it, so compare bytes first.
5. For a `REFUSE` vector, confirm your implementation rejects the input. The recorded
   `reference_message` is what this checker says, in this wording; it is informational. The
   requirement is refusal, not an identical error string.
6. Vectors whose `reader` is `restricted-yaml` need the restricted YAML subset to read the input
   document. An implementation that only reads RFC 8259 JSON may skip those two knowingly; the
   canonicalisation they assert is the same, and the JSON-reader vectors cover it.

## Reproducing the expected values

Nothing in this repository writes the corpus. The 35 vector documents and `manifest.json` are
authored inputs, and the interesting part of each one — which input to exercise, and what the
vector is called — is deliberately chosen by a person. What is mechanical is an `ACCEPT` vector's
`expected` block and the byte form of every corpus file, and both are executed rather than
described:

- `tests/test_conformance_vectors.py::test_every_accept_vector_regenerates_to_its_pinned_digest`
  reads each vector's own `input`, passes it through the reference reader and canonicaliser, and
  fails unless the result is byte-identical to `expected.canonical_hex`, hashes to
  `expected.sha256` and measures `expected.octets`. A hand-computed or stale expected value fails
  the suite. The module writes no files, so what is forced is refusal, not rewriting.
- `test_conformance_corpus_ships_only_plain_json_documents` requires each corpus document's own
  bytes to equal its canonical form plus one LF, so a corpus file is written in the representation
  it exists to specify and re-emitting it through any conformant canonicaliser reproduces it.
  `manifest.json`'s `digest_input` records the same convention: one LF delimits the file, and the
  digest input is those bytes without it.

`python -m oaif normalize CONTRACT` is the CLI's canonicaliser for **contract documents**, and it
is not a corpus regeneration command. `oaif/__main__.py` validates its argument as an interface
contract before emitting anything, so pointed at a vector file it exits 2 with
`OAIF validation refused: $: 'description' is a required property`. Use the test module above to
reproduce an expected value; use `normalize` to canonicalise a contract you are about to cite as a
vector's `tracked_file` input.

## Layout

- `manifest.json` — corpus identity: profile, rules, disclaimer, per-vector digests, counts.
- `vectors/OAIF-CAN-0nn.json` — inputs the representation must reproduce exactly.
- `vectors/OAIF-REF-0nn.json` — inputs the reading profile must refuse.
