# ITU-T SG21 SDV standard — OAIF alignment scaffold, liaison strategy and gap analysis

Authored 2026-12-22 in lane W2-D against baseline
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`. Work package 28. **This document contains no gap analysis
content, by design.** It contains the scaffold a gap analysis needs, the acquisition that would fill
it, and the role that must acquire it. Writing the gaps themselves would require reading the
recommendation, and it has not been read.

## 1. Measured starting state: OAIF has no ITU-T footprint at all

```
grep -rEn '\bITU\b|ITU-T|SG21|\bETRI\b' . | grep -v '^./.git'
```

returns exactly **one** line in the entire tracked tree:

- `tests/test_interop_matching_semantics.py:96` — `DESIGNATOR = re.compile(r"\b(ISO|SAE|IEEE|IEC|ITU|GB/T|J)(\s*-?\s*\d[\w.]*)")`

That is a citation *detection* regex naming `ITU` as a designator a prose reference may use. It is not
content. Corroborating absences, each measured this session:

| Surface | ITU-T present? | Command |
| --- | --- | --- |
| `specification/references.md` | **no** row | `grep -c ITU specification/references.md` → 0 |
| `bindings/catalog.json` (120 entries) | **no** row | entry id/name census, see `register.json` measurement_context |
| `collection-4.0.0/standards-crosswalk.json` (31 families) | **no** family | family key census |
| `collection-4.0.0/trace/*.json` (205 items) | **no** `standards_families` tag | `python -c "import json,glob,collections;c=collections.Counter();[c.update(i['standards_families']) for p in glob.glob('collection-4.0.0/trace/*.json') for i in json.load(open(p,encoding='utf-8'))['items']];print('ITU' in c)"` → False |
| `governance/`, `research/`, `conformance/`, `schemas/` | **no** occurrence | the single hit above is in `tests/` |

So the alignment question is not "how does OAIF differ from ITU-T SG21" — it is "OAIF has never
recorded this standard, in any of the four places a standard is recorded in this repository."
Absence of a crosswalk family is a *different* claim from absence of a catalog row, and both are
different from a measured non-equivalence. This document does not conflate them.

## 2. What is known, and from where

Every statement in this section is **`SECONDARY_ONLY` — known from the owner's directive text, not
from the primary source.** Nothing here was read from an ITU-T artifact.

| Attribute | Carried value | Source status |
| --- | --- | --- |
| Body | ITU-T Study Group 21 | `SECONDARY_ONLY` |
| Deliverable | an SDV recommendation, described in the directive as the first international SDV standard | `SECONDARY_ONLY` |
| Leading proponent | ETRI, Korea | `SECONDARY_ONLY` |
| Year | 2026 | `SECONDARY_ONLY` |
| Content areas | service core functions; service management; in-vehicle connectivity; out-of-vehicle connectivity; technical requirements | `SECONDARY_ONLY` |
| Companion deliverable | a technical report | `SECONDARY_ONLY` |
| **Recommendation number** | **NOT RECORDED — not read.** Refusing to guess it. ITU-T numbering for SG21 is a live sequence and a plausible-looking `Y.<four digits>` written here would be indistinguishable from a real citation to a later reader or a later tool. | — |
| **Clause structure, requirement identifiers, edition date, consent status, translated titles** | **NOT RECORDED — not read** | — |

The one in-repo adjacent fact that *is* verifiable: `specification/references.md` already shows the
pattern a real ITU-T entry would take — a row whose Edition column is either a pinned edition or
`NOT_VERIFIED`, e.g. `[OMG IDL](…) | ISO/IEC 19516:2020, IDL 4.2 (catalogue 2026-12-20) | …`, where the
ISO adoption of an OMG artifact is named, dated and editioned. An ITU-T row must reach that form or
stay `NOT_VERIFIED`.

## 3. Requirement-bucket scaffold — the rows a gap analysis will fill

Five buckets, derived **only** from the content areas the owner's directive names. Each is
`SECONDARY_ONLY`, each carries the specific question that must be answered against the primary text,
and each names what an OAIF answer would have to point at. **The `oaif_position` cells describe OAIF's
measured structure, never the recommendation's requirement** — that is the deliberate asymmetry that
keeps this honest.

| Bucket | Source status | Question the primary text must answer | OAIF carrier it would be assessed against (measured in-repo) | `oaif_position` |
| --- | --- | --- | --- | --- |
| **R-1 SDV service core functions** | `SECONDARY_ONLY` | Which service core functions are enumerated, and are they normative requirements or a reference taxonomy? Does the text define a service, an operation and their identity, and does it require a machine-readable service description? | The 25 contract identities and their 410 members; the five interaction kinds at `specification/architecture.md:16` (`specification/core.md` §"five interactions"); member keyspace `access, availability, description, kind, type` | `NOT_ASSESSED` |
| **R-2 Service management** | `SECONDARY_ONLY` | What lifecycle states, registration/discovery/dependency or composition obligations does it impose, and does it require management at runtime or permit a declarative description? | Dialect 4's `ACTION_STATES` (5) and `ACTION_TRANSITIONS` (6) at `collection-4.0.0/dialect4/model.py:15-24`; dialect 3's `profiles` (19 values), declared but used **zero** times as a structural key across the 25 contracts. There is no management contract; the composition layer is `oaif/composition.py` and an offline graph, per `specification/architecture.md:22`. | `NOT_ASSESSED` |
| **R-3 In-vehicle connectivity** | `SECONDARY_ONLY` | Which in-vehicle transports, discovery mechanisms and QoS classes are addressed, and does the text require conformance to a transport or merely describe the interface above it? | `bindings/catalog.json` — 120 rows, of which the in-vehicle families (SOME/IP `:195`, DDS `:789`, TSN, PTP, CAN, LIN, FlexRay, Ethernet) are all `qualification_state: NOT_ASSESSED_BY_REFERENCE_TOOL` on 120 of 120 | `NOT_ASSESSED` |
| **R-4 Out-of-vehicle connectivity** | `SECONDARY_ONLY` | Which cloud, V2X, off-board diagnostic or fleet interfaces are addressed; does the text impose security or trust requirements, and under which other body's normative references? | Catalog rows `ETSI-ITS`, `SAE-J2735`, `3GPP-V2X`, `CHINA-LTE-V2X`, `OEMIF-*`; crosswalk families `V2X`, `REGIONAL`; `specification/interoperability.md` | `NOT_ASSESSED` |
| **R-5 Technical requirements (conformance-relevant)** | `SECONDARY_ONLY` | Are the stated technical requirements testable assertions, and does the recommendation define a conformance method, a profile mechanism, or an assessment body? | `conformance/` — `manifest.json` plus 35 vectors; `tck/` 20 case categories with `pass`/`refusal` fixtures; the conformance clause work of W2-C. `specification/references.md` states that no body has been designated to receive a conformance claim and no tool in this repository evaluates one. | `NOT_ASSESSED` |
| **R-6 Companion technical report** | `SECONDARY_ONLY` | What is the report's status relative to the recommendation — informative, registrable, or a separate deliverable a consumer must pin independently? | `research/` conventions: dated records with a `Provenance` token, pinned to the revision they measure, per `research/standards-body-alignment-2026-12-21.md` "Refresh procedure" | `NOT_ASSESSED` |

`NOT_ASSESSED` is used deliberately over `NOT_APPLICABLE`: the buckets may well map cleanly and nothing
here can say so.

## 4. The defensibility statement, stated plainly

The directive's framing is that OAIF offers **one authoritative grammar**. Against an international
standard, that claim is **not defensible until the recommendation text has been read**, and there is a
second, independent reason it is not defensible today that has nothing to do with ITU-T:

1. **Externally:** an alignment claim against a standard is a claim about that standard's requirement
   structure. Nobody in this environment has read it. An assessment written now would be an assessment
   of the directive's summary of a summary.
2. **Internally:** OAIF does not currently have one authoritative grammar. Measured at this baseline,
   the same 25 contract identities are published under two format tokens with disjoint vocabularies —
   `format: oaif/3.0.0` for all 25 in `collection-4.0.0/contracts/` and `format: oaif/4.0.0` for all 25
   in `collection-4.0.0/dialect4/contracts/`, identity-set intersection 25 and symmetric difference 0.
   Dialect 4 has no field for outcome, facets or profiles; dialect 3 has no field for a state machine.
   The wave-2 design's fork F-4 records that neither existing artifact can be made the winner without
   a declared semantic loss. **A "one grammar" claim against ITU-T would be signed on behalf of a
   population the repository cannot currently describe as single.** Fork F-4 is the prerequisite, and it
   is an owner decision.

The honest form of the claim today is the one the repository already uses for other bodies:
`research/standards-body-alignment-2026-12-21.md:11` — "no membership, affiliation, endorsement or
conformance claim is made or implied for any body" — and `:54` — "Any membership, participation or
alignment statement is an owner-only act; none is made here." This document repeats it for ITU-T SG21.

## 5. Contribution-or-liaison strategy

Two distinct postures, and they are not interchangeable. Both are owner-gated.

| Option | What it is | Prerequisites | Cost if wrong | Status |
| --- | --- | --- | --- | --- |
| **Liaison** | Observe and read; track the recommendation's editions; file OAIF-side records; contribute only text a role has actually read. | Access to the ITU-T Recommendation and the companion report; a named role holder; no membership claim. | Low. Mis-stating an edition is a correctable record defect. | **Recommended default.** Cheapest, reversible, and the only posture the current evidence supports. |
| **Contribution** | Submit OAIF material as input to the work item. | Everything in the liaison row, plus: ITU-T procedures (which require administration/sector-member participation — the mechanism is not documented in this repository), a legal position on Apache-2.0 material entering an ITU-T work item, and a settled answer to fork F-4 so OAIF contributes one grammar rather than two. | High. A contribution derived from an unread text can be wrong in ways that persist through the standard's lifetime. | `AWAITING_OWNER_APPOINTMENT` — not available today. |

**Role that would hold it:** `REGIONAL_STANDARDS_LIAISON`, defined in
`governance/ownership/register.json` `legend.roles` as the role that acquires and reads regional primary
texts and records what they say, and that **does not decide admission**. Admission stays with
`COLLECTION_OWNER`, and rights stay with `RIGHTS_AND_LICENSING_OWNER`. The split is deliberate:
`specification/references.md` already separates the right to *describe* conformance from the licence to
copy text, and a liaison must not be able to self-authorize either.

**Person holding the role:** `VACANT`. `NOT_RECORDED`. No name, no handle, no inferred delegate. The
Korea leg is the one with an existing in-tree anchor — `bindings/catalog.json` has `KOREA-TTA-ITS`
(`:1943`-region prose rows and `OEMIF-KR-PASSENGER-OEM`), and that row's scope records that the evidence
"could not be obtained by any route" — so an ITU-T liaison would in practice inherit an already-documented
national-access problem rather than start from nothing.

**Sequencing that does not require the text:**

1. Add the six buckets of §3 to `governance/ownership/register.json` as `SECONDARY_ONLY` — done.
2. Acquire the recommendation (AR-07 in `acquisition-register.md`). This is the only hard blocker.
3. On acquisition, fill `current_authoritative_revision` and one `oaif_position` per bucket, then open
   the crosswalk family (`ITU-T`) and the `specification/references.md` row as an owner admission — both
   are frozen byte surfaces today and neither may be added by this lane.
4. Resolve fork F-4 before any statement uses the phrase "one authoritative grammar" about OAIF.

## 6. Intended check

`CHECK_NOT_IMPLEMENTED` — *Assertion:* any tracked file containing the token `ITU-T` or a
`Y.<digits>` recommendation designator must also carry, within the same record, either an
`OBTAINED_AT=` value naming a fetched artifact and its URL, or an explicit
`source_status: SECONDARY_ONLY` / `NOT_OBTAINED` marker; a bare clause-level or requirement-level
assertion about ITU-T content without one of those markers fails, naming the file and line. *Would
pass today:* only `tests/test_interop_matching_semantics.py:96` mentions ITU today and it makes no
content claim. *Joins* the existing external-evidence obligations —
`research/standards-body-alignment-2026-12-21.md` records the sibling obligation as `OAIF2-029`
(external standards evaluation, licensing and provenance) — and does not add a requirement row, per
constraint C-1.

## 7. What this document does not claim

- It does not state that ITU-T SG21 has or has not considered anything like OAIF.
- It does not assert that the directive's five content areas correspond to any particular clause,
  because no clause has been read.
- It does not claim OAIF conflicts with, is complementary to, or is covered by the recommendation.
- It does not record a submission, participation, membership, appointment or review date, and the
  liaison role's holder slot is `VACANT`.
- It does not create a crosswalk family, catalog row, references.md entry or test.
