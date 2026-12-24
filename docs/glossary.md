# Glossary

Terms of art as this repository actually uses them, each tied to the artifact that fixes its meaning.

Two boundaries on this page.

**It is an index, not the authority for every term it lists.**
`specification/interoperability.md:282` carries a normative Terminology section, and the root README
routes readers there. That section defines *binding*, *binding review record*, *campaign*, *candidate*,
*freeze*, *model artifact*, *observation*, *obligation*, *profile*, *qualified*, *settled verdict* and
*slice*, and for those twelve the specification section governs; this page points at them instead of
restating them, because a second definition is a second authority. What this page adds is the
vocabulary the specification section does not cover — the register, qualification and status words that
only appear in oaif/ code and governance/ records.

**It defines usage, not correctness.** Several terms below name a state the repository is in, and the
definition says who decides the state and what the state does not mean. A term's presence here is never
evidence of the thing it describes.

---

## contract

A single declaration of an observable interface: its named types, its members, the outcomes a member
can produce, the facets that bound it, and the profiles it declares. A contract is data, not code. Its
authoritative structure is `schemas/interface.schema.json`, its semantics are in
`specification/core.md`, and `specification/core.md:5` states the standing rule that "the reference
checker is not a substitute for the specification" — where the two disagree, admission is blocked until
the disagreement is resolved, rather than settled in the checker's favour.

A contract document carries `format`, `id`, `version` and `description` plus a non-empty `members`
dictionary (`specification/core.md:9-18`). Its `id` is a reverse-domain-style identifier in the
namespace the author controls; `specification/core.md:20` is explicit that "IDs are stable; a name or
version is not proof of identity without a trusted registry/manifest", and that description text is
neither executable nor a permission grant.

Two things a contract is not, both stated at `specification/core.md:17,20`: authoring status and approval
are separate evidence that the author does not self-declare, and extensions are informational unless the
same key is named in `required_extensions`.

## obligation

Defined normatively at `specification/interoperability.md:328-333`, in three senses the reader must
distinguish. The register sense — a row `OAIF2-nnn` in `specification/requirements.md` labelled
"Proposed obligation" and traced to named test evidence — is the one this glossary's remaining entries
depend on. 106 such rows exist, measured by `tests/test_traceability.py`, and every `def test_` in the
suite must be cited by name in one of them: re-measured 2026-12-23 at `446e1dd`, 1,011 defined, 1,011 cited, 0 uncited, 0 gaps (949 was the census before the F-6 fold and the RC-035/RC-033 gates).

The word's second sense is the RFC 2119 MUST/SHOULD statement (`specification/core.md:5`), and
`specification/core.md:5` qualifies even that: the terms "express **proposed** obligations … subject to
normative approval". An obligation in this repository is a claim awaiting admission, not an admitted
requirement.

## record class

One of the nine kinds of row the completion register may hold, declared in the order the mission
directive names them at `oaif/register.py:80-84`: `requirement`, `research_obligation`,
`interface_capability`, `technology_target`, `binding`, `language_sdk`, `review_finding`,
`verification_activity`, `qualification_obligation`. The class fixes which generator derives the row and
which evidence the overlay may attach to it; `oaif/register.py` treats a class in the register but not in
the tuple, or the reverse, as a refusal.

Measured distribution across the 477 rows at this tip: `technology_target` 120, `requirement` 106,
`research_obligation` 80, `binding` 73, `interface_capability` 35, `verification_activity` 20,
`qualification_obligation` 15, `review_finding` 15, `language_sdk` 13.

## register row

One entry of `governance/completion-register.json`, carrying the fifteen fields
`oaif/register.py:85-91` declares: `id`, `title`, `source`, `requirement_reference`,
`implementation_location`, `technology_target`, `implementation_status`, `integration_status`,
`verification_status`, `qualification_status`, `evidence`, `known_limitations`,
`remaining_dependencies`, `acceptance_criteria`, `next_action`.

A row is a statement about one obligation, target or activity at one revision. It is not a score and it
does not aggregate into one. The register publishes per-criterion counts, never a completion percentage;
`governance/completion-dashboard.md` is a rendering whose header says "a row moves only when the register
says it moves".

Two properties of the register's design are worth naming because they shape what a row can claim. It is
capped at `oaif/register.py:1641` (`PUBLICATION_LIMIT = 1_000_000`), a bound the register owns outright
since 2026-12-22 and no longer derived from the parser's `MAX_BYTES`, which a generation step enforces by
refusing to write (`oaif/register.py:1754`). And its default dispositions
are the *lowest* state, not a favourable one: `oaif/register.py:24-26` states that a row with no overlay
entry reads `NOT_IMPLEMENTED`/`NOT_RUN`, "so an omission shows up as unfinished work rather than as
silent credit".

## evidence level / qualification rung

The two names refer to one ladder: the seven ordered states at `oaif/register.py:148-152`,
`STRUCTURALLY_VALIDATED` → `SEMANTICALLY_VALIDATED` → `REFERENCE_IMPLEMENTATION_EXECUTED` →
`INDEPENDENT_IMPLEMENTATION_VERIFIED` → `NATIVE_TARGET_INTEROPERABILITY_VERIFIED` →
`PHYSICAL_HARDWARE_QUALIFIED` → `INDEPENDENTLY_APPROVED`. "Rung" is the word the kit and the research
records use; `evidence_level` is the field name.

The rung a row reaches never rises from a derived signal. `oaif/register.py:18-22`: it does not move
because a schema exists, a catalog names a target, a test is present or a build succeeded — "It moves
only where the overlay moves it", an overlay claim above the third rung must name the outside
implementation that reached it, and "a claim of independent verification from inside this repository is
refused outright". `oaif/register.py:153-155` names rungs four through seven `EXTERNAL_RUNGS` for that
reason.

`UNDECLARED` is an eighth reported value, not a rung: `oaif/register.py:156-158` measures a row with no
declared rung as `UNDECLARED` rather than omitting it, so an absent claim cannot quietly shrink the
denominator. Current distribution is in `docs/known-limitations.md` §3: 298 rows `UNDECLARED`, nothing
at any external rung.

## `NOT_RUN`, `NOT_RECORDED`, `BLOCKED_EXTERNAL`, `SOFTWARE_VERIFIED`, `PARTIALLY_VERIFIED`

These are five different kinds of "not yet", and conflating them overstates or understates the position.
Each belongs to one specific vocabulary; a token does not mean the same thing in two of them.

- **`NOT_RUN`** — the state was never exercised. In `oaif/qualification.py:29`
  `CAMPAIGN_STATES = ("PASS", "FAIL", "NOT_RUN", "PLANNED")` a campaign state, and `:31` groups
  `NOT_RUN` and `PLANNED` together as `PENDING_STATES`. In the register it is one of four permitted
  `qualification_status` values, and 476 of 477 rows hold it (475 of 476 at `b3ee4be`). It is also a
  `verification_status` value.
  It records that nothing happened, and claims nothing about the outcome.
- **`NOT_RECORDED`** — the honest-empty-field sentinel. `oaif/qualification.py:33` binds it to the name
  `NOT_RECORDED` and uses it wherever a qualification record would need a date, an identity, a timestamp
  or a retention term that no one has supplied (`:215-238`, `:486`, `:532`). It differs from `NOT_RUN` in
  kind: `NOT_RUN` says an activity did not happen, `NOT_RECORDED` says nobody wrote the value down.
  `oaif/qualification.py:193-194` enforces the difference by refusing a *recorded* identity that holds
  the `NOT_RECORDED` sentinel, and `:664` treats a `NOT_RECORDED` basis or approver timestamp as an
  unapproved record rather than a defaulted one. In `governance/release-gates.json` the same token is a
  gate state: `rights_clearance: NOT_RECORDED` means the decision has not been made, not that it was made
  and lost.
- **`BLOCKED_EXTERNAL`** — one of the four `qualification_status` values, meaning the state cannot be
  reached from inside this repository at all. It is not a failure and not a deferral; it names a
  dependency on an outside party. `governance/completion-register.json` has exactly 1 such row. The
  register's own rule about it is in `oaif/register.py:14-16`, quoting the mission directive: "An
  external blocker is not a successful implementation" — a row naming one is excluded from every count,
  and the gate refuses a row that claims an advanced state while also naming a blocker. Related tokens
  with narrower force are the five `external_blockers`: `EXTERNAL_SPECIFICATION_REQUIRED`,
  `LICENSING_AUTHORIZATION_REQUIRED`, `PHYSICAL_HARDWARE_REQUIRED`,
  `INDEPENDENT_ASSESSMENT_REQUIRED`, `OEM_OR_SUPPLIER_ACCESS_REQUIRED`.
- **`SOFTWARE_VERIFIED`** — an *ordinal* state in two different vocabularies, and the two do not agree on
  how many rows hold it. In `implementation_status` (`oaif/register.py:93-96`, ordered so "a later one
  claims strictly more") it is the fifth of six states, between `INTEGRATED` and
  `INDEPENDENTLY_VERIFIED`; 0 rows reach it. In `verification_status` it is the third of four, between
  `PARTIALLY_VERIFIED` and `INDEPENDENTLY_VERIFIED`; 106 of the 477 rows in `governance/completion-register.json` hold it, counted as `python -c "import json,collections;print(collections.Counter(r['verification_status'] for r in json.load(open('governance/completion-register.json',encoding='utf-8'))['rows'])['SOFTWARE_VERIFIED'])"`. Reading the token without naming
  the vocabulary therefore reports the wrong number. It means verified in software, on a host, by this
  repository's own tooling — never on hardware and never by someone else. `INDEPENDENTLY_VERIFIED` is
  the state above it in both vocabularies and holds 0 rows in both.
- **`PARTIALLY_VERIFIED`** — a `verification_status` state between `NOT_RUN` and `SOFTWARE_VERIFIED`: some
  declared behaviour was exercised and the rest was not. 179 rows hold it. The register's ordering makes
  the claim strictly weaker than `SOFTWARE_VERIFIED`, so a partial result is never rounded up. It
  carries no scope: which behaviour, and against what oracle, lives in the row's `evidence` field, not in
  the token.

## dialect

Which structural authority a document is written against — a format question, not a version question.
`specification/core.md:15` defines the `format` field as "Exactly `oaif/4.0.0`, identifies schema
dialect", and the token is a `const` in each schema.

Two dialects currently claim the same token, and no record is conformant to both — each schema closes
its root with `additionalProperties: false` while requiring a member the other never declares — and no
document names a
winner; `oaif/architecture.py:420-422` speaks of "two dialects carry these fields in the shipped
examples", and the condition is written up in `docs/known-limitations.md` §9 and §8. A reference-dialect
alias is resolved before facets are read (`oaif/architecture.py:443`), so the distinction is enforced in
code as well as recorded in prose.

Do not read *dialect* as a synonym for the register's `profile_version`, for the packaging version, or
for a language representation; the relationship between those identities is in the "digest pin" and
"technology mapping" entries below and in `CHANGELOG.md`.

## profile

Defined normatively at `specification/interoperability.md:334-343`. In short: a named specialization
declared in `schemas/profiles.json`, carrying required facets, a `critical_path` flag and optional
conflict or member-kind constraints. `specification/interoperability.md:336` states the same rule inside the profile definition —
"specialized requirements are additive profiles, not new languages" — and `specification/core.md:15` gives
the field its compact form: "core is implicit."

A profile adds obligations and never relaxes them. `specification/core.md:87` places a declared profile's
rules above the core specification in the precedence order and below the contract's own facets, and then
states that levels three through six "only add obligations", so a conflict between a profile rule and a
declared facet value "is a contradiction and is refused, never resolved by choosing a reading." A
composition that declares a profile it did not accumulate from its pins is refused, and a pin declaring a
profile the composition omits is not thereby excused.

The word also appears as `profile_version` in the catalog and the register (currently `4.0.0`), which is
a conformance-profile identity, and as the catalog's per-entry `profile` field (`json_u32`, `xml_u32`, …),
which names one narrow executable slice. Neither is the `schemas/profiles.json` sense, and the catalog's
own README says an entry's profile "carries exactly one read-only uint32 property or event".

## facet

An explicit, contract-scoped constraint group: timing, delivery, resources, trust, state, effect and
their bounds. Declared under `facets` (`specification/core.md:16`), required by profiles
(`specification/core.md:85`), and checked as cross-facet conflicts during semantic validation
(`specification/core.md:85`).

The scoping rule is a deliberate limit rather than an omission, and `specification/core.md:81` states it
in full: every facet group applies to the whole contract and to each of its members — one timing class,
one `deadline_ns`, one delivery reliability policy, one payload bound per contract — and a facet "MUST NOT
be narrowed or widened for an individual member". Members needing different guarantees are expressed by
declaring more contracts, each carrying the single guarantee set its members share. An implementation
"MUST NOT infer, from a member's kind or name, a guarantee the contract-scoped facet does not state".

Facets are also one of the four limbs every SDK tree reports as `not_expressed`, with the reason that
"Facet fields rule timing, delivery, resource and trust obligations over a declaration. No language type
expresses them" (`sdk/*/manifest.json`).

## outcome vocabulary

The twelve common outcome categories named at `specification/core.md:77`: `accepted`, `succeeded`,
`rejected`, `failed`, `cancelled`, `timeout`, `unavailable`, `invalid`, `unauthorized`, `stale`,
`unsupported`, `conflict`.

Their meaning is deliberately thin. The same sentence assigns the substance elsewhere: the wire code,
retries, correlation, cancellation races, deadline handling and result retrieval "must be specified by
the relevant binding", and "a successful transport response never implies domain success". An outcome
name in a contract is a declaration that a distinguishable result exists, not a description of how it is
carried or when it is produced.

Two adjacent rules give the vocabulary its teeth. `specification/core.md:77` puts `unsupported` in the
list, which is how an unimplemented member stays observable rather than silently absent. And
`specification/core.md:89` governs what a checker may conclude from one: "The refusal is the normative
result; the diagnostic is not" — the reference checker stops at the first rule it reaches, so two
conformant implementations may name different rules for one invalid document, and neither may report
success on a document the other refused.

## digest pin

A recorded SHA-256 over exact bytes, used as the identity of the thing those bytes describe.
`oaif/semantics.py:48` defines the shape: "the canonical SHA-256 digest pins the exact bytes of one
declaration". Digests appear at three different levels and each one binds only its own bytes: the freeze
manifest pins one `(path, size, sha256)` per tracked file (`governance/baseline-4.0.0.json`), the SDK
manifests pin generated artifacts and one round-trip payload, and the conformance corpus pins the exact
bytes a canonicalisation must produce.

A digest pin proves that bytes match. It proves nothing about what the bytes say.
`governance/evidence-retention.md` states the limit in its own terms — "A digest binds bytes, not
identity … the SHA-256 rows … authenticate what was written, never that a verdict was correct, reviewed or
approved" — and `specification/core.md:26` adds that "digests detect content changes but do not
authenticate signers". `tests/test_identifier_stability.py:13` records the case a digest cannot see: a
record re-pinned over a run that settled at an *earlier* commit.

The canonicalisation the digest runs over is itself a declared profile, not an external standard:
`specification/core.md:26` closes the section with "This is a declared OAIF representation profile, not a
claim of RFC 8785 compatibility", and pins the escape set, the code-point key ordering, the
no-normalization rule and the treatment of a trailing LF.

## carried verdict

A settled hosted CI run reused as the verdict citation for a change that did not alter what it verified.
The term is in use at `.github/pull_request_template.md:32`, which asks a documentation-only author to
"state which carried verdict is being reused, and why the pinned tree is unchanged apart from prose".

Three constraints make carrying different from reusing a good number. Only a *settled* run may be carried —
`.github/pull_request_template.md` states "Cite a settled hosted run only; a queued or in-flight run is not
evidence" — where settled means completed with a conclusion, as defined at
`specification/interoperability.md:344-348`. Each figure is read from that run's own job log, never
re-derived by the carrier; `governance/evidence-retention.md` is explicit that a test-count change across
re-pins reflects different runs reporting their own numbers. And the cited run must already have its own
row in the settled-run ledger in `governance/verification.md`.

`governance/baseline-4.0.0.json` records the relation the carried run bears to the frozen tree as
`verdict_revision_relation: STRICT_ANCESTOR_OF_FROZEN_REVISION`, alongside
`verdict_at_source_revision: false`. That pair is the honest form of the claim: the verdict settled on an
ancestor of these bytes, not on them.

## engineering identifier

A distinct vocabulary from the contract `id`, and not the same thing. It names the identifier syntax used
across ordinary engineering documents — requirement, task, finding and issue-style tokens — rather than the
reverse-domain identity of a contract. Its measured form is in the independent dialect: a closed
vocabulary of 26 identifier-syntax classes, a hand-authored declaration covering every class, a 64-case
accept/reject corpus, and a field-level mapping of 297 field paths across the 12 ordinary engineering
document schemas (`collection/README.md:94`).

The equivalence result is the part to read carefully. `collection/README.md:94` records it as
"soundness plus completeness-within-declared-caps, with the narrowing disclosed rather than claimed as
language equality", and adds that the agreed upper bounds for the unbounded source formats are **not**
invented but "recorded as `OPEN` owner decisions". Identifier syntax and collection uniqueness are
enforced and mirrored into a generated ECMAScript checker; nothing in the increment claims the two
languages express the same set.

Separately, `specification/requirements.md` row OAIF2-076 governs the contract-side identity grammar —
namespaces, member addresses, pins and the interface URN — and refuses a two-segment namespace, an
uppercase segment, a partial or zero-padded digest pin and similar forms. Both vocabularies are "identifier
syntax"; only the first is the engineering identifier.

## technology mapping / binding

A declaration of how a target technology represents the meaning of a contract and how observable behaviour
is preserved. Defined at `specification/interoperability.md:289-294`, together with the binding review
record that carries it — an artifact classified `exact`, `conditional`, `lossy` or `unsupported`, never a
runtime plugin.

bindings/ holds declarative mappings and no realizations: `governance/contract-only-scope.md:23` classifies
it as a "Declarative mapping inventory; retain without implying implementation qualification", and
`specification/interoperability.md:291-294` records that in this candidate a binding is a *review* artifact. The
120 catalog entries are grouped into 20 layers by `layer` and, where a slice exists, classified `WIRE` (15),
`MODEL` (8) or `NATIVE` (50) by `exercise_kind` — the same split the root README reports.
`docs/mapping-guide.md` is the reading guide.

A *technology mapping* and a *language representation* are different objects. `sdk/` is the latter: generated
type definitions for one contract in thirteen syntaxes, regenerated rather than hand-edited, and labelled
"Representation examples and language-specific evidence, not required for contract authoring" by
`governance/contract-only-scope.md:27`.

## facet-adjacent words that are not synonyms

Four terms get used interchangeably and mean different things. The distinction matters because each carries
a different evidence expectation.

- **Slice** — one catalog entry with an implemented, mandatorily-tested reference profile
  (`specification/interoperability.md:349-353`). Proves an exercise ran.
- **Realization** — a production implementation of a mapping against a target stack. **None exists in this
  repository**; `governance/contract-only-scope.md` records no such artifact for any catalog entry, and no
  directory here claims one.
- **Peer** — an out-of-tree program under tests/peers/ used to test cross-language or portability
  behaviour. Seven exist; six are hardware-independent. A peer is a test input, not an implementation of
  OAIF.
- **Reference checker** — oaif/, the package that validates documents. `governance/verification.md:5`
  records the resulting limit: "The checker is authored by the same project it exercises."

## See also

- `specification/interoperability.md#terminology` — the normative terms section this page indexes against.
- [`docs/known-limitations.md`](known-limitations.md) — what the states defined here currently measure.
- [`docs/non-goals.md`](non-goals.md) — what none of these terms is a claim about.
- [`GOVERNANCE.md`](../GOVERNANCE.md) — who may move a state from one value to another.
