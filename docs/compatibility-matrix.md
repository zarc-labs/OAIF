# OAIF compatibility matrix

Measured at `origin/pre-main` = `9d48210b6fa6d75092d448657a5715a930abe3d0`, 2026-12-30. Commands and
counts are recorded in [../distribution/audit-2026-12-30.md](../distribution/audit-2026-12-30.md).

OAIF collapses several unrelated numbers onto one screen in ordinary conversation. They are **separate
identifiers with separate change triggers**. "Compatible" only means something once you say which one you
mean. This matrix is a description of the identity model the tree carries; it approves nothing and
qualifies nothing.

## 1. Identifier categories

| # | Category | Carrier in this tree | Value(s) measured here | Changes when |
| --- | --- | --- | --- | --- |
| 1 | Release version | root [../VERSION](../VERSION); git tags | `6.0.1`; tags `v4.0.0`, `v5.0.0`, `v6.0.0`, `v6.0.1` | a new candidate is packaged or announced |
| 2 | Contract format identity | `format` field inside each contract document | `oaif/6.0.0` (11 tracked documents); `oaif/3.0.0` (1: `examples/temperature.json`) | the contract language changes shape or admission rules |
| 3 | Schema identity | `$id` | edition 6: `urn:oaif:bundle:6.0.0`, `urn:oaif:result:6.0.0`; `edition6/profile.schema.json` has **no** `$id`. Edition ≤5: 12 documents under `https://zarc-labs.github.io/OAIF/schemas/4/…` | the grammar major changes; a `$id` change is a different dialect |
| 4 | Sub-document format | `format` in `schemas/`, `extensions/`, `bindings/`, `conformance/` | `oaif.binding-catalog/4.0.0`, `oaif.binding/4.0.0`, `oaif.composition/4.0.0`, `oaif.value/4.0.0` ×2, `oaif.profiles/4.0.0`, `oaif.extension-record/4.0.0` ×4, `oaif.extension-vectors/4.0.0` ×4, `oaif.extension-register/4.0.0`, `oaif.projection-cases/1` | the sub-document's own grammar changes — independent of the contract format |
| 5 | Conformance profile identity | `conformance/manifest.json` | `profile: "oaif-canonical-json/1"`, `profile_version: "4.0.0"`, 37 vectors (23 `ACCEPT` / 14 `REFUSE`) | the canonicalisation rules change |
| 6 | Governance register format | `format` in `governance/*.json` | `oaif.contract-release/1`, `oaif.contract-readiness/1`, `oaif.compatibility/1`, `oaif.capability-matrix/1`, `oaif.edition-scope/3`, `oaif.requirements-traceability/2` | the register's own schema changes |
| 7 | Consumer contract identity/version | `contract.id` + `contract.version` | e.g. `org.example.vehicle` @ `1.0.0`, `org.example.genesis.zonal` @ `1.0.0`, `org.example.cabin_temperature` @ `1.0.0`, `org.example.synthetic.observations` @ `1.0.0` | **the producer's own release**, and never because OAIF released |
| 8 | External technology edition | `dependencies` in `edition6/release.json`; editions in `bindings/projections.json` | verifier `e46f7f6d…`, VSS `249dc03f…`, KUKSA `92855fc3…`, up-spec `681e31b9…`; `AUTOSAR R23-11`, `ISO 11898-1:2015`, LIN `2.2A`, `OMG DDS 1.4`, XTypes `1.3` | upstream is re-reviewed — not on an OAIF bump |
| 9 | Historical record version | frozen strings inside dated records | e.g. `candidate_version: "5.0.0"` in `governance/release-gates.json`; v4-era references in `governance/verification.md` | never; rewriting one falsifies the record holding it |

## 2. Release-version vs format-identity, measured across published artifacts

Both published bundles were downloaded and inspected. This is the clearest demonstration that a release
bump is not a format change:

| published artifact | `VERSION` inside | `edition6/release.json` `format` | `version` | `proposedTag` | `$id` of `bundle.schema.json` | `publication` | decisions |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `OAIF-6.0.0.zip` (tag commit `b78f3865…`) | `6.0.0` | `oaif/6.0.0` | `6.0.0` | `v6.0.0` | `urn:oaif:bundle:6.0.0` | `blocked` | all three `pending` |
| `OAIF-6.0.1.zip` (tag commit `1114e5a2…`) | `6.0.1` | `oaif/6.0.0` | `6.0.1` | `v6.0.1` | `urn:oaif:bundle:6.0.0` | `blocked` | all three `pending` |

So `v6.0.0 → v6.0.1` moved the release version only. A consumer that validates format identity validates
`oaif/6.0.0` in both cases. The artifacts count moved 25 → 27 because `edition6/genesis-zonal.json` and
`edition6/migrated-temperature.json` were added; `v6.0.0` ships neither, which is why the v6.0.1 body
supersedes it.

## 3. Consumer compatibility statements

Each row states what the tree permits a consumer to conclude. `LOCAL_PASS` means OAIF-owned checks only.

| Consumer situation | Compatible? | Basis in this tree |
| --- | --- | --- |
| Consumer validates a document whose `format` is `oaif/6.0.0` against `edition6/bundle.schema.json` | Yes, for the declared subset | `edition6/release.json` classifies that schema `normative`; CI checks ≥20 integer schemas for interoperable bounds |
| Consumer assumes `oaif/6.0.0` documents from `v6.0.0` equal those from `v6.0.1` | **No** | the bytes differ: the v6.0.0 body records that PR #508 integer bounds and PR #509 fixtures are absent from its ZIP; compare `bundle.schema.json` 59 388 B vs 60 597 B |
| Consumer applies an edition 5 `$id` (`…/schemas/4/…`) to an edition 6 document | **No** | different identity namespaces; `governance/edition5-scope.json` scopes edition 5 authority, and `edition6/release.json` designates the edition 6 normative set |
| Consumer migrates a contract with a meaning map and expects byte-identical JSON round-trip | **No** | `edition6/INTEGRATION.md`: the reversible subset restores the semantic object, not its original formatting |
| Consumer treats a `bindings/projections.json` row as protocol support | **No** | 25 rows are `LOSSY`/`CONDITIONAL`, each naming a lost obligation; `governance/compatibility.json` rules state a declarative binding mapping is not protocol compatibility |
| Consumer treats `bindings/catalog.json` rows as device support | **No** | all 15 entries are `state: EXECUTABLE_SLICE`, `evidence_basis: HOST_BINDING_ONLY` |
| Consumer relies on `conformance/vectors/**` for edition 6 semantics | **No** | the manifest's own disclaimer: matching every vector proves byte-identical canonicalisation and nothing else |
| Consumer needs the 13 `schemas/*.json`, 44 `conformance/**`, 8 `specification/**` or 15 `governance/**` files from a published ZIP | **Not available** | `OAIF-6.0.1.zip` carries 34 files and excludes those trees entirely (§7 of the audit) |
| Consumer needs a REUSE/SPTM completeness statement for redistribution | **Not available** | no `REUSE.toml` tracked; two extension records declare `EXTERNAL_SOURCE_UNVERIFIED`; see [known-limitations.md](known-limitations.md) §6 |
| Consumer infers production readiness from green CI | **No** | `edition6/release.json` keeps `publication: blocked`; `governance/production-readiness.json` excludes `independent_review`, `rights_clearance`, `production_release_authorization` from its own required set and states a local pass authorizes review of the specification only |

## 4. Machine-readable companion

`governance/compatibility.json` (`format: "oaif.compatibility/1"`) is the authoritative machine statement
of the compatibility rules and non-claims; this page is a human reading of it plus the measurements above.
Neither file is a compatibility certificate. `governance/capability-matrix.json` lists the 12 contract
capabilities and the five non-claims (`runtime`, `native-binding`, `protocol`, `hardware`, `product`).

## 5. What a tag or release does not mean

A git tag or a GitHub Release identifies bytes. It does not establish independent implementation,
certification, hardware qualification, or an owner publication decision — the tree records
`publication: blocked` at the exact revision `v6.0.1` targets. Record which revision supplied your files
and scope any verdict to it.
