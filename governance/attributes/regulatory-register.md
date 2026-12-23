# WP-15 Regulatory register — instrument to contract mapping

Status: **REGISTER / NOT NORMATIVE, NOT A COMPLIANCE ARTEFACT.** Authored 2026-12-22 by lane W2-E
(actor `DELEGATED_AGENT`; reviewer `VACANT`, approver `VACANT`) at baseline
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`.

**The load-bearing sentence of this register:** OAIF discharges none of the obligations below. An
interface specification can carry a *declaration* and can point at *evidence*; it cannot perform an
assessment, hold a certificate or satisfy a type-approval authority. Where this table names an OAIF
carrier, the carrier's value is an author's assertion about somebody else's process. The work that
would actually discharge any row is stated out of scope in `governance/attributes/out-of-scope.md`,
as required by constraint 7 of the owner's directive, and is not silently omitted anywhere in this file.

## 1. Method, and what "maps to" means here

The repository already has the right precedent and this register follows it:
research/r155-csms-traceability-mapping-2026-12-21.md maps OAIF artifacts against UNECE R155 evidence
duties as an **evidence-structure comparison only** — "Same shape … Limit: …" per row — and states that
no row is a compliance mapping. Every mapping row below is that kind of row.

In-tree scope evidence is read from the collection's own trace records, not asserted. Each of the 205
trace items carries a `standards_families` list and a `standard_mapping_status`; measured at the
baseline, all 205 read `CANDIDATE_ONLY_NO_NORMATIVE_EQUIVALENCE` and all 205 carry disposition
`DRAFT_OBSERVATION_CONTRACT`. Reproduce with:

```
python -c "import json,glob,collections;f=collections.Counter();s=collections.Counter()
for p in sorted(glob.glob('collection-4.0.0/trace/*.json')):
  for it in json.load(open(p,encoding='utf-8'))['items']:
    f.update(it['standards_families']); s.update([it['standard_mapping_status']])
print(len(f)); print(f.most_common()); print(dict(s))"
```

That yields **31 distinct families** over 205 items, with `AUTOSAR` on 176 items and `REGIONAL` on 169.
Family-to-contract counts (union of trace items per `path`, so a count of 13 means 13 of the 25 files
carry at least one such item):

| Family token | Contracts | Family token | Contracts |
| --- | --- | --- | --- |
| `AUTOSAR` | 24 | `UN156` | 19 |
| `REGIONAL` | 21 | `AI` | 17 |
| `ISO24089` | 20 | `ISO26262` | 17 |
| `UN155` | 13 | `ISO21448` | 13 |
| `ISO21434` | 14 | `OSI` / `ISO23150` | 16 / 16 |
| `OPENDRIVE` | 15 | `OPENSCENARIO` | 13 |
| `ASAMMCD` / `UDS` | 14 / 14 | `VSS` | 12 |

**Measured absences — these are the register's loud gaps, not omissions.** The tokens `UN157`,
`AIACT`, `CRA`, `GB44495`, `GB44496`, `Y4225` and `SOAFEE` appear in **none** of the 31 family names, and
`grep` for R157 / AI Act / Cyber Resilience / GB 4449 across collection-4.0.0/trace/ and
collection-4.0.0/contracts/ returns nothing. `specification/references.md` carries rows for
ISO 26262, ISO 21448, ISO/SAE 21434, ISO 24089 and ISO/PAS 8800 — each at series level, each with
edition `NOT_VERIFIED` — and **no row at all** for UN R155/R156/R157, the EU AI Act, the EU Cyber
Resilience Act, GB 44495-2024, GB 44496-2024 or ITU-T Y.4225. Adding those rows is an owner act against
`specification/references.md`, which this lane does not own.

## 2. Instrument register

Provenance for every external row is `NOT_OBTAINED` (§4). "Obligation holder" names a role in the
vehicle lifecycle, never a person.

| Instrument | Evidence obligation, at the level this register may state it | Obligation holder | What an interface spec can carry | OAIF carrier today | Status |
| --- | --- | --- | --- | --- | --- |
| **UN Regulation No. 155 (cyber security / CSMS)** | A documented cyber-security management system is a precondition of type approval; duties summarized publicly as risk identification and analysis, a documented cyber-security case and information packages, threat monitoring and response, mitigation, re-assessment on change | Vehicle manufacturer (holder of the approval). Suppliers feed the case; the interface specification owner documents the interface's role in it | That an interface crosses an organizational boundary; who owns which cyber limb; a locator into the risk-analysis artefact that covered it | `facets.trust` (identity/integrity/confidentiality/audit/revocation, `schemas/interface.schema.json:977`); `profiles: secure`; `cybersecurity_interface_agreement` (proposed, WP-14 §5.3) | `NOT_OBTAINED — acquisition owner: regulatory-affairs liaison`; mapping is evidence-structure only |
| **UN Regulation No. 156 (software update / SUMS)** | Software update management system, update communication, and the information package accompanying an update | Vehicle manufacturer, with the supplier of the update mechanism | Declaration that an interface is update-relevant and which revision it observes | `ISO24089`/`UN156` trace families over 20 / 19 contracts; `vehicle_lifecycle_*` members; no update-state field in either dialect | `NOT_OBTAINED — acquisition owner: regulatory-affairs liaison` |
| **UN Regulation No. 157 (ALKS)** | Automated lane-keeping system provisions, including DSSAD-style event recording expectations, as publicly characterized | Vehicle manufacturer; the system developer supplies the recorded data | Boundary declaration for an automated-driving interface and its ODD | **No carrier and no in-tree token.** `ODD`-adjacent declarations exist in 3 contracts (§3) | `NOT_OBTAINED`; **out of declared corpus scope** — the collection holds no ALKS/SAE-Level-3 driving-control interface (measured: no member whose name or description contains ALKS, lane-keeping or DSSAD) |
| **GB 44495-2024** (vehicle cyber security) | Technical requirements for vehicle cyber security, publicly characterized as including information-security and personal-information protection obligations on manufacturers and suppliers | Manufacturer and supplier, jointly, per the Chinese market entry route | Same as R155 rows, plus sensitivity classification | `facets.trust`; proposed `sensitivity` (WP-14 §5.1) | `NOT_OBTAINED — acquisition owner: regional-compliance liaison`. `bindings/catalog.json:1761` already refuses to author a grammar on unopened national standards; this register does not do so either |
| **GB 44496-2024** (software update / OTA security) | Requirements for software updates and their security management | Manufacturer and the update-package supplier | Update-relevance and provenance locators | none in dialect 3 beyond `facets.adaptation.evidence_ref` (unused); no field in dialect 4 | `NOT_OBTAINED — acquisition owner: regional-compliance liaison` |
| **EU AI Act (Regulation (EU) 2024/1689)** | For a high-risk AI system: risk management, data governance, technical documentation, record-keeping, transparency, human oversight, accuracy/robustness/cybersecurity — commonly cited as Articles 9-15 | **Provider** of the AI system (and, for some duties, the deployer). Where the AI system is a safety component of a vehicle, the vehicle approval framework additionally involves the manufacturer | Model/artifact metadata, provenance locators, an ODD boundary statement, a pointer to an oversight hook | `facets.ai` (7 fields, `schemas/interface.schema.json:1177`); `profiles: ai` requires `ai`+`resource` | `NOT_OBTAINED` for the article text; **the directive's date figures are contradicted by secondary sources — see WP-27 §3 and §5 of this register** |
| **EU Cyber Resilience Act (Regulation (EU) 2024/2847)** | Obligations on manufacturers of products with digital elements: vulnerability handling, security updates, reporting; the in-scope *residue* relevant here is what sits outside type approval — aftermarket parts, diagnostic tools, EV charging equipment, applications, backends | Manufacturer of the product with digital elements; importer/distributor duties are separate | Which side of a boundary the "product with digital elements" is on; whether an interface is reachable from aftermarket/diagnostics | `facets.distribution.scope` (local/vehicle/edge/cloud/federated); `facets.diagnostics` (health/correlation/redaction) | `NOT_OBTAINED — acquisition owner: regional-compliance liaison` |
| **ISO/SAE 21434** | Cybersecurity engineering across the lifecycle: organizational scope, risk assessment, concept, product development, operations, and distributed-interface cybersecurity agreements | Both sides of each organizational interface; the party requesting/supplying the interface shares a **cybersecurity interface agreement** | The agreement's existence, its coverage, the interface's cyber-relevant assumptions | `facets.trust` + proposed `responsibility` and `cybersecurity_interface_agreement`; **TARA-on-interfaces is recorded unmapped** in research/r155-csms-traceability-mapping-2026-12-21.md §4 | `NOT_OBTAINED`; clause attribution **`NOT_VERIFIED`** (WP-14 §5.3) |
| **ISO 26262** | Functional safety along the lifecycle; ASIL allocation and decomposition propagate requirements to interfaces | Manufacturer and supplier per item; an interface spec owner carries allocated requirements, not the classification | A pointer into the analysis that allocated a requirement here, plus declared assumptions | `facets.safety` (4 prose fields, non-claim embedded at `schemas/interface.schema.json:1018`); `profiles: safety` requires `safety`+`timing`+`trust`; **`ASIL` occurs 0 times** across `oaif/*.py`, `schemas/*.json`, `specification/*.md` | `NOT_OBTAINED`; see `governance/attributes/safety-attributes.md` §4 |
| **ISO 21448 (SOTIF)** | Safety of the intended functionality: triggering conditions, functional insufficiencies, performance limitations, validation of the residual risk | Manufacturer / system developer; the interface owner supplies availability and uncertainty declarations | **No carrier** — recorded, not guessed | See `governance/attributes/sotif-mapping.md` | `NOT_OBTAINED` |
| **ITU-T Y.4225 (07/24), "Requirements and capability framework of digital twin for intelligent transport system"** | Digital-twin requirements and capability framework for intelligent transport systems; status "In force" per the publisher's index. **Not** described by its publisher as an SDV reference framework — the correction and its origin are dated below the table | Standards body / framework users, not an approval route | Unknown — no in-tree token exists | none | Identity **VERIFIED-AT-INDEX 2026-12-23** (number, edition, title, status, from the publisher's public entry, no body text); recommendation text still `NOT_OBTAINED — acquisition owner: standards-body liaison`, so **no clause, requirement number or verbatim scope of work is stated** |
| **AUTOSAR (incl. CAPI positioning of AI)** | Not a regulation; a specification source whose artifacts a contract may align to | Supplier/integrator | binding rows only | `AUTOSAR` over 24 contracts; `specification/references.md` AUTOSAR row is a rolling portal, edition `NOT_VERIFIED` | `NOT_OBTAINED — acquisition owner: standards-body liaison` |

### Dated correction — the Y.4225 gloss (2026-12-23)

The row above read, until 2026-12-23: "**ITU-T Y.4225** (SDV reference framework, as named by the
directive) | Publicly described as a reference framework for software-defined vehicles". That description was
inherited from the owner's directive attachment and was never checked against the publisher; the hedge "as
named by the directive" recorded the inheritance but did not test it. Reading the publisher's public entry for
Y.4225 gives the number, the edition (07/24), the status ("In force") and the title — "Requirements and
capability framework of digital twin for intelligent transport system". The recommendation is about a digital
twin for intelligent transport systems. It does not describe itself as a software-defined-vehicle reference
framework, and this register should not have said it was "publicly described" as one.

What the correction does **not** do: it does not obtain the recommendation text, so the text stays
NOT_OBTAINED with its acquisition owner; it does not admit Y.4225 as a normative input; and it does not
withdraw the mapping in governance/attributes/digital-twin-attributes.md, which cites Y.4225 for
virtual-verification and repeatability framing and is now *nearer* the document's actual subject than the SDV
gloss was. That citation is re-anchored to the correct title there. Whether OAIF's attribute model should
track that framework's capability model is an owner decision and is not decided by this row. The publisher read
with its reproduction commands is in research/publisher-rereads-2026-12-23.md; out-of-scope.md's exclusion of
Y.4225 conformance is unaffected, because an exclusion grounded in "the text is not held" survives a title read.

## 3. Per-contract mapping, measured

Every one of the 25 declared-scope contracts appears below. "Regulatory posture" is either **SCOPE
REVIEW REQUIRED** with the instruments named, or **OUT_OF_SCOPE** with the reason that is true of the
contract's own bytes. Nothing is left unmapped, and nothing is mapped to an instrument whose text nobody
read beyond the family token the trace already carries.

Two measured classes make the out-of-scope reasons non-arbitrary:

- **7 contracts are future-work-package declarations only.** All 46 of their `kind: property` members
  are named `*_fut_wp_*` and **none** names a feature id — i.e. they describe work packages, not
  interfaces of any vehicle: `foundation_oa_01` (10), `foundation_oa_02` (2), `foundation_st_01` (10),
  `foundation_st_02` (4), `foundation_x_01` (6), `foundation_za_01` (10), `foundation_za_02` (4).
- **4 `engineering_twin_*` contracts and 2 `emerging_*` / 2 `ecosystem_*` are design-time or
  ecosystem-observation declarations** ("provisional engineering twin observation contracts; read-only
  declarative data, not runtime authority"), so a vehicle type-approval obligation attaches to what
  they *evidence*, not to what they *are*.

| Contract | In-tree families (measured) | Regulatory posture |
| --- | --- | --- |
| `ecosystem_01` | UN155, UN156, ISO21434, ISO24089, AUTOSAR, REGIONAL, SYSML, ASAMMCD, UDS | SCOPE REVIEW REQUIRED: R155, R156, ISO/SAE 21434 — ecosystem interfaces at a supplier boundary |
| `ecosystem_02` | UN156, ISO21434, ISO21448, ISO24089, AI, AUTOSAR, REGIONAL, OSI, OPENDRIVE, OPENSCENARIO, ASAMMCD, UDS, ISO23150 | SCOPE REVIEW REQUIRED: R156, ISO/SAE 21434, ISO 21448; AI-Act candidacy unassessed (WP-27) |
| `emerging_01` | ISO26262, ISO21448, ISO24089, UN156, AI, AUTOSAR, REGIONAL, OSI, OPENDRIVE, OPENSCENARIO, ISO15118, V2X, PTP, DDS, SOMEIP, ASAMMCD, UDS, ANDROID, ROS | SCOPE REVIEW REQUIRED: ISO 26262, ISO 21448; OUT_OF_SCOPE for R155 type approval until an R155-family token exists (none measured) |
| `emerging_02` | ISO26262, ISO21448, ISO21434, UN155, UN156, ISO24089, AI, AUTOSAR, REGIONAL, V2X, PTP, DDS, SOMEIP, ASAMMCD, UDS, OSI, OPENDRIVE, OPENSCENARIO, ISO15118, ANDROID, ROS | SCOPE REVIEW REQUIRED: R155, R156, ISO/SAE 21434, ISO 26262, ISO 21448 |
| `engineering_twin_01` | FMI, AUTOSAR, REGIONAL, SYSML, AI, OSI, OPENDRIVE, OPENSCENARIO, ISO21448, ISO24089, UN156, ISO15118, PTP, DDS, SOMEIP | OUT_OF_SCOPE for type-approval obligations: design-time authoring surface, no vehicle-side effect declared. IN SCOPE as **evidence provenance** for R155/R156 repeatable virtual verification (WP-25) |
| `engineering_twin_02` | UN155, UN156, ISO21434, ISO21448, ISO24089, AI, AUTOSAR, REGIONAL, SYSML, FMI, OSI, ISO23150, OPENDRIVE, OPENSCENARIO, ANDROID, ASAMMCD, UDS, ISO15118, PTP, DDS, SOMEIP — no `ISO26262` token on this file | OUT_OF_SCOPE for type-approval obligations (design-time); IN SCOPE as virtual-verification evidence (WP-25). Carries the only in-tree `OpenODD` mention alongside `vehicle_semantics_02` |
| `engineering_twin_03` | UN156, ISO24089, AI, AUTOSAR, REGIONAL, SYSML, FMI, OSI, OPENDRIVE, OPENSCENARIO, ISO21448, ASAMMCD, UDS, PTP, DDS, SOMEIP, ANDROID | OUT_OF_SCOPE for type approval (design-time); IN SCOPE for scenario-coverage evidence claims — this file holds the coverage-measurement member `..._st_n24` with deterministic seeds and trace to declared ODD objectives |
| `engineering_twin_04` | UN155, UN156, ISO21434, ISO21448, ISO24089, AI, AUTOSAR, REGIONAL, SYSML, FMI, OSI, OPENDRIVE, OPENSCENARIO, ASAMMCD, UDS, ISO15118, ANDROID | OUT_OF_SCOPE for type approval (design-time); IN SCOPE as evidence-provenance surface |
| `foundation_oa_01` / `foundation_oa_02` | ISO26262, AI, AUTOSAR, REGIONAL, SOMEIP, DDS, VSS, SYSML, ROS, ISO24089, UN156, OSI, OPENDRIVE, OPENSCENARIO, ISO21448 | OUT_OF_SCOPE with reason: 12/12 property members are `*_fut_wp_*` future-work-package declarations; `foundation_oa_02` is where the digital-twin work package itself sits (`digital_twin_assurance_and_evolution_contracts_fut_wp_oa_12`, priority P3 proposed) |
| `foundation_st_01` / `foundation_st_02` | ISO26262, AI, AUTOSAR, REGIONAL, FMI, SYSML, ROS, ANDROID, OSI, OPENDRIVE, OPENSCENARIO, ISO21448, ISO24089, UN156 | OUT_OF_SCOPE with reason: 14/14 property members are `*_fut_wp_*` declarations |
| `foundation_x_01` | ISO21434, ISO26262, AI, AUTOSAR, REGIONAL, SYSML, ROS, ISO24089 | OUT_OF_SCOPE with reason: 6/6 property members are `*_fut_wp_*` declarations |
| `foundation_za_01` / `foundation_za_02` | UN155, UN156, ISO21434, ISO26262, AI, AUTOSAR, REGIONAL, ROS, PTP, DDS, SOMEIP, ISO24089 | OUT_OF_SCOPE for any current obligation with reason: 14/14 property members are `*_fut_wp_*`. NOTE `foundation_za_02` names the trust/crypto-agility work package, so it is the natural first candidate to instantiate `facets.trust` when it becomes a real interface |
| `vehicle_domain_01` | ISO26262, ISO8855, ISO23150, OSI, AUTOSAR, VSS, ANDROID | SCOPE REVIEW REQUIRED: ISO 26262, ISO 21448 (no token — gap), R155 (no token — gap). Carries the corpus's only `without actuation` member disclaimer |
| `vehicle_domain_02` | ISO26262, ISO8855, ISO15118, J1939, OBD, UDS, VSS, AUTOSAR, ANDROID | SCOPE REVIEW REQUIRED: ISO 26262; EU CRA residue candidate via ISO 15118 (EV charging) and OBD/UDS (diagnostics) — unassessed, `NOT_OBTAINED` |
| `vehicle_domain_03` | ISO26262, ISO8855, ISO23150, OPENDRIVE, OSI, ASAMMCD, UDS, OBD, GNSS, ECALL, ISOBUS, J1939, VSS, AUTOSAR, DDS, ANDROID | SCOPE REVIEW REQUIRED: ISO 26262; CRA residue via diagnostics and ECALL — unassessed |
| `vehicle_domain_04` | OSI, AUTOSAR, OPENDRIVE, ISO23150, ASAMMCD, ISO24089, UN156, UN155, PTP, DDS, ISO15118, VSS, V2X, GNSS — no `ISO21434`, no `ISO26262`, no `REGIONAL` token on this file | SCOPE REVIEW REQUIRED: R155, R156 — this file is the clearest cyber-boundary candidate in `vehicle_domain_*` |
| `vehicle_lifecycle_01` | UN155, UN156, ISO21434, ISO26262, ISO24089, AI, AUTOSAR, REGIONAL, VSS, ASAMMCD, UDS | SCOPE REVIEW REQUIRED: R155, R156, ISO/SAE 21434, ISO 26262; lifecycle evidence is the closest thing in-tree to a CSMS-shaped artefact set |
| `vehicle_lifecycle_02` | UN155, UN156, ISO21434, ISO26262, ISO21448, ISO24089, AI, ISO15118, AUTOSAR, REGIONAL, VSS, ASAMMCD, UDS, OSI, OPENDRIVE, OPENSCENARIO, ISO23150 | SCOPE REVIEW REQUIRED: all of the above |
| `vehicle_lifecycle_03` | UN155, UN156, ISO21434, ISO26262, ISO21448, ISO24089, AI, AUTOSAR, REGIONAL, VSS, PTP, DDS, SOMEIP, OSI, OPENDRIVE, OPENSCENARIO, ISO23150 | SCOPE REVIEW REQUIRED: all of the above |
| `vehicle_semantics_01` | UN155, UN156, ISO21434, ISO26262, ISO24089, AI, AUTOSAR, REGIONAL, VSS, ASAMMCD, UDS, PTP, DDS, SOMEIP | SCOPE REVIEW REQUIRED: R155, R156, ISO/SAE 21434, ISO 26262 |
| `vehicle_semantics_02` | UN155, UN156, ISO21434, ISO26262, ISO21448, ISO24089, AI, AUTOSAR, REGIONAL, VSS, OSI, OPENDRIVE, OPENSCENARIO, ISO23150, ASAMMCD, UDS, PTP, DDS, SOMEIP, ANDROID, V2X | SCOPE REVIEW REQUIRED — widest family set in the corpus (21). Holds the ODD member `automated_driving_operational_design_domain_contracts_oa_n16`, whose own text says *"align applicable OpenODD and scenario taxonomy without claiming safety"* |
| `vehicle_semantics_03` | UN155, UN156, ISO21434, ISO26262, ISO21448, ISO24089, AI, AUTOSAR, REGIONAL, VSS, ASAMMCD, UDS, OSI, OPENDRIVE, OPENSCENARIO, ISO23150, ISO15118 | SCOPE REVIEW REQUIRED: as above |

Counting check, so the table is falsifiable: 7 `foundation_*` + 4 `engineering_twin_*` + 2 `ecosystem_*`
+ 2 `emerging_*` = 15 contracts whose posture is design-time or future-work-package; 4 `vehicle_domain_*`
+ 3 `vehicle_lifecycle_*` + 3 `vehicle_semantics_*` = 10 contracts requiring scope review. 15 + 10 = 25.

## 4. External-source register (WP-15 portion) — grouped by document

All of the following are `NOT_OBTAINED — source document not available in this environment`.
Reachability was tested on 2026-12-22: `unece.org` → HTTP 403; EUR-Lex HTML → HTTP 202, zero-byte body.
No `OBTAINED_AT` token exists anywhere in this file.

| Document | Needed for | Acquisition owner role |
| --- | --- | --- |
| UN R155 consolidated text (+ Amendment 1) | §2 evidence-duty rows, application dates | regulatory-affairs liaison |
| UN R156 consolidated text | §2 update-communication duties | regulatory-affairs liaison |
| UN R157 consolidated text | §2, and the R157 out-of-corpus finding | regulatory-affairs liaison |
| EU Regulation 2018/858 (approval framework through which R155/156/157 apply in the EU) | manufacturer-vs-supplier duty split | regulatory-affairs liaison |
| EU AI Act, Articles 6, 9-15, Annex I, Annex III + the November 2025 Digital/AI Omnibus proposal | WP-27 attribute basis and the applicability date | regional-compliance liaison |
| EU Cyber Resilience Act (2024/2847), annexes listing in-scope product categories and the type-approval carve-out | §2 CRA residue row | regional-compliance liaison |
| GB 44495-2024, GB 44496-2024 (clause text, official English if any) | §2 GB rows | regional-compliance liaison |
| ISO/SAE 21434:2021 (esp. the distributed-interface agreement recommendation) | §2, WP-14 §5.3 | cybersecurity-engineering liaison |
| ISO 26262 parts, ISO 21448:2022, ISO 24089 | §2, WP-31, `sotif-mapping.md` | functional-safety liaison |
| ITU-T Y.4225 recommendation text | §2 — the framework is already a row above; the recommendation text itself is what is absent | standards-body liaison |
| ASAM OpenDRIVE / OpenSCENARIO / OSI / OpenODD / OpenLABEL schemas | WP-25 carriers | simulation-standards liaison |

One `SECONDARY_ONLY` note, recorded because it changes a date the directive asserted: non-primary web
sources reachable on 2026-12-22 state that the AI Act's high-risk obligations were scheduled from
2 August 2026 and that the 2025 "Omnibus" package moves Annex III high-risk to **2 December 2027** and
the Annex I (product-safety-component) leg to **2 August 2028** — i.e. not "August 2027", and a
different leg of the Act for automotive safety components than for standalone Annex III systems. Those
sources are commercial blog and calendar pages, **not** the Official Journal. `SECONDARY_ONLY` and
`NOT_OBTAINED` for the primary; the directive's figure must not be published until the OJ text is read.

## 5. Intended checks — not implemented this wave

- `CHECK_NOT_IMPLEMENTED:` *Every contract id in* collection-4.0.0/contracts/ *has exactly one row in*
  `governance/attributes/regulatory-register.md`*, whose posture is either a named instrument list or an*
  `OUT_OF_SCOPE` *reason string that the contract's own bytes support.* Joins **OAIF2-029**.
- `CHECK_NOT_IMPLEMENTED:` *No row in this register states that OAIF satisfies, discharges or is
  conformant to any instrument* — assert the forbidden-token set (`discharges`, `compliant with`,
  `certified`, `meets R155`) is absent from `governance/attributes/**`. Joins **OAIF2-052** style
  prose gates alongside the existing key-location checks.
- `CHECK_NOT_IMPLEMENTED:` *Every instrument named in* `governance/attributes/regulatory-register.md`
  *either has a* `specification/references.md` *row or an explicit* `NOT_OBTAINED` *cell with a role.*
  Joins **OAIF2-029**.

## 6. Limitations

The mapping is only as good as the trace `standards_families` tokens, which are author-assigned family
labels at `CANDIDATE_ONLY_NO_NORMATIVE_EQUIVALENCE`; no clause of any instrument was read; no legal
opinion is offered; the register records where evidence must live, not that any exists. It is not
closure, because wave 2 implements no check.
