# Match-result record schema — DRAFT proposal, drafted 2026-12-21

Provenance: DELEGATED_AGENT_SPEC_GAP_DRAFTS_2026-12-21

> **DRAFT — NOT ADMITTED.** Normative admission is reserved to the owner (core.md:5 "subject to
> normative approval"); the release-gate actor constraint (tests/test_release_gates.py:215)
> structurally prevents agent admission.

Status: **draft proposal**, authored 2026-12-21 in branch `gap/issue-363-spec-gap-drafts` at base
`6724cbacfdce9e04fba6f257abe58d9b85117a29`, answering OAIF issue #363. This file drafts a schema
shape. It commits no schema file, edits no specification, and changes no checker behavior. No
conformance, qualification or approval claim is made.

## 1. The gap as declared

`specification/interoperability.md:275-280` (measured; issue #363 cites 276-280):

> No offer or requirement record carries a match result field, so the enums are vocabulary
> declarations inside the two record schemas rather than constraints on a record's own properties:
> the candidate publishes no separate match-result schema, and that gap is recorded here instead of
> being papered over by inventing a record field. Structural validation of a verdict against these
> enums is therefore possible from the published schema, while an offer or requirement document
> remains validated exactly as before.

The declaration is honest and load-bearing: the enums exist, the matcher emits verdicts, but no
published schema describes the result envelope. This draft proposes the missing record shape
**without** touching the offer/requirement records, so those documents stay "validated exactly as
before".

## 2. Measured current state

Everything below was read from the committed tree at the base revision; nothing is invented.

- **The three closed sets, declared once each in three places.** `match_disposition` =
  {`MATCHED`, `REFUSED`}; `match_status` = {`MATCH_REVIEW_REQUIRED`, `NO_OFFER_MATCHED`};
  `match_reason` = 13 members (`CONTRACT_ID_MISMATCH`, `CONTRACT_VERSION_MISMATCH`,
  `CONTRACT_DIGEST_MISMATCH`, `CAPABILITY_UNSUPPORTED`, `OPERATING_BOUNDS_EXCEEDED`,
  `BOUND_UNIT_MISMATCH`, `VALIDITY_PENDING`, `VALIDITY_EXPIRED`, `IDENTITY_MISMATCH`,
  `BINDING_UNVERIFIED`, `MAPPING_BLOCKED`, `MAPPING_INCOMPATIBLE`, `QUALIFICATION_UNRECORDED`).
  They live as `$defs` enums in both `schemas/provider-offer.schema.json` and
  `schemas/consumer-requirement.schema.json`, as the constants at `oaif/interop.py:71-83` (the only
  producer of the emitted strings), and as the tables at `specification/interoperability.md:244`
  and `:253`. `tests/test_interop_matching_semantics.py:419-431` asserts all sources are one set,
  with no duplicate members.
- **The emitted result envelope already has a de-facto shape.** `match_offers`
  (`oaif/interop.py:400-431`) returns: `status`, `as_of`, `requirement_sha256`, `contract` (pin),
  `candidates`, `matched`, `refused`, `identity_policy`, `trust_policy_profiles`,
  `trust_policy_posture`, `trust_policy_declared`, and the four fixed non-claim fields
  `qualification_evidence: NOT_VERIFIED`, `selection: NOT_PERFORMED`,
  `runtime_conformance: NOT_ASSESSED`, `deployment_eligibility: NOT_ASSESSED`.
- **The per-candidate record shape is fixed by `_offer_candidate`** (`oaif/interop.py:328`):
  `offer_id`, `offer_version`, `offer_sha256`, `contract`, `binding`, `disposition`, `reasons`,
  `detail`. Reasons are collected, never short-circuited; `detail` maps a reason code to the
  field-level explanation list, and only the seven reasons whose table rows at
  `specification/interoperability.md:253-269` name explanation content ever populate it (the six
  pin/validity/binding reasons record `none`).
- **The consistency rules exist in prose and are asserted over real outcomes**
  (`tests/test_interop_matching_semantics.py`, around :486): a MATCHED verdict explains nothing, a
  REFUSED verdict explains itself, every explanation belongs to a recorded reason, and the reported
  status follows the matched list.

## 3. Proposed record: `match-result`

A proposed `schemas/match-result.schema.json` (draft shape only — **not committed here**) describing
the document `match_offers` already emits. Dialect identity follows every other schema in
`schemas/`: a `format` const of `oaif/3.0.0`.

### 3.1 Result level

| Field | Type | Semantics | Source of truth |
| --- | --- | --- | --- |
| `format` | const `oaif/3.0.0` | schema-dialect identity, as every schema here declares | existing convention |
| `status` | enum `$defs/match_status` | whole-set result status; never selects, authorizes or qualifies | `oaif/interop.py:73-74,76` |
| `as_of` | instant string | the explicit evaluation instant the verdict was computed at | `match_offers` parameter |
| `requirement_sha256` | 64-hex | digest of the canonical requirement bytes the verdict answers | `match_offers` |
| `contract` | object {`id`, `version`, `sha256`} | the pinned contract the offers were matched against; identical in form to the pin both record schemas carry | `match_offers` |
| `candidates` | array of candidate records (§3.2) | one entry per supplied admissible offer, ordered as emitted | `_offer_candidate` |
| `matched` | array of offer ids | sorted ids of candidates whose `disposition` is `MATCHED` | `match_offers` |
| `refused` | array of offer ids | sorted ids of candidates whose `disposition` is `REFUSED` | `match_offers` |
| `identity_policy` | enum {`CONSTRAINED`, `NOT_RECORDED`} | whether the requirement listed providers | `match_offers` |
| `trust_policy_profiles` | array of strings | the contract-union trust-bearing profile set | `match_offers` |
| `trust_policy_posture` | enum {`DERIVED`, `WAIVED`} | echoed from the requirement's declared posture | `match_offers` |
| `trust_policy_declared` | boolean | whether the requirement positively declared the posture | `match_offers` |
| `qualification_evidence` | const `NOT_VERIFIED` | fixed non-claim: the matcher resolves no evidence | `match_offers` |
| `selection` | const `NOT_PERFORMED` | fixed non-claim: no offer is selected | `match_offers` |
| `runtime_conformance` | const `NOT_ASSESSED` | fixed non-claim | `match_offers` |
| `deployment_eligibility` | const `NOT_ASSESSED` | fixed non-claim | `match_offers` |

### 3.2 Candidate level

| Field | Type | Semantics |
| --- | --- | --- |
| `offer_id`, `offer_version` | string | the offered record's identity |
| `offer_sha256` | 64-hex | digest of the canonical offer bytes |
| `contract` | object {`id`, `version`, `sha256`} | the offer's own contract pin, compared against the requirement's pin |
| `binding` | object {`id`, `version`, `sha256`} | the offer's binding pin |
| `disposition` | enum `$defs/match_disposition` | `MATCHED` or `REFUSED`; never connection permission |
| `reasons` | array of `$defs/match_reason` | every reason that contributed, in collection order; empty exactly when `disposition` is `MATCHED` |
| `detail` | object, keys drawn from `reasons` | reason code → field-level explanation list; `{}` when `reasons` is empty |

### 3.3 Enum reuse — the invariant is preserved, not forked

The draft declares **no new enum member anywhere**. `$defs/match_reason`, `$defs/match_disposition`
and `$defs/match_status` are re-declared in the proposed schema with byte-identical enum arrays to
the two record schemas, exactly as those two already do. The one-set invariant
(`tests/test_interop_matching_semantics.py:419-431`) keeps holding because the draft adds a third
*consumer* of the same set, not a fourth *definition* of a different one. Admission would require
extending that test's schema list to include the new schema — an owner-coordinated change, listed
below, not made here.

## 4. Validation rules

Structural rules (a violation refuses the document; OAIF refuses, never degrades):

1. `format` is exactly `oaif/3.0.0`.
2. `status`, every `disposition` and every `reasons` member is inside the published enum sets; a
   fabricated member (`EVIDENCE_MISSING`, `CONDITIONALLY_ACCEPTED`, `MATCH_CONFIRMED` — the three
   the existing test fabricates at `tests/test_interop_matching_semantics.py:486`) is refused.
3. `contract`, `binding`, `offer_sha256`, `requirement_sha256` are 64-lowercase-hex; `as_of` is a
   well-formed instant.
4. The four non-claim fields carry exactly their fixed const values.

Consistency rules (the prose rules the existing test already asserts over real outcomes, made
schema-expressible):

5. `disposition: MATCHED` ⇔ `reasons` is empty and `detail` is `{}` — a MATCHED verdict explains
   nothing.
6. `disposition: REFUSED` ⇔ `reasons` is non-empty — a REFUSED verdict explains itself.
7. Every key of `detail` is a member of that candidate's `reasons`; every explanation belongs to a
   recorded reason.
8. `status` follows the matched list: `MATCH_REVIEW_REQUIRED` exactly when `matched` is non-empty,
   `NO_OFFER_MATCHED` exactly when it is empty. `NO_OFFER_MATCHED` proves nothing about offers that
   were not supplied (`specification/interoperability.md:244-252`).
9. `matched` and `refused` partition `candidates` by `disposition`, each sorted ascending; every
   supplied candidate appears exactly once.

Semantic limits carried unchanged from the existing vocabulary (these are why the record exists at
all, and the draft adds no promotion path):

10. `MATCHED` is an engineering disposition — never connection permission, never proof of
    redundancy or failover readiness.
11. The record never authorizes, selects, qualifies or deploys: fields 12-15 of §3.1 are fixed
    non-claims, and no field of this record may be read as one.

## 5. Placement in Specify · Validate · Bind · Freeze · Evolve

- **Specify**: the vocabulary would be declared in `specification/interoperability.md` beside the
  existing tables (§244, §253) — owner act.
- **Validate**: structural validation of the envelope against the published `$defs` enums becomes
  possible for a *record's own properties*, which is precisely what :275-280 says is impossible
  today; the offer/requirement documents validate exactly as before.
- **Bind**: unchanged — the match result consumes binding pins; it adds no binding semantics.
- **Freeze**: a new schema file would be pinned by the freeze manifest like every tracked artifact
  (republish required at landing).
- **Evolve**: any future member addition is a compatible-version-lineage question under
  `specification/interoperability.md`'s Evolution rules; the enum set is closed and "Do not reuse
  removed IDs/codes" applies. Future fit is earned, not presumed
  (`specification/future-interoperability.md:50`).

## 6. Non-goals and what admission would require

Non-goals: no wire protocol, no discovery, no runtime claim, no change to `oaif/interop.py`
behavior, no new enum member, no offer/requirement record field (the declaring text's warning
against "papering over" the gap by inventing a record field is respected: the proposal is a
separate result record, and the two input records stay byte-identical in meaning).

Admission would require, as owner acts: the schema file; the specification text beside §244/§253;
the `tests/test_interop_matching_semantics.py` extension (new schema in the enum-equality loop and
a refusal test for fabricated members against it); the full suite green; and a freeze-manifest
republish. Until then the gap declaration at `specification/interoperability.md:275-280` stands as
the honest record, and this file is a proposal against it — nothing more.