# Specification implementation guide (for independent implementers)

Measured at `origin/pre-main` = `9d48210b6fa6d75092d448657a5715a930abe3d0`, 2026-12-30.
Audience: an engineer implementing an **independent** OAIF reader/writer/validator, or admitting an
existing contract document set to the OAIF 6 rules, without depending on this repository's authors.

This guide tells you what to build and what you may then claim. It grants no approval. Completing it
produces a self-assessed implementation, not an admitted, certified or qualified one.

## 1. Get the right bytes and pin them

Three acquisition routes exist; they are not equivalent.

| route | what you get | measured caveat |
| --- | --- | --- |
| Git tag `v6.0.1` / commit `1114e5a2ac7ad6d445b9a4d613cb460302673de8` | the full 177-path tracked tree | a tag is not an authorization; `edition6/release.json` at that commit reads `publication: blocked` |
| GitHub Release asset `OAIF-6.0.1.zip` | 34 files: `LICENSE`, `NOTICE`, `README.md`, `RELEASE_CHECKLIST.md`, `RELEASE_NOTES.md`, `SHA256SUMS`, `VERSION`, all 26 `edition6/*` files, `examples/temperature.json` | excludes `schemas/`, `conformance/`, `specification/`, `governance/`, `bindings/`, `examples/` (19 of 20), `extensions/`, `docs/`, `distribution/` — see [../distribution/audit-2026-12-30.md](../distribution/audit-2026-12-30.md) |
| `distribution/` at a repository revision | the declared Genesis distribution manifest for the full spec set | this directory is the definition produced by this lane at `9d48210b`; it is not itself a published release asset |

Verify before use. From the release directory: `sha256sum -c OAIF-6.0.1.zip.sha256` (the published
sidecar digest is `a37e22fa042b4631cbefda4a3c47fb61465ff70d16333039b9f01f60cdffeb8a`, which matches the
bytes measured on 2026-12-30), then `sha256sum -c SHA256SUMS` inside the extracted directory. The inner
manifest lists exactly the files present (34 entries, 0 gaps, 0 mismatches at `v6.0.1`). File checksums
establish byte agreement only.

## 2. Read the normative set, and only what it says is normative

[../edition6/release.json](../edition6/release.json) is the authority map. Files it classifies
`normative` at this revision: `edition6/LANGUAGE.md`, `edition6/README.md`,
`edition6/bundle.schema.json`, `edition6/result.schema.json`, `edition6/example-leaves.json`.
Everything marked `informative` (including `edition6/INTEGRATION.md`, `mappings.json`, `profile.json`,
`genesis-zonal.json`, `typed.json`, `links.json`, `sessions.json`) describes intent or examples and cannot
define requirements. `conformance` and `control` classes are named in the same map.
The language definition is
[../edition6/LANGUAGE.md](../edition6/LANGUAGE.md), whose sections are: Document grammar · Definitions and
values · Interaction, state and composition · Profiles and projections · Change rules · Release
clarifications. Admission rules and their verification commands are in
[../edition6/README.md](../edition6/README.md).

## 3. Structural surface you must implement

`edition6/bundle.schema.json` is JSON Schema **draft 2020-12** (`$schema` measured), root `type: object`,
`required: ["format", "contract"]`, with 17 `$defs`:

```text
contract, member, mapping, service, delivery, timing, node, deployment, package,
inventory, update, assurance, privacy, model, registry, typeName, definition
```

Implement these properties exactly, because the conformance corpus exercises them individually:

- **Interoperable numeric bounds.** `edition6/bundle.schema.json` and `edition6/result.schema.json` pin
  integer members to `−9007199254740991 … 9007199254740991` and cap float members to finite IEEE-754. The
  repository CI gate iterates every `"type": "integer"` subschema in those three files, asserts
  `maximum == 2**53-1`, validates the bound and rejects `bound + 1`, and requires at least 20 such schemas
  (`.github/workflows/edition6.yml`, "Check interoperable integer boundaries"). Reproduce that probe: it
  is the cheapest way to find a language implementation that silently accepts non-exact integers.
- **Canonical JSON.** If you emit or compare documents, conform to `conformance/manifest.json`
  (`oaif-canonical-json/1`): object keys sorted by code point, compact separators, UTF-8 without
  non-required ASCII escaping, array order preserved, lowercase hex SHA-256 over the document with a
  single trailing LF as file delimiter. Its 37 vectors (23 `ACCEPT` / 14 `REFUSE`) pin exact digests.
  The pinned verifier additionally uses RFC 8785 canonical JSON digests for review subjects
  (`RELEASE_CHECKLIST.md`).
- **Contract identity.** `format` (`oaif/6.0.0` here) plus `contract.id` and `contract.version`. Do not
  couple the consumer contract version to an OAIF release; see
  [compatibility-matrix.md](compatibility-matrix.md) §1 row 7.

`edition6/result.schema.json` is draft 2020-12 with 15 required fields —
`format, edition, level, specification, verifier, contract, bundle, profiles, run, attempt, outcome,
checks, limitations, evidence`. If you publish a conformance result, that envelope is the portable form;
note that `run`, `attempt`, `verifier` and `limitations` are **required**, so a result without revision
and attempt binding is not schema-valid.

## 4. Conformance corpus mechanics

[../edition6/cases.json](../edition6/cases.json) holds 219 records shaped
`{id, example, expect, set}`:

- `example` names a base document in `edition6/` (for instance `speed.json`),
- `set` is a path→value override map such as `{"contract/members/0/type": …}` (7 records override nothing),
- `expect` is a verdict token. Only **37 of 219** expect `PASS`; the other 182 expect a named refusal or
  limitation class across 71 further tokens (`EDITION` 32, `MISSING_LOSS` 31, `SELECTOR` 30, `SCHEMA` 14,
  plus `UNKNOWN_LEAF`, `RANGE`, `DENIED`, `RESUME`, `SEMANTIC_DRIFT`, `DEADLINE`, `CAPACITY`, `REPLAY`,
  `LINK_CYCLE`, `SESSION_STATE`, …).

**Corpus shape is a deliberate signal: the specification is mostly about refusing things.** An
implementation that accepts everything is wrong on 182 of 219 records. Build your harness to report the
expected token, not merely accept/reject; a generic "invalid" is not a pass. Companion corpora:
`edition6/profile-cases.json` (75 records, matching the 75-record `edition6/profile.json`) and
`edition6/result-cases.json` (8 records).

## 5. Reference commands (pinned verifier, not OAIF runtime)

OAIF contains no runtime. The checker is external. From an OAIF checkout with the verifier at the pinned
revision:

```sh
python -m pip install jsonschema==4.23.0 rfc8785==0.1.4
python verifier/edition6/check.py test edition6
python verifier/edition6/check.py validate edition6 edition6/vehicle.json
python verifier/edition6/check.py diff edition6 edition6/speed.json edition6/vehicle.json
python verifier/edition6/integrated.py edition6
python verifier/edition6/results.py edition6 evidence/result.json evidence/speed.json evidence
```

These are the commands the repository CI runs
([../.github/workflows/edition6.yml](../.github/workflows/edition6.yml)). Scope any verdict you obtain to
its revision, fixture set, and documented subset. The additional legs (KUKSA, ROS 2, uProtocol, VSS) are
host-conditional — they need Docker, `grpcio-tools`, and external checkouts. If you cannot run them, say
`NOT_RUN`; never record a skipped limb as a pass.

## 6. Migration and mapping duties

- Migration is a rehearsed subset only; see [migration-5-to-6.md](migration-5-to-6.md). Your meaning map is
  an input you own (`edition6/meanings.json` is the single 1-entry example).
- [../edition6/mappings.json](../edition6/mappings.json) carries 32 mapping subsets;
  `bindings/projections.json` carries 25 rows all classified `LOSSY` or `CONDITIONAL`, each naming required
  metadata, refusal conditions, and the obligation that is lost. If your consumer relies on a lost
  obligation, the projection must refuse. Do not convert a declared mapping into an interoperability claim.
- `bindings/catalog.json` has 15 entries, every one `EXECUTABLE_SLICE` / `HOST_BINDING_ONLY`. No device or
  supplier qualification is recorded for any of them.

## 7. What you may and may not claim

| Claim | Permitted? | Why |
| --- | --- | --- |
| "My implementation passes the edition 6 vector set at revision X" | Yes, scoped to X, its fixtures, and the run/attempt record | reproducible from the pinned verifier |
| "My implementation is OAIF-conformant" without naming a revision and subset | **No** | `governance/compatibility.json` rules tie compatibility to declared identity and admitted members |
| "OAIF approved / certified my implementation" | **No** | no approval mechanism exists in this repository; `edition6/release.json` decisions are all `pending` |
| "My mapping proves protocol compatibility with SOME/IP / DDS / uProtocol" | **No** | `governance/compatibility.json` `non_claims`: runtime, SDK, hardware, product compatibility are not claimed; projections are declarations |
| "CI is green, therefore production-ready" | **No** | `governance/production-readiness.json` excludes independent review, rights clearance and production authorization by design |

## 8. Rights hygiene for redistribute rs

`LICENSE` is Apache-2.0 and [../NOTICE](../NOTICE) states that external standards referenced by a
declarative mapping remain their owners' property and that OAIF neither redistributes their specifications
nor claims endorsement. Two extension records in `extensions/records/` declare
`redistribution: EXTERNAL_SOURCE_UNVERIFIED`. If you transcribe an external table into a contract, pin the
edition and the licence expression in your own record — `extensions/records/*.json` shows the expected
shape (`licence`, `provenance`, `redistribution`). No REUSE or SPDX completeness statement exists in this
repository; see [known-limitations.md](known-limitations.md) §6.

## 9. Reporting to the project

Open a specification issue with contract version, source digest, synthetic inputs and reproduction steps
([../SUPPORT.md](../SUPPORT.md)); use the [../CONTRIBUTING.md](../CONTRIBUTING.md) route for changes.
Include the exact `subjectDigest` you validated. Do not attach restricted supplier definitions or real
vehicle data. An issue about your implementation is not an admission of it.
