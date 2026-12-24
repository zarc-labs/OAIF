# WP-14 Cybersecurity attributes — register and proposed extension

Status: **PROPOSED / NOT NORMATIVE**. Authored 2026-12-22 by lane W2-E (actor `DELEGATED_AGENT`) at
baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c`. The companion
`governance/attributes/cyber-attributes.schema.json` is a proposal awaiting relocation and is read by
nothing today; see `governance/attributes/README.md` for why it cannot sit at schemas/ this wave.
No reviewer, approver or sign-off is recorded. Nothing here is an approval, a security assessment, a
threat analysis, a penetration test result or a compliance statement, and no reader may infer one.

## 1. The measured starting position

Re-measured at the baseline; a reader can reproduce every figure.

| Fact | Measured | How |
| --- | --- | --- |
| Cybersecurity vocabulary in the 25 normative contracts | **absent**: `cyber` 0, `security` 0, `secure` 4 occurrences in 1 file, `encrypt` 0 | case-insensitive substring over `json.dumps` per file |
| Structural use of `facets` by the 25 contracts | **0 / 25** | key-membership test against the used keyspace (root `description, format, id, members, types, version`) |
| Facet families the dialect-3 grammar declares | **14**: `adaptation, agent, ai, compute, delivery, diagnostics, distribution, resource, robotics, safety, simulation, state, timing, trust` at `schemas/interface.schema.json:698` | `len($defs.facets.properties)` |
| Contract-shaped files outside the collection that instantiate `facets.trust` | **16** | walk `tck/fixtures/**/*.json` + `examples/**` |
| Profiles whose registry row requires `trust` | 5: `safety`, `secure`, `distributed`, `adaptive`, `agent`, `cloud` (`secure` requires only `trust`) | read `required_facets` at `schemas/profiles.json` |

The honest summary is that the corpus has **no cybersecurity content at all**, while the grammar has a
complete, named, partly-enforced cybersecurity carrier that nothing in the collection instantiates.
That asymmetry decides most of this register.

## 2. The carrier already exists: `facets.trust`

`oaif/models.py:71-86` gives the repository's own one-line description of what the facet means:
`"trust": "authenticated identity, integrity, confidentiality, audit and revocation"`. The node at
`schemas/interface.schema.json:977` declares six required fields:

| Field | Grammar | Enforced by the reference checker? | Evidence |
| --- | ---| ---| ---|
| `identity` | `local` \| `mutual` \| `federated` | Yes, one rule | `oaif/contract.py:861-862` refuses `local` for a physical-effect contract |
| `policy_ref` | bounded string | Yes, "pinned concrete" on the secure profile and on effectful/physical paths | `oaif/contract.py:847,856,862` |
| `integrity` | boolean | Yes | `oaif/contract.py:846,848-849` — secure profile and effectful members require it |
| `confidentiality` | boolean | **No — nothing reads it** | `confidentiality` occurs once outside the schema, at `oaif/models.py:85`, inside a prose label. There is no rule, no refusal and no derived status anywhere in `oaif/*.py` |
| `audit` | boolean | Yes | `oaif/contract.py:854-855` — effectful member requires an audit trail |
| `revocation` | `required` \| `not_applicable` | Yes | `oaif/contract.py:846` — secure profile requires it |

Decision for authentication, integrity, confidentiality, audit and revocation: **reuse
`facets.trust`, do not design a parallel cyber attribute set.** Instantiating the existing carrier
beats new design on four counts — the enum values are already published, `schemas/profiles.json`
already binds them to the `secure` and `safety` profiles, `oaif/contract.py:838-866` already refuses
incoherent declarations, and 16 files already show the instantiation shape. A second vocabulary would
create two competing answers to one question, which is the failure mode WP-14 exists to avoid.

Two honest caveats travel with that decision and are recorded as findings, not fixed here:

- **`facets.trust.confidentiality` is decorative.** It is the only one of the six fields no rule reads.
  A contract may declare `confidentiality: false` on a field carrying personal data and nothing in this
  repository notices. That is a defect in the checker's coverage, not a reason to invent a new
  attribute. Wave-3 assertion below.
- **The facet is unprojectable.** Dialect 4 has no field for it (`DIALECT4_PROJECTION:
  NONE_UNPROJECTABLE_TODAY`), so a contract that started declaring trust expectations would lose them
  in the collection's own projection.

## 3. Concern-by-concern disposition

| WP-14 concern | Carrier | Verdict | Reason |
| --- | --- | --- | --- |
| Authentication expectation | `facets.trust.identity` | **REUSE, then instantiate** | Published enum; enforced for physical effect only |
| Authorization / entitlement | `facets.trust.policy_ref` (locator) | **LOCATOR ONLY** | See §4 — OAIF cannot model entitlement |
| Integrity requirement | `facets.trust.integrity` | **REUSE, then instantiate** | Enforced for effectful members |
| Confidentiality requirement | `facets.trust.confidentiality` | **REUSE + checker gap finding** | Declared, unread (§2) |
| Data-sensitivity classification | none | **DRAFT, narrow** | Nothing in either dialect classifies payload sensitivity; proposed at §5.1 |
| Distributed cybersecurity responsibility (which party owns which CIA limb) | none | **DRAFT, roles only** | Proposed at §5.2; party is a role, never a name |
| Cybersecurity Interface Agreement existence/requirement | none | **DRAFT, state enum + locator** | Proposed at §5.3; clause claim marked `NOT_VERIFIED` |
| Threat model / TARA / attack vectors | none | **EXCLUDED** | §6 |
| Key management, cipher suites, certificate lifecycle | none | **EXCLUDED** | §6 |
| Security monitoring, detection, incident response | none | **EXCLUDED** | §6; runtime concern under §5 of the target architecture |

## 4. What "authorization" can even mean here — the bound, measured

The work package asks contracts to declare authorization expectations. Two measured facts bound that
request, and the second corrects a premise in the wave-2 brief.

1. **`access` is constant-valued.** Across 410 members: 205 carry `access: "read"` and 205 (every
   `kind: event` member) carry no `access` key at all. There is no `write`, no `readwrite` and no
   operation, action or stream member anywhere in the 25 contracts. Until 2026-12-23
   `schemas/interface.schema.json:421` declared five member kinds and admitted `write`/`readwrite`; owner
   fork F-7 narrowed property `access` to `const "read"`, leaving that `effect` enum as declared.
2. **The actuation disclaimer is far narrower than reported.** Measured at the baseline: the literal
   `without actuation` appears in **1 of 25 files** (once, `vehicle_domain_01.json`, in an exterior
   lighting member description). `actuation` appears in 2 files / 2 occurrences. The broader disclaimers
   are `not runtime authority` in 21 files (contract-level descriptions) and `No runtime or physical
   control authority` in the 4 `vehicle_domain_*` files. The wave-1 preservation matrix states at
   `semantics-05-preservation.md:134` (recon note, never committed here) that *"every member description carries a disclaimer such as…"*
   — at this revision that is false as written and is reported as a contradiction rather than repeated.

So the boundary is real but stated sparsely, and it is a **description-level** boundary, not a
structural one: nothing in the schema forbids a `write` member today. Given that, the defensible reading
is: an OAIF contract may point at the policy that governs it (`facets.trust.policy_ref`), and may state
that its observation is sensitive; it may not grant, deny, widen or revoke anything. The repository says
the same thing in its own words — `specification/assurance.md` ("Security and privacy"): *"policy
decisions are made by an independently enforced trusted boundary, not by an AI or self-declared
annotation"*, and *"Delegation cannot widen permissions."*

The strongest in-repo evidence is the TCK case named for this concern.
`tck/cases/TCK-DEFENSIVE_AUTHORIZATION_BEHAVIOR.json` demonstrates that a read-only `agent` facet
cannot expose an effectful member, and its own `does_not_demonstrate` list states the limit without
softening it: *"Nothing enforced this. No policy decision point, token, credential or runtime check
participated… No identity was authenticated and no permission was granted, denied or revoked."* Its
`external.level` is `INDEPENDENT_IMPLEMENTATION_VERIFIED`. A declaration of an authorization expectation
is therefore a **claim about somebody else's system**, and must be written as a locator.

## 5. Draft attributes — narrow, population-able, and only where no carrier exists

These are the three groups that genuinely have no carrier. Each is designed so that filling in a real
value is a one-line edit and an absent value is loud, never silently defaulted. Full JSON Shape at
`governance/attributes/cyber-attributes.schema.json` (proposed).

### 5.1 `sensitivity` — data-sensitivity classification

`class` ∈ `not_assessed` (the default a reader must see when an author has not decided) |
`personal_data` | `location_precise` | `vehicle_security_relevant` | `operator_identifying` |
`commercially_confidential` | `public`. Plus `basis_ref` (locator) and `review_state` ∈
`NOT_RECORDED` | `AUTHOR_ASSERTED`. No class asserts a legal determination; GDPR/PIPL characterisation
belongs to the controller, not to an interface contract. `NOT_OBTAINED — GB 44495-2024 personal
information and important-data classification clauses not available in this environment; acquisition
owner: regional-compliance liaison role`.

### 5.2 `responsibility` — distributed cybersecurity responsibility

Per-party ownership, roles only: `{party: vehicle_manufacturer | system_supplier | component_supplier |
interface_specification_owner | operator | aftermarket_service_provider, owns: [identity_lifecycle |
integrity_mechanism | confidentiality_mechanism | audit_retention | revocation_distribution |
vulnerability_intake], state: AGREED | REQUIRED_NOT_RECORDED | NOT_APPLICABLE | UNKNOWN}`.
`NOT_APPLICABLE` requires a `rationale`. This is an allocation-of-duty record; it is not a
`Cybersecurity Case` and asserts no assessment.

### 5.3 `cybersecurity_interface_agreement` — one-to-one per organizational crossing

`state` ∈ `exists` (with `agreement_ref` locator and `party_role`) | `required_not_in_place` |
`not_applicable` (with `rationale`) | `unknown`; plus `boundary_crossed` (free text, bounded) and
`cardinality` ∈ `one_to_one` | `one_to_many` | `not_assessed`.

Design rule taken from the intent of the work package, and flagged: ISO/SAE 21434 is widely described as
recommending **one cybersecurity interface agreement per organizational interface** rather than one
per contract. The directive names Clause 7.4.3 for this. **That clause attribution is `NOT_VERIFIED`**:
the standard's text was not read in this session and no licensed copy is in-tree
(`NOT_OBTAINED — ISO/SAE 21434:2021 text; acquisition owner: cybersecurity-engineering liaison role`).
`specification/references.md` holds the ISO/SAE 21434 row with edition `NOT_VERIFIED` and series-level
scope only, and `tests/test_architecture_inventory.py:551` exists precisely to stop this repository
citing a clause it cannot locate. The register therefore records the *design intent* — a per-boundary
agreement declaration with a cardinality field so nobody silently reuses one agreement across unrelated
crossings — and cites no clause.

## 6. Exclusion decision: CIA modelling is not OAIF's job

**Decision — recorded as an explicit exclusion, not a TODO:** OAIF contracts will not carry
confidentiality/integrity/availability *modelling*. No threat-model field, no attack-vector enumeration,
no risk score, no ASIL/CAL-equivalent, no cryptographic parameter set, no key or certificate
lifecycle, no secure-boot or update-assurance chain, and no runtime enforcement claim.

Rationale, each limb anchored in a committed fact:

1. **Nothing here can populate it.** `access` is constant `read`; there are zero operation, action and
   stream members; `cyber` and `security` appear 0 times in the corpus. A drafted attribute that no
   author can honestly fill is worse than none, because it manufactures the appearance of coverage.
   The repo's precedent for refusing rather than approximating is
   `specification/architecture.md:208-212` ("Resource and liveness non-claims"), which states
   *"Bounded execution: no claim is made"* and *"Liveness: delegated, not provided"*.
2. **The runtime that would give the words meaning is outside this package.** `governance/contract-only-scope.md:28`
   places tools/native* and tests/peers/ *"outside the contract-only lane"*, and `:41` states the
   strict whole-repository boundary is *"not yet satisfied"`. Actuation, policy enforcement and
   credential handling are ZARC runtime concerns under §5 of the target architecture.
3. **Existing declarations are self-attested and unassessed.** All 120 `bindings/catalog.json` entries
   carry `qualification_state: NOT_ASSESSED_BY_REFERENCE_TOOL`; `DEVICE_EXERCISED` is 0. `examples/safety_observation.yaml`
   and its peers are labelled illustrative. A cyber attribute inherited from those would inherit
   `NOT_ASSESSED`, not `ASSESSED`.
4. **A prior in-tree draft already reached the same place and stopped short of admitting it.**
   `research/safety-attribute-vocabulary-draft-2026-12-21.md` sketches `tara_artefact_ref`,
   `cyber_assumption_refs` and `process_evidence_ref` as **locators**, states that the facet key set is
   closed (`additionalProperties: false`, no `patternProperties` anywhere in the published tree) so a
   new facet key is a normative change an agent may not make, and records *"no TARA, no attack-vector
   enumeration"* as deliberately uncovered. This register supersedes nothing there; it reuses its
   locator discipline and keeps its exclusions.
5. **Admission is owner-only.** `governance/release-gates.json` records `normative_admission`
   `APPROVED`, the owner decision of 2026-12-24 at `governance/adr/normative-admission-2026-12-24.md` being the act this route reserves to that role,
   and the R155 mapping note routes every admission act to the maintainers role. Nothing in this file
   was admitted by it.

What survives the exclusion is the minimal, population-able residue: §5.1–§5.3 plus instantiation of
`facets.trust` for contracts that genuinely cross an organizational boundary.

## 7. External-source register (WP-14 portion)

| Instrument | Needed for | Status | Acquisition owner role |
| --- | --- | --- | --- |
| UN Regulation No. 155 (CSMS) | §5.2 duty allocation, R155 evidence obligations | `NOT_OBTAINED` — unece.org returned HTTP 403 from this host on 2026-12-22; no in-tree copy | Regulatory-affairs liaison |
| UN Regulation No. 156 (SUMS) | update-package responsibility split | `NOT_OBTAINED` | Regulatory-affairs liaison |
| ISO/SAE 21434:2021, incl. the Clause 7.4.3 CIA recommendation | §5.3 clause claim | `NOT_OBTAINED`; clause attribution **`NOT_VERIFIED`**; `specification/references.md` holds the row at series level, edition `NOT_VERIFIED` | Cybersecurity-engineering liaison |
| GB 44495-2024 | data-sensitivity / personal-information classification | `NOT_OBTAINED` — and `bindings/catalog.json:1761` already refuses to author a grammar on unopened national standards | Regional-compliance liaison |
| EU Cyber Resilience Act (Regulation (EU) 2024/2847) — in-scope residue: aftermarket parts, diagnostics, EV charging, applications, backends | §5.2 product-vs-entity scope | `NOT_OBTAINED` — EUR-Lex returned HTTP 202 with an empty body on 2026-12-22 | Regional-compliance liaison |
| ISO/SAE 21434 + UNECE "aligned of requirement" mapping used by the EU type-approval framework | R155↔21434 correspondence | `NOT_OBTAINED` | Regulatory-affairs liaison |

## 8. Intended checks — not implemented this wave

Wave 2 implements no automated check. The assertions this register wants, and the existing obligation
row each would join (`specification/requirements.md`), are:

- `CHECK_NOT_IMPLEMENTED:` *Every facet family enumerated at* `schemas/interface.schema.json:698`
  *is read by at least one refusal rule in* `oaif/contract.py`*.* Today `confidentiality` fails it.
  Joins **OAIF2-029** (External standards evaluation, licensing and provenance).
- `CHECK_NOT_IMPLEMENTED:` *No governance-attribute proposal file in* governance/attributes/ *is
  discoverable as a normative schema,* i.e. `oaif.contract.read_local_schema` *never resolves a path
  under* governance/attributes/*.* Joins **OAIF2-052**.
- `CHECK_NOT_IMPLEMENTED:` *Every* `clause <digit>` *claim outside* `specification/references.md` *is
  within 200 characters of a* `NOT_VERIFIED` *token.* Joins **OAIF2-052** alongside the existing
  key-location gates.
- `CHECK_NOT_IMPLEMENTED:` *For every contract that crosses an organizational boundary, a*
  `cybersecurity_interface_agreement` *block exists with* `state != unknown` *once the attribute is
  admitted; before admission the register proves the attribute is unpopulated.* Joins **OAIF2-016**
  (physical effects require safety and timing constraints), which already owns the effect/trust rules.
- `CHECK_NOT_IMPLEMENTED:` *The literal* `access` *value set across a collection equals* `{read}` *or the*
  *projection to dialect 4 is proven lossless.* This is the F-7 guard; it belongs to lane W2-B's grammar
  and is named here only so the bound in §4 stays provable rather than asserted.

## 9. What this register does not claim

It does not establish that any OAIF contract is secure, that any declared trust facet is true, or that
any regulation is met. It records which cyber concerns have a carrier, which have none, and which are
deliberately refused. The EU CRA in-scope residue and the GB data-classification content are unwritten
here because their sources were unreadable from this host; the gaps are loud by construction and each
has a named acquiring role.
