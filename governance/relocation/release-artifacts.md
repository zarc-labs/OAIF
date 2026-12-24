# WP-19 release artifact set

Measured 2026-12-22 at baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c`. Registers and plans only:
nothing here is built, pinned or published by this lane, and no reviewer or release decision is recorded.

## 1. The artifact set, with the measured inventory

| # | Artifact | Contents at baseline | Authority that fixes it |
| --- | --- | --- | --- |
| A1 | **Specification bundle** | specification/ 12 markdown files (architecture, assurance, core, engineering-guide, extensions, future-interoperability, interoperability, profiles, references, requirements, review-values, semantics) | `governance/design-freeze.md`; obligation rows `specification/requirements.md:1-115` |
| A2 | **Schemas** | 15 `*.schema.json` + `profiles.json` + `README.md` in schemas/ | byte-locked by 560 digest pins; `schemas/interface.schema.json` is the dialect-3 authority |
| A3 | **Conformance corpus** | `conformance/manifest.json` + 35 `conformance/vectors/*.json`; tck/ 20 cases + 48 fixtures; `collection/dialect4/conformance-corpus.jsonl` 34 records | `oaif/tck.py`, `collection/dialect4/check_contracts.py:37` |
| A4 | **Generated representations** | `sdk/` 13 language trees, each `manifest.json` + representation file(s) | `oaif/sdk.py`, entry point `python -m oaif.sdk build` |
| A5 | **Freeze manifest** | `governance/baseline-4.0.0.json`: `format, status, source_revision, last_settled_verdict_run/tests/revision, verdict_at_source_revision, verdict_revision_relation, counts, files[559]` | `oaif/baseline.py`; name derived at `oaif/baseline.py:21` |
| A6 | **Completion register / dashboard** | `governance/completion-register.json` 477 rows, 793,859 B at this tip (476 rows, 786,373 B at `b3ee4be`; `PUBLICATION_LIMIT` is 1,000,000 B, so the headroom the earlier record called zero is 206,141 B); `governance/completion-dashboard.md` | `oaif/register.py`, `PUBLICATION_LIMIT` at `:1637` |
| A7 | **Release gate record** | `governance/release-gates.json`: 15 gates, `candidate_version 4.0.0`, `gate_state_provenance.self_attested = true`, `external_pinned_record = false` | `tests/test_release_gates.py` |
| A8 | **Changelog** | **ABSENT** — no `CHANGELOG.md` at the baseline | none; created by lane 4 |
| A9 | **Wheel + sdist** | exactly one of each, built per revision | `.github/workflows/verify.yml:329-330,336-338` |

## 2. Byte-identical reproducibility, and where it already holds

Three independent hash layers exist and the rebuild must keep all three rather than adding a fourth:

1. **Tree freeze.** `governance/baseline-4.0.0.json` records `{path, sha256, size}` for **559** tracked
   files, excluding itself (560 tracked − 1) at the `b2e702d` baseline it describes; re-measured 2026-12-23 at
   `446e1dd` the manifest carries **629** rows over **630** tracked files, so the formula holds and the counts do not. `oaif/baseline.py:21` derives the filename as
   `f"governance/baseline-{__version__}.json"`, and `oaif/baseline.py:297` refuses to write it into a
   dirty tree (`git status --porcelain --untracked-files=no` → "refusing to pin uncommitted bytes in a
   tracked file"). The requirement is therefore already mechanical: **a release artifact set is only
   reproducible if the tree that produced it is clean and named by revision.**
2. **Per-language manifest.** Each `sdk/<LANG>/manifest.json` pins every emitted file as
   `{octets, sha256}` — e.g. `sdk/PYTHON/manifest.json` `artifacts.oaif_contract.py.sha256`.
   `tests/test_release_gates.py` / OAIF2-098 require the tree to be a pure function of its inputs:
   "no clock, no host fact, no environment".
3. **Provenance pins.** Source-trace and crosswalk rows carry `git_blob_sha1`; collection/review-census-2f2a57f.csv
   is byte-frozen because it carries its own blob column. That instrument is no longer only a hand-assembled
   record: `tools/review_census.py [REV] --out governance/relocation/review-census-<sha7>.csv` regenerates it
   for any named revision, taking every figure from git objects rather than from the checkout — `git ls-tree -r -z REV`
   for the blob id, one `git cat-file --batch` stream for the bytes, each id then confirmed a second way from the
   same path — so a host whose line endings differ from the repository's cannot move `bytes` or `lines`. Its output
   is byte-stable for one revision: two runs hash identically (`python tools/review_census.py 2f2a57f | sha1sum`, twice).
   Measured against the committed instrument at `2f2a57f`, it reproduces **482 of the 483** rows field for field,
   including the single `trailing_whitespace_lines` hit and all 483 zero `marker_candidates`. The exception is
   `conformance/vectors/OAIF-CAN-009.json`: its row reads `lines=5` while the blob it names — the same
   `git_blob_sha1` the row carries, `492c0d0987dc08734c98b35e547cd7e798463024` — holds one LF-terminated line
   (`git cat-file blob 2f2a57f:conformance/vectors/OAIF-CAN-009.json | wc -l` → `1`), so those two figures do not
   describe the same object. The published 2f2a57f file is also not sorted as a whole: its first 449 rows are the
   parent tree's paths in sorted order, with no descent among them, and its last 34 are appended out of that order,
   with 14 descents inside that block.
   The split is verified rather than inferred — `git ls-tree -r --name-only ecc57329 | wc -l` returns 449 for the
   parent `2f2a57f` names, and those last 34 rows are exactly the 34 paths `2f2a57f` adds over it. This is the
   shape `REVIEW-2026-12-22.md` describes when it records reading 449 parent blobs and separately obtaining the
   SHA of 34 added branch files. The generator imposes one order instead (every row sorted by the UTF-8 bytes of
   the path), so a reader can diff two revisions' censuses positionally. `@identity tests/test_review_census.py`
   gates a published census against HEAD's tree in both directions and against HEAD's blobs; like the freeze
   manifest it excludes its own path, since a file cannot carry its own SHA-1, so the record measures the commit
   that lands the generator and is published in the commit after it. This says which mechanical scan ran over each
   blob and what it counted — it records no review, disposition, approval or reviewer, and it does not close the
   A01 row of `release-acceptance-matrix-4.0.0.md`, which remains for the owner's review to settle.

The reproducibility rule to state in the release record, verbatim as an acceptance item:

> Rebuilding the artifact set from the recorded `source_revision` with the recorded generator version and
> the two requirements files reproduces every file of A1–A7 byte for byte, and the rebuilt digests equal
> the `files[]` entries of A5 for every row -- 559 at `b2e702d`, 629 at `446e1dd`, the manifest covering the tree it was built over. A rebuild that differs in any octet is a different
> release, not a reproduction of this one.

Two measured obstacles, stated plainly rather than designed away:

- **`verdict_at_source_revision: false`.** The freeze record cites a verdict that settled at a *strict
  ancestor* (`verdict_revision_relation`), because a freeze can only cite a verdict that predates it. The
  release artifact therefore cannot be self-certifying at its own revision.
- **A patch release renames the manifest.** `oaif/baseline.py:21` interpolation puts the literal
  `baseline-4.0.0.json` in 76 places across 45 tracked files. Measured at commit `f1fbe14` on
  2026-12-22 with `git grep -o -F <literal> HEAD | wc -l` for occurrences and `git grep -l` for files;
  the line-counting form `git grep -c` reports 75 lines, because one line carries two occurrences. The
  count is pinned to that revision and is not self-consistent at the commit that publishes it: this
  bullet itself writes the literal once more, so a reader who re-measures gets a larger number than the
  one recorded here and should treat the command, not the figure, as the claim. Reproducibility of the
  artifact set is currently coupled to the release number, which is why `architecture-02-target.md:102` (recon note, never committed here)
  de-versions it. **Correction on 2026-12-22:** this bullet read "52 places across 33 files", a figure
  carried forward from a planning note and never re-measured against the tree; the census above replaces
  it, and the planning note carries the same correction.

## 3. The provenance rule for generated representations

Every generated representation must name, in its own manifest and in that manifest alone:

```
contract   : {source, id, format, version, sha256}      # the exact contract revision it was made from
generator  : {module, entry_point, package_version}     # who emitted it and at which version
toolchain  : {name, compile_commands, status, measured_on_this_host}
artifacts  : {<filename>: {octets, sha256}}             # every byte it wrote, no omissions
```

`sdk/PYTHON/manifest.json` already does exactly this — `contract.source = "examples/structured_data.yaml"`
with its sha256, `generator = {module: "oaif/sdk.py", entry_point: "python -m oaif.sdk build",
package_version: "4.0.0"}`, and `toolchain.status = "GENERATED_NOT_COMPILED"` with
`measured_on_this_host: false`. That is the rule to generalise, not a new invention. Three obligations
follow from it:

1. **No build fact without a build.** A generator may state `GENERATED_NOT_COMPILED`; it may not state a
   compiler version it did not run. `tests/test_release_gates.py:229` / OAIF2-098's
   `test_no_tree_states_a_build_fact` is the existing enforcement.
2. **Losses are declared per representation.** `sdk/PYTHON/manifest.json` carries `losses[]` (e.g. `int16`
   → "python int is unbounded… enforced by the emitted check rather than by the type"), `not_expressed[]`
   (`profiles`, `facets`) and `refusals[]`. A representation that expresses everything is a representation
   nobody built.
3. **One source of truth per pin.** `tests/test_native_bindings.py:643-649` refuses a digest that appears
   in more than one tracked file. The same rule should govern the release manifest: a hash recorded twice
   drifts.

## 4. Do generated artifacts ship, or do consumers regenerate them?

Measured answer: **almost nothing generated ships today.**

- The wheel carries only `oaif/*.py` + `dist-info`: `.github/workflows/verify.yml:345` refuses members outside the package,
  `:347` refuses **any non-`.py` file inside the package**, `:348` requires the package members to equal
  the tracked set, `:358` requires `top_level == ["oaif"]`, and `:360-366` compares each shipped file
  against the **`git` blob at HEAD**, not the working tree, "so a dirty checkout cannot pass as
  commit-bound".
- The sdist is *not* a data bundle either: `.github/workflows/verify.yml:395` refuses DATA_DIRS members that were staged
  into the archive root, with the single documented exemption for tests/ — the suite is what a reviewer
  runs. Measured there: setuptools stages 68 tests/ members and no other DATA_DIRS member.
- Consequently A1–A4 reach a consumer **only through the checkout**, i.e. from the git object at the
  recorded `source_revision`. `pyproject.toml` ships no package data for them, because
  `tests/test_packaging.py:226-227` (`test_pk_declared_data_dirs_equal_the_ones_the_code_opens`) forbids
  `DATA_DIRS` and what the code opens from drifting apart, and `oaif/contract.py:36` keeps the tuple the
  workflow reads.

Recommended posture, which is what the tree already supports:

1. **Ship the bundle, not the outputs.** Publish A1–A7 as a single revision-pinned **specification bundle**
   attached to the release, plus the wheel/sdist built at `.github/workflows/verify.yml:345-366`. The bundle's own manifest
   lists every member with `{octets, sha256}` and names `source_revision` and `baseline.json` digest.
2. **Regenerate language representations at the consumer.** A4 is derived from a contract revision by a
   versioned generator with a recorded entry point, so it is reproducible and does not need to ship;
   shipping it would create a second authority beside A5. Ship the *generator version*, and require
   consumers to run `python -m oaif.sdk build` and compare against the manifest's `artifacts[]`.
3. **Never ship a representation that names a build fact it has no evidence for** (§3.1), and never ship a
   native realization into the contract-only artifact — `oaif/extensions.py:194,209` already denylists
   `socket`, `subprocess` and `ctypes` for extension authors while 6 native modules import them at 11 sites.
4. A8 (`CHANGELOG.md`) must be **generated from the release records**, not hand-kept, and it is currently
   **ungated**: `tests/test_version_authority.py` scans only
   `IDENTITY_TREES = ("oaif","schemas","bindings","examples","governance")`, so a root `VERSION`,
   `CHANGELOG.md` and docs/ fall outside the identity gate. Record that widening as a wave-3 item rather
   than trusting prose.

## 5. Size ceilings the artifact set must live inside

| Ceiling | Value | Measured position |
| --- | --- | --- |
| `oaif/contract.py:38 MAX_BYTES` | 1,048,576 | the per-artifact bound; imported by `oaif/artifacts.py:19`, `oaif/payload.py:4`, `oaif/digest_index.py:89` |
| `oaif/register.py:1637 PUBLICATION_LIMIT = 1_000_000` | 1,000,000 | register is 786,373 → **213,627 B free**; `:1750` refuses on overflow. Measured 2026-12-22 after the owner decoupled the bound from `MAX_BYTES`; this row formerly read `= MAX_BYTES * 3 // 4` = 786,432 with "267 B free", a figure the register never had (it had 59 B) |
| Tracked tree | 10,101,237 B / 560 files at `b2e702d` (`baseline-01-reference.md:37` (recon note, never committed here)); 630 files at `446e1dd` |

Two consequences for WP-19 specifically: (a) the release manifest cannot grow by adding rows — it can only
grow by replacing them, which is why `WP-21`'s path lengths matter more than its layout; (b) any new
release artifact that the package must *read* joins `DATA_DIRS` and therefore re-opens the packaging lock,
so new artifacts belong outside `DATA_DIRS` (see `destination-decision.md` §2) or arrive as generated
output of an existing directory.

## 6. Not verified

No hosted build was executed by this lane: whether the CI wheel/sdist audit passes on this branch is
`NOT_VERIFIED`, and `governance/release-gates.json`'s own provenance says every gate state there is
`self_attested: true` with `external_pinned_record: false`. The bundle format above is a proposal, not an
admitted schema; schemas/ holds no release-bundle schema at this baseline (`NOT_OBTAINED — the bundle
schema does not exist in this tree; authoring owner: the wave that owns schemas/`).

Citation note (`SHARED-WAVE2.md` C-6): `tests/test_architecture_inventory.py:42-43` verifies `` `path:line` ``
citations only for allowlisted first segments, so the `collection/…` and `research/…` citations above
are **silently unchecked** by the suite. That is a defect to fix in wave 3, not a reason to drop evidence.
