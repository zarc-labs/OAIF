# Collection relocation as executed (owner decision G-2), 2026-12-23

Dated record of one wave action. It describes the tree at the revision this file lands on and cites the
commit that made each measurement true. Governance prose is additive: the planning records in this
directory keep their pre-move wording as the account of what was decided before the move, and where this
record corrects one of them it says so by name.

## What moved

All 102 tracked paths under the collection lane root were renamed from the version-bearing directory name
collection-4.0.0 to the version-independent name collection, in commit 5982410. The relative path set is
identical before and after: same 102 sub-paths, no additions, no deletions, no re-grouping. Ninety-eight
of the 102 blobs are byte-identical to their pre-move form. Four differ, and each difference is a run
instruction inside the file telling a reader how to invoke it from the repository root, so the address in
the command had to change with the address of the file: collection/README.md, collection/dialect4/README.md,
collection/run_checks.py and collection/study/README.md. Nothing inside a contract, trace record, schema,
fixture or generated corpus byte moved, and no digest, line count or record field changed.

Owner decision G-2 refused the version-bearing segment of the address, not the lane and not its layout.
That is the whole of what was removed.

## Why the destination is one root

The lane's records point at each other by root-relative path, and those pointers live inside record bytes
rather than in a side index. Measured at this tip by parsing the records themselves: 38 pointers in
collection/manifest.json (25 named by its contract_paths key and 13 by trace_paths), 50 in
collection/dialect4/collection-index.json (a source and a projection field on each of its 25 documents),
and 205 path fields embedded in the 13 records under collection/trace. That is 293 addresses that resolve
only from one common root. Splitting any group out would have required rewriting record bytes to keep the
lane finding itself, and this wave forbids editing a published record to match a move.

Correction, stated by name: the planning notes for this wave carried the figure 243 for that census. The
measured figure is 293. 243 is the sum of the trace fields and the manifest only; it omitted the 50 index
pointers. The decision does not change, because both numbers point the same way, but the record that
decided it should quote the number that reproduces.

Four groups looked separable and were not. The study lane (collection/study), the reference fixture tree
(collection/test_fixtures), the lane's own suite runner (collection/run_checks.py) and the engineering
generator (collection/generate_engineering.py) have no import edge into the contract records, so a layout
argument would place them under tests, examples and tools. They stay inside collection because the layout
census in tests/test_layout.py is composed relative to the directory that runner lives in, because
.github/workflows/verify-collection-4.yml loads that runner by path, and because a second relocation in
the same wave buys no governance and adds a set of citations to audit. Considered and declined, on the
measured couplings.

## What deliberately did not change

The format token oaif/4.0.0 and the compatibility token oaif/3.0.0 are identity, not address. Under owner
decision G-1 of the same day, collection/dialect4/schema.json is the sole claimant to the bare normative
token, and schemas/interface.schema.json holds the compatibility claim; the const declarations, the identifier
URI forms and every published schema id were left exactly as they were. A pointer that had moved to
schemas/4 keeps resolving to the frozen bytes it names, because a relocation is not a version bump and
never retires a published id.

## The identity coupling that was cut

tests/collection_lane.py previously derived the lane directory name from the package version, which is how
a version increment silently broke five folded test suites. It now binds the destination as a literal, and
the module states in its own prose that the derivation was withdrawn. The reason is recorded in the file
rather than only here, so a reader who finds the literal does not restore the derivation as a cleanup.

## Cardinality pins, so a re-pointed census cannot measure an empty lane

A move that re-points a collector without re-pointing its expected size turns the gate green by shrinking
its own field of view. Three pins were added in tests/test_layout.py at commit 5982410: the collection tree
holds 102 files, collection/manifest.json declares 25 contract paths, and it declares 13 trace paths. The
lane's discovery count is separately pinned in collection/dialect4/check_contracts.py at 410 members, 820
value cases and 34 study cases. The review-census gate reads its baseline CSV by directory name plus file
name in tests/test_review_census.py, and collection/review-census-2f2a57f.csv was moved unedited because it
is a measurement of revision 2f2a57f and keeps the paths that revision had.

## The ledger this decision required

governance/relocation/relocation-register.csv held 99 rows and none of them named the collection root. The
102 rows it owed were generated from the rename map of 5982410 rather than transcribed, appended at the
foot with no existing row reordered, and validated before writing: field count against the register header,
no duplicate path key, and every destination present in the tracked index. The register is 201 rows. Each
row carries the artifact class, the line count and test-method count measured from the moved bytes, the
purpose of the artifact, the disposition MIGRATE annotated with the owner decision that landed it, the
destination, the blocking couplings that were true for that specific file, and what would break if it moved
further. Rows that share a group share wording; the coupling column does not, because the 25 contracts are
named by manifest.json, the 13 traces by trace_paths, and the 25 dialect-4 projections by collection-index.json.

The derived ledger seed was re-keyed in the same wave (commit 7bbd227): 102 rows to their new addresses with
the G-2 authority in the disposition, 27 REGENERATE and 2 PRESERVE rows re-keyed but left bare because no
new decision changed them, and 5 rows that named test modules owner decision F-6 folded into tests re-keyed
to those tracked paths, which also retires five rows that no tracked path could ever have matched.

## Text that keeps the old name, and why

A dated measurement of the pre-move tree is not a stale path. These occurrences stay and are listed so a
later reader does not "fix" them: governance/relocation/destination-decision.md line 43 records that the
old directory was cited zero times and named in zero Python files, which is a census of a tree state;
governance/relocation/release-acceptance-matrix-4.0.0.md line 195 greps a pinned revision, so its pathspec
must name paths as that revision held them; collection/review-census-2f2a57f.csv is the census of a
revision; governance/relocation/published-surface-budget-2026-12-23.md rows 3 and 4 count spans of the old
tree and are due a dated re-measurement, not a repoint. The remaining survivors are the derived records
below, plus dated owner and research notes, and the class tokens in governance/normative-status.json.

## Gates this leaves red, and the generator that closes each

This wave ran in static mode: implementation and pre-integration with no local execution, the hosted
consolidated verdict as the verifier. Every red below is a derived record naming a superseded revision or a
superseded path, and each is closed by the single generator that owns it, run as the wave's last commit.

governance/baseline-4.0.0.json is the freeze manifest; its per-path digests and sizes move with every file
this branch touches — measured against its base de01293 as 110 modified paths plus the 102 renamed ones
(git diff --name-status -M de01293..HEAD), and the re-pin commit below adds to that count — and it is rebuilt
by python -m oaif baseline-build, which also needs the settled hosted verdict run cited in its verdict fields. governance/completion-register.json is rebuilt by python -m oaif
register-build and carries the contract ledger. governance/normative-status.json is rebuilt by
python governance/adr/derive-normative-status.py against the re-keyed ledger seed. governance/digest-index.json
is rebuilt by python -m oaif digest-index. A review census for the new tip is produced by
python tools/review_census.py and is named for the revision it measures, so publishing one renames a tracked
path and forces the register rewrite in the same commit.

Two consequences of that ordering are worth stating plainly. The freeze generator refuses to run on a dirty
tree, so the re-pin cannot be folded into a content commit; and a manifest cannot cite a verdict for its own
commit, so the publication carries a second commit that re-pins the manifest against the run the pushed tip
produced. The estate already carries that pattern on main.

## What this record does not claim

It does not claim the relocated lane is a frozen or normative release. The collection's own README states it
is a development candidate, and owner decision G-4 kept the release tag unmade, the candidate pointer as the
only thing moved, and release authorisation at NOT_GRANTED when this record landed; the owner decision of
2026-12-26 at `governance/owner-decisions-2026-12-26.md` reversed that gate and this relocation moved no gate.
It does not claim any artifact here was reviewed;
every register row still reads review_status NOT_RECORDED, which is what acceptance row A02 of the release
matrix asks for and what this wave does not silently satisfy. It does not claim a hosted verdict at the
revision this file lands on, because the run that describes it had not been dispatched when these words were
written; the verdict, its run id and its test count are recorded in the freeze manifest that follows.

## Addendum, 2026-12-24 — the retired name can survive locally as untracked bytecode

Audit finding PRD-308 measured a working copy in which `collection-4.0.0/` still existed after the
rename, holding ten `__pycache__/*.pyc` files compiled from the live `collection/` package and no tracked
file at all, while every clean check in that wave reported the tree as clean. This addendum records the
reference search that finding asked for, re-run at this base (85f69e3) in a worktree that has never
imported the lane:

* `git ls-files collection-4.0.0` returns 0 paths, and it returned 0 paths at the audit revision too —
  the directory has never been tracked, before or after 5982410.
* `find . -name "*.pyc" -not -path "./.git/*"` returns 0 files here, so the residue is not a state any
  commit carries. It is a build leftover in whichever working copy ran the suite across the rename: the
  interpreter writes `__pycache__` beside the source it imported, and the directory it wrote into kept
  the name the source had at import time.
* `git grep -l collection-4.0.0` returns 29 tracked files. Every one is prose or a register — the
  relocation records, the review censuses, `.editorconfig`, `docs/known-limitations.md`, the dated
  owner-decision and ADR files — and none is an import, a `sys.path` entry, a packaging include or a
  test fixture path. So a stale compiled tree under the retired name has zero tracked readers, and no
  module can be importing from it.

What this does not authorise. Owner decision G-2 rule-preserves this lane, and nothing here is licence to
delete a tracked path or to treat the name itself as cruft: the 102 rows that rename contributed to
`governance/relocation/relocation-register.csv` are the record of why the destination is one root and why
no further move is free. Removing a local `collection-4.0.0/`
bytecode leftover is an act on one developer's working copy, out of band and outside any commit — which is
also why no gate here can retire it for you. `git status --porcelain` will keep reporting such a tree
clean, because `.gitignore:1-2` ignore `__pycache__/` and `*.py[cod]`; that file's own comment is explicit
that those entries are "a `git status` readability rule, not an integrity rule", and a clean status has
never claimed that no untracked bytes sit beside the tracked ones.

What the tree already does about that gap, and exactly how far it reaches — measured rather than asserted.
The freeze inventory enumerates `git ls-files` through `oaif/baseline.py:244 tracked_paths()`, whose
docstring records that `__pycache__` is therefore "absent from each by construction rather than by an
exclusion list", and `oaif/baseline.py:158 refuse_build_artifacts()` refuses a tree carrying `build/`,
`dist/` or `*.egg-info` through `baseline-verify`, so a hosted run cannot pass over such bytes. Both
statements are narrower than a reader might infer: the walk names only tracked paths, so it cannot see an
untracked shadow at all, and the refusal globs `ROOT` (`oaif/baseline.py:168`), so a stale compiled tree
under a retired *lane* name is outside its field of view. `oaif/sdk.py:1078` drops
`__pycache__` from the shipped mirror, and the tree-scanning tests exclude it on their own terms
(`tests/test_layout.py:82`, `tests/test_layer_contract.py:70`, `tests/test_release_gates.py:227`,
`tests/test_cli_surface.py:120`) — which is why a leftover can neither be attested nor mistaken for source
by those readers, but also why nothing in this tree reports one. This wave adds no wider bytecode sweep: a
repository-wide "no untracked importable bytes" gate is a new check with a new test file and a new red on
every contributor's cache directory, and choosing that trade is an owner act, not a documentation fix.
