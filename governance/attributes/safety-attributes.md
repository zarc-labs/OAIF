# WP-31 Safety attributes — register, non-claim statement, and exclusions

Status: **PROPOSED / NOT NORMATIVE.** Authored 2026-12-22 by lane W2-E (actor `DELEGATED_AGENT`;
reviewer, approver `VACANT`) at baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c`.

## 1. The published non-safety-claim statement — a required deliverable of this package

**OAIF performs no safety assessment.** No contract, facet, profile, schema, checker result, TCK case or
governance record in this repository constitutes, substitutes for, or evidences: a hazard analysis, a
risk assessment, a functional safety concept, a technical safety concept, a safety case, an ASIL or
equivalent classification, a dependent failure analysis, a safety validation report, a functional safety
assessment or audit, a confirmation measure, a safety manual, or any approval. A reader may infer none of
these from the presence, absence or content of any safety attribute. Safety analysis of anything reached
through an OAIF contract belongs to the implementing organisation and its assessor.

This statement is not a caveat attached to a claim; it is the claim this package makes. It restates, in
the register where an attribute reader will look, three positions the repository already publishes:

| Precedent | Location | Quoted position |
| --- | --- | --- |
| Framework-level | `specification/assurance.md:3` | *"OAIF is not an assurance certificate… No interface declaration or passing authoring check establishes functional safety, regulatory compliance, security certification or product acceptance."* |
| Work-product register | `specification/assurance.md` §"Safety work products this repository does not provide" | every standard work product at `NOT_APPLICABLE` or `NOT_RUN`, with `NOT_APPLICABLE` explicitly *not* an exemption granted to a consumer |
| Facet-level, inside the published schema | `schemas/interface.schema.json:1017` | the `facets.safety` description states *"Nothing in this facet is computed, verified, compared or adjudicated anywhere in this repository… No field named 'safety' asserts a safety analysis, a hazard assessment, an assurance level, a qualification or an approval, and a reader must not infer any of them"* |

The facet-level non-claim is the model to copy: it is a normative artifact that refuses to let its own
fields be read as assurance.

## 2. What already carries safety-relevant semantics, measured

| Carrier | Grammar | Enforced? | Demonstrated? | Used by the 25 normative contracts |
| --- | --- | --- | --- | --- |
| `facets.safety` | `context`, `assumptions[1..128]`, `failure_response`, `evidence_ref` — all four required, all prose/locator (`schemas/interface.schema.json:1017`) | Yes, three ways: `oaif/contract.py:863` pins `failure_response` concrete on a physical effect, `:1096` refuses a physical effect without `safety`+`timing` facets, `:958` refuses an `ai` facet on a real-time or physically effectful contract without a safety facet | Yes — `examples/safety_observation.yaml` (`profiles: [embedded, realtime, safety, secure]`, facets `resource`+`safety`+`timing`+`trust`) | **0** |
| `profiles: safety` | requires facets `safety`, `timing`, `trust`; `critical_path: true` (`schemas/profiles.json`) | Yes — `oaif/contract.py:779-786` refuses a selected profile whose facets are missing | same example | **0** |
| `facets.timing.class` | `hard` \| `firm` \| `soft` \| `best_effort` | Yes — `:819` refuses `best_effort` on required real-time or physical/safety effect; `:865` requires firm or hard for a physical effect | `tck/fixtures/TCK-TIME_DOMAINS/pass/contract.json` (`class: firm`), `examples/robot_observation.yaml` | **0** |
| `facets.resource` | `max_payload_bytes`, `max_memory_bytes`, `max_concurrency`, `allocation` | Yes — `:807` refuses dynamic allocation under `embedded` | same fixtures | **0** |
| `facets.adaptation` | `mode`, `allowed_changes`, plus `state_transfer`, `interruption`, `isolation`, `revalidation` | Yes — `:929` requires the four axes on a safety/real-time/physical contract; `:936` requires declared isolation | `examples/adaptive_provider.yaml` | **0** |
| `facets.agent.approval` | `read_only` \| `explicit_for_effects` \| `always` | Yes — `:977` forbids unrestricted agent authority on safety, real-time or physically effectful contracts | `examples/agent_catalog.yaml` | **0** |
| `effect` on a member | `read_only` \| `logical_write` \| `physical` | Yes — `:1092` refuses a writable property declaring `read_only` | `oaif/contract.py:774-776` defaults it to `read_only` when absent | **0** members declare it |
| `unit` / `range` / `max_items` on a type | the quantitative bound surface | partially (exact-token and span rules) | — | **62 / 66 / 13** of 869 types: **7.1 %, 7.6 %, 1.5 %** |

Measured vocabulary absence across the 25 contracts: `asil` 0, `safety_critical` 0, `fail_safe` 0 as a
structural token (it exists only as `facets.timing.on_miss` enum value), and — decisively —
**`ASIL` occurs 0 times across `oaif/*.py`, `schemas/*.json` and `specification/*.md`**
(`grep -rn ASIL oaif/*.py schemas/*.json specification/*.md | wc -l` → 0).

The correct reading: OAIF's grammar is *not* naive about safety. It has a closed facet vocabulary, four
profiles that bind it, and eleven enforcement sites in `oaif/contract.py`. What it has never had is a
contract that uses any of it.

## 3. ISO 26262 ASIL attributes — **explicit exclusion, not a draft**

**Decision: no ASIL attribute, no ASIL-decomposition field, no "safety integrity level" slot in any OAIF
artifact, this wave or in a later proposal from this lane.** Rationale, anchored:

1. **Assigning a class through an interface is category error.** `specification/core.md:77` already
   states the principle for the adjacent concept: *"Allowed access does not imply authorization."* An
   ASIL is an output of hazard analysis and risk assessment at item level; a communication interface may
   inherit requirements from it, but cannot carry it. `research/safety-attribute-vocabulary-draft-2026-12-21.md`
   records the same rule as the repo's own design constraint: *"Never assign a safety classification
   (ASIL or otherwise) by interface alone — classification contexts are pointers into an item/HARA
   analysis, not the analysis."*
2. **No text to build against.** `specification/references.md` holds the ISO 26262 row at series level
   with edition `NOT_VERIFIED`, explicitly because *"no part, edition or clause is asserted, because the
   licensed text is not in this repository"*, and `tests/test_architecture_inventory.py:526` exists to
   forbid clause citations there. `NOT_OBTAINED — acquisition owner: functional-safety liaison`.
3. **Nothing to populate it.** 0 of 410 members declare an `effect`; there are no operation, action or
   stream members; `hardware_qualified` is 0 and `independently_verified` is 0 in the completion register.
   An ASIL field on these contracts would be a column of invented letters.
4. **What IS admitted instead:** a *pointer* — `facets.safety.context` for the declared operating context,
   `facets.safety.assumptions` for the assumptions the interface rests on, `facets.safety.evidence_ref`
   for a locator into whatever analysis decided the classification, and the proposed
   `safety_classification_context_ref` style already sketched in the research draft. Locators transfer no
   authority and assert no level.

## 4. A safety-timing attribute would be unfalsifiable today — stated plainly

`timing.class` (`hard`/`firm`/`soft`/`best_effort`) exists in the unused facets grammar and looks like the
natural home for a safety-timing attribute. It is not usable as one yet, and the reason is measured:

| Case | What it checks | Its own `does_not_demonstrate` / external level |
| --- | --- | --- |
| `tck/cases/TCK-TIME_DOMAINS.json` | declared clock kind must agree with declared simulation time mode | *"No clock ticked. The case refuses a contradictory declaration; it does not show a runtime keeping two domains apart, measuring a deadline or bounding jitter."* — `external.level: PHYSICAL_HARDWARE_QUALIFIED` |
| `tck/cases/TCK-RESOURCE_CONSTRAINTS.json` | declared resource bounds | defers to `PHYSICAL_HARDWARE_QUALIFIED` |
| `tck/cases/TCK-PERFORMANCE_MEASUREMENT.json` | measured performance | defers to `PHYSICAL_HARDWARE_QUALIFIED` |

All three — the only cases that could evidence timing, resource or performance claims — defer to
`PHYSICAL_HARDWARE_QUALIFIED`, and `governance/completion-register.json` counts `hardware_qualified: 0`.
Of the 20 TCK cases, **11 defer to an external evidence level** (5 `INDEPENDENT_IMPLEMENTATION_VERIFIED`,
3 `PHYSICAL_HARDWARE_QUALIFIED`, 3 `NATIVE_TARGET_INTEROPERABILITY_VERIFIED`); reproduce with the command
in `governance/attributes/out-of-scope.md` §1.

Consequence, stated as the register's own finding: **any deadline, jitter, freshness or latency attribute
added to a contract today certifies nothing portable.** `deadline_ns`, `freshness_ns`, `jitter_ns` and
`period_ns` are already declared in `facets.timing` and are already cross-checked (`:817` refuses jitter
exceeding period), but no run measures them. The grammar can therefore express a safety-timing claim that
no evidence in this repository can falsify — and a claim that cannot be falsified is not an assurance
artifact, it is decoration. Recommendation: instantiate `facets.timing` only on contracts whose profile is
`realtime` or `safety`, and bind every instantiated deadline to a named measurement campaign outside this
repository, or leave the facet absent. The repository's precedent for exactly this refusal is
`specification/architecture.md:210` — *"Bounded execution: no claim is made."*

## 5. SOAFEE deterministic scheduling and latency guarantees in safety-critical signal chains

The directive names SOAFEE's deterministic-scheduling and latency-guarantee requirement. Measured position:

- **One catalog row, and it is not tested.** `bindings/catalog.json` holds exactly one SOAFEE entry:
  `id: SOAFEE`, name *"SOAFEE automotive deployment interfaces"*, layer `component`,
  `qualification_state: NOT_ASSESSED_BY_REFERENCE_TOOL`, evidence basis `NO_SLICE_RECORDED`.
  `research/soafee-deployment-interface-scoping-2026-12-21.md` records that an earlier two-row claim is
  **retracted**, and that the document *"admits no row, selects no profile for any contract, and claims no
  qualification"*.
- **Where the requirement would land.** Determinism and latency in a signal chain are exactly
  `facets.timing` (`class`, `clock`, `deadline_ns`, `period_ns`, `jitter_ns`, `on_miss`) plus
  `facets.resource` (`max_concurrency`, `allocation`) plus `facets.compute` (`devices`,
  `synchronization`, `max_inflight`) — all declared, all instantiated in `examples/robot_observation.yaml`
  and `examples/ai_perception.yaml`, all used by 0 normative contracts, and all unprojectable to dialect 4.
- **Why OAIF cannot satisfy the requirement however it is spelled.** A scheduler guarantee is a property
  of a deployment and its platform. `governance/contract-only-scope.md:28` puts the native campaign
  *"[o]utside the contract-only lane"*, `:41` states the strict whole-repository boundary is *"not yet
  satisfied"*, and `specification/architecture.md:212` delegates liveness outright. `SOAFEE` is also
  absent from all 31 trace `standards_families` tokens, so no in-tree item even claims the mapping.
  Recommendation: **no new attribute**; record the requirement as an unmet external dependency on the
  `timing`/`resource`/`compute` facets, with `NOT_OBTAINED — acquisition owner: platform-liaison role`
  for the SOAFEE source text.

## 6. Intended checks — not implemented this wave

- `CHECK_NOT_IMPLEMENTED:` *No file under* `governance/attributes/**` *contains the token* `ASIL` *as an
  attribute name, enum value or field*, and *no schema in that directory declares a safety-class field.*
  Joins **OAIF2-016**.
- `CHECK_NOT_IMPLEMENTED:` *Every contract selecting* `profiles: safety` *instantiates*
  `facets.safety`, `facets.timing` *and* `facets.trust` *with non-placeholder values* — the first half is
  already enforced at `oaif/contract.py:779-786`; the placeholder half is what is missing. Joins
  **OAIF2-016**.
- `CHECK_NOT_IMPLEMENTED:` *Any contract that declares* `facets.timing.class == "hard"` *also carries a
  reference to a measurement campaign whose evidence level is not* `PHYSICAL_HARDWARE_QUALIFIED` *deferred.*
  This makes §4's unfalsifiability gate into a machine check. Joins **OAIF2-016**.
- `CHECK_NOT_IMPLEMENTED:` *The non-safety-claim statement in §1 appears verbatim in every admitted safety
  attribute artifact, so a future relocation cannot drop it while keeping the fields.* Joins **OAIF2-052**
  alongside the existing prose gates.

## 7. Companion

The SOTIF construct mapping, and the failure-driven-hazard versus SOTIF-hazard distinction, are in
`governance/attributes/sotif-mapping.md`. Both files are registers about semantics the framework must make
explicit *without* asserting that the framework assesses anything.
