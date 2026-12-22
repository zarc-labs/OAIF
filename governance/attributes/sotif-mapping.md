# WP-31 SOTIF mapping — ISO 21448 constructs against OAIF carriers

Status: **REGISTER / NOT NORMATIVE, AND NOT A SAFETY ANALYSIS.** Authored 2026-12-22 by lane W2-E
(actor `DELEGATED_AGENT`; reviewer, approver `VACANT`) at baseline
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`.

Read `governance/attributes/safety-attributes.md` §1 first. This mapping makes SOTIF-relevant contract
semantics explicit. **It does not, and must not be read as, OAIF performing SOTIF analysis, safety
assessment, validation or acceptance.** `specification/assurance.md:3`: *"No interface declaration or
passing authoring check establishes functional safety, regulatory compliance, security certification or
product acceptance."*

## 1. Basis of the construct names

`ISO 21448:2022` — *Road vehicles — Safety of the intended functionality* — is held in
`specification/references.md` with edition `NOT_VERIFIED` and the note *"part and edition not verified"*.
The standard's text was not read in this environment:
`NOT_OBTAINED — ISO 21448 clause text; acquisition owner: functional-safety liaison`.

Consequently the construct names used below — *triggering condition*, *functional insufficiency*,
*performance limitation* — are taken from the owner's directive and are marked `SECONDARY_ONLY`. **No
clause number of ISO 21448 appears in this file**, consistent with the repository's own rule that a clause
cannot be cited from here (`tests/test_architecture_inventory.py:45-46` declare `CLAUSE_CLAIM` and
`NOT_VERIFIED`; `:526` forbids any clause citation in `specification/references.md`). If a later revision
reads the standard, the construct definitions must be restated from it, not from this register.

## 2. The two hazard classes, and why the distinction is the useful part

| | Failure-driven hazard (ISO 26262 territory) | SOTIF hazard (ISO 21448 territory) |
| --- | --- | --- |
| What goes wrong | A correct implementation fails: a component, channel or software element does not do what it was specified to do | An implementation does exactly what it was specified to do, and that is not enough: the function was not specified for the situation, or its performance is inadequate for it |
| Typical cause | Fault, degradation, loss of communication, random hardware failure | Perception limits, sensor physics, weather, unusual road users, model out-of-distribution input, ambiguous scene interpretation |
| What an interface can honestly contribute | that a value is present, and that it is not fabricated when absent | that a value is *inadequate*, and under which conditions |
| Nearest OAIF carrier | `facets.delivery.reliability` / `ordering` / `overflow`, `facets.adaptation.interruption`, `facets.state.recovery`, the unused `$defs/outcome` enum | **nothing structural** — the closest available vocabulary is `availability`, `facets.ai.uncertainty`, `facets.simulation` and prose |
| Evidence state | 0 of 25 contracts instantiate any of it | 0 of 25 contracts instantiate any of it |

The distinction matters for OAIF because the framework is currently built almost entirely for the left
column: it models *presence, shape and delivery of an observation*, not *adequacy of the function that
produced it*. The right column is where a contract-only framework genuinely runs out of vocabulary, and
this register says so rather than inventing a field to hide it.

## 3. Construct-by-construct mapping

| SOTIF construct | What a contract would need to declare | Nearest carrier | Measured state | Verdict |
| --- | --- | --- | --- | --- |
| **Triggering condition** | the conditions under which the intended function's behaviour stops being adequate | none. `facets.safety.context` (prose, ≤4096 chars) is the only field that can hold a sentence about context | 0 contracts carry `facets.safety`; `availability` is `optional` on **410 of 410** members and `required` on **0**, so no member says it is load-bearing | **NO_CARRIER** |
| **Functional insufficiency** (function not specified for a condition) | an explicit statement that a case is not covered, distinct from "no data right now" | partial: `$defs/outcome` has `unsupported`, `unavailable`, `stale`, `invalid`, `conflict` (12 values, `schemas/interface.schema.json:402`), reachable from a member via `outcomes` (1..12) | **0 of 25 contracts use `outcomes` or `outcome` as a structural key.** Substring hits for "outcome" (6 files) are `description` prose | **CARRIER_EXISTS_UNUSED** — instantiate rather than design |
| **Performance limitation** (specified, but not good enough) | a bounded statement of degraded regimes and their limits | partial: type-level `range` (66/869 types) and `unit` (62/869) express value bounds, not capability bounds; `facets.ai.uncertainty` is free prose | `unit` coverage 7.1 %, `range` 7.6 %; no member-level cardinality field exists at all; `max_items` on 13/869 (1.5 %) | **NO_ADEQUATE_CARRIER** |
| **Known-unsafe / assumed-valid regions** | a declaration that the author knows the boundary and states it | `facets.safety.assumptions[1..128]` — literally a list of declared assumptions, and the schema's own description says *"They are statements an author makes, not verified premises"* | 0 contracts | **CARRIER_EXISTS_UNUSED** |
| **Unknown-unsafe regions** | something an author does not know | **structurally impossible, and correctly so.** The repository's only honest approximation is a loud absence: trace `unavailable` reads *"Explicit reason: never fabricate or infer zero"* | template, see §4 | **OUT_OF_SCOPE_BY_DESIGN** |
| **ODD / operational boundary** | a pointer to the domain the function is intended for | prose only: `vehicle_semantics_02`'s `automated_driving_operational_design_domain_contracts_oa_n16` — *"Machine-readable ODD attributes, environmental/geographic boundaries, confidence and status; align applicable OpenODD and scenario taxonomy without claiming safety"*; `engineering_twin_02` carries the second `OpenODD` mention | `ODD` appears in **3 contract files, 14 occurrences, 0 structural fields**. `specification/assurance.md` records item definition and ODD as `NOT_APPLICABLE` at repository scope | **LOCATOR_ONLY** (see `governance/attributes/digital-twin-attributes.schema.json` `odd`) |
| **Validation of residual risk** | evidence that the intended function was exercised enough | `facets.simulation` (`time_mode`, `seed`, `replay`, `scenario_ref`) is the only determinism hook | 0 contracts; TCK defers to `PHYSICAL_HARDWARE_QUALIFIED` | **NO_CARRIER_FOR_VALIDATION** |
| **Interaction with failure-driven safety** | that a limitation, not a fault, is being reported | `effect` (`read_only`\|`logical_write`\|`physical`) at `schemas/interface.schema.json:418`; `oaif/contract.py:1096` refuses a physical effect without `safety`+`timing` | **0 of 410 members declare `effect`**; `oaif/contract.py:774-776` defaults it to `read_only` | **CARRIER_EXISTS_UNUSED** |

## 4. The trace evidence, and the correction it forces

The collection's 13 trace files carry 205 items, each with an `explanation` node distinguishing
`producer_role`, `consumer_role`, `available`, `unavailable`, `event` and `behavior_boundary`. That looks
like per-interface SOTIF-adjacent semantics. Measured, it is a template:

```
python -c "import json,glob,collections
for k in ('available','unavailable','event','behavior_boundary'):
  c={str(json.load(open(f,encoding='utf-8'))['items'][i]['explanation'].get(k)) for f in sorted(glob.glob('collection-4.0.0/trace/*.json')) for i in range(len(json.load(open(f,encoding='utf-8'))['items']))}
  print(k, len(c))"
```

Each of the four fields has **exactly 1 distinct value across all 205 items**. The canonical texts are:
`available` — *"All domain fields required; source quality explicit; acceptance of representation does not
validate physical correctness."*; `unavailable` — *"Explicit reason: never fabricate or infer zero."*;
`event` — *"Optional notification of same observation; ordering, duplication and freshness depend on
binding profile."*; `behavior_boundary` — *"Read-only declaration. No command, actuator authority,
provisioning, configuration change or approval."*

Two conclusions follow, and both belong in the record. First, the sentence *"All domain fields required"*
is contradicted by the contracts it describes: `availability` is `optional` on all 410 members and
`required` on none. Second, a boundary statement that is identical for every interface is a
**collection-level policy, not an interface-level analysis** — so it cannot carry triggering conditions or
performance limitations, which are per-function by nature. Reporting this as a mapping would be exactly
the invention the wave-2 external-source rule forbids.

## 5. Recommendations

1. **Do not design SOTIF attributes.** Four of the seven constructs above already have a dialect-3 carrier
   that nobody uses (`outcomes`, `facets.safety.assumptions`, `effect`, `facets.simulation`). The
   productive move is instantiation plus a dialect-4 projection, and that is normative work under
   §9/§11 of the owner's program, not a drafting task for this lane.
2. **Make `availability` mean something before claiming anything about insufficiency.** A model in which
   every member is optional cannot distinguish "this signal may be absent" from "this function may not
   work here". If the intent is uniform optionality, `grammar/` should say so as a rule — the same F-7
   argument the preservation matrix makes about `access` — rather than store it 410 times.
3. **Instantiate `$defs/outcome` for the functional-insufficiency case first.** `unsupported` and
   `unavailable` are the two values that would let a contract say "not covered" versus "not present
   now", which is the SOTIF/failure distinction in one field. It costs nothing to design and everything to
   invent anew; the vocabulary is published at `schemas/interface.schema.json:402`.
4. **Keep ODD as a locator.** `specification/assurance.md` already declines item definition and ODD as
   repository artifacts; ASAM OpenODD's schema is `NOT_OBTAINED`, so no field of it is reproduced anywhere.
5. **Fix the trace template before anyone cites it as evidence.** Wave-3 assertion below.

## 6. Intended checks — not implemented this wave

- `CHECK_NOT_IMPLEMENTED:` *The four* `explanation` *values are not constant across trace items once any
  interface claims a triggering condition or a performance limitation* — i.e. the template must become
  per-item or be relabelled collection policy. Joins **OAIF2-029**.
- `CHECK_NOT_IMPLEMENTED:` *`availability` is* `required` *for at least one member of every contract whose*
  *profile is* `safety`*, or the uniform-optional rule is stated in* `grammar/`*.* Joins **OAIF2-016**.
- `CHECK_NOT_IMPLEMENTED:` *No member declares* `outcomes` *with* `unsupported` *and* `unavailable`
  *simultaneously unless* `effect` *is declared*, so the covered/not-covered distinction cannot be made
  without the fault/limitation distinction. Joins **OAIF2-016**.
- `CHECK_NOT_IMPLEMENTED:` *`governance/attributes/sotif-mapping.md` contains no* `clause <digit>`
  *occurrence unless within 200 characters of* `NOT_VERIFIED`*.* Joins **OAIF2-052** style prose gates.

## 7. What this mapping does not claim

It does not establish that any OAIF interface is safe, SOTIF-compatible, or usable in a safety argument.
It records which SOTIF constructs have a carrier, which have none, and which cannot be represented at all
by an interface grammar — and it records, with a reproducible command, that the corpus's current
boundary language is a template rather than an analysis.
