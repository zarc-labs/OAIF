# SOVD attribution amendment — drafted 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **drafted amendment**, authored 2026-12-21 in branch `gap/issue-344-sovd-attribution`
under the owner delegation of 2026-12-21, filed as OAIF issue #344. No human reviewer, approver or
decision-maker is named or implied anywhere in this record.

This record drafts one attribution correction for the `SOVD` catalogue row. It does not land it:
`bindings/catalog.json` is a frozen byte surface pinned by `governance/baseline-4.0.0.json`, and
the estate's established route for catalogue-adjacent decisions at this revision is the dated
record plus its lock — the disposition tranche of 2026-12-21 (`wave4/catalog-dispositions`, merged
as #342) — not a direct row edit.

## The gap, measured

Every probe below ran with its positive control in the same block, over
`bindings/catalog.json` at revision
`6724cbacfdce9e04fba6f257abe58d9b85117a29` (120 entries: 73 `EXECUTABLE_SLICE`, 47
`PLANNED_NOT_TESTED`, every row `qualification_state: NOT_ASSESSED_BY_REFERENCE_TOOL`):

1. Probe `17978` -> 0 hits. Positive control: `SOME/IP` -> 6 hits in the same file.
2. Probe `OpenSOVD` -> 0 hits. Positive control: `ISO 15118` -> 5 hits in the same file.

The `SOVD` row (name "ASAM SOVD", reference https://www.asam.net/standards/detail/sovd/) is
`PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` and names neither ISO 17978 nor Eclipse OpenSOVD. Its
measured grounds are unchanged by this record and are quoted from
`research/reference-audit-2026-12-20.md:131` (reference http 200, title "ASAM SOVD",
`OK_DOCUMENT`, verified in place) and `:354` (current project "P_2025_05 SOVD 1.2.0"; downloadable
"ASAM SOVD v 1.0.0 (Free of charge for members)" beside a "(Free of charge)" release
presentation): what the host could obtain free of charge was the presentation, and the normative
resource, endpoint, data-stream and error-model tables sit behind ASAM's own licence terms
(rights holder: ASAM e.V.).

## Industry anchor (survey, not measured in this repository)

Per the gap study of 2026-12-21 (GAP-REPORT section 2 diagnostic rows and AB-10, and the filed
issue #344 background): SOVD is ISO 17978, Service-Oriented Vehicle Diagnostics — a REST-like,
IP-native successor concept to UDS; Eclipse OpenSOVD (launched 2025, Mercedes-Benz Tech Innovation
contributors) is its open implementation. The gap study ranks SOVD/OTX HIGH severity
(G1-diagnostic) and names the fix "SOVD row add ISO 17978 + OpenSOVD naming (AB-10)". This anchor
is the campaign survey's; nothing in this repository measured it, and this record adopts it as
attribution naming only.

## The drafted amendment

Proposed prose for the row's `scope` field — the measured-grounds free-text field, bounded at
4096 characters by `schemas/binding-catalog.schema.json`, of which the row carries 1303 today, so
the drafted sentence fits with room to spare. Drafted, not landed:

> Attribution (drafted 2026-12-21, not landed): SOVD is ISO 17978, Service-Oriented Vehicle
> Diagnostics, a REST-like IP-native successor concept to UDS, and the industry's live open
> implementation is Eclipse OpenSOVD (launched 2025, Mercedes-Benz Tech Innovation contributors).
> Measured at 6724cbac before any amendment: probes for 17978 and OpenSOVD over this catalog
> returned 0 hits (positive controls SOME/IP -> 6, ISO 15118 -> 5). The naming is attribution
> only: no claim that Eclipse OpenSOVD conforms to OAIF, was obtained or assessed here, or that
> any SOVD slice is executable; the normative tables remain behind ASAM licence terms.

The home is `scope`, not `qualification`: the latter is the row's next-action prose, which
`tests/test_binding_catalog.py` gates on an action verb, a non-placeholder shape and the absence
of licence vocabulary — a sentence naming "ASAM licence terms" would be refused there — while
`scope` is the measured-grounds field where attribution naming sits beside the audit measurements
it qualifies.

## Why this record and not a catalogue edit

`bindings/catalog.json` is a frozen byte surface: `governance/baseline-4.0.0.json` pins its
`sha256`, and any edit is a change to a published frozen surface that must arrive with the freeze
manifest republished as the last commit. The disposition tranche of 2026-12-21 recorded exactly
this reasoning for keeping the catalogue untouched and locking recorded dispositions in
`tests/test_catalog_dispositions.py` instead. This record follows that established route: the
amendment is drafted here, the measured absence is locked against silent reversal, and landing
the edit is a later, deliberate change with the manifest republish its own gate requires.

## Named next action

If the amendment lands, the change that lands it must carry, in the same commit sequence:
(a) the `SOVD` row's `scope` prose carrying the sentence above, (b) the freeze manifest
republished as the last commit through `python -m oaif baseline-build` with the settled verdict
facts read from that run's own log, (c) a superseding dated record or addendum to this one stating
the amendment landed, and (d) the lock in `tests/test_catalog_dispositions.py`
(`test_sovd_attribution_is_drafted_not_landed`) moved with it, because that lock holds the
drafted-not-landed state. Until then, this record and its lock are the whole of the attribution
disposition, and nothing in this repository may claim ISO 17978 or OpenSOVD attribution as landed,
nor any SOVD conformance or qualification.

## What this record does NOT claim

No conformance, qualification, approval, release-readiness or production claim is made or implied.
The probe counts are measurements of this tree at `6724cbac`, not of every past revision. No claim
is made that Eclipse OpenSOVD conforms to OAIF or to ISO 17978, that it was obtained, run or
assessed in this environment, or that any SOVD slice is executable. No ASAM licence decision is
taken here.