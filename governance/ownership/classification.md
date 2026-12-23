# Contract copy, contract mirror, and where private detail stays

Authored 2026-12-22 in lane W2-D against baseline
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`. Work package 17 support. This file is a classification
rule, not an approval, and it records no reviewer. Every figure below carries the command that
reproduces it.

The register in this directory depends on this distinction: OAIF may *describe* an external or
downstream surface, and it may *consume* a pinned one, but it must not silently acquire a copy it
will later mistake for an authority.

## 1. Four kinds of bytes, and the test that separates them

| Class | Defining test | Who may edit it | Authority | Example measured at this baseline |
| --- | --- | --- | --- | --- |
| **Independently authored normative spec** | A human or a delegated agent wrote the bytes *as the thing itself*; the file's own document declares it is what a checker validates against, and no generator in the tree can reproduce it. | The role that owns the artifact, through change control | It is the authority | `specification/architecture.md`, `specification/core.md`, `schemas/interface.schema.json`, the 25 files under `collection-4.0.0/contracts/` |
| **Generated projection** | A declared generator entry point in this repository reproduces it byte-for-byte from a named source contract, and a digest pins it. | Nobody; you change the source and regenerate | Derived from its source, never independent | `sdk/*/manifest.json` and its representation files, 13 of 13 declaring `generator.entry_point` = `python -m oaif.sdk build` |
| **Mirrored copy in a consuming repository** | Bytes reproduced from *another* repository's pinned revision, carried so the consumer can work offline. It has a pin, a digest and a vendor manifest pointing outward. | The consumer, only by re-vendoring from a new pinned revision | Upstream holds authority; the copy holds none | zarc-labs/ZARC at commit `aaae1b10` → `docs/upstream/oaif-2.0.0/`, 5 prefixes, 26 artifacts, pinned to OAIF `932cdee` |
| **Private implementation detail** | The artifact exists to make one repository's build, tests or runtime work, and its correctness is only meaningful inside that repository. | Its originating repository, freely | Its originating repository, exclusively | oaif/ the reference checker and `tests/`, both named in ZARC's pin as `vendor_excludes` |

### 1.1 The discriminator, stated as a question you can actually ask

For any candidate file, ask these in order and stop at the first answer:

1. **Is there a writer?** Search the tree for code that opens the path for writing. If a generator
   emits it, it is a *projection*, whatever its prose claims. This is how `sdk/` was classified
   below, and it is the only test in this list that can be run mechanically today.
2. **Does it carry a digest of something else?** A manifest that pins another file's SHA-256 is a
   mirror or a projection record, not an authority. `sdk/PYTHON/manifest.json` pins
   `oaif_contract.py` at `ad6e981b…` and its round-trip source at
   `examples/structured_data.yaml`; ZARC's pin carries `manifest_sha256`
   `b2ada6b4…` for `governance/baseline-2.0.0.json`.
3. **Does it declare its own source, and is that source in another repository?** Then it is a
   *mirror* and authority lives elsewhere, unconditionally.
4. **Would a checker in this repository fail because of it?** Authored normative specs are the ones
   the specification suite cites. ZARC's `tests/test_oaif200_canonical_anchors.py` reproduces 31
   upstream anchor values — that is an *absence* of authority in the copy and a re-assertion of it
   upstream.

## 2. Measured: the SDK trees are not contract-derived from the collection

This matters because an ownership claim of the form "OAIF supplies the estate's shared contract
representations" would be supported by `sdk/` if `sdk/` were generated from the collection. Measured,
it is not.

```
ls sdk/ | wc -l                                          -> 13
grep -l 'collection-4.0.0' sdk/*/manifest.json | wc -l   -> 0
python -c "import json,glob,collections; print(collections.Counter(
    json.load(open(p,encoding='utf-8'))['contract']['source'] for p in glob.glob('sdk/*/manifest.json')))"
  -> Counter({'examples/structured_data.yaml': 13})
python -c "import json,glob,collections; print(collections.Counter(
    json.load(open(p,encoding='utf-8'))['contract']['id'] for p in glob.glob('sdk/*/manifest.json')))"
  -> Counter({'org.example.structured_data': 13})
grep -n 'SOURCE_CONTRACT' oaif/sdk.py                    -> 49, and 883, 935, 992
```

`oaif/sdk.py:49` reads `SOURCE_CONTRACT = "examples/structured_data.yaml"`. Zero of 13 SDK manifests
mention collection-4.0.0/ and all 13 name a single `org.example.*` demo contract. Therefore:

- **The 13 SDK trees are projections of one example contract, not representations of the 25 shared
  contracts.** No consumer obtaining `sdk/RUST/` or `sdk/JAVA/` receives anything derived from the
  collection.
- **The correct disposition is disclosure, not silent expansion.** All 13 manifests already declare
  `contract.id`, `contract.source`, `contract.sha256`, `generator`, `losses`, `not_expressed` and
  `toolchain.status` = `GENERATED_NOT_COMPILED`, so the scope is stated in the artifact. The wave-2
  design's fork F-2 (re-emit all 13 trees from the 25 collection contracts, or keep the demo and
  re-declare its scope) is an owner decision and this file takes neither side; it records that
  option B is the one the bytes currently support.
- **A real gate is available here and is deliberately not built in wave 2.** See §5.

## 3. The private-detail rule

> Implementation detail that exists to serve one repository's build, tests or runtime stays in that
> repository. It is not a contract, it is not vendored, and its absence from a mirror is a correct
> state rather than a gap.

This rule is not an invention of this file. It is already operating, measured from the estate in zarc-labs/ZARC, branch `pre-main`, commit `aaae1b10`, read from a
committed object:

```
git -C ../ZARC show HEAD:docs/oaif-2.0.0-candidate-pin.json
  vendor_excludes: ["oaif/", "tests/"]
  vendor_prefixes: ["schemas/", "specification/", "examples/", "bindings/", "governance/"]
  vendor_root: "docs/upstream/oaif-2.0.0"
  vendor_exclude_reason: "Upstream reference implementation and its private unit tests are not
    vendored, so ZARC cannot inherit a duplicated validator or depend on the upstream authoring
    framework at runtime."
  authority.interface_semantics: "zarc-labs/OAIF at candidate_commit"
  authority.duplicate_canonical_contract_model_in_ZARC: false
  authority.product_engineering_requirements_traceability_evidence_runtime: "zarc-labs/ZARC"
```

**Correction on 2026-12-23 (owner decision N1, portable provenance).** Two things were measured while the
command above was made runnable away from the machine it was written on. First, the path it named was
wrong: the governance record `docs/governance/oaif-2-0-0-candidate-pin.json` carries schema
zarc.oaif-candidate-pin/1 and the 26 artifacts counted in §1, but none of the fields printed above — a
`git show aaae1b10:docs/governance/oaif-2-0-0-candidate-pin.json | grep -c vendor` returns 0 lines. The
vendor_excludes, vendor_prefixes, vendor_root, vendor_exclude_reason and authority.* values quoted above
come verbatim from the sibling record `docs/oaif-2.0.0-candidate-pin.json` (schema
oaif.consumer-review-pin/2), the second pin that the ownership register already enumerates, and the
command is corrected to that path. The quoted values themselves are unchanged; nothing in §3's argument
moves. Second, provenance: the recorded commit `aaae1b10675ec16f3176cd98f393c5fce9062a19` was the tip of a
local clone of zarc-labs/ZARC on branch `pre-main` and is not reachable from the remote — as measured on
2026-12-23, `origin/pre-main` sits at `167d1a43` with 9 local commits ahead of it and diverged, so the
remote answers 422 for that SHA. The carrier file's blob is nevertheless byte-identical at both
(`bf10b4817fff66dcc81d16b22734d835a5c860b1` from `git rev-parse` and from the contents API), so the fields
above reproduce from a fresh clone of zarc-labs/ZARC at its `pre-main` tip; the SHA stands as the record of
what was read, not as a pointer a reader can resolve.

Three consequences OAIF must honour:

1. **The reference checker is OAIF's private detail.** oaif/ is 53 tracked files
   (`git ls-files oaif | wc -l` → 53 at this baseline) and 21 of them are the native campaign the
   design quarantines. A consumer that copies oaif/ gets a validator it cannot maintain and a
   runtime dependency on the upstream authoring framework. ZARC's pin already refuses it. OAIF must
   not accept a contribution whose premise is that a consumer forked the checker, and must not treat
   a consumer's differing checker as a contract divergence.
2. **Tests are private to their repository even when they cite the shared contract.** The estate's
   test inventories are not comparable and must not be summed: OAIF's consolidated CI executes 949
   of 1,011 methods on this branch, ZARC's pin records 87 tests in one upstream run and 83 in
   another, and Studio's own suite is a Node pipeline. A cross-repository count that mixes these is
   wrong regardless of direction. Re-measured 2026-12-23: the pair above is the `b2e702d` snapshot,
   not a present ratio. The tree now defines 1,011 `def test_` methods across 75 `tests/test_*.py`
   modules, and the newest settled consolidated verdict (run 51241348220 at
   `7f3c9ff6eaf08198f46935c2b05c7613f5269b58`) reports `Ran 1008 tests in 271.404s` then `OK` -- 1,008
   because the three gates added since that revision are not in its checkout. So the ratio the F-6
   decision expected (949 of 1,011) never held: the fold landed and the verdict runs every method the
   tree defines at the revision it settles. The rule this item states is untouched by that -- it
   never depended on the numbers being current, only on the three inventories being unlike.
3. **A consumer's own domain code is never OAIF's contract, however contract-shaped it looks.**
   ZARC's pin states `duplicate_canonical_contract_model_in_ZARC: false` — the estate has already
   made this commitment, and OAIF's side of it is to not ask ZARC to move that code upstream.

The inverse also binds OAIF: `governance/completion-register.json`,
`governance/baseline-4.0.0.json` and research/ are OAIF's authoring and evidence machinery. They are
not the shared contract. A consumer that vendors governance/ — as ZARC's `vendor_prefixes` currently
does — is vendoring a directory that mixes shared authority (`release-gates.json`) with private
records (the 786,165-byte register and the 559-digest freeze manifest, measured at
`ls -l governance/completion-register.json`; re-measured 2026-12-23 at `446e1dd` the register is 789,049 B
and the manifest carries 629 `{path, sha256, size}` rows over 630 tracked files, itself excluded). Recording that as a defect against the vendor list, not
against OAIF's layout, is W2-G's relocation question; this lane flags it in §5.

## 4. ZARC-Studio's `sdk/` is a generated-and-shipped mirror

Read in a clone of zarc-labs/ZARC-Studio, branch `main`, at commit `2c2f0e1344e95c3869cbfe4859127544c7c69b78`
(reachable on the remote as of 2026-12-23), clean worktree:

```
git -C ../ZARC-Studio show 2c2f0e1344e95c3869cbfe4859127544c7c69b78:sdk/sdk-manifest.json
  schema: 1
  product: "zarc-studio-sdk"
  version: "3.0.1"
  revision: "9d2ba59bff723613b5c2c098caac795b609a3f26"
  generated: "2026-12-22"
  generatedFrom: "commit date of revision 9d2ba59bff…; reproducible, not a build timestamp"
  publicModules: [ {path, exports[]} … ]        # a declared allowlist, not the whole tree
```

The directory declares itself generated, names the revision it was generated from, and enumerates its
public surface module by module. Therefore:

- **Never hand-edit `ZARC-Studio/sdk/`.** A hand edit produces bytes that no revision regenerates, so
  the next generation silently reverts work that a reviewer had already seen. It also breaks the
  manifest's own claim about which revision the shipped bytes came from, which is the only provenance
  the consumer has.
- **A fix goes to its source, or the generation is re-run.** The same rule OAIF already states for
  its own projections at `oaif/sdk.py:879`, which emits the line
  "Do not edit: manifest.json pins the digest of this file, so a hand edit is" — detectable rather
  than merely discouraged. Studio's manifest achieves the same effect with a declared `publicModules`
  surface and a pinned `revision`.
- **Studio's `sdk/` is not the same artifact class as Studio's vendored OAIF subset.** The pin records
  its vendored subset at `docs/upstream/…` / `examples/oaif-2.0.0/` (43 files, per its own record, with
  no governance/ directory) — an outward-facing mirror of another repository. `sdk/` is a generated
  *product* artifact of Studio itself. Conflating the two would put Studio's shipped SDK under OAIF's
  authority, which nothing supports.
- **The same class applies to generated output inside OAIF**: the collection's 25 `dialect4/` copies,
  the `standards-crosswalk.json` family entries reached through `build_records.py`, and
  `governance/completion-register.json`. All are regeneration targets; no lane may hand-edit them.
  Two exceptions are authored inputs, not output, and must never be "regenerated" —
  `governance/capability-matrix.json` and `governance/architecture-coverage.json` have no writer
  anywhere in the tree, which the repository admits at `tests/test_evidence_classes.py:167`.

## 5. The check this document wants, and does not have

`CHECK_NOT_IMPLEMENTED` — wave 2 implements no automated check by design. The assertions W2-D wants
in wave 3, joined to existing `OAIF2-*` obligation rows rather than adding new ones:

1. **SDK non-derivation is stable.** *Assertion:* for every `sdk/*/manifest.json`,
   `contract.source` is `examples/structured_data.yaml` and no manifest, representation file or
   emitted comment contains the substring `collection-`. *Would fail today if* someone hand-edited a
   manifest to claim collection derivation. *Joins* the packaging/authority obligations that already
   enumerate `sdk/`. This is the assertion that keeps §2 true instead of merely true now.
2. **No hand-edited generated file.** *Assertion:* for every path a generator in this repository
   declares as output, recomputing the generator's own digest set reproduces the committed bytes; a
   mismatch reports the path and the generator entry point. *Joins* the existing digest-pinning
   obligations. This item's budget warning is superseded: measured 2026-12-23 at `446e1dd`: the register is 789,049 B, **210,951 B inside** `oaif/register.py:1637 PUBLICATION_LIMIT = 1_000_000` and the register is 2,617 B over
   the 786,432-byte derived cap that owner decision F-8 (`e3b7d5e`, 2026-12-22) decoupled the bound from `MAX_BYTES`, replacing the derived `MAX_BYTES * 3 // 4` = 786,432 replaced, so space is not what a wave-3 check would run out
   of. The rule it was protecting survives in a narrower form: an enabling check must not add register
   rows as a side effect, because rows are evidence claims, not implementation notes.
3. **The estate's pins are recorded, not assumed.** *Assertion:* a wave-3 check reading
   `governance/ownership/register.json` requires every entry to have `source_status` in
   {`OBTAINED_AT=…`, `SECONDARY_ONLY`, `NOT_OBTAINED`}, a named `owning_role`, and a `required_by`
   date; and requires every `OBTAINED_AT=` value to resolve to a real commit object reachable in the
   named sibling checkout. This is what stops the register decaying into plausible prose.
4. **Private detail stays private.** *Assertion:* no file under oaif/ or `tests/` is cited as the
   *authority* for a contract's meaning anywhere in specification/, `schemas/` or
   collection-4.0.0/. Prose may point at a checker for mechanics; authority must point at the
   specification.

## 6. Two limitations of this document, stated plainly

- **Citations to `collection-4.0.0/…` are not machine-checked.** `tests/test_architecture_inventory.py:42-43`
  `CITATION` only recognises a `path:line` form whose first segment is one of
  `oaif, schemas, tests, specification, governance, research, bindings, conformance, .github`.
  A citation into collection-4.0.0/ is silently unchecked. Recorded as a wave-3 defect; where this
  file's load-bearing claims could be anchored to an allowlisted prefix they were, and where they
  could not — as with the 25 contracts — they are not, and are marked by the command printed next to
  them instead.
- **Sibling revisions move.** The ZARC and Studio figures above were read at `aaae1b10` and `2c2f0e13`
  on 2026-12-22 and are dated measurements, never live values. Both repositories' own pin records use
  the same rule (`reading_rule` in each), and this document inherits it.
