# WP-21 boundary relocation plan

Authored 2026-12-22 against baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c` (tree `cada58fe`).
Companion register: `governance/relocation/relocation-register.csv` (99 rows, built by a generator that
was kept outside the repository and is not carried here).

**Correction on 2026-12-23 (owner decision N1, portable provenance).** The line above named that generator by a
checkout directory on one machine, which no other reader can resolve; the path is removed rather than
restated, and no archive is claimed for it. Measured at this revision: no script of that name is tracked
(`git ls-files | grep -c build_relocation` → 0 lines, against a control of 1 for the CSV it emits), so the
99-row register cannot be regenerated from committed bytes. The gap is recorded here, not filled. The row
count was re-measured this session: `python -c "import csv;print(len(list(csv.reader(open('governance/relocation/relocation-register.csv',encoding='utf-8'))))-1)"` → 99.

**This document plans a move. It does not perform one.** No file in oaif/, tests/, tools/,
collection-4.0.0/ or specification/ was touched by this lane, and none may be moved before WP-21
executes in wave 3. The reason is a scheduling fact, not a design preference: wave 1's lane 1 holds
16 modified modules in oaif/ — including `oaif/__init__.py`, `oaif/register.py`, `oaif/tck.py`,
`oaif/sdk.py` — plus `specification/requirements.md` and `tests/test_version_authority.py`, uncommitted
in a different worktree. A relocation now edits the same lines and destroys that work.

## 1. The population, measured

| Class | Count | Command |
| --- | --- | --- |
| `oaif/native*.py` modules | 21 | `ls oaif/native*.py \| wc -l` |
| `oaif/dds_types.py` (counts as lane member) | 1 | module-scope `from cyclonedds.idl import IdlStruct` at `:17-18` |
| native module lines | 7,100 | `cat oaif/native*.py \| wc -l` |
| tests/peers/ files / lines | 7 / 655 | `wc -l tests/peers/*` |
| `tests/test_native*.py` modules | 14 | `ls tests/test_native*.py \| wc -l` |
| native test methods | 90 | `grep -c -E '^\s*(async )?def test_' tests/test_native*.py` summed |
| declared slices | 50 | `NATIVE_SLICES` at `oaif/native.py:998`, read by AST |
| modules with a vendor or denylisted import | 13 of 21 | AST census, see §3 |
| modules with none | 8 of 21 | `native_description, native_device, native_evidence, native_industrial, native_osi, native_pins, native_scenario, native_v2x` |
| native suites carrying a runtime availability guard | 2 of 14 | `test_native_bindings.py` (34 methods), `test_native_additional.py` (4) |

The 52 unguarded pin-dependent methods (`90 − 38`) are the reason the relocation cannot be a `git mv`:
on a host without the pinned stacks they do not skip, they fail.

Two figures in circulation are wrong and are not repeated here: "117 methods" (not reproducible by any
counting definition) and "22 native modules" (21; `dds_types.py` is the 22nd only if the import is the
criterion, which `governance/contract-only-scope.md:28` does not use).

## 2. Why the register decides the destination, before any design argument does

`governance/completion-register.json` is 786,373 B against `oaif/register.py:1641
PUBLICATION_LIMIT = 1_000_000` — **213,627 bytes of headroom** — and
`oaif/register.py:1754` turns the overflow into a refusal, not a warning. Re-measured 2026-12-23 at
`446e1dd` the register is 789,049 B, so **210,951 bytes** remain; reproduce with
`python -c "import os; s=os.path.getsize('governance/completion-register.json'); print(s, 1_000_000 - s)"`
because this figure moves with every regen, not with time. Before 2026-12-22 the bound was
derived as `MAX_BYTES * 3 // 4` = 786,432 and this paragraph claimed 267 bytes of headroom; the register
measured 59, and the owner decoupled the two because a publication budget that follows a parser input census
is one fact written twice.

Register citations of boundary paths, measured with
`python -c "import re,collections;s=open('governance/completion-register.json',encoding='utf-8').read();print(collections.Counter(re.findall(r'oaif/native[a-z_]*\.py|tests/test_native[a-z_]*\.py',s)))"`:

| Cited path | Occurrences |
| --- | --- |
| `oaif/native.py` | 151 |
| `oaif/native_pins.py` | 129 |
| 10 of the 14 `tests/test_native*.py` | 123 |
| **total** | **403** |

The other 11 modules, all 7 peers and collection-4.0.0 are cited **zero** times: they move for free.
Per-citation byte delta = `len(destination) − len(source)`. Against the 267 B ceiling as it stood before owner decision F-8 lifted it (210,951 B free at `446e1dd`, so every verdict below is unchanged and the tightest one has 200x the room it was judged against):

| Destination root | `oaif/native.py` | 10 test files | Total | Verdict |
| --- | --- | --- | --- | --- |
| stay in oaif/, tests/ | 0 | 0 | **0 B** | fits |
| tools/ (6) | +151 | +123 | **+274 B** | **refused by 7 B** |
| docs/ (5) | 0 | −123 | **−123 B** | fits, wrong semantics |
| `contracts/` (10) | +755 | +492 | +1,247 B | refused |
| `archive/` (8) | +453 | +246 | +699 B | refused |
| `archive/native-2026-12-22/` (24) | +2,869 | +2,214 | +5,083 B | refused |
| `native-lane/` (11) | +906 | +615 | +1,521 B | refused |

Therefore: **moving only the modules and leaving tests/ untouched costs +151 B and fits.** Moving the
test modules out of tests/ with any destination longer than tests/ does not. This is the single
fact that should decide the destination, and it is not in the WP-21 text.

## 3. Couplings that break on a naive move

1. **`DATA_DIRS` three-way lock.** `oaif/contract.py:36` is read by `.github/workflows/verify.yml:302-313,688-691`
   through `ast.literal_eval`, and `tests/test_packaging.py:218-226` asserts
   `set(DATA_DIRS) == opened_data_directories(tracked())`. `opened_data_directories`
   (`tests/test_packaging.py:101-126`) only counts a directory that `oaif/*.py` names as a string literal
   equal to a tracked path. Consequence: **any destination is safe for this lock only while no oaif/
   module names a file inside it.** A new top-level directory is therefore admissible for archived,
   never-imported content, and inadmissible for anything the package reads back.
2. **Pages gate, not a file move.** `tests/test_status.py:527-533` asserts
   `directory_members("tests")` contains `tests/peers/observation.mjs` *and* that the served set equals
   the tracked set. `observation.mjs` cannot leave tests/ without editing that assertion, i.e. without
   changing what the published surface serves.
3. **Traceability gate.** All 90 native test methods are cited **by name** in
   `specification/requirements.md`, spread over 20 obligation rows (OAIF2-024, -041, -043 ×31, -044,
   -045, -048 ×22, -053 … -066). `tests/test_traceability.py:202-209`
   (`test_all_cited_tokens_are_defined`) fails on any cited token with no `def` under `tests/*.py`.
   So relocating a native test module **requires a same-commit edit of `specification/requirements.md`**,
   which lane 1 owns today. Reproduce:
   `python - <<'PY'` comparing `re.findall(r'^\s*(?:async\s+)?def\s+(test_\w+)', src, re.M)` against the file.
   Note also `tests/test_traceability.py:225` asserts the prose count equals the row count; the closing
   prose at `specification/requirements.md:115` says **105**, so no new obligation row may be added.
4. **The single-holder digest rule.** `tests/test_native_bindings.py:643-649` asserts the fetched
   ONNX/Arrow/FMI digests appear in exactly one tracked file: `["oaif/native_pins.py"]`. `oaif/native_pins.py`
   is simultaneously L0 of the layer contract (`tests/test_layer_contract.py:30`) and imported at module
   scope by the authoring side at `oaif/profile_registry.py:43` → `oaif/catalog.py:14`. **It cannot be
   duplicated and it cannot leave.** Any plan that copies it is refused by this gate; any plan that moves
   it breaks the catalog. It is the one native-named module that survives.
5. **Layer contract.** `tests/test_layer_contract.py:28-49` names all 22 members in `LAYERS`, and `:179`
   asserts the campaign set is a subset of `module_names()`. `CAMPAIGN_MODULES = {"native"}` at
   `tests/test_cli_surface.py:74` is the existing quarantine declaration — the boundary already has a
   name in the tree, and the plan should strengthen it rather than invent a parallel one.
6. **The exemption that must die.** `tests/test_release_gates.py:231` exempts `dds_types.py` **by
   filename** from the module-level vendor-import rule, and `:236-239` pins
   `"    from .dds_types import"` as a literal inside `oaif/native.py`. Any rename of that import line or
   that file turns a passing gate red.
7. **Import closure.** `oaif/native.py:25-224` imports all 20 `native_*` modules, plus `contract` and
   `wire`; every `native_*` module imports `native_ceremony` and `native_evidence`; `native_ceremony:20`
   imports `profile_registry` (authoring-side). The 21 modules are one strongly connected unit against
   oaif/ — they move as a block or not at all.
8. **The wheel.** `tests/test_packaging.py:307` pins `packages == ["oaif"]` and the release-artifact gate
   refuses wheel members outside oaif/ + `dist-info`. An archived lane is therefore **source-only**:
   after the move it is not installed, not importable from `oaif`, and not reachable by
   `unittest discover -s tests` (`.github/workflows/verify.yml:213`). Consolidated CI coverage falls from
   949 collected methods to **859**. This is the cost the destination decision must state, not hide.
9. **The architecture inventory is 40% boundary, and its reader hard-codes oaif/.** Measured at `b2e702d`:
   `specification/architecture.md` "### Module inventory" carries **53 rows for 53 `oaif/*.py` modules** and
   **21 of those rows are `native*`** (`dds_types` is row 22, at `L7`, dependee `models`); the boundary spans
   declared layers **L1, L2, L6, L7, L8**. Four assertions in `tests/test_architecture_inventory.py` move with
   them, none of which is a byte-count check the relocation can satisfy by renaming alone:
   `test_inventory_covers_every_module_exactly_once:342-354` compares the row set to `module_names()`
   (`:88-90`, non-recursive `PACKAGE.glob("*.py")`), so **21 rows must be deleted from a
   specification/ file in the same commit or the gate goes red**;
   `test_inventory_dependee_sets_match_the_measured_graph:356-362` compares the documented dependee sets to
   the measured intra-`oaif` graph, so every surviving module that imported a native module loses a dependee;
   `test_declared_nested_import_sites_are_the_only_nested_edges:375-390` builds the measured tuples as
   `f"oaif/{source}.py"` at **`:381`** — a nested site that lands outside oaif/ is inexpressible in the
   table, and two of the six documented sites are boundary ones (`native → dds_types` at `oaif/native.py:268`,
   `native_accelerator → wire` at `oaif/native_accelerator.py:90`);
   `test_cited_paths_and_lines_resolve:481-499` iterates `LOAD_BEARING`, whose **4 of 14 keys are boundary
   files** and whose pinned tokens are exactly the edges step 4 rewrites (`"from .dds_types import"`,
   `"from .wire import"`, `"importlib.import_module"`, `"def _matter_import"`) — the loop reads
   `(ROOT / path).read_text()` at `:493-494`, so a moved key raises `FileNotFoundError`, not an `assertIn`.
10. **The citation allowlist makes the moved paths invisible rather than red.** `CITATION` at
    `tests/test_architecture_inventory.py:42-43` is anchored to nine literal prefixes —
    `oaif|schemas|tests|specification|governance|research|bindings|conformance|.github`. A destination outside
    that set (tools/, docs/, an archive path) matches nothing, so `:483` collects a *smaller* set and the
    only vacuity guard is `assertTrue(citations, ...)` at `:484`, which the surviving oaif/... citations keep
    satisfying. Result: 5 citations in `specification/architecture.md` that name boundary paths (3 in `native.py`,
    2 in `native_accelerator.py`; 0 in `references.md`) silently stop being resolved, and the check reports green
    while verifying less than it did. Widen the allowlist in the same commit as the move, or the relocation
    degrades a normative gate without any signal.
11. **The governance prose gate is non-recursive too.** `tests/test_environment_record.py:638-643` walks
    `(ROOT / "governance").glob("*.md")` — top level only, plus `bindings/README.md` — and refuses any line
    naming the native-tool-conformance key without its unassessed qualifier on the same line; `:645-649` walks
    the same set (plus `VERIFICATION`) and refuses the presence of the decision-record qualification token that
    no external tool produced. Both constants are declared at `:111-112`. This lane's five files sit in
    governance/relocation/ and are therefore outside the walk today — they were still written to satisfy both
    rules, and this paragraph deliberately paraphrases the second token instead of quoting it, because quoting
    it is what the rule refuses. The same is true of any `governance/<subdir>/*.md` written by this wave, so
    wave 3 should either widen the glob to `rglob` (and re-check the subdirectory prose) or state that nested
    governance documents are ungoverned by design.

## 4. Ordered execution for wave 3

Execute as one commit per step; steps 3–7 must not be split.

0. **Wait.** Confirm lane 1's oaif/ and specification/ work is committed and merged into the recon
   branch, and re-measure every count in §1–§3 against the new baseline. This plan's numbers are pinned
   to `b2e702d` and expire the moment the tree moves.
1. Land the boundary check of §5 **first, while it can still pass vacuously on a declared exemption list**,
   and record the exemption set's size. A gate that arrives after the move proves nothing about the move.
2. Freeze the lane: replace `CAMPAIGN_MODULES = {"native"}` (`tests/test_cli_surface.py:74`) with the
   measured 22-member set from `relocation-register.csv`, so the quarantine is explicit instead of one
   filename. Keep `oaif/native_pins.py` out of it for the reason in §3.4.
3. Create the destination directory (one new top-level directory, `NOT_RECORDED` for owner approval —
   see `destination-decision.md`) and `git mv` the 21 `oaif/native*.py` except `native_pins.py`, plus
   `oaif/dds_types.py`, into it, preserving the oaif/ subpath shape so per-citation deltas stay small.
4. Rewrite the moved modules' relative edges: `.contract`, `.wire`, `.profile_registry`, `.models` become
   absolute `oaif.*`; `.native_*` stay relative inside the relocated package. Do **not** copy
   `native_pins.py`: instead move the `ONNXRUNTIME_SDK_INPUT` / `ARROW_C_SDK_INPUT` / `FMI3_SDK_INPUT`
   record into `oaif/profile_registry.py` (its only authoring consumer, `:43`) and let the archived lane
   read it back from the surviving package, or retire the archived readers. Whichever way, the literal
   digest must exist in exactly one tracked file or `tests/test_native_bindings.py:647` refuses it.
5. Edit the surviving importers in the same commit: `oaif/vocabulary.py:46`, `oaif/__main__.py:13`,
   `oaif/native.py` references in `oaif/catalog.py:114`'s `native_slices` census, and the
   `slice_module` mapping at `oaif/register.py:559` which returns the literal `"oaif/native.py"`.
6. Update `tests/test_layer_contract.py:28-49` `LAYERS` (drop 21 members, keep `native_pins` at L0) and
   delete the now-satisfied exemptions at `tests/test_release_gates.py:231,236-239`. In the same commit edit
   `specification/architecture.md` (21 inventory rows + their dependee cells + any nested row, per §3.9) and
   `tests/test_architecture_inventory.py` (`LOAD_BEARING` keys `:61-85`, the hard-coded oaif/ prefix at
   `:381`, and the `CITATION` allowlist at `:42-43`, per §3.10) — a specification/ prose edit and a tests/
   edit, both lane-1-owned content, so this step cannot be done by the relocation lane alone.
7. Update `specification/requirements.md`: for each relocated method either keep it under tests/ (the
   recommended disposition — 10 of the 14 native suites have no reason to move) or cite it into the
   20 rows named in §3.3 in the same commit. Row count stays **105**; the prose at `:115` is asserted.
8. Leave `tests/peers/observation.mjs` where it is (§3.2). Archive the other six peers with the lane.
9. `python -m oaif register-build` — and **check the byte count before committing**: the regenerated
   register must be ≤ 1,000,000 B. If it is not, the destination is wrong, not the limit. Do not "fix" this
   by editing `oaif/contract.py:38 MAX_BYTES`; since 2026-12-22 `PUBLICATION_LIMIT` is the register's own
   independent bound at `oaif/register.py:1641` and is not derived from it, but `MAX_BYTES` is still the
   artifact bound every payload and digest-index row
   quotes (`oaif/artifacts.py:45,77`, `oaif/payload.py:38,45`, `oaif/digest_index.py:356`).
10. `python -m oaif baseline-build` re-pin — orchestrator only, last commit of the wave
    (`oaif/baseline.py:297` refuses a dirty tree).
11. Re-run the whole gate set on the destination branch and record that `tests/peers` compile coverage
    and the 90-method native suite now run **only out of tree**. Until an out-of-tree runner exists for
    the archived lane, `governance/contract-only-scope.md:41` ("not yet satisfied") stays true and the
    relocation is a change of address, not a closure of the boundary.

## 5. The check the contract-only lane will eventually refuse on

One test, no new obligation row. Proposed name and assertion text, verbatim:

```python
def test_no_hardware_dependent_import_reaches_the_contract_only_lane(self):
    """The contract-only lane must be installable and runnable with the authoring pins alone."""
    scanned = sorted((ROOT / "oaif").glob("*.py"))
    self.assertEqual([p.name for p in scanned], MEASURED_PACKAGE_CENSUS,
                     "the scan stopped seeing modules; the check would pass by shrinking")
    offenders = set()
    for path in scanned:
        if path.name in BOUNDARY_EXEMPT:
            continue
        with self.subTest(module=path.name):
            found = module_level_imports(path) & (VENDOR_SDKS | DENYLISTED)
            self.assertEqual(found, set(),
                             f"{path.relative_to(ROOT)} imports a vendor SDK, ctypes, socket or "
                             "subprocess at module scope; the contract-only lane must not need it")
            offenders |= found
    for probe, expect in (("import ctypes", True), ("import socket", True),
                          ("import subprocess", True), ("import onnxruntime", True),
                          ("import json", False)):
        self.assertEqual(bool(self._module_level_imports_of(probe) & (VENDOR_SDKS | DENYLISTED)), expect,
                         f"the reader mis-detects {probe!r}; a green result would be vacuous")
```

with `DENYLISTED = {"ctypes", "socket", "subprocess"}` — the trio `oaif/extensions.py:194,209` already
refuses to extension authors — and `BOUNDARY_EXEMPT` read from the `CAMPAIGN_MODULES` declaration rather
than restated, so the exemption set is itself an assertion target rather than a comment. After step 3 the
same body must run over the **destination** root as well, because nothing under tools/ (or any other new
top-level directory) is scanned by a single existing gate: `tests/test_architecture_inventory.py:88-90,134,304,436`
and `tests/test_layer_contract.py:79-81` are all non-recursive over `PACKAGE = ROOT / "oaif"`, and a `grep`
of `tests/*.py` for a tools/ scan returns nothing. A gate that only ever looks at oaif/ proves the
boundary is clean **by exiting its field of view**, which is the failure mode this whole plan is written to
avoid.

Cite the name into **OAIF2-028 "No mandatory runtime, cloud, vendor or AI"**
(`specification/requirements.md:34`), immediately beside the existing
`test_no_mandatory_runtime_dependencies`, which is the same obligation and is where
`tests/test_release_gates.py:218-239` already lives. That row is asserted to carry no duplicate
(`tests/test_traceability.py:226-231`), so add the token once. `CHECK_NOT_IMPLEMENTED`: this lane writes
no test; the assertion is handed to wave 3.

Two defects this check inherits and must not silently accept, both already documented as known:
`tests/test_layer_contract.py:79-81` skips `from . import x` because `ast.ImportFrom.module is None`, so
`oaif/vocabulary.py:46` and `oaif/__main__.py:13` are invisible to the layer gate today; and
`tests/test_cli_surface.py:83-84` `module_names()` is a non-recursive `PKG.glob("*.py")`. A relocation
that introduces a subpackage would make both gates pass vacuously. Fix the readers before step 3.

### 5a. Dated correction of 2026-12-23 — what the native quarantine actually executed

Everything above this heading is the plan as wave 3 received it and stays unaltered; it is the
planning lane's record of a decision that had not been made yet. This sub-section records what
executed, measured at the quarantine commit 017cc5b and re-measured at the integration tip 3382277.

The scope that moved: 21 modules, oaif/native.py plus the 20 native_* protocol, ABI, measurement and
serialization leaves, rewritten out of the package to tools/native*.py with absolute oaif.* imports.
The destination root holds 22 tracked native files, not 21, because tools/native_headers.py was already
there; git ls-files is the authority and tests/test_release_gates.py:126 pins the whole lane at the 24
modules of MEASURED_LANE_CENSUS. oaif/dds_types.py did not move: it is the sole member of
PACKAGE_SURVIVORS at tests/test_layer_contract.py:136, the sole CAMPAIGN_PACKAGE_SURVIVORS entry at
tests/test_cli_surface.py:99 and the sole MEASURED_CAMPAIGN_IN_PACKAGE value at
tests/test_release_gates.py:141, asserted against the measurement at :428. A survivor is not an
externalisation waiting on a decision, and its row in governance/relocation/relocation-register.csv
said EXTERNALIZE before this correction said PRESERVE.

Why the destination is tools/ and not archive/: pyproject.toml:121 declares packages = ["oaif"], so
tools/ ships in no wheel and is not an importable package of record. That is the whole obligation of a
quarantine — the hardware-facing code leaves the installed surface while staying present, readable and
runnable in the source tree — and it is why no tools/__init__.py was added: one would make the directory
a package of record, contradicting that declaration. The lane is read through the implicit namespace
package exactly as oaif/__main__.py:26 does it.

The readers had to be repaired before the move, and that repair is what the move actually cost. The two
defects named above were real: the layer gate's import graph required the statement module attribute to
be truthy, so a bare relative import has no module and oaif/vocabulary.py:46 and oaif/__main__.py:13 sat
in the graph as zeros — two edges recorded as nothing, in the file whose job is to see edges; and both
module_names() and the architecture inventory's package scan walked only the top level of oaif/. All three
read recursively now, with an existence filter so that a package-symbol import is not misread as a module
edge, and the repair is measured rather than asserted: bare_import_edges() at tests/test_layer_contract.py:119
compares the repaired reader against a reproduction of the defective rule, so its pin is empty exactly when
the repair stops working. The vacuous glob the move then exposed was the one this section never mentions
because it did not exist as a plan: tests/test_native_bindings.py had globbed oaif/ for native*.py, which
returned an empty list the moment the files moved, so every structural guard in that module would have
passed over zero input. It reads the destination root at tests/test_native_bindings.py:26 and refuses an
empty or short field of view at :34-37 with NATIVE_MODULE_COUNT = 22.

The check itself landed, and not as written. A denylist of ctypes, socket and subprocess run over the
destination root cannot pass: the destination is exactly where owner decision G-3 authorised those modules
to keep those imports, so the scan either refuses what the decision granted or needs an exemption set wide
enough to prove nothing — the same vacuity this section warns about, arriving from the opposite direction.
What runs instead is test_no_hardware_dependent_import_reaches_the_contract_only_lane at
tests/test_release_gates.py:398, which keeps both roots in view through BOUNDARY_ROOTS at :111 without
refusing the quarantine. It pins each root's census so neither can shrink to green, refuses host imports
only where a declaration covers them, records the destination's host requirement as data in
MEASURED_HOST_IMPORT_CENSUS at :161 rather than asserting it away, refuses an exemption that suppresses
nothing, refuses dds_types moving back into the package, and carries six anti-vacuity probes including
that a pathlib import is not detected. The obligation is cited once into OAIF2-028 in
specification/requirements.md, beside the existing test_no_mandatory_runtime_dependencies.

What this correction does not claim: it does not record a reviewer, it does not declare the contract-only
boundary satisfied, and it does not close the derived records. governance/completion-register.json,
governance/relocation/normative-status-ledger-seed.csv and governance/relocation/review-census-*.csv still
carry pre-move paths and are regenerated by the wave's last commit, which is the orchestrator's, not this
lane's.

## 6. What this plan does not decide

It does not decide whether the native lane should leave at all — that is fork F-1 and it is the owner's,
because §2 forbids deleting the campaign while §5 forbids keeping a realization, and 90 methods over 50
slices exercise real ABI behaviour that has no portable substitute. It does not record a reviewer: every
`review_status` in the register is `NOT_RECORDED`, and an agent disposition is not an approval. It does
not claim the boundary is satisfied after the move; `governance/contract-only-scope.md:41` should keep
its "not yet satisfied" wording until an out-of-tree runner for the archived lane exists.
