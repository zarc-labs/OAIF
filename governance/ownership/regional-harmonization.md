# Regional SDV standardization legs mapped against the OAIF contract collection

Authored 2026-12-22 in lane W2-D against baseline
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`. Work package 23. This is a **disposition scaffold**: the
structure, the decision rule, the per-contract OAIF-side evidence, and an explicit statement of the
external column that cannot be filled yet and what document would fill it. It records no reviewer and
no approval, and no row is a conformance, adoption, endorsement or divergence claim.

## 1. The honesty rule this document is built on

The three regional legs named in the owner's directive are, respectively: COVESA VSS/VISS plus the
COVESA-JASPAR memorandum of understanding; Japan's JASPAR vehicle API and the Open SDV Initiative
(recorded in the directive as around 60 companies); and China's CAAM SDV API references (recorded in
the directive as 501 atomic services and 343 device-abstraction APIs).

**No primary text for any of them is available in this environment, and none was read.** Measured, in
this repository: `CAAM` occurs in **0** tracked files, `Open SDV` in **0**, `CX-0158` in **0**, and
`ITU` occurs exactly once, inside a citation regex at
`tests/test_interop_matching_semantics.py:96`. `JASPAR` occurs in 8 files and `Yoriito` in 14, all of
them secondary records (catalog row, crosswalk-adjacent prose, `specification/references.md:32`,
research notes). Reproduce with:

```
grep -ril CAAM . | grep -v '^./.git' | wc -l      -> 0
grep -ril "Open SDV" . | grep -v '^./.git' | wc -l -> 0
grep -rEn '\bITU\b|ITU-T|SG21|\bETRI\b' . | grep -v '^./.git' | wc -l -> 1
```

Therefore the directive's counts (501, 343, ~60 companies) are carried here as **SECONDARY_ONLY — known
from the owner's directive text, not from the primary source**, and no derived arithmetic is performed
on them. A ratio, coverage percentage or gap count computed against an unread catalogue would be
fabrication wearing arithmetic.

The repository already sets this standard twice over, and this document follows it:
`bindings/catalog.json` records for the Korean TTA ITS row that the evidence "could not be obtained by
any route" and declines to author anything from it; and
`collection-4.0.0/standards-crosswalk.json` marks `conformance: NOT_ASSESSED` and `rights: NOT_RECORDED`
on **31 of 31** families, with the edition policy "Public catalogue/document descriptions only, rolling
portals not pinned normative editions."

## 2. Disposition vocabulary and the rule that selects one

Four dispositions are available. Each requires a different kind of evidence, and that is the whole
point of listing them this way:

| Disposition | Evidence required | Can it be selected today, from OAIF-side evidence alone? |
| --- | --- | --- |
| `ALIGN` | The external text is read, its requirement is stated, and an OAIF contract carries the same obligation with the same failure behaviour. | **No.** Requires `OBTAINED_AT` on the external side. Additionally blocked by `standard_mapping_status = CANDIDATE_ONLY_NO_NORMATIVE_EQUIVALENCE` on 205 of 205 trace items — measured, the collection itself disclaims equivalence. |
| `REFERENCE_EXTERNALLY` | The external surface is real, is named in-tree, and OAIF points at it rather than restating it. No equivalence claim. | **Yes, and this is the only disposition selectable today** for the COVESA leg where the collection already tags the family. |
| `SUPERSEDE` | OAIF's treatment demonstrably covers the external need and the external artifact is deprecated or out of scope. | **No.** Would require reading the text and an owner decision. No row uses it. |
| `DIVERGE (explicit, with rationale)` | A specific external clause is identified and OAIF deliberately does something else. | **No.** Naming a clause that was not read is exactly the fabrication §20 forbids. No row in §4 claims divergence. §5 records instead the *premise* a future divergence decision would rest on. |
| `UNDECIDED_PENDING_SOURCE` | Nothing; this is the honest default when the primary text is absent. | Yes — and it is the disposition for all 25 contracts against all three non-COVESA legs. |

Selection rule applied in §4, mechanically: `REFERENCE_EXTERNALLY` where the contract's trace features
carry the leg's family tag **and** the family exists in `standards-crosswalk.json` **and** a
`bindings/catalog.json` row exists; otherwise `UNDECIDED_PENDING_SOURCE`. Family tags are computed from
`collection-4.0.0/trace/*.json` `standards_families`; CAAM, JASPAR, OSDVI and ITU-T have **no** family,
so the rule cannot select anything but `UNDECIDED_PENDING_SOURCE` for them, and does not.

## 3. The three legs, as far as they can currently be described

### 3.1 COVESA VSS and VISS, plus the COVESA-JASPAR MoU

| Item | In-tree anchor (measured) | Status |
| --- | --- | --- |
| VSS family | `bindings/catalog.json:230` (row `VSS`, name "COVESA VSS", reference `https://covesa.github.io/vehicle_signal_specification/`), `specification/references.md:15` (Edition `NOT_VERIFIED`), `collection-4.0.0/standards-crosswalk.json` family `VSS` (`public_edition_evidence`: "unversioned public overview") | `SECONDARY_ONLY`; 81 of 205 trace features tagged `VSS`, across 12 of 25 contracts |
| VISS family | `bindings/catalog.json:247` (row `VISS`, `PLANNED`); **no** `VISS` row in `specification/references.md` (measured `grep -c VISS specification/references.md` → **0**) and **no** `VISS` key among the 31 crosswalk families | `NOT_OBTAINED`; the service leg is the weaker of the two in-tree |
| uServices / Kuksa | `bindings/catalog.json:264` (row `USERVICES`); mapping draft `research/covesa-uservices-viss-kuksa-mapping-2026-12-21.md` | `NOT_OBTAINED` |
| COVESA-JASPAR MoU | **absent**: no occurrence in any tracked file; JASPAR is named in the survey institution list at `research/global-sdv-coverage-2026-12-18/README.md:31` and in the Japan Mobility DX leg at `:51` | `NOT_OBTAINED` |
| Yoriito | `bindings/catalog.json:352`, `specification/references.md:32` (Edition `NOT_VERIFIED`); the row's own scope records that six package-index probes returned not-found and that the deliverable licence "was not readable from any page obtained in this environment" (`bindings/catalog.json:364`) | `NOT_OBTAINED`, and rights-blocked on top |

Decidable now: OAIF models **read-observable state**. All 410 members across all 25 contracts carry
`availability: optional` (measured, `optional` ×410 and no other value) and `access` is constant-valued.
That is an OAIF-side structural fact, and it is the reason §5 records a scope boundary rather than a
divergence: a signal taxonomy's treatment of availability and a service layer's access modes have not
been read, so the only honest statement is that OAIF currently cannot *discriminate* availability at
all, whatever the external text requires.

### 3.2 Japan — JASPAR vehicle API and the Open SDV Initiative

| Item | In-tree anchor | Status |
| --- | --- | --- |
| JASPAR vehicle API | `bindings/catalog.json:352` (`YORIITO`, "JASPAR Yoriito Vehicle API", `PLANNED`), `specification/references.md:32` | `NOT_OBTAINED` for the API; `SECONDARY_ONLY` for JASPAR's existence, incl. from the owner's directive |
| OSDVI | exactly one occurrence: `research/global-sdv-coverage-2026-12-18/README.md:31`, institution list; `:51` pairs JASPAR and OSDVI against the Japanese government's Mobility DX journal page | `SECONDARY_ONLY`; the "≈60 companies" figure is directive text, unverified |
| Identity of "Open SDV Initiative" | three candidate names in-tree — the directive's "Open SDV Initiative", the survey's "OSDVI", and `research/standards-body-alignment-2026-12-21.md`'s "SDV Alliance" section, which records **0** catalog rows and **no** `references.md` entry for it | `NOT_OBTAINED`; **this register must not merge the three names** |

Consequence for harmonization: the Japan leg cannot be mapped per-contract at all, because the family it
would map to does not exist in the 31-family crosswalk. The structural work is therefore to **add the
crosswalk family** (an owner act on a frozen byte surface) and to resolve whether one body or three are
involved, before any contract-level disposition is possible.

### 3.3 China — CAAM SDV API references

| Item | In-tree anchor | Status |
| --- | --- | --- |
| CAAM, 501 atomic services | **none**: `CAAM` in 0 tracked files | `SECONDARY_ONLY` — directive text; count unverified, and whether it counts services, operations or documents is undetermined |
| CAAM, 343 device-abstraction APIs | **none** | `SECONDARY_ONLY` — same |
| Nearest real in-tree China legs | `bindings/catalog.json` rows `GBT-CHARGING` (China GB/T charging family) and `CHINA-LTE-V2X` ("GB/T 45315-2025 LTE-V2X information interaction"); `research/regional-standards-tcsae-ais-2026-12-21.md`, which **measures** `grep -c "CSAE" bindings/catalog.json -> 0` against positive control `grep -c "SOME/IP" -> 6`, and drafts a `T/CSAE 305-2023` row-proposal for owner admission | `NOT_OBTAINED` for every text; the record states explicitly that "no group-standard or AIS text was read for this record" |

The China leg's honest current state is a **named, drafted, unadmitted row proposal** plus two charging
and V2X rows. Device abstraction is the closest analogue to OAIF's own binding layer
(`specification/architecture.md:21`), so this is the highest-value acquisition on the list and also the
one with the least evidence — worth saying in those terms rather than implying a comparison exists.

## 4. Per-contract disposition over the 25 collection contracts

Columns: `mem` = dialect-3 members, `feat` = trace features (mem = 2 × feat throughout: 410 = 2 × 205),
`fams` = distinct `standards_families` tags on that contract's features, `VSS` = features tagged `VSS`,
`AUT` = features tagged `AUTOSAR`, `REG` = features tagged `REGIONAL`. Counts from
`collection-4.0.0/trace/*.json` and `collection-4.0.0/contracts/*.json`, reproducible with:

```
python -c "import json,glob,collections; per=collections.defaultdict(collections.Counter); f=collections.Counter
for p in glob.glob('collection-4.0.0/trace/*.json'):
 d=json.load(open(p,encoding='utf-8'))
 for it in d['items']:
  c=it['contract_id'].split('.')[-1]; f[c]+=1
  for x in it['standards_families']: per[c][x]+=1
print([(c,f[c],dict(per[c])) for c in sorted(per)])"
```

| Contract | mem | feat | fams | VSS | AUT | REG | vs COVESA VSS | vs VISS | vs JASPAR / OSDVI | vs CAAM | vs ITU-T SG21 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ecosystem_01 | 20 | 10 | 9 | 0 | 10 | 10 | `UNDECIDED_PENDING_SOURCE` (untagged) | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| ecosystem_02 | 10 | 5 | 14 | 0 | 5 | 5 | `UNDECIDED_PENDING_SOURCE` (untagged) | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| emerging_01 | 20 | 10 | 20 | 0 | 10 | 10 | `UNDECIDED_PENDING_SOURCE` (untagged) | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| emerging_02 | 16 | 8 | 21 | 0 | 8 | 8 | `UNDECIDED_PENDING_SOURCE` (untagged) | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| engineering_twin_01 | 20 | 10 | 16 | 0 | 10 | 10 | `UNDECIDED_PENDING_SOURCE` (untagged) | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| engineering_twin_02 | 20 | 10 | 21 | 0 | 10 | 10 | `UNDECIDED_PENDING_SOURCE` (untagged) | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| engineering_twin_03 | 20 | 10 | 18 | 0 | 10 | 10 | `UNDECIDED_PENDING_SOURCE` (untagged) | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| engineering_twin_04 | 20 | 10 | 18 | 0 | 10 | 10 | `UNDECIDED_PENDING_SOURCE` (untagged) | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| foundation_oa_01 | 20 | 10 | 17 | 10 | 10 | 10 | `REFERENCE_EXTERNALLY` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| foundation_oa_02 | 4 | 2 | 9 | 2 | 2 | 2 | `REFERENCE_EXTERNALLY` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| foundation_st_01 | 20 | 10 | 13 | 0 | 10 | 10 | `UNDECIDED_PENDING_SOURCE` (untagged) | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| foundation_st_02 | 8 | 4 | 8 | 0 | 4 | 4 | `UNDECIDED_PENDING_SOURCE` (untagged) | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| foundation_x_01 | 12 | 6 | 8 | 0 | 6 | 6 | `UNDECIDED_PENDING_SOURCE` (untagged) | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| foundation_za_01 | 20 | 10 | 12 | 0 | 10 | 10 | `UNDECIDED_PENDING_SOURCE` (untagged) | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| foundation_za_02 | 8 | 4 | 8 | 0 | 4 | 4 | `UNDECIDED_PENDING_SOURCE` (untagged) | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| vehicle_domain_01 | 18 | 9 | 7 | 8 | 4 | 0 | `REFERENCE_EXTERNALLY` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| vehicle_domain_02 | 18 | 9 | 7 | 7 | 0 | 0 | `REFERENCE_EXTERNALLY` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| vehicle_domain_03 | 18 | 9 | 15 | 3 | 1 | 0 | `REFERENCE_EXTERNALLY` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| vehicle_domain_04 | 18 | 9 | 14 | 1 | 2 | 0 | `REFERENCE_EXTERNALLY` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| vehicle_lifecycle_01 | 20 | 10 | 11 | 10 | 10 | 10 | `REFERENCE_EXTERNALLY` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| vehicle_lifecycle_02 | 20 | 10 | 17 | 10 | 10 | 10 | `REFERENCE_EXTERNALLY` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| vehicle_lifecycle_03 | 10 | 5 | 17 | 5 | 5 | 5 | `REFERENCE_EXTERNALLY` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| vehicle_semantics_01 | 20 | 10 | 15 | 10 | 10 | 10 | `REFERENCE_EXTERNALLY` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| vehicle_semantics_02 | 20 | 10 | 21 | 10 | 10 | 10 | `REFERENCE_EXTERNALLY` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |
| vehicle_semantics_03 | 10 | 5 | 16 | 5 | 5 | 5 | `REFERENCE_EXTERNALLY` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` | `UNDECIDED_PENDING_SOURCE` |

Totals: `REFERENCE_EXTERNALLY` 12, `UNDECIDED_PENDING_SOURCE` (untagged, VSS column) 13, and
**100 of 100 non-COVESA cells `UNDECIDED_PENDING_SOURCE`**. No cell asserts alignment, supersession or
divergence. Every contract identity in the table is `org.zarc_labs.oaif.collection.<name>` and each
exists twice, at `format: oaif/3.0.0` (`collection-4.0.0/contracts/`) and `oaif/4.0.0`
(`collection-4.0.0/dialect4/contracts/`) — measured set intersection 25, symmetric difference 0 — which
is why "align the OAIF contract" is not yet a well-formed instruction to anyone reading this table.

**What would change a row.** Fill `current_authoritative_revision` for the leg in
`governance/ownership/register.json` with `OBTAINED_AT=<revision-or-release>` plus the URL read, then
re-run §2's rule. A row moves from `UNDECIDED_PENDING_SOURCE` to a candidate disposition only after that.

## 5. Evidence available without any external text

These are the useful findings of this pass, and none of them depends on opening a standard.

1. **Two of the four "regional" family tags are blanket and therefore carry no information.**
   `AUTOSAR` and `REGIONAL` each equal the contract's feature count in **21 of 25** contracts
   (measured; the 4 exceptions are `vehicle_domain_01`–`04`, where `REGIONAL` is 0 in all four). A
   harmonization table built on those two columns would be reporting a tagging convention, not a
   mapping. Any future cross-body analysis must exclude blanket tags or state them as conventions.
2. **Only the `vehicle_domain_*` family of contracts has genuinely discriminating tags.** Those four
   are the only contracts where no family equals the feature count, and they are the only contracts
   where `REGIONAL` is absent. They are also the four with the lowest cross-family density
   (7, 7, 15, 14 distinct families over 9 features each). This is where regional harmonization work
   would start, on evidence.
3. **`VSS` is the only external body with a discriminating presence**: 81 of 205 features, in 12 of 25
   contracts, blanket in 8 and partial in 4. It is the only leg where a per-contract disposition is
   computable at all — hence the 12 `REFERENCE_EXTERNALLY` rows.
4. **The collection cannot currently discriminate availability or access.** `availability` is
   `optional` on 410 of 410 members and `access` is constant-valued across all 25 contracts. So the
   representation-difference columns in `register.json` stay `NOT_OBTAINED` in a specific, stronger
   sense: even with the external text in hand, OAIF's side of the comparison has one value where an
   external taxonomy would be expected to have several. That is a carrier gap, and it is
   `oaif/contract.py`-independent — dialect 4 has no field for outcome, facets or profiles under any
   name.
5. **A scope premise exists for exactly 2 of 25 contracts.** The word `actuation` occurs in only 2
   contract files (`grep -rl actuation collection-4.0.0/contracts | wc -l` → 2): a lamp-position
   observation described "without actuation or physical authority", and telemetry "no actuation
   authorization". All 25 do carry a *general* no-authority disclaimer (21 use "not runtime authority",
   4 use "physical control authority"; measured). The refinement matters: the wave-2 brief's
   formulation is right about intent and imprecise about the token — read-only scope is universal,
   an explicit actuation disclaimer is not.

## 6. What this document deliberately does not do

- It does not invent a clause, section, requirement identifier, recommendation number, API name or
  catalogue count for any external body, and it does not compute anything from the directive's 501, 343
  and 60 figures.
- It does not claim a single divergence. §5 records premises only.
- It does not add a crosswalk family, a catalog row, a contract, a trace item or a test.
  `bindings/catalog.json` and `collection-4.0.0/` are frozen byte surfaces at this baseline and
  `collection-4.0.0/test_layout.py:24-49` is a closed inventory.
- It does not name a person. Every acquiring role is defined in `governance/ownership/register.json`
  `legend.roles` and every person slot is `VACANT` / `NOT_RECORDED`; appointment is
  `AWAITING_OWNER_APPOINTMENT`.

## 7. Intended check

`CHECK_NOT_IMPLEMENTED` — *Assertion:* for every contract identity under `collection-4.0.0/contracts/`,
the union of `standards_families` over its trace items is a subset of the keys of
`collection-4.0.0/standards-crosswalk.json` `families`, and every family in that union has a
`bindings/catalog.json` row whose `id` set contains a row naming it; a family present in trace but
absent from the crosswalk fails with the family name and the contract. *Measured today:* the subset
half holds — the trace family set and the crosswalk family set are **equal at 31** (symmetric
difference 0, verified this session) — and the catalog half is exactly what fails for the bodies in
this work package, which is the point. *Joins* the existing `OAIF2-*` external-standards evaluation
obligation row (`research/standards-body-alignment-2026-12-21.md` names it as `OAIF2-029`) rather than
proposing a new requirement row, per constraint C-1.
