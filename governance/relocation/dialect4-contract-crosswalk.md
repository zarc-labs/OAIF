# Dialect4 contract crosswalk: every migrated contract, field by field

Measured at commit `b3ee4be66669e742033a3a48876c42e82519b568` (short `b3ee4be`), the base of branch `opt/contract-crosswalk`.
Machine-readable twin: `governance/relocation/dialect4-contract-crosswalk.json`. The prose
below is rendered from that record, and `tests/test_contract_crosswalk.py` reads both.

## 1. What this document changes about the A03 position

Criterion A03 of the section 12 acceptance matrix recorded the migrated 4.0.0 collection as
carrying a *declared* structural projection of the 3.0.0 material, with the remaining action
to publish a per-contract field and semantic mapping. That word "declared" is retracted here
in the only sense available to it: the projection is now written out per contract and
mechanically re-derived from committed bytes, so it no longer rests on an assertion in prose.

The claim being made is narrow and it is a claim about data, not about a process:

- each of the 25 contract documents under `collection-4.0.0/dialect4/contracts/` has a named
  predecessor document in this repository's history, recorded with its path and blob;
- the field-name correspondence between the two dialects is published as a vocabulary table;
- applying that vocabulary to each predecessor **reconstructs the committed 4.0.0 document
  exactly**, compared as parsed JSON objects, for all 25 pairs;
- one field is retired by the projection and its retirement is recorded per contract with a
  counted number of occurrences.

Nothing here states that any person or body checked, accepted or approved this mapping, and
nothing here is a conformance or certification result. The reconstruction in the third bullet
is an arithmetic fact about two sets of committed files, and a test refuses it if it stops
holding.

## 2. Counts, each with the command that produced it

All commands ran at `b3ee4be`. A count without a command is not a measurement.

| # | count | command |
|---|---|---|
| 1 | `25` contract documents under `collection-4.0.0/dialect4/contracts/` | `git ls-files 'collection-4.0.0/dialect4/contracts/*' \| wc -l` |
| 2 | `25` predecessor documents under `collection-4.0.0/contracts/` | `git ls-files 'collection-4.0.0/contracts/*' \| wc -l` |
| 3 | `45` tracked files under `collection-4.0.0/dialect4/` | `git ls-files 'collection-4.0.0/dialect4/*' \| wc -l` |
| 4 | `30` of those `45` carry the quoted string `"oaif/4.0.0"` | `git grep -l '"oaif/4.0.0"' b3ee4be -- collection-4.0.0/dialect4 \| wc -l` |
| 5 | `25` predecessor files carry the quoted string `"oaif/3.0.0"` | `git grep -l '"oaif/3.0.0"' b3ee4be -- collection-4.0.0/contracts \| wc -l` |
| 6 | `25` crosswalk entries; `25` with a predecessor; `0` recorded `NO_PREDECESSOR` | `python -c "import json;d=json.load(open('governance/relocation/dialect4-contract-crosswalk.json',encoding='utf-8'));print(d['counts'])"` |
| 7 | `869` type declarations mapped across the 25 pairs | sum of `counts.types` in the record, each derived by `git show b3ee4be:<path>` then `len(doc['types'])` |
| 8 | `410` interaction entries mapped across the 25 pairs | sum of `counts.interactions`, from `len(doc['members'])` before and `len(doc['interactions'])` after |
| 9 | `2925` struct field entries mapped across the 25 pairs | sum of `counts.struct_fields` over `record.fields[]` of `kind`/`form` record/struct declarations |
| 10 | `205` retired `access` occurrences | sum of `counts.access_fields_dropped`, from `sum(1 for m in doc['members'].values() if 'access' in m)` |
| 11 | `21` predecessors introduced by `2f2a57f`, `4` by `485c913` | `git log --all --diff-filter=A --format=%H -- collection-4.0.0/contracts/<name>.json` |
| 12 | `99` data rows in `relocation-register.csv`, of which `0` name any `collection` path | `python -c "import csv;print(len(list(csv.DictReader(open('governance/relocation/relocation-register.csv',encoding='utf-8')))))"` |

Check 12 matters for what follows. The register's `path` column addresses repository files, and
at `b3ee4be` not one of its `99` rows names a path containing `collection`
(`0` matches), nor any field named `access` (`0` matches). Where a
dropped field would want a register row, this document records that the register has no row
for it rather than borrowing one.

## 3. The predecessor material: what is actually in history

A crosswalk of a migrated collection normally has to hunt for predecessors, and some contracts
here could plausibly have had none — the honest row for that case is
`NO_PREDECESSOR — introduced at <sha>`. Measured, no row needs it: **all 25 have a predecessor,
and `NO_PREDECESSOR` appears zero times.** The reason is
that the predecessor set was never removed. Both layouts are tracked at the same revision:

```
$ git ls-tree -r --name-only b3ee4be -- collection-4.0.0/contracts | wc -l
25
$ git ls-tree -r --name-only b3ee4be -- collection-4.0.0/dialect4/contracts | wc -l
25
```

So the relation between the two trees is a *parallel re-publication* under a new dialect
directory, not a move. Two consequences are stated rather than glossed:

1. `git log --follow --name-status -M` reports each dialect4 contract as status **A** at
   `15a3bd6` (*feat(dialect4): implement independent offline contract grammar and SDKs*), not
   as a rename. Git sees no recorded rename, and none is claimed here. The lineage asserted in
   this document is therefore established by two things that can be checked: exact basename
   correspondence between the two directories, and the value-exact reconstruction in section 7.
2. `CHANGELOG.md:93-97` records the 3.0.0 tag object `1ffb4759d2ac4b617117cea832369ca5490dd888`
   resolving to commit `ecc5732910b31f8d948769e92dbae208250ad9d4`. Verified at `b3ee4be`:

```
$ git rev-parse v3.0.0^{commit}
ecc5732910b31f8d948769e92dbae208250ad9d4
$ git merge-base --is-ancestor ecc5732 HEAD && echo REACHABLE
REACHABLE
$ git merge-base HEAD ecc5732
ecc5732910b31f8d948769e92dbae208250ad9d4
```

That commit is reachable and is in fact the merge-base, so the 3.0.0 line is in this
repository's history. It is **not** where the predecessor documents live, though: the tree at
`ecc5732` contains no path naming `collection` or `dialect` at all. Measured:

```
$ git ls-tree -r --name-only ecc5732 | grep -Ec 'collection|dialect'
0
```

So the source revision of this migration is the 4.0.0-line commit `2f2a57f` plus the
automotive expansion `485c913`, not the 3.0.0 tag.

The 3.0.0 commit does appear *inside* the documents, and the counts are worth stating exactly
because a looser claim here would be false. Measured at `b3ee4be` with
`git grep -l 'tree/[0-9a-f]\{40\}' b3ee4be -- collection-4.0.0/contracts`:

- 7 of the 25 predecessor documents embed at least one
  `**Audit baseline:**` link naming a full commit id; the other
  18 name none.
- Those links resolve to 3 distinct commits:
  `655ee6733619` in 3 file(s).
  `ecc5732910b3` in 2 file(s).
  `fa0444b7fe96` in 2 file(s).
- The dialect4 side carries the identical distribution: 7 of 25
  files, the same 3 commits, the same per-commit file counts. The embedded
  provenance strings crossed the migration unchanged, because `description` and `purpose` are
  byte-equal in every pair.

One measured detail changes how the predecessor should be described. Each predecessor file
declares `"format": "oaif/3.0.0"` while declaring `"version": "4.0.0"`. The `b3ee4be` tree
carries a 3.0.0 **dialect spelling** of documents that already called themselves version 4.0.0.
What was migrated is the vocabulary, not the version number, and the identity strings
`org.zarc_labs.oaif.collection.*` are unchanged across the pair.

Shallowness was re-tested rather than assumed: `test -f "$(git rev-parse --git-dir)/shallow"`
reports the repository is not shallow, so an empty `--follow` result would have been evidence
rather than an artifact. It was not needed here.

## 4. The shared vocabulary

Applied to a predecessor document, this table produces the committed 4.0.0 document. It is
published in the record under `vocabulary` and is the only rewriting the gate performs.

### 4.1 Document scope

| 3.0.0 field | 4.0.0 field | change in meaning |
|---|---|---|
| `format` | `format` | key kept; value `oaif/3.0.0` → `oaif/4.0.0` |
| `id` | `identity` | renamed only; string identical on both sides (25 of 25) |
| `version` | `revision` | renamed only; string identical on both sides (25 of 25) |
| `description` | `purpose` | renamed only; statement byte-equal on both sides (25 of 25) |
| `types` | `types` | kept; the declaration *names* are identical on both sides |
| `members` | `interactions` | kept as a mapping; the entry *names* are identical on both sides |

### 4.2 Interaction scope (per entry under `members` → `interactions`)

| 3.0.0 field | 4.0.0 field | change in meaning |
|---|---|---|
| `kind` | `interaction` | renamed; value rewritten through the closed pair `property` → `observation`, `event` → `notification` |
| `description` | `purpose` | renamed only |
| `type` | `value` | renamed only; still the name of a declaration in `types` |
| `availability` | `availability` | kept, same value |
| `access` | *(none)* | **retired**; see section 5 |

### 4.3 Declaration scope (per entry under `types`, keyed by the 3.0.0 `kind`)

| 3.0.0 `kind` | 4.0.0 `form` | 3.0.0 keys | 4.0.0 keys | change in meaning |
|---|---|---|---|---|
| `bytes` | `octets` | `kind`, `max_bytes` | `form`, `limit` | form renamed to `octets`, bound renamed to `limit`, value kept |
| `enum` | `enum` | `kind`, `values` | `form`, `symbols` | `values` → `symbols`; the symbol-name-to-integer table is kept unchanged, including the numbering |
| `record` | `struct` | `kind`, `fields` | `form`, `fields` | `fields` kept; each field spec changes as in 4.4 |
| `scalar` | `number` | `kind`, `base`, `range`, `unit` | `form`, `representation`, `bounds`, `unit` | `base` → `representation`, `range` → `bounds`; both values kept, including `unit` where present |
| `sequence` | `list` | `kind`, `items`, `max_items` | `form`, `element`, `limit` | `items` → `element`, `max_items` → `limit`, both values kept |
| `text` | `text` | `kind`, `max_bytes` | `form`, `limit` | bound renamed, value kept |
| `union` | `choice` | `kind`, `variants` | `form`, `alternatives` | `variants` → `alternatives`; the branch-name-to-type table is kept unchanged |

### 4.4 Struct field scope (per entry under a `record` → `struct` declaration's `fields`)

| 3.0.0 field | 4.0.0 field | change in meaning |
|---|---|---|
| `type` | `type` | kept, same value |
| `required` | `presence` | renamed **and** re-spelled: a JSON boolean `true`/`false` becomes the closed pair `"required"`/`"optional"`. This is the only place the projection touches a value's *type*, and it is total: `2925` of `2925` field specs convert with no third case |

## 5. The retired field, and where the register is silent

`access` is the one field the projection does not carry forward. Measured: it appears on
`205` of the `410` predecessor interaction
entries, always with the single value `"read"`, and always on entries whose `kind` was
`property` (the `event` entries never carried it). It appears nowhere in any of the 25
dialect4 documents.

Disposition: **retired by the dialect change**, not relocated. The read-only character it
recorded per member is now asserted once per document instead of once per member: every
dialect4 contract states in its `purpose` string that it is read-only declarative data and
not runtime authority. The move from a per-member boolean-ish marker to a document-level
statement is the semantic content of the retirement, and it is a real loss of granularity —
the 3.0.0 tree said *which* members were read-addressed, the 4.0.0 tree says the whole
document is declarative. Since every predecessor `property` entry carried `access: read` and
no entry carried any other value, nothing distinguishing was lost within these 25 documents.

Register coverage: `relocation-register.csv` has `99` rows and **no row covers this
field or any `collection-4.0.0/` path** (`0` path matches). Its `disposition`
vocabulary is `ARCHIVE`, `CONSOLIDATE`, `EXTERNALIZE`, `PRESERVE`, none of which describes a
key renamed inside a contract document. This is recorded as a gap in the register rather than
stretched to `PRESERVE`.

## 6. Per-contract entries

One section per tracked contract document, `25` sections. Each names both blobs in
full, states the counts measured from that pair alone, lists only the mapping rows whose old
field actually occurs in *that* predecessor, and gives the before/after semantic statement.
A row absent from a section means the field does not occur in that document, not that it was
forgotten.

### ecosystem

#### ecosystem_01

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/ecosystem_01.json` |
| blob at `b3ee4be` | `66faa35a38014c931310956d8979794a9316520d` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/ecosystem_01.json` |
| predecessor blob at `b3ee4be` | `c62425bd622b7b566d170fced8a552dce270f43b` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/ecosystem_01.json` |
| measured counts | 38 declarations, 20 interactions (10 observation / 10 notification), 21 struct declarations carrying 142 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (sequence) | `kind` | `form` | renamed to `form`; value `sequence` → `list` |
| declaration (sequence) | `items` | `element` | renamed |
| declaration (sequence) | `max_items` | `limit` | renamed |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 10 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/ecosystem_01.json` (blob `c62425bd622b`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.ecosystem_01` at version `4.0.0`: 38 type declarations keyed by `kind` in {bytes, enum, record, sequence, text, union}, and 20 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 10 of them.

After: At `collection-4.0.0/dialect4/contracts/ecosystem_01.json` (blob `66faa35a3801`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 38 declaration names and the same 20 interaction names, keyed by `form` in {choice, enum, list, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 20 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.ecosystem_01` -> `identity` `org.zarc_labs.oaif.collection.ecosystem_01` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### ecosystem_02

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/ecosystem_02.json` |
| blob at `b3ee4be` | `979e25f8d52407a42ecae61ab679fe9c0a61b118` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/ecosystem_02.json` |
| predecessor blob at `b3ee4be` | `b42c0515af3fab39379a8a47081a0e6bcd6d234c` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/ecosystem_02.json` |
| measured counts | 24 declarations, 10 interactions (5 observation / 5 notification), 11 struct declarations carrying 72 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (sequence) | `kind` | `form` | renamed to `form`; value `sequence` → `list` |
| declaration (sequence) | `items` | `element` | renamed |
| declaration (sequence) | `max_items` | `limit` | renamed |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 5 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/ecosystem_02.json` (blob `b42c0515af3f`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.ecosystem_02` at version `4.0.0`: 24 type declarations keyed by `kind` in {bytes, enum, record, scalar, sequence, text, union}, and 10 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 5 of them.

After: At `collection-4.0.0/dialect4/contracts/ecosystem_02.json` (blob `979e25f8d524`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 24 declaration names and the same 10 interaction names, keyed by `form` in {choice, enum, list, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 10 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.ecosystem_02` -> `identity` `org.zarc_labs.oaif.collection.ecosystem_02` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

### emerging

#### emerging_01

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/emerging_01.json` |
| blob at `b3ee4be` | `dd769e514d70036024114dd782e915a8a793dd79` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/emerging_01.json` |
| predecessor blob at `b3ee4be` | `5688c2ed8c616622685067d10913995b7de8c242` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/emerging_01.json` |
| measured counts | 44 declarations, 20 interactions (10 observation / 10 notification), 21 struct declarations carrying 142 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (sequence) | `kind` | `form` | renamed to `form`; value `sequence` → `list` |
| declaration (sequence) | `items` | `element` | renamed |
| declaration (sequence) | `max_items` | `limit` | renamed |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 10 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/emerging_01.json` (blob `5688c2ed8c61`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.emerging_01` at version `4.0.0`: 44 type declarations keyed by `kind` in {bytes, enum, record, scalar, sequence, text, union}, and 20 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 10 of them.

After: At `collection-4.0.0/dialect4/contracts/emerging_01.json` (blob `dd769e514d70`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 44 declaration names and the same 20 interaction names, keyed by `form` in {choice, enum, list, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 20 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.emerging_01` -> `identity` `org.zarc_labs.oaif.collection.emerging_01` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### emerging_02

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/emerging_02.json` |
| blob at `b3ee4be` | `9445ec8c32b4eafe181298ce2a0f748de3922e0e` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/emerging_02.json` |
| predecessor blob at `b3ee4be` | `7c0df1b3658db2863cf602b7e97308b98f55d899` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/emerging_02.json` |
| measured counts | 33 declarations, 16 interactions (8 observation / 8 notification), 17 struct declarations carrying 114 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (sequence) | `kind` | `form` | renamed to `form`; value `sequence` → `list` |
| declaration (sequence) | `items` | `element` | renamed |
| declaration (sequence) | `max_items` | `limit` | renamed |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 8 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/emerging_02.json` (blob `7c0df1b3658d`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.emerging_02` at version `4.0.0`: 33 type declarations keyed by `kind` in {bytes, enum, record, scalar, sequence, text, union}, and 16 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 8 of them.

After: At `collection-4.0.0/dialect4/contracts/emerging_02.json` (blob `9445ec8c32b4`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 33 declaration names and the same 16 interaction names, keyed by `form` in {choice, enum, list, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 16 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.emerging_02` -> `identity` `org.zarc_labs.oaif.collection.emerging_02` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

### engineering_twin

#### engineering_twin_01

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/engineering_twin_01.json` |
| blob at `b3ee4be` | `b121c167e11813669d9a584bb2a3384ff3fb7b9f` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/engineering_twin_01.json` |
| predecessor blob at `b3ee4be` | `546fc6333f63341c03195efbf77d2cb4811c510c` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/engineering_twin_01.json` |
| measured counts | 44 declarations, 20 interactions (10 observation / 10 notification), 21 struct declarations carrying 142 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (sequence) | `kind` | `form` | renamed to `form`; value `sequence` → `list` |
| declaration (sequence) | `items` | `element` | renamed |
| declaration (sequence) | `max_items` | `limit` | renamed |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 10 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/engineering_twin_01.json` (blob `546fc6333f63`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.engineering_twin_01` at version `4.0.0`: 44 type declarations keyed by `kind` in {bytes, enum, record, scalar, sequence, text, union}, and 20 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 10 of them.

After: At `collection-4.0.0/dialect4/contracts/engineering_twin_01.json` (blob `b121c167e118`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 44 declaration names and the same 20 interaction names, keyed by `form` in {choice, enum, list, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 20 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.engineering_twin_01` -> `identity` `org.zarc_labs.oaif.collection.engineering_twin_01` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### engineering_twin_02

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/engineering_twin_02.json` |
| blob at `b3ee4be` | `7567a6c0b36cb5afe1804852524e4c10086867fe` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/engineering_twin_02.json` |
| predecessor blob at `b3ee4be` | `724eb2275bd6f9e2aa4ebae59dff93964b4e8a75` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/engineering_twin_02.json` |
| measured counts | 41 declarations, 20 interactions (10 observation / 10 notification), 21 struct declarations carrying 142 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (sequence) | `kind` | `form` | renamed to `form`; value `sequence` → `list` |
| declaration (sequence) | `items` | `element` | renamed |
| declaration (sequence) | `max_items` | `limit` | renamed |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 10 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/engineering_twin_02.json` (blob `724eb2275bd6`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.engineering_twin_02` at version `4.0.0`: 41 type declarations keyed by `kind` in {bytes, enum, record, scalar, sequence, text, union}, and 20 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 10 of them.

After: At `collection-4.0.0/dialect4/contracts/engineering_twin_02.json` (blob `7567a6c0b36c`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 41 declaration names and the same 20 interaction names, keyed by `form` in {choice, enum, list, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 20 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.engineering_twin_02` -> `identity` `org.zarc_labs.oaif.collection.engineering_twin_02` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### engineering_twin_03

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/engineering_twin_03.json` |
| blob at `b3ee4be` | `05a28477b1708182000a01d4112e0ea8b4e6e71a` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/engineering_twin_03.json` |
| predecessor blob at `b3ee4be` | `6cca3929e698167dd405b0c552104408f7c4251e` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/engineering_twin_03.json` |
| measured counts | 37 declarations, 20 interactions (10 observation / 10 notification), 21 struct declarations carrying 142 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 10 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/engineering_twin_03.json` (blob `6cca3929e698`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.engineering_twin_03` at version `4.0.0`: 37 type declarations keyed by `kind` in {bytes, enum, record, text, union}, and 20 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 10 of them.

After: At `collection-4.0.0/dialect4/contracts/engineering_twin_03.json` (blob `05a28477b170`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 37 declaration names and the same 20 interaction names, keyed by `form` in {choice, enum, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 20 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.engineering_twin_03` -> `identity` `org.zarc_labs.oaif.collection.engineering_twin_03` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### engineering_twin_04

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/engineering_twin_04.json` |
| blob at `b3ee4be` | `9c20b6612692e807854cef2312dcf10917910ff2` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/engineering_twin_04.json` |
| predecessor blob at `b3ee4be` | `89f59e0d33159e9b400e6055c192a773b971614d` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/engineering_twin_04.json` |
| measured counts | 39 declarations, 20 interactions (10 observation / 10 notification), 21 struct declarations carrying 142 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (sequence) | `kind` | `form` | renamed to `form`; value `sequence` → `list` |
| declaration (sequence) | `items` | `element` | renamed |
| declaration (sequence) | `max_items` | `limit` | renamed |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 10 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/engineering_twin_04.json` (blob `89f59e0d3315`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.engineering_twin_04` at version `4.0.0`: 39 type declarations keyed by `kind` in {bytes, enum, record, scalar, sequence, text, union}, and 20 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 10 of them.

After: At `collection-4.0.0/dialect4/contracts/engineering_twin_04.json` (blob `9c20b6612692`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 39 declaration names and the same 20 interaction names, keyed by `form` in {choice, enum, list, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 20 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.engineering_twin_04` -> `identity` `org.zarc_labs.oaif.collection.engineering_twin_04` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

### foundation_oa

#### foundation_oa_01

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/foundation_oa_01.json` |
| blob at `b3ee4be` | `8bd7932be2aca7ddca73102098b3e0e694926ebe` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/foundation_oa_01.json` |
| predecessor blob at `b3ee4be` | `2691e6daea791cdc8c94750dc717cd9fe685673e` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/foundation_oa_01.json` |
| measured counts | 39 declarations, 20 interactions (10 observation / 10 notification), 21 struct declarations carrying 142 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (sequence) | `kind` | `form` | renamed to `form`; value `sequence` → `list` |
| declaration (sequence) | `items` | `element` | renamed |
| declaration (sequence) | `max_items` | `limit` | renamed |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 10 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/foundation_oa_01.json` (blob `2691e6daea79`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.foundation_oa_01` at version `4.0.0`: 39 type declarations keyed by `kind` in {bytes, enum, record, scalar, sequence, text, union}, and 20 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 10 of them.

After: At `collection-4.0.0/dialect4/contracts/foundation_oa_01.json` (blob `8bd7932be2ac`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 39 declaration names and the same 20 interaction names, keyed by `form` in {choice, enum, list, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 20 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.foundation_oa_01` -> `identity` `org.zarc_labs.oaif.collection.foundation_oa_01` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### foundation_oa_02

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/foundation_oa_02.json` |
| blob at `b3ee4be` | `e36aebfad0aa9ba60eee38ac8df736b094785e8c` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/foundation_oa_02.json` |
| predecessor blob at `b3ee4be` | `2f8ae57c92fb15624df252a011c69e83f931939c` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/foundation_oa_02.json` |
| measured counts | 13 declarations, 4 interactions (2 observation / 2 notification), 5 struct declarations carrying 30 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 2 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/foundation_oa_02.json` (blob `2f8ae57c92fb`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.foundation_oa_02` at version `4.0.0`: 13 type declarations keyed by `kind` in {bytes, enum, record, text, union}, and 4 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 2 of them.

After: At `collection-4.0.0/dialect4/contracts/foundation_oa_02.json` (blob `e36aebfad0aa`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 13 declaration names and the same 4 interaction names, keyed by `form` in {choice, enum, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 4 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.foundation_oa_02` -> `identity` `org.zarc_labs.oaif.collection.foundation_oa_02` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

### foundation_st

#### foundation_st_01

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/foundation_st_01.json` |
| blob at `b3ee4be` | `7c686b2593a2e187ac29e6ee640c20b037ab6096` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/foundation_st_01.json` |
| predecessor blob at `b3ee4be` | `9529450359e9f132ee0cec6df502aa605d77f725` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/foundation_st_01.json` |
| measured counts | 38 declarations, 20 interactions (10 observation / 10 notification), 21 struct declarations carrying 142 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 10 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/foundation_st_01.json` (blob `9529450359e9`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.foundation_st_01` at version `4.0.0`: 38 type declarations keyed by `kind` in {bytes, enum, record, scalar, text, union}, and 20 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 10 of them.

After: At `collection-4.0.0/dialect4/contracts/foundation_st_01.json` (blob `7c686b2593a2`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 38 declaration names and the same 20 interaction names, keyed by `form` in {choice, enum, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 20 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.foundation_st_01` -> `identity` `org.zarc_labs.oaif.collection.foundation_st_01` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### foundation_st_02

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/foundation_st_02.json` |
| blob at `b3ee4be` | `71752acc99805ae4fc4803ab9d188ad92bb73e2d` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/foundation_st_02.json` |
| predecessor blob at `b3ee4be` | `24adf12a5c30b243ab768fefdac679372eae16dd` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/foundation_st_02.json` |
| measured counts | 19 declarations, 8 interactions (4 observation / 4 notification), 9 struct declarations carrying 58 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 4 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/foundation_st_02.json` (blob `24adf12a5c30`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.foundation_st_02` at version `4.0.0`: 19 type declarations keyed by `kind` in {bytes, enum, record, text, union}, and 8 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 4 of them.

After: At `collection-4.0.0/dialect4/contracts/foundation_st_02.json` (blob `71752acc9980`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 19 declaration names and the same 8 interaction names, keyed by `form` in {choice, enum, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 8 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.foundation_st_02` -> `identity` `org.zarc_labs.oaif.collection.foundation_st_02` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

### foundation_x

#### foundation_x_01

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/foundation_x_01.json` |
| blob at `b3ee4be` | `21a62930128af3449f6fea4309261b9d591d028b` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/foundation_x_01.json` |
| predecessor blob at `b3ee4be` | `7c437c5402f7544bdb0253080285a056c6208faa` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/foundation_x_01.json` |
| measured counts | 25 declarations, 12 interactions (6 observation / 6 notification), 13 struct declarations carrying 86 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 6 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/foundation_x_01.json` (blob `7c437c5402f7`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.foundation_x_01` at version `4.0.0`: 25 type declarations keyed by `kind` in {bytes, enum, record, text, union}, and 12 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 6 of them.

After: At `collection-4.0.0/dialect4/contracts/foundation_x_01.json` (blob `21a62930128a`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 25 declaration names and the same 12 interaction names, keyed by `form` in {choice, enum, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 12 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.foundation_x_01` -> `identity` `org.zarc_labs.oaif.collection.foundation_x_01` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

### foundation_za

#### foundation_za_01

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/foundation_za_01.json` |
| blob at `b3ee4be` | `36abac1d2d5333438eb44005944bf054dab73dba` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/foundation_za_01.json` |
| predecessor blob at `b3ee4be` | `151270d52ef064caf1d70c415dbe781aa6977115` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/foundation_za_01.json` |
| measured counts | 40 declarations, 20 interactions (10 observation / 10 notification), 21 struct declarations carrying 142 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 10 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/foundation_za_01.json` (blob `151270d52ef0`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.foundation_za_01` at version `4.0.0`: 40 type declarations keyed by `kind` in {bytes, enum, record, scalar, text, union}, and 20 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 10 of them.

After: At `collection-4.0.0/dialect4/contracts/foundation_za_01.json` (blob `36abac1d2d53`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 40 declaration names and the same 20 interaction names, keyed by `form` in {choice, enum, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 20 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.foundation_za_01` -> `identity` `org.zarc_labs.oaif.collection.foundation_za_01` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### foundation_za_02

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/foundation_za_02.json` |
| blob at `b3ee4be` | `9344305ee74713bf61e8cd80a384fbb63cef9742` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/foundation_za_02.json` |
| predecessor blob at `b3ee4be` | `fbed479a8cbad76b5b5946c4eebc53b7756ba902` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/foundation_za_02.json` |
| measured counts | 19 declarations, 8 interactions (4 observation / 4 notification), 9 struct declarations carrying 58 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 4 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/foundation_za_02.json` (blob `fbed479a8cba`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.foundation_za_02` at version `4.0.0`: 19 type declarations keyed by `kind` in {bytes, enum, record, text, union}, and 8 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 4 of them.

After: At `collection-4.0.0/dialect4/contracts/foundation_za_02.json` (blob `9344305ee747`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 19 declaration names and the same 8 interaction names, keyed by `form` in {choice, enum, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 8 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.foundation_za_02` -> `identity` `org.zarc_labs.oaif.collection.foundation_za_02` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

### vehicle_domain

#### vehicle_domain_01

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/vehicle_domain_01.json` |
| blob at `b3ee4be` | `3ae202b97c42b42423955032bc1d0930c2ee6f37` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/vehicle_domain_01.json` |
| predecessor blob at `b3ee4be` | `57ac989ebd93b1df5c5262e73ef51f1e34ae655c` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `485c913` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/vehicle_domain_01.json` |
| measured counts | 38 declarations, 18 interactions (9 observation / 9 notification), 19 struct declarations carrying 128 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 9 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/vehicle_domain_01.json` (blob `57ac989ebd93`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.vehicle_domain_01` at version `4.0.0`: 38 type declarations keyed by `kind` in {bytes, enum, record, scalar, text, union}, and 18 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 9 of them.

After: At `collection-4.0.0/dialect4/contracts/vehicle_domain_01.json` (blob `3ae202b97c42`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 38 declaration names and the same 18 interaction names, keyed by `form` in {choice, enum, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 18 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.vehicle_domain_01` -> `identity` `org.zarc_labs.oaif.collection.vehicle_domain_01` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### vehicle_domain_02

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/vehicle_domain_02.json` |
| blob at `b3ee4be` | `770aef4a64f1dbe8976726c87fcf8855f1db5842` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/vehicle_domain_02.json` |
| predecessor blob at `b3ee4be` | `7cfa7a3f074054883288716a6915416714ed6859` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `485c913` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/vehicle_domain_02.json` |
| measured counts | 44 declarations, 18 interactions (9 observation / 9 notification), 19 struct declarations carrying 128 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 9 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/vehicle_domain_02.json` (blob `7cfa7a3f0740`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.vehicle_domain_02` at version `4.0.0`: 44 type declarations keyed by `kind` in {bytes, enum, record, scalar, text, union}, and 18 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 9 of them.

After: At `collection-4.0.0/dialect4/contracts/vehicle_domain_02.json` (blob `770aef4a64f1`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 44 declaration names and the same 18 interaction names, keyed by `form` in {choice, enum, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 18 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.vehicle_domain_02` -> `identity` `org.zarc_labs.oaif.collection.vehicle_domain_02` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### vehicle_domain_03

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/vehicle_domain_03.json` |
| blob at `b3ee4be` | `68fec61e1cb3afe07cd77e2853baf6881134f6d9` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/vehicle_domain_03.json` |
| predecessor blob at `b3ee4be` | `fdd32f9dc8e4c8096500976333577827dcbbbf76` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `485c913` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/vehicle_domain_03.json` |
| measured counts | 38 declarations, 18 interactions (9 observation / 9 notification), 19 struct declarations carrying 128 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (sequence) | `kind` | `form` | renamed to `form`; value `sequence` → `list` |
| declaration (sequence) | `items` | `element` | renamed |
| declaration (sequence) | `max_items` | `limit` | renamed |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 9 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/vehicle_domain_03.json` (blob `fdd32f9dc8e4`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.vehicle_domain_03` at version `4.0.0`: 38 type declarations keyed by `kind` in {bytes, enum, record, scalar, sequence, text, union}, and 18 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 9 of them.

After: At `collection-4.0.0/dialect4/contracts/vehicle_domain_03.json` (blob `68fec61e1cb3`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 38 declaration names and the same 18 interaction names, keyed by `form` in {choice, enum, list, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 18 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.vehicle_domain_03` -> `identity` `org.zarc_labs.oaif.collection.vehicle_domain_03` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### vehicle_domain_04

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/vehicle_domain_04.json` |
| blob at `b3ee4be` | `af3d91bd81b418e998925945b395373c6a7d8e41` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/vehicle_domain_04.json` |
| predecessor blob at `b3ee4be` | `3449d6bf23340dd135fa97b378398c326fad9a6d` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `485c913` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/vehicle_domain_04.json` |
| measured counts | 38 declarations, 18 interactions (9 observation / 9 notification), 19 struct declarations carrying 128 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 9 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/vehicle_domain_04.json` (blob `3449d6bf2334`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.vehicle_domain_04` at version `4.0.0`: 38 type declarations keyed by `kind` in {bytes, enum, record, scalar, text, union}, and 18 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 9 of them.

After: At `collection-4.0.0/dialect4/contracts/vehicle_domain_04.json` (blob `af3d91bd81b4`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 38 declaration names and the same 18 interaction names, keyed by `form` in {choice, enum, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 18 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.vehicle_domain_04` -> `identity` `org.zarc_labs.oaif.collection.vehicle_domain_04` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

### vehicle_lifecycle

#### vehicle_lifecycle_01

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/vehicle_lifecycle_01.json` |
| blob at `b3ee4be` | `7de0b62edcf0be0e4b8cf6fd59f0761c7a5e940a` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/vehicle_lifecycle_01.json` |
| predecessor blob at `b3ee4be` | `513ef6ce3203a4d7e87ea3eab7698cb4aa1dc6f4` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/vehicle_lifecycle_01.json` |
| measured counts | 41 declarations, 20 interactions (10 observation / 10 notification), 21 struct declarations carrying 142 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (sequence) | `kind` | `form` | renamed to `form`; value `sequence` → `list` |
| declaration (sequence) | `items` | `element` | renamed |
| declaration (sequence) | `max_items` | `limit` | renamed |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 10 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/vehicle_lifecycle_01.json` (blob `513ef6ce3203`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.vehicle_lifecycle_01` at version `4.0.0`: 41 type declarations keyed by `kind` in {bytes, enum, record, scalar, sequence, text, union}, and 20 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 10 of them.

After: At `collection-4.0.0/dialect4/contracts/vehicle_lifecycle_01.json` (blob `7de0b62edcf0`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 41 declaration names and the same 20 interaction names, keyed by `form` in {choice, enum, list, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 20 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.vehicle_lifecycle_01` -> `identity` `org.zarc_labs.oaif.collection.vehicle_lifecycle_01` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### vehicle_lifecycle_02

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/vehicle_lifecycle_02.json` |
| blob at `b3ee4be` | `e78eb415f7079e1ee4c397f96c1643245233cd97` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/vehicle_lifecycle_02.json` |
| predecessor blob at `b3ee4be` | `4cbf377d50f6117346b4ec635289898788d33e6e` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/vehicle_lifecycle_02.json` |
| measured counts | 43 declarations, 20 interactions (10 observation / 10 notification), 21 struct declarations carrying 142 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (sequence) | `kind` | `form` | renamed to `form`; value `sequence` → `list` |
| declaration (sequence) | `items` | `element` | renamed |
| declaration (sequence) | `max_items` | `limit` | renamed |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 10 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/vehicle_lifecycle_02.json` (blob `4cbf377d50f6`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.vehicle_lifecycle_02` at version `4.0.0`: 43 type declarations keyed by `kind` in {bytes, enum, record, scalar, sequence, text, union}, and 20 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 10 of them.

After: At `collection-4.0.0/dialect4/contracts/vehicle_lifecycle_02.json` (blob `e78eb415f707`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 43 declaration names and the same 20 interaction names, keyed by `form` in {choice, enum, list, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 20 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.vehicle_lifecycle_02` -> `identity` `org.zarc_labs.oaif.collection.vehicle_lifecycle_02` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### vehicle_lifecycle_03

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/vehicle_lifecycle_03.json` |
| blob at `b3ee4be` | `da17c70d0f456c58957455f29bcfa687f807dc41` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/vehicle_lifecycle_03.json` |
| predecessor blob at `b3ee4be` | `03f9e4099461477ccceeeb89a246056d3338c950` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/vehicle_lifecycle_03.json` |
| measured counts | 23 declarations, 10 interactions (5 observation / 5 notification), 11 struct declarations carrying 72 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 5 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/vehicle_lifecycle_03.json` (blob `03f9e4099461`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.vehicle_lifecycle_03` at version `4.0.0`: 23 type declarations keyed by `kind` in {bytes, enum, record, scalar, text, union}, and 10 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 5 of them.

After: At `collection-4.0.0/dialect4/contracts/vehicle_lifecycle_03.json` (blob `da17c70d0f45`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 23 declaration names and the same 10 interaction names, keyed by `form` in {choice, enum, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 10 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.vehicle_lifecycle_03` -> `identity` `org.zarc_labs.oaif.collection.vehicle_lifecycle_03` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

### vehicle_semantics

#### vehicle_semantics_01

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/vehicle_semantics_01.json` |
| blob at `b3ee4be` | `0b0bd8391fe42b324f8b432ce2dffd9507fc0e2d` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/vehicle_semantics_01.json` |
| predecessor blob at `b3ee4be` | `004c0a86ee4d3f64bdd07a0fc35b6934370e3b92` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/vehicle_semantics_01.json` |
| measured counts | 43 declarations, 20 interactions (10 observation / 10 notification), 21 struct declarations carrying 144 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (sequence) | `kind` | `form` | renamed to `form`; value `sequence` → `list` |
| declaration (sequence) | `items` | `element` | renamed |
| declaration (sequence) | `max_items` | `limit` | renamed |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 10 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/vehicle_semantics_01.json` (blob `004c0a86ee4d`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.vehicle_semantics_01` at version `4.0.0`: 43 type declarations keyed by `kind` in {bytes, enum, record, scalar, sequence, text, union}, and 20 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 10 of them.

After: At `collection-4.0.0/dialect4/contracts/vehicle_semantics_01.json` (blob `0b0bd8391fe4`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 43 declaration names and the same 20 interaction names, keyed by `form` in {choice, enum, list, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 20 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.vehicle_semantics_01` -> `identity` `org.zarc_labs.oaif.collection.vehicle_semantics_01` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### vehicle_semantics_02

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/vehicle_semantics_02.json` |
| blob at `b3ee4be` | `ea290154542e34f99ded3f95f78f57cb24010b3c` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/vehicle_semantics_02.json` |
| predecessor blob at `b3ee4be` | `a762bb9cfe5052bb5c0cddbf4a806ae0d2563078` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/vehicle_semantics_02.json` |
| measured counts | 45 declarations, 20 interactions (10 observation / 10 notification), 21 struct declarations carrying 145 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (sequence) | `kind` | `form` | renamed to `form`; value `sequence` → `list` |
| declaration (sequence) | `items` | `element` | renamed |
| declaration (sequence) | `max_items` | `limit` | renamed |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 10 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/vehicle_semantics_02.json` (blob `a762bb9cfe50`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.vehicle_semantics_02` at version `4.0.0`: 45 type declarations keyed by `kind` in {bytes, enum, record, scalar, sequence, text, union}, and 20 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 10 of them.

After: At `collection-4.0.0/dialect4/contracts/vehicle_semantics_02.json` (blob `ea290154542e`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 45 declaration names and the same 20 interaction names, keyed by `form` in {choice, enum, list, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 20 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.vehicle_semantics_02` -> `identity` `org.zarc_labs.oaif.collection.vehicle_semantics_02` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

#### vehicle_semantics_03

| aspect | value |
|---|---|
| 4.0.0 document | `collection-4.0.0/dialect4/contracts/vehicle_semantics_03.json` |
| blob at `b3ee4be` | `2e118982ad58af07337baef51a635a1acc9014e7` |
| declared format | `oaif/4.0.0` |
| predecessor path | `collection-4.0.0/contracts/vehicle_semantics_03.json` |
| predecessor blob at `b3ee4be` | `1febef4ab48c10cd328ae018bfe053734cf03c63` |
| predecessor format | `oaif/3.0.0` |
| predecessor introduced by | `2f2a57f` |
| predecessor last changed by | `db6c0cb` |
| provenance command | `git rev-parse b3ee4be:collection-4.0.0/contracts/vehicle_semantics_03.json` |
| measured counts | 23 declarations, 10 interactions (5 observation / 5 notification), 11 struct declarations carrying 72 fields |

Field mapping observed in this pair:

| scope | 3.0.0 field | 4.0.0 field | note |
|---|---|---|---|
| document | `format` | `format` | key kept |
| document | `id` | `identity` | renamed |
| document | `version` | `revision` | renamed |
| document | `description` | `purpose` | renamed |
| document | `types` | `types` | key kept |
| document | `members` | `interactions` | renamed |
| interaction | `kind` | `interaction` | renamed; value pair `property`→`observation`, `event`→`notification` |
| interaction | `description` | `purpose` | renamed |
| interaction | `type` | `value` | renamed |
| interaction | `availability` | `availability` | key kept |
| declaration (bytes) | `kind` | `form` | renamed to `form`; value `bytes` → `octets` |
| declaration (bytes) | `max_bytes` | `limit` | renamed |
| declaration (enum) | `kind` | `form` | renamed to `form`; value `enum` → `enum` |
| declaration (enum) | `values` | `symbols` | renamed |
| declaration (record) | `kind` | `form` | renamed to `form`; value `record` → `struct` |
| declaration (record) | `fields` | `fields` | key kept |
| declaration (scalar) | `kind` | `form` | renamed to `form`; value `scalar` → `number` |
| declaration (scalar) | `base` | `representation` | renamed |
| declaration (scalar) | `range` | `bounds` | renamed |
| declaration (scalar) | `unit` | `unit` | key kept |
| declaration (text) | `kind` | `form` | renamed to `form`; value `text` → `text` |
| declaration (text) | `max_bytes` | `limit` | renamed |
| declaration (union) | `kind` | `form` | renamed to `form`; value `union` → `choice` |
| declaration (union) | `variants` | `alternatives` | renamed |
| declaration_field (record) | `required` | `presence` | renamed and re-spelled boolean→closed pair |
| declaration_field (record) | `type` | `type` | key kept |

Retired here: `access` on 5 interaction entries, value `read`. Disposition `RETIRED_IN_DIALECT`. No row in governance/relocation/relocation-register.csv names this field; its path column addresses repository files only.

Semantic statement — before: At `collection-4.0.0/contracts/vehicle_semantics_03.json` (blob `1febef4ab48c`, format `oaif/3.0.0`) this document asserted a 3.0.0-dialect interface catalogue named `org.zarc_labs.oaif.collection.vehicle_semantics_03` at version `4.0.0`: 23 type declarations keyed by `kind` in {bytes, enum, record, scalar, text, union}, and 10 entries under `members` each keyed by `kind` in {event, property}, `description`, `type` and `availability`, with `access` recorded on 5 of them.

After: At `collection-4.0.0/dialect4/contracts/vehicle_semantics_03.json` (blob `2e118982ad58`, format `oaif/4.0.0`) the same catalogue asserts the identical closure under dialect4 names: the same 23 declaration names and the same 10 interaction names, keyed by `form` in {choice, enum, number, octets, struct, text} and `interaction` in {notification, observation}; `access` is absent from all 10 interactions. Parsing both documents at b3ee4be and applying the recorded vocabulary reproduces this document field for field, so no retained assertion changed value.

Preserved evidence: `id` `org.zarc_labs.oaif.collection.vehicle_semantics_03` -> `identity` `org.zarc_labs.oaif.collection.vehicle_semantics_03` and `version` `4.0.0` -> `revision` `4.0.0` carry the same strings; the document statement under `description` is byte-equal to the one under `purpose`.

## 7. Re-deriving the reconstruction

The relation asserted in section 4 is not a summary; it is a function. For each of the 25
pairs, parse both documents at the revision named at the top of this file, apply the
vocabulary to the predecessor, and compare to the committed 4.0.0 document. The gate
`tests/test_contract_crosswalk.py::test_xwalk_projection_reproduces_every_current_document`
does exactly that and reports the first differing declaration. A reader wanting to check one
pair by hand needs only:

```sh
git show b3ee4be:collection-4.0.0/contracts/ecosystem_01.json    # predecessor
git show b3ee4be:collection-4.0.0/dialect4/contracts/ecosystem_01.json  # result
```

## 8. What this document does not establish

- It does not say the 4.0.0 dialect is better, correct, or finished; it says the two trees
  relate by the published vocabulary, exactly.
- It does not record a rename by git. The predecessor link is basename correspondence plus the
  value-exact reconstruction, and both directories remain tracked at the measured revision.
- It does not describe any review, approval, admission, or rights decision, and it states no
  conformance or certification outcome.
- It does not claim the 3.0.0 tag is the source of these documents; the measured source is
  `2f2a57f` plus `485c913` on the 4.0.0 line.
- It does not close A03 by itself. The gate keeps it from drifting; whether A03 reads PARTIAL
  or not is the acceptance matrix's business, and this document does not edit it.

