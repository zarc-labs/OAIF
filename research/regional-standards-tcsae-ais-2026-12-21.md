# Regional standards legs — China T/CSAE 305-2023 target draft; India AIS/MoRTH citation re-verification — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **research record plus one DRAFT row-proposal**, authored 2026-12-21 in branch
`gap/issue-358-regional-standards` at `6724cbacfdce9e04fba6f257abe58d9b85117a29` (origin/pre-main),
filed as OAIF issue #358. It records two regional-leg assessments (gap report AB-12 and AB-13) with
fresh dated fetch evidence, and drafts a `T/CSAE 305-2023` catalogue row-proposal for owner
admission. No catalogue edit, no slice edit, no status change and no qualification claim is made
here. `bindings/catalog.json` is a frozen byte surface pinned by `governance/baseline-4.0.0.json`;
admission of any row below is owner-only.

## What this record is not

No T/CSAE or MoRTH affiliation. No group-standard or AIS text was read for this record: the scope
sketch in part 3 comes from the survey anchor only, and every fetched page is cited for what its own
bytes say. Nothing here states that a binding works, that the AIS-140 slice is wrong, that either
standard is conformant with anything, or that any licence is cleared. Where a host refused, the
refusal is recorded with its date and URL and says something about this host and this user agent,
nothing about the publisher's archive.

## 1. AB probes at the base revision, with positive controls

Every probe below ran against `bindings/catalog.json` (120 entries at `6724cba`) on 2026-12-21, in
the working tree of this branch, with the commands quoted exactly.

**AB-12 (China leg — `T/CSAE` presence).**

```sh
grep -c "CSAE" bindings/catalog.json     -> 0
grep -c "T/CSAE" bindings/catalog.json   -> 0
```

Positive control, same probe form, same file:

```sh
grep -c "SOME/IP" bindings/catalog.json  -> 6
```

The zero is therefore a measurement, not a broken probe: an interface-spec token that exists in the
file matches, and `CSAE` does not appear anywhere in the register. Region census at the base
revision (Python word-level read of the `regions` arrays): `China` 3 rows, `India` 2 rows, 120
entries total. The three China rows are `GBT-CHARGING`, `CHINA-LTE-V2X` and `OEMIF-CN-PASSENGER-OEM`,
all `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`; none is a group-standard interface-spec target.

**AB-13 (India leg — AIS presence).**

```sh
grep -c "AIS" bindings/catalog.json      -> 7
```

All seven matching lines were read individually. Five belong to the single `INDIA-AIS140` row
(lines 1733, 1734, 1739, 1744, 1745). One (line 1870) is `OEMIF-IN-PASSENGER-OEM`'s qualification
text pointing at "the listed AIS-140 target". One (line 1727) is a substring false positive:
`CAISC` inside the `CHINA-LTE-V2X` scope contains the run `AIS`. A word-level Python extraction of
row `id`/`name` fields returns exactly one row: `INDIA-AIS140`. There is no other AIS row, and at
the base revision no AIS-158 or AIS-169 mention exists anywhere in `specification/`, `research/` or
the register (a re-probe after this record was written finds those tokens only inside this file).

The prescribed repo-wide surface probe from the issue:

```sh
grep -rn -i "AIS\|MoRTH\|India" specification/ research/ bindings/catalog.json   -> 136 lines
```

The India-relevant surfaces among them: the `INDIA-AIS140` and `OEMIF-IN-PASSENGER-OEM` rows;
requirement `OAIF2-058` (`specification/requirements.md:64`, the native AIS-140 packet exercise,
which the row's own scope text confines to pinned-parser behaviour with "no conformity to the Indian
standard ... exercised or implied"); `specification/references.md:78` (regional catalogs in future
mapping scope); and the India rows of the two research inventories.

## 2. The exact row texts at the base revision

Quoted from `bindings/catalog.json` at `6724cba`. All short fields are verbatim; each `scope` field
runs 1.5–4 KB and is quoted at its load-bearing sentences with the truncation marked — the full
bytes are in the catalogue at that revision and were not re-typed here to avoid a transcription
surface.

**`GBT-CHARGING`** — `"name": "China GB/T vehicle charging family"`, `"layer": "charging"`,
`"regions": ["China"]`, `"reference":
"https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=6ECF725CD2BCCA2819082279F6B2E243"`, `"state":
"PLANNED_NOT_TESTED"`, `"evidence_basis": "NO_SLICE_RECORDED"`, `"profile": null`,
`"profile_version": null`, `"qualification": "Pin applicable GB/T editions, rights and qualified
vehicle/EVSE test bench"`, `"qualification_state": "NOT_ASSESSED_BY_REFERENCE_TOOL"`,
`"exercise_kind": null`. Scope opening, verbatim: "No executable OAIF binding qualified in this
candidate. Measured grounds from the wave-4 probe sweep: no reachable artifact carries the GB/T
charging message profiles." [... continues with the measured probe grounds and the 2026-12-20
rights/access note on the GB/T 27930-2023 record page ...]

**`CHINA-LTE-V2X`** — `"name": "GB/T 45315-2025 LTE-V2X information interaction"`, `"layer":
"v2x"`, `"regions": ["China"]`, `"reference":
"https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=DA93D8B41BB17EC99CA5BEE63EBAC504"`, `"state":
"PLANNED_NOT_TESTED"`, `"evidence_basis": "NO_SLICE_RECORDED"`, `"profile": null`,
`"profile_version": null`, `"qualification": "Actual standard edition, rights, message/behavior and
test bench"`, `"qualification_state": "NOT_ASSESSED_BY_REFERENCE_TOOL"`, `"exercise_kind": null`.
Scope opening, verbatim: "No executable OAIF binding qualified in this candidate. Measured grounds
from the wave-4 probe sweep: this row names the message set of GB/T 45315-2025 and no
machine-readable copy of that message set was reachable from the recorded environment." [... continues
with the 404 sweep, the PyPI index scan and the declined repository-authored grammar ...]

**`OEMIF-CN-PASSENGER-OEM`** — `"name": "Chinese OEM interface evaluation surfaces"`, `"layer":
"automotive_model"`, `"regions": ["China", "global"]`, `"reference": "https://www.bydglobal.com/"`,
`"state": "PLANNED_NOT_TESTED"`, `"evidence_basis": "NO_SLICE_RECORDED"`, `"profile": null`,
`"profile_version": null`, `"qualification": "Obtain the account-service contract and message
definitions each member offers to third-party integrators -- starting with BYD, Changan, Chery --
together with the written interoperability permission that covers it, then bind one profile, record
a host exchange and state the edition the run used"`, `"qualification_state":
"NOT_ASSESSED_BY_REFERENCE_TOOL"`, `"exercise_kind": null`. Scope opening, verbatim: "No executable
OAIF binding qualified in this candidate. Member of the OEM interface evaluation family
oaif.oem-interface-evaluation/2026-12-20, record OEMIF-CN-PASSENGER-OEM ..." [... continues ...]

**`INDIA-AIS140`** — `"name": "AIS-140 vehicle tracking / backend interface"`, `"layer":
"vehicle_data"`, `"regions": ["India"]`, `"reference":
"https://morth.gov.in/sites/default/files/ASI/14201910518PMAIS-140_0.pdf"`, `"state":
"EXECUTABLE_SLICE"`, `"evidence_basis": "HOST_BINDING_ONLY"`, `"profile": "ais140_packet_u32"`,
`"profile_version": "4.0.0"`, `"qualification": "Obtain the rights-cleared AIS-140 specification
text and qualify a conformant packet encoder and backend exchange against an approved telematics
device and the official test harness; no device or server approval is implied by this slice."`,
`"qualification_state": "NOT_ASSESSED_BY_REFERENCE_TOOL"`, `"exercise_kind": "NATIVE"`. The scope's
load-bearing sentence, verbatim: "The sentence framing, the field names, the label positions and the
checksum rule are this third-party parser's own published interpretation: the AIS-140 specification
document is not in this repository, no machine-readable national message description is exercised,
and no telematics device, production or approval test, subscriber identity module, short message
service, mobile network, backend server, official test harness or conformity to the Indian standard
is exercised or implied; the ais140-parser pin declares MIT, ships no license file and is test-only".

**`OEMIF-IN-PASSENGER-OEM`** — `"name": "Indian OEM interface evaluation surfaces"`, `"layer":
"automotive_model"`, `"regions": ["India", "global"]`, `"reference": "https://www.mahindra.com/"`,
`"state": "PLANNED_NOT_TESTED"`, `"evidence_basis": "NO_SLICE_RECORDED"`, `"profile": null`,
`"profile_version": null`, `"qualification": "Obtain the tracking and telematics interface editions
each member declares, then record the relation to the listed AIS-140 target -- starting with Ashok
Leyland, Ather, Eicher -- together with the written interoperability permission that covers it, then
bind one profile, record a host exchange and state the edition the run used"`,
`"qualification_state": "NOT_ASSESSED_BY_REFERENCE_TOOL"`, `"exercise_kind": null`. Scope opening,
verbatim: "No executable OAIF binding qualified in this candidate. Member of the OEM interface
evaluation family oaif.oem-interface-evaluation/2026-12-20, record OEMIF-IN-PASSENGER-OEM ..."
[... continues ...]

## 3. China leg — T/CSAE 305-2023 evidence and DRAFT row-proposal

### 3.1 The survey anchor

`industry-sdv-stack-survey-2026-12-21.md`, Layer 6 item 7, quoted: "**China**: China SAE group
standards active — verified example **T/CSAE 305-2023** (vehicle-control OS functional software
architecture & interface specification) — directly interface-spec-oriented; broader Chinese ICV
standards landscape catalogued at newlypossible.org (secondary source)." The survey's non-claims
section does not list T/CSAE 305 among the unverified items, so the designation itself enters this
record as survey-verified; everything below is what this environment could fetch for it on
2026-12-21.

### 3.2 Fetch evidence, 2026-12-21 (UTC times from `date -u`)

Probes used the repository's prescribed form, `curl -sS -o /dev/null -w '%{http_code}
%{content_type} %{size_download}\n' -L --max-time 25 <url>`, plus body reads and one control probe,
because the MoRTH finding of part 4 is exactly why a status code alone proves nothing here.

| # | URL | measured | title / identity | verdict |
| --- | --- | --- | --- | --- |
| C1 | `https://zhishi.sae-china.org/ppt.html?id=5566` | `200 text/html; charset=UTF-8 812334`, exit 0, 2026-12-21 | "CSAE 305-2023 车控操作系统功能软件架构及接口规范 - CSAE知识中心" — China SAE's own knowledge centre; metadata block reads 类型 标准文件, 页数 57, 日期 2023-09-15, 来源 中国汽车工程学会 | **CONFIRMED** (near-primary record page; full text gated behind "继续浏览完整版", not read) |
| C2 | `http://csae.sae-china.org/portal/detail?detailType=project&id=ed9109710dd5c8c3ee561f6cf61441c0` | `200 text/html; charset=utf-8 2012`, exit 0, 2026-12-21 | "中国汽车工程学会标准信息平台" — the society's standards platform, a Vue SPA shell; document content renders client-side | **REFUSED** (body not served to this client; see C2a) |
| C2a | `https://csae.sae-china.org/js/app.1795097864781.js` (the shell's own bundle) | no status — `curl: (28)` timeout after the 20 s bound | n/a | **REFUSED** (transfer failed; no status exists) |
| C3 | `https://m.antpedia.com/standard/1890880399-9.html` | `200 text/html; charset=UTF-8 14960`, exit 0, 2026-12-21 | "T/CSAE 305-2023 车控操作系统功能软件架构及接口规范 发布历史" — secondary aggregator record | **CONFIRMED as a secondary record only** (see 3.3) |
| C4 | `https://www.ttbz.org.cn/` (national group-standard platform) | `504 15781` under the prescribed command **and** under a browser user agent, 2026-12-21 | WAF block page: "您的访问请求可能对网站造成安全威胁，请求已被阻断" | **REFUSED** (bot wall; repo token `BOT_BLOCKED`) |

Clock honesty: `date -u` printed `2026-12-21T12:56:00Z` immediately after C4 and
`2026-12-21T12:56:41Z` immediately before the part-4 probes; per-probe minutes were not separately
captured for C1–C3, so those rows carry the date only.

Control probe for C1, run in the same block: the same URL with a fabricated identifier
`?id=999999999` answered `200` with **335 bytes and no `<title>`**, against the real page's 812334
bytes and titled identity. The knowledge centre is therefore not a soft-200 catch-all of the MoRTH
kind, and C1's 200 carries document identity.

### 3.3 What the fetched bytes say, and what they do not

From C1 (near-primary, China SAE knowledge centre): the society publishes a standard-document entry
designated **CSAE 305-2023** (the society's display style for the group standard), titled 车控操作
系统功能软件架构及接口规范, 57 pages, dated **2023-09-15**, source 中国汽车工程学会. The full text is
behind a "continue to full version" gate; **the standard text was not read**.

From C3 (secondary aggregator, quoted as secondary and used for nothing load-bearing): the record
carries the English title "Architecture and interface specification of functional software for
vehicle-control operating system", a publication and implementation date of 2023-09-15, ICS 43.020
(road vehicles — general), and a scope statement describing the overall architecture of the
vehicle-control OS functional software for intelligent connected vehicles and the configuration,
loading and data-exchange interfaces it offers application software for driving-automation
functions. This text was **not** used in the row-proposal below, which stays on the survey anchor as
the issue guidance directs.

Search-engine snippets (LinkedIn profile listing "中国汽车工程学会 团体标准 T/CSAE 305-2023, Sep
2023"; a Tsinghua Suzhou institute news item on the standard's approval) were seen but are snippet
evidence only and are not counted as fetches.

**Edition honesty:** this record saw the designation `T/CSAE 305-2023` / `CSAE 305-2023` with a
2023 date from a near-primary source. No edition, revision or amendment beyond that designation was
seen anywhere, and none is asserted.

### 3.4 DRAFT row-proposal for owner admission — not admitted, not in the catalogue

The sketch below is **DRAFT**. It exists so an owner can admit it or redraft it; nothing in it has
been written into `bindings/catalog.json`, and its `reference` is the measured near-primary page
C1, not the standard text (which no row may cite until the rights-cleared text is held). Layer and
id are proposals; the catalogue's `layer` field is free text and the observed vocabulary includes
`automotive_model`, `component`, `distributed` and `vehicle_data`.

```json
{
  "id": "CHINA-TCSAE-305",
  "name": "T/CSAE 305-2023 vehicle-control OS functional software architecture and interface specification",
  "layer": "automotive_model",
  "regions": ["China"],
  "reference": "https://zhishi.sae-china.org/ppt.html?id=5566",
  "state": "PLANNED_NOT_TESTED",
  "evidence_basis": "NO_SLICE_RECORDED",
  "profile": null,
  "profile_version": null,
  "scope": "DRAFT. No executable OAIF binding qualified in this candidate. Scope from the survey anchor (industry-sdv-stack-survey-2026-12-21, Layer 6 item 7) only: China SAE group standards active; T/CSAE 305-2023 is the survey's verified example, a vehicle-control OS functional software architecture and interface specification, directly interface-spec-oriented. The standard text was not read for this row: no message tables, no interface definitions and no edition beyond the -2023 designation were obtained. Measured 2026-12-21: the cited China SAE knowledge-centre record page answered http 200 with the standard's identity, 57 pages, date 2023-09-15, source China SAE; the national group-standard platform refused this environment (http 504 under two user agents). A future row must state that its grammar or profile is transcribed from a rights-cleared, edition-identified copy held under an explicit redistribution right, and that no vehicle-control, driving-automation, conformance or homologation exercise is implied until a slice is built and tested.",
  "qualification": "Obtain the rights-cleared T/CSAE 305-2023 text, pin the edition, and qualify any transcribed interface description against it before a slice is recorded",
  "qualification_state": "NOT_ASSESSED_BY_REFERENCE_TOOL",
  "exercise_kind": null
}
```

## 4. India leg — the MoRTH caveat, re-verified 2026-12-21

### 4.1 The caveat, stated precisely

`research/reference-audit-2026-12-20.md` measured, with the prescribed command and a control probe,
that `https://morth.gov.in/AIS-140` and an impossible PDF path
(`.../ASI/definitely-not-a-real-file-9182734.pdf`) both answered `200 text/html 40934` — the same
40934-byte document MoRTH answers the catalogue's AIS-140 citation with. The audit's words (lines
45–48): "MoRTH answers a path that cannot exist with the same 40934-byte HTML document it answers
the AIS-140 citation with, which is why `INDIA-AIS140` is classified as a 200 that does not serve
the document rather than as a passing reference." Its census row (line 190) classifies the row's
`reference` as `SOFT_200_NOT_THE_DOCUMENT`, "unresolved - the host answers every path with the same
40934-byte home page, so the PDF is not being served; no alternative official host was verified".
The declined-corrections section (lines 237–241) records that no alternative official host was
found by the probes run that day (`jcivehs.icat.org.in` failed at connection level, curl exit 6;
`sarathi.parivahan.gov.in` failed with exit 56), so the reference was left alone rather than
replaced by a guess.

### 4.2 Re-verification, 2026-12-21 (UTC times from `date -u`)

The prescribed command was re-run on the citation and both audit controls at ~12:56 UTC (session
clock read `2026-12-21T12:56:41Z` immediately after the trio), and the two bodies were hashed:

| probe | measured |
| --- | --- |
| cited PDF `https://morth.gov.in/sites/default/files/ASI/14201910518PMAIS-140_0.pdf` | `200 text/html; charset=UTF-8 40934`, exit 0 |
| audit control `.../ASI/definitely-not-a-real-file-9182734.pdf` | `200 text/html; charset=UTF-8 40934`, exit 0 |
| audit control `https://morth.gov.in/AIS-140` | `200 text/html; charset=UTF-8 40934`, exit 0 |

The cited-PDF body and the impossible-control body are **byte-identical**: both SHA-256
`cc2c84b92a500522f00300dd4792da0eaee1ca25abe4daeacfd580baaeb46662`. The body's `<title>` is
"Ministry of Road Transport & Highways, Government Of India"; it contains zero `AIS` occurrences
and zero `.pdf` links. The 2026-12-20 measurement is reproduced exactly, now with hash-level
identity rather than size agreement alone.

### 4.3 Per-citation verdicts, with URL and access date

All rows fetched 2026-12-21 UTC with the prescribed command unless stated. Verdict vocabulary:
CONFIRMED / CORRECTED / REFUSED / STILL-UNVERIFIED, with the audit's own tokens kept alongside
where they apply. Session clock read `2026-12-21T12:57:06Z` immediately after the alternate-PDF and
Parivahan probes and `2026-12-21T12:57:22Z` immediately after the iCAT/Sarathi probes.

| citation | verdict | evidence |
| --- | --- | --- |
| `https://morth.gov.in/sites/default/files/ASI/14201910518PMAIS-140_0.pdf` (the register's `INDIA-AIS140` reference) | **CONFIRMED** — the audit's caveat stands exactly as recorded (`SOFT_200_NOT_THE_DOCUMENT`); the citation does not serve the document | 200/40934 byte-identical to the impossible control (SHA-256 above); body is the MoRTH home page |
| `https://morth.gov.in/sites/default/files/Finalized_Draft_AIS_140_regarding_Intelligent_Transportation_Systems_.pdf` (an alternate path surfaced by search, not by the register) | **REFUSED** — same catch-all; no document served (`SOFT_200_NOT_THE_DOCUMENT`) | `200 text/html; charset=UTF-8 40934`, ~12:57 UTC |
| `https://brvlts.parivahan.gov.in/` (Parivahan, MoRTH's own portal family) | **CONFIRMED** as an official MoRTH-family entry point that names AIS-140 — **not** the specification document (`PUBLISHER_ENTRY_POINT` class) | `200 text/html; charset=utf-8 35834`, title "VLT & EAS"; body reads "Vehicle Location Tracking & Emergency Alert System (AIS 140 Certified Solution)"; no specification text, no PDF links |
| `https://jcivehs.icat.org.in/`, `https://icat.org.in/`, `https://www.icat.org.in/` | **REFUSED** — unreachable at connection level (`UNREACHABLE_FROM_ENV`, curl exit 6, DNS) | reproduced from the 2026-12-20 audit, ~12:57 UTC |
| `https://sarathi.parivahan.gov.in/` | **REFUSED** — connection reset (`UNREACHABLE_FROM_ENV`, curl exit 56) | reproduced from the 2026-12-20 audit, ~12:57 UTC |
| `https://www.araiindia.com/downloads/ais-downloads` (ARAI, the CMVR testing agency's AIS downloads page) | **CONFIRMED** as a genuine near-primary entry point; the AIS list it advertises renders client-side, so **no AIS-140 document URL was retrieved from it** (`STILL-UNVERIFIED` as a document source) | `200 text/html; charset=UTF-8 249545`, title "Automotive Industry Standards (AIS) – Official Downloads \| ARAI"; static bytes carry no AIS list |
| AIS-158 (any source) | **STILL-UNVERIFIED** — no primary MoRTH source found; secondary traces only (a Scribd document snippet describing type approval of modular hydraulic trailers; an aggregator snippet citing a 2019 draft). Not asserted. Note in passing: the traces describe a vehicle-construction standard, not an interface specification, so it would not serve an OAIF regional leg even if verified | search surface only; nothing fetched as primary |
| AIS-169 (any source) | **STILL-UNVERIFIED** — no primary MoRTH source found; secondary traces only (a Scribd snippet and a 2021 draft-amendment snippet describing provisions for adapted vehicles used by persons with disability). Not asserted. Same passing note: vehicle-construction/accessibility subject, not interface-spec oriented | search surface only; nothing fetched as primary |

**Verdict counts.** India rows of this part: CONFIRMED 3 (cited-PDF caveat reproduced; Parivahan
VLT portal; ARAI downloads page as an entry point), CORRECTED 0, REFUSED 5 (alternate MoRTH PDF
path; the three iCAT hosts counted individually; Sarathi), STILL-UNVERIFIED 2 (AIS-158, AIS-169).
China rows of part 3: CONFIRMED 2 (C1 near-primary; C3 secondary record), REFUSED 3 (C2 portal body,
C2a bundle transfer, C4 national platform), with the standard text itself STILL-UNVERIFIED (not
read).

### 4.4 Is the repo's existing evidence sound? Yes.

The audit's MoRTH caveat was precise, its control-probe discipline was the right discipline, and
this pass reproduces it with stronger evidence (byte identity, not size agreement). No correction
to `research/reference-audit-2026-12-20.md` or to the register is owed on the strength of this
re-verification. Two honest observations, neither a defect claim:

1. The finding is **citation provenance, not slice invalidity**. The `INDIA-AIS140` row's own scope
   text already states that the specification document is not in the repository and that no
   conformity is exercised or implied; the row's `qualification` field already names the
   rights-cleared text as the next action. The slice's evidence basis is `HOST_BINDING_ONLY`, and
   nothing measured here changes that.
2. The register's `reference` field for `INDIA-AIS140` still points at the catch-all URL. That is
   the audit's recorded "unresolved" state, reproduced; fixing it requires a verified official
   document host or a rights-cleared text, which this environment did not obtain. Editing the
   frozen surface is not available to this record by construction.

The survey's do-not-assert marker on AIS 158 / AIS 169 stands unchanged: both remain
STILL-UNVERIFIED here, and the secondary traces this pass happened to see describe vehicle-
construction subject matter that would not serve an interface-spec leg regardless.

## 5. Repository-state note

This record adds one new tracked file (`research/regional-standards-tcsae-ais-2026-12-21.md`).
`governance/baseline-4.0.0.json` pins a sha256 per tracked file and is republished by a governance
step after a research tranche lands (the established pattern: a research commit followed by a
"governance: republish the freeze manifest" commit). This record's branch does not and must not
edit that manifest; until the orchestrator's republish settles this tranche, the freeze record and
the tracked census differ by exactly this one file, and `tests/test_baseline.py`'s frozen-inventory
check reports that difference by design.

## 6. Commands run for this record

```sh
grep -c "CSAE" bindings/catalog.json                      # -> 0
grep -c "T/CSAE" bindings/catalog.json                    # -> 0
grep -c "SOME/IP" bindings/catalog.json                   # -> 6  (positive control)
grep -c "AIS" bindings/catalog.json                       # -> 7  (rows read individually; see part 1)
grep -rn -i "AIS\|MoRTH\|India" specification/ research/ bindings/catalog.json | wc -l   # -> 136
curl -sS -o /dev/null -w '%{http_code} %{content_type} %{size_download}\n' -L --max-time 25 <url>
#   run on every URL in parts 3 and 4, plus the two control probes and the body reads named there
sha256sum morth-cited.html morth-control.html             # -> identical, cc2c84b9...
python -X utf8 -c "<region census and AIS row extraction>"  # -> China 3, India 2, 120 entries; one AIS row
```

Fetched bodies were kept outside the repository, in the session scratch directory, deliberately:
the frozen candidate tree changes only in the files this finding owns.