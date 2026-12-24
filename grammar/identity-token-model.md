# Contract identity and the token model (WP-06)

What `format` means relative to `version`, measured at `b2e702d` rather than asserted. This file also
carries the D3↔D4 field correspondence table and states whether `kind: property|event` survives the
rename. No claim here resolves fork F-4; `DECISION.md` does not exist to be agreed with, it exists to
be decided on. **Dated status, 2026-12-23:** it has been decided — owner decision G-1 of
`governance/owner-decisions-2026-12-23.md` splits the bare tokens, makes `collection/dialect4/schema.json`
the normative record grammar and puts the interface grammar under `oaif/3.0.0` as compatibility. The
measurements below are kept because they are the evidence the decision was taken on; `grammar/DECISION.md`
§9 carries the effect.

## 1. The two fields answer different questions, and no normative document says which is which

There are exactly three candidate meanings for `format` in circulation, each stated somewhere and each
incompatible with at least one other:

| Reading | Statement | Where it is held | Consequence if adopted |
| --- | --- | --- | --- |
| **F-a. parser selector** | "The format identifier is `oaif/4.0.0`; contract revisions are separate metadata and must not be used to select the parser." | `collection/dialect4/README.md:34` | A `format` value is a program version. Two grammars with one token is then a *lie*, not a disagreement -- and the live token collision is exactly that (F-4) |
| **F-b. schema identity** | `format` is a `const` that the structural schema itself asserts | `schemas/interface.schema.json:1458-1462` (`const "oaif/4.0.0"`); `collection/dialect4/schema.json:6-8` (`const "oaif/4.0.0"`) | Every document of a class carries the same literal, so the field carries zero information within a corpus -- and the D3 schema's own corpus violates it 25/25 (§2) |
| **F-c. release lineage** | `format` names the OAIF release the document was authored against | implied by `oaif/contract.py` accepting `oaif/3.0.0` input at `collection/dialect4/project.py:10` | Then `version` inside the same object is redundant or contradictory -- and it is contradictory 25/25 times |

**What the grammar must state, and does not.** `oaif/contract.py` never names `format` outside the
schema, so the Python checker enforces the value only through JSON Schema. Under reading F-a a parser
must dispatch on `format` and must *not* read `version`; under F-c it must do the opposite, because
`version` is the content and `format` the lineage. Both readings are live in the same repository. This
is the gap `grammar/ebnf.txt` §1 refuses to close on the lane's own authority.

`version`/`revision` is narrower and closer to agreement: in both dialects it is the *contract's own*
semver content revision, and the projection carries it unchanged as a value (`collection/dialect4/project.py:11` maps
`version` → `revision`). The disagreement there is only in the lexical bound (`ebnf.txt` N2).

## 2. The disagreement is measured, and it is worse than "three generations"

| Emitter or consumer | Token it states | Measured at this baseline |
| --- | --- | --- |
| The 25 normative contracts (`collection/contracts/*.json`) | `format: "oaif/3.0.0"` **and** `version: "4.0.0"` in the same object | 25/25 for `oaif/3.0.0`; 25/25 for `4.0.0`. Reproduce: `python -c "import json,glob,collections;ds=[json.load(open(f,encoding='utf-8')) for f in glob.glob('collection/contracts/*.json')];print(collections.Counter(d['format'] for d in ds),collections.Counter(d['version'] for d in ds))"` |
| The dialect-4 projection | `format: "oaif/4.0.0"`, `revision: "4.0.0"` | 25/25 each |
| **`schemas/interface.schema.json`, the D3 schema itself** | `properties.format.const = "oaif/4.0.0"` | 1 declaration |
| **`collection/dialect4/schema.json`** | `properties.format.const = "oaif/4.0.0"` | 1 declaration, **the same token, disjoint required set** |
| ZARC's pin | `oaif/2.0.0` | cross-repository; `SECONDARY_ONLY` -- known from the owner's directive text, not from the primary source, which is not available in this environment. Acquisition owner: the ownership/platform lane (W2-D/W2-F), which is the lane that holds a cross-repository pin register |
| ZARC-Studio's pin | `oaif/2.0.0` | `SECONDARY_ONLY`, same acquisition owner |

### 2.1 The measurement that sharpens the finding

Running the D3 schema over the D3 corpus produces **exactly one error in every file, and it is the
format const**:

```
python -c "
import json,glob
from jsonschema import Draft202012Validator
s=json.load(open('schemas/interface.schema.json',encoding='utf-8'))
v=Draft202012Validator(s)
files=glob.glob('collection/contracts/*.json')
bad=[(f,sorted({e.message for e in v.iter_errors(json.load(open(f,encoding='utf-8')))})) for f in files]
print(sum(1 for _,m in bad if m),'/'+str(len(files)),'files rejected')
print(sorted({m for _,ms in bad for m in ms}))"
# 25 /25 files rejected
# ["'oaif/4.0.0' was expected"]
```

Rewritten 2026-12-23. The block first published here ended `{m for _,m in bad})`, which puts a `list`
into a set and raises TypeError, so the comment line below it was never that command's output; the
finding it recorded was nonetheless true, and re-running the corrected block over the schema blob at
`HEAD` reproduces it exactly -- one message, in all 25 files. Both sides are quoted because owner
decision G-1 has since moved the const: the same corrected command over the working tree's
`schemas/interface.schema.json`, whose const is now `oaif/3.0.0`, reports `0 /25 files rejected` and an
empty message set. The pre-G-1 refusal was the evidence; the post-G-1 pass is the implementation.

So the schema that is *named after* the corpus's dialect rejects 25 of 25 files, on one token, and on
nothing else. Every structural assertion in `interface.schema.json` -- identity shape, member grammar,
all twelve type branches, the 80-character bound -- holds for all 410 members and 869 types. The
corpus is a dialect-3 corpus that a dialect-3-shaped schema describes perfectly except for the one
field whose job is to say which schema applies.

**This is F-4 stated at its most concrete.** It is not a documentation drift problem; it is that the
`format` field, read as a selector (F-a), currently selects a schema that rejects the document.

### 2.2 And no consumer reads either emitter

Both known external consumers pin a third token (`oaif/2.0.0`) that neither emitter emits. So the
three-generation statement in the prior assessment understates it: generation 3 emits, generation 4
projects, and generation 2 consumes. Whether ZARC and ZARC-Studio truly read `format` or merely store
it is `SECONDARY_ONLY` from here -- nothing in this repository observes them.

## 3. Field correspondence across the D3 → D4 rename

The whole rename is six root keys and four member keys. Verified by projection code, not by inference:
`collection/dialect4/project.py:9-59` is the only mapping that exists, and it is a closed key
list, so anything not in this table is **refused**, not dropped (§5).

### 3.1 Root

| Dialect 3 key | Dialect 4 key | Value relation | Status |
| --- | --- | --- | --- |
| `id` | `identity` | identical string | 1:1 |
| `version` | `revision` | identical string | 1:1 |
| `description` | `purpose` | identical string | 1:1 |
| `members` | `interactions` | same key names inside; count preserved (410 → 410) | 1:1 |
| `types` | `types` | same key names; count preserved (869 → 869) | 1:1 |
| `format` | `format` | **not** identical: `oaif/3.0.0` → `oaif/4.0.0`, hard-coded by `collection/dialect4/project.py:10-11` | rewritten |
| `profiles`, `facets`, `extensions`, `required_extensions` | — | no target key | refused at `collection/dialect4/project.py:9` |

### 3.2 Member

| Dialect 3 field | Dialect 4 field | Relation |
| --- | --- | --- |
| `kind` | `interaction` | renamed **and** its vocabulary is remapped (§4) |
| `description` | `purpose` | renamed; D4 falls back to the member name when absent (`collection/dialect4/project.py:45`) -- an implicit default that `collection/dialect4/README.md:7` claims the dialect does not have |
| `type` | `value` | renamed, same type reference |
| `availability` | `availability` | unchanged |
| `access` | — | **no target key**; read as a gate at `collection/dialect4/project.py:48` and then discarded |
| `unit`, `range` (member level) | — | **no target key, and the projection refuses rather than drops them**: `collection/dialect4/project.py:46` admits only `kind, type, access` on a property and `collection/dialect4/project.py:50` only `kind, type` on an event, so a member carrying `unit` is refused as an unknown key. D4 carries `unit`/`bounds` at the *type* level only (`collection/dialect4/project.py:22-25`) |
| `effect`, `execution`, `outcomes`, `input`, `output`, `feedback`, `errors` (operation) | partially | `operation` maps only when `execution == "sync"` and `effect == "read_only"` (`collection/dialect4/project.py:55`), producing `calculation` with `request`/`result`/`errors` |

### 3.3 Type level

| D3 | D4 | Relation |
| --- | --- | --- |
| `kind` | `form` | renamed |
| `max_bytes` (text/bytes) | `limit` | renamed; D4 `limit` also absorbs D3 `max_items`, so one D4 key covers two D3 keys, distinguished by `form` |
| `max_items` (sequence) | `limit` | as above |
| `items` | `element` | renamed |
| `values` (enum codes) | `symbols` | renamed |
| `variants` | `alternatives` | renamed |
| `fields[].required` (boolean) | `fields[].presence` (`"required"`/`"optional"`) | boolean → enum, converted at `collection/dialect4/project.py:33-35`, which refuses a non-boolean |
| `base` | `representation` | renamed; the **value set** narrows from 14 to 5 -- `schemas/interface.schema.json` enumerates 14 `base` values, `dialect4/schema.json` enumerates 5 `representation` values (`int32, int64, rational, uint32, uint64`), and `collection/dialect4/model.py:15` `PRIMITIVES` holds 6 because it also carries `bool`, which `collection/dialect4/model.py:282` excludes from the admitted representations. The narrowing is enforced by the D4 checker, not by the mapping: `collection/dialect4/project.py:23` forwards `src["base"]` verbatim |
| `range` | `bounds` | renamed |
| `unit` | `unit` | unchanged name, **weaker rule** (D3 lexical UCUM-shaped vs D4 length + no edge whitespace) |
| `array`, `map`, `nullable`, `tensor`, `external` | — | refused: `unsupported legacy type` |

Arity is preserved on all seven shapes the corpus uses -- measured as identical per-shape counts across
the two trees: `fields` 435, `variants`/`alternatives` 205, `max_bytes`/`limit` 75, `values`/`symbols`
75, `base`+`range`+`unit` 62, `items`/`element`+`max_items` 13, `base`+`range` 4.

## 4. Does `kind: property|event` survive the rename? Yes -- and the pairing rule must be stated

**Measured answer: the semantics survive as a clean bijection; the *rule* that produces the pairing
survives as nothing at all.**

Cross-tab over all 410 members, from the projection output rather than from the source:

| D3 `kind` | D4 `interaction` | count |
| --- | --- | --- |
| `property` | `observation` | **205** |
| `event` | `notification` | **205** |
| any other pair | — | **0** |

Reproduce:
`python -c "
import json,glob,os,collections
print(collections.Counter((a['members'][k]['kind'],json.load(open('collection/dialect4/contracts/'+os.path.basename(f),encoding='utf-8'))['interactions'][k]['interaction']) for f in glob.glob('collection/contracts/*.json') for a in [json.load(open(f,encoding='utf-8'))] for k in a['members']))"`
-- `Counter({('property', 'observation'): 205, ('event', 'notification'): 205})`, no third key.

The two name-sets are identical per file (`set(members) == set(interactions)`, 0 names missing
corpus-wide), so the mapping is name-preserving as well as count-preserving.

### 4.1 The half of the semantics that does not survive

The property/event pair is **generated by a naming convention**, not by a declaration. Measured over the
25 contracts: 205/205 event member names end in the literal `_event`, and 205/205 of those strip to a
name that is a declared `kind: property` member in the same document. Zero exceptions, zero unpaired
members. Reproduce with the loop in `grammar/ebnf.txt` §6.3.

So the semantic content "every observable property has an optional change notification for the same
value" is carried three ways and enforced once:

1. In the **name**, by the `_event` suffix -- a convention no schema or checker reads.
2. In the **`access` field**, present on the 205 properties and structurally forbidden on the 205
   events (`$defs/member` gives the `event` branch no `access`; `collection/dialect4/project.py:51` passes only
   `kind, type` for an event).
3. In the **description prose** of every event member: "Optional change observation for *X*; no delivery
   or timing guarantee."

Nothing states that (2) and (3) must follow (1). A contract may name a member `lamps_event` with
`kind: property` and the whole stack -- schema, `oaif/contract.py`, `project.py`, `Contract` -- accepts
it. **A grammar must state the pairing rule rather than imply it, and `grammar/ebnf.txt` §6.3 now states
it as a production**, which is a change in kind, not a transcription: the rule was previously only an
observable regularity of data.

### 4.2 Two further measured facts about the surviving mapping

- The property half carries `access: read`; the event half carries no `access`. Read-observability is
  therefore asserted on the pollable member and disclaimed on the pushed one, even though a notification
  is equally non-actuating. If `access` is deleted (option in `DECISION.md` §3), the asymmetry disappears
  along with the only machine-readable form of the boundary; if it is kept, the grammar should put it on
  events too or state why a push needs no read-only declaration.
- The event description is not derived from the property description; both are free prose of up to 4096
  characters and they agree only because an author wrote them to. `collection/dialect4/project.py:45` supplies the member
  name as the fallback for a missing `purpose`, which means the projection can invent a purpose string
  that the source contract never stated.

## 5. Where the correspondence is *not* lossless, and what would make it silently so

The rename is lossless on the used keyspace. It is **unprovable** on the declared-but-unused keyspace,
and the honest version of that sentence is stronger than the prior assessment's:

- Loss is *not* silent for the four unused root keys. `collection/dialect4/project.py:9` calls `keys(doc, (...six...))`,
  which requires the key set to be exactly the six, so a contract adding `facets`, `profiles`,
  `extensions` or `required_extensions` raises `unknown or missing key` and
  `generate_collection.py` fails to emit. The projection **refuses**. Corrects the prior claim, which
  said such a contract "would silently lose it in the projection, and no gate would fire".
- Loss *is* unaddressed in the other direction and on two specific fields. (i) `access`: the projector
  reads it and then drops it (`collection/dialect4/project.py:48`), so the D4 document is mute about writability. Any
  consumer that needs the boundary must re-read the D3 source. (ii) The 12 unused D3 scalar bases and
  the 5 unused D3 type kinds: they are refused rather than misrepresented, which is the correct
  behaviour, but a refusal is only a guarantee while nothing needs the capability.

So the identity model's real risk is not that a field is dropped in transit. It is that a field is
**dropped by definition** -- `access`, `outcomes`, `effect`, `unit`-on-member, the 128 ceilings -- and
both dialects go on validating their own documents, so no gate can see the absence.

## 6. Collation and normalisation of identity -- what this lane's schema says

No document anywhere in this repository states whether contract **identity** comparison is
normalisation-aware. The only written collation rule is about **paths**: `oaif/digest_index.py:145`
declares `COLLATION = "unicode NFC of the path, then the path as the tie-breaker"`, applied by
`sort_paths` at `:288`, and `tests/test_digest_index.py:318-331` pins it as a *sort* rule with an
explicit near-miss showing that raw ordering differs by normalisation form.

That precedent is a rule for ordering a set of paths before hashing. It is not an equality rule, and it
is not a rule for identity strings. WP-08's manifest schema therefore has to say something, and this
lane's statement is:

1. **Contract identity comparison is exact code-point equality on the declared token, not
   normalisation-aware equality.** The grammars already make this safe by construction: D3 `id`
   (`schemas/interface.schema.json:1458-1465`) and D4 `identity` (`collection/dialect4/model.py:26`) both restrict to
   `[a-z0-9_.]`, an ASCII class in which NFC, NFD, NFC-casefold and raw code-point equality coincide.
   There is therefore no character in the admitted identity alphabet for which the question has a
   second answer.
2. **The rule is stated so that it stays true if the alphabet is ever widened.** If a future grammar
   admits non-ASCII in an identifier, point 1 stops being vacuous, and the grammar must then decide the
   question rather than inherit the digest index's sort rule as if it answered it. `schemas/
   contract-manifest.schema.json` keeps identifiers ASCII-only for exactly this reason.
3. **Sorting is a separate rule and stays NFC-then-token**, matching `oaif/digest_index.py:145`, so
   identity ordering in a manifest matches the digest index ordering.
4. `NOT_VERIFIED` is recorded rather than glossed: no gate today asserts 1 or 3 for contract manifests,
   because no manifest exists yet.

## 7. What this file cannot decide

Whether `format` means F-a, F-b or F-c is the owner's call, because the three readings imply different
answers to whether the 25 contracts are mislabelled or the D3 schema is. `DECISION.md` §2 prices the
branches; it does not pick one. Fork F-4 was the owner's, not this lane's, and the owner picked on
2026-12-23 — see the dated status above and `grammar/DECISION.md` §9.

## 8. Intended check, not implemented in this wave

`CHECK_NOT_IMPLEMENTED:` wave 3 should assert that exactly one structural schema declares any given
`format` const -- i.e. `assertEqual(len(pairs), len(dict(pairs)))` over
`(properties.format.const, filename)` for every committed schema, which is the assertion
`tests/test_artifact_classes.py:403` already makes inside tests/ but which does **not** extend to
`collection/dialect4/schema.json`, because tests/ has no knowledge of the collection tree
(verified negative: searching `tests/*.py` for `run_checks`, collection-4.0.0 or `dialect4` returns
nothing but the unrelated assurance field `not_run_checks`). That missing scope is why two schemas can
declare `oaif/4.0.0` with disjoint required sets and CI stays green. Assertion text for an existing
`OAIF2-*` row:
`assertNoDuplicateFormatConst(SCHEMA_DIRS + [COLLECTION_DIALECT4])`.

Dated 2026-12-23, closed: the standing above no longer describes the tree. Owner decision G-1 widened the
gate — the method now named tests/test_artifact_classes.py:480
(test_spec_named_dialects_have_a_schema_and_a_validator) walks a declared GRAMMAR_AUTHORITY table whose
normative row names collection/dialect4/schema.json and its validator collection/dialect4/check_contracts.py,
both composed in tests/collection_lane.py:62 from the literal directory owner decision G-2 settled on. The
negative proof quoted above is stale in its own form: dialect4 now appears in many tests/ modules, so the
grep it offered would return rows. What survives of the observation is narrower and still true —
schema_dialects() at tests/test_artifact_classes.py:70 globs only the published schema tree, so the
collection grammar enters the gate by declaration rather than by census, and a new grammar with no row in
that table is refused by the direction of the check that names a dialect no row owns.

Correction, 2026-12-23. This section's premise and its proposed scope are both superseded, and the verified
negative above is the part that changed. `tests/test_artifact_classes.py` does know the collection tree: the
identity census walks `Path(".").rglob("*.json")` over the working tree, skipping dot-directories, so
`collection/dialect4/schema.json` is inside the population and a third claimant anywhere in the tree
turns `test_identity_token_has_exactly_the_declared_claimants` red -- proven by placing an untracked
`{"properties": {"format": {"const": "oaif/4.0.0"}}}` at the repository root and watching the gate name that
path. `test_identity_claimants_are_the_rows_the_register_labels`, renamed from
`..._register_suspends` when owner decision G-1 of 2026-12-23 closed the fork, then ties the same census to the two
labelled rows of `governance/normative-status.json` in both directions (one `normative`, one
`compatibility` after G-1; they were `SUSPENDED` when this sentence was written), which is the enforcement this
section asked for under a different name.

The phrase "disjoint required sets" was wrong, and no record here repeats it as fact: the two schemas share
`format`, the field the token is declared on. What makes the pair unsatisfiable is that each root closes
with `additionalProperties: false` while requiring a member the other never declares -- `id` for the
interface, `identity` for dialect 4 -- which is what
`test_the_two_identity_claimants_admit_no_common_record` demonstrates at validator level rather than by
list comparison. What remains open in this section is unchanged by either correction: the census refuses a
third claim, and fork F-4's four undetermined questions were filed in
`governance/relocation/owner-decision-request-F-4-implementation.md`; G-1 answered them on 2026-12-23 and the
file carries that outcome as a dated row.
