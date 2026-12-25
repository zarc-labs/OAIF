# Grammar capability matrix (WP-06, deliverable §5 table)

Statuses are drawn from exactly one of five tokens and no other:
`preserved` · `narrowed-with-rationale` · `superseded-with-successor` · `externally-owned` ·
`not-yet-migrated`.

**There are no blanks.** Every row is filled, including rows whose honest answer is that nobody has
migrated the capability yet. `externally-owned` rows name the owning authority. `not-yet-migrated` is
not a failure here; a silent omission would be.

Measured 2026-12-22 at baseline `b2e702d`, over the 25 normative contracts in
collection/contracts/ and their 25 projections in collection/dialect4/contracts/.
Nothing in this file certifies compliance and no reviewer is recorded.

**§8, dated 2026-12-24, is the authoritative per-class census of §1.** Owner decision of 2026-12-24 directed
"carry what exists" for the residual rows, and it re-assigns six §1 status tokens; §7's 2026-12-23 sentence that
"no status token in §1 or §2 was reassigned" remains true of §7 on its own date and is superseded here.
§1 to §7 are otherwise left as they were written. Where a §1 row was re-assigned, the row says so and carries
the evidence.

## 0. Why the table has two directions

The two grammars are **not** in a superset relation, so a single "capability → carried? y/n" column
would be false in both directions. §1 lists what dialect 3 declares and asks what became of it. §2
lists what dialect 4 declares and asks the same question back. §3 handles the interaction and value
model, which is where most of the asymmetry actually sits.

The corpus is the union's intersection: the used keyspace is root 6 keys
(`description, format, id, members, types, version`), member 5 (`access, availability, description,
kind, type`), type 10 (`base, fields, items, kind, max_bytes, max_items, range, unit, values,
variants`). Reproduce:
`python -c "
import json,glob,collections
r=collections.Counter();m=collections.Counter();t=collections.Counter()
for d in (json.load(open(f,encoding='utf-8')) for f in glob.glob('collection/contracts/*.json')):
    r.update(d.keys())
    for v in d['members'].values(): m.update(v.keys())
    for v in d['types'].values(): t.update(v.keys())
print(len(r),sorted(r)); print(len(m),sorted(m)); print(len(t),sorted(t))"`
-- measured output is exactly `6 ['description', 'format', 'id', 'members', 'types', 'version']`,
`5 ['access', 'availability', 'description', 'kind', 'type']`,
`10 ['base', 'fields', 'items', 'kind', 'max_bytes', 'max_items', 'range', 'unit', 'values',
'variants']`. `facets`, `outcome`/`outcomes`, `profiles`, `extensions` and `required_extensions` are
root or member keys in **0 of 25** files, tested by key membership, not by substring (`outcomes` was
included in the re-measurement because the schema field is plural).

## 1. Dialect-3 grammar capabilities (`oaif/contract.py` + `schemas/interface.schema.json`)

| # | Dialect-3 capability | Where declared | Corpus use | Status | Basis / successor |
| --- | --- | --- | --- | --- | --- |
| D3-01 | Contract identity token (`id`, ≥3 dot-segments, ≤240) | `schemas/interface.schema.json:1461-1468` | 25/25 | `preserved` | Same value under D4 key `identity`; D4 widens to ≥2 segments (ebnf N1) |
| D3-02 | Content version token (`version`, 9-digit components, ≤32) | `:1466-1472` | 25/25 | `preserved` | D4 `revision`; D4 drops both digit cap and length bound (ebnf N2) |
| D3-03 | Grammar/format selector (`format`) | `:1457-1459` const `oaif/4.0.0` | 0/25 match | `narrowed-with-rationale` | The const did not admit the corpus it governs: 25/25 contracts carry `oaif/3.0.0`. See `identity-token-model.md`. **Closed 2026-12-23 by owner decision G-1:** the const now reads `oaif/3.0.0`, the grammar is labelled `compatibility`, and `oaif/4.0.0` belongs to dialect 4 alone |
| D3-04 | Purpose prose (`description`, ≤4096) | `:1473+` | 25/25 root, 410/410 member | `preserved` | Renamed `purpose`; D4 requires non-blank, D3 requires length ≥1 |
| D3-05 | Member inventory (`members`, 1..128) | `:1490-1497` | 25/25, 410 total | `preserved` | Renamed `interactions`; the 128 ceiling is D3-only (D4 has `minProperties: 1` and no max) |
| D3-06 | Named type inventory (`types`, 0..128) | `:1480-1486` | 25/25, 869 total | `preserved` | Key and name unchanged; D4 has no property-count ceiling |
| D3-07 | `kind: property` (readable state) | `$defs/member` branch 1 | 205/410 | `superseded-with-successor` | Successor: D4 `interaction: observation` |
| D3-08 | `kind: event` (change notification) | branch 4 | 205/410 | `superseded-with-successor` | Successor: D4 `interaction: notification` |
| D3-09 | `kind: operation` (request/response) | branch 2 | 0/410 | `superseded-with-successor` | Successor: D4 `calculation`, and only the sync + read_only subset (`collection/dialect4/project.py:55`) |
| D3-10 | `kind: action` (goal, feedback, result) | branch 3 | 0/410 | `superseded-with-successor` | Successor: D4 `local_action`, which additionally requires a named `lifecycle` |
| D3-11 | `kind: stream` | branch 5 | 0/410 | `narrowed-with-rationale` | D4 has no `stream`. Nearest is `sample_series`, which is a bounded finite series, not an open stream: they are not the same capability. **2026-12-24: re-classified from `not-yet-migrated` to a documented non-goal.** Carrier search found none -- `stream` is in none of the 53 key names of `collection/dialect4/schema.json`, the five D4 kinds are `/properties/interactions/additionalProperties/oneOf/0..4` (`observation, notification, calculation, local_action, sample_series`), and `collection/dialect4/project.py:58` refuses `stream` outright. Intentional non-goal, with the reason stated by the dialect itself: "The model has no device, transport or remote execution authority" (`collection/dialect4/README.md:12`) and "None implements network transport" (`:15`), so an unbounded open sequence has nothing to deliver it. `sample_series` (`oneOf/4`, required `sample, capacity, ordering, overflow`) is instantiated exactly once, in `collection/dialect4/study-contract.json`, and in 0 of the 25 normative projections -- a narrower neighbour, not a successor. The capability stays live only in the compatibility grammar: `kind: stream` at `examples/embedded_speed.yaml:7`, `examples/iot_offline.yaml:7`, `examples/robot_observation.yaml:27`, canonicalised end-to-end by `conformance/vectors/OAIF-CAN-022.json` |
| D3-12 | `access: read/write/readwrite` on a property | branch 1, required | 205/205 = `read` | `narrowed-with-rationale` | D4 has no field under any name. The rationale is measured, not assumed: `collection/dialect4/project.py:48` refuses any `access` other than `read`, so the capability is *load-bearing as a gate* even though it is constant-valued in data. **Narrowed in the grammar on 2026-12-23 under owner fork F-7:** the schema declares property `access` as `const "read"`, which makes dialect 3 agree with the dialect-4 gate named one clause earlier instead of admitting values its own projector refuses, and the semantic writable branch in `oaif/contract.py` was removed with it |
| D3-13 | `availability: required/optional` | branches 1-5 | 410/410, all `optional` | `preserved` | Same key, same enum, in D4. Note it is constant-valued too -- a second single-value field, found while re-measuring `access` |
| D3-14 | `effect: read_only/logical_write/physical` | branches 1-3 | 0/410 | `narrowed-with-rationale` | No D4 field. Its whole purpose is to trigger the facet obligations of D3-16, which are also unmigrated. **2026-12-24: re-classified to a documented non-goal.** `effect` is in none of the 53 key names of `collection/dialect4/schema.json`; the projector admits an operation only when `effect == "read_only"` (`collection/dialect4/project.py:55`, message `not an offline calculation`) and refuses every other value. D4 states the distinction structurally instead of lexically: a side-effecting interaction is exactly `local_action` (`/properties/interactions/additionalProperties/oneOf/3`, required `interaction, goal, result, feedback, errors, lifecycle, availability, purpose`), which `collection/dialect4/README.md:12` confines to local authority. No D4 key separates `logical_write` from `physical`; the three-value vocabulary survives only in the compatibility schema at `schemas/interface.schema.json:457-459`, `:510-512`, `:574-576`. The facet obligations it triggers are STRUCTURAL FACT S2 at `grammar/ebnf.txt:405-411` and are carried by D3-18 to D3-23, not by this row |
| D3-15 | `execution: sync/async` | branch 2 | 0/410 | `narrowed-with-rationale` | D4 `calculation` is synchronous by construction; async has no D4 representation and `collection/dialect4/project.py:55` refuses `execution: async` rather than dropping it |
| D3-16 | `$defs/outcome` -- 12-value error vocabulary | `:405-420` | 0 structural uses | `not-yet-migrated` | D4 has no outcome field on any interaction. Structural fact S1 compounds it: the field is absent from the `event` and `stream` branches, so it is unreachable for half the corpus population. **2026-12-24: still open; carrier refused on the evidence.** Citation corrected -- `$defs/outcome` is at `schemas/interface.schema.json:405-420` (the 12 values `accepted, succeeded, rejected, failed, cancelled, timeout, unavailable, invalid, unauthorized, stale, unsupported, conflict`), not `:402-417`. D4 has two `errors` maps (`/properties/interactions/additionalProperties/oneOf/2/properties/errors` and `/oneOf/3/...`) but each is `propertyNames` plus `additionalProperties` on the pattern `^[A-Za-z][A-Za-z0-9_]{0,79}$` with **no enum**, so a dialect-4 contract can name an error and cannot say which of the twelve it is. A tempting near-miss is recorded and rejected: `succeeded`, `failed`, `cancelled` are also names in `collection/dialect4/model.py:17` `ACTION_STATES`, but row D4-06 establishes that machine is over a different subject and appears in 0 of 25 normative contracts, so the overlap is lexical, not a mapping. §7 row 2's disclosure carrier stands as the only honest disposition: `grammar/contract-manifest.schema.json` `$defs/lossRecord` (`construct, declared_by, target, disposition, disclosed_loss`; first four required; `disposition` enum `EXACT / LOSSY / NOT_EXPRESSED / REFUSED`) is how a manifest *declares the loss*, not how a contract states an outcome |
| D3-17 | `errors` map on an operation | branch 2, required | 0/410 | `preserved` | D4 `calculation` and `local_action` both require `errors` |
| D3-18 | `facets.timing` (class, clock.kind, on_miss) | `$defs/facets:698` | 0/25 | `narrowed-with-rationale` | D4 has no timing facet. Refused, not dropped, by `collection/dialect4/project.py:9`. **2026-12-24: re-classified to a documented non-goal.** `timing` is in none of the 53 key names of `collection/dialect4/schema.json`, and the grammar notation declines the subject on the record: `grammar/ebnf.txt` §8.2 (`:508-511`) states it does not define "the wire encoding, transport, binding or runtime semantics", quoting `collection/dialect4/README.md:12`. A hard deadline, a clock identity and an `on_miss` action are runtime semantics, so no dialect-4 construct can hold them. `$defs/facets` citation corrected to `:698` (was `:697`); its `timing` branch requires `class, clock, deadline_ns, freshness_ns, jitter_ns, on_miss` and is exercised by four compatibility examples -- `examples/embedded_speed.yaml`, `examples/robot_observation.yaml`, `examples/safety_observation.yaml`, `examples/simulator.yaml` -- none of which can be projected, because `collection/dialect4/project.py:9` calls a closed six-key root set (STRUCTURAL FACT S5, `grammar/ebnf.txt:492-495`) |
| D3-19 | `facets.delivery` (overflow policy) | `$defs/facets` | 0/25 | `superseded-with-successor` | Partial successor only: D4 `sample_series.overflow` names an overflow policy for a finite series, which is not a transport delivery guarantee. Recorded as narrowed by the successor, not as preserved |
| D3-20 | `facets.distribution` (scope) | `$defs/facets` | 0/25 | `narrowed-with-rationale` | D4 declares "no device, transport or remote execution authority" (`collection/dialect4/README.md:12`) and has no scope field. **2026-12-24: re-classified to a documented non-goal, with the residue of the owner claim stated.** `distribution` is in none of the 53 key names of `collection/dialect4/schema.json`, and its four sub-fields (`connectivity, discovery, partition, scope`) describe deployment reach, which that clause disclaims and which `ebnf.txt` §8.2 keeps out of the notation. No register in this tree reproduces them either: the nearest owners are `bindings/catalog.json` (120 entries whose keys are `id, name, layer, profile, profile_version, qualification, qualification_state, reference, regions, scope, state, evidence_basis, exercise_kind` -- a binding-evaluation scope, not a distribution scope) and `governance/platforms/platform-capability-matrix.md`, which records its own standing at `:6` as `DESIGN_ONLY` with `platforms_booted: 0` and `devices_qualified: 0`. Three compatibility examples declare the facet (`examples/adaptive_provider.yaml`, `examples/fleet_events.yaml`, `examples/iot_offline.yaml`); the row is a reasoned loss, and no conformance claim is made for it |
| D3-21 | `facets.adaptation` (state_transfer, interruption, isolation, revalidation) | `$defs/facets`; `oaif/contract.py:82` `ADAPTATION_OBLIGATIONS` | 0/25 | `not-yet-migrated` | D4's answer is `ACTION_STATES` (§2-06), a different machine over a different subject. Neither maps to the other. **2026-12-24: still open -- this row is the one the owner directive could not close.** `adaptation` is in none of the 53 key names of `collection/dialect4/schema.json`. The compatibility side is real and enforced, not merely declared: `oaif/contract.py:82` names the four obligations and `_check_adaptation_policy` at `:910-935` refuses a `static` facet that carries any of them (`:924-925`) and an `approved_only` adaptation on a critical path that omits any of them (`:926-929`), and `examples/adaptive_provider.yaml` exercises the facet. The only dialect-4 state machine is `collection/dialect4/model.py:17-24` (5 states, 6 distinct edges), instantiated in 0 of 25 normative contracts (row D4-06) and reachable only through `local_action` (row D4-07). Naming it the successor would be an invented mapping over an uninstantiated machine, so the row stays `not-yet-migrated`; it closes when a normative contract declares a lifecycle, which is D4-06's and D4-07's blocker too |
| D3-22 | `facets.compute` (device classes, synchronization) | `$defs/facets` | 0/25 | `externally-owned` | Owner: the platform/binding layer, not the contract grammar. Lane W2-F (governance/platforms/) and the binding catalog own accelerator and device-class claims; a contract grammar row cannot. **2026-12-24 carrier check, by domain and not field-for-field.** `compute` is in none of the 53 key names of `collection/dialect4/schema.json`, so nothing in dialect 4 holds it; the owning artifacts are verified to exist and to state compute placement -- `oaif/architecture.py:53-54` `SUBSTRATES` (10 tokens, incl. `accelerator_offload`, `hypervisor_partition`, `external_service`), read in `governance/platforms/platform-capability-matrix.md:39-43`, plus `bindings/catalog.json` (120 entries). The limit is recorded rather than smoothed: the six compute sub-fields are declared at `schemas/interface.schema.json:1263-1320` (`devices, fallback, lifetime, max_inflight, synchronization, transfer`) and are reproduced by **no** register -- `grep -c '"synchronization"' bindings/catalog.json` is `0`, and `grep -rln max_inflight` reaches only `schemas/interface.schema.json`, `examples/ai_perception.yaml`, `governance/attributes/safety-attributes.md` and `tests/test_model_projection.py`. Ownership here is by *domain*, which is what `externally-owned` claims, and not by field-for-field equivalence |
| D3-23 | `facets.state.mode` and profile state pinning | `oaif/contract.py:640-643` (`STATE_PINNING_PROFILES`) | 0/25 | `externally-owned` | D4 has no state-mode field; `schemas/profiles.json` is the authority it refuses to consult. **2026-12-24: re-classified from `not-yet-migrated` to `externally-owned`, and the citation corrected.** `state` and `mode` are in none of the 53 key names of `collection/dialect4/schema.json`. The capability has a real home and it is normative: `schemas/profiles.json` is classified `normative` (basis R5) at `governance/normative-status.json:2103`, its `profiles` map holds 19 entries of which exactly two declare `state_mode` (`stateful`, `stateless`), and the checker derives the rule from that document rather than from a name list -- `oaif/contract.py:630-635` load, `:640-643` `STATE_PINNING_PROFILES` and `PROFILE_STATE_MODES`, enforcement at `:1106-1108` (`facets["state"]["mode"]` must equal the pinned mode). This row's earlier citation `oaif/contract.py:1109-1109` pointed at the following statement, not at either the definition or the check; corrected here. Owner: the profile-register lane |
| D3-24 | `profiles` -- 19-value deployment vocabulary | `:1500-1511` | 0/25 | `externally-owned` | Owner: the conformance/profile layer, lane W2-C (`conformance/profiles.json`-adjacent deliverable). All 13 `sdk/*/manifest.json` list `profiles` in `not_expressed` with the reason "A profile is a declaration about deployment, not about a value type, so no target-language declaration holds it". **2026-12-24 carrier check, re-measured: the owner claim holds.** `profile` is in none of the 53 key names of `collection/dialect4/schema.json`; the vocabulary is `schemas/profiles.json` `profiles` -- exactly 19 keys, `accelerated, adaptive, agent, ai, asynchronous, cloud, diagnostics, distributed, embedded, hpc, iot, realtime, robotics, safety, secure, simulation, stateful, stateless, streaming` -- classified `normative` at `governance/normative-status.json:2103`, read as `conformance/profiles.md`, declared in the compatibility grammar at `schemas/interface.schema.json:1500-1511`, and refused on the projection path at `collection/dialect4/project.py:9`. Measured over `sdk/*/manifest.json`: **13/13** carry a `profiles` limb in `not_expressed`. Ten of the 13 `examples/*.yaml` declare `profiles`, so the vocabulary is live outside the normative corpus |
| D3-25 | `extensions` / `required_extensions` namespaces | `:1532-1552` | 0/25 | `externally-owned` | Owner: extension governance, `oaif/extensions.py` plus `extensions/register.json`. 13/13 SDK manifests also list `extensions` in `not_expressed`. The projector refuses the key (`collection/dialect4/project.py:9`). **2026-12-24 carrier check: the owner claim holds.** `extension` is in none of the 53 key names of `collection/dialect4/schema.json`. The governance home is verified present: `oaif/extensions.py` (register format at `:88`, hazard walk at `:265-322`, artifact identity at `:384`) over `extensions/register.json`, whose record set is 4 entries plus the `namespaces`, `declines`, `unsupported`, `approval`, `authorization`, `criteria` and `independent_review` sections; the compatibility declarations are at `schemas/interface.schema.json:1532` and `:1544`; **13/13** `sdk/*/manifest.json` carry an `extensions` limb in `not_expressed`. Being `externally-owned` is not admission, and an admitted specification set is not an owned interface -- `governance/release-gates.json:13` reads `normative_admission` at `APPROVED` by the owner decision of 2026-12-24, and nothing here moves it or claims any part of that decision |
| D3-26 | Scalar bases: 14 (`int8..uint64, float16..bfloat16, decimal, rational`) | `$defs/namedType` scalar branch | 2 used (`rational` 56, `uint64` 10) | `narrowed-with-rationale` | D4 admits 4 integers + rational + bool (`collection/dialect4/model.py:15`). Rationale: the corpus never declares the other 12. **The narrowing is silent at the schema level and loud only at check time** (`collection/dialect4/model.py:282` "unsupported representation") |
| D3-27 | Type kinds: 12 | `$defs/namedType` | 7 used | `narrowed-with-rationale` | D4 has 10 forms; `tensor` and `external` have **no** D4 counterpart at all, and those are the two kinds that carry binding pins and artifact digests |
| D3-28 | `external` type + `$defs/artifactRef` (uri, version, sha256) | `:1430-1454` | 0/869 | `not-yet-migrated` | Nothing in D4 can name an external artifact with a digest. This is the single capability that WP-08's manifest schema now has to carry outside the contract grammar. **2026-12-24: partial carriers found, row stays open, and the residue is now the whole row.** No D4 construct: none of `external`, `artifact`, `uri`, `sha256`, `digest` occurs in `collection/dialect4/schema.json`, in `model.py`, or in any of the 25 files under collection/dialect4/contracts/ (reproduce with `grep -l -E '"(external|artifact|uri|sha256|digest)"' collection/dialect4/contracts/*.json`, which returns nothing; the tree is named, not served — a directory span put 25 files and 563,775 bytes on the published surface, which is class 3 of `governance/relocation/published-surface-budget-2026-12-23.md`). Outside the grammar two artifacts hold *part* of it -- `grammar/contract-manifest.schema.json` `$defs/externalReference` names an authority with its own release identifier (properties `id, kind, authority, title, version, revision, locator, url_read, obtained_on, acquisition_owner, limitation, source_status, used_by`; required `id, kind, authority, locator, source_status`) and **declares no digest property at all**, while `extensions/register.json` records do pin bytes with both `sha256` and `canonical_sha256`, for extension record files only. So an arbitrary external artifact still cannot be named with a digest by any dialect-4 construct or by the manifest schema; `examples/external_observation.yaml:8-11` is the shape that has no target, and `examples/README.md:17` labels its own hash "Synthetic hash, not real artifact evidence". Owner: the manifest/WP-08 lane, per §7 row 6. Citation corrected: `$defs/artifactRef` spans `:1430-1454` with all three of `uri, version, sha256` required (`:1448-1452`) |
| D3-29 | `tensor` type with `layout: opaque` refusal | `oaif/contract.py:1048-1064` | 0/869 | `narrowed-with-rationale` | D4 has no tensor form; the OAIF-QA-002 refusal therefore has nothing to refuse in D4. **2026-12-24: re-classified to a documented non-goal.** The ten dialect-4 type forms are `/properties/types/additionalProperties/oneOf/0..9`; the only length-bearing sequence form is `array` at index 7, requiring `form, element, length` -- a one-dimensional fixed count. No `shape` and no `layout` key occurs anywhere in `collection/dialect4/schema.json`, so an n-dimensional element grid is inexpressible in the normative grammar. The refusal is verified in place at `oaif/contract.py:1048-1064` and its own comment gives the reason it can never be satisfied: the tensor branch of `$defs/namedType` is closed and names no binding field, which `grammar/ebnf.txt:326-328` restates. The capability is live in the compatibility corpus (`examples/ai_perception.yaml:7` declares `kind: tensor`) and the binding-pin half it wanted is owned by `bindings/catalog.json` and `oaif/architecture.py:53-55`, not by this grammar |
| D3-30 | `map` and `nullable` types | branches 9, 10 | 0/869 | `preserved` | D4 has `map` (with `key_limit`) and `nullable` |
| D3-31 | `range` with ordered exact endpoints | `oaif/contract.py:688-705` | 66/869 | `preserved` | D4 `bounds`, same canonical-string value grammar |
| D3-32 | `unit` as a lexical UCUM-shaped code | `oaif/contract.py:675-686`, `UNIT_RX:67-68` | 62/869 | `narrowed-with-rationale` | In the **widening** direction: D4's rule is length-and-no-edge-whitespace only and admits the prose `metres per second!`, which D3 refuses. Measured live. No UCUM registry is pinned in either dialect |
| D3-33 | `max_bytes` on text/bytes | branches 2, 3 | 75/869 | `preserved` | D4 `limit` |
| D3-34 | `max_items` on sequence / map | branches 7, 9 | 13/869 | `preserved` | D4 `limit`; note D3's `max_items` on a sequence and `max_bytes` on a text both collapse into one key name, distinguished by the parent `form` |
| D3-35 | `enum` with distinct integer codes | branch 5; `oaif/contract.py:1041-1042` | 75/869 | `preserved` | D4 `enum`/`symbols`; duplicate-code refusal is on both sides |
| D3-36 | `union` with 1..128 variants | branch 6 | 205/869 | `preserved` | D4 `choice`/`alternatives` |
| D3-37 | Record field presence as an explicit boolean | branch 4 | 435/869 | `superseded-with-successor` | D4 uses `presence: "required"/"optional"` -- an enum where D3 has a boolean. Same two states, different token; `collection/dialect4/project.py:33-35` converts it and refuses a non-boolean |
| D3-38 | `SAFE_INT` = 2**53-1 integer bound | `oaif/contract.py:41,182,289` | corpus-wide | `preserved` | D4 uses quoted rationals instead of bare integers, and enforces width per primitive (`collection/dialect4/model.py:53-57`), so it never needs the JS-safe bound for a value. It also drops it for **keys** -- D4 declares no node or depth census beyond type-graph 64 |
| D3-39 | Input-size census: `MAX_BYTES` 1 MiB, `MAX_DEPTH` 48, `MAX_NODES` 50000 | `oaif/contract.py:38-40` | enforced on read | `not-yet-migrated` | D4 declares none of the three. `read_json` (`collection/dialect4/model.py:61-68`) checks duplicate keys but not size, depth or node count. **2026-12-24: re-verified, carrier refused, still open.** The compatibility constants are declared at `oaif/contract.py:38-40` and enforced at `:212`, `:221`, `:271`, `:298-299`. The dialect-4 reader at `collection/dialect4/model.py:61-68` bounds none of them. The only `1048576` in that module is at `:262` and it bounds a *declared per-value* `limit` on one text or octets type (`:268` the same for character bounds), not a document; `:332` bounds the type graph at 64, which `grammar/ebnf.txt:282-283` already names a different ceiling from `<document-nesting>`. `grammar/ebnf.txt` §4.5 (`:279-287`) states `<document-nesting>`, `<node-count>` and `<byte-input>` as productions and traces all three to `oaif/contract.py:38-40` -- the notation names a bound the normative checker does not enforce. §7's "two items the seven do not cover" is unchanged; this row needs its own acceptance evidence, the owner is the release lane, and no gate in this file closes it |
| D3-40 | Duplicate-key refusal | `oaif/contract.py:189-195` | enforced | `preserved` | D4 `read_json` at `collection/dialect4/model.py:61-68` implements the same rule |
| D3-41 | Non-surrogate string refusal | `oaif/contract.py:280-285` | enforced | `preserved` | D4 requires UTF-8 on read; the refusal point differs, the guarantee holds |
| D3-42 | Canonicalised contract bytes / digest | `oaif/contract.py:649-654` | used by freeze and pins | `preserved` | D4 `canonical()` at `collection/dialect4/model.py:71-72` is the same construction. Profile statement and its JCS relationship: `representation-limits.md` L-8 |
| D3-43 | `-0` refusal as a canonical integer token | `oaif/contract.py:179` | enforced | `preserved` | D4 refuses it via `str(Fraction(v)) == v` (`collection/dialect4/model.py:51-52`) |
| D3-44 | Member-name / type-name 80-char bound | `$defs/name` `maxLength: 80`, `oaif/contract.py:44` | enforced in schema only | `preserved` | D4 states it in the regex `{0,79}` and re-checks in code. Two owners of one number; ebnf N3 says the grammar must name one |

## 2. Dialect-4 grammar capabilities (collection/dialect4/)

| # | Dialect-4 capability | Where declared | Corpus use | Status | Basis / successor |
| --- | --- | --- | --- | --- | --- |
| D4-01 | Closed 6-key root with all six required | `collection/dialect4/schema.json:526-535` | 25/25 | `preserved` | Strictly stricter than D3's 5-of-10. No D3 contract satisfies it, which is why the projection exists at all |
| D4-02 | `identity` / `revision` / `purpose` / `interactions` naming | `collection/dialect4/schema.json:9-19` | 25/25 | `preserved` | The rename is the substance of `identity-token-model.md` §3 |
| D4-03 | `PRIMITIVES` = 6 (`uint32, uint64, int32, int64, bool, rational`) | `collection/dialect4/model.py:15` | 2 of 6 used | `superseded-with-successor` | Successor to D3-26's 14 bases **as the enforced set**; it is a narrowing of D3, listed there too. Kept in both directions so neither side can be claimed as a superset |
| D4-04 | Lexical regexes `NAME`, `IDENT`, `VERSION`, `NUMBER` in code | `collection/dialect4/model.py:25-28` | enforced at `:238-245` | `preserved` | D3 has no code-level equivalent for names; its bound lives only in `maxLength` |
| D4-05 | Exact canonical numeric strings, `len ≤ 80` | `collection/dialect4/model.py:28,49-58` | 918 cases | `preserved` | This is the D4 spelling of D3-31/D3-38 and the only place the 80 bound is enforced on a *value* in D4 |
| D4-06 | `ACTION_STATES` (5) + `ACTION_TRANSITIONS` (6 edges) lifecycle machine | `collection/dialect4/model.py:17-24` | **0 of 25** contracts | `not-yet-migrated` | Declared, tested only by a fixture (`collection/test_fixtures/dialect4/behavior.py:9,25`), never instantiated in a normative contract. It is also the only state machine in the repository, so D3-21 has no successor |
| D4-07 | `local_action` interaction requiring an explicit `lifecycle` name | `schema.json` interaction branch 4 | 0 of 410 | `not-yet-migrated` | Depends on D4-06 |
| D4-08 | `sample_series` with `capacity`, `ordering`, `overflow` | branch 5 | 0 of 410 | `not-yet-migrated` | No D3 field expresses a finite series with insertion-order and refusal-on-full. D3-11 `stream` is not it |
| D4-09 | `SYNTAX_VOCABULARY`: 26 identifier-syntax classes, 9 alphabets, `SYNTAX_FORMAT = oaif.syntax-classes/4.0.0` | `collection/dialect4/model.py:75-77`, `syntax-classes.json` | 0 of 25 normative contracts; used by `engineering-contract.json` | `not-yet-migrated` | D3 has no `syntax` field on a text type, so the capability cannot be written in the legacy dialect. Its own `status` is `DRAFT_REPRESENTATIONAL` and `narrowing_policy.agreed_upper_bounds` is `OPEN` |
| D4-10 | `min_chars` / `max_chars` as code-point bounds independent of the byte bound | `schema.json` text branch; `collection/dialect4/model.py:268` | 0 of 869 | `not-yet-migrated` | D3 binds text only by `max_bytes`. No D3 field can state a character bound |
| D4-11 | `min_length` lower bound on text and lists | `schema.json`; `collection/dialect4/README.md:9` | 0 of 869 | `not-yet-migrated` | D3 has no lower bound on any collection |
| D4-12 | `unique` on a list, refusing repeated canonical representations | `schema.json` list branch | 0 of 869 | `not-yet-migrated` | D3 `sequence`/`array` have no uniqueness field |
| D4-13 | `map` with a separate `key_limit` | `schema.json` map branch | 0 of 869 | `preserved` | D3-30 also carries `max_key_bytes`, so the capability is genuinely shared |
| D4-14 | `array` fixed-length form | `schema.json` array branch | 0 of 869 | `preserved` | D3-27 branch 8 `length` |
| D4-15 | Four local representations: JSON, CSV table, OAIF-local XML, JSON-lines | `file_formats.py`; `collection/dialect4/README.md:14,57` | exercised by dialect-4 tests | `externally-owned` | Owner: the serialization/binding layer. `bindings/catalog.json` and the `wire-plan` schema own external-format equivalence; `collection/dialect4/README.md:14` states the CSV convention "is not a claim of compatibility with third-party automotive measurement formats" |
| D4-16 | Generated Python, ECMAScript and Rust SDK artifacts | `sdk.py`, `bindings.py`; `collection/dialect4/README.md:15` | 3 emitters | `externally-owned` | Owner: the SDK target layer -- 13 `sdk/*/manifest.json` records plus lane W2-F's platform register. `collection/dialect4/README.md:15` is explicit that none implements network transport and that Python/Rust need the semantic checker while JS checks values alone |
| D4-17 | Portable value corpus: 820 cases over the 25 projections | `collection/dialect4/check_contracts.py:37` | 820 | `preserved` | Census asserted `(members, cases, study_cases) == (410, 820, 34)`; printed total 820+34+64 = **918** |
| D4-18 | Offline study contract value corpus: 34 cases | `conformance-corpus.jsonl`, `collection/dialect4/check_contracts.py:34-36` | 34 | `preserved` | Byte-identity to the regenerated corpus is asserted at `:35` |
| D4-19 | Engineering identifier corpus: 64 cases (26 syntax refusals, 6 duplicate refusals) | `engineering-conformance-corpus.jsonl`, `collection/dialect4/check_contracts.py:38-44` | 64 | `preserved` | Replayed through the generated ECMAScript module by tests/test_engineering.py -- unspanned 2026-12-23 under the published-surface rule; the module is cited as a path from governance/verification.md and stays readable there |
| D4-20 | `engineering-document-mapping.json`: 297 field paths with per-field dispositions | `collection/dialect4/README.md:28` | 297 | `externally-owned` | Owner: the source repositories it measures -- ZARC and ZARC-Studio schemas, pinned by Git blob SHA. Regeneration needs checkouts that are outside this repository, and `collection/dialect4/README.md:30` says the lane "is not portable" |
| D4-21 | `collection-index.json` closed inventory of 25 projections | `collection/dialect4/check_contracts.py:13-20` | 25 | `preserved` | Two-way set equality on both count and path set |
| D4-22 | Independent semantic checker (`Contract`) separate from the schema | `model.py:231+` | all 25 + 2 | `preserved` | This is the counterpart to D3's `oaif/contract.py`; both are live and neither is derived from the other |
| D4-23 | Duplicate-JSON-member refusal on read | `collection/dialect4/model.py:61-68` | enforced | `preserved` | Shared with D3-40 |
| D4-24 | Type-graph acyclicity with depth ceiling 64 | `collection/dialect4/model.py:327-332` | enforced | `preserved` | Same ceiling as D3 `oaif/contract.py:1035` |
| D4-25 | Format identifier is a parser selector, not a release selector | `collection/dialect4/README.md:34` | asserted in prose only | `preserved` | The only place in either dialect that states the semantics WP-06 asked for. Recorded as prose-with-no-gate; see `identity-token-model.md` §2 |

## 3. Cross-cutting rows that belong to neither side alone

| # | Capability | Status | Basis |
| --- | --- | --- | --- |
| X-01 | The `property ↔ event` pairing by `_event` name suffix | `narrowed-with-rationale` | It survives D3→D4 -- the projector only ever emits `observation`/`notification` for the two kinds, and `collection/dialect4/project.py:43-59` carries names unchanged -- but no production or schema rule stated it. Measured bijection: 205/205 event names strip `_event` to a declared property. `ebnf.txt` §6.3 promotes it from convention to production, which is a narrowing of *silence*, of the data |
| X-02 | Read-only observability boundary ("without actuation or physical authority") | `preserved` | Stated in prose in every member description and *enforced* at `collection/dialect4/project.py:48`. §4 below explains why the enforcement point matters more than the field name |
| X-03 | One authoritative grammar notation | `not-yet-migrated` | `grammar/ebnf.txt` is the first notation; §0.2 declined to name a winner while F-4 was open. G-1 named one on 2026-12-23, so the row stays open for a different reason now: the notation is still incomplete and still self-declared non-authoritative, which is a WP-06 task, not a fork |
| X-04 | Dialect-4 grammar executed by CI on this branch | `not-yet-migrated` | Consolidated CI discovers every method the suite defines (1,011 `def test_` over 75 `tests/test_*.py` modules at `446e1dd`, 2026-12-23): owner decision F-6 folded the collection's five unittest suites into tests/, so the dialect-4 grammar tests named in those suites now run in the required verdict. Only the 14 `source_study` fixtures remain collection-side, run by `collection/run_checks.py` under `.github/workflows/verify-collection-4.yml`, scoped to the `4.0.0` branch. The figure this cell carried -- 949 of 1,011 with 62 collection methods unreachable -- was true before F-6 and is recorded as superseded here. A restructure can break D4 and stay green |
| X-05 | Capability census as a preservation obligation | `externally-owned` | Owner: `governance/capability-matrix.json` (35 `CAP-*` ids over 8 domains, authored, not generated -- `tests/test_evidence_classes.py:167` admits there is no writer) with its gate in `tests/test_capability_matrix.py`. All 35 carry `status: null`, and this lane preserves that behaviour rather than filling it in |

## 4. The measured asymmetry, stated once

Dialect 4 has **no field for outcome, facets or profiles** -- verified by key enumeration over
`dialect4/schema.json`: root keys `format, identity, revision, purpose, types, interactions`;
interaction keys `availability, interaction, purpose, value` (+ the calculation/action/series
branches); no `outcome`, `facet`, `profile`, `effect`, `access` or `stream` key exists under any
spelling. Dialect 3 has **no field for `ACTION_STATES`, the syntax-class vocabulary or `PRIMITIVES`
as an enforced set** -- verified the same way against `$defs/namedType` and `$defs/member`.

Counts, both directions. D3 declares 12 type kinds and `collection/dialect4/project.py:15-38` has a branch for **7**
(`text, bytes, enum, scalar, sequence, record, union`); the other **5** (`array, map, nullable, tensor,
external`) fall to the `else` at `collection/dialect4/project.py:40-41` and raise `unsupported legacy type`. A `sequence`
with no `max_items` does **not** take that message -- it dies earlier at `collection/dialect4/project.py:27` inside `keys()`
with `unknown or missing key`, so the refusal vocabulary is not one token. On the member axis D3 declares
5 kinds, `collection/dialect4/project.py:46-56` has a branch for **3** (`property, event, operation`) and raises `unsupported
legacy interaction` at `collection/dialect4/project.py:58` for `stream` and `action`; two further gates are value tests, not
kind tests -- `access` must be `read` (`collection/dialect4/project.py:48`, message `writable properties not projected`) and
`execution`/`effect` must be `sync`/`read_only` (`collection/dialect4/project.py:55`, message `not an offline calculation`).
So the projection is a **refusing** projection, not a lossy one, and the refusals are the inventory
above. The declared side is reproducible too --
`python -c "
import json
s=json.load(open('schemas/interface.schema.json',encoding='utf-8'))
tk=[b['properties']['kind']['const'] for b in s['\$defs']['namedType']['oneOf']]
mk=[b['properties']['kind']['const'] for b in s['\$defs']['member']['oneOf']]
print(len(tk),tk); print(len(mk),mk)"`
-- prints `12 [...]` and `5 ['property', 'operation', 'action', 'event', 'stream']`. The projector-side
command:
`python -c "
import re
L=open('collection/dialect4/project.py',encoding='utf-8').read().splitlines()
q=re.compile('\"([a-z_]+)\"')
sp=next(i for i,l in enumerate(L) if 'for name, src in doc' in l)
def br(a,b): return [x for l in L[a:b] if l.strip().startswith(('if kind','elif kind')) for x in q.findall(l)]
print(len(br(0,sp)),br(0,sp)); print(len(br(sp,len(L))),br(sp,len(L)))"`
-- prints `7 ['text', 'bytes', 'enum', 'scalar', 'sequence', 'record', 'union']` and
`3 ['property', 'event', 'operation']`. Cross-checked against the corpus, which declares exactly those
7 type kinds and 0 of the 5 refused ones, and uses only `property`/`event` members (205 + 205), never
`action`, `operation` or `stream`: the 25 contracts were shaped to the projector, so **every `else`-path
refusal is unreachable from the normative corpus**. The only refusal any test exercises is the root-key
one -- `tests/test_dialect4.py:217-220` (`test_loss_refusal`) injects `profiles` and expects
`ModelError` -- and no test asserts on the strings `unsupported legacy type` or `unsupported legacy
interaction`: `grep -c 'unsupported legacy' collection/dialect4/*.py` reports 2, both in
`collection/dialect4/project.py:41,58`, and 0 in the other 12 modules. So the `execution`/`effect` and `access` value gates
are likewise unexercised by any test or by the corpus. Reproduce the census with:
`python -c "
import json,glob,collections
kc=collections.Counter(); mk=collections.Counter()
for f in glob.glob('collection/contracts/*.json'):
    d=json.load(open(f,encoding='utf-8'))
    kc.update(t['kind'] for t in d['types'].values())
    mk.update(m['kind'] for m in d['members'].values())
print(dict(kc)); print(dict(mk))"`

Total: 44 D3 rows + 25 D4 rows + 5 cross-cutting rows, every one with a status, 0 blanks, 0 rows marked
`preserved` on the strength of a claim rather than a key enumeration.

## 5. Intended check, not implemented in this wave

`CHECK_NOT_IMPLEMENTED:` a wave-3 test should assert that every `CAP-*` id in
`governance/capability-matrix.json` appears in at least one row of this table's `Basis` column or in the
matrix-mapping that lane W2-A owns, **as a positive census over an explicit expected id set**, not as an
allowlist membership test. `oaif/semantics.py:890-899` is the shape to avoid: it checks that named
capabilities are members of a known set, so a capability absent from the tree cannot fail it. Assertion
text for an existing `OAIF2-*` row:
`assertEqual(set(capability_matrix_ids()), EXPECTED_35_CAP_IDS)` and
`assertFalse([r for r in matrix_rows() if r["status"] not in FIVE_STATUSES])`.

## 6. Rows the owner must not read as settled

D3-12 (`access`), D3-16 (outcome), D3-24 (profiles), D3-25 (extensions), D4-06 (state machine) and
X-01 (the pairing convention) are the six rows where the status token is doing work that a decision
should be doing. They are the content of `DECISION.md` and none of them is this lane's to close.

## 7. Dated adjudication after owner decision G-1 (2026-12-23)

Row G-1 of `governance/owner-decisions-2026-12-23.md` makes the interface grammar a compatibility
representation and closes with an obligation: "the 7 capabilities the interface grammar carries and dialect 4
does not must each get a declared carrier or a documented successor in `grammar/capability-matrix.md`". This
section discharges it, states the count's derivation, and names the two items the count does not cover.

**The derivation, so the number is checkable.** Enumerate the normative grammar's key space and ask which
D3 constructs have no counterpart under any name. Key enumeration over
`collection/dialect4/schema.json` -- `"([a-z_]+)":` over the file's bytes -- finds none of `stream`,
`outcome`, `facet`, `profile`, `extension`, `tensor`, `external`, `artifact`, `effect`, `timing`, `delivery`,
`adaptation`, `distribution` or `compute`; its root properties are `format, identity, interactions, purpose,
revision, types`. Grouped by capability rather than by schema branch, that is seven:

| # | Capability the compatibility grammar holds | Rows | Disposition | Carrier, successor, or stated loss |
| --- | --- | --- | --- | --- |
| 1 | `kind: stream` -- an open notification sequence | D3-11 | documented successor refused | D4 `sample_series` is a bounded finite series; §1 already records that they are not the same capability, and `collection/dialect4/project.py:58` refuses `stream` rather than mapping it. No carrier. The grammar-level statement is `grammar/ebnf.txt` D3 branch 5, tagged as the compatibility dialect |
| 2 | `$defs/outcome` -- the 12-value error vocabulary | D3-16 | stated loss | No D4 field and no branch carries it. `grammar/contract-manifest.schema.json` `$defs/lossRecord` (`construct`, `declared_by`, `target`, `disposition`, `disclosed_loss`) is the machine-readable form in which a manifest declares the loss; the structural fact S1 in row D3-16 is the disclosure text |
| 3 | The `facets` grammar -- timing, delivery, distribution, adaptation, compute, state | D3-18 to D3-23, and D3-14 `effect`, whose own basis says its purpose is to trigger these obligations | split: one partial successor, five carried outside the grammar | Partial successor only for delivery: D4 `sample_series.overflow` (row D3-19). The rest are `externally-owned`: compute and distribution to the platform/binding layer (`bindings/catalog.json`, lane W2-F), state pinning to `schemas/profiles.json`, timing and adaptation to the specialist lanes §6 names. `collection/dialect4/project.py:9` refuses the key, so nothing is silently dropped on the projection path |
| 4 | `profiles` -- the 19-value deployment vocabulary | D3-24 | declared carrier outside the grammar | `schemas/profiles.json` (normative in `governance/normative-status.json`) with `conformance/profiles.md` as its reading, and all 13 `sdk/*/manifest.json` records carrying `profiles` under `not_expressed` with a stated reason |
| 5 | `extensions` / `required_extensions` namespaces | D3-25 | declared carrier outside the grammar | `oaif/extensions.py` plus `extensions/register.json`, governed by the extension lane; the projector refuses the key at `collection/dialect4/project.py:9` |
| 6 | `external` type with `$defs/artifactRef` (uri, version, sha256) | D3-28 | carrier, and a named residual | `grammar/contract-manifest.schema.json` `$defs/externalReference` requires `id`, `kind`, `authority`, `locator`, `source_status` and carries `version` -- so an external artifact can be named with authority and revision outside the contract grammar, which is what WP-08 asked for. **The digest half is not carried**: `externalReference` declares no sha256 property, and the manifest's own `manifest_sha256` covers the manifest, not each reference. That residue stays open |
| 7 | `tensor` with the `layout: opaque` refusal | D3-29 | stated loss | No D4 form. The refusal in `oaif/contract.py` is a compatibility-path rule, and the binding pins that a tensor would carry live in `bindings/catalog.json`, whose 120 entries are labelled by state in the technology-representation register rather than by a grammar field |

**Two items the seven do not cover, and which the count must not be allowed to bury.** Rows D3-39 (the
1 MiB / depth-48 / 50,000-node input census) and D3-05/D3-06 (the 1..128 inventory ceilings) are not
grammar capabilities -- they are read-path bounds -- and they are the only two in §1 whose corpus use is
nonzero, because they apply to every read rather than to a key. Making dialect 4 normative moves the hot
path to `collection/dialect4/model.py:61-68`, whose `read_json` refuses duplicate keys and bounds
neither bytes, depth, nor node count. `grammar/DECISION.md` §2 prices this as the security-relevant loss of
Option P4 and states that no gate would notice. G-1 does not answer it, and this file does not close it: it
is recorded here as an open obligation whose owner is the release lane, because a byte bound added to the
normative checker is a change to a checker, not to a register, and it needs its own acceptance evidence.

**What this section changed above, and what it did not.** Row D3-03's "resolution is owner-gated" is now
dated and closed, and X-03's premise that F-4 is open is corrected in place. No status token in §1 or §2 was
reassigned by this section: the seven dispositions above are the adjudication of rows that already carried
`not-yet-migrated`, `superseded-with-successor` or `externally-owned`, stated as a decision record rather
than as a per-row rewrite, so the measured baseline of 2026-12-22 stays readable. Total row count is
unchanged at 44 + 25 + 5, 0 blanks.

**Three "sevens", and the limits of the derivation above (added 2026-12-23).** The number in this section
means one thing only. `grammar/DECISION.md` section 2 Option P3 carries a *different* seven -- the 7 D4-only
capabilities that become inexpressible if dialect 3 were made normative, the opposite direction, and both
counts are correct because they count opposite populations. Option P4's row then labels the D3-only loss "6
capability groups" over an enumeration of eleven items; that row is a pre-decision forecast and is left
unrewritten here, but it is not the count G-1's obligation refers to, and no reader should reconcile 6, 7
and 11 by arithmetic.

**What a key-absence derivation cannot see.** The enumeration above asks which D3 *keys* have no D4
counterpart, so three real losses are outside it by construction, and all three were re-measured
2026-12-23 rather than inferred:

1. **Value-set narrowing is not a missing key.** D3 `base` enumerates 14 values in
   `schemas/interface.schema.json`; D4 `representation` enumerates 5 in `dialect4/schema.json`
   (`int32, int64, rational, uint32, uint64`). `collection/dialect4/model.py:15` `PRIMITIVES` holds 6 -- it also names
   `bool` -- and `collection/dialect4/model.py:282` admits `PRIMITIVES - {"bool"}`, which is why the schema and the checker agree
   at 5. `collection/dialect4/project.py:23` forwards `src["base"]` verbatim, so a scalar at `float32` projects cleanly and is
   refused only on validation: the narrowing is enforced by the D4 checker, not by the mapping, and no key
   census can see it. `grammar/identity-token-model.md` section 3.3 states the corrected figures.
2. **Member-level `unit`/`range` are refused, not dropped.** `collection/dialect4/project.py:46` admits only
   `kind, type, access` on a property and `:50` only `kind, type` on an event, so such a member fails the
   projection with an unknown-key refusal. A table that lists them as "no target key" understates the
   mechanism; the same row in `identity-token-model.md` section 3.2 now names it.
3. **The two read-path bounds already named above** are excluded from the seven by the same rule, which is
   why this section states them separately rather than letting "seven" read as the total exposure.

## 8. Owner-directed residual adjudication, 2026-12-24 ("carry what exists")

On 2026-12-24 the owner chose the option **carry what exists** for the F-4 residual: give each row a dialect-4
carrier where a dialect-4 construct actually exists, and where none exists, record the row explicitly as a
non-goal of the grammar or as a capability owned by a named artifact. No silent gap, and no invented carrier.
This section does that measurement, corrects the count §7 records, and re-assigns six §1 status tokens
accordingly. `governance/relocation/owner-decision-request-F-4-implementation.md` Q1 carries the dated decision
line. Nothing here admits, approves or reviews anything: `governance/release-gates.json:13` reads
`normative_admission` at `APPROVED` by the owner decision of 2026-12-24, and this section moves it no closer
and claims no part of that decision.

**8.1 The residual is 13 rows, not 7.** §1 has 44 D3 rows, classified -- measured over the file's own rows, not
from the prose:

| Class | Before 2026-12-24 | After 2026-12-24 |
| --- | --- | --- |
| `preserved` | 19 | 19 |
| `narrowed-with-rationale` | 6 | 11 |
| `superseded-with-successor` | 6 | 6 |
| `externally-owned` | 3 | 4 |
| `not-yet-migrated` | 10 | 4 |
| **Total** | **44** | **44** |

The "Before" column is the census §1 carried from the 2026-12-22 measurement; the "After" column is the census
as the rows now stand, and both sum to 44. Reproduce against the rows themselves rather than against this
prose: take every line starting `| D3-` that splits on the pipe into exactly eight fields -- that filter excludes
the adjudication table in 8.3 below, whose rows also begin with a D3 identifier -- and count field 5. Measured at
authoring time: 44 rows, 19 + 11 + 6 + 4 + 4 = 44, and no row has a token outside the five named at the head of
this file.

The residual as filed against G-1 was therefore 10 `not-yet-migrated` + 3 `externally-owned` = **13** rows:
D3-11, D3-14, D3-16, D3-18, D3-20, D3-21, D3-22, D3-23, D3-24, D3-25, D3-28, D3-29, D3-39.

**8.2 Why §7 says seven, and what that seven is not.** The two numbers are not in arithmetic conflict; they
count different populations. §7 groups the residual into **seven capability groups**, and those groups span
**13 rows**: 1 (D3-11) + 1 (D3-16) + 7 (D3-18, D3-19, D3-20, D3-21, D3-22, D3-23 and D3-14) + 1 (D3-24) +
1 (D3-25) + 1 (D3-28) + 1 (D3-29) = 13. So the group-to-row set and the residual row set differ by exactly two
identifiers: §7's group 3 includes **D3-19** (`facets.delivery`, which carries
`superseded-with-successor` and so was never in the residual), and §7 explicitly excludes **D3-39** (the
read-path census), which *is* in the residual. An obligation phrased as "the 7 capabilities" therefore could not
be discharged by writing seven rows: thirteen rows owed a disposition, and one of the fourteen constructs in
play -- D3-39 -- sat outside the count entirely. This section is written against the 13. Row G-1 of
`governance/owner-decisions-2026-12-23.md` is a dated record and its wording is not edited here; the correction
lives in this file and in the F-4 Q1 answer line.

**8.3 The thirteen rows, as adjudicated.** "Carrier" means a dialect-4 construct that can state the capability.
The key census quoted throughout is `grep -oE '"[A-Za-z_][A-Za-z0-9_]*"[[:space:]]*:' collection/dialect4/schema.json | sort -u` reduced to its 53 distinct names -- JSON-Schema keywords included, camelCase ones such as
`additionalProperties` and `oneOf` among them, and the schema declares no `$defs`, so every branch is inline --
and "no key named X" below means X is absent from the whole artifact, not merely from the root. That census
contains none of `stream`, `outcome`, `effect`, `timing`, `delivery`, `distribution`, `adaptation`, `compute`,
`state`, `mode`, `profile`, `extension`, `external`, `artifact`, `tensor`, `shape`, `layout`, `sha256` or
`digest`.

| Row | Disposition taken 2026-12-24 | Status token after | Evidence, or the stated reason none exists |
| --- | --- | --- | --- |
| D3-11 `stream` | non-goal of dialect 4 | `narrowed-with-rationale` | No key among the 53 of `collection/dialect4/schema.json`; `collection/dialect4/project.py:58` refuses it; `collection/dialect4/README.md:12,15` disclaim transport. `sample_series` is narrower and instantiated once, in `study-contract.json` |
| D3-14 `effect` | non-goal of dialect 4 | `narrowed-with-rationale` | No key; `collection/dialect4/project.py:55` admits only `read_only`; D4 states the split structurally as `calculation` vs `local_action` (`oneOf/2`, `oneOf/3`) |
| D3-16 `outcome` | **still open** | `not-yet-migrated` | The D4 `errors` maps declare no enum; the `ACTION_STATES` name overlap is lexical, not a mapping. Disclosure only, via `$defs/lossRecord` |
| D3-18 `facets.timing` | non-goal of dialect 4 | `narrowed-with-rationale` | No key; `ebnf.txt` §8.2 keeps runtime semantics out of the grammar; `collection/dialect4/project.py:9` refuses the root key |
| D3-20 `facets.distribution` | non-goal of dialect 4 | `narrowed-with-rationale` | No key, and no register reproduces `connectivity/discovery/partition/scope` either -- stated as a loss, not as owned |
| D3-21 `facets.adaptation` | **still open** | `not-yet-migrated` | No key; the only D4 machine (`collection/dialect4/model.py:17-24`) is in 0 of 25 normative contracts, so naming it a successor would invent the mapping |
| D3-22 `facets.compute` | owned elsewhere, by domain | `externally-owned` | `oaif/architecture.py:53-54` (10 substrates) + `governance/platforms/platform-capability-matrix.md:39-43` + `bindings/catalog.json` (120 entries); none reproduces the six facet fields |
| D3-23 state pinning | owned elsewhere | `externally-owned` | `schemas/profiles.json` `state_mode` on 2 of 19 entries, classified normative at `governance/normative-status.json:2103`; enforced at `oaif/contract.py:1106-1108` |
| D3-24 `profiles` | owned elsewhere | `externally-owned` | Same register, 19 values; `conformance/profiles.md`; 13/13 `sdk/*/manifest.json` carry the limb in `not_expressed` |
| D3-25 `extensions` | owned elsewhere | `externally-owned` | `oaif/extensions.py` + `extensions/register.json` (4 records, plus `namespaces`, `declines`, `unsupported`); 13/13 manifests; refusal at `collection/dialect4/project.py:9` |
| D3-28 `external` + digest | **still open** | `not-yet-migrated` | No D4 key at all. `$defs/externalReference` names authority and version but declares no digest property; `extensions/register.json` pins `sha256` and `canonical_sha256` for extension records only |
| D3-29 `tensor` | non-goal of dialect 4 | `narrowed-with-rationale` | Ten D4 forms; `array` (`oneOf/7`) gives `element` plus `length` only; no `shape` and no `layout` anywhere in the schema |
| D3-39 read-path census | **still open** | `not-yet-migrated` | `collection/dialect4/model.py:61-68` bounds nothing; the `1048576` at `:262,:268` is a per-value declared limit, not a document bound. Release lane owns it; §7's exclusion stands |

**Counts that follow from the table: 0 rows gained a dialect-4 carrier** -- none exists, and the key enumeration
is cited per row. **5 rows are recorded as intentional non-goals of the grammar**, each with the disclaiming
clause named (D3-11, D3-14, D3-18, D3-20, D3-29). **4 rows are recorded as owned by a named, verified artifact**
(D3-22, D3-23, D3-24, D3-25). **4 rows stay `not-yet-migrated` and are not closed** (D3-16, D3-21, D3-28,
D3-39); 5 + 4 + 4 = 13. The residual after this adjudication is 8 rows -- 4 open plus 4 held outside the grammar
by a named owner -- down from 13, and those 4 are the only capability gaps this file still admits.

**8.4 Two mechanical notes from doing the measurement.** (a) The path `collection-4.0.0/dialect4/` used by
`governance/relocation/owner-decision-request-F-4-implementation.md` and by older prose in this file is not a
path in this tree at this revision: `git ls-files` returns nothing for it, and the artifacts live at
collection/dialect4/ -- the relocation owner decision G-2 of 2026-12-23 records, in
`governance/normative-status.json` and in `schemas/interface.schema.json:5`. Every citation above uses the live
path. (b) Several §1 "Where declared" anchors had drifted by one to three lines once the interface schema was
retokened and the F-7 `access` narrowing removed a semantic branch. The anchors this section relied on were
re-read and corrected in the rows above: `$defs/outcome` 405-420, `$defs/artifactRef` 1430-1454, root
`profiles` 1500-1511, root `extensions` and `required_extensions` 1532 and 1544, `STATE_PINNING_PROFILES`
640-643. Anchors this section did not need -- among them `grammar/ebnf.txt:398`'s outcome range and §7's
`collection/dialect4/project.py:46,50` -- are left exactly as their authors wrote them and are recorded here as known-unverified
rather than silently trusted.
