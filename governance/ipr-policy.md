# IPR policy: copyright, patents and licensing commitments

> **Informative and forward-looking.** This document is not legal advice, not a licence, and not a
> clearance. It records obligations the project undertakes to itself and the state of what is actually
> known. `governance/release-gates.json` records `rights_clearance: NOT_RECORDED` and that value is
> unchanged by anything here.

**Recorded:** 2026-12-22, actor `DELEGATED_AGENT`. **Review status:** `NOT_RECORDED`; the IPR-contact
role is `VACANT` (`governance/decision-model.md` §2), so no part of this policy can be operated today
and every determination below is `AWAITING_OWNER_APPOINTMENT`.

## 1. What OAIF's rights position actually is, measured

| Fact | Evidence |
| --- | --- |
| The repository licence is Apache-2.0, appendix filled with "Copyright 2024-2026 ZARC Labs" | `LICENSE:189`; `governance/README.md` |
| Apache-2.0 carries an express patent grant from each Contributor, limited to claims necessarily infringed by their Contribution | `LICENSE:73-81` |
| That grant terminates if the licensee institutes patent litigation about the Work | `LICENSE:83-87` |
| Apache-2.0 grants no trademark rights in the licensor's names | `LICENSE:139` |
| Per-file SPDX coverage is 13 of 559 tracked files at the re-measured revision (630 tracked at `446e1dd`; the denominator moves, the 13 do not), none under oaif/ or tests/ | `governance/README.md` (re-measured 2026-12-22 at `39b6931298…`) |
| Third-party inputs are test-time only, none vendored; a license designation is recorded for every declared pin except five | NOTICE; research/third-party-inventory-2026-12-20/third-party-inventory.cdx.json — NOTICE's earlier sentence that 53 rows of `requirements-verification.txt` and all 6 rows of `requirements.txt` "carry no license fact recorded in this tree" is stale and was corrected on 2026-12-24: the committed inventory records a designation for each of those rows, generated from a 2026-12-20 PyPI snapshot of the same pins. The five it names as yielding no quotable designation are canopen, eclipse-zenoh, pyclothoids, scenariogeneration and scipy, and `tests/test_research_coverage_register.py` now refuses a shipped-CLI row that loses its identifier |
| A binding record naming a concrete technology version must pin an edition, an SPDX-shaped expression, where the licence was read, and whether the claim is declared or unverified | `specification/references.md` (first paragraph) |
| "public visibility is not permission to copy"; no clause-level citation of a licensed standard appears anywhere | `specification/references.md` |
| New original material is intended for Apache-2.0 subject to eligibility and provenance review | `governance/README.md` |
| Contributions are DCO sign-off based, and a sign-off is a contributor declaration, not independent review | `governance/README.md`; `CONTRIBUTING.md` |

## 2. Source-code licence and patent commitment are different instruments

This is the distinction the policy turns on, and Apache-2.0 alone does not supply it.

* **Copyright licence** answers: may you copy, modify and redistribute *these bytes*? Apache-2.0 answers
  that for this repository's material, permissively and with an attribution condition.
* **Patent commitment** answers: may you *implement the idea* — build a conforming product, write an
  independent implementation of an interface described here — without facing an injunction from a
  patent someone else holds or holds back?
* The Apache-2.0 grant at `LICENSE:73` is **contributor-scoped and contribution-limited**: it reaches
  only claims "licensable by such Contributor that are necessarily infringed by their Contribution(s)".
  It does not bind a non-contributing third party, it does not reach claims reading on an independent
  implementation of the specification that no Contribution touches, and it is not a search, an opinion
  or a warranty.
* Therefore the licence on the code in this tree is **not** a patent promise about the interface the
  specification describes. A consumer who implements OAIF semantics in their own language and stack is
  relying on a commitment this repository has not made and cannot evidence.

## 3. Essential claim

An *essential* claim, for OAIF's purposes, is a patent claim (including a pending claim, in a
jurisdiction where implementation of the specification would read on it) that **cannot be avoided
without infringing it in order to implement the specification** as written — assessed against the
exact edition of the specification, not against a superset, an extension, or an implementation choice
the specification leaves open.

Two conditions follow from that definition and both are load-bearing:

* A claim is essential to an **edition**. When the specification changes, essentiality is re-evaluated;
  a claim essential to the 4.0.0 candidate is not automatically essential to a future Recommendation.
* A claim is **not** essential merely because a conforming implementation is inconvenient without it.
  Claims that read only on an efficient or specific technique, and not on the interface, are outside
  this definition and are handled under ordinary licence terms.

Terminology note: "essential claim" and "declaration of essentiality" are terms of art borrowed from
the two policies named in §5. OAIF has **no authority of its own** on those definitions: they are
`SECONDARY_ONLY — known from the owner's directive text and from general practice, not from the primary
source`. Obtaining the current ITU-T/ITU-R/ISO/IEC Common Patent Policy text and the ETSI IPR Policy
and their directives is an acquisition item, carried by the CRs listed in §8.

## 4. Disclosure obligations

A contributor MUST, when they know of a claim they or their employer hold that is or may be essential
to a change they propose:

1. say so in the pull-request description, naming the change and not the claim's commercial weight;
2. open a `rights` CR under `governance/change-control.md` §4 with the identifier family, the
   jurisdiction(s) and the filing or grant status, redacted as the holder requires;
3. update the disclosure if the position changes while the change remains open;
4. not silently let a claim become essential through a later amendment they reviewed.

A contributor is asked to disclose *their own knowledge*; no search obligation is placed on them, and
this document does not pretend that a DCO sign-off carries a patent warranty — it does not
(`governance/README.md`: a sign-off "is a contributor declaration, not independent review").

**Reciprocity.** Anyone — contributor, implementer, competitor, an aggregate licensee — MAY report a
possibly-essential claim they are aware of to the IPR-contact role. Reports are handled under §6, and
the register records the claim, not the reporter's identity, unless the reporter asks otherwise.

The obligation cannot bind an employer that is not a party to anything here. Where a contributor's
employer holds rights, the policy asks for an undertaking from that entity under §5.3, and until such
an undertaking exists the disclosure row reads "asserted, not undertakened".

## 5. External policies OAIF is asked to account for

| Policy | Status here | What it would take |
| --- | --- | --- |
| ITU-T / ITU-R / ISO / IEC Common Patent Policy (and its Guide) | `SECONDARY_ONLY — known from the owner's directive text, not from the primary source` | the current consolidated text plus the Procedures; the mode OAIF would need is the "not to engage" general licence declaration |
| ETSI IPR Policy (and its Licensing Statement mechanism) | `SECONDARY_ONLY — known from the owner's directive text, not from the primary source` | the policy text and the FRAND-expressing statements |
| AUTOSAR patent commitments | `SECONDARY_ONLY` | see §5.3 |
| Eclipse Foundation IP policy / participant patent commitments | `SECONDARY_ONLY` | see §5.3 |

`NOT_OBTAINED — source document not available in this environment; acquisition owner: IPR contact
(role)`. No clause, paragraph, form or threshold from any of these documents is quoted, numbered or
paraphrased as if read, because none was read. This repository has already refused that shortcut twice
and recorded it: `specification/references.md` closes with the note that two reported defects — an
ASPICE entry cited without a part, and a clause range attributed to the wrong ISO 26262 part — were
"recorded here as unfounded rather than corrected, because correcting a citation that is absent would
invent one."

The honest conclusion for a project that is not itself an SDO: OAIF may follow the *shape* of these
policies — disclosure, a recorded commitment, a procedure on notice — without asserting compliance with
any of them, because compliance with a policy you have not read cannot be claimed. This file therefore
sets OAIF's own rules in §4 and §6 and marks every external dependency `SECONDARY_ONLY`.

### 5.3 Does OAIF rely on AUTOSAR or Eclipse patent commitments?

**No — and it could not, on the present record.** Three measured reasons:

1. Nothing in this tree records an AUTOSAR or Eclipse Foundation undertaking of any kind. AUTOSAR
   standards are available to members under AUTOSAR's own licence terms, and `specification/references.md`
   treats the AUTOSAR portal as an edition-less rolling surface (`:17`, `NOT_VERIFIED`). Eclipse rows
   (`:18-20`) are likewise `NOT_VERIFIED`.
2. Patent commitments made *within* a membership or a foundation are made to *their* participants. OAIF
   is not a party, so no commitment runs to an OAIF implementer by operation of someone else's policy.
3. The catalogue's own posture forbids the inference: `bindings/catalog.json` records a Korean TTA row
   (around `:1761`) that declines to author a grammar on documents it never retrieved, and
   `NOTICE` lists 59 dependency rows whose licences this tree does not record. Inferring patent cover
   from a body's *existence* is the same error at larger scale.

So OAIF requires **separate undertakings**, and the specific items to obtain before any claim is made:

* the identified AUTOSAR artefacts (specification, release, edition), AUTOSAR's licence terms for
  describing and implementing them, and any patent or non-assertion undertaking AUTOSAR extends to
  non-members — from AUTOSAR's own published documents, not from memory;
* the Eclipse Foundation Intellectual Property Policy and the participant/working-group patent terms in
  force for the specific projects cited (AAF, S-CORE, uProtocol), plus whether those terms reach an
  external specification that references the projects;
* a written undertaking, from each entity whose technology OAIF maps, covering the mapped interface
  itself, or an explicit `NOT_GRANTED` row saying the gap exists;
* a clearance opinion for the specification's own text and schemas, which `rights_clearance:
  NOT_RECORDED` records as absent.

## 6. Procedure once a claim is disclosed or asserted

```
notice → acknowledge (5 d) → triage (20 d) → analyse scope → decide remedy → record → monitor
```

1. **Acknowledge** in the CR, without characterising the claim, admitting infringement or alleging
   invalidity. The IPR-contact role (or, while `VACANT`, the owner) records receipt and a date.
2. **Triage.** Is the claim plausibly essential to an exact edition under §3? Is the disclosing party
   bound by anything here? Record `not-essential`, `essential-unencumbered`,
   `essential-undertaking-needed`, `essential-unresolved`, or `out-of-scope`, with reasons.
3. **Analyse** with the affected artifacts enumerated: which schema line, which obligation row, which
   contract member, which catalog row reads on it. "The specification" is not a unit.
4. **Decide the remedy**, in preference order, each one a recorded owner decision:
   a. obtain an irrevocable, royalty-free (or, if that is unavailable, reasonable-and-non-discriminatory
      and stated in full) undertaking for the edition, published in the register beside the claim;
   b. redesign the interface so the claim is not essential — a `normative` CR, and if the shape must
      change, an `interface-breaking` one;
   c. make the covered behaviour an explicitly-admitted extension under
      `specification/extensions.md`, so a conforming core implementation is unencumbered and a reader
      can see the encumbrance;
   d. as a last resort, declare the affected section unusable and record the limitation prominently.
5. **Record.** The register row carries: identifier family, jurisdiction, status
   (pending/granted/expired), holder, holder's commitment (`UNDERTAKING_ON_FILE` /
   `ASSERTED_NOT_UNDERTAKENED` / `DECLARED_REFUSED`), affected artifacts, remedy, decision date, and the
   `NOT_RECORDED` human fields until a human records them.
6. **Monitor.** A disclosed claim stays open until dispositioned; a granted claim that expires moves to
   a dated record rather than being deleted, and any change of the holder's position reopens triage.
7. **Litigation posture.** Where a holder sues an implementer over an OAIF interface, the board's first
   act is to publish the register state, because §2 means the Apache-2.0 grant at `LICENSE:83-87` may
   terminate for the *litigating licensee's* rights in this Work and that consequence is a fact about
   the licence, not a sanction this project imposes.

## 7. Secrets, trademarks and the right to describe conformance

* No OEM-proprietary contract, real vehicle data, secret or restricted interface enters the tree
  (`CONTRIBUTING.md`). An admitted extension that cannot state a public semantic specification is
  refused (`specification/core.md:95`).
* The name OAIF, the specification and the schema identifiers carry **no certification mark**, and
  Apache-2.0 grants copyright and patent rights in the material, not permission to represent a product
  as conformant; `specification/references.md` states this and adds that no body has been designated to
  receive such a claim. This policy adds nothing to that limit.
* A trademark or brand policy is an owner decision requiring a named authority, a process, an appeal
  path and a rights review; the same file records that none of those exists.

## 8. Register of outstanding IPR items

| # | Item | Status | Acquisition owner (role) |
| --- | --- | --- | --- |
| 1 | ITU-T/ITU-R/ISO/IEC Common Patent Policy + Procedures, current consolidated text | `NOT_OBTAINED` | IPR contact |
| 2 | ETSI IPR Policy + Licensing Statement forms | `NOT_OBTAINED` | IPR contact |
| 3 | AUTOSAR licence terms and any patent undertaking reaching non-members | `NOT_OBTAINED` | regional liaison (North America) + IPR contact |
| 4 | Eclipse Foundation IP policy and project-level patent terms for AAF, S-CORE, uProtocol | `NOT_OBTAINED` | regional liaison (Europe) + IPR contact |
| 5 | Clearance for the dependency rows `NOTICE` records no licence for | `NOT_RECORDED` | IPR contact |
| 6 | Decision on per-file SPDX headers as repository policy (13 of 559 today) | owner decision, `NOT_RECORDED` | owner |
| 7 | OAIF's own declaration mode, once 1 and 2 are read | `AWAITING_OWNER_APPOINTMENT` | owner |

Items 1–4 are carried by the acquisition CRs opened in `governance/change-control.md` §9 —
CR-2026-12-002 (terminology sources) and CR-2026-12-003 (ISO 26262-8) — each of which names the IPR
contact as co-owner of the licensed-copy acquisition. Items 5–7 have no CR: opening them requires an
owner decision that this lane cannot make, and inventing a CR number for a decision nobody has taken
would be the same fabrication this policy exists to prevent.
