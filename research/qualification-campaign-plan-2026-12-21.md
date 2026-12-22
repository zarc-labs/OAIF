# OAIF qualification campaign plan — DRAFT

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT plan**, authored 2026-12-21 in branch `gap/issue-365-367-qualification-readiness`
at `9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main tip, successor of the
`6724cbac` measurement revision cited in OAIF issue #365). Filed against OAIF issue #365
("Story: qualification campaign plan — independent review, independent implementations,
external binding qualification").

This document is a **plan only**. It is not an approval, not a certification, not a
qualification claim, and it moves no gate. Every gate satisfaction act described here is an
owner or external act; `governance/release-gates.json` is untouched by this tranche and no
`release-gates.json` state may be changed on the strength of this plan. Admission of any
gate is owner-gated (estate decision D-06: hand-back).

## 1. What this plan is not

- Not an approval, certification, conformance claim or acceptance of anything.
- Not a gate state change: `normative_admission` stays `NOT_APPROVED`, all seven `NOT_RUN`
  gates stay `NOT_RUN`, `rights_clearance` stays `NOT_RECORDED`.
- Not an engagement: commissioning independent reviewers/implementers, signing decision
  records and granting gates are owner-only acts.
- No reviewer, approver, signer or review_date identity is recorded here; naming a future
  external actor class is a structural requirement, not an appointment.

## 2. Measured state at the pinned revision

All counts below were measured at `9540a15524f90bdb5ca38d59b2279185bed06eec`. Re-measure
with:

```
python -c "import json;d=json.load(open('governance/release-gates.json'));print(d['gates'])"
python -c "import json,collections;d=json.load(open('bindings/catalog.json'));print(collections.Counter(e['qualification_state'] for e in d['entries']))"
python -c "import json;d=json.load(open('governance/baseline-4.0.0.json'));print(d['counts'],d['gate_state_provenance'] if 'gate_state_provenance' in d else '')"
```

- 15 release gates (`governance/release-gates.json`): 7 `NOT_RUN`
  (`independent_review`, `independent_implementations`, `external_binding_qualification`,
  `hardware_and_runtime_qualification`, `production_qualification`,
  `security_and_trust_qualification`, `supply_chain_integrity`), plus adjacent negative
  states `normative_admission: NOT_APPROVED`, `rights_clearance: NOT_RECORDED`,
  `release_authorization: NOT_GRANTED`, `consumer_cutover: NOT_AUTHORIZED`,
  `global_binding_completion: BLOCKED`; 3 positive and 1 owner-directed-candidate state.
- All gate states are self-attested (`gate_state_provenance.self_attested: true`):
  "a signed or externally pinned gate record does not exist yet".
- Catalog: 120 entries, `qualification_state: NOT_ASSESSED_BY_REFERENCE_TOOL` on all 120;
  73 `EXECUTABLE_SLICE` (15 wire, 50 native, 8 model), 47 `PLANNED_NOT_TESTED`;
  `fully_qualified: 0` in `governance/baseline-4.0.0.json`.
- Completion register (476 rows): evidence ladder
  `STRUCTURALLY_VALIDATED 0, SEMANTICALLY_VALIDATED 73, REFERENCE_IMPLEMENTATION_EXECUTED
  105, INDEPENDENT_IMPLEMENTATION_VERIFIED 0, NATIVE_TARGET_INTEROPERABILITY_VERIFIED 0,
  PHYSICAL_HARDWARE_QUALIFIED 0, INDEPENDENTLY_APPROVED 0, UNDECLARED 298`
  (`governance/completion-dashboard.md`); `qualification_status: NOT_RUN` on 475 rows and
  `BLOCKED_EXTERNAL` on 1.
- Structural ceiling, never weakened: `tests/test_release_gates.py` refuses any decision
  record whose `actor` contains "agent" ("an agent-authored record is not an independent
  human approval"). No agent-authored record can satisfy a gate. This refusal is the
  control working; this plan delivers inputs to it, never records for it.
- `governance/external-qualification-plan.md` exists and was re-measured, not assumed: at
  the pinned revision its blocker counts (EXTERNAL_SPECIFICATION 34, LICENSING 13,
  PHYSICAL_HARDWARE 7, INDEPENDENT_ASSESSMENT 14, OEM_OR_SUPPLIER_ACCESS 3) agree with the
  `external_blockers` census of `governance/completion-register.json`. It is a
  register-derived blocker index, not a campaign plan; this document is the campaign plan
  and does not restate its tables.

## 3. Each NOT_RUN gate: external actor class, evidence rung, campaign category

Evidence ladder (`oaif/register.py` `EVIDENCE_LEVELS`, ordered; rungs 4+ are
`EXTERNAL_RUNGS` — "this repository may not claim for itself"). Campaign categories are
the nine `oaif/qualification.py` `CAMPAIGNS` (`edition_and_rights`,
`native_implementations`, `data_semantics`, `interaction_behavior`,
`negative_and_evolution`, `timing_and_resources`, `trust_and_safety`,
`deployment_and_devices`, `independent_review`); campaign states are
`PASS/FAIL/NOT_RUN/PLANNED` and only `PASS/FAIL` are executed-and-observed.

| Gate (current state) | Named external actor class | Evidence rung targeted | Campaign categories | Hand-back boundary (owner-only act) |
| --- | --- | --- | --- | --- |
| `independent_review` (NOT_RUN) | An independent reviewer: a person or body with no shared authorship, funding or decision control with this repository (test-refusal class per `tests/test_release_gates.py`) | `INDEPENDENTLY_APPROVED` (rung 7) | `independent_review` | Owner commissions the reviewer and signs the decision record; the record's `actor` must not contain "agent" |
| `independent_implementations` (NOT_RUN) | Independent implementers: separately authored implementations in languages other than the reference tool's (second canonicaliser, second payload, second semantic implementation) | `INDEPENDENT_IMPLEMENTATION_VERIFIED` (rung 4) | `native_implementations` | Owner commissions each implementation; agreement between author-made and independent artifacts is recorded by the owner, not claimed by the tree |
| `external_binding_qualification` (NOT_RUN) | External qualification bodies plus standards-body/OEM stakeholders, per catalog family (section 5) | `NATIVE_TARGET_INTEROPERABILITY_VERIFIED` (rung 5) | `data_semantics`, `interaction_behavior`, `edition_and_rights` | Owner grants the gate per family only after external reports land; prerequisite is `rights_clearance` (section 4) |
| `hardware_and_runtime_qualification` (NOT_RUN) | Hardware vendors / independent test labs operating physical targets | `PHYSICAL_HARDWARE_QUALIFIED` (rung 6) | `timing_and_resources`, `deployment_and_devices` | Owner commissions lab campaigns; hardware obligations are NEVER a simulated pass — a simulated result may not move this gate |
| `production_qualification` (NOT_RUN) | Production operator / independent QA organization (no method is recorded in the tree today — declared gap) | none of the seven rungs is defined for production operation in this repository; a new rung definition is an owner/spec act | none defined; `deployment_and_devices` is the closest existing category | Owner must first define the method; until then the gate cannot be planned past "declare the method" |
| `security_and_trust_qualification` (NOT_RUN) | Independent security assessor (pen-test / assurance body) | `INDEPENDENTLY_APPROVED` (rung 7) via the `trust_and_safety` campaign | `trust_and_safety` | Owner commissions the assessment and signs the decision record |
| `supply_chain_integrity` (NOT_RUN) | Supply-chain auditor (attestation-style audit of pins and provenance; no process is recorded in the tree today — declared gap) | not an evidence-ladder rung; evidence is external attestations over `requirements*.txt` pins | none defined; intake via `edition_and_rights` evidence is the closest existing shape | Owner must first define the process; the agent may only draft the method for owner approval |

Adjacent gates that are not `NOT_RUN` but bound the campaign: `rights_clearance`
(`NOT_RECORDED`) is a hard prerequisite for `external_binding_qualification` (section 4);
`normative_admission` (`NOT_APPROVED`) is the owner act for the 105 proposed obligations
(the companion readiness record, `research/normative-admission-readiness-2026-12-21.md`,
is its readiness input); `release_authorization` / `consumer_cutover` come strictly after
the qualification gates.

## 4. External binding qualification prerequisites

Prerequisite order (each is an owner or external act; the agent may draft, measure and
verify only):

1. **Rights clearance first.** `rights_clearance: NOT_RECORDED`; `references.md` asserts no
   conformance or legal clearance. 13 register rows carry
   `LICENSING_AUTHORIZATION_REQUIRED` and 3 carry `OEM_OR_SUPPLIER_ACCESS_REQUIRED`.
   `specification/future-interoperability.md` requires "versioned rights-cleared examples"
   before any external qualification campaign; measured access walls (ISO 403, ASAM
   member-gated tables, 11 OEM sources SOURCE_REFUSED per the gap study) mean some families
   cannot start without owner-granted access.
2. **Normative posture fixed.** Obligations stay proposed (`specification/core.md`: RFC
   2119 terms "subject to normative approval") until the owner admits them; qualification
   of a proposed obligation measures the candidate, not a standard.
3. **Slice-scope honesty.** The 73 executable slices are bounded reference slices: a single
   canonical read-only `uint32` per profile (`bindings/catalog.json` scope "Canonical uint32
   scalar only"). This plan does not promise, and no campaign may claim, interface-level or
   full-semantic fidelity from a uint32 slice; the gap study rates the uint32 ceiling
   structural (G6).
4. **Evidence intake shape.** Every external report enters through the qualification intake
   (`oaif/qualification.py`): per-target, versioned, carrying the eight identity fields
   (`producer`, `consumer`, `platform`, `compiler_build`, `transport`, `configuration`,
   `test_version`, `binding_hashes`); a declared digest is only evidence once its bytes are
   re-derived in the same assessment. Reports without these fields stay `UNCORROBORATED`.
5. **Hardware separation.** Hardware/HIL obligations (7 register rows
   `PHYSICAL_HARDWARE_REQUIRED`) are flagged hardware-dependent and are never a simulated
   pass.

## 5. Sequencing by catalog family

Catalog families (measured at the pinned revision from `bindings/catalog.json` `layer`):
automotive_model 27, data 13, vehicle_network 11, ai_hpc 8, industrial 6, vehicle_data 6,
application 5, component 5, diagnostic 5, distributed 5, iot 5, v2x 5, event 4, charging 4,
measurement 3, simulation 3, automotive/timing/robotics/engineering/agent 2-or-1 each.

Sequence (draft; the owner re-orders at commissioning):

- **Phase 0 (owner acts, no external actor):** rights determinations for the 13
  licensing-blocked and 3 OEM-access-blocked rows; decide which families get
  rights-cleared example material.
- **Phase 1 — independent implementations (gates `independent_implementations`,
  `independent_review`):** start with families whose slices already execute in-tree and
  whose obligations are evidence-complete — core semantics, schema system, canonical
  JSON/digest (OAIF2-003 cross-language reproduction), payload (OAIF2-007/031), wire
  encoding (OAIF2-008, in-tree `tests/test_wire_encoding.py` +
  `tests/test_wire_interop.py` give the reference arm). These need no new rights and no
  hardware.
- **Phase 2 — external binding qualification, family by family:** automotive_model and
  vehicle_network first (largest families, most industry pressure), then data/distributed,
  then ai_hpc/industrial. Each family's campaign runs the nine campaign categories against
  rights-cleared, versioned examples; per-family reports feed `external_binding_qualification`
  per family, never globally.
- **Phase 3 — hardware_and_runtime_qualification:** only families with
  `PHYSICAL_HARDWARE_REQUIRED` rows (timing, robot frame/time, target resource proof),
  executed on physical targets by labs; never simulated.
- **Phase 4 — the 47 `PLANNED_NOT_TESTED` catalog rows:** they have no reference
  implementation to measure (`global_binding_completion: BLOCKED`); each needs a slice
  campaign before any qualification claim. `production_qualification`,
  `security_and_trust_qualification` and `supply_chain_integrity` methods are declared gaps
  and are scheduled after their method definitions, not before.

## 6. Evidence chain from plan to assessment

```
this plan (draft, agent-authored, DELEGATED_AGENT_DECISIONS_2026-12-21)
  -> owner commissions external actors (owner act; actor must not contain "agent")
  -> actors execute campaign categories against pinned revisions and rights-cleared examples
  -> versioned evidence-intake reports per target (identity fields + re-derived digests)
  -> owner records decision records (actor, date, decision-record path) per gate
  -> tests/test_release_gates.py enforces the record shape and the agent-actor refusal
  -> gate state changes only by owner act; this plan is an input, never a record
```

Every arrow after the first is an owner or external act. The plan's own evidence is the
measurements in section 2, each reproducible with the listed commands at the pinned
revision.

## 7. Non-claims

- No qualification, certification, conformance or acceptance claim anywhere in this plan.
- No gate state is changed, proposed as changed, or implied as granted.
- No reviewer/approver/signer identity is recorded; actor classes are structural
  requirements, not appointments.
- Hardware obligations are hardware-dependent; a simulated result is never a pass.
- This plan does not weaken `tests/test_release_gates.py` or any other gate; the agent-actor
  refusal stands.