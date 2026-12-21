# SOAFEE deployment-interface scoping record — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT scoping record**, authored 2026-12-21 in branch `gap/issue-348-soafee-scoping`
at base `9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main). Filed as OAIF issue #348
("Scope SOAFEE deployment-interface rows (catalog row SOAFEE)"). This record changes no catalog
state, admits no row, selects no profile for any contract, and claims no qualification,
conformance, adoption, runtime integration, deployment or orchestration. Row admission is
owner-gated; every scoping statement below is a draft pending owner admission.

## Catalog fact: ONE SOAFEE row, `component` layer — the two-row claim is retracted

Measured at the issue's cited revision `6724cbac` and re-measured at this branch base
`9540a15` (identical result; the row is untouched between the two revisions):

- `bindings/catalog.json` carries **120 entries**; state census `EXECUTABLE_SLICE` 73 /
  `PLANNED_NOT_TESTED` 47.
- Exactly **one** row matches `SOAFEE` (case-insensitive): id `SOAFEE`, layer `component`,
  name "SOAFEE automotive deployment interfaces", `PLANNED_NOT_TESTED` /
  `NO_SLICE_RECORDED`, regions `['global']`, reference `https://www.soafee.io/`,
  anchor `bindings/catalog.json:423` at both revisions.
- `automotive_model` carries 27 rows (2 `EXECUTABLE_SLICE`, 25 `PLANNED_NOT_TESTED`) and
  contains **no** SOAFEE row; the substring probe over serialized `automotive_model` entries
  returns zero SOAFEE hits.
- The `component` family carries 5 rows: `C-ABI` (E), `WIT-WASI` (E), `AIDL` (P), `SOAFEE` (P),
  `RUST-FFI` (P) — SOAFEE appears once.

Re-measurement command (from any checkout of the pin):

```
python - <<'EOF'
import json
cat = json.load(open('bindings/catalog.json', encoding='utf-8'))
hits = [e for e in cat['entries'] if 'soafee' in json.dumps(e).lower() and e['id'].upper() == 'SOAFEE']
print(len(cat['entries']), len(hits), [(e['id'], e['layer'], e['state']) for e in hits])
EOF
```

Expected output at both pins: `120 1 [('SOAFEE', 'component', 'PLANNED_NOT_TESTED')]`.

**Origin of the two-row claim.** The campaign's GAP-REPORT §2 listed "SOAFEE automotive
deployment interfaces (×2 rows: automotive_model + component layer)" and the campaign input
`inputs/oaif-coverage-inventory-2026-12-21.md` §1 lists under `component (5)` "SOAFEE
automotive deployment interfaces (P — duplicate target, distinct row)" with §6 note 6 stating
"SOAFEE appears twice as two rows". Both claims are **retracted**: the repo parse above shows a
single row. (The in-repo `research/catalog-test-inventory-2026-12-21.md` carries no SOAFEE
mention at all — the duplicate claim lived in the campaign inputs, not in that record.) The
planned-row total (47) is unaffected, and GAP-REPORT note 7's own planned-by-layer arithmetic
(component 3: AIDL, SOAFEE, RUST-FFI) already presupposes the single-row fact; the "46 vs 47"
family-attribution discrepancy resolves to the retracted duplicate, not to a missing row.

## Public-source anchors, measured 2026-12-21

All anchors were fetched on 2026-12-21 from the recording host. Commands and outcomes:

| Anchor | Command / method | Outcome |
| --- | --- | --- |
| `https://www.soafee.io/` | `curl -sL -A "Mozilla/5.0" https://www.soafee.io/` | HTTP 200. Page text: "SOAFEE (Scalable Open Architecture for Embedded Edge) is an industry-led working group as part of the CoreCollective Open Collaboration Initiative"; navigation About / Blueprints / Newsroom / Presentations; footer "© 2026 Linaro Ltd." |
| `https://corecollective.dev/working-groups/` | same curl form | HTTP 200. SOAFEE listed among CoreCollective working groups with the description "Cloud native software development methodology for physical AI." |
| `https://corecollective.dev/blog/soafee-announcement/` | same curl form | HTTP 200, dated July 21, 2026, by Robert Day (Director of Go-To-Market, Physical AI, Arm): SOAFEE launched 2021 with 13 founding members, grown to more than 150 organizations; "member-led Blueprints"; SOAFEE becomes a CoreCollective Working Group retaining its Governing Body, Technical Steering Committee, Blueprint program and APAC Hub. |
| `https://api.github.com/orgs/soafee` | `curl -s` | **HTTP 404** ("Not Found") — there is no GitHub *organization* named `soafee` at this date. |
| `https://github.com/soafee` / `https://api.github.com/users/soafee` | same curl form | HTTP 200, but the name resolves to a GitHub **user** account with `public_repos: 0` — no public repositories under the SOAFEE name on GitHub from this host. |
| GitHub search `q=soafee` | `curl -s "https://api.github.com/search/repositories?q=soafee&per_page=30&sort=stars"` | 22 results, all third-party/member-hosted. Representative: `DensoSVIC/soafee-avp-blueprint` ("A fully-executable SOAFEE Blueprint … runs the Autoware.Auto Autonomous Parking Vehicle", provisioning/deployment) and `esync-alliance/esync-wa` ("Python Workload Agent to update k3s clusters for SOAFEE Framework"). |
| Survey anchor | campaign input `inputs/industry-sdv-stack-survey-2026-12-21.md` (SOAFEE SIG entry) | "Arm-led (soafee.io) · Architecture blueprints for cloud-native, virtualised vehicle computing (mixed-criticality, k8s/containers at edge-in-vehicle, hardware abstraction, car↔cloud continuity); SDV Alliance member. Relevance: MEDIUM — standardises deployment/runtime architecture, not interface semantics. Blueprint-stage → early adoption." |

Two consequences of the 2026-12-21 measurements, stated as measurements and not as absence
proofs: (1) the official SOAFEE GitHub footprint measured from this host is empty (org 404,
user with 0 repos), which independently corroborates the catalog row's wave-4 probe grounds
(`soafee-spec` 404, all four PyPI names not-found); (2) the surviving public blueprint examples
are member-hosted under member repositories with their own rights terms. Neither consequence
asserts that no bindable artifact exists anywhere; the row's prose already states exactly that
posture ("states its edition and rights as unassessed") and this record does not revise it.

## What a bindable SOAFEE baseline would mean — the candidate slice surfaces

The catalog row's own qualification text defines the goal: "Obtain a bindable SOAFEE interface
baseline with its edition and rights terms recorded, then exercise a deployment descriptor
against an independent target runtime and toolchain and record the versions that run used."
Scoped against OAIF constructs that exist in this tree (the five interaction kinds and
contract-scoped facets of `specification/core.md` §4, the `external`-type pinning rules of §3,
the conformance-separation rule order of §5, and the 19-entry profile vocabulary of
`schemas/profiles.json`), a future SOAFEE deployment-interface slice would have to bind one or
more of three candidate surfaces. All three are **mapping candidates only**; none is an existing
OAIF contract, and per the survey SOAFEE "standardises deployment/runtime architecture, not
interface semantics" — so each surface below is where OAIF semantics would have to be *authored*,
not discovered.

### 1. Deployment-descriptor surface

- **SOAFEE side (survey + site):** architecture blueprints describing cloud-native,
  virtualised, mixed-criticality in-vehicle computing with car↔cloud continuity; member-led
  blueprint examples (e.g. the DENSO AVP blueprint) are provisioning/deployment artifacts for
  k8s-class runtimes.
- **OAIF binding candidate:** a contract whose members describe *what a deployment descriptor
  asserts* — the deployed workload set, its criticality partition, and its target platform
  class — with the descriptor artifact itself carried as an `external` type per `specification/core.md`
  §3 (edition, URI and digest pinned). The slice would bind the descriptor's semantic surface,
  not any runtime that consumes it.

### 2. Workload-lifecycle surface

- **SOAFEE side:** CoreCollective's working-group description is a "Cloud native software
  development methodology" for deploying workloads on Arm; the esync-wa example shows a
  workload agent updating clusters — lifecycle operations exist in the ecosystem even though no
  OAIF-bindable contract was measured.
- **OAIF binding candidate:** lifecycle verbs mapped onto §4 kinds — `action` for
  long-duration goal-shaped operations (deploy, update, rollback: typed progress, terminal
  success/failure/cancellation), `event` for lifecycle facts, `stream` for workload telemetry,
  `property` for desired-vs-observed state — with delivery facets (`specification/core.md` §4)
  carrying reliability, ordering and freshness, since no transport QoS is promised without one.

### 3. Platform-interface surface

- **SOAFEE side:** the hardware-abstraction / virtualisation boundary between workloads and the
  vehicle platform (survey: "hardware abstraction"; mixed-criticality isolation is the GAP-REPORT's
  GSDV-23 obligation anchor).
- **OAIF binding candidate:** a contract declaring the platform capabilities a workload requires
  and the platform's declared offerings, expressed as OAIF members with contract-scoped facets.
  Candidate profile declarations would start from `embedded`, `realtime`, `safety`,
  `distributed` and `cloud` (`schemas/profiles.json`) — profile selection is an owner act and
  this record selects nothing.

## Edition / rights prerequisites (blocking gate for any slice)

The row's qualification text makes "edition and rights terms recorded" a precondition of any
slice work. The 2026-12-21 measurements sharpen what that precondition now requires:

1. **Artifact identification.** With no official SOAFEE GitHub organization at this date, the
   owner must name the concrete artifact a slice would bind — which blueprint or specification
   document, at which edition/version, with a recorded digest — before any OAIF `external` pin
   (`specification/core.md` §3) is possible. The Blueprints navigation exists on soafee.io but
   the in-action pages measured behind a bot gate (HTTP 403) from this host, so no blueprint
   inventory was obtained here.
2. **Rights terms.** Member-hosted blueprints carry their own repositories and licenses (e.g. the
   DENSO repositories); CoreCollective membership is an open company model per its Join page.
   Whether any member-hosted artifact's terms permit OAIF-style binding and republication of
   conformance material is **unassessed**; no rights determination is made in this record, and
   the catalog row's unassessed-rights posture stands.
3. **Runtime independence.** The row's qualification text requires exercising a deployment
   descriptor "against an independent target runtime and toolchain" with versions recorded. No
   runtime, toolchain or execution evidence exists in this record; OAIF is not a k8s or
   vehicle-computing runtime and never becomes one through this slice.

## Proposal on a future `automotive_model` SOAFEE row (proposal only — frozen-surface decision)

**Recommended option, recorded under delegation: do NOT add an `automotive_model` SOAFEE row.**

Grounds: (a) the single existing `component` row already carries the SOAFEE target, its probe
grounds and its qualification path — a second row would recreate precisely the duplication this
issue exists to retract; (b) `automotive_model` rows in this catalog carry service/message-contract
semantics, and the survey's measured position is that SOAFEE standardises deployment/runtime
architecture, not interface semantics — an automotive_model row would imply contract semantics
SOAFEE has not been shown to publish; (c) row admission is a frozen-surface, owner-gated act and
the issue's implementation guidance directs a proposal, not an edit. If a future owner decision
ever admits a second row, it must carry distinct measured grounds and must not double-count the
existing row's probe history. This proposal changes nothing: the catalog stays as measured above.

## What this record does NOT claim

- No conformance, qualification, certification or acceptance claim for the SOAFEE row or any
  candidate surface; the row stays `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`.
- No deployment, runtime or orchestration claim: OAIF is not a k8s or vehicle-computing runtime;
  SOAFEE blueprints remain external references.
- No SOAFEE adoption, alignment, endorsement or membership claim; no affiliation with SOAFEE,
  CoreCollective, Arm or any member.
- No assertion that a bindable SOAFEE artifact is absent anywhere — only the measured 2026-12-21
  footprint (org 404, user with 0 repos, member-hosted examples) is stated.
- No rights or licence determination for any SOAFEE or member-hosted artifact.
- No catalog status change and no new row: this tranche adds only this record, and any future
  catalog edit is a freeze-manifest event owned by the catalog owner.
- No reviewer, approver or signer identity is named or implied anywhere in this record.