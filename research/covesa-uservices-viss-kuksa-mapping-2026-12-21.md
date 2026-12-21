# COVESA uServices and VISS/Kuksa mapping drafts — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT research record**, authored 2026-12-21 in branch `gap/issue-347-covesa-viss`
at `9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main). Filed as OAIF issue #347
("Map COVESA uServices and VISS/Kuksa vehicle-data rows"). Every mapping note below is a
**draft** pending owner admission; none of them is an admission, a mapping decision, a
catalog edit or a normative act. No catalog state changes: the `USERVICES` and `VISS` rows
stay `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`. No conformance, qualification or
adoption claim is made for any COVESA or Eclipse project.

## Industry anchor and its limits

The industry facts below come from the verified industry survey
(`inputs/industry-sdv-stack-survey-2026-12-21.md` of the 2026-12-21 gap study). They are not
re-derived here, and the survey's NON-CLAIMS list items are not asserted anywhere in this
record — in particular, a COVESA working group named "SDV-X" is survey-UNVERIFIED and is not
asserted. Everything beyond the survey in this record is carried by a measured external probe
(recorded below with its command and result) or is explicitly marked as unverified.

Survey-sourced anchors used by this record:

- **COVESA** (survey, Layer 1 — Vehicle SOA & Middleware): hosts VSS (semantic signal
  catalogue model — the survey calls it the "closest COVESA analogue to a semantic interface
  framework, but signal-level not interface-contract-level"), vsomeip, VDATA, VIWFriendly;
  co-founded the SDV Alliance with AUTOSAR, Eclipse SDV and SOAFEE; rated MEDIUM-HIGH
  relevance, "COVESA stays above wire protocols" (survey comparanda list ranks VSS #8 as
  complementary, "potential input source").
- **Eclipse Kuksa** (survey, Layer 1): a current Eclipse SDV WG project for vehicle-data
  orchestration; Layer 5 names "Eclipse S-CORE/Ankaios/Kuksa stack" as part of the open-source
  cloud-native vehicle-development spine.
- The survey carries no uServices entry and no VISS entry; the uServices and VISS statements
  below therefore rest on the catalog rows and on the measured external probes, not on the
  survey.

## Measured catalog state at `9540a155`

`bindings/catalog.json` carries 120 entries. The `vehicle_data` layer carries 6 rows:
`VSS` (EXECUTABLE_SLICE), `VISS` (PLANNED_NOT_TESTED), `YORIITO` (PLANNED_NOT_TESTED),
`ANDROID-VHAL` (PLANNED_NOT_TESTED), `FMS` (PLANNED_NOT_TESTED), `INDIA-AIS140`
(EXECUTABLE_SLICE). Both target rows of this record are `PLANNED_NOT_TESTED` /
`NO_SLICE_RECORDED`, regions `['global']`:

| Row id | Catalog anchor (line of `"id"`) | Qualification prose | Rights posture recorded in row prose |
| --- | --- | --- | --- |
| `USERVICES` | `bindings/catalog.json:264` | "Service API, semantics, ports and reference implementation" | Apache-2.0 per `api.github.com/repos/COVESA/uservices` (recorded 2026-12-20 in the row) |
| `VISS` | `bindings/catalog.json:247` | "Native server/client, read/subscribe/write policy, errors and version pin" | MPL-2.0 per `api.github.com/repos/COVESA/vehicle-information-service-specification` (recorded 2026-12-20 in the row) |

Re-measurement (run at `9540a155`): `grep -n '"id": "USERVICES"\|"id": "VISS"'
bindings/catalog.json` → `247:"id": "VISS"`, `264:"id": "USERVICES"`.

Kuksa probe (issue #347 premise, verified TRUE at `9540a155`): case-sensitive `Kuksa`
appears exactly once in `bindings/catalog.json`, at line 258, inside the `VISS` row's scope
text (`The Eclipse Kuksa client kuksa-viss-client 0.2.5 ...`; the same line also carries the
lowercase tokens `kuksa-viss-client` and `kuksa-client`). Re-measurement:
`grep -n "Kuksa" bindings/catalog.json` → one hit at line 258. Kuksa has no catalog row of
its own; the watch-list note in `research/eclipse-platform-mapping-2026-12-21.md` records the
same measurement.

Existing executable COVESA anchors (both `EXECUTABLE_SLICE`): `IFEX`
(`bindings/catalog.json:213`, "Independent IFEX model importer/exporter, namespaces/types/
errors and generator") and `VSS` (`bindings/catalog.json:230`, "Versioned signal catalog
mapping, units, typed values, metadata and access"). Crosswalk anchors:
`specification/references.md:15` (COVESA VSS) and `:16` (COVESA uServices), both edition
`NOT_VERIFIED`. The event-layer sibling named in the GAP-REPORT observability line is
`CLOUDEVENTS` (`bindings/catalog.json:142`).

Row-probe grounds carried unchanged from the catalog prose: the wave-4 sweep found no
installable uServices distribution on PyPI (seven names not-found) and no bindable VISS
server/client (six names not-found; the live `viss` name is a yanked 0.1.0 name collision;
`kuksa-viss-client` 0.2.5 conflicts with the pinned `grpcio-tools` 1.86.1; `kuksa-client`
0.6.0 was not installed in that candidate). This record does not revise those grounds and
claims no executable slice.

## External revision pins (measured 2026-12-21)

Each mapping's source is cited with spec name, version (where one exists), public URL and a
revision pin, per issue #347. Pins were measured with `gh api` on 2026-12-21; the commands
are given so any claim here can be re-measured.

- **COVESA uServices** — `https://github.com/COVESA/uservices`, Apache-2.0 (measured:
  `gh api repos/COVESA/uservices --jq .license.spdx_id` → `Apache-2.0`). **No published
  release exists**: `gh api repos/COVESA/uservices/releases --jq length` → `0`, and the
  README at the pinned commit states "No releases are available yet". Revision pin:
  `main` = `0363d33865701ddb959f88babdc9c7871b829971` (last push 2024-08-02).
  Concepts verified from the repo tree at that pin: protobuf (proto3) interface definitions
  with custom extensions ("uses protobuf as the interface definition language, with custom
  extensions to extend protobuf with additional information required for automotive
  services" — README at the pin); per-domain versioned service directories
  (`src/main/proto/vehicle/body/cabin_climate/v1/...`); `*_service.proto` /
  `*_topics.proto` / `*_properties.proto` triples; `uservices_options.proto` extending
  protobuf `MessageOptions`/`FieldOptions` with `vss_ref`, `readonly`, `writeonly`, `unit`,
  `max_value`, `min_value`, `default_value`, `resolution`; `units.proto`;
  `common/health_state.proto`; service metadata carried in uProtocol options
  (`uprotocol.service_name`, `service_version_major`, `service_version_minor`,
  `service_id` — observed in `cabin_climate_service.proto` at the pin).
- **COVESA VISS** — `https://github.com/COVESA/vehicle-information-service-specification`,
  MPL-2.0 (measured: `gh api repos/COVESA/vehicle-information-service-specification
  --jq .license.spdx_id` → `MPL-2.0`). Version pin: release **v3.3** (tag `v3.3`, published
  2026-11-30; the README at the pin names "VISS version 3.3" as the latest version);
  revision pin `main` = `dd0e3fc6101a0d56cd71eba756662307aa5ac334` (2026-12-15). An
  `v4.0.0rc0` tag exists (published 2026-12-09) — recorded as measured, not adopted. The
  specification consists of Core, Transport and Payload Encoding documents plus Implementation
  Guidelines (README at the pin). Per the README at the pin: VISS started at W3C with GENIVI/
  COVESA, W3C closed the work in Feb 2024 and COVESA continues it; the AUTOSAR Adaptive
  R24-11 Automotive API Gateway is "developed based on the COVESA VISS v2-Core and
  v2-Transport" specifications; `VISSR` (`https://github.com/COVESA/vissr`) is the reference
  implementation. The VISS explainer at the pin records that v2 added a complete access
  control model, consent-model support and subscription filtering, and that clients "receive
  initial and updated values over time" after subscribing.
- **Eclipse Kuksa** — project under the Eclipse SDV WG (survey, Layer 1). Measured repo
  state at 2026-12-21: the active org is `eclipse-kuksa`
  (`https://github.com/eclipse-kuksa`); `kuksa-databroker` (pushed 2026-12-21) pin
  `593565e4c4538a463c84da4f6f413cfd8ad94034`; `kuksa-python-sdk` (package `kuksa-client`,
  tag `0.6.0`) pin `ae7c2ab3cb46fe83b97422d6ee27df8b775a208f`; `kuksa-proto` ("Protobuf
  definitions for Eclipse KUKSA") pin `cf211961aa3851172d1fd13e38143db632d0ef2a`. Historical
  repos are archived: `eclipse/kuksa.val` now resolves to `eclipse-archived/kuksa.val` (last
  push 2024-11-05, pin `f0e028bc2d29821233af7ff75be4ed57aa59e77a`), and the `kuksa-viss`
  adapter README states it "HAS BEEN ARCHIVED", "deprecated and reached End-of-Life
  2024-12-31", with "Basic VISS version 2 websocket support ... added to KUKSA Databroker".
  The `kuksa-databroker` README at its pin: "Kuksa Databroker is a gRPC service acting as a
  broker of vehicle data / data points / signals."

## Mapping draft 1 — uServices → OAIF (DRAFT, pending owner admission)

Source: COVESA uServices repo at pin `0363d338…` (no release; commit pin only), Apache-2.0,
`https://github.com/COVESA/uservices`; catalog row `USERVICES` at `bindings/catalog.json:264`.
Grounded in OAIF constructs that exist in this tree at `9540a155`: the interaction kinds and
member rules of `specification/core.md` §4, the type system of §3, the conformance-separation
rules of §5, and the 19-entry profile vocabulary of `schemas/profiles.json`. This draft
selects no profile, admits no binding and claims no uServices semantics.

| uServices concept (measured at pin) | OAIF counterpart (draft) |
| --- | --- |
| proto3 `service` definitions (`*_service.proto`) | `operation` and `action` members (`specification/core.md` §4): one typed request, terminal typed output or declared error |
| `*_topics.proto` (message/topic definitions) | `event` and `stream` members (§4); delivery reliability/ordering/queue policy belong to contract-scoped `facets`, never per-member |
| `*_properties.proto` and `readonly`/`writeonly` field options (`uservices_options.proto`) | `property` member `access` (`read`/`write`/`readwrite`) and the `effect` field (`read_only`, `logical_write`, `physical`); §4: write is a request to change state, not evidence the physical effect completed |
| `min_value`/`max_value`/`unit` field options | `scalar` named kinds with `unit` and `range` (§3) — noting OAIF compares `unit` by exact case-sensitive string equality and admits no unit registry, so the uServices `Units` enum would need an admitted unit-identity mapping, not a coercion |
| `vss_ref` message option (pointer into the VSS tree) | OAIF `external` type (§3: exact artifact URI, version, SHA-256, selector, media type, max bytes) or a crosswalk to the landed `VSS` row (`EXECUTABLE_SLICE`); `external` is not an assertion of semantic equivalence |
| uProtocol service metadata (`service_name`, `service_version_major/minor`, `service_id`) and versioned proto paths (`/v1/`) | interface identity and version-stability rules: member identifiers scoped to the interface and stable in its lifetime, enum/variant names never reused with a new meaning in the same version (§3–§4); transport routing stays in the binding layer per §5 |
| `default_value` field option | no OAIF core counterpart: §3 states "absence implies neither default nor null"; a default-value semantic would be a mapping decision or a §6 extension, not a silent import |
| `resolution` field option (rounding precision) | no OAIF core counterpart; §3 refuses silent float conversion and admits no tolerance — this would need an explicit admitted mapping with proof of rounding behavior |
| `common/health_state.proto` | candidate input to the diagnostics-facet `health_semantics` vocabulary referenced by the GSDV-76 note (see Kuksa tracking note below); no claim that the vocabularies match |

Open questions for owner admission: (1) with zero published releases at the pin, the only
pin available is a commit SHA — whether that is stable enough to pin an `external` type is an
owner call; (2) whether the protobuf-plus-custom-options grammar can be carried as an OAIF
`external` type or needs an admitted binding-specific checker (§3, §5); (3) the catalog row's
qualification word "ports" has no measured uServices-repo counterpart at the pin (transport
routing is carried in uProtocol options); a future mapping must decide whether "ports" refers
to OAIF binding ports or to the uProtocol transport surface, and this draft does not choose;
(4) the row's wave-4 probe grounds (no installable artifact) are unchanged and any future
admission needs fresh measured grounds.

## Mapping draft 2 — VISS → OAIF (DRAFT, pending owner admission)

Source: COVESA VISS specification v3.3 (tag `v3.3`, published 2026-11-30; repo pin
`dd0e3fc6…`, MPL-2.0,
`https://github.com/COVESA/vehicle-information-service-specification`), catalog row `VISS` at
`bindings/catalog.json:247`, and the VISS explainer at the pin. Mapped to the row's own
qualification vocabulary ("Native server/client, read/subscribe/write policy, errors and
version pin") and to OAIF constructs at `9540a155`.

| VISS surface | OAIF counterpart (draft) |
| --- | --- |
| server/client API over a data-point tree (README + explainer at pin) | OAIF contract with interface members; the server/client split is a binding concern (§5 conformance separation), the data surface is the contract's |
| read (individual requests for signals or subtrees) | `property` member with `access: read`; a read returns "a value or error" (§4) |
| write (set, where authorized) | writable `property` with `effect` (`logical_write`/`physical`) and the mandatory explicit trust and integrity treatment of effectful members (§4); VISS write authorization stays outside OAIF core: "Allowed access does not imply authorization" (§4) |
| subscribe (initial + updated values, filtered subscriptions — explainer at pin) | `stream` kind: "a series of typed samples; delivery facet establishes reliable/best effort, ordering, queue policy and freshness" (§4); VISS subscription filters are binding/profile-level selection semantics, not member identity |
| access control and consent model (v2+, explainer at pin) | maps to the §4 separation of access from authorization and to §5's rule that "a valid contract has no automatic right to access a system"; OAIF carries no consent vocabulary — a mapping question, not a claim |
| errors (VISS error responses) | member `errors` dictionaries plus the common outcome categories (`rejected`, `failed`, `unauthorized`, `stale`, `unsupported`, …, §4); wire codes for VISS errors "must be specified by the relevant binding" (§4) |
| version pin (the row's qualification word; VISS releases v1→v3.3 measured above) | OAIF's own pinning discipline: contract versioning with stable member identifiers (§3–§4), `profile_version`, and `external` artifact URI+version+SHA-256 (§3); VISS v3.3 and the in-tree `v4.0.0rc0` tag are recorded as measured facts only |
| VSS data model underneath (explainer at pin; survey: VSS is signal-level, not interface-contract-level) | the landed `VSS` row (`EXECUTABLE_SLICE`) is the in-tree signal-catalog anchor; a VISS mapping would reference it, not re-derive it |

Caveats carried from the catalog row (unrevised): no bindable VISS implementation was
exercised in-process at the probe revision (name collisions, yanked wheel, `grpcio-tools`
pin conflict), so this draft covers the mapping shape only and claims no executable slice.
VISSR is the reference implementation named by the spec README; nothing here claims OAIF has
ever exercised it.

## Kuksa tracking note (DRAFT; cross-links: VISS row, GSDV-76)

What Kuksa orchestrates (measured 2026-12-21, commands above): Kuksa is an Eclipse SDV WG
vehicle-data orchestration project (survey, Layer 1). The measured live surface is the
`eclipse-kuksa` org: `kuksa-databroker` — "a gRPC service acting as a broker of vehicle data /
data points / signals" (README at pin `593565e4…`) — plus SDKs (`kuksa-python-sdk`/
`kuksa-client` 0.6.0, `kuksa-java-sdk`, `kuksa-rust-sdk`, `kuksa-android-sdk`), providers
(CAN, DDS, GPS, CSV, SOME/IP, mock) and `kuksa-proto` ("Protobuf definitions for Eclipse
KUKSA"). The historical `kuksa.val` repo is archived (`eclipse-archived/kuksa.val`, last push
2024-11-05) and the dedicated `kuksa-viss` VISS-adapter repo is archived with EOL 2024-12-31,
its "basic VISS version 2 websocket support" folded into the databroker per its README.

Where an OAIF mapping would land (draft, owner-gated):

- **VISS row** (`bindings/catalog.json:247`; Kuksa prose at `:258`): Kuksa is a candidate
  implementation candidate against the row's "Native server/client" qualification — the
  databroker is a gRPC vehicle-data server and `kuksa-proto` carries VISS-shaped protobuf
  definitions. The row's own prose already records the measured blockers (`kuksa-viss-client`
  0.2.5 vs the pinned `grpcio-tools` 1.86.1; `kuksa-client` 0.6.0 not installed in the probe
  candidate); this note does not revise them and proposes no row-state change.
- **No Kuksa row exists** (measured above: one case-sensitive `Kuksa` hit, line 258). Whether
  Kuksa merits a row of its own is an owner act; the tracking note exists so the absence is a
  recorded measurement, consistent with the watch-list in
  `research/eclipse-platform-mapping-2026-12-21.md`.
- **GSDV-76 observability note** (cross-link, required by issue #347): the refine-existing
  disposition for "Logs, metrics and correlation" is recorded at
  `research/global-sdv-coverage-2026-12-18/dispositions.md:591` (`RECORDED_REFINE_EXISTING`:
  diagnostics facet `health_semantics`/`correlation`/`redaction_policy`, OAIF2-024 audit-trail
  requirement, delivery overflow as drop policy; no severity vocabulary, event identity,
  causal correlation identifier, operational-log retention bound or dropped-event accounting).
  The GAP-REPORT's G3 line (row 200 of `GAP-REPORT.md` in the gap-study inputs) names Kuksa
  alongside CloudEvents for this gap and records that DLT is a deliberate exclusion (G12/D-01),
  so the observability gap must be closed by other means. The in-tree sibling anchor is the
  `CLOUDEVENTS` row (`bindings/catalog.json:142`). A future observability-facing Kuksa mapping
  would attach to the GSDV-76 refinement clause, not to a new obligation invented here; the
  uServices `health_state.proto` observation above is the only Kuksa-adjacent vocabulary hook
  this draft notes, with no claimed match.

## Corrections and premise checks for issue #347

- Issue background cites OAIF revision `6724cbac`; origin/pre-main has since advanced to
  `9540a155` (measured: `git rev-parse HEAD` in the worktree). All catalog facts the issue
  states were re-measured at `9540a155` and still hold: 120 entries; `vehicle_data` 6 rows,
  4 planned (VISS, YORIITO, ANDROID-VHAL, FMS); `Kuksa` exactly 1 hit inside the VISS row's
  scope text; both target rows `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`. No factual premise
  of the issue was found false.
- The GAP-REPORT's "2025+ vehicle-data orchestration project" phrasing for Kuksa is not
  independently verified here; the measured facts are the repo pins above (activity through
  2026-12-21; the predecessor `kuksa.val` archived 2024-11). No founding-date claim is made.

## What this record does NOT claim

- No vehicle-data runtime, broker or orchestration claim: OAIF specifies, validates and binds
  contracts; it does not run services, and nothing here suggests otherwise.
- No VSS, VISS or uServices conformance, qualification, certification or adoption claim; no
  COVESA or Eclipse membership or affiliation claim.
- No "COVESA SDV-X" assertion (survey-UNVERIFIED).
- No licence determination beyond the postures already recorded in the catalog row prose and
  the measured SPDX fields; no revision of the wave-4 probe grounds.
- No catalog status change and no row admission: both rows stay `PLANNED_NOT_TESTED` /
  `NO_SLICE_RECORDED`; any future change is a freeze-manifest event owned by the catalog
  owner.
- No reviewer, approver, signer or review-date identity is named or implied anywhere in this
  record.