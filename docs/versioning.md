# Versioning policy

This document states which version categories OAIF recognizes, the identifier that carries each one,
and what a release has to touch. It is a description of the authority model the repository enforces,
not a claim about product maturity: no release here is approved, independently reviewed or qualified
by this document, and `python -m oaif baseline-verify` and the completion register remain the records
of what has actually been checked.

## 1. Eight categories, eight carriers

A version figure means something different depending on the question it answers. Collapsing those
questions onto one literal makes every release a tree-wide edit, so each category below has its own
identifier and its own change trigger.

| # | Category | Carried by | Changes when |
| --- | --- | --- | --- |
| 1 | Release | `VERSION` at the repository root, generated into `oaif/__init__.py` as `__version__` | a new candidate is packaged or announced |
| 2 | Freeze-record address | `oaif.baseline.MANIFEST`, which composes `governance/baseline-<release>.json` | the release it attests changes; a re-pin is a new address |
| 3 | Interface grammar identity | `oaif.GRAMMAR_IDENTITY`, written into every `oaif[.<kind>]/<identity>` format token | the grammar gains, drops or re-forms a construct |
| 4 | Schema `$id` major segment | `oaif.GRAMMAR_MAJOR`, the leading segment of `GRAMMAR_IDENTITY`, read as `/schemas/<major>/` | the grammar major changes |
| 5 | Conformance profile identity | `oaif.wire.PROFILE_VERSION`, bound from `GRAMMAR_IDENTITY` and re-exported by `oaif.models`, `oaif.profile_registry` and `oaif.register`, and by tools.native since owner decision G-3 quarantined that lane out of the package on 2026-12-23 | the profile set a slice conforms to changes |
| 6 | Interface contract version | each contract document's own `version` field | that contract changes, and never because OAIF released |
| 7 | External technology version | named pins that are other parties' numbers: `oaif.models.ASYNCAPI_SPEC_VERSION`, `oaif.profile_registry.FLATBUFFERS_SDK_VERSION`, `oaif.profile_registry.ONNXRUNTIME_SDK_SERIES`, `tools.native_pins.ONNXRUNTIME_SDK_INPUT` | the upstream release is re-reviewed, and never on an OAIF bump |
| 8 | Historical record version | identifiers frozen inside dated records: `v1.0.0` and `v3.0.0` mentions, the mission file name `governance/missions/oaif-3.0.0-global-sdv-mission.md`, research/ rows | never; rewriting one falsifies the record that holds it |

Categories 1 and 2 share a value because a freeze record is addressed to the candidate it attests. They
are listed separately because they are edited separately: the address is a file name a reader cites, and
its 52 checked-in spellings are the reason a patch release is a governance act rather than a rename.

Categories 3, 4 and 5 move together, because a schema address, a format token and a profile identity all
name the same dialect. Category 3 is the declaration and categories 4 and 5 are derivations of it.

## 2. Where each category is declared

`oaif/__init__.py` declares two constants and no more: `__version__` for the release category and
`GRAMMAR_IDENTITY` for the grammar category, with `GRAMMAR_MAJOR` derived from the second. Every other
version value in the package is either read from one of those two or names something that is not OAIF's
number at all. Nothing else in oaif/ binds `__version__` or `GRAMMAR_IDENTITY`;
`tests/test_version_authority.py` counts the declaration sites and refuses a second one.

The two constants are written separately, not derived from one another, on purpose. A patch release
speaks the grammar it shipped with, so the two figures agree at a grammar boundary and diverge
everywhere else, and a reader must not be able to mistake one for a form of the other.

An identity token in the OAIF namespace reads the grammar identity and never the release. The
derivation points are `oaif/wire.py` (`GRAMMAR_IDENTITY` bound as `PROFILE_VERSION`), the format
constants in `oaif/architecture.py`, `oaif/artifacts.py`, `oaif/baseline.py`, `oaif/digest_index.py`,
`oaif/extensions.py`, `oaif/payload.py`, `oaif/qualification.py`, `oaif/register.py`, `oaif/sdk.py`,
`oaif/sdk_emitters.py`, `oaif/status.py` and `oaif/tck.py`. A module that composes an identity from
`__version__` is reported as coupling the grammar to a release.

## 3. The release procedure

**Patch or minor release; the grammar is unchanged.**

1. Edit `VERSION`. It carries one line and nothing else.
2. Run `python tools/version_sync.py`. It validates the figure as `MAJOR.MINOR.PATCH`, rewrites the
   single `__version__` binding, and prints every other site it found with the reason it kept it. Add
   `--check` to a CI step to check the packaged metadata and current release gate record against `VERSION` without writing; exit status 1 means a release-bound record disagrees and 2 means the tool refused to act.
3. Re-pin the release-addressed freeze record and prepare a new controlled candidate gate record naming the version from `VERSION`. The record's embedded identity binds evidence to a specific release; it is not a second version authority. An old approved gate record must never be repinned to a new release by bulk substitution. The version check refuses a stale gate identity rather than transferring approvals.
4. Regenerate the records whose bytes are produced rather than authored, and re-run
   `python -m oaif baseline-verify` plus the specification suite from the release revision.

Grammar tokens, schema `$id` segments, `profile_version` values and the contract, external and
historical categories are untouched by these steps. That is the property the split exists to provide:
`tests/test_version_authority.py` gates a simulated patch bump and requires the grammar declaration and
every derived identity site to survive it character for character.

**Major release; the grammar changes.**

1. Change `oaif.GRAMMAR_IDENTITY` in `oaif/__init__.py`, in the commit that changes the grammar, and
   nowhere else.
2. Set `VERSION` to the release that carries the new grammar and run `python tools/version_sync.py`.
3. Run the suite. The grammar-category assertions read the identity from the declaration rather than
   restating it, so they list every format token, schema address, profile constraint and checked-in
   artifact still speaking the old dialect. Measured at the baseline revision `b2e702d79866ad94709fb7c55e52c2c57d22b25c`
   that surface is 373 occurrences across 199 files, of which the generator-reachable part is the SDK
   trees (`python -m oaif.sdk build`), the dialect-four projection
   (`python collection/dialect4/generate_collection.py`) and the
   governance records (`python -m oaif register-build`, `python -m oaif baseline-build`); the remainder
   is hand-authored in tck/, examples/, schemas/, conformance/, extensions/ and specification/.

A grammar change is meant to be expensive and visible. What the split removes is the cost of a release
that changes no grammar, not the review a grammar change needs.

## 4. What this mechanism does not claim

`VERSION` is an authoring-side file and it is not shipped. Three committed constraints make that
settlement rather than preference: packaging declares exactly one package, the dynamic version
directive resolves through `attr = "oaif.__version__"` and refuses any metadata string that restates
the figure, and the release-artifact gate accepts no wheel member outside the package and its
`dist-info` and no non-Python file inside it. A root file therefore appears in neither the sdist
payload the suite is willing to describe nor the wheel, and `oaif/VERSION` is excluded outright, so
the runtime has no `VERSION` to read. `oaif/__init__.py` is consequently the packaged authority and
`VERSION` is the authoring source it is generated from; the agreement between them is enforced in the
repository, and an installed copy carries only the result. Nothing here is a claim that the agreement
survives an edit made outside this checkout.

The tool regenerates the release literal only. It performs no migration, records no approval, and
verifies no artifact: `--check` compares two declarations, and a completed run says which sites it
wrote and which it preserved. A passing version-authority gate is an internal consistency statement
about identifiers. It does not say a contract is correct, that any qualification ran, or that a
release may be published; those remain with `governance/release-gates.json`, the completion register
and a decision made outside this repository.

## 5. Field aliases from the 3.0.0 grammar to the 4.0.0 dialect

The two grammars share no required root field name beyond `format`. The mapping is not a lookup this
repository expects a reader to reconstruct: it is committed once, as the `vocabulary` object of
`governance/relocation/dialect4-contract-crosswalk.json` — its `top_keys` member is the root-field table
below, `member_keys` the per-member renames, `kind_value` the interaction-sort values and `type_keys` the
per-form field names — and `tests/test_contract_crosswalk.py` re-derives it against the tracked bytes on
both sides rather than trusting the table. Measured at this revision:

| 3.0.0 root | 4.0.0 root | direction | what the dialect has no slot for |
| --- | --- | --- | --- |
| `id` | `identity` | rename | -- the 4.0.0 `identity` pattern drops the 3.0.0 two-segment floor |
| `version` | `revision` | rename | -- same three-component shape, unbounded components |
| `description` | `purpose` | rename | the 4.0.0 `purpose` carries no length ceiling |
| `members` | `interactions` | rename | `access` is gone: a member's read/write axis has no field, so `kind_value` maps `event` to `notification` and `property` to `observation` and the migration record counts 205 dropped access fields |
| `types` | `types` | kept | the container survives; `forms` renames the seven value forms and `type_keys` renames each form's fields |
| `format` | `format` | kept | the value moves from `oaif/3.0.0` to `oaif/4.0.0`, which is why the pair cannot validate one document |

Per-member renames are `member_keys` (`description` to `purpose`, `kind` to `interaction`, `type` to
`value`). Two discriminators move: a member's sort, which 3.0.0 spells `kind` and 4.0.0 spells
`interaction`, and a type's form, which the crosswalk gate names `OLD_DISCRIMINATOR = kind` against
`NEW_DISCRIMINATOR = form` with `forms` carrying the seven value-form renames.

Three 3.0.0 concepts have **no carrier** in the 4.0.0 dialect, and the crosswalk records their
disposition rather than inventing a slot for them:

- `access` (read/write) is dropped -- 205 occurrences across the 25 migrated contracts, counted by
  `counts.access_fields_dropped_total`. The 4.0.0 grammar describes contract surface, not a grant, so
  nothing replaces it; a consumer that relied on `access` must read it from the 3.0.0 predecessor.
- `profiles` and the `facets` block have no 4.0.0 field. `governance/maturity-model.md:83` states the
  consequence plainly: dialect 4 has no field for `$defs`/outcome, facets or profiles, so one structure
  has two authorities. The migration therefore does not move them; it records that the 4.0.0 projection
  does not carry them.
- the `$defs/outcome` vocabulary (a closed 13-value enum) has no 4.0.0 field either; the 4.0.0
  `errors` list on a calculation is the nearest thing to it and is not the same claim.

`collection/dialect4/schema.json` keeps `$defs` empty on purpose: the 4.0.0 dialect declares its
interaction and type shapes inline under `properties`, so an empty `$defs` is not a hole to fill. The
published `schemas/4/interface.schema.json` and this normative dialect are deliberately different
generations and are not reconciled here.
