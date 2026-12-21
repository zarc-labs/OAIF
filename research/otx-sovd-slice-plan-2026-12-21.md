# OTX/SOVD slice plan — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **slice plan**, authored 2026-12-21 in branch `gap/issue-344-sovd-attribution` under the
owner delegation of 2026-12-21, filed as OAIF issue #344. No human reviewer, approver or
decision-maker is named or implied anywhere in this record.

This record plans two diagnostic slices. It implements, exercises, qualifies, approves and enables
nothing, and it takes no ASAM licence decision.

## Current state (measured and pinned to `6724cbac`)

- Both diagnostic rows are `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` in `bindings/catalog.json`
  (120 entries; 73 executable, 47 planned; every row `qualification_state:
  NOT_ASSESSED_BY_REFERENCE_TOOL`).
- OTX: the base OTX pages measured 404; the live page is "ASAM OTX Extensions" (current project
  "ASAM OTX Extensions 3.4.0"); the page states "ASAM OTX in conjunction with ISO 13209 (OTX)";
  the download is member-gated ("v 3.3.0 (Free of charge for members)"). Quoted from the row's own
  scope and `research/reference-audit-2026-12-20.md`.
- SOVD: reference http 200, title "ASAM SOVD", current project "P_2025_05 SOVD 1.2.0"; the free
  download is the release presentation; the normative tables sit behind ASAM's licence terms
  (`research/reference-audit-2026-12-20.md:131`, `:354`).
- Attribution gap: the SOVD row names neither ISO 17978 nor Eclipse OpenSOVD. The measured probes
  and the drafted amendment live in `research/sovd-attribution-amendment-2026-12-21.md`; this plan
  assumes that amendment stays drafted until a later change lands it.

## External prerequisite — the gate before any slice

1. **ASAM licence tier for the normative tables (SOVD).** The free tier is the presentation only
   (measured 2026-12-20); the normative resource, endpoint, data-stream and error-model tables sit
   behind ASAM's own licence terms. Obtaining a licensed edition is an external prerequisite this
   record does not satisfy, and no licence decision is taken here.
2. **The ISO 13209 text and edition (OTX).** iso.org measured http 403 from this environment under
   both the prescribed and a browser user agent, so no determination is recorded about which ISO
   13209 edition the current OTX extensions assume (the row's own scope). The filed issue's
   background numbers OTX as ISO 22901-2 with the ISO 13209 pairing; the numbering is the survey's,
   not measured in this repository.
3. **Exercise targets.** An SOVD slice needs an SOVD provider (vehicle-side or an authorised
   simulator) plus a separate client; an OTX slice needs an ECU or an authorised diagnostic
   simulator. None exists in this environment (the rows' own scope).

## Proposed slices (staged; none executed)

### SOVD slice

Per the row's qualification prose: "Implement an SOVD resource model with endpoints, operations,
data streams and asynchronous jobs, then exercise it between an independent provider and client
against an authorized diagnostic simulator, recording versions and error responses."

Stage order: (a) obtain and read a licensed edition of the specification; (b) author the binding
review record against the normative tables, naming the edition and version followed; (c) exercise
provider and client against an authorised simulator; (d) record versions and error responses.
OAIF records binding review records, not a diagnostic runtime, so no slice adds a runtime,
discovery or wire-protocol surface.

### OTX slice

Per the row's qualification prose: "Declarative diagnostic sequence mapping; no untrusted script
execution."

Stage order: (a) obtain the ISO 13209 text and the OTX extensions under licence; (b) author the
declarative sequence mapping record; (c) exercise against an ECU or an authorised diagnostic
simulator. Schema-governed conformance tooling culture is the survey's description of OTX, not a
measurement taken here.

Landing either slice must move, in the same change: the catalogue row (state, `evidence_basis`,
profile), the catalogue census and every derived summary that states it, the freeze manifest
republished as the last commit, and this record by superseding addendum.

## OpenSOVD mapping note (GAP-REPORT AB-10)

Eclipse OpenSOVD is the live open implementation of ISO 17978 (launched 2025, Mercedes-Benz Tech
Innovation contributors), per the gap study's survey layer (GAP-REPORT section 2 diagnostic rows
and AB-10: "the open implementation exists; OAIF maps neither ISO 17978 nor OpenSOVD").

Mapping note: when a licensed SOVD edition is obtained, OpenSOVD is the candidate implementation
to map the SOVD slice against — its provider/client architecture is the shape the row's
qualification prose already describes (a resource model with endpoints, operations, data streams
and asynchronous jobs between an independent provider and client). The mapping is a review-record
mapping: a landed slice would name OpenSOVD as the implementation candidate beside the normative
edition it follows, and the exercise would record versions and error responses as the row's prose
demands.

What is NOT measured here: OpenSOVD was not obtained, run or assessed in this environment; its
licence and governance terms were not measured; and nothing in this record claims OpenSOVD
conforms to OAIF or to ISO 17978. The attribution naming itself is drafted, not landed — see
`research/sovd-attribution-amendment-2026-12-21.md`.

## What this record does NOT claim

No implementation, conformance, qualification, approval, release-readiness, production or licence
claim is made or implied. The audit facts are quotations of measurements recorded 2026-12-20 at
the revisions cited there; the census figures are measurements of this tree at `6724cbac`. The
plan records prerequisites and order only; it admits no slice, qualifies nothing and decides no
licence.