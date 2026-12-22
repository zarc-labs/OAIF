# Reference provenance survey — measured 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **measurement record**, authored 2026-12-21 in branch `gap/issue-370-reference-provenance`
at `6724cba` plus this branch's own additions, for OAIF issue #370 ("Reference provenance — verify
the 32 NOT_VERIFIED editions in specification/references.md"). This file is a measurement record,
not a qualification: nothing here says a binding works, an implementation is conformant, or a
licence has been cleared. It says which cited entry points were read, what edition each names,
which refused this environment, and which questions could not be answered at all.
`specification/references.md` was deliberately left byte-identical — see "Upgrades considered and
declined" below.

## How this was measured

Access date 2026-12-21, one host, no proxy. Four passes:

```sh
# pass 1 - the prescribed census command, once per cited URL, no retry
curl -sS -o /dev/null -w '%{http_code}' -L --max-time 25 <url>

# pass 2 - attribution pass for the 403s: the same URLs under a browser user agent
curl -sS -o <body> -L --max-time 25 -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36' -w '%{http_code}\t%{url_effective}' <url>

# pass 3 - publisher release catalogues (unauthenticated public reads)
curl -sS --max-time 20 https://api.github.com/repos/<owner>/<repo>/releases/latest
curl -sS --max-time 20 https://api.github.com/repos/<owner>/<repo>/tags?per_page=30
# where the API rate-limited, the publisher's own releases HTML page was read instead
curl -sS -o <body> -L --max-time 25 -A '<browser UA>' https://github.com/<owner>/<repo>/releases

# pass 4 - the ISO rows: catalogue probes, the page-fetch tool, archive snapshots,
#          and the secondary hosts named below
curl -sS -o /dev/null -w '%{http_code}' -L --max-time 25 https://www.iso.org/standard/<id>.html
curl -sS -o <body> -L --max-time 45 -A '<browser UA>' https://web.archive.org/web/2026/<iso url>
```

Pass 1 covered the 31 cited URLs of the 32 rows (the five ISO rows cite no URL at all — the file
says so in the rows themselves). Result: 27 rows at 200, 4 at 403 (`omg.org/spec/DDS/`,
`omg.org/spec/DDS-XTypes/`, `omg.org/reqif/` behind a Cloudflare wall, and `soafee.io`). Pass 2
turned all four 403s into 200s with readable titles under the browser user agent, so those are bot
walls, not dead references. Pass 3 read the release catalogues of the projects behind the rows; the
unauthenticated API rate limit was hit once (WebAssembly/WASI), attributed by falling back to the
publisher's own releases page, which answered 200.

The scratch scripts, TSV files, fetched bodies and catalogue responses that produced this document
(`urls.tsv`, `census1.tsv`, `body_*.html`, `browser_*.html`, `gh_catalog.txt`, `wb_*.html`,
`wasi_releases.html`) live outside the repository in a scratch directory named oaif-370/ (host root removed 2026-12-23 under N1), deliberately,
so that the frozen candidate tree changes only in the file this finding owns.

**Correction on 2026-12-22:** that directory no longer exists on the machine where it was written, so the sentence above
is a record of where the fetched bodies were written and not a route to retrieve them; no mirror is
declared anywhere and none is claimed here. The rows of this register therefore carry their cited entry
points and verdicts, but the captured HTML that distinguished `VERIFIED-EDITION` from the weaker verdicts
cannot be re-read by a later reviewer, at this revision or any future one. Re-verification means fetching
the named publisher pages again and re-applying the vocabulary below.

## Verdict vocabulary

* `VERIFIED-EDITION` — a concrete edition/version+status for the row's technology was read on
  2026-12-21 from the cited entry point itself, or from the same publisher's own release or
  specification catalogue for that technology, and no measured source contradicts it.
* `PARTIAL` — version-like tokens or release lines were located, but the cited entry point names no
  edition itself, or two publisher sources disagree (a documentation build against a release
  catalogue), or the token found is a beta/alpha/family member rather than the row's edition.
* `STILL-UNVERIFIED` — public sources answered but name no edition for the row's technology: a
  rolling portal, a family page, a design article, or a project that publishes no releases.
* `REFUSED-BEHIND-LICENCE` — the primary catalogue refused this environment (measured HTTP 403 or a
  tool refusal) and the edition is readable only from the licence-gated text. A refusal is recorded
  as such; it is never a statement that a document does not exist.

## Count reconciliation

`grep -c NOT_VERIFIED specification/references.md` printed **33**: 32 table data rows plus one
prose occurrence in the "How the edition field is earned" paragraph. The issue's 32 is the
data-row count, and the structural read confirms it: 46 pipe-lines = 1 header + 1 separator + 44
data rows, of which 12 already carry a provenance token (`(url)` or `(catalogue 2026-12-20)`) and
32 carry `NOT_VERIFIED`. The measured number matches the issue.

## Census: the 32 NOT_VERIFIED rows

One row per `NOT_VERIFIED` data row of `specification/references.md`, in file order. `line` is the
line of the committed file at the base commit. Every reading below was fetched on 2026-12-21; the
source column names what was read, not what was remembered.

| line | reference | verdict | edition / version / status read | source(s) consulted | measured reason where not verified |
| --- | --- | --- | --- | --- | --- |
| 14 | IFEX | VERIFIED-EDITION | specification 1.5 | https://github.com/COVESA/ifex releases: latest `spec_v1.5` "JSON schema for spec_v1.5" (2025-02-12); tags `spec_v1.5`, `spec_v1.4`, `spec_v1.3` | the cited documentation site (covesa.github.io/ifex/specification/) names no edition; "1.4" on it appears only in namespace-versioning prose examples |
| 15 | COVESA VSS | VERIFIED-EDITION | 6.1 | cited site: "Latest Released Version: 6.1"; https://api.github.com/repos/COVESA/vehicle_signal_specification/releases/latest → `v6.1` (2026-09-17) | — |
| 16 | COVESA uServices | STILL-UNVERIFIED | none | cited GitHub repo: releases/latest → 404, tags → empty; the repo page names no edition | the project publishes no release or tag |
| 17 | AUTOSAR | VERIFIED-EDITION | R26-11 (Classic and Adaptive) | https://www.autosar.org/standards/classic-platform/ : "Current Release AUTOSAR Classic Release R26-11"; https://www.autosar.org/standards/adaptive-platform/ : "Current Release … AUTOSAR Adaptive Release R26-11" | the cited portal (autosar.org/standards/) names no edition; exploitation is partnership-gated and the pages carry an "informational only" notice |
| 18 | Eclipse Automotive API Framework | STILL-UNVERIFIED | none | project page names no version; downloads tab: "This project has not provided download information." | the project publishes no download information |
| 19 | Eclipse S-CORE | VERIFIED-EDITION | 1.0, shipped 2026-12-15 | cited entry point: "Eclipse Safe Open Vehicle Core S-CORE 1.0 is shipped Dec 15, 2026"; "Latest S-CORE News December 15, 2026 Eclipse S-CORE 1.0 is here"; corroborated by eclipse-score/reference_integration `v1.0.0` "v1.0" (2026-12-15) | the org's `score` repository's latest release is `v0.8.0` (2026-12-11), measured; the 1.0 milestone is announced on the project page and tagged in `reference_integration` |
| 20 | Eclipse uProtocol | PARTIAL | tags only: `v1.5.8` latest non-alpha; current line `v1.6.0-alpha.7`; no release object | cited homepage names no edition; https://api.github.com/repos/eclipse-uprotocol/up-spec/tags → `v1.6.0-alpha.7`…`alpha.2`, `v1.5.8`, `v1.5.7`, `v1.5.6`, `v1.4.0`, `uprotocol-core-api-1.5.8`; releases/latest → 404 | the spec repository publishes tags but no GitHub release |
| 22 | OMG DDS | VERIFIED-EDITION | 1.4, formal, March 2015 | cited entry point under a browser user agent: "About the Data Distribution Service Specification Version 1.4", "Publication Date: March 2015", formal table row "1.4 March 2015 https://www.omg.org/spec/DDS/1.4" | the prescribed command gets a Cloudflare 403; the browser fetch reads the specification's own page |
| 23 | OMG DDS-XTypes | PARTIAL | current document 1.4 Beta1 (August 2026); latest formal edition listed 1.3 (February 2020) | cited entry point under a browser user agent: "About the DDS Extensible Type and Serialization Framework Specification Version 1.4 beta", "Publication Date: August 2026", table rows "1.4 beta August 2026 …/1.4/Beta1", "1.3 February 2020", "1.2 September 2017" | the page's own current document is a beta; no formal 1.4 is claimed by the page |
| 25 | ROS 2 actions | STILL-UNVERIFIED | none | cited design article (design.ros2.org/articles/actions.html) carries no version or release token | a design article, not a release-bearing document |
| 26 | OPC UA Companion Specifications | STILL-UNVERIFIED | none | cited family page names no single edition; it points to the "OPC UA Document List to see all OPC UA core and OPC UA companion specifications" | a family page; the version-like tokens on it are WordPress/jQuery plugin versions, which are false positives |
| 27 | ASAM | STILL-UNVERIFIED | none | cited standards portal; its own description: "ASAM standards span a wide range of use cases in automotive development, test, and validation." | "a standards portal, not one document"; the portal names no edition |
| 28 | OpenAPI / AsyncAPI | PARTIAL | OpenAPI: cited page lists specification versions v3.2.1, v3.2.0, v3.1.2, v3.1.1, v3.1.0, v3.0.4…v3.0.0 (newest listed v3.2.1), no single edition; AsyncAPI: cited docs link targets `/docs/reference/specification/v3.0.0-explorer` while https://api.github.com/repos/asyncapi/spec/releases/latest → `v3.1.0` (2026-01-31) | cited pages + the AsyncAPI release catalogue | the OpenAPI page lists a version lineup rather than one edition; the AsyncAPI docs link targets 3.0.0 while the catalogue names 3.1.0 |
| 29 | Protobuf / Buf | PARTIAL | protobuf.dev navigation names the "2023 Language Specification" and the "2024 Language Specification" (protocol editions); tool releases: protocolbuffers/protobuf `v37.1` (2026-12-18), bufbuild/buf `v1.76.0` (2026-12-03) | cited sites + the two release catalogues | buf's cited docs name no version ("buf registry sdk version" is a navigation link title); the protocol editions are not the tool editions |
| 31 | W3C WoT Thing Description | VERIFIED-EDITION | Thing Description 1.1, W3C Recommendation 2023-12-05 | cited entry point: "Web of Things (WoT) Thing Description 1.1", `publishISODate` "2023-12-05T00:00:00.000Z", "W3C Recommendation 05 December 2023" | — |
| 32 | JASPAR Yoriito | VERIFIED-EDITION | 0.2.0 | cited site links https://github.com/yoriito/yoriito ("Go to repository"); its latest release `v0.2.0` "Release 0.2.0" (2026-10-26) | the cited site itself names no edition |
| 33 | Android Automotive | VERIFIED-EDITION | Android 17 | cited page: "Launch a prebuilt Android 17 dual-VM cloud workstation…"; releases page: "In Android 17 and higher, annual Q2 releases serve as the production baseline for AAOS", manifest branch `android17-qpr2-release`, "Android Automotive 26Q2 Annual Q2 production baseline (Android 17)" | — |
| 34 | SOAFEE | STILL-UNVERIFIED | none | browser-user-agent homepage (200) carries no version, release or edition token | a working-group homepage; the specification pages are a client-side application this environment could not read |
| 35 | ONNX IR | PARTIAL | cited page titled "ONNX 1.25.0 documentation" (a docs build) while https://api.github.com/repos/onnx/onnx/releases/latest → `v1.24.0` (2026-12-18) | cited page + the ONNX release catalogue | the documentation build is ahead of the release line, so no single edition is confirmed |
| 36 | SYCL | VERIFIED-EDITION | SYCL 2020, revision 13 (November 6, 2026) | cited registry: "The SYCL 2020 specification is the latest specification. SYCL 2020 Specification revision 13 ( HTML ) ( PDF ) (November 6, 2026)" | — |
| 37 | Arrow / DLPack | PARTIAL | Arrow: cited page "Arrow Columnar Format — Apache Arrow v26.0.1" while apache/arrow latest release `apache-arrow-27.0.0` (2026-12-21); DLPack: cited page "DLPack 0.6.0 documentation" while dmlc/dlpack latest release `v1.4` (2026-11-04) | cited pages + the two release catalogues | both cited documentation builds lag the publishers' release catalogues |
| 38 | CloudEvents | VERIFIED-EDITION | 1.0.2 | cited page: "CloudEvents 1.0.2 release On February 5, 2022 the CloudEvents project released v1.0.2 of its specifications."; cloudevents/spec latest release `ce@v1.0.2` (2022-02-06) | — |
| 39 | WIT component model | PARTIAL | cited page: "The current stable release of WASI is WASI 0.3.2" (linking tag `v0.3.2`) while the WebAssembly/WASI releases page marks `v0.3.3` Latest (measured 2026-12-21) | cited page + the publisher's releases page | the cited page lags the release line |
| 41 | MCP | VERIFIED-EDITION | revision 2026-07-28 | cited entry point redirects to `/docs/2026-07-28/getting-started/intro` and the version selector reads "Version 2026-07-28 (latest)"; modelcontextprotocol/modelcontextprotocol latest release `2026-07-28` (2026-07-28) | — |
| 43 | NIST AI RMF | VERIFIED-EDITION | 1.0 | cited page: "published the voluntary Artificial Intelligence Risk Management Framework (AI RMF 1.0, or Framework 1.0) in early 2023"; "Download the AI RMF 1.0" | — |
| 44 | OMG ReqIF | VERIFIED-EDITION | 1.2, formal, July 2016 | the cited portal (omg.org/reqif/) names no edition; the publisher's specification page omg.org/spec/ReqIF/ under a browser user agent: "About the Requirements Interchange Format Specification Version 1.2", "Publication Date: July 2016", table row "1.2 July 2016" | the edition was read from the publisher's specification page, not the cited portal |
| 45 | Backstage catalog / Pact | PARTIAL | Backstage: cited page version selector "Stable (v1.58.0)"; Pact: cited docs name no version and pact-foundation/pact-specification publishes no releases (empty list) | cited pages + the Pact specification repository | the row covers two technologies; only the Backstage half carries a concrete edition |
| 48 | ISO 26262 | REFUSED-BEHIND-LICENCE | none read | see "The five ISO rows" below | the ISO catalogue refused this environment; the text is licence-gated |
| 49 | ISO 21448 | REFUSED-BEHIND-LICENCE | none read | see below | as above |
| 50 | ISO/SAE 21434 | REFUSED-BEHIND-LICENCE | none read | see below | as above |
| 51 | ISO 24089 | REFUSED-BEHIND-LICENCE | none read | see below | as above |
| 52 | ISO/PAS 8800 | REFUSED-BEHIND-LICENCE | none read | see below | as above |

Counts over the census table, derived from the rows above: `VERIFIED-EDITION` 13, `PARTIAL` 8,
`STILL-UNVERIFIED` 6, `REFUSED-BEHIND-LICENCE` 5. Total 32.

## The five ISO rows

`specification/references.md` cites no URL for any of the five (ISO 26262, ISO 21448, ISO/SAE 21434,
ISO 24089, ISO/PAS 8800); the rows say so themselves. What was measured for them on 2026-12-21:

* Prescribed command against candidate ISO catalogue pages (page identities located via web search
  and not independently confirmed): `iso.org/standard/68383.html` (ISO 26262-1),
  `iso.org/publication/PUB200262.html` (the ISO 26262 series), `iso.org/standard/77490.html`
  (ISO 21448), `iso.org/standard/70918.html` (ISO/SAE 21434), `iso.org/standard/77796.html`
  (ISO 24089), `iso.org/standard/83303.html` (ISO/PAS 8800) — **all six measured 403**.
* Control: the page-fetch tool returned 403 for `iso.org/standard/77520.html`, a page whose edition
  is already catalogue-verified in the file — the host refuses this environment regardless of page.
* Neighbour precedent: `research/reference-audit-2026-12-20.md` measured `iso.org/` and four further
  paths 403 under both the prescribed command and a browser user agent.
* `web.archive.org`: the 2026-11-20 snapshot of `68383.html` itself serves a Cloudflare
  "Just a moment..." interstitial; the other four snapshot fetches returned 429 (rate-limited). The
  availability API timed out earlier in the session. Recorded as measurement limits, not as dead
  documents.
* ANSI webstore (for ISO 26262): 403 with a Cloudflare "Just a moment..." interstitial body.
* `standards.iteh.ai` (for ISO/SAE 21434): 200 but the body is "Please enable JavaScript to continue
  using this application" — JavaScript-gated, unusable as a read.
* SAE International (for ISO/SAE 21434): 200 but the body is the generic SAE homepage shell (15948
  bytes, "SAE International | Advancing mobility knowledge and solutions"), with no standard-specific
  content.
* Secondary observations from web search, recorded as **unconfirmed** and not accepted as reads —
  the file's rule and the neighbour audit's rule both forbid a citation from a search snippet:
  ISO 26262-1:2018 (a ten-part bundle); ISO 21448:2022 (predecessor ISO/PAS 21448:2019);
  ISO/SAE 21434:2021; ISO 24089:2023 with Amendment 1:2024; ISO/PAS 8800:2024. None of these
  designations or years is written into `specification/references.md` or asserted here as verified.

Verdict `REFUSED-BEHIND-LICENCE` for all five: the primary catalogue refuses this environment and
the editions are readable only from the licence-gated text. The rows stay `NOT_VERIFIED`. This
matches the issue's own non-goal: rows behind ISO 403 stay NOT_VERIFIED, external-blocked, tracked
under ISSUE-25.

## Publisher release catalogue reads (pass 3, saved in `gh_catalog.txt`)

| repository | latest release | published | newest tags |
| --- | --- | --- | --- |
| COVESA/uservices | none (404) | — | none |
| COVESA/vehicle_signal_specification | v6.1 | 2026-09-17 | v6.1, v6.1rc3, v6.1rc2 |
| COVESA/ifex | spec_v1.5 ("JSON schema for spec_v1.5") | 2025-02-12 | spec_v1.5, spec_v1.4, spec_v1.3 |
| eclipse-score/score | v0.8.0 | 2026-12-11 | v0.8.0, v0.7.9, v0.7.8 |
| eclipse-score/reference_integration | v1.0.0 ("v1.0") | 2026-12-15 | v1.0.0, v0.10.0, v0.9.0 |
| eclipse-uprotocol/up-spec | none (404) | — | v1.6.0-alpha.7 … alpha.2, v1.5.8, v1.5.7, v1.5.6, v1.4.0, uprotocol-core-api-1.5.8 |
| yoriito/yoriito | v0.2.0 ("Release 0.2.0") | 2026-10-26 | v0.2.0, v0.1.0 |
| asyncapi/spec | v3.1.0 | 2026-01-31 | v3.1.0, v3.0.1, v3.0.0 |
| cloudevents/spec | ce@v1.0.2 | 2022-02-06 | v1.0.2, v1.0.1, v1.0 |
| modelcontextprotocol/modelcontextprotocol | 2026-07-28 | 2026-07-28 | 2026-07-28, 2026-07-28-RC, 2025-11-25 |
| onnx/onnx | v1.24.0 | 2026-12-18 | v1.24.0, v1.23.2, v1.23.1 |
| dmlc/dlpack | v1.4 | 2026-11-04 | v1.4, v1.4-rc0, v1.3 |
| apache/arrow | apache-arrow-27.0.0 | 2026-12-21 | (release tags not enumerated) |
| bufbuild/buf | v1.76.0 | 2026-12-03 | v1.76.0, v1.75.0, v1.74.0 |
| protocolbuffers/protobuf | v37.1 | 2026-12-18 | v38.0-rc1, v38-dev, v37.1 |
| pact-foundation/pact-specification | none (empty list) | — | — |
| WebAssembly/WASI | v0.3.3 marked Latest (releases page, API rate-limited) | — | v0.3.3, v0.3.2, v0.3.1, v0.3.0, v0.2.12, v0.2.11, … |

## Upgrades considered and declined

* `specification/references.md` was **not edited**. The file is digest-pinned:
  `governance/baseline-4.0.0.json` carries its row (`sha256 06d4e13e…`, size 11123), and the freeze
  gate that CI runs (`python -m oaif baseline-verify`, step in `.github/workflows/verify.yml`) reads
  that manifest. `grep -rl references.md .github/` names no workflow file directly and `tools/` does
  not exist, but the pin is real: the manifest pins every tracked file. The pin-regeneration
  procedure (`oaif baseline-build`) writes `governance/baseline-4.0.0.json`, which this finding was
  instructed never to edit and does not own; the neighbour audit of 2026-12-20 set the precedent of
  listing the re-pin as integrator work. The task's own fallback therefore applies: the file is left
  untouched and the findings are recorded solely here.
* No edition number was invented to fill a cell. Every reading above is tied to a fetched page or a
  saved catalogue response; the five ISO years are recorded as unconfirmed secondary context and
  were not written anywhere.
* The file accepts exactly two provenance tokens, `(url)` and `(catalogue YYYY-MM-DD)`. Which token
  each reading above would earn — and whether a publisher release page or a W3C/Khronos specification
  page counts as a "public standards catalogue" — is the file owner's call, and
  `tests/test_architecture_inventory.py::edition_supported` checks the `(url)` form mechanically
  (the version token must appear in the cited URL). The measurements and citations are recorded so
  that call can be made from evidence rather than from memory.

## Commands run, with the output tails that matter

```text
$ grep -c NOT_VERIFIED specification/references.md
33

$ curl -sS -o /dev/null -w '%{http_code}' -L --max-time 25 https://www.iso.org/standard/77796.html
403
$ curl -sS -o /dev/null -w '%{http_code}' -L --max-time 25 https://www.iso.org/standard/83303.html
403
$ curl -sS -o /dev/null -w '%{http_code}' -L --max-time 25 https://www.omg.org/spec/DDS/
403
$ curl -sS -o body -L --max-time 25 -A 'Mozilla/5.0 … Chrome/131.0.0.0 Safari/537.36' https://www.omg.org/spec/DDS/
200   (title: About the Data Distribution Service Specification Version 1.4)

$ curl -sS https://api.github.com/repos/COVESA/vehicle_signal_specification/releases/latest
{"tag_name":"v6.1","published_at":"2026-09-17T07:00:34Z", …}
$ curl -sS "https://api.github.com/repos/eclipse-uprotocol/up-spec/tags?per_page=30"
v1.6.0-alpha.7 v1.6.0-alpha.6 v1.6.0-alpha.5 v1.6.0-alpha.4 v1.6.0-alpha.3 v1.6.0-alpha.2
v1.5.8 v1.5.7 v1.5.6 v1.4.0 uprotocol-core-api-1.5.8
$ curl -sS https://api.github.com/repos/WebAssembly/WASI/releases?per_page=5
{"message":"API rate limit exceeded for 83.135.163.139. …"}
$ curl -sS -o wasi_releases.html -L --max-time 25 -A '<browser UA>' https://github.com/WebAssembly/WASI/releases
200   (v0.3.3 marked "Latest" above v0.3.2)

$ python -m unittest tests.test_architecture_inventory   (clean tree, before this file)
Ran 13 tests in 16.509s — OK
$ python -m unittest tests.test_baseline                 (clean tree, before this file)
Ran 18 tests in 21.137s — OK
```

The `403` rows are refusals of this host and user agent, recorded as such; the `200` browser-fetch
rows are attributions, not editions. The rate-limit row is a measurement limit, not an absence.

## What this finding does not claim

* It does not claim that any binding, slice, state or qualification value moved. Nothing in
  `bindings/catalog.json`, oaif/, `tests/` or governance/ was touched;
  `specification/references.md` is byte-identical to the base commit.
* It does not claim that any of the 13 `VERIFIED-EDITION` readings is the edition an admitted
  binding should pin; it claims only what each source said on 2026-12-21.
* It does not claim that any URL still answers after 2026-12-21. Every measurement is single-day,
  single-host, and the GitHub reads are unauthenticated public-catalogue reads.
* It does not claim access to any proprietary, member-gated or licence-gated text. The ISO years are
  recorded as unconfirmed secondary context; no ISO, ASAM, AUTOSAR or SAE document body was obtained,
  transcribed or reproduced anywhere in this file.
* A `REFUSED-BEHIND-LICENCE` or `STILL-UNVERIFIED` row is not a statement that a document does not
  exist, and a `PARTIAL` row is not a failure: each names what was read and what remains open.
* It does not weaken or delete any existing gate. `tests/test_architecture_inventory.py` passed
  unchanged against the untouched `specification/references.md`.

## What the integrator must regenerate or land after this change

Listed, not done. Those files are single-writer or derived, and this finding does not own them.

1. `governance/baseline-4.0.0.json` — this finding adds one tracked file
   (`research/reference-provenance-2026-12-21.md`), so the freeze inventory no longer equals the
   tracked inventory until the manifest is re-pinned. Expected measured failure after the commit:
   `python -m unittest tests.test_baseline` and `python -m oaif baseline-verify` refuse with
   "freeze inventory is not the tracked inventory: omitted research/reference-provenance-2026-12-21.md".
   That failure is the gate working, not a regression introduced here. Re-pin after the merge, in the
   same order the manifest was written before, citing a settled run.
2. `specification/references.md` — if the owner wants any of the 13 `VERIFIED-EDITION` readings (or
   the 8 `PARTIAL` readings with their contradictions stated) written into the Edition cells, the
   file's own vocabulary and `tests/test_architecture_inventory.py::edition_supported` decide the
   token. The file was deliberately left byte-identical because it is digest-pinned and the
   pin-regeneration procedure writes a file this finding does not own.
3. The five ISO rows stay `NOT_VERIFIED` (`REFUSED-BEHIND-LICENCE`); they remain external-blocked
   under ISSUE-25 per the issue's own non-goal. Settling them needs a network the ISO catalogue
   answers, or a licence that admits the text.