# WP-27 EU AI Act attributes — register, decision, and proposed extension

Status: **PROPOSED / NOT NORMATIVE.** Authored 2026-12-22 by lane W2-E (actor `DELEGATED_AGENT`;
reviewer, approver `VACANT`) at baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c`. The companion
`governance/attributes/ai-act-attributes.schema.json` is a proposal awaiting relocation and is read by
nothing today. Nothing here is a compliance, conformity-assessment or legal-classification statement;
OAIF has no relationship with, and claims no alignment to, any EU institution.

## 1. The decision, stated first

The evidence bar for this package is *"one contract carrying AI-attribute declarations, **or** an
explicit scope exclusion with rationale."*

**Decision: explicit scope exclusion with rationale, plus a narrow locator proposal for the one thing an
interface can honestly carry.** Drafting a full Articles 9-15 attribute set would be the dishonest option,
for the reasons in §3. Choosing exclusion is not a refusal to do the work package; it is the work
package's answer, and §4 records exactly which residue *is* drafted.

## 2. What the corpus actually contains, measured

| Probe | Files | Occurrences | Note |
| --- | --- | --- | --- |
| `facets.ai` as a structural key in the 25 normative contracts | **0** | 0 | key-membership test against the used keyspace |
| `profiles` (which would bind the `ai` profile) | **0** | 0 | 19 profile values exist; none selected |
| `oversight` | 0 | 0 | no human-oversight hook anywhere in the corpus |
| `override` | 0 | 0 | — |
| `model_version`, `onnx` | 0 | 0 | no model identity in the normative corpus |
| `training` | 1 | 5 | one field, `training_case`, of the contract `collection/contracts/engineering_twin_04.json` (`TSTN40Data`), paired with `competency_ref` — a competency-evidence record, not training data |
| `human` | 5 | 10 | prose only; e.g. `emerging_02`'s `robotic_inspection_and_quality_workbench_em_n15` *"…calibration provenance and human review of findings"* |
| `fidelity` | 4 | 5 | prose only; e.g. `engineering_twin_01`'s `battery_cell_module_and_pack_simulation_st_n06` *"Hierarchical pack models, SOC/SOH state, thermal and electrical properties, parameter bounds and **fidelity levels**"* |
| `AI` as a trace `standards_families` token | 17 contracts | 48 items | `collection/trace/*.json` |
| `ai` profile requirements | — | — | `schemas/profiles.json` requires facets `ai` + `resource`; `oaif/contract.py` refuses an `ai` facet on a hard-realtime path without a safety facet (**OAIF2-016**) |

So: the **carrier for AI model metadata already exists and is already validated**, and the corpus carries
zero of it. The nearest worked instantiation is `examples/ai_perception.yaml` — labelled illustrative,
`id: org.example.*` — whose `facets.ai` block is:

```
model_format: ONNX
model_ref: "synthetic:model-not-supplied"
model_version: "1.0.0"
artifact_sha256: "0000…0000"      # 64 zeros
intended_use: "Offline demonstration only"
uncertainty: "Detection confidence is a score, not guaranteed correctness"
fallback: "Return unavailable"
```

The all-zeros digest and the `synthetic:model-not-supplied` reference are the honest state of AI artifact
identity in this repository today. Instantiating `facets.ai` on a normative contract in that state would
produce a declaration that is structurally valid and factually empty — precisely the "documentation
disguised as data" failure the repository already names for `access`.

## 3. Why exclusion is the honest answer for Articles 9-15

Reasoning, each limb anchored:

1. **OAIF cannot hold the subject matter.** The obligations commonly numbered 9-15 attach to an *AI
   system* and its lifecycle: a risk-management system, training/validation/testing data governance,
   technical documentation, automatic logging, instructions for use, human-oversight measures, and
   accuracy/robustness/cybersecurity. OAIF is a read-only interface-contract grammar: 25 contracts, 410
   members, `access` constant `read`, zero operation/action/stream members, and 0 of 120 binding-catalog
   entries `DEVICE_EXERCISED`. There is no place in it to store a dataset, a model, a log stream or an
   oversight mechanism — only a pointer.
2. **The framework is the wrong instrument for the duty.** The obligation holder under the Act is the
   **provider** (and, for some duties, the **deployer**) of the AI system. An interface specification owner
   is neither, by virtue of publishing a contract. Mapping an Act article onto a contract field would
   imply that declaring the field discharges something; `governance/attributes/out-of-scope.md` §4 refuses
   exactly that reading.
3. **Nothing in-tree is AI-classifiable.** Classification under the Act turns on the *system's* purpose and
   its Annex I / Annex III position. The corpus is a set of observation interfaces; the collection's own
   trace records every item at `CANDIDATE_ONLY_NO_NORMATIVE_EQUIVALENCE`. OAIF cannot self-classify, and a
   contract-level `risk_class` field would be a legal assertion made by a schema.
4. **The premises the directive supplied do not survive checking, and the ones that matter are
   unverifiable from here.** See §5. Authoring attributes whose legal trigger date is contested would
   bake a contested reading into normative surface.
5. **A prior in-tree draft already stopped at the same line.** research/safety-attribute-vocabulary-draft-2026-12-21.md
   proposes *locators only* and states that the facet key set is closed, that no safety or AI classification
   may be assigned by interface, and that adding a normative attribute is an owner act
   (`governance/release-gates.json`: `normative_admission: APPROVED` by the owner decision of
   2026-12-24 at `governance/adr/normative-admission-2026-12-24.md`, an act on the specification set that makes no attribute in this file normative).

What is **not** excluded: the interface's legitimate role is to be *traceable to* the AI-system evidence.
A consumer who must show that a perception interface was the boundary an oversight hook acted through
needs the contract to say so. That is a locator function, and it is drafted.

## 4. Drafted residue — what one contract could carry, and the model metadata it should reuse

`governance/attributes/ai-act-attributes.schema.json` (proposed) adds **five locator groups only**:

| Group | Fields | Reuse / new | Honest note |
| --- | --- | --- | --- |
| model metadata | — | **REUSE `facets.ai`** (`schemas/interface.schema.json:1177`): `model_format`, `model_ref`, `model_version`, `artifact_sha256`, `intended_use`, `uncertainty`, `fallback` | Do not duplicate. The blocker is populating it with a real artifact, not designing it |
| training-data provenance | `dataset_ref`, `dataset_revision`, `rights_basis` ∈ `licensed` \| `synthetic` \| `public` \| `NOT_RECORDED`, `dataclass_note`, `held_by` ∈ `provider` \| `deployer` \| `not_recorded` | **NEW, locator-only** | OAIF holds no dataset and must not appear to. `rights_basis` exists because `governance/release-gates.json` keeps `rights_clearance: NOT_RECORDED` |
| human-oversight hook | `hook` ∈ `not_applicable` \| `required_elsewhere` \| `declared_in_contract`, `hook_ref`, `capability_to_stop`, `escalation_role` | **NEW** | `hook: declared_in_contract` is deliberately unreachable today: `hook` requires a member of `kind: action` to point at, and the corpus contains **0** action members. The schema states this in its own description so nobody later mistakes the field for coverage |
| accuracy / robustness evidence | `metric_family`, `reported_value`, `test_condition`, `evidence_ref` | **NEW, locator-only** | Four strings naming somebody else's measurement; no verdict token exists in this proposal |
| record-keeping / logging | `log_ref`, `retention_disposition`, `clock_source` | **NEW, locator-only** | `specification/architecture.md:212` records *"Liveness: delegated, not provided"*; a contract cannot promise a log it does not produce |

**Minimum honest instantiation, if the owner chooses to instantiate at all:** one contract carrying
`profiles: ["ai"]`, `facets.ai` with a *real* `model_ref`, `model_version` and `artifact_sha256`,
`facets.resource`, and an `ai_act_evidence` block whose every cell is either a locator or
`NOT_RECORDED`. That would satisfy the "one contract" bar without asserting compliance. It cannot be done
in wave 2 for two independent reasons: the corpus's 25 contracts are digest-pinned by the freeze manifest,
and this lane holds no write authority over `governance/completion-register.json`. **Correction 2026-12-23:**
the second reason was written as capacity — "267 bytes of headroom" — against the cap that owner decision F-8 (`e3b7d5e`, 2026-12-22) decoupled the bound from `MAX_BYTES`, replacing the derived `MAX_BYTES * 3 // 4` = 786,432 replaced;
measured 2026-12-23 at `446e1dd`: the register is 789,049 B, **210,951 B inside** `oaif/register.py:1637 PUBLICATION_LIMIT = 1_000_000`. Capacity therefore no longer refuses anything here, and the paragraph's conclusion rests on
the digest-pinned corpus and the write-set map alone. It is unchanged; its reason is.

## 5. External sources, and the contradiction that must be resolved before publication

| Item | Status | Detail |
| --- | --- | --- |
| EU AI Act, Articles 6 and 9-15, Annex I, Annex III (Regulation (EU) 2024/1689) | `NOT_OBTAINED — acquisition owner: regional-compliance liaison` | EUR-Lex HTML returned HTTP 202 with a zero-byte body from this host on 2026-12-22. **No article number in this file should be read as verified text**; "Articles 9-15" is repeated from the directive as `SECONDARY_ONLY` |
| Applicability date for the automotive leg | `NOT_OBTAINED`, and the directive's figure is **contradicted by secondary sources** | The directive states compliance was "extended to August 2027". Secondary web sources reachable on 2026-12-22 (commercial compliance blogs and calendar pages, not the Official Journal) state instead: original high-risk application 2 August 2026; the November 2025 Omnibus package moves **Annex III** high-risk to 2 December 2027 and the **Annex I** product-safety-component leg — which is the leg a vehicle safety component falls under — to 2 August 2028. If those readings hold, the directive's date is wrong and, more importantly, the *leg* is wrong for automotive. Recorded, not adopted |
| The November 2025 AI Omnibus proposal | `SECONDARY_ONLY` / `NOT_OBTAINED` for the text | Known from the directive and from non-primary pages; no primary Council/Commission document was read. **Not treated as law** |
| AUTOSAR's AI-defined-vehicle positioning of CAPI | `NOT_OBTAINED — acquisition owner: standards-body liaison` | `specification/references.md` holds only an `AUTOSAR` portal row at edition `NOT_VERIFIED`; no CAPI artifact, release or requirement name is stated anywhere in this file |
| ISO/PAS 8800 (road vehicles, safety and AI) | `NOT_OBTAINED` | Row exists at edition `NOT_VERIFIED`; named by `specification/assurance.md` as something to *consider* for AI-based safety-related functionality |
| NIST AI RMF | `NOT_OBTAINED` | Row exists at edition `NOT_VERIFIED`; `specification/assurance.md`: *"NIST AI RMF is a useful governance framework, not substitute certification"* |
| EU AI Act implementing acts | `NOT_OBTAINED` | Not enumerated here, because none could be verified to exist as cited |

## 6. Intended checks — not implemented this wave

- `CHECK_NOT_IMPLEMENTED:` *No governance-attribute proposal in* governance/attributes/ *uses a
  compliance or classification token for the AI Act* — forbidden-token set over the directory
  (`conformant`, `compliant`, `classified as high-risk`, `discharges`, `certified`). Joins **OAIF2-029**.
- `CHECK_NOT_IMPLEMENTED:` *Every* `training_data_provenance` *instance carries a* `rights_basis` *and a*
  `held_by`* role, so an interface can never point at data nobody is recorded as owning.* Joins
  **OAIF2-029**.
- `CHECK_NOT_IMPLEMENTED:` *`human_oversight.hook == "declared_in_contract"` is legal only where the
  contract has a member of* `kind: action` *to bind.* Today that is provably 0 members corpus-wide, so the
  assertion has teeth immediately. Joins **OAIF2-016**.
- `CHECK_NOT_IMPLEMENTED:` *`facets.ai` may not be instantiated with a placeholder* `artifact_sha256`
  *(all zeros) or a* `model_ref` *prefixed* `synthetic:` *on a contract in the normative collection.*
  Joins **OAIF2-016**, which already owns the AI-facet refusals.
- `CHECK_NOT_IMPLEMENTED:` *the directive's AI Act date and leg are re-checked against the Official
  Journal before any of these attributes is admitted* — an owner gate, not a code gate; listed so the
  integration wave does not lose it.

## 7. What this package does not claim

It does not classify any OAIF contract, any AI system, or any vehicle function as high-risk. It does not
state that OAIF helps discharge an AI Act obligation. It does not assert an application date as fact. The
register's value is that it names precisely which evidence an interface could point at, which it can never
hold, and what must be acquired before any of it becomes normative.
