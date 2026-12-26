# Grammar reconciliation decision (WP-06)

**Status: answered by the owner on 2026-12-22, unimplemented. Drafted on 2026-12-22 under `AWAITING_OWNER_DECISION`, which was then true of fork F-4 and is now stale -- see §8.**

This file does not pick a winner. Fork F-4 -- two live, mutually unsatisfiable structural grammars
carrying one identity token -- is the owner's to close, and a grammar lane that silently chose a dialect
would be the exact failure §8's "must not silently disappear" obligation forbids. What follows prices
each branch with measured losses so the decision can be made on numbers, and records what each branch
destroys.

Sections 1-2 present the two candidate resolutions. Section 3 and 4 are the two structural decisions
this lane *was* asked to draft: `access`, and the declared-but-unused surface. They are drafted, not
reserved to the owner, and they are separable from F-4.

## 1. The measured conflict

| Fact | Measurement |
| --- | --- |
| Two schemas declare the same `format` const | `schemas/interface.schema.json:1458-1462` and `collection/dialect4/schema.json:6-8`, both `const "oaif/4.0.0"` |
| Their required key sets are disjoint | D3 `:1573-1578` requires `format, id, version, description, members`; D4 `:526-533` requires `format, identity, revision, purpose, types, interactions`. No document can satisfy both |
| The D3 schema rejects its own corpus | 25 of 25 files in collection/contracts/ fail `interface.schema.json`, on one error only: `'oaif/4.0.0' was expected`. Every other assertion holds. Command and output in `identity-token-model.md` §2.1 |
| Neither grammar is a superset | D4 has no key for `outcome`, `facets`, `profiles`, `effect`, `access`, `stream`, `tensor`, `external` -- verified by substring over `dialect4/schema.json`: all eight absent. D3 has no field for `ACTION_STATES`, the syntax-class `syntax` reference, `min_chars`/`max_chars`, `min_length`, or `unique` |
| Neither is verified where the other is | Consolidated CI discovers **every method the suite defines** -- 1,011 `def test_` across 75 `tests/test_*.py` modules at `446e1dd` (2026-12-23) -- because owner decision F-6 folded the collection's five unittest suites into tests/; the 14 methods left under `collection/test_fixtures/source_study/test_study.py` are reference fixtures run by `collection/run_checks.py` from `.github/workflows/verify-collection-4.yml`, which is the designed split, not a gap. What the collection lane alone still owns is the dialect-4 grammar execution against the pinned 3.0.0 source validator; no `recon/*` branch runs it. Re-measured 2026-12-23: the sentence this row replaced read "Consolidated CI runs 949 of 1,011 methods; all 62 collection methods ... run only from ...", which F-6 made false |
| The duplicate-const gate does not span the two trees | `tests/test_artifact_classes.py:403` asserts "two schemas declare one format dialect" but enumerates only `schemas/*.schema.json`, and tests/ has no knowledge of collection/ (verified negative) |

## 2. The two candidate resolutions

### Option U -- union grammar: one authoritative grammar whose key space is the union

One grammar declares all 6 D3 root keys plus the D4 renames, 12 type constructs plus D4's 4 extra
type-level capabilities, 5 member kinds, `ACTION_STATES`, `PRIMITIVES` as an *additional* enforced set
alongside the 14 bases, the syntax-class vocabulary, and the outcome/facet/profile surface. Both existing
schemas become documented projections of it, each with its own distinct `format` token.

| Loss / cost | Measured content |
| --- | --- |
| Corpus migration | All **25** normative contracts must change key names (`id`→ also `identity`, `version`→ also `revision`, `description`→ also `purpose`, `members`→ also `interactions`) or the grammar must accept two spellings of one fact permanently, which is a grammar with an unresolved synonym layer |
| Checker migration | `oaif/contract.py` and `collection/dialect4/model.py` are two independent semantic checkers (869 types, 410 members vs. 5 primitives rules). A union grammar needs one checker to grow the other's rules or a third to be written. Both are on the critical path of wave 1's lane 1, which is editing `oaif/contract.py` **right now** |
| Collection inventory breakage | `tests/test_layout.py:37-96` is a closed inventory with two-way set equality over 39 named paths + 25 contracts + 13 traces + 25 projections, the union of 102 pinned at `:91`. Any new file the union needs inside collection/ breaks it (constraint C-4). Adding one outside it breaks nothing but splits the grammar's home across two trees |
| Freeze re-pin | 559 file digests in the freeze manifest move |
| Capability risk | **Lowest.** No row of `capability-matrix.md` becomes `superseded-with-successor` by deletion; all 44 + 25 + 5 rows survive |
| Conformance risk | The 918 value cases (820 + 34 + 64, asserted at `collection/dialect4/check_contracts.py:37`) all re-derive, but `generate_collection.py --check` compares byte-for-byte against the current emitter, so the union requires the emitter to be rewritten before the check can pass. That is a code change, which this wave is forbidden to make |
| Semantic cost | A union of two grammars that disagree about whether an unbounded identity is legal (L-14), whether a unit is lexical or free text (L-16), and whether inventories are capped (L-12) is not a merge -- it is the conflict, hoisted. Each of those three needs its own ruling inside the union, so the union defers rather than removes F-4 |

### Option P -- pick one dialect and declare the other a projection

Two sub-branches, because "pick one" has two directions and their losses are not symmetric.

#### Option P3 -- dialect 3 is authoritative; dialect 4 becomes a documented projection with its own token

| Loss | Measured content |
| --- | --- |
| D4-only capabilities | **7 capabilities become inexpressible in the normative grammar**: the `ACTION_STATES`/`ACTION_TRANSITIONS` machine (5 states, 6 edges, `collection/dialect4/model.py:17-24`); the 26-class syntax vocabulary with 9 alphabets and its soundness/comeliness witness programme; `min_chars`/`max_chars` code-point bounds; `min_length` lower bounds; `unique` list uniqueness; the four local representations (JSON, CSV, OAIF-XML, JSON-lines, `file_formats.py`); and the 6-value `PRIMITIVES` set as an *enforced* rather than merely *enumerated* bound. None has a D3 field. Corpus instantiation today: **0 of 25 contracts** for the first five, so the loss is of declared capacity, not of written content |
| Executable material | The collection's 62 test methods, 3 SDK emitters and the 918-case value corpus all target D4 shapes. Redirecting them at D3 is a rewrite, not a rename |
| Value semantics | D3 admits **no** general exact-rational *value* syntax on the wire the way D4 does: D4's `NUMBER` + `str(Fraction(v)) == v` (`collection/dialect4/model.py:49-58`) is a stronger canonical-value rule than D3's endpoint-scoped `exact()` (`oaif/contract.py:656-673`), which governs range endpoints and review values, not every numeric position |
| Gain | `oaif/contract.py` is already wired into the reference checker, the schemas registry and `DATA_DIRS`; the 25 contracts are already D3; and the D3 grammar is the wider one on types (12 vs 10 forms) and on declared interaction kinds (5 vs 5, but with `stream` present only in D3) |

#### Option P4 -- dialect 4 is authoritative; dialect 3 becomes the legacy input to a refusing projector

| Loss | Measured content |
| --- | --- |
| D3-only capabilities | **6 capability groups are destroyed**, and two of them are *used*: `kind: stream` (0 uses); member-level `unit`/`range` (used by D3's member branches, 0 of 410 instantiated); the 12-value outcome vocabulary (0 uses); the whole `facets` grammar across 6 axes (0 uses); `profiles`, 19 values (0 uses); extensions/`required_extensions` (0 uses); `external` + `$defs/artifactRef` (0 uses -- but it is the **only** construct in either grammar that can name an external artifact with a digest, which is exactly what WP-08 needs and what L-9 records); `tensor` with `layout: opaque` (0 uses); 12 of 14 scalar bases (0 uses); the 1 MiB / depth-48 / 50 000-node input census (**in use** on every read); the 1..128 inventory ceilings (**in use**) |
| Security-relevant loss | The input census is the DoS floor. D4 `read_json` (`collection/dialect4/model.py:61-68`) checks duplicate keys and nothing else. Adopting D4 as authoritative removes the only byte, depth and node bound on untrusted input, and no gate would notice, because D4's tests do not measure it |
| Identity widening | D4 `identity` and `revision` have no length bound (L-14, L-15), so the "authoritative" grammar becomes the *looser* one in three places: identifiers, revisions, unit labels (L-16) |
| Consumer reality | Both known external consumers pin `oaif/2.0.0`, which neither dialect emits. Choosing D4 does not move a consumer closer to the installed pins |
| Gain | A schema with all six root keys required (D3 requires five, so `types` is optional in D3 and mandatory in D4 -- D4 is stricter on completeness); lexical rules enforced in code rather than only in `maxLength` (ebnf N3); `purpose` required non-blank; exact rationals as the universal numeric value form |

### What is true of every branch

1. **No branch is free.** P3 deletes 7 declared D4 capabilities; P4 deletes the input census plus 6
   capability groups including the only external-artifact reference construct; U defers three rulings
   and requires an emitter rewrite that this wave may not perform.
2. **The counts are all zero except in two places.** 0 of 25 contracts use `facets`, `outcome`,
   `profiles`, `extensions`, `ACTION_STATES`, `stream`, `tensor`, `external`, or any scalar base other
   than `rational`/`uint64`. The non-zero exceptions, which are what actually breaks on decision day,
   are: the D3 input census (used on every read), the 1..128 ceilings (used), the 918 value cases
   (D4), the 62 collection tests (D4 -- 48 of those methods moved into tests/ under owner decision F-6 and 14 remain
   collection-side fixtures; the count names the same tests either way), and the three SDK emitters (D4).
3. **Any branch that changes a contract file collides with wave 1 lane 1** (16 modified modules,
   including `oaif/contract.py`) and with constraint C-2b (un-pinned until the wave's final re-pin).
   This is a scheduling fact about the decision, not an argument against it.

## 3. Drafted decision 1 -- `access` is CARRIED, not deleted

The prior assessment recommended deleting `access` and promoting read-only observability into a prose
rule of grammar/. **This lane drafts the opposite, because the measurement contradicts the premise.**
The premise was that a field whose only legal value is `read` is "documentation disguised as data". Two
code paths say otherwise.

1. `access` is not decorative; it is an enforced precondition at live sites. Until 2026-12-23
   `oaif/contract.py:1088-1091` *subscripts* `m["access"]` for every `kind: property` member -- a
   property that omits it raises inside Python rather than failing as a grammar error -- and the schema
   makes it one of three required keys on the property branch at `schemas/interface.schema.json:481`.
   Owner fork F-7 deleted that subscript together with the unreachable writable branch, so the
   raise-instead-of-refusing behaviour moved rather than disappeared: `oaif/models.py:119` now
   subscripts it for the restricted model projection. `collection/dialect4/project.py:48` then reads it again and
   refuses the projection with `writable properties not projected` for any value other than `read`.
   So the field is the **only machine-readable form of the actuation boundary** in either grammar.
2. Deleting it converts a checked boundary into an unchecked sentence. The contracts already carry the
   prose -- "without actuation or physical authority", "no unlock commands", "never command or infer
   deployment" -- and prose is not enforced by either checker. A grammar/ rule that says "OAIF models
   read-observable state only" would have no refusal behind it until wave 3 writes one, and the field it
   replaced would already be gone.

**Draft position: carry `access`, and give it a dialect-4 successor key.** The recommended shape is the
minimum that makes the projection structurally lossless rather than accidentally lossless: an explicit
presence on D4 `observation` and `notification` interactions. The *decision the owner must take* is
narrower than it looks and is genuinely about §5's boundary, not about a field:

- If OAIF contracts model read-observable state only -- which is what 205/205 values and the disclaimer
  prose assert -- then `access` should be **carried as a constant and narrowed to `const "read"`** in
  both dialects, and its 3-value enum in `interface.schema.json` deleted. The field then states a
  boundary that cannot be violated, and `oaif/contract.py:1091-1092` (the writable-property branch) becomes
  unreachable code that wave 3 removes. This is honest: it keeps the check and stops implying a
  capability OAIF does not claim.

  Implemented 2026-12-23. The narrowing reached one guard this list did not name: `oaif/wire.py`
  refused a non-read property with "wire exercise is read-only", and that branch was already dead
  before the schema changed, because `plan()` validates the contract at `oaif/wire.py:157` before it
  reads a member, so no document it accepts can carry a writable access. It is gone too, and the test
  that exercised it now asserts refusal at the grammar instead.
- If the owner intends OAIF ever to model writable interfaces, then `access` must be **carried into
  dialect 4 under a named field** and the "no actuation" prose must be revised, because the two cannot
  both stand. That is a §5 boundary change, not a grammar change.

What this lane explicitly refuses to do is recommend deletion, having measured that two checkers read
the field. `availability` is the genuine constant-valued field -- 410/410 `optional` in both dialects --
and it is the better candidate for a `const` narrowing on the same reasoning. It is not proposed for
removal either, because D4 uses `availability` on all five interaction branches.

## 4. Drafted decision 2 -- the declared-but-unused surface is RESERVED with an expiry, in three tiers

`facets`, `$defs/outcome` and `profiles` are declared, `$ref`-reachable from a contract, instantiated by
**0 of 25** contracts, and have **no** dialect-4 field. The three available dispositions do not apply
equally, so this drafts a tiered answer rather than one token.

| Tier | Surface | Disposition | Reasoning |
| --- | --- | --- | --- |
| **A. Reserved with a stated expiry** | `facets.timing`, `facets.delivery`, `facets.adaptation`, `$defs/outcome`, `profiles` | `reserved` | Each names a real obligation the mission's activities need (timing class, overflow policy, state transfer, error semantics, deployment profile) and the repository's own capability matrix cannot drop them. But a reservation with no clock is how a schema accumulates 12-value vocabularies nobody instantiates. Proposal: reserved for one release cycle, and a reserved construct that has **no conformance case and no contract instantiation** at the end of it is withdrawn under `grammar/lifecycle.md`'s removal rule. The expiry makes the state falsifiable |
| **B. Withdrawn** | `kind: stream`, `tensor`, the 12 unused scalar bases (`int8`, `int16`, `uint8`, `uint16`, `float16`, `float32`, `float64`, `bfloat16`, `decimal` as a *base*, and their `PRIMITIVES` mirror) | `withdrawn` | 0 uses, and each is either replaced by a construct both dialects do share (`sample_series` for a finite stream of typed samples; `record` for a shaped tensor of declared elements) or is a precision claim OAIF explicitly disclaims (`float16`/`bfloat16` as *contract* types conflict with the exact-value model, which refuses non-integer numeric tokens outright -- `conformance/vectors/OAIF-REF-004.json`). Withdrawal here is the honest version of "capacity that implies more than it says" |
| **C. Normative-and-unused only where a conformance case exists** | `extensions`, `required_extensions` | `reserved`, **not** `normative-and-unused` | The alternative requires "a conformance case that exercises it", and measured there is none: `governance/completion-register.json` has **0 rows with `record_class: contract`**, and 475 of 476 rows carry `qualification_status: NOT_RUN`. Declaring these normative-and-unused would assert coverage that the register refutes |

`external` + `$defs/artifactRef` is deliberately **not** in any tier: it is unused, but it is the only
external-reference construct in either grammar, and WP-08 needs its semantics. It is kept and its role
moves into the contract manifest, which is the reconciliation L-9 points at.

Three notes on why this is a draft and not a closure:
- Tier A's expiry depends on `grammar/lifecycle.md`, which is this lane's WP-09 deliverable, and that
  document's own honest finding is that **no removal is currently executable for conformance reasons**
  (0 contract-class register rows, 475/476 `NOT_RUN`). So the expiry is real only if WP-09's gate is
  built. Say so plainly rather than implying a working ratchet.
- The projection already gives the strongest available answer: `collection/dialect4/project.py:9` **refuses** `facets`,
  `profiles`, `extensions` and `required_extensions` as unknown keys. So the surface is not silently
  droppable, contrary to the prior assessment. What remains is not a silent-loss risk but a
  **dead-capacity** question, which is a governance decision about the specification, not a projection
  bug.
- Tier B withdrawal touches `oaif/contract.py:70-72` `PRIMITIVES`, `references()` at `:707-716` and the
  `$defs/namedType` branches -- all read-only to this lane and all being edited concurrently. Drafting
  is the limit of what this wave can do.

## 5. Corrections this reconciliation had to make to its own prior analysis

`grammar-07-assessment.md` and `semantics-05-preservation.md` were right about the two-grammar discovery
and the asymmetry. Three of their load-bearing sentences are contradicted by measurement at this baseline
and are corrected here, because §5's branch prices depend on them.

| ID | Prior claim | Measured at `b2e702d` | Effect |
| --- | --- | --- | --- |
| R-1 | "No document can satisfy both [schemas]" -- stated as a required-set disagreement only | Sharper: the D3 schema rejects **25/25** of its own corpus, on the `format` const alone, and passes on everything else | F-4 is not a theoretical incompatibility; the schema is currently wrong about the files it is named after. Raises the priority and lowers the ambiguity of what to fix |
| R-2 | "A single contract adding `facets.timing` would silently lose it in the projection, and no gate would fire" | A gate does fire: `collection/dialect4/project.py:9` applies a closed six-key set and raises `unknown or missing key`; `generate_collection.py --check` compares bytes and would fail | The declared-but-unused surface is a dead-capacity problem, **not** a silent-loss problem. Changes §4's framing and removes the urgency argument for withdrawing `facets` |
| R-3 | "option 2 [delete `access`] is the correct reading"; a constant-valued field is "documentation disguised as data" | `access` is read and enforced at `oaif/contract.py:1088-1092` and `collection/dialect4/project.py:48` | Deleting it would remove the only enforced actuation boundary. §3 drafts the opposite position |

## 6. Recommendation to the owner, stated as a question with a cost per answer

There is one low-cost step that is independent of F-4 and unblocks four other wave-2 lanes: **split the
`format` token from the release version and give each grammar its own identifier.** That is the only
change that makes R-1 false without choosing a dialect, and it is expressible as a `const` edit in two
schema files plus the 25 contract files. It is not this lane's to perform: it touches schemas/ beyond
its one owned file, collection/ (blocked by C-4) and oaif/ (owned by wave 1 lane 1).

The remaining question, in the owner's terms: **is OAIF's normative grammar the one that is wired into
the reference checker and the packaging contract (D3), or the one that is executable, self-checking in
code, and has an emitter plus a 918-case value corpus behind it (D4)?** P3 keeps the first and loses 7
declared capabilities. P4 keeps the second and loses the input census plus the only external-reference
construct. U loses nothing today and inherits three unresolved rulings plus an emitter rewrite.

`Section 2 was `AWAITING_OWNER_DECISION` when this was drafted on 2026-12-22 across all three branches. Corrected 2026-12-23: the owner answered fork F-4 the next day (row F-4 of `governance/owner-decisions-2026-12-22.md`), and §8 records what that answer directs and what remains. Drafted and ready for ratification on §3 and §4.
§4.

## 7. Intended checks, not implemented in this wave

`CHECK_NOT_IMPLEMENTED:`
1. `assertNoDuplicateFormatConst([schemas, collection/dialect4])` -- the F-4 detector, which
   `tests/test_artifact_classes.py:403` almost is, except that its directory list excludes the
   collection. Joins the existing `OAIF2-*` row that already governs schema/declared-dialect agreement.
2. `assertFalse([d for d in contracts if not interface_schema.is_valid(d)])` -- would currently fail
   25/25 and is the exact measure of R-1; it should be enabled only after F-4 closes.
3. `assertEqual(set(access_values()), {"read"})` -- pins the §3 constant so a future writable property
   cannot appear without an owner decision, and would make `DECISION.md` §3's first bullet checkable.

## 8. Dated correction, 2026-12-23 — fork F-4 is answered, and the union grammar is not written

Row F-4 of `governance/owner-decisions-2026-12-22.md` records the owner's answer to the question §6
asked: **define a union grammar and prove each side's unique capability has a carrier in it**, with
the constraint that *neither existing artifact is demoted* and that the 5-state action lifecycle, the
primitive vocabulary, the lexical regexes and the syntax classes must all have a declared carrier
before "one authoritative grammar" may be claimed. That row's own consequence paragraph is
reproduced here rather than paraphrased: "The union grammar (F-4) is a design and conformance
programme, not an edit; it has no acceptance evidence at this revision and none is claimed."

Three consequences for a reader of this file:

* §1 and §2 stay as drafted. They price the branches so the decision could be made on numbers, and
  the numbers were measured at the revision named in them; they are not a live status report.
* No branch above was chosen, because the answer is not one of the three: the owner directed a
  fourth shape, the union. `collection/dialect4/schema.json` and
  `schemas/interface.schema.json` therefore remain both live, and `CHECK_NOT_IMPLEMENTED` item 1 of
  §7 -- the duplicate-`format`-const detector -- remains unwritten, so nothing in CI refuses a second
  claimant to `oaif/4.0.0` appearing tomorrow.
* What engineering remains is named, not guessed: the four carrier requirements above, the per-type
  classification of the 22 undeclared shared record types routed as OQ-3 in
  `governance/ownership/acquisition-register.md`, and the acceptance evidence the directive says does
  not exist yet. None of it is an owner act any more, and none of it has been done.

### 8.1 Measured again the same day: one item above landed, and two sentences above are wrong

Two of §8's claims moved within the day, and the third was imprecise when written. This section is the
dated correction; §8 stands as what was known when it was committed.

**The detector landed.** The bullet above saying "`CHECK_NOT_IMPLEMENTED` item 1 … remains unwritten, so
nothing in CI refuses a second claimant to `oaif/4.0.0` appearing tomorrow" is superseded.
`tests/test_artifact_classes.py` now carries four gates: `test_identity_token_has_exactly_the_declared_claimants`
censuses **every** JSON document in the tree, not just `schemas/*.schema.json`, so the rival under
collection/ is inside its population rather than outside it, and refuses a third claimant, a
claimant that moved pointer, and a pair member that vanished;
`test_identity_claimants_are_the_rows_the_register_suspends` ties that census to the two `SUSPENDED`
rows of `governance/normative-status.json` in both directions; and
`test_the_two_identity_claimants_admit_no_common_record` shows the collision is real rather than
cosmetic; and `test_identity_census_sees_a_claim_it_has_never_been_given` is the control the census needed,
because a walker that found nothing would satisfy the first gate as well -- it feeds the census nested and
list-borne claims it has never been given, and refuses the decoys that are not claims (`pattern`, and a
`const` of `oaif/4.0.0-rc1`). It was proved able to fail: an untracked `{"properties": {"format": {"const":
"oaif/4.0.0"}}}` placed at the repository root turned the first gate red naming that path, and the gate
went green again when the file was removed. A second claimant can no longer arrive silently. Nothing
here resolves the pair, which is what §8 asked for and what remains unwritten.

**"None of it is an owner act any more" was wrong, and the measurement says where it breaks.** Row F-4
directs a union grammar in which each of four capability classes "has a declared carrier". Reading the
four carriers as they exist today shows the sentence does not yet determine an artifact:

| Class | Where it lives now | What "a declared carrier" could mean |
| --- | --- | --- |
| the 5-state action lifecycle | `collection/dialect4/model.py`, as `ACTION_TRANSITIONS` — code, not schema | a production of the union grammar, a `const`/`enum` in it, or a pointer from it to the module |
| the primitive vocabulary | `oaif/contract.py:70`, a Python set literal, in neither schema | keep code as the authority and reference it, or move the list into the union as its declared vocabulary |
| the lexical regexes | `grammar/ebnf.txt` productions, with enforcement duplicated in `oaif/contract.py` | which of the two the union adopts, since today they can disagree |
| the syntax classes | dialect 4's root (`types`, `interactions`, `identity`, `revision`, `purpose`) versus interface's `$defs` (`namedType`, `unit`, `member`, `exactEndpoint`) | a merged node, a `oneOf` over both, or two names kept apart |

Four further questions are undetermined by any text in this repository, and each changes what gets
written rather than how it gets written: whether a carrier is a production, a schema node, or a symbol
the grammar names; whether the union is one schema accepting either shape, a superset schema with
optional members, or two schemas behind one discriminated token; whether "demotes neither" survives the
union becoming authoritative for `oaif/4.0.0` — if it does, the two existing schemas become sub-grammars
of a third authority, which is a demotion of standing if not of bytes, and if the union instead takes a
new token then `oaif/4.0.0` stays ambiguous and criterion D1 keeps failing; and where the union lives,
which decides whose freeze pins and whose citation closures move. These are handed back as
`governance/relocation/owner-decision-request-F-4-implementation.md`, because choosing among them without
the owner would be authoring the standard rather than implementing a decision.

**`OQ-3` resolves to nothing.** The line above routes the per-type classification of "the 22 undeclared
shared record types" to `governance/ownership/acquisition-register.md` OQ-3, and the same file's §4 repeats
it. Measured: that register carries no identifier of any kind — `grep -c OQ
governance/ownership/acquisition-register.md` returns `0`, and the file's sections are *How to read a row*,
*The register*, *Deliberately excluded from this list*, *Summary of what is unknown, in one place* with
rows addressed by document rather than by number. So the pointer is dangling, and the figure behind it is
not re-derivable either: no file in the tree defines "shared record type", so neither 22 nor any other
count can be checked against it. The decision's substance — that a per-type classification is still owed —
stands; its address does not. `governance/owner-decisions-2026-12-22.md` carries the same routing and is
corrected there rather than silently, since it is the owner's record.
## 9. Dated section, 2026-12-23 — owner decision G-1 closes the fork by splitting the bare tokens, and this wave implements it

`governance/owner-decisions-2026-12-23.md` row **G-1** answers the question this file was drafted to
price. Its decision column, verbatim:

> **Split the tokens; dialect 4 is the normative grammar; the interface schema is
> historical/compatibility under its own token.** This supersedes row F-4 of 2026-12-22 in the one respect
> that F-4 said "demote neither".

So the branch this file priced as **Option P** ("pick one dialect and declare the other a projection") is
the branch taken, with one addition Option P did not contain: the demoted grammar keeps its own identity
token instead of being relabelled inside the winner's.

**Which sentences above are now stale, named rather than rewritten.** Section 2's premise that the owner
must still choose between U and P is spent. Section 8 hands back four questions that only exist inside a
union, and G-1 dissolves two of them -- "whether a carrier is a production, a schema node, or a symbol the
grammar names", and "whether 'demote neither' survives the union becoming authoritative" -- because there
is no union. The third, where the authority lives, is answered: `collection/dialect4/schema.json` is
the sole claimant to `oaif/4.0.0`, and G-2 relocates that file, so its address moves while its identity
does not. The fourth limb survives as an obligation, not a question: "the 7 capabilities the interface
grammar carries and dialect 4 does not must each get a declared carrier or a documented successor in
`grammar/capability-matrix.md`". Sections 1-4 and 8 stand as written, because they are the measurement the
decision was taken on.

**The reproduction G-1 cites, re-run at this revision.** `jsonschema` 4.26.0, both corpora at 25 tracked
records, and the only difference from the `06a2948` figures in the decision record being which const
`schemas/interface.schema.json` now carries:

| Schema | `properties.format.const` | vs the 3.0 corpus | vs the 4.0 corpus |
| --- | --- | --- | --- |
| `schemas/interface.schema.json` | `oaif/3.0.0` | **25/25** | 0/25, 13 refusal messages in common |
| `collection/dialect4/schema.json` | `oaif/4.0.0` | 0/25, 13 refusal messages in common | **25/25** |

The off-diagonal cells were first written as a single message each ("every refusal `'id' is a required
property`" / "`'identity' is a required property`"). Corrected 2026-12-23 after re-measurement: that message
is present in all 25, but it is not the whole refusal. Measured message sets per file are 19 to 51 in each
cell, and **13 of them are common to all 25 files in both cells** -- the const mismatch, the four root keys
the other grammar requires, the root `Additional properties are not allowed`, and per-type-branch failures
such as `{'form': 'text', 'limit': 160} is not valid under any of the given schemas`. The remainder is
per-file. A cross-grammar record is therefore refused as a foreign document, not as a document with one
typo, and the same 13-message core appearing in both directions is what makes the two grammars disjoint
rather than merely differently shaped.

At the decision revision the third cell read 0/25 with "every refusal is the `format` const", and changing
that const alone produced 25/25. Both halves of that statement are now live tree behaviour: the const
reads `oaif/3.0.0`, and the record set the interface grammar is named after validates cleanly against it.
Reproduce with the block in `governance/owner-decisions-2026-12-23.md` section 6, or by validating each
corpus against both schemas and printing the refusal message per pair.

**What the split touches, and what it deliberately does not.** The bare token `oaif/4.0.0` now has exactly
one claimant, and `oaif/3.0.0` is the interface grammar's own identity -- the value its 25-record corpus
already declared before any edit was made. The 16 *qualified* `oaif.<kind>/4.0.0` constants counted in the
decision record (`oaif.sdk/`, `oaif.value/`, `oaif.binding/` and the rest) are a separate namespace and
were not retokened. Two gates in `tests/test_version_authority.py` keep that boundary honest rather than
merely stated: `test_emitted_format_literals_in_code_match_authority` applies the split to the shipped
modules, and `test_qualified_tokens_never_read_the_compatibility_identity` is its planted-violation
control, because a permitted-name set that admits everything and a set that admits the right things are
indistinguishable without one. No record in the 3.0 corpus was rewritten to 4.0.0, no schema was deleted, and
no file was renamed by this decision. Retokening is length-preserving -- `4.0.0` and `3.0.0` are the same
octet count -- so every artifact's size holds and only its digest moves, which is why the freeze-manifest
and register re-publish is the last commit of the wave rather than a step inside it.

**Which gates hold the decision open.** Four methods in `tests/test_artifact_classes.py` do, and they are
not interchangeable. `test_spec_named_dialects_have_a_schema_and_a_validator` walks a two-entry
`GRAMMAR_AUTHORITY` map -- per bare token, the schema that declares it, the validator that reads it, the
standing the register gives it -- in both directions against the dialects named in
`specification/core.md`, so a third schema or a fourth validator cannot arrive unlabelled.
`test_identity_token_has_exactly_the_declared_claimants` censuses every tracked JSON document and requires
one claimant per bare token. `test_identity_claimants_are_the_rows_the_register_labels` -- renamed from
`..._register_suspends`, because after G-1 the register labels the pair instead of holding it pending --
requires each row's `basis` to carry the citation `G-1` and to quote the token it claims, and reports the
wrong token rather than merely a missing one. `test_the_two_identity_claimants_admit_no_common_record`
still proves that no document satisfies both grammars, which is now the intended property of a
compatibility split rather than the defect this section was written to report. The set was proved able to
fail: setting `schemas/interface.schema.json`'s const back to `oaif/4.0.0` turned four of these gates red,
and all four went green again once it read `oaif/3.0.0`. The schema's digest at the wave's final revision
is the one the freeze manifest republishes; it is not carried here, because a number quoted into prose
rots the next time the file legitimately moves.

**What G-1 does not do.** It changes no release gate. `release_authorization` was `NOT_GRANTED` when this
record was written and moved to `GRANTED` on 2026-12-26 by a separate owner decision at
`governance/owner-decisions-2026-12-26.md`, not by G-1; that decision reverses row G-4's no-tag clause and
nothing else about it. `normative_admission` was `NOT_APPROVED` when this record was written and moved to `APPROVED` on 2026-12-24
by a separate owner decision at `governance/adr/normative-admission-2026-12-24.md`, not by G-1,
`independent_review` stays `NOT_RUN`, and `rights_clearance` stays
`NOT_RECORDED`. Row G-4 of the same record kept this wave from tagging or releasing; it stands as the history
it describes, and the 2026-12-26 decision records no reviewer, approver or sign-off in its place. G-1 itself
qualifies no binding, raises no evidence level, and asserts nothing about the content of any external standard. That a
schema is *authoritative* here means this repository's own contracts are scored against it; it is not a
claim that any third party, laboratory or regulator has accepted it.
