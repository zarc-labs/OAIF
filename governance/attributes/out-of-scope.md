# WP-15 Out-of-scope register — work OAIF does not do and cannot claim

Status: **REGISTER / NOT NORMATIVE.** Authored 2026-12-22 by lane W2-E (actor `DELEGATED_AGENT`;
reviewer and approver `VACANT`) at baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c`.

Constraint 7 of the owner's directive requires that operational cybersecurity assessment, physical
qualification and formal regulatory certification be **stated as out of scope rather than silently
omitted**, because they are separate specialist workstreams. This file is that statement. It is a
deliverable, not a caveat: an omission here would read as coverage.

**Standing sentence, applicable to every row:** OAIF is a contract-only specification surface. It
discharges no regulatory obligation, holds no certificate, performs no assessment, and qualifies no
hardware. `governance/release-gates.json` records `normative_admission: APPROVED` since the owner
decision of 2026-12-24 at `governance/adr/normative-admission-2026-12-24.md`, which admits the specification set and no attribute directory,
alongside `rights_clearance: NOT_RECORDED`, `independent_review: NOT_RUN`, `independent_implementations: NOT_RUN`
and `release_authorization: GRANTED` since the owner decision of 2026-12-26 at `governance/owner-decisions-2026-12-26.md`, which authorises a tag, admits no attribute directory and qualifies nothing. `README.md:165` states publication,
external licensing clearance, independent review, interoperability qualification, product acceptance,
**safety certification** and production readiness are *not established*, and records no more than the two owner decisions above.

## 1. Why the boundary is measurable, not rhetorical

The evidence that these workstreams are separate is in the repository's own counters. Reproduce with:

```
python -c "import json;c=json.load(open('governance/completion-register.json',encoding='utf-8'))['counts']
print(c['total'],c['independently_verified'],c['hardware_qualified'],c['qualification_status'],c['verification_status'])"
python -c "import json,glob,collections;l=collections.Counter()
for p in sorted(glob.glob('tck/cases/*.json')): l[(json.load(open(p,encoding='utf-8')).get('external') or {}).get('level','(none)')]+=1
print(len(glob.glob('tck/cases/*.json')),dict(l))"
```

Measured at the baseline:

| Fact | Value | Consequence for this register |
| --- | --- | --- |
| Completion-register rows | 477 at this tip, 476 at `b3ee4be` | the whole evidence population |
| `independently_verified` | **0** | nothing here has been checked by anyone outside the authoring act |
| `hardware_qualified` | **0** | no physical qualification exists to point at |
| `qualification_status` | `NOT_RUN` 475, `BLOCKED_EXTERNAL` 1, `QUALIFIED` 0 | a declared property is not an assessed one |
| `verification_status` | `INDEPENDENTLY_VERIFIED` 0, `NOT_RUN` 192, `PARTIALLY_VERIFIED` 179, `SOFTWARE_VERIFIED` 105 | author-side only |
| `documentation_matches_implementation` | `NOT_ASSESSED` for **every row** (477 of 477 at this tip) | even the documentation-equality criterion is unassessed |
| TCK cases whose claim defers to an external level | **11 of 20** | `INDEPENDENT_IMPLEMENTATION_VERIFIED` 5, `PHYSICAL_HARDWARE_QUALIFIED` 3, `NATIVE_TARGET_INTEROPERABILITY_VERIFIED` 3 |
| Binding catalog | 120 entries, all `qualification_state: NOT_ASSESSED_BY_REFERENCE_TOOL`, `evidence_basis` = `HOST_BINDING_ONLY` 70 / `NO_SLICE_RECORDED` 47 / `ABSENCE_REFUTED` 3, `DEVICE_EXERCISED` **0** | no mapping is qualified on a device |

## 2. Out-of-scope register

Each row states the work, why it is out of scope, who must do it, and what OAIF may legitimately carry
instead — a declaration or a locator. "Nearest carrier" is never a substitute; the last column is the
substitution this register explicitly refuses.

### 2.1 Cybersecurity (WP-14 boundary)

| Out-of-scope activity | Why | Responsible party (role) | Nearest in-tree carrier, and why it is not the activity |
| --- | --- | --- | --- |
| Operational cybersecurity assessment / penetration testing | Requires a running system; the reference package is an authoring tool. `specification/assurance.md`: *"policy decisions are made by an independently enforced trusted boundary, not by an AI or self-declared annotation"* | Product security assessment team of the manufacturer or an independent lab | `facets.trust.*` declarations are author assertions; `tck/cases/TCK-DEFENSIVE_AUTHORIZATION_BEHAVIOR.json` states *"Nothing enforced this. No policy decision point, token, credential or runtime check participated"* |
| TARA / threat analysis and risk assessment | No threat vocabulary exists in the corpus (`cyber` 0, `security` 0 across 25 contracts) and the ISO/SAE 21434 text was not available | Cybersecurity engineer per item, per ISO/SAE 21434 process | `facets.trust.policy_ref` may locate the analysis; no field can hold one. Recorded unmapped in research/r155-csms-traceability-mapping-2026-12-21.md §4 ("TARA-on-interfaces unmapped") |
| CSMS / SUMS audit and type-approval submission | An approval authority act; no body is designated here | Approval authority / Technical Service; vehicle manufacturer | Freeze manifest + completion register have the *evidence shape* only, and `INDEPENDENTLY_VERIFIED: 0` |
| Cryptographic design: algorithms, key lengths, certificate and key lifecycle | Runtime concern; `oaif/extensions.py:194,209` even denylists `socket`, `subprocess`, `ctypes` for extension authors while the quarantined native campaign uses them | Product security engineering | no carrier, and none proposed |
| Vulnerability handling, incident response, monitoring, OTA campaign execution | Operating-phase duties of an organization, not of an interface declaration | Manufacturer CSMS operations; update-manager | `ISO24089`/`UN156` trace tokens mark relevance only |
| Granting, denying, widening or revoking entitlement at runtime | OAIF models read-observable state; `access` is constant `read` on all 205 property members and there are 0 operation/action/stream members in the corpus | Policy enforcement point in the implementing system | `facets.agent.approval` + `TCK-DEFENSIVE_AUTHORIZATION_BEHAVIOR` refuse an *incoherent declaration*, not an attack |

### 2.2 Physical and hardware qualification (WP-31, WP-25, WP-26 boundary)

| Out-of-scope activity | Why | Responsible party (role) | Evidence of the boundary |
| --- | --- | --- | --- |
| Physical qualification of any kind: HIL, vehicles, benches, sensors, EMC, environmental | Nothing in this repository executes against hardware; `hardware_qualified: 0` | Test and validation engineering, per site | `tck/cases/TCK-TIME_DOMAINS.json`, `TCK-RESOURCE_CONSTRAINTS.json`, `TCK-PERFORMANCE_MEASUREMENT.json` each carry `external.level: PHYSICAL_HARDWARE_QUALIFIED` |
| Timing / deadline / jitter measurement on a target | The only cases that would evidence it defer to the row above, so no portable timing property exists today | Platform integrator | `TCK-TIME_DOMAINS.json` `does_not_demonstrate`: *"No clock ticked… no monotonic source, no leap second, no clock jump and no synchronisation between hosts was observed"* |
| Bounded execution, WCET, resource ceilings, liveness | Declared as non-claims, not gaps to fill | Implementer's own safety case | `specification/architecture.md:210` *"Bounded execution: no claim is made"*; `:212` *"Liveness: delegated, not provided"* |
| Independent implementation qualification of bindings | `DEVICE_EXERCISED` is 0 across 120 catalog entries; `independent_implementations: NOT_RUN` | Conformance body once one exists | `bindings/catalog.json` rows; `specification/references.md` (no certification-mark policy exists) |
| Sensor/actuator fidelity validation for simulation | Validation of a model against physics is outside a contract grammar | Simulation validation owner | see `governance/attributes/digital-twin-attributes.md` §5 |

### 2.3 Safety (WP-31 boundary)

`specification/assurance.md` already publishes the register of safety work products this repository does
not provide (safety plan, item definition and ODD, HARA, functional and technical safety concepts,
dependent failure analysis, safety case, safety validation report, functional safety assessment and
audit, safety manual, change-impact process, per-target `trust_and_safety` campaign), each at
`NOT_APPLICABLE` or `NOT_RUN`. This register does not restate those as OAIF capabilities. In particular:
no ASIL, CAL or equivalent classification is assigned by any OAIF artifact — measured: `ASIL` occurs
**0** times across `oaif/*.py`, `schemas/*.json` and `specification/*.md`.

### 2.4 Regulatory certification and legal characterisation

| Out of scope | Note |
| --- | --- |
| Type approval under UNECE R155 / R156 / R157 | OAIF has no relationship with, or endorsement by, UNECE or WP.29 |
| EU AI Act conformity assessment, FRIA, registration in the EU database, CE marking under the Act | obligations fall on the provider/deployer; see `governance/attributes/ai-act-attributes.md` |
| EU Cyber Resilience Act conformity and vulnerability-reporting duties | fall on the manufacturer of the product with digital elements |
| GB 44495-2024 / GB 44496-2024 market-entry testing and certification | no clause text available in this environment; no Chinese-language source was read |
| ISO 26262 / ISO 21448 / ISO 24089 / ISO/PAS 8800 functional safety assessment or audit | the licensed texts are not held; `specification/references.md` holds each at edition `NOT_VERIFIED` |
| Legal determination of personal-data, important-data or "product with digital elements" status | controller/manufacturer determination; OAIF's proposed `sensitivity.class` is a declaration, never a determination |
| ITU-T Y.4225 conformance or alignment | the recommendation text is not held; the framework is named in-tree at `governance/attributes/regulatory-register.md:74`, at `governance/attributes/regulatory-register.md:161` as an unacquired input, and at `governance/attributes/digital-twin-attributes.md:119`, so what is absent here is the text, not every mention of it |

## 3. Explicit non-substitution rule

A reader, a downstream tool or a future wave must not treat any of the following as a proxy for the work
in §2: a `profiles` selection, a `facets.trust` / `facets.safety` / `facets.ai` / `facets.simulation`
instantiation, a passing `python -m oaif` check, a green consolidated CI verdict, a frozen digest index,
a TCK case, or the existence of this register. The repository's own wording governs:
*"A reference is a future or existing artifact locator, not evidence of approval… Safety classification
and analyses remain independent"* (`specification/profiles.md`, quoted in
research/safety-attribute-vocabulary-draft-2026-12-21.md), and *"A self-attestation or unchecked
reference is not independently verified evidence"* (`specification/assurance.md`).

## 4. Intended checks — not implemented this wave

- `CHECK_NOT_IMPLEMENTED:` *No file under* `governance/attributes/**` *contains a discharge token
  (`discharges`, `satisfies <instrument>`, `compliant with`, `certified`, `approval granted`) or an
  `OBTAINED_AT` token for a document this environment could not fetch.* Joins **OAIF2-029**.
- `CHECK_NOT_IMPLEMENTED:` *Every "nearest carrier" cell in this register names a path that exists at the
  revision the register is read at*, so a removed carrier turns the boundary claim into a failure instead
  of a stale sentence. Joins **OAIF2-052** alongside the existing key-location gates.

## 5. Owner-gated items

1. Adding the missing instrument rows to `specification/references.md` (not owned by this lane, and the
   edition cells must be earned as `(url)` or `(catalogue YYYY-MM-DD)`, never recalled).
2. Deciding whether `governance/attributes/*.schema.json` proposals relocate into schemas/, are
   rejected, or are moved to extensions/ records — the `DATA_DIRS` and digest-cascade question in
   `governance/attributes/README.md`.
3. Appointing the acquisition roles named throughout; every one of them is `VACANT`, so nothing in this
   file can become primary-sourced until that happens.
