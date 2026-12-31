# Migration guide: OAIF 5.x contracts to edition 6

Measured at `origin/pre-main` = `9d48210b6fa6d75092d448657a5715a930abe3d0`, 2026-12-30. This is a
specification migration guide, not a converter. OAIF ships no runtime and no migration tool of its own;
the commands below invoke the **pinned external verifier** named in
[../edition6/release.json](../edition6/release.json) (`dependencies.verifier` =
`e46f7f6dbc4040c0819d9e005172fd458fe095f4`). Read the boundary conditions in §6 before migrating anything.

## 1. What actually changed

The edition 5 baseline is the tagged tree `v5.0.0` (`VERSION` = `5.0.0`, no `edition6/` directory). The
edition 6 candidate lives entirely under `edition6/` and is a **separate normative set**, not an in-place
revision of the edition 5 files.

| Aspect | 5.x / earlier, as measured here | edition 6, as measured here |
| --- | --- | --- |
| Format token in a contract document | `oaif/3.0.0` in [../examples/temperature.json](../examples/temperature.json) | `oaif/6.0.0` in [../edition6/speed.json](../edition6/speed.json), `edition6/vehicle.json`, `edition6/genesis-zonal.json` |
| Contract envelope | top-level `format`, `id`, `version`, `description`, `members` (required list in `schemas/interface.schema.json`) | top-level `format` plus a nested `contract` object carrying `id`, `version`, `description`, `members` |
| Member collection | JSON **object** keyed by member name | JSON **array** of member objects, each carrying an explicit `name` |
| Semantic declaration | not a required member field | `meaning` per member, sourced from an operator-supplied meaning map (`edition6/meanings.json`), never inferred from the name |
| Schema identity | `$id` under `https://zarc-labs.github.io/OAIF/schemas/4/…` (12 documents in `schemas/`) | `urn:oaif:bundle:6.0.0` ([../edition6/bundle.schema.json](../edition6/bundle.schema.json)) and `urn:oaif:result:6.0.0` ([../edition6/result.schema.json](../edition6/result.schema.json)); `edition6/profile.schema.json` declares no `$id` |
| Conformance corpus | `conformance/` (canonicalisation only; `oaif-canonical-json/1`, 37 vectors) | `edition6/cases.json` (238 records), `edition6/profile-cases.json`, `edition6/result-cases.json` |
| Normative designation | `governance/artifact-status.json` register | `edition6/release.json` `artifacts` map (`normative` / `informative` / `conformance` / `control`) |

## 2. The one migration path this tree demonstrates

Only a single legacy document is exercised end-to-end in-tree:
`examples/temperature.json` → [../edition6/migrated-temperature.json](../edition6/migrated-temperature.json),
with meaning supplied by [../edition6/meanings.json](../edition6/meanings.json)
(`{"temperature":"cabin-air-temperature"}`). The shape change is exactly:

```text
format: oaif/3.0.0            ->  oaif/6.0.0
top-level fields              ->  moved under "contract"
members: { "temperature": {…} } -> members: [ { …, "name": "temperature" } ]
(no meaning field)            ->  "meaning": "cabin-air-temperature"
```

Everything else in the pair (kind, type, access, unit, range) is preserved verbatim as decimal strings.

## 3. Operator commands

Run from an OAIF checkout with the pinned verifier checked out to `verifier/`, exactly as
[../edition6/INTEGRATION.md](../edition6/INTEGRATION.md) records them. These are operator instructions,
not new verification evidence; a run attests only for its own revision and fixture set.

```sh
python verifier/edition6/lifecycle.py edition6 migrate examples/temperature.json edition6/meanings.json > migrated.json
python verifier/edition6/lifecycle.py edition6 restore migrated.json edition6/meanings.json
python verifier/edition6/lifecycle.py edition6 diff edition6/speed.json edition6/vehicle.json
python verifier/edition6/check.py validate edition6 edition6/migrated-temperature.json
```

A meaning map is a JSON object keyed by legacy member name. Numeric range bounds are ordered decimal
strings on `float32` members. Never infer physical meaning from a name alone.

## 4. What migration does and does not preserve

Per [../edition6/INTEGRATION.md](../edition6/INTEGRATION.md): the reversible subset restores the semantic
object, **not** its original JSON formatting. Keep the original bytes for rollback. The pinned reversible
subset covers a read-only `float32` property with explicit meaning, decimal range and description; it
rejects extra metadata and unsupported kinds. Migration of arbitrary 5.x semantics is explicitly not
claimed.

## 5. Consumer cutover sequence

1. Pin the exact OAIF revision you consume (`git rev-parse` of the tag or commit, not a branch name) and
   the verifier revision from `edition6/release.json`. A tag is not an authorization; record the revision
   that supplied the bytes.
2. Extract the contract identity (`contract.id`, `contract.version`) unchanged. A contract version is the
   producer's own number and does not move because OAIF released.
3. Build a meaning map for every member you migrate. A member with no reviewed meaning must not be
   auto-populated; leave it unmigrated.
4. Run `migrate`, then `restore`, and compare the restored semantic object against the source. Diff
   formatting separately — it is expected to differ.
5. Validate the migrated document against `edition6/bundle.schema.json` and run the edition 6 cases; a
   5.x structural pass is not an edition 6 pass.
6. Review changed optional sections (`facets`, `profiles`, `extensions`, `required_extensions`,
   `types` in `schemas/interface.schema.json`) individually. The tree does not define an automatic
   carrier for them in edition 6 `contract` members; anything you cannot represent must be recorded as
   unmigrated rather than dropped silently.
7. Re-check the obligations your realization depends on against `governance/enforcement.json`
   (106 rows: 56 `SEMANTIC`, 41 `EXTERNAL`, 7 `MANUAL`, 2 `STRUCTURAL`). The `EXTERNAL` and `MANUAL` rows
   need an act outside this repository and are not closed by a successful migration.

## 6. Honest boundaries of this guide

- The only in-tree legacy fixture carries format `oaif/3.0.0`. There is **no** tracked 5.x-format contract
  in this tree, so a 5.0.x → 6 migration is described here from the schema shapes, not demonstrated by a
  checked-in fixture. Treat step 4 as untested until you supply such a fixture.
- The published `v6.0.0` release body links `edition6/INTEGRATION.md` as "the migration guide". That file
  is classified `"informative"` by `edition6/release.json` and its integration content is scoped to the
  pinned bench. This document supplements it; it does not replace the normative text.
- `governance/verification.md` describes the archived edition 5 workflow and is historical. Do not run
  edition 5 candidate instructions as evidence for an edition 6 subject.
- Completing the steps above produces an admitted declaration. It does not produce an approved release,
  an independent review, or a rights clearance — see [known-limitations.md](known-limitations.md).
