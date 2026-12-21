# W3C WoT TD 2.0 + Binding Registry convergence tracking — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **tracking record**, authored 2026-12-21 in branch `gap/issue-355-wot-td2` at
`9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main). Filed as OAIF issue #355
("W3C WoT Thing Description 2.0 + Binding Registry convergence tracking and mapping note").
It records the public status and timeline of the W3C WoT Thing Description 2.0 and WoT Binding
Registry convergence, dated 2026-12-21, plus the in-tree probe evidence from the gap study
(AB-06). It records position, not relationships: no membership, affiliation, endorsement or
conformance claim is made or implied for W3C or any body. The companion DRAFT mapping note is
`research/wot-td2-oaif-mapping-draft-2026-12-21.md`; that note is owner-gated and admits nothing.

## Relationship to the standards-body alignment tracker (cross-reference, not duplication)

The W6 tracker `research/standards-body-alignment-2026-12-21.md` (issue #368) already carries the
body-level census and lists **W3C WoT TD 2.0 + Binding Registry as owner-admission proposal 1**
("the 2025 re-chartered WG's target surface; zero hits"). Its W3C WoT section, its measured census
and its proposal list are NOT restated here. This record adds only: (a) the dated public status and
timeline of TD 2.0 and the Binding Registry as measured on 2026-12-21, (b) the issue #355-specific
probe reproduction with the TD 1.1 row's exact catalog text, and (c) corrections/refinements to the
issue's dated premises. Any future catalog row or crosswalk entry for TD 2.0 / Binding Registry
remains an owner act; proposal 1 in the W6 tracker stays the single admission channel.

## Method and measured census (issue #355, AB-06)

In-tree facts measured at `9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main) with
case-sensitive substring probes over the serialized `bindings/catalog.json` (120 entries, measured
via `python -c "import json; print(len(json.load(open('bindings/catalog.json'))['entries']))"`),
unless marked case-insensitive (`-i`). Issue #355 recorded the same headline counts at `6724cbac`;
they reproduce unchanged at `9540a15`. Re-measurement:

```
git rev-parse HEAD                                # -> 9540a15524f90bdb5ca38d59b2279185bed06eec
grep -o "Thing Description" bindings/catalog.json | wc -l   # -> 1
grep -o "WoT" bindings/catalog.json | wc -l                 # -> 2
grep -io "thing description 2" bindings/catalog.json | wc -l # -> 0
grep -io "td 2.0" bindings/catalog.json | wc -l              # -> 0
grep -io "binding registry" bindings/catalog.json | wc -l    # -> 0
```

Positive controls in the same block (probe is not vacuous):

```
grep -io "some/ip" bindings/catalog.json | wc -l       # -> 6
grep -io "iso 15118" bindings/catalog.json | wc -l     # -> 5
grep -io "zzznotatechnology" bindings/catalog.json | wc -l # -> 0 (synthetic control)
```

Crosswalk anchor: `specification/references.md:31` — `[W3C WoT Thing Description]
(https://www.w3.org/TR/wot-thing-description11/)` | `NOT_VERIFIED` | "Small interaction vocabulary
and self-description". One further in-tree mention exists at `specification/future-interoperability.md:29`
(W3C WoT listed among cloud/distributed/IoT interoperability domains: "interaction forms and event
context"). No `specification/` file was edited by this record.

TD 1.1 catalog row, exact text (entry `WOT`, `bindings/catalog.json:1030`, layer `iot`):

- `name`: `W3C WoT Thing Description`
- `reference`: `https://www.w3.org/TR/wot-thing-description11/`
- `state`: `EXECUTABLE_SLICE`; `evidence_basis`: `HOST_BINDING_ONLY`; `exercise_kind`: `MODEL`
- `profile`: `wot_property_u32`; `profile_version`: `3.0.0`
- `scope`: "WoT TD 1.1 one read-only uint32 property with synthetic non-routable example URI, exact
  model assessment; no real discovery/authentication."
- `qualification`: "Thing descriptions, forms, interaction affordances and protocol bindings"
- `qualification_state`: `NOT_ASSESSED_BY_REFERENCE_TOOL`

The catalog is a frozen byte surface; no row was added, changed or admitted by this record.

## Dated public sources (each fetched 2026-12-21)

Public status facts come exclusively from the sources below, fetched on 2026-12-21. Nothing beyond
them is asserted; anything else would be marked UNVERIFIED here.

1. **WoT WG Charter 2026-2028 (approved)** — <https://www.w3.org/2026/09/wot-wg-2026.html>. Start
   date 14 September 2026, end date 08 September 2028. Charter history: "Rechartered … 2026-09-14 …
   2028-09-08 — New charter introduces the WoT Binding Registry; adds a tentative deliverable for
   the WoT Thing Protocol." Prior period was extended until 2 April 2026.
2. **DRAFT WoT WG Charter 2025** — <https://w3c.github.io/wot/charters/wot-wg-2025-draft.html>.
   The 2025-era proposed charter naming WoT Thing Description 2.0 (normative, FPWD state) and the
   WoT Binding Registry (registry track) with the deliverable transitions and timeline reproduced
   in source 1 after approval.
3. **WoT Thing Description 2.0** — <https://www.w3.org/TR/wot-thing-description-2.0/>. "W3C First
   Public Working Draft 04 November 2025"; this version
   `https://www.w3.org/TR/2025/WD-wot-thing-description-2.0-20251104/`; editor Ege Korkan
   (Siemens AG). Successor iteration of TD 1.1 (REC 05 December 2023) "with no guarantees on
   backwards compatibility". Draft content details are NOT asserted in this record.
4. **WoT Binding Registry (Editor's Draft)** — <https://w3c.github.io/wot-binding-registry/>.
   Editor's Draft (status `ED`, copyright start 2025), editor Ege Korkan (Siemens AG); custodian is
   the WoT WG; registry entry lifecycle `Initial -> Current -> Superseded/Obsolete`; currently in a
   pilot phase whose registry table contains only a placeholder example entry — "This registry is
   currently not published as a W3C Registry yet".
5. **W3C Web of Things home page** — <https://www.w3.org/WoT/>. "Web of Things Working Group
   Charter 2026-2028 — The new charter advances IoT interoperability with Thing Description 2.0, a
   WoT Binding Registry, and developer guidance, including emerging physical AI use cases." Links
   source 1.
6. **WoT WG IRC log 2025-09-10** — <https://www.w3.org/2025/09/10-wot-irc>. Resolution recorded:
   the WG would use "wot-thing-description-2.0" as the shortname URL for TD 2.0 publication.
7. **In-tree anchors**: the verified industry survey (`inputs/industry-sdv-stack-survey-2026-12-21.md`
   of the 2026-12-21 gap study; Layer 2 W3C WoT entry and Consolidation items 5) and GAP-REPORT §3
   AB-06 as quoted in issue #355. The survey is not re-derived here.

## Convergence status and timeline (as recorded 2026-12-21)

Recorded status per the sources above: TD 2.0 is at **First Public Working Draft (04 November
2025)**; the WoT Binding Registry is at **Editor's Draft, pilot phase, not yet a published W3C
Registry**; the rechartered WG charter is **approved and running** (14 September 2026 – 08 September
2028).

Timeline (charter sources 1–2, fetched 2026-12-21):

| Date | Event (as recorded in the charter/publications) |
| --- | --- |
| 2023-12-05 | TD 1.1 published as W3C Recommendation (predecessor baseline) |
| 2025 (draft) | 2025 charter draft proposes TD 2.0 + WoT Binding Registry |
| 2025-09-10 | WG resolution: shortname `wot-thing-description-2.0` (source 6) |
| 2025-11-04 | TD 2.0 First Public Working Draft (source 3) |
| 2026-04-02 | Prior charter period extension boundary (source 1 history) |
| 2026-06 / 2026-07 | Charter timeline: first teleconference / initial Binding Registry contributions |
| 2026-09-14 | Approved recharter effective (Charter 2026-2028; source 1) |
| 2026-10-26..30 | TPAC 2026, Dublin — first face-to-face (charter timeline) |
| Q4 2026 | Bindings (HTTP, MQTT, Modbus, BACnet, CoAP, PROFINET, LoRaWAN) published as Notes; WoT Thing Protocol FPWD (charter timeline; projections, not observed facts) |
| Q1 2027 | TD 2.0 WD; Binding Registry published as Registry Draft (expected completion Q1 2027) |
| Q2 2027 | Candidate Registry Transition of Binding Registry |
| Q3 2027 | W3C Registry Transition of Binding Registry |
| Q4 2027 | TD 2.0 CR Transition |
| Q2 2028 / June 2028 | TD 2.0 PR / REC Transitions |

Entries dated after 2026-12-21 are charter projections, recorded as projections; none is asserted
as an observed fact.

## Corrections and refinements to the issue premises

1. Issue #355 and the survey phrase the movement as a "2025 re-charter". Measured public record:
   the 2025 charter was a **draft** (source 2); the recharter was **approved effective
   2026-09-14** (source 1, Charter 2026-2028). The direction the issue describes is confirmed; only
   the dating is refined.
2. Issue #355 (via the W6 tracker) records "the survey records no TD 2.0 release". That is true of
   the survey snapshot, but the public record predates and exceeds it: TD 2.0 reached **FPWD on
   2025-11-04** (source 3). This record cites the FPWD's existence, status and date only; no TD 2.0
   draft content is asserted.
3. The issue's probe counts at `6724cbac` reproduce unchanged at `9540a15` (Method section above),
   so no count correction is needed.

## Whitespace observation (observation, not opportunity claim)

Observed fact: the survey ranks TD as having "no automotive domain profile" (Consolidation item 5,
which frames this as "whitespace OAIF could target" — that framing is the survey's, quoted here for
attribution only). Independently observed in source 1: the approved charter's Out-of-Scope section
states "Application- and domain-specific metadata vocabularies: The Working Group is restricted to
work on cross-domain vocabularies." The observation recorded here is therefore: **no automotive
domain profile exists in the TD line, and the WG is charter-restricted to cross-domain
vocabularies.** Whether that is whitespace worth targeting, and what OAIF should do about it, are
owner judgments; no opportunity claim, positioning claim or target statement is made in this record.

## What this record does NOT claim

- No W3C membership, affiliation, endorsement, participation or alignment claim; OAIF and its
  authors are not WoT WG participants and nothing here implies otherwise.
- No conformance, qualification, certification or acceptance claim for TD 1.1, TD 2.0, the Binding
  Registry or any OAIF row; OAIF remains review-only.
- No TD 2.0 draft-content assertions: the FPWD is cited for status and date only; its specifics are
  UNVERIFIED here, per issue #355's non-goals.
- No catalog row was added, changed or admitted; the frozen byte surface is untouched; the W6
  tracker's owner-admission proposal stands as the only admission channel.
- No reviewer, approver or signer identity is named or implied anywhere in this record.