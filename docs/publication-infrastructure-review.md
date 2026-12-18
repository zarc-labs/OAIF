# D09 publication-infrastructure review record (draft, non-normative)

Status: DRAFT REVIEW RECORD. Nothing in this document is a normative
specification, a release authorization, a rights clearance, a license grant,
or an adoption decision. Formal approval and independent human review can only
be performed and recorded by authorized people; no track or tool claims them.

## Scope

Track D09 (plan section 6.9: governance, publication and adoption) adds
OAIF-only publication infrastructure as NEW draft modules. All pre-existing
governance modules remain read-only references; the licensing policy JSONs and
blob-pinned registers remain CONTROLLED and are referenced read-only by digest.
Programme E track E08 owns `release_sync_manifest.py` / `compatibility_matrix.py`
and the `release-sync-*` / `compatibility-*` prefixes; D09 does not touch them.

## Added modules (all deterministic, all draft/non-normative)

1. `governance/release_manifest.py` — builds and verifies a deterministic
   release manifest for an exact committed OAIF revision: every tracked blob
   with path, git blob OID, byte count and SHA-256, plus a content digest.
   Outputs are canonical JSON (sorted keys, trailing LF). No wall-clock data;
   identity derives solely from the exact commit and blob content. A manifest
   is a content inventory, never a release authorization.
2. `governance/sbom_generator.py` — builds and verifies a deterministic
   SPDX-2.3-style review SBOM for an exact committed revision. Every licensing
   field is NOASSERTION: no license conclusion, rights clearance, license
   grant, or production qualification is asserted. The creation timestamp is
   derived from the source commit epoch for reproducibility.
3. `governance/provenance_recorder.py` — records and verifies deterministic
   UNSIGNED review provenance for a subject at an exact commit: subject
   digests, committed-tree match where applicable, and builder identity
   (committed vs executed bytes of the recorder itself). Signature is NONE and
   source authentication is NOT VERIFIED; signing and authentication remain
   owner-gated acts.
4. `governance/publication_checklist.py` — validates a draft publication
   checklist directory (manifest + SBOM + provenance + checklist JSON) against
   an exact commit and pins the controlled licensing policy records by digest,
   read-only. Owner-gated items (independent human review, rights clearance,
   license grant, release authorization, adoption decision) are always
   reported NOT_RECORDED. `--require-publication` exits 2: publication is
   never authorized by this tool. A complete checklist means "draft artifacts
   are internally consistent", never "publication is authorized".

## Determinism and round-trip properties

- `release_manifest build` twice on the same commit yields byte-identical
  output; `verify` recomputes from the exact commit and rejects any deviation
  (including content-digest tampering and wrong-revision manifests).
- `sbom_generator build/verify` behaves identically.
- `provenance_recorder record` twice on the same commit and subject yields
  byte-identical output; `verify` rejects a changed subject or record.
- `publication_checklist` verifies all three artifacts in one pass and reports
  per-item status.

## Versioning-policy proposal (non-normative)

Proposed, unapproved direction only: OAIF review artifacts should carry an
exact-commit identity (commit SHA + content digest) in every publication
artifact; version labels for future admitted releases remain undecided and
approval is an owner act. No version is approved here. Version approval,
namespace/trademark clearance, and release authorization stay with the owner.

## Adoption boundary

"Adoption" in this track stays software-scope: repository-internal review and
publication-readiness tooling only. No marketplace, no third-party adoption
claims, no consumer cutover.

## Gates and boundaries respected

- `governance.release_readiness --require-production` and
  `governance.draft_admission --require-production` still exit 2 (verified
  post-change; see `docs/track-reports/publication-infrastructure-track-report.md` for verbatim totals).
- No existing governance module, policy JSON, or blob-pinned file was edited.
- The disposition ledger received append-only entries for the D09 files.