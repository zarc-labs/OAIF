# WP-21 destination decision — relocate or archive

The owner's directive offers two destinations for the boundary population: **relocate to the owning
implementation repository, or archive as historical evidence outside the active specification.** This
document argues for the second, names the exact directory, and prices it. It records no reviewer and no
approval; the decision is `AWAITING_OWNER_ACCEPTANCE`.

## 1. Cross-repo relocation is not available in this campaign

The first option is closed by scope, not by design. ZARC and ZARC-Studio are read-only for this
campaign and cross-repository pushes are prohibited; `collection/generate_engineering.py` already
depends on twelve ordinary engineering-document schemas that live in those two repositories and cannot
be re-measured here (`governance/contract-only-scope.md:39`). The native lane's natural owners are the
same external parties — 12 pinned third-party stacks across 52 module-level or call-site imports, plus
`tests/peers/automotive_abi.c:16-17`, which `_Static_assert`es struct layout out of `<linux/can.h>` and
`<linux/if_ether.h>`. Delivering that code to an owning repo is an owner act with a repository
credential behind it. An agent cannot perform it and must not pretend to have prepared it.

So the honest execution of "relocate" in this wave is: **move the lane out of the active specification
surface inside this repository, keep every byte, and leave a named external owner for the qualification
claim.** That is the archive option.

## 2. The exact destination

```
tools/native.py
tools/native_abi.py … tools/native_v2x.py        (20 modules; tools/ already holds the lane's helper)
tools/peers/                                      (6 peers, all except observation.mjs)
tests/peers/observation.mjs                       (STAYS)
tests/test_native*.py                             (STAY, 14 modules, 90 methods)
oaif/native_pins.py                               (STAYS, 114 lines)
```

Dated 2026-12-23, at the tip the move landed on: three lines of that block did not execute as written.
tools/peers/ does not exist and never received a tracked file -- `git ls-files 'tools/peers/*' | wc -l`
returns 0 while `git ls-files 'tests/peers/*' | wc -l` returns 7, so all six peers stayed where they were
rather than only observation.mjs. oaif/native_pins.py did not stay: it moved with its family to
tools/native_pins.py, for the reason its own bullet below records. And the destination holds 24 tracked
files, not 22 native ones, because tools/review_census.py and tools/version_sync.py are there too. What
the block got right is the set that matters: the 21 modules are at tools/native.py through tools/native_v2x.py
and the 14 test modules stayed in tests/.

tools/ is chosen because it is the only destination that satisfies all four binding tests at once:

1. **Not in `DATA_DIRS`.** `oaif/contract.py:36` enumerates `bindings, conformance, examples, extensions,
   governance, research, schemas, sdk, specification, tck, tests`. `tools/` is absent, and
   `tests/test_packaging.py:218-226` only compares that tuple against directories that `oaif/*.py` names
   as a tracked-path literal (`tests/test_packaging.py:101-126` walks `PACKAGE.glob("*.py")`). Since the
   archived lane is source-only and no surviving oaif/ module names a file under tools/, the move
   adds nothing to `opened_data_directories` and **the packaging lock is unperturbed.** Measured precedent
   that this holds: `governance/completion-register.json` contains **0** occurrences of tools/, while
   collection-4.0.0 — also outside the tuple — is cited **0** times and named in **0** Python files.
2. **Register bytes.** `governance/completion-register.json` had 213,627 B of headroom against
   `oaif/register.py:1637 PUBLICATION_LIMIT = 1_000_000`, an independent bound the owner set on
   2026-12-22, and `:1754` refuses on overflow. This row read "267 B of headroom against
   `oaif/register.py:1633 PUBLICATION_LIMIT = MAX_BYTES * 3 // 4` = 786,432" until then: the figure was a
   planning estimate, and the register measured 59 B free against the old derived cap. Re-measured 2026-12-23 at `446e1dd` the register is 789,049 B, so 210,951 B sits inside the bound; the row is quoted dated and re-measured with `python -c "import os; s=os.path.getsize('governance/completion-register.json'); print(s, 1_000_000 - s)"`. Only `oaif/native.py` (151 citations) and `oaif/native_pins.py` (129) of the 22 modules are
   cited, plus 123 citations across 10 `tests/test_native*.py` files and 4 across tests/peers/.
   `tools/native.py` is one byte longer than `oaif/native.py` → **+151 B, inside the ceiling.** Every
   dated-archive alternative is outside it: `archive/native-2026-12-22/` costs +2,869 B on that one file
   (+5,083 B with the test modules), `archive/` +699 B, `contracts/` +1,247 B, `native-lane/` +1,521 B.
   **A versioned archive directory is therefore not executable under the current register**, and the only
   way to buy room is to change `oaif/contract.py:38 MAX_BYTES`, which is the artifact bound every
   payload and digest row quotes (`oaif/artifacts.py:45,77`, `oaif/payload.py:38,45`,
   `oaif/digest_index.py:356`) — a normative change, not a relocation.
3. **It already holds the lane.** `tools/native_headers.py` (139 lines) is the lane's fetch helper, and
   `governance/contract-only-scope.md:33` already places tools/ outside the contract-only lane:
   "Single repository-local helper (`tools/native_headers.py`), outside the contract-only lane and outside
   the portable check." (Quoted as that row read when this was decided; owner decision G-3 rewrote the row's
   wording the day the move landed, and its placement of tools/ outside the lane is unchanged.) The boundary
   line exists; this move stops putting 7,100 lines on the wrong side
   of it.
4. **No new top-level directory.** `SHARED-WAVE2.md` forbids lanes from creating one. tools/ exists.

One naming cost is stated rather than hidden: `architecture-02-target.md:45` (recon note, never committed here) describes tools/ as
"authoring + regeneration, hardware-independent". Putting the hardware-dependent lane there contradicts
that line, so the wave-3 commit must amend that sentence in the same change, or the owner must pick a
5- or 6-character root with more honest semantics (there is no such candidate in the current tree that is
neither a `DATA_DIRS` member nor already owned by another lane).

Dated 2026-12-23, at the tip the move landed on: the sentence this paragraph requires amended has no site
in this repository. architecture-02-target.md is not tracked (git ls-files "*architecture-02*" returns 0
rows) and has no history at all (git log --oneline --all -- "*architecture-02*" returns 0 rows), so the
naming cost booked here could not be paid where it was booked. The live directory-role assertions about
tools/ are the rows in governance/contract-only-scope.md corrected by owner decision G-3 the same day, and
specification/architecture.md carries no sentence calling tools/ hardware-independent — it calls the
foundations hardware-neutral at line 11, which is a claim about the contract and survives the move
unchanged. No file in this tree now states that tools/ is hardware-independent.

### The cost this destination pays: verification reach drops to zero out of tree

tools/ satisfies the four binding tests and is the cheapest byte-wise home, and it is also **invisible to
every reference-tool gate in the repository.** Measured:

- `grep` of `tests/*.py` for a scan of tools/ returned **no hits** at this measurement; the architecture, layer
  and CLI readers were then non-recursive over one root. `tests/test_architecture_inventory.py:27` read the
  package alone, `PACKAGE.glob("*.py")` ran at `:88-90,134,304,436`, and `PKG = ROOT / "oaif"` stood at
  `tests/test_layer_contract.py:22` and `tests/test_cli_surface.py:36`. G-3's repair-first rider widened them.
- `specification/architecture.md`'s "### Module inventory" currently carries **53 rows for the 53 `oaif/*.py`
  modules; 21 of them are `native*`** and `dds_types` is the 22nd (`L7`, dependee `models`).
  `test_inventory_covers_every_module_exactly_once:342-354` asserts the row set equals `module_names()`, so the
  move deletes 21 normative rows from a specification/ file — the directory this wave may not edit.
- Two of the six rows in the nested-import table are boundary edges (`tools/native.py:268`,
  `tools/native_accelerator.py:90`), and `:381` synthesises the measured path as `f"oaif/{source}.py"`, so a
  nested site that lands in tools/ cannot be expressed in the table at all without changing the reader.
- Four of the fourteen `LOAD_BEARING` keys (`:61-85`) are boundary files whose pinned tokens are exactly the
  import edges the move rewrites, and `:493-494` reads them unguarded — `FileNotFoundError`, not an assertion.
- The `CITATION` allowlist at `:42-43` names nine prefixes and **`tools` is not among them**, so 5 citations in
  `specification/architecture.md` stop being resolved while `test_cited_paths_and_lines_resolve` still reports
  green. See `relocation-plan.md` §3.10.

The honest reading is that tools/ is cheap precisely because nothing looks there. If the owner accepts this
destination, wave 3 must ship the §5 gate with its scan rooted at the **destination** directory alongside
oaif/, plus the `specification/architecture.md` and `tests/test_architecture_inventory.py` amendments above,
or the relocation converts 7,100 lines from "verified, and wrongly inside the contract" to "unverified, and
quietly outside the reference-tool census". That trade is the owner's to make, not this lane's to assume.

### What is deliberately *not* moved

- **`oaif/native_pins.py` stays.** It is layer L0 (`tests/test_layer_contract.py:30`), imported at module
  scope by the authoring side at `oaif/profile_registry.py:43` and thence by `oaif/catalog.py:14`, and it
  is cited 129 times in the register. It also cannot be duplicated for the archive:
  `tests/test_native_bindings.py:643-649` asserts the fetched ONNX/Arrow/FMI digests appear in exactly one
  tracked file (`assertEqual(holders, ["oaif/native_pins.py"])`, message: "one record is the point of this
  gate"). Single-holder, in-package, forever — unless the owner decides to move the record into
  `oaif/profile_registry.py` and retire the archived readers.
  Dated 2026-12-23, after the move landed: this bullet's premise did not survive owner decision G-3.
  tools/native_pins.py is tracked and oaif/native_pins.py is not, so the module moved with its family. It
  could move because the module-scope edge named above was cut first, not after: oaif/profile_registry.py
  keeps its own ONNXRUNTIME_SDK_SERIES leaf and no longer imports the pins module, and the single-holder
  gate above was retargeted in the same wave — tests/test_native_bindings.py:660 now reads
  assertEqual(holders, ["tools/native_pins.py"]) — with the leaf pinned against both holders by
  test_onnx_runtime_series_leaf_agrees_with_both_holders in tests/test_spec_claims.py. "In-package,
  forever" was the plan's wording and is not the tree's.
- **`tests/peers/observation.mjs` stays.** `tests/test_status.py:527-533` requires it to be *served* and
  requires the served set to equal the tracked set. Its move is a Pages publication change.
- **The 14 `tests/test_native*.py` modules stay.** They are cited 123 times in the register (only 4 more
  bytes of headroom would be spent), they hold 90 method names that are cited **by name** across 20
  `specification/requirements.md` obligation rows, and `tests/test_traceability.py:202-209` fails on any
  cited token with no definition under `tests/*.py`. Moving them out of tests/ also removes them from
  `unittest discover -s tests` (`.github/workflows/verify.yml:213`) — the suite census would fall from 949
  collected methods to 859 with nothing gained.

## 3. The real asymmetry the WP text does not state

`tck` **is** a `DATA_DIRS` member; the collection root **is not**.

- Folding tck/ under conformance/ edits `oaif/contract.py:36`, the `ast.literal_eval` assertion at
  `.github/workflows/verify.yml:302-313,688-691`, `tck/kit.json`'s format strings and every fixture
  digest — and tck/ is cited 60 times in the register on top of that. Expensive, cosmetic, deferred.
- Renaming collection/ → `contracts/` is nearly free of *packaging* coupling: 0 register
  occurrences, 0 Python files contain the literal path (all uses are `HERE = Path(__file__).resolve().parent`),
  and no test asserts the directory name. Its cost is a different one entirely —
  `tests/test_layout.py:37-96` is a closed inventory of 39 named paths plus 25 contracts, 13
  traces and 25 projections with two-way set equality at `:64-65`, and 3 freeze-record methods
  (`tests/test_baseline.py:75,111`, `tests/test_freeze_integrity.py:174`) need the re-pin.

So the two "renames" in this campaign have opposite cost profiles, and neither is the boundary.

## 4. What replaces the 90 native test methods

Nothing replaces them as *evidence*. What the repository can state is which claims survive without them
and which become declared gaps:

| Survives, portable and provider-free | Count | Where |
| --- | --- | --- |
| Contract value cases | **918** (410 members, 820 + 34 study + 64 engineering) | `collection/dialect4/check_contracts.py:37`; printed line reproduced by `python collection/dialect4/check_contracts.py` |
| Indexed normative declarations | 25 | collection/dialect4/collection-index.json (machine twin of the directory beside it; unspanned 2026-12-23 under the published-surface rule) |
| TCK activities / fixture files | 20 / 48 | tck/cases/, tck/fixtures/ |
| Conformance vectors | 35 | conformance/vectors/ |
| Cross-language byte agreement without a vendor stack | 1 Node peer | `tests/peers/observation.mjs` (200 lines, stays in tests/) |
| Specification suite | 949 collected methods when this row was measured (954 `def test_` across 71 modules; the 5-method difference was the `gapped` set in `tests/test_traceability.py:191-197`). Re-measured 2026-12-23 at `446e1dd`: 1,011 `def test_` across 75 modules, 1,011 cited, 0 gapped -- the F-6 fold and the gates that followed changed both counts | tests/ |

| Lost, with no portable substitute | Why |
| --- | --- |
| 50 slice encodings against 12 pinned third-party stacks | the archived modules *are* the proof |
| C struct layout from `<linux/can.h>` / `<linux/if_ether.h>` | OS-specific header, `tests/peers/automotive_abi.c:16-17` |
| Fetched-header behaviour for ONNX / Arrow / FMI | headers are downloaded, never vendored (`oaif/native_pins.py`) |

`bindings/catalog.json` already carries this population as `qualification_state =
NOT_ASSESSED_BY_REFERENCE_TOOL` for all 120 entries with `DEVICE_EXERCISED` = 0, and
`oaif/tck.py` defers `TCK-TIME_DOMAINS`, `TCK-RESOURCE_CONSTRAINTS`, `TCK-PERFORMANCE_MEASUREMENT` to
`PHYSICAL_HARDWARE_QUALIFIED` plus three more to external rungs. The correct replacement is therefore not
a test: it is a **declared external qualification obligation**, discharged by the out-of-tree runner the
owner must appoint. Until that runner exists, the relocation is a change of address and
`governance/contract-only-scope.md:41` must keep reading **"not yet satisfied"**.

## 5. Decision requested

`AWAITING_OWNER_ACCEPTANCE`. Option A — the destination in §2, +151 B, no `DATA_DIRS` edit, no
`requirements.md` edit, 949 methods preserved, boundary still declared unsatisfied. Option B — F-1 option
B from `architecture-02-target.md:157` (recon note, never committed here): quarantine in place, widen `CAMPAIGN_MODULES`, add the §5 check of
`relocation-plan.md`, near-zero cost, and equally honest about the boundary. Option B is cheaper and
Option A is what the directive's wording asks for. An agent should not choose between them.
