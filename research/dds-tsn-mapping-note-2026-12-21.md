# DDS-TSN mapping note (DRAFT) — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **draft mapping note**, authored 2026-12-21 in branch `gap/issue-356-dds-tsn-opcua-fx`
at `9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main). Filed as OAIF issue #356
("Contract-to-network binding standards: DDS-TSN mapping note + OPC UA FX tracking"), gap-study
finding AB-07. This note is a **DRAFT**; admission of any catalog row or crosswalk entry is an
**owner-gated act**. No catalog row was added, changed or admitted here; `bindings/catalog.json`
and `governance/baseline-4.0.0.json` are untouched by this note's content commit.

## Naming correction (recorded per DoD)

**"DDS-TOPS" does not exist.** The verified industry survey
(`inputs/industry-sdv-stack-survey-2026-12-21.md` of the 2026-12-21 gap study) lists "DDS-TOPS"
under its NON-CLAIMS section ("not found; the real OMG artefact is DDS-TSN") and its Layer 1
entry records the real artefact: **DDS-TSN v1.0 (2023)**, an OMG artefact that maps DDS onto
IEEE 802.1 TSN. "DDS-TOPS" must never be cited. Edition details beyond "v1.0 (2023)" are
UNVERIFIED: the licensed DDS-TSN specification text was not read for this note, and no claim is
made about its contents.

## Probe reproduction (AB-07, at this branch's base)

Method: count of term in `json.dumps(catalog)` over `bindings/catalog.json` (120 entries),
positive controls in the same block. The issue body measured at `6724cbac`; this note re-measured
at its base `9540a155` and the zero-hits and control counts are identical.

| Probe | Hits | Note |
| --- | --- | --- |
| `DDS-TSN` | 0 | the artefact named in the issue is absent from the catalog |
| `DDS-TOPS` | 0 | the non-existent name is absent too, as expected |
| `tsn` (case-insensitive) | 4 | all hits are inside the existing `TSN`/`PTP` rows' measured text; none is a DDS-TSN row |
| `802.1AS` / `1588` | 4 / 4 | the timing row exists separately |
| `DDS` (positive control) | 9 | issue body's recorded control |
| `OPC UA` (positive control) | 1 | issue body's recorded control |
| `container` (positive control) | 7 | issue body's recorded control |

Re-measurement command (from the repository root, at the pinned revision):

```
python -c "import json,io;blob=json.dumps(json.load(io.open('bindings/catalog.json',encoding='utf-8')));print({t:blob.count(t) for t in ['DDS-TSN','DDS-TOPS']});print({t:blob.lower().count(t) for t in ['tsn','802.1as','1588','dds','opc ua','container']})"
```

The positive controls returning non-zero prove the probe reads real catalog text; `DDS-TSN`
returning zero proves the mapping space is unmapped, not that the probe is vacuous.

## Existing catalog rows and crosswalk anchors (at `9540a155`)

- `DDS` row (`bindings/catalog.json:789`, "OMG DDS / DDS-XTypes / RTPS", `EXECUTABLE_SLICE`):
  scope is one typed uint32 sample published/taken by a CycloneDDS writer/reader on domain 0;
  "no QoS policy, partition, discovery or RTPS wire-format inspection".
- `TSN` row (`bindings/catalog.json:613`, "IEEE 802.1 Time-Sensitive Networking",
  `EXECUTABLE_SLICE`): pinned scapy 802.1Q/802.1AB frame model. Its own scope text records that
  the pinned model offers no layer or field for 802.1Qav/Qcb/Qcg/Qci/Qbu/Qat — no queue, gating,
  reservation, preemption or replication structure — and that "no time-critical semantic is
  claimed for the encoded priority value".
- `PTP` row (`bindings/catalog.json:630`, "IEEE 1588 PTP and 802.1AS", `EXECUTABLE_SLICE`):
  PTPv2 Sync/Follow Up/Announce encode-dissect; "no clock domain, grandmaster election, servo
  behaviour, hardware or software timestamping … is exercised".
- Crosswalk `specification/references.md`: `:22` OMG DDS (`NOT_VERIFIED`), `:23` OMG DDS-XTypes
  (`NOT_VERIFIED`). There is **no DDS-TSN entry**, and no TSN or 1588/802.1AS crosswalk entry
  (grep for `tsn|time-sensitive|1588` in that file returns only the ISO/IEC/IEEE 42010 row).

So the contract-to-network *binding* space between the DDS family rows and the TSN/PTP family
rows is unmapped — the three rows exist, but nothing binds contract QoS facets to network
profile facets. That is AB-07.

## What a future DDS-TSN mapping row would cover (DRAFT outline — owner-gated)

This section drafts the *shape* of a mapping, at survey-anchor level only. Every specific
mapping below is a proposal skeleton, not a specification-derived correspondence; clause-level
content is UNVERIFIED because the licensed edition was not read.

1. **QoS-policy-to-profile facet correspondence.** A DDS-TSN row would state how OAIF contract
   facets map onto the concepts a DDS-TSN mapping handles: the survey anchor is only "maps DDS
   onto IEEE 802.1 TSN" (v1.0, 2023). The OAIF-side vocabulary today is the timing facet
   (`class`/`deadline_ns`/`freshness_ns`/`jitter_ns`/`period_ns`/`miss-response`, with
   OAIF2-013 recording "measurement pending") and GSDV-16's recorded gap: profiles carry
   trust/safety facets but **no measured QoS facet vocabulary**
   (`research/global-sdv-coverage-2026-12-18/dispositions.md:531`,
   `RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED]`). A mapping row would therefore
   be honest only as `PLANNED_NOT_TESTED` until a QoS facet vocabulary exists and a licensed
   DDS-TSN edition is on file with a recorded rights position.
2. **Timing-domain semantics via the existing PTP row.** Clock-domain obligations would anchor on
   the `PTP` row (`:630`) rather than duplicate it; GSDV-06 (clock domains/timestamps) is
   `RECORDED_REFINE_EXISTING[PHYSICAL_HARDWARE_REQUIRED]` (`research/global-sdv-coverage-2026-12-18/dispositions.md:521`) — the timing
   facet has a clock id/kind but no epoch, resolution, uncertainty or holdover field. A mapping
   row inherits that ceiling.
3. **Evidence-basis honesty.** Any admitted row starts from the repository's actual state: every
   executable slice is a single read-only uint32 observation and "real-time guarantees are
   unimplemented" (`bindings/README.md`). A DDS-TSN row would carry that limitation verbatim in
   its scope text; no timing, determinism or QoS performance claim rides on it.
4. **Deferred-obligation cross-links.** GSDV-18 (bus interoperability) and GSDV-19 (TSN) are
   `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;…]`
   (`research/global-sdv-coverage-2026-12-18/dispositions.md:533-534`): GSDV-19 needs licensed IEEE 802.1/802.1AS/1588 editions **and a
   TSN-capable test network** (hardware-dependent; never a simulated pass). GSDV-21 (real-time
   execution) is `RECORDED_REFINE_EXISTING[PHYSICAL_HARDWARE_REQUIRED]` (`research/global-sdv-coverage-2026-12-18/dispositions.md:536`).
   A mapping note cannot close any of these; it only names them.

## Cross-reference to the standards-body tracker (no duplication)

`research/standards-body-alignment-2026-12-21.md` (issue #368, W6) already records **DDS-TSN**
as owner-admission proposal #5 — zero hits at `6724cbac`, crosswalk carries OMG DDS (:22) and OMG
DDS-XTypes (:23) but no DDS-TSN entry. That tracker owns the body-level census; this note owns
the *mapping shape* (what a row would cover) and the AB-07 probe reproduction. Neither file
admits anything; both surfaces remain owner-gated. Per the tracker's refresh procedure, this note
is a dated record pinned to `9540a155` and does not rewrite the tracker's `6724cbac`-pinned
counts.

## What this note does NOT claim

- No catalog row, crosswalk entry or planned row was added, changed or admitted; the frozen
  byte surface is untouched. Admission is owner-gated.
- No claim about the licensed DDS-TSN specification's contents (not read); edition details
  beyond "v1.0 (2023)" are UNVERIFIED.
- No real-time, determinism or QoS performance claim; hardware obligations (GSDV-19/-21) are
  flagged hardware-dependent, never simulated passes.
- No qualification, conformance, certification or acceptance claim anywhere.
- No OMG, IEEE or any standards-body affiliation, membership or endorsement.