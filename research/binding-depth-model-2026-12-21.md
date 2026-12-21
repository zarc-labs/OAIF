# Binding-depth model and phased deepening plan — DRAFT design record (OAIF #364, phase 1)

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT design record.** Authored 2026-12-21 in branch
`gap/issue-364-binding-depth-phase1` from `origin/pre-main` at
`9540a15524f90bdb5ca38d59b2279185bed06eec`. Filed against OAIF issue #364
("Epic: binding depth beyond single read-only uint32 — types, operations, events,
write effects, errors, state, real-time (phased slices)"). This record is the
phase-1 increment: a design only. It **changes no catalog row**, adds **no
runtime, wire or schema semantics**, implements **no new slice type**, admits
**no row**, and claims **no qualification, conformance, certification,
admission or acceptance** anywhere. Every plan item below is a proposal pending
owner admission; the whole record is DRAFT and admission of any part of it is
owner-gated.

## 1. Measured baseline (commands + output, revision-pinned)

All measurements below were taken at `9540a15524f90bdb5ca38d59b2279185bed06eec`
(the tip of `origin/pre-main` when this record was authored) in this worktree.
Each re-measures with the quoted command; counts are published revision-pinned
per the campaign honesty rules.

### 1.1 Catalog census

Command: `python -c "import json,collections; cat=json.load(open('bindings/catalog.json',encoding='utf-8')); e=cat['entries']; print(collections.Counter(x['state'] for x in e)); print(collections.Counter(x['exercise_kind'] for x in e if x['state']=='EXECUTABLE_SLICE')); print(collections.Counter(x['evidence_basis'] for x in e)); print(collections.Counter(x['qualification_state'] for x in e))"`

Output (abridged to the figures used here):

- entries: 120 — `EXECUTABLE_SLICE` 73, `PLANNED_NOT_TESTED` 47.
- executable kinds: `NATIVE` 50, `WIRE` 15, `MODEL` 8.
- `evidence_basis`: `HOST_BINDING_ONLY` 70, `NO_SLICE_RECORDED` 47,
  `ABSENCE_REFUTED` 3 (`MATTER`, `ROCM`, `CUDA`).
- `qualification_state`: `NOT_ASSESSED_BY_REFERENCE_TOOL` 120 (all rows).

Every one of the 73 executable rows carries `uint32` or a `*_u32` profile
literal (measured: 73 of 73 `EXECUTABLE_SLICE` rows match `uint32` in their
serialized entry or `u32` in `profile`; zero exceptions). The issue premise
"all 73 executable slices are single read-only uint32 bindings" is **confirmed**
at this revision; `bindings/README.md` states the narrowing itself: "Each
implemented candidate reference profile carries exactly one read-only uint32
property or event … The other types, multi-member operations, actions, write
effects, streaming behavior, errors, state, trust and real-time guarantees are
unimplemented in these wire exercises."

### 1.2 Test-reference census

Source: `research/catalog-test-inventory-2026-12-21.md` (strict tier). Result:
72 of 73 executable slices are test-referenced by profile literal; the single
strict-tier miss (`WIT-WASI`) is exercised through `models.PROFILES` registry
iteration in `tests/test_model_bindings.py`; **zero executable slices lack test
coverage**. This inventory is the carrier-selection authority for every phase
below: deepening starts on carriers that already have a green test surface.

### 1.3 Register dispositions

Command: `python -c "import json,collections; reg=json.load(open('governance/completion-register.json',encoding='utf-8')); rows=[r for r in reg['rows'] if r['record_class']=='interface_capability']; fam=collections.defaultdict(collections.Counter); [fam[f].update(d.values()) for r in rows for f,d in [(r['id'],r['families'])]]; [print(f,dict(fam[f])) for f in sorted(fam)]"`

Output: 35 `interface_capability` rows —
`model`: REFUSED 17, FAITHFUL 2, CONDITIONAL 10, UNEXERCISED 6;
`wire`: REFUSED 17, FAITHFUL 3, CONDITIONAL 8, UNEXERCISED 7;
`native`: REFUSED 17, CONDITIONAL 10, UNEXERCISED 8;
`planned`: UNEXERCISED 35. `LOSSY` appears 0 times. The issue premise is
**confirmed**.

### 1.4 The frozen framework already declares the deep vocabulary

Measured in-repo at this revision (read-only inspection; nothing here is
proposed to change):

- **Closed primitive type set** — `oaif/contract.py` `PRIMITIVES`: `bool`,
  `unit`, `decimal`, `rational`, `float16`, `bfloat16`, `float32`, `float64`,
  `int8`, `int16`, `int32`, `int64`, `uint8`, `uint16`, `uint32`, `uint64`
  (16 types). `oaif/wire.py` already derives per-type bounds from this set
  (`primitive_maximum`) rather than restating numeric limits.
- **Member-kind vocabulary** — `schemas/interface.schema.json` declares
  `property`, `operation`, `action`, `event`, `stream`. Operation and action
  members already declare `input`, `output`, `execution` (`sync`/`async`),
  `effect` (`read_only`/`logical_write`/`physical`), `errors`, `outcomes`,
  `availability`; action adds `feedback`. `oaif/wire.py` narrows its own slice
  to `WIRE_KIND_SELECTION = ("property", "event")` and `WIRE_TYPE = "uint32"`
  — slice-local policy, validated against the declared vocabulary, not a core
  limitation.
- **Outcome taxonomy** — `oaif/outcome.py` carries the closed 11-category
  vocabulary (`accepted`, `succeeded`, `rejected`, `failed`, `cancelled`,
  `timeout`, `unavailable`, `invalid`, `unauthorized`, `stale`, `unsupported`,
  `conflict`) with the acceptance/terminal split from
  `specification/core.md:72-77`, cross-checked against the schema and spec
  sentence by `tests/test_outcome.py`.
- **Review-value discipline** — `oaif/value.py` (off-limits; read here only)
  already validates `bool`, exact `decimal`/`rational`, and float domains on
  exact representability grids (`FLOATS`, `float_at`, refusal of negative zero
  and nonfinite patterns). Typed widening therefore needs **no new value
  semantics**, only new profile rows that narrow this existing discipline.
- **Profile/facet system** — `schemas/profiles.json` declares profiles
  (`embedded`, `realtime`, `safety`, `secure`, `stateful`, `stateless`,
  `asynchronous`, `streaming`, …) each with `required_facets`
  (`timing`, `resource`, `safety`, `trust`, `state`, `delivery`);
  `specification/core.md` fixes facets as contract-scoped with one timing
  class, one `deadline_ns`, one delivery policy and one payload bound per
  contract.
- **Effect semantics** — `specification/core.md`: `effect` is
  `read_only`/`logical_write`/`physical`; "A physical effect always requires
  explicit trust, safety and non-best-effort timing facets"; write "is a
  request to change state, not evidence that the physical effect completed".

**Central design conclusion:** every dimension of binding depth this epic
plans is already expressed in the frozen semantic framework. Deepening is
therefore, in every phase, *catalog-row work plus slice narrowing/extension
within the declared vocabulary* — never a runtime, wire-protocol or schema
addition. Any proposal in this record that would require a new core construct
is out of scope by construction and is marked as such.

## 2. The binding-depth model (seven dimensions)

For each dimension: what the frozen core declares, what today's 73 slices
exercise, and what a deepened slice profile would add. "Adds" columns are
proposal text only — each is a draft catalog-row candidate, owner-gated.

### 2.1 Types

- Declared: the 16-type closed primitive set (`oaif/contract.py`), exact
  `unit`/`range` with float endpoint outward-resolution, tensor/external/
  nullable member forms (`specification/core.md` §3).
- Exercised: `uint32` only, one member, read-only.
- Deepening adds (draft): typed-scalar profiles on proven carriers —
  boolean, closed-enum (ordinal), signed 64-bit and float64 value profiles —
  each narrowing the existing `validate_value` discipline and the existing
  canonical-decimal/varint grammar family. Composite types (records, arrays,
  maps, unions) stay **out of phase 1**; they ride later type phases only via
  the already-declared member forms and need their own design pass before any
  slice proposal.

### 2.2 Operations

- Declared: `operation` and `action` members with typed input/output,
  `execution: sync|async`, `effect`, `errors`, `outcomes`, `availability`
  (`schemas/interface.schema.json`; core.md §4).
- Exercised: none — every wire slice refuses non-property/event members
  (`wire.py` `WIRE_KIND_SELECTION`); the two request-response native slices
  (`grpc_unary_u32`, `ocpp_j_data_u32`) exercise transport request/response
  shape, not declared operation semantics.
- Deepening adds (draft): one operation-profile family on the request-response
  carriers (HTTP, gRPC, CoAP), one typed request and one terminal typed output
  or a declared error; sync execution only in the first slice; async
  acceptance/handle semantics deferred to a dedicated slice with delivery
  facets. No action (goal/feedback/cancel) slice until the operation slice
  pattern is proven; actions additionally need `feedback` and terminal
  success/failure/cancellation discipline.

### 2.3 Events (and streams)

- Declared: `event` (notification of a fact) and `stream` (series of typed
  samples with a delivery facet establishing reliability/ordering/queue
  policy/freshness) member kinds.
- Exercised: single-event occurrences only — `cloudevents_u32` and
  `mqtt_publish_u32` carry one uint32 event payload; `asyncapi_event_u32` and
  `ifex_event_u32` are single-event model projections. No multi-member event
  profile and no stream slice exists.
- Deepening adds (draft): multi-member event profiles on the event-family
  carriers (CloudEvents, MQTT, AsyncAPI), then a first stream slice with a
  declared delivery facet. Ordering/backpressure claims stay inside the
  facet's declared policy; no transport QoS promise is made beyond it.

### 2.4 Write effects

- Declared: property `access: read|write|readwrite` with mandatory `effect`
  when writable; `effect: logical_write` vs `physical`; write is a request to
  change state, never evidence the physical effect completed.
- Exercised: read-only only (`wire.py` refuses `access != "read"`).
- Deepening adds (draft): `logical_write` property profiles on writable-capable
  carriers, scoped explicitly (synthetic in-process targets only — the
  existing discipline already contains writes in `opcua_variable_u32`,
  `uds_isotp_u32`, `hdf5_u32`), plus operation profiles (§2.2) whose declared
  effect is `logical_write`. **Physical-effect slices are never simulated:**
  any profile that would declare `effect: physical` requires explicit trust,
  safety and non-best-effort timing facets and independent hardware evidence
  (core.md), so physical-effect admission is marked
  `PHYSICAL_HARDWARE_REQUIRED` and owner-gated in every phase.

### 2.5 Errors and outcomes

- Declared: per-member `errors` dictionary (names → payload types; empty means
  no domain-specific errors, not immunity to infrastructure failure) and the
  closed 11-category outcome vocabulary with the acceptance/terminal split.
- Exercised: none as declared semantics. Refusals exist as *slice behavior*
  (out-of-domain, noncanonical, trailing-data refusals) but no slice declares
  an `errors` dictionary or an `outcomes` list.
- Deepening adds (draft): error/outcome declaration profiles tied to the
  GSDV-09 REFINE_EXISTING drafts (`research/global-sdv-coverage-2026-12-18/`),
  starting with the outcome vocabulary's already-pinned categories as the
  closed set — no new outcome category may be invented in a slice; wire codes,
  retries, correlation and deadline handling stay binding-side per
  core.md:77. Transport status never implies domain success (the model's own
  rule; slices must record it as a refusal class, not a pass).

### 2.6 State

- Declared: `stateful`/`stateless` profiles requiring the `state` facet;
  transitions identify trigger names from members or declared system events;
  state-machine implementation and guards remain provider obligations.
- Exercised: none — the wire slice refuses contracts carrying `profiles`.
- Deepening adds (draft): a stateful state-machine profile slice (declared
  transitions, trigger names, refusal of undeclared transitions) on one model
  carrier and one wire carrier, tied to the profile system; provider-side
  implementation behavior stays a provider obligation and is never claimed by
  the reference slice.

### 2.7 Real-time

- Declared: contract-scoped `timing` facet with one `deadline_ns` and one
  timing class per contract; `realtime` profile requires `timing` + `resource`
  facets; GSDV-21 is `RECORDED_REFINE_EXISTING[PHYSICAL_HARDWARE_REQUIRED]`.
- Exercised: none. `ptp_v2_timing_u32` and `tsn_8021q_frame_u32` carry
  timestamp/priority *fields* — they exercise no timing guarantee.
- Deepening adds (draft): declaration-level real-time profiles (a contract
  carrying the timing/resource facets and a slice that validates facet shape
  and refusal of absent facets) — **declaration and refusal only**. Every
  measured real-time claim (jitter, deadline adherence, scheduling policy,
  overload outcome) is `PHYSICAL_HARDWARE_REQUIRED` on MCU/HPC reference
  targets per GSDV-21 and is never a simulated pass; the slice record says so
  explicitly.

## 3. Phased slice plan with owner-gate markings and freeze-manifest implications

The phase decomposition follows the issue's six phases. For every phase, the
gate markings are explicit:

- **Owner-gated in every phase (never agent-admissible):** new catalog rows
  (frozen byte surface), any normative slice admission, all gate records
  (`tests/test_release_gates.py:215` refuses agent actors — the gate is not
  weakened; agent work stops at the draft/decision boundary), promotion of any
  slice to "admitted" status.
- **Agent-doable in every phase:** design text, slice implementation and tests
  for rows that already exist or for a draft row proposed here, research
  records, and the reviewed baseline-build republish mechanics.
- **Freeze-manifest implication (every phase):** each phase adds catalog rows
  and/or new tracked slice/test files, so each phase's tranche ends with the
  freeze-manifest republish as its **LAST commit**: re-measure the concurrent
  re-measure campaign first, then
  `python -m oaif baseline-build --verdict-run <settled-run> --verdict-tests <N> --verdict-revision <rev> --revision $(git rev-parse HEAD) --out governance/baseline-3.0.0.json`,
  then `python -m oaif baseline-verify` must pass, then commit the manifest.
  `governance/baseline-3.0.0.json` is never hand-edited. `oaif/qualification.py`,
  `oaif/value.py`, `tests/test_architecture_inventory.py` and
  `tests/test_digest_index.py` stay untouched in every phase.
- **Count-move rule (every catalog-touching phase):** if a registry count
  moves, the prose in `specification/future-interoperability.md` (and any
  `bindings/README.md` / `README.md` count it feeds) must move in the **same
  commit** — `tests/test_spec_claims.py` enforces prose, code and freeze
  record agreeing. The current pinned prose (measured at this revision):
  "The candidate now exercises 73 explicitly scoped uint32 binding profiles:
  15 wire profiles … eight native-syntax model projections and fifty native
  API/ABI slices … 120 technology targets … the remaining 47 are recorded as
  planned". A phase that adds a typed-scalar profile that is *not* uint32 also
  moves the "uint32 binding profiles" qualifier in that sentence; the phase's
  first commit must therefore restate it coherently, and the sentence's
  derivation must stay truthful (a bool profile is not a uint32 profile).
- **Change-control rule (every phase):** `governance/design-freeze.md` —
  identify the frozen revision, document impact and evidence, regenerate the
  manifest in a reviewed change, produce a newly identifiable candidate
  revision with successful CI. No phase promotes to `main` before its verdict
  settles; branch from `pre-main`, PR to `pre-main`.

### Phase table

| Phase | Content (draft) | Candidate carriers (test-referenced at §1.2) | Catalog edits | Owner-gate marks | Freeze-manifest implication |
| --- | --- | --- | --- | --- | --- |
| 1 | Typed scalar widening (§4 detailed design) | `json_u32`, `xml_u32`, `cbor_u32`, `msgpack_u32`, `modbus_read_u32`, `can_payload_u32_le`, `http_openapi_u32` (all WIRE, all strict-tier test-referenced) | New draft rows proposed here; admission owner-gated | Rows + admission: owner | Republish LAST; count-move prose in same commit |
| 2 | Multi-member event/stream profiles | `cloudevents_u32`, `mqtt_publish_u32`, `asyncapi_event_u32`, `ifex_event_u32` | New rows required | Rows + admission: owner | Republish LAST; count-move prose |
| 3 | Write effects / method operations | `http_openapi_u32`, `grpc_unary_u32`, `coap_read_u32`, `opcua_variable_u32` (existing write discipline) | New rows required | Rows + admission: owner; `physical` effect: `PHYSICAL_HARDWARE_REQUIRED`, never simulated | Republish LAST; count-move prose |
| 4 | Error/outcome models (GSDV-09) | phase-1/2/3 carriers; closed 11-category vocabulary only | New rows required | Rows + admission: owner; GSDV-09 disposition move: owner | Republish LAST; count-move prose |
| 5 | State machines + trust facets | one model carrier + one wire carrier; `schemas/profiles.json` `stateful`/`secure` profiles | New rows required | Rows + admission: owner; profile admission: owner | Republish LAST; count-move prose |
| 6 | Real-time guarantees (GSDV-21) | declaration/refusal slices on timing-capable carriers (`ptp_v2_timing_u32` field discipline as precedent) | New rows required | Rows + admission: owner; **all measured timing limbs `PHYSICAL_HARDWARE_REQUIRED`** | Republish LAST; count-move prose |

Phase ordering constraint: each phase's slices reuse the previous phase's
proven narrowing pattern (per-profile declared type/kind selection validated
against the closed vocabulary, the way `wire.py` does today), so a phase ships
only on carriers already green. GSDV-27 (`REJECTED_JUSTIFIED`) stays rejected
unless the owner reopens it; no phase re-litigates it.

## 4. Phase-1 detailed design: typed scalar widening

### 4.1 Scope and non-goals

Phase 1 extends the exact-semantic-domain pattern to typed scalars on carriers
that already have test coverage. It does **not**: touch `oaif/value.py` (its
discipline already admits every type phase 1 needs), add runtime or wire
protocol semantics, change the width of any existing profile, widen any
existing catalog row, or admit anything. Implementation of the slices named
here is a later tranche; this section is the design they must be built
against.

### 4.2 Type selection mechanism (slice-local, no schema change)

The design keeps `wire.py`'s derivation discipline and generalizes it without
new core constructs:

- A new profile declares, slice-locally, exactly one admitted member type from
  the closed `PRIMITIVES` set — the same shape as today's `WIRE_TYPE =
  "uint32"` — plus a declared width basis already present in
  `schemas/wire-plan.schema.json` (`fixed_width_octets`, `max_width_octets`,
  `octet_bounded_profiles`). The declared type is checked against `PRIMITIVES`
  at import the way `primitive_maximum` checks it today, so an undeclared type
  breaks the slice instead of silently widening it.
- The member-kind selection stays `("property", "event")` in phase 1; read-only
  property discipline is unchanged. Enum is represented as a property whose
  type is the contract's declared closed enumeration and whose wire form is the
  canonical decimal token — no new enum wire construct. (`schemas/interface.schema.json`
  already declares the `enum` type kind as a closed name→integer-code map with
  1..128 members; the wire form carries the declared code of a member, and any
  code outside the contract's declared map is a refusal.)
- Bounds come from the declared primitive domain and the contract's own
  `range` when present (the outward-resolution rule for float endpoints in
  core.md applies unchanged); no epsilon, ulp count or tolerance is
  introduced.

### 4.3 Proposed draft profile rows (owner-gated; none admitted here)

Naming follows the existing `*_u32` convention so a widening is visible in the
name. Proposed rows, each on an existing strict-tier test-referenced carrier:

| Draft profile ID | Carrier | Type | Wire form (canonical, exact) |
| --- | --- | --- | --- |
| `json_bool` | JSON data slice | `bool` | RFC 8259 literals `true` / `false`, ASCII, no other token accepted |
| `json_i64` | JSON data slice | `int64` | canonical signed decimal token: optional single `-`, no leading zeros, no `+`, domain `-2^63 .. 2^63-1` |
| `json_f64` | JSON data slice | `float64` | shortest round-trippable decimal per `oaif/value.py` grid discipline; negative zero and nonfinite patterns refused; exact-string pin required |
| `xml_bool` / `xml_i64` | XML data slice | `bool` / `int64` | same tokens inside `<value>…</value>`, no attributes/DTD/entities (existing discipline) |
| `cbor_bool` / `cbor_i64` | CBOR data slice | `bool` / `int64` | major types 7 (`false`/`true`) and 5 (negative, the int64 domain's exact subset); shortest encoding only |
| `msgpack_bool` | MessagePack data slice | `bool` | `false` 0xC2 / `true` 0xC3 single octets only |
| `modbus_read_bool2` | Modbus function-03 carrier | `bool` | two-register response PDU, one octet carrying the bool in its declared position, canonical form only |
| `modbus_read_i64` | Modbus function-03 carrier | `int64` | four-register response PDU (0x03 0x08 + 8 octets), big-endian words high-first by the same explicit profile choice as today |
| `http_openapi_bool` | HTTP/OpenAPI carrier | `bool` | JSON body `true`/`false` against a generated OpenAPI 3.1.1 boolean response schema |

Deliberate exclusions, with reasons recorded so the phase cannot drift:

- **No CAN typed widening in phase 1.** `can_payload_u32_le` is a declared
  fixed 4-octet representation; an `int64` (8 octets) or a second bool layout
  cannot ride it without changing the fixed-width declaration in
  `wire-plan.schema.json` — a schema-level edit on the frozen surface. The
  issue's phase-1 sketch names CAN; this design corrects that limb: CAN typed
  widening is deferred to a phase whose tranche explicitly proposes the new
  width-basis declaration as an owner-reviewed schema change, or rides a
  later carrier (`dbc_signal_u32` model row) where the bit layout is declared
  per signal instead of fixed by the profile. The issue's other phase-1
  carriers (Modbus, JSON family) are unaffected.
- **No enum row in phase 1's first tranche.** Enums need the contract to carry
  a closed member list; `interface.schema.json` already expresses enumeration,
  but the canonical-decimal-code wire design above must first be proven on
  `bool`/`i64` rows. The enum row is drafted for phase 1's second tranche, same mechanism.
- **`float64` rides only the JSON/XML text carriers in phase 1**, because
  their canonical-decimal discipline is exact-string-pinnable; binary float
  encodings (CBOR/MessagePack doubles) add a byte-level grid pin and wait for
  the vector set below to be proven first.

### 4.4 Encode/decode design and round-trip vectors

Every proposed profile follows the existing slice contract, stated here as the
design the implementing tranche must satisfy:

1. **Encode** produces exactly one canonical byte form; the envelope bound
   check (`PAYLOAD_MIN_OCTETS..PAYLOAD_MAX_OCTETS`) and the declared width
   basis apply unchanged.
2. **Decode** re-encodes and requires byte equality with the received payload
   for every profile except `cloudevents`-style order-free forms (the existing
   exemption pattern), so a noncanonical spelling is a refusal, never a
   coercion.
3. **Value gate**: decoded values pass through the existing
   `oaif/value.py` `validate_value` discipline (read-only reuse) against the
   contract's declared type and range; out-of-domain, negative-zero,
   nonfinite, leading-zero, `+`-signed, trailing-data, duplicate-key and
   unknown-token inputs are refusals with named guards (the existing
   `fail(...)` pattern).
4. **Round-trip vector set** (mandatory per profile, pinned in the tranche's
   tests): boundary values of the declared domain (e.g. `int64`: `-2^63`,
   `-1`, `0`, `1`, `2^63-1`; `bool`: both literals; `float64`: the value.py
   grid endpoints incl. subnormal boundary and the outward-resolved range
   endpoints), a random/boundary sweep reusing the existing
   25-value × 2-direction × two-implementation discipline of
   `tests/test_wire_interop.py` where the profile is cross-language, plus the
   refusal classes above. Pinned byte vectors are authored in the tranche,
   reviewed here as a requirement, not asserted in this record.

Example pinned-form expectations (design statements; the implementing tranche
authors the actual bytes and tests): `json_bool` encodes `true` as the 4
octets `74 72 75 65`; `json_i64` encodes `-42` as `2D 34 32` and refuses
`-042`, `+42`, `42.0`, `42 ` (trailing space); `cbor_i64` encodes `0` as
`00` and refuses the positive-integer major type 0 for a negative value.

### 4.5 Phase-1 gate markings

- Draft rows above: **owner-gated** (frozen byte surface; admission and
  normative status reserved).
- Slice implementation + tests once rows are admitted (or against a draft row
  per the issue's implementation guidance): agent-doable, CI-verified, no
  admission claim.
- Catalog edit tranche: baseline-build republish as LAST commit, campaign
  re-measured first; count-move prose (`specification/future-interoperability.md`
  "73 explicitly scoped uint32 binding profiles" and the README status counts)
  in the same commit as the catalog edit.
- `qualification_state` for any new row stays `NOT_ASSESSED_BY_REFERENCE_TOOL`
  until independent evidence and approval; the completion gate stays BLOCKED.

## 5. Non-claims (binding for this record and its phases)

- No admission, approval, qualification, conformance, certification or
  acceptance is made or implied by anything in this record; slices "carry a
  value here … not admission, approval or qualification"
  (`bindings/README.md`).
- MODEL projections stay `native_tool_conformance: NOT_ASSESSED`; no pinned
  compiler is run by this record.
- Hardware and real-time limbs are `PHYSICAL_HARDWARE_REQUIRED` — never a
  simulated pass; physical-effect members are never admitted by simulation.
- GSDV-27 (`REJECTED_JUSTIFIED`) stays rejected unless the owner reopens it.
- No rights determination is made for any named technology.
- This record is DRAFT; admission of the phase plan, of any proposed row, and
  of any slice is owner-gated.