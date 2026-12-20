# Third-party dependency inventory — 2026-12-20

Status: PROPOSED / REVIEW ONLY / NON-NORMATIVE. This directory answers the inventory half of audit
finding OAIF-QA-036 and nothing else. `third-party-inventory.cdx.json` is a machine-readable
third-party dependency inventory in CycloneDX 1.6 JSON. **It is not a rights clearance, not an
approval, not qualification evidence and not release evidence.** Every row carries
`oaif:inventory:rights-status = NOT_RECORDED`, and the global `rights_clearance` gate in
`governance/release-gates.json` remains the owner's to decide.

## Scope and figures

This document covers exactly the `name==version` pins of the two requirement files at the revision
this commit lands on, and nothing further. The inventory carries **76** components (**6** from `requirements.txt`,
**70** from `requirements-verification.txt`); **71** name an upstream license designation, **5** do
not (`canopen`, `eclipse-zenoh`, `pyclothoids`, `scenariogeneration`, `scipy`). Those
figures, the coverage claim and the unresolved names are re-checked against the pin files and
against this README by `tests/test_research_coverage_register.py`, which refuses a silent gap in
either direction.

`requirements-verification.txt` has 71 non-comment, non-blank lines but only 70 pins: line 41 is the
`-r requirements.txt` include, which is an option rather than a dependency. Counting it as a
dependency is how the earlier 71 + 6 = 77 arithmetic over-reported coverage by one.

## Provenance of the numbers

The document was produced by `build_third_party_inventory.py` in this directory from a snapshot of
Python Package Index JSON API records — one file per pinned distribution, named
`<distribution>-<version>.json`, fetched 2026-12-20. The snapshot holds 77 files: 76 versioned
records, one to each pin, plus the unversioned `scapy.json` latest alias, which agrees with
`scapy-2.8.0.json` on version and is therefore not a 77th dependency. The generator accepts an
unversioned alias only when it agrees with its versioned partner, and it refuses a pin with no
record, a record with no pin, a version disagreement, or a record filed under a name that does not
normalise to its own `info.name`.

The snapshot is **not** committed, and neither is the free text inside it. Three records hold entire
license bodies in `info.license` — scipy's alone runs to 45,519 characters and
`scenariogeneration`'s to 15,616 — and `governance/README.md` directs this repository to cite and
pin external material rather than copy it. So a field longer than a designation is recorded by character count and
SHA-256 (`oaif:pypi:license-field-chars`, `oaif:pypi:license-field-sha256`) and left out of the
document; the digest is of the value with whitespace runs folded to single spaces, not of its raw
bytes, and no row here quotes a license body.
Each component still fingerprints the record it was read from (`oaif:snapshot:record-sha256`), and
the whole snapshot is fingerprinted once more as `oaif:snapshot:records-sha256`
(`258d7ac4711c45ba87f29b96c600d764f2ff5d7e27933adc0ac05cd46ec71e09` for the 76 versioned records),
so the committed inventory names its evidence without reproducing it.

Reproduce the committed bytes — this is a pure function of the snapshot and the date, so the output
is byte-identical on any host holding the same records:

```sh
python research/third-party-inventory-2026-12-20/build_third_party_inventory.py \
    --cache /path/to/pypi-cache --snapshot-date 2026-12-20
```

Re-measure the snapshot itself when the pins move (needs network; write the files to a fresh dated
directory and point `--cache` at it):

```sh
mkdir -p /tmp/pypi-cache-$(date +%F)
python - | while read -r pin; do
    name=${pin%%==*}; version=${pin##*==}
    curl -fsS "https://pypi.org/pypi/${name}/${version}/json" \
         -o "/tmp/pypi-cache-$(date +%F)/${name}-${version}.json"
done <<'PINS'
$(grep -hE '^[A-Za-z0-9][A-Za-z0-9._-]*==' requirements.txt requirements-verification.txt)
PINS
```

## What each row establishes

`type`, `name`, `version` and `purl` identify one pinned distribution. `scope` separates the two
install paths: CycloneDX `required` is `requirements.txt`, the dependency set `pyproject.toml`
declares as the installable review tooling, and CycloneDX `excluded` is
`requirements-verification.txt`, whose own header says these are test-only and that OAIF authoring
does not require them. Per the specification, `excluded` means "not reachable within a call graph at
runtime" — it is a reachability statement copied from the file that declares the pin, and the
document says so on every row. It carries no legal meaning; the rights sentinel does that work.

The license fields record what the index's own metadata says, and only that:

- `licenses[].expression` — verbatim `info.license_expression`, an expression the upstream published
  itself. 42 rows.
- `licenses[].license.name` with `acknowledgement: declared` — verbatim `info.license` where it is a
  short designation. 29 rows.
- `licenses[].license.name = NOT_RECORDED` — the upstream named no terms this document can quote. 5
  rows, split by `oaif:pypi:license-terms-status` into two different kinds of gap. 3 carry
  `PRESENT-NOT-QUOTED`: `canopen`, `scenariogeneration` and `scipy` do state terms, but in a field
  holding a whole license body rather than a designation, so the value is fingerprinted and not
  copied. 2 carry `NOT_RECORDED` because neither license field holds anything: `eclipse-zenoh` ships
  `LICENSE` and `NOTICE.md` and two `License ::` classifiers without populating `info.license` or
  `info.license_expression`, and `pyclothoids` has no license field, no expression, no file and no
  classifier at all. The gate treats an empty `licenses[]` as a failure, so a gap is always a stated
  sentinel rather than a missing key.
- `oaif:pypi:license-files` and `oaif:pypi:license-classifiers` hold those signals verbatim. A file
  name and a classifier are evidence that terms exist; they are not a statement of what the terms
  are, and no expression is composed out of them.

The generator has no code path that maps a free-text name onto an SPDX identifier, and none that
infers terms from availability, from a repository URL, or from any other row. `pyclothoids` is the
one pin whose snapshot record carries no license signal in any of the three fields, so it is written
as a gap: nothing outside the cached JSON was consulted, and nothing here is filled in from what a
package's name or upstream suggests.

## What this does not establish

- **No dependency graph.** The requirement files declare direct pins only, and both carry transitive
  closures that pip resolves at install time (`onnxruntime`, `odxtools`, `pyxcp`,
  `home-assistant-chip-clusters`, `rosbags`, `cuda-bindings` and others name unpinned additions in
  their own comments). This inventory resolves nothing, so it emits no `dependencies` key at all
  rather than an empty one, which would falsely read as "no dependencies". Coverage here means the
  declared pin set, exactly, and nothing more.
- **No rights determination.** Copyleft declarations are recorded and left unresolved on purpose:
  `scapy` reads `GPL-2.0-only`, `pyxcp` reads `LGPLv3`, `python-can` reads `LGPL-3.0-only`,
  `asammdf` reads `LGPLv3+`, `eclipse-zenoh` ships EPL-2.0 and Apache classifiers without declaring
  either, and `asyncua` reads `GNU Lesser General Public License v3 or later`. Whether any of them is
  compatible with distributing OAIF is the owner's `rights_clearance` decision, and this file does
  not make it.
- **No vulnerability assessment.** `oaif:pypi:vulnerability-count` copies the length of the snapshot
  record's own advisory list at fetch time. It is a count, not a finding, and not a claim that a row
  is safe.
- **No release binding.** Artifact provenance for a shipped wheel or container is a separate object;
  this row set describes declared dependencies, not a build output, and it is not attached to any
  release record.

## Why CycloneDX rather than SPDX

CycloneDX 1.6 gives a free-text `info.license` value an honest home as `license.name`, while SPDX
2.3's `licenseConcluded` wants an expression and would push 29 verbatim declarations, and every
"no terms recorded" case, into the same `NOASSERTION` bucket — losing exactly the distinction this
inventory exists to draw. It also provides `properties`, which is where the pin file, line number,
record digest and rights sentinel live without inventing an extension namespace.

The output validates with zero errors against the published CycloneDX 1.6 JSON schema
(`https://www.cyclonedx.org/schema/bom-1.6.schema.json`, draft-07, SHA-256
`1ebcb88a2c845ecb6ff7bee7aeabdff9422cb0347f3d6875b241bd444b7e098f`, fetched 2026-12-20) using the
`jsonschema` version this repository already pins. That validation is a one-time measurement, not a
gate: the schema is not committed, and neither is the snapshot, so the automated check enforces the
structural invariants — exact pin coverage in both directions, per-file counts, a resolvable pin
citation and a scope on every row, each license entry equal to the designation the row records so
that no paraphrase can slip in unnoticed, and the rights sentinel — from the committed files alone.
That last distinction matters: the gate proves the document is internally consistent and covers the
declared set, not that a cached record still matches what the index serves today. Two of the schema's own constraints are worth stating because they shaped the
document: `externalReferences[].type` has no `purl` member, so the package URL lives only in the
component's `purl` field, and `license.id` validates against the bundled SPDX identifier list, which
is why no row uses it at all.
