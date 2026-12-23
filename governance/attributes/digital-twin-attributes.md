# WP-25 Digital-twin verifiability attributes — register and proposed extension

Status: **PROPOSED / NOT NORMATIVE.** Authored 2026-12-22 by lane W2-E (actor `DELEGATED_AGENT`;
reviewer, approver `VACANT`) at baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c`. The companion
`governance/attributes/digital-twin-attributes.schema.json` is a proposal awaiting relocation, read by
nothing today; see `governance/attributes/README.md`.

Question this register answers: **what must a contract declare so that an observation made against it in
a digital twin is verifiable by somebody else?** Four groups: simulation-fidelity claims, scenario
coverage, ODD representation, evidence provenance. The answer splits cleanly — one of the four has a
real carrier already, and three do not.

## 1. Real in-repo material, measured

This package is not speculative; the twin surface exists in the corpus and is the largest family in it.

| Anchor | Measurement | Location |
| --- | --- | --- |
| Twin-family contracts | 4 of 25 — `engineering_twin_01..04`, 80 of 410 members (40 property + 40 event) | collection-4.0.0/contracts/ |
| Twin trace items | 40 of 205 | collection-4.0.0/trace/engineering_twin.json |
| Digital-twin work package | 1 member, `digital_twin_assurance_and_evolution_contracts_fut_wp_oa_12`, priority **P3 (proposed)** | `collection-4.0.0/contracts/foundation_oa_02.json:227` |
| Simulation-flavoured prose in the corpus | `simulation` 50 occurrences in 8 files — **all inside `description` prose, 0 structural uses of `facets.simulation`** | key-membership test |
| `facets.simulation` declared | `time_mode` (`virtual`\|`real`), `seed`, `replay` (`deterministic_required`\|`best_effort`), `scenario_ref` | `schemas/interface.schema.json:1365` |
| Facet meaning as the repo states it | `"simulation": "time mode, seed, replay behavior and scenario reference"` | `oaif/models.py:82` |
| Profile binding | `simulation` profile requires facets `simulation` + `timing`; `profiles` enum has 19 values | `schemas/profiles.json` |
| Worked instantiation | `examples/simulator.yaml`: `profiles: [simulation, asynchronous, stateful]`, `facets.simulation = {time_mode: virtual, seed: "123", replay: deterministic_required, scenario_ref: "synthetic:bench"}`, `facets.timing.clock.kind = simulation` | example, `id: org.example.simulation_job` |
| Refusal-side instantiation | `tck/fixtures/TCK-TIME_DOMAINS/pass/contract.json` carries `resource`+`simulation`+`timing` with `profiles: [realtime]`; the paired refusal fixture flips the clock kind only | `tck/fixtures/TCK-TIME_DOMAINS/` |
| Native OpenX slices | 2 of the 50 `NATIVE_SLICES` entries at `oaif/native.py:998`: `osi_sensor_view_u32`, `openscenario_u32` | described at `oaif/profile_registry.py:137-138` |
| OpenX trace families | `OSI` on 16 contracts, `OPENDRIVE` on 15, `OPENSCENARIO` on 13, `FMI` on 6; `OpenODD` named in 2 contract descriptions | trace `standards_families` |
| Coverage of the quantitative fields a twin argument needs | `unit` 62/869 (7.1 %), `range` 66/869 (7.6 %), `max_items` 13/869 (1.5 %), no member-level cardinality field | recomputed from the 25 contracts |

The two native slices are worth quoting exactly, because they define how far the repository may go on its
own words — `oaif/profile_registry.py:138` describes `openscenario_u32` as *"ASAM OpenSCENARIO 1.x
scenario and its paired OpenDRIVE road authored through the pinned model, schema-validated and re-parsed
with the observation carried as a document parameter"*, and the module docstrings at
`oaif/native_scenario.py:1-6` and `oaif/native_osi.py:1-6` add: *"A pass here is a
reference-implementation observation made on the host. It is not an independent, interoperability,
hardware or approval claim."* Verifiability of a twin run therefore begins with what an author declares
about the run, and ends there.

## 2. Decision per group: reuse, or draft because nothing exists

### 2.1 Simulation determinism — **REUSE `facets.simulation`; do not design a new carrier**

`time_mode`, `seed`, `replay` and `scenario_ref` are already the exact four fields a reproducible twin run
needs, they are bound to the `simulation` profile, they are demonstrated in
`examples/simulator.yaml` and `tck/fixtures/TCK-TIME_DOMAINS/`, and a checker refusal exists for the
one cross-facet consistency rule the grammar can state: the TCK case `demonstrates` that *"The declared
clock kind and the declared simulation time mode have to agree, so a contract cannot ask a simulated
clock to be read as wall time."*

Instantiating the existing facet **beats designing a new attribute** on every axis: no new vocabulary, no
new closed-facet-key problem (the facet node is `additionalProperties: false` and
`tests/test_artifact_classes.py` refuses a `patternProperties` block anywhere in the published tree), and
no second answer to "is this run replayable?". The action item is therefore in the corpus, not in this
register: 0 of 25 normative contracts instantiate it.

Two hard limits, recorded: the case itself states *"No clock ticked… no monotonic source, no leap second,
no clock jump and no synchronisation between hosts was observed"*, and its `external.level` is
`PHYSICAL_HARDWARE_QUALIFIED`. And `DIALECT4_PROJECTION: NONE_UNPROJECTABLE_TODAY` — dialect 4 has no
field for facets, so a contract that starts declaring simulation semantics loses them in the collection's
own projection, silently.

### 2.2 Simulation-fidelity claims — **DRAFT, because there is no carrier**

Nothing in either dialect can state *in what respect* a model is faithful, or that a claim was
corroborated against anything. A bare "high fidelity" token would be worse than nothing. Proposed shape
(`fidelity` in the draft schema) is deliberately an **assertion with a basis and a named non-validity**:
`claim` (bounded prose), `basis` ∈ `author_asserted` | `correlation_run_cited` | `not_estimated`,
`reference_ref` (locator; required unless `basis: not_estimated`), and `not_validated_for` (a closed list
of the regimes the claim does **not** cover: `regulatory_submission`, `hardware_in_loop`,
`operational_deployment`, `extreme_environment`, `sensor_physics`, `human_factors`). The last field is
the one that keeps the attribute honest; a fidelity claim without it is a marketing statement.

### 2.3 Scenario coverage — **DRAFT, with a denominator rule**

The corpus already has the right member to anchor this:
`engineering_twin_03.json`'s `automated_scenario_exploration_and_coverage_measurement_st_n24` declares
*"Bounded virtual scenario variation, deterministic seeds, constraints, coverage reporting and trace to
declared ODD objectives; no adversarial real-world control."* So the intent exists in prose with no
structure behind it. A coverage number without a denominator is unfalsifiable, so the draft requires
`metric` + `denominator` + `method` + `uncovered`, and forbids a bare percentage. `geographically_diverse_traffic_and_road_scenario_libraries_st_n21`
supplies the second anchor: *"Rights-cleared or generated road/traffic scenario templates across regions,
road types and environmental conditions; versioned classifications"* — rights state is part of coverage
provenance, not an afterthought.

### 2.4 ODD representation — **DRAFT as a locator only; refuse an ODD model**

`vehicle_semantics_02.json`'s `automated_driving_operational_design_domain_contracts_oa_n16` already
states both the requirement and the boundary: *"Machine-readable ODD attributes, environmental/geographic
boundaries, confidence and status; align applicable OpenODD and scenario taxonomy **without claiming
safety**."* Meanwhile `specification/assurance.md` records item definition and ODD as
`NOT_APPLICABLE — contract facets (safety, timing, adaptation, delivery) can declare ODD-adjacent limits,
but an item definition is not this repository's artifact`.

That settles it: OAIF may carry an `odd_ref` locator plus a `confidence` and `status` token, and may
declare that its ODD vocabulary is *aligned-to* an external schema. Authoring an ODD model inside a
contract grammar would collide with OpenODD for no benefit and would be an admission act. `ASAM OpenODD
schema text: NOT_OBTAINED — acquisition owner: simulation-standards liaison`, so no OpenODD field name is
reproduced anywhere here.

### 2.5 Evidence provenance — **DRAFT, reusing the trace record's own vocabulary**

The trace files already distinguish the boundaries a provenance record must name. Every one of the 205
items carries an `explanation` node with exactly six keys: `producer_role`, `consumer_role`, `available`,
`unavailable`, `event`, `behavior_boundary`. That is the corpus's existing boundary grammar — producer,
consumer, unavailable-data, event and behaviour — and it should be *reused* rather than re-invented. What
it lacks is anything about **the run**: which model, which seed beyond the facet, which toolchain, which
digest. The draft adds a `provenance` group with `producer` / `consumer` role tokens taken from the trace
vocabulary, plus `model_ref`, `model_revision`, `toolchain_ref`, `seed`, `artifact_digest` (64-hex,
matching the `artifact_sha256` shape already used by `facets.ai` and `facets.adaptation`) and
`run_ref`. `synthetic_sensor_uncertainty_modeling_st_n23` — *"seeded sampling and provenance"* — is the
corpus member that most obviously wants this block, and cannot currently express it.

## 3. External sources — nothing primary was readable

| Document | Used for | Status |
| --- | --- | --- |
| ITU-T Y.4225 (07/24), "Requirements and capability framework of digital twin for intelligent transport system" — re-anchored 2026-12-23 from "(SDV reference framework, as named by the directive)", which the publisher's own title does not support; status "In force" per the index | virtual-verification / repeatability framing — which the correct title supports *better* than the gloss did, digital twin being the document's subject, so the mapping stands and only its label moved | `NOT_OBTAINED — acquisition owner: standards-body liaison`. No in-tree token exists (measured: 0 hits for `Y.4225` across collection-4.0.0/, specification/, `bindings/catalog.json`), so **no clause, requirement number or scope sentence is stated**; a title read from a public index is not the recommendation body, and whether OAIF's attribute model should track that framework's capability model is an owner decision |
| UNECE R155 / R156 (repeatable, evidence-rich virtual verification expectations) | §2.1, §2.3 rationale | `NOT_OBTAINED — acquisition owner: regulatory-affairs liaison`; unece.org returned HTTP 403 on 2026-12-22 |
| ASAM OpenDRIVE, OpenSCENARIO, OSI, OpenODD, OpenLABEL specifications and schemas | §2.4 alignment targets | `NOT_OBTAINED — acquisition owner: simulation-standards liaison`. `specification/references.md` carries only an `ASAM` portal row at edition `NOT_VERIFIED`, and research/asam-family-gap-draft-2026-12-21.md records that ODS, OpenLABEL and OpenCRG have **no catalog row at all** |
| FMI 3 | co-simulation execution framing | `specification/references.md` row exists at `3.0 (url)`; the licensed text was not read here |
| ISO/PAS 8800, ISO 21448 | the safety-of-intended-functionality reason a twin claim must be bounded | `NOT_OBTAINED`; both rows are edition `NOT_VERIFIED` |

## 4. The repository's own precedent for declaring an unmet property

`specification/architecture.md:208-212` is the pattern every attribute above copies. It does not
approximate bounded execution and it does not stay silent about it; it states **"Bounded execution: no
claim is made"** and **"Liveness: delegated, not provided"**, then names where the property actually
lives, and `tests/test_architecture_inventory.py:33` treats that heading as a checkable section
(`NONCLAIM_HEADING`), with the tokens `BOUNDED_REFUSAL`, `LIVENESS_REFUSAL`, `NO_LIVENESS_INFERENCE`
declared at `:53-56`. Every twin attribute in this register therefore carries an explicit
not-validated-for or `not_estimated` value, and the fidelity group makes non-coverage a required field
rather than an inference.

## 5. Draft attributes and what is deliberately absent

Full shape at `governance/attributes/digital-twin-attributes.schema.json` (proposed): `fidelity`,
`scenario_coverage`, `odd`, `provenance`, plus a `reuses` block pointing at `facets.simulation` rather
than restating it. Deliberately **not** drafted: a fidelity *score*, a physics or error-model field, a
sensor-physics parameter set, a model-exchange format, any "validated" / "verified" / "certified"
token, and any field that asserts a run actually happened — the reference package runs no provider
(`"no provider execution"` is printed by the collection's own portable check).

## 6. Intended checks — not implemented this wave

- `CHECK_NOT_IMPLEMENTED:` *Every `profiles: simulation` contract declares both `facets.simulation` and
  `facets.timing`, and `facets.timing.clock.kind == "simulation"` implies
  `facets.simulation.time_mode == "virtual"`* — the second half exists only as a TCK fixture today; the
  rule should live in `oaif/contract.py`. Joins **OAIF2-016**.
- `CHECK_NOT_IMPLEMENTED:` *No `fidelity` block exists without a non-empty `not_validated_for` list, and
  no `scenario_coverage` block exists without a `denominator`.* Joins **OAIF2-029**.
- `CHECK_NOT_IMPLEMENTED:` *`provenance` role tokens are drawn from the six-key `explanation` vocabulary
  used by all 205 trace items*, so twin provenance and trace evidence cannot drift into two vocabularies.
  Joins **OAIF2-029**.
- `CHECK_NOT_IMPLEMENTED:` *No attribute proposed in this directory is resolvable by
  `oaif.contract.read_local_schema`* (the relocation lock). Joins **OAIF2-052**.

## 7. Limitations

The four twin contracts describe design-and-verification *work*; they are not a twin runtime. The trace
`remaining` column says so for every item, in two shapes measured at the baseline: **169 of 205** list
"Domain vocabulary/units and value semantics review", "Independent binding and runtime behavior
evidence", "Feature-specific acceptance on referenced work package; not closed by this collection", and
the other **36** list "Pinned profile vocabulary and calibration review", "Independent interoperability
and qualification". All 40 twin-family items are in the first group
(collection-4.0.0/trace/engineering_twin.json). Nothing here makes a twin run verifiable; the registers
make the *claim* about a twin run explicit and falsifiable, which is the most a contract-only framework
can honestly do.
