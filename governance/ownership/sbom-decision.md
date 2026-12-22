# WP-16 decision: SBOM and software-component metadata are referenced, not redefined

ADR-style record. Authored 2026-12-22 in lane W2-D against baseline
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`. Actor `DELEGATED_AGENT`. No reviewer, approver or
human sign-off is recorded, and none can be: this is agent-authored analysis, so **status is
`PROPOSED_EXCLUSION_AWAITING_OWNER ratification`**, not `ACCEPTED`.

Intended to be referenced from `governance/adr/` (lane W2-A) as
`ADR: software-component and dependency metadata is out of the contract collection`.

## Context

Work package 16 asks for one of two things: a contract family for software-component and dependency
metadata aligned with Catena-X **CX-0158** and the **OpenChain Automotive SBOM Framework**, or a
documented exclusion recording that SBOM interfaces are owned elsewhere and are referenced rather
than redefined, naming **AIAG / Catena-X North America Hub** as the external owner.

The instruction was to check for in-repo evidence *before* choosing, by searching the 25 contracts
and the 13 trace files for component, dependency, sbom and bill-of-materials signals. That search was
run and is recorded below. Both candidate external anchors were also searched.

### Measured search results (this session, at the baseline)

```
for t in sbom bill-of-materials bom component dependenc; do
  echo "$t files=$(grep -ril "$t" collection-4.0.0/contracts collection-4.0.0/trace | wc -l)"; done
```

| Probe | Result | Reading |
| --- | --- | --- |
| `sbom` | **0 files** in contracts and trace | No SBOM vocabulary in the collection |
| `bill-of-materials` | **0 files** | No BOM vocabulary |
| `bom` | **2 files**, 2 lines, and both are the same hardware-cost sentence: `collection-4.0.0/contracts/engineering_twin_02.json:870` "Compare authorized component catalogues, compute/memory/energy requirements, **BOM** and lifecycle support", mirrored at `collection-4.0.0/trace/engineering_twin.json:1076` | Hardware bill of materials in a selection heuristic, not software composition |
| `component` | **22 files**, 215 lines | Needs care: the hits are dominated by physical parts — battery and component passport, wear and remaining-useful-life, replacement compatibility, supplier component performance |
| `dependenc` | **6 files**, 33 lines | The only member literally named `dependencies` is `collection-4.0.0/contracts/vehicle_lifecycle_01.json`, member `vehicle_wide_startup_sequencing_and_dependency_management_za_n03`, whose own description reads "Dependency graph, **boot ordering**, readiness, timeouts, resource arbitration, degraded modes and startup evidence". Runtime start-up ordering, not artifact composition |
| `CX-0158` (repo-wide) | **0 files** | Not referenced anywhere in OAIF |
| `OpenChain` (repo-wide) | **0 files** | Not referenced anywhere in OAIF |
| `SBOM` (repo-wide) | **2 files, both refusals** | `governance/missions/oaif-3.0.0-global-sdv-mission.md:775` lists "SBOM generation" as mission scope, and `research/global-sdv-coverage-2026-12-18/dispositions.md:565` states for GSDV-50: "**No SBOM, vulnerability-response or incident-status semantics**; ISO/SAE 21434 not held; no authorised build pipeline" |
| `Catena` | 3 contracts | `ecosystem_02.json:448`, `engineering_twin_04.json:905`, `vehicle_semantics_03.json:483`, each hedged ("aligned with **authorized** Catena-X/AAS models", "map Catena-X-compatible **test data**", "align Catena-X/AAS mappings **where rights permit**") |
| `AIAG` | 1 file | institution list only, `research/global-sdv-coverage-2026-12-18/README.md:31` |
| crosswalk families | **no** Catena-X, IDTA/AAS, SBOM or OpenChain family among the 31 | `specification/references.md` has **0** `CATENA` rows; `research/standards-body-alignment-2026-12-21.md` measures IDTA at **0** catalog rows and "zero catalog hits for `aas` and `asset administration`" |

### The single nearest carrier, and why it is not a family

One feature in the collection does describe software-component metadata:

- `collection-4.0.0/contracts/emerging_02.json`, member
  `reusable_portable_automotive_component_ecosystem_em_n18` — "Reusable portable automotive component
  ecosystem. Define reusable component packaging, capability declarations, lifecycle compatibility,
  **license** and evidence metadata across vehicle variants."
- Its type `TEMN18Data` (`emerging_02.json:577-597`) has exactly four fields:
  `component_package` (`Id`), `capability_requirements` (`Labels`), `license_ref` (`Id`),
  `compatibility`.
- Trace: `collection-4.0.0/trace/emerging.json`, feature `EM-N18`, `standards_families`
  `['AUTOSAR','REGIONAL','ISO24089','UN156']`, `standard_mapping_status`
  `CANDIDATE_ONLY_NO_NORMATIVE_EQUIVALENCE`.

This is **one member of one contract**. It has no artifact identity scheme (no package URL, no CPE, no
coordinate triple), no version range, no transitive-edge representation, no supplier or hash field, and
`license_ref` is an opaque `Id` — deliberately, because OAIF's licence machinery is a *separate* concern
(`oaif/contract.py:80` `SPDX_TOKEN_RX`, `:726` "Mechanical SPDX-shaped licence expression validation
only", which explicitly validates shape and not legal meaning). One member does not make a family, and a
family built on it would be built by inventing the fields that are missing.

## Decision

**Take the exclusion path.** OAIF does not author an SBOM or software-component dependency contract
family. SBOM interfaces are **referenced, not redefined**.

External ownership, stated as the exclusion's positive content:

| Concern | Owner | OAIF's position |
| --- | --- | --- |
| Software bill-of-materials format and exchange | **Catena-X Automotive Data Ecosystem**, standard **CX-0158** (automated creation and exchange of software component information) | Out of scope. `SECONDARY_ONLY` — the standard was not read; no requirement, field or clause of CX-0158 is asserted anywhere in this repository. |
| North American value-chain leg of that exchange | **AIAG**, via the Catena-X North America hub arrangement | Out of scope. Named as external owner. `SECONDARY_ONLY` — AIAG occurs once in-tree, in an institution list, and the hub arrangement was not verified. |
| OpenChain-style supplier conformance for SBOM quality | **OpenChain Automotive working group** | Out of scope. `NOT_OBTAINED` — zero in-repo occurrences of the framework. |
| Component/passport identity for physical parts | Already expressed as OAIF *observation* contracts (3 contracts, `Catena`-hedged) and stays there | In scope, unchanged, and unchanged by this decision. |
| Licence expression form for OAIF's own records | `oaif/contract.py` rights validation | In scope, and **not** an SBOM mechanism. Do not conflate. |

Boundary rule this decision creates: **an OAIF contract may carry a reference to a component or SBOM
artifact produced elsewhere — an `Id`, a digest, a pointer — and must not attempt to be the schema for
that artifact's contents.** The existing `license_ref: Id` shape in `TEMN18Data` is already exactly that
pattern and needs no change.

## Consequences

Positive:

1. No new contract identity, no new crosswalk family, no new catalog row. `bindings/catalog.json` and
   `collection-4.0.0/` are frozen byte surfaces at this baseline and
   `collection-4.0.0/test_layout.py:24-49` enforces a closed inventory with two-way set equality, so
   adding files inside the collection would break it. The exclusion costs nothing in digests.
2. The GSDV-50 finding at `research/global-sdv-coverage-2026-12-18/dispositions.md:565` stays accurate.
   An SBOM family authored without the texts would have made that recorded statement false.
3. WP-16 is closable without fabricating CX-0158 content, which is the failure mode the wave-2 brief
   names as the worst outcome available.

Negative, and stated rather than minimized:

4. **The exclusion is not a proof that OAIF needs no such family.** The strongest in-repo signal
   against authoring is absence plus one hedged member; it is not a demonstration that component
   metadata is wrong for the collection. If CX-0158 turns out to define a semantic interface in the
   sense OAIF models — read-observable component state — the decision must be revisited. AR-08 in
   `acquisition-register.md` is the trigger.
5. **The three Catena-X-hedged contracts remain unbackable today.** They reference an external model
   that has no crosswalk family, no `references.md` row and no catalog row. `research/standards-body-alignment-2026-12-21.md`
   lists "AAS (IDTA) submodel templates" as an unmapped owner-admission proposal. This decision does
   not resolve that; it confines it.
6. **`EM-N18` is left as the seam.** Whoever revisits this starts there. It is recorded in
   `governance/ownership/register.json` entry `OWN-CATENA-CX0158` so the seam does not have to be
   rediscovered.
7. **Rights stay the hard gate.** Every row above is `NOT_RECORDED` on rights in the crosswalk (31 of
   31) and `governance/release-gates.json` records `rights_clearance: NOT_RECORDED`. Referencing a
   standard is permitted; transcribing its field list into a contract is not, until rights are held.

## Options considered and rejected

| Option | Why rejected |
| --- | --- |
| Author a `component_metadata` contract family now, aligned to CX-0158 | Would require inventing CX-0158's fields. The standard is at 0 occurrences in-tree. This is the fabrication §20 forbids. |
| Promote `EM-N18` into a family by adding members | Changes a frozen collection surface, breaks `collection-4.0.0/test_layout.py`, and still has no external basis. |
| Fold SBOM into the binding layer (`bindings/catalog.json`) instead | Attractive but equally blocked: all 120 rows are `NOT_ASSESSED_BY_REFERENCE_TOOL` and a binding row would still assert an external document nobody read. Also `specification/architecture.md:21` makes a binding record a mapping of *a contract* to a representation — SBOM is not an OAIF contract. |
| Full silence (no record) | Rejected by WP-16 itself, and worse: three contracts already point at Catena-X/AAS with nothing in-tree backing them. An explicit exclusion is what makes those pointers auditable. |

## Compliance and intended check

`CHECK_NOT_IMPLEMENTED` — *Assertion:* no file under `collection-4.0.0/contracts/` or
`collection-4.0.0/dialect4/contracts/` introduces a member or type whose name matches
`(^|_)(sbom|bill_of_materials|software_bom)(_|$)`, and any member carrying a `*_ref` field naming an
external component standard also carries a `description` that names the external owner. *Would pass
today* on the first half (0 occurrences) and *would fail* on the second half for the three
Catena-X-hedged members, which is the true finding: they reference an external model with no in-tree
owner record. *Joins* the existing `OAIF2-029` external-standards/licensing/provenance obligation
row rather than adding a requirement row (constraint C-1).

## Not claimed

- No CX-0158, OpenChain or AIAG requirement, field, clause, title or version is stated as fact.
- No conformance, certification or membership is claimed for any body.
- No person is named as decision owner; `COMPONENT_METADATA_OWNER` is defined in
  `governance/ownership/register.json` `legend.roles` and its holder slot is `VACANT`.
- Ratification of this exclusion is an owner act. Until it happens, read this as the analysis, and the
  status line as the reason it is not yet a decision.
