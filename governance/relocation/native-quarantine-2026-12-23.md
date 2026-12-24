# The native quarantine of 2026-12-23, as executed

Dated record of owner decision G-3, written at the reconstruction tip 3382277 by lane G-3c on
2026-12-23. It records what the quarantine did, what it left alone, what it cost in reader repairs,
which cardinality numbers now hold the result in place, and which gates this wave leaves red because
a derived record still describes the tree before the move. It is not an approval: no reviewer,
approver or sign-off is recorded here or anywhere in this lane, and governance/relocation/relocation-register.csv
carries review_status = NOT_RECORDED on every native row.

Nothing in this file cites a repository path inside backticks and no directory is named as a span,
per the published-surface rule of owner decision F-10. See the last section for why that matters more
than it looks.

## 1. What moved, and why the destination is tools/

21 modules left the shipped package: oaif/native.py plus the 20 native_* protocol, ABI, measurement
and serialization leaves. They are tracked at tools/native.py through tools/native_v2x.py and were
rewritten to absolute oaif.* imports on the way out. The move is commit 017cc5b; the citation
repointing that had to follow it across tests, workflows, specification and docs is commits abe7429,
161ce02 and df6fad1, merged at e7e7e99.

The reason is the directive's own scope line: executable product integrations and physical or virtual
laboratory realization sit outside the normative contract scope, and 7,248 lines of technology-facing
verification code were being shipped inside the package that the contract depends on nothing. Owner
decision G-3 accepted the tools/ destination on 2026-12-23 with the precondition that the readers be
repaired first.

Three properties make the destination correct rather than cosmetic:

- pyproject.toml:121 declares packages = ["oaif"]. tools/ is therefore in no wheel and no sdist
  module list, so the hardware-facing lane leaves the installed surface entirely while staying
  present and runnable in the source tree. This is why the lane was quarantined rather than archived:
  an archive loses the ability to run the slices, and the slices are the only evidence the mapping
  records carry.
- There is deliberately no tools/__init__.py. Adding one would make tools a package of record, which
  the declaration above says it is not. The lane is read as an implicit namespace package, the form
  already in use at oaif/__main__.py:26.
- tools/ is now 24 tracked files: the 21 moved modules, tools/native_headers.py which was already
  there, and tools/review_census.py and tools/version_sync.py. A reader who counts 22 files matching
  tools/native* is right and is not seeing an extra move: tools/native_headers.py and
  tools/native_pins.py are two of those 22, and native_headers.py never lived in the package.

Three inbound module-scope edges were cut at the same time, without losing behaviour:
oaif/profile_registry.py no longer reaches a hardware-facing record at load time and reads the native
group through oaif/catalog.py; oaif/vocabulary.py builds its native schema block from NATIVE_PROFILES
rather than from the umbrella module; oaif/register.py's slice_module literal follows the lane. The
binding-catalog population is unchanged by that surgery.

## 2. What stayed

oaif/dds_types.py did not move. It is the sole member of PACKAGE_SURVIVORS at
tests/test_layer_contract.py:136, the sole CAMPAIGN_PACKAGE_SURVIVORS entry at
tests/test_cli_surface.py:99, the sole MEASURED_CAMPAIGN_IN_PACKAGE value at
tests/test_release_gates.py:141 and the surviving vendor adapter named in the L6 comment of
tests/test_layer_contract.py:44. It carries the module-scope cyclonedds imports at
oaif/dds_types.py:17 and :18, which tests/test_release_gates.py:161 records as data rather than
arguing away. A survivor is not an externalisation waiting on a decision, and its register row said
EXTERNALIZE with a destination of archive/native-2026-12-22/oaif/dds_types.py before this lane wrote
the correction; the corrected row and the 21 moved rows are in the handoff CSV described in section 6.

The shipped package is 32 modules and is pinned as such at tests/test_release_gates.py:115. Nothing in
oaif/ imports the lane at module scope after the move: the only package-side read of it is the
function-local import at oaif/__main__.py:26, which is how the CLI reaches the campaign when a run
asks for it and is what keeps the boundary checkable rather than ceremonial.

## 3. The readers had to be repaired before the move, and that is the part that was easy to skip

The boundary gate could not see the thing it was about to certify. Three readers were defective in ways
that only a move exposes:

- tests/test_layer_contract.py's import graph required an import statement's module attribute to be
  truthy. A bare relative import has no module, so oaif/vocabulary.py:46 and oaif/__main__.py:13 sat
  in the graph as zeros. Two real edges were recorded as nothing, in the file whose single job is to
  see edges, and the lane that found it was about to certify that removing them was a behaviour change.
- tests/test_cli_surface.py's module_names() and tests/test_architecture_inventory.py's package scan
  walked only the top level of oaif/. Both became capable of missing an entire subpackage.

All three read recursively now, with an existence filter so that a package-symbol import such as
from . import GRAMMAR_IDENTITY is not misread as a module edge. The repair proves itself instead of
asserting: bare_import_edges() at tests/test_layer_contract.py:119 measures the difference between the
repaired reader and a reproduction of the defective rule, so the pin over it is empty exactly when the
repair stops working; a planted subpackage proves the recursion is not inert; a planted violation turns
the gate red.

The vacuous glob the move then exposed was in a test file, not in the plan. tests/test_native_bindings.py
had globbed the package directory for native*.py. The moment the modules moved that glob returned an
empty list, and every structural guard in that module walks that list — so the suite would have gone
green by exiting its own field of view, reporting a clean boundary for a set it could no longer see. It
reads the destination root at tests/test_native_bindings.py:26 and refuses a short field of view at
:35-38. This is the class of failure the mode instruction of 2026-12-23 tells every lane to hunt for
statically, and it is invisible to a run-only verifier.

Two more of the same class survived this lane and were repaired in the orchestrator's fold on the same
day, both found by reading for the move rather than running the suite. tests/test_version_authority.py
looped over ("models.py", "native.py") and composed each under ROOT/"oaif", so after the move the loop
raised FileNotFoundError rather than reporting an identity site -- and the second census in that module,
test_derived_identity_sites_are_not_zero, walked only the package while its carrier list still named
native.py, which fails in the direction that hides a lost guard rather than the direction that shows one.
tests/test_evidence_classes.py was worse in kind: its public-surface census read PACKAGE.glob("*.py")
while NON_CLAIM_MODULES still carried native.py and native_accelerator.py, so the gate reported "a module
recorded as a non-claim now has every function named by a test" -- a stale-record diagnosis for a tree that
had merely moved the module. All three now read both boundary roots, keyed on file names, with a refusal
that no name is shared between the roots and a positive control that the destination root contributes.
Measured statically at the fold: 521 public functions across the two roots, 131 unclaimed over 24 modules,
and both set-equality directions of that gate empty.

## 4. Cardinality pins, with their numbers

Every collection the move made smaller or re-pointed is pinned to a measured count, so a shrunken field
of view fails instead of passing.

| Pin | Site | Number | What it refuses |
| --- | --- | --- | --- |
| BOUNDARY_ROOTS | tests/test_release_gates.py:111 | 2 roots | a boundary check that scans only the shipped package |
| MEASURED_PACKAGE_CENSUS | tests/test_release_gates.py:115 | 32 modules | the shipped census shrinking to green |
| MEASURED_LANE_CENSUS | tests/test_release_gates.py:126 | 24 modules | the destination root going unseen |
| MEASURED_CAMPAIGN_IN_PACKAGE | tests/test_release_gates.py:141 | 1 (dds_types) | the survivor drifting back in or out |
| MEASURED_HOST_IMPORT_CENSUS | tests/test_release_gates.py:161 | 9 entries | a host-import exemption that suppresses nothing |
| NATIVE_MODULE_COUNT | tests/test_native_bindings.py:34 | 22 files | the repointed glob matching nothing |
| NATIVE_MODULE_COUNT | tests/test_native_slice_ceremony.py:31 | 22 files | the same vacuity in the ceremony suite |
| NATIVE_SLICE_MODULE_COUNT | tests/test_binding_catalog.py:61 | 22 files | the catalog's native population dissolving |
| EXPECTED_NATIVE_TEMP_SITES | tests/test_temp_hygiene.py:27 | 11 sites | a scratch-site census that stops finding files |
| PACKAGE_SURVIVORS | tests/test_layer_contract.py:136 | 1 | an unannounced change of survivor |
| CAMPAIGN_PACKAGE_SURVIVORS | tests/test_cli_surface.py:99 | 1 | the declaration drifting from the measurement |
| ONNX three-holder agreement | tests/test_spec_claims.py:913, asserts at :959 and :966 | 1.32 | the leaf series disagreeing with the record or the install pin |

The last row is this lane's addition. Owner decision G-3 moved the ONNX record to tools/native_pins.py
and left oaif/profile_registry.py stating the series by hand, with a comment that recorded the split as
a gap deliberately open. That gap is closed: the constant ONNXRUNTIME_SDK_SERIES must equal the first
two components of the record's version and the series of the onnxruntime row of
requirements-verification.txt:101. Measured statically at this tip the three agree — 1.32, 1.32.0 and
onnxruntime==1.32.0 — and each input is required to be present and two-component before any comparison,
so the gate cannot pass over a missing row.

## 5. Gates this wave leaves red, and the generator that fixes each

Every entry here is a derived record describing the tree before the move, not a defect in it. Nothing
below was executed by this lane; the owner's instruction of 2026-12-23 makes the remote consolidated
run the verifier, and the generators are the orchestrator's last commit.

- governance/baseline-4.0.0.json carries 21 keys naming oaif/native* files. The freeze gate refuses it.
  Fixed by python -m oaif baseline-build, then attested by python -m oaif baseline-verify.
- governance/completion-register.json carries 280 occurrences of pre-move native paths, 151 of them
  oaif/native.py. Fixed by python -m oaif register-build.
- governance/normative-status.json is keyed by tracked paths and holds 21 pre-move keys, so the
  coverage rule at tests/test_normative_status.py — the register's key set equals the tracked set in
  both directions — is red until the record is re-keyed.
- governance/relocation/normative-status-ledger-seed.csv is tracked and holds 21 rows keyed on the
  pre-move paths, so the rule at tests/test_normative_status.py:89 — the ledger's derived rows equal the
  tracked path set — is red until it is re-keyed. No committed generator writes that file, so this is a
  hand fold, and it is the specific one the corrected rows in section 6 exist to serve.
- governance/relocation/review-census-484b15b.csv and collection/review-census-2f2a57f.csv each carry 21
  rows at pre-move paths, plus a line count for tests/test_spec_claims.py that this lane grew by 61
  lines. Regenerated as a new revision-keyed file by python tools/review_census.py, never edited in place.
- governance/verification.md publishes the collected suite size as 1050 test methods at :106; the count
  this lane's added method makes is 1051, and the same sentence's 80-module grep figure moves from 1054
  to 1055. tests/test_spec_claims.py:710 refuses the disagreement. No committed generator writes that
  section, so it is re-published in the same fold that re-runs the registers.
  Measured at the merged tip instead, by the rule that gate uses (one def test_ per match over the
  80 top-level tests/test_*.py files): the fold publishes **1055**, not 1051. The lane counted only its own
  addition; between the snapshot's d3a2be1 and the merged branch five methods arrived — three in
  tests/test_layer_contract.py from the repointed reader guards, one in tests/test_release_gates.py refusing
  a hardware-dependent import on the contract-only lane, and this lane's ONNX leaf in tests/test_spec_claims.py.
  The dated chain in that sentence carries all five, and the claim pattern is asserted unique in its section,
  so the figure appears once.
  Dated 2026-12-23, at the revision this wave publishes: two more things happened to that sentence. The fold
  corrected the gated figure and left its neighbour stale — the same 80-module grep count it names was published
  as 1054 when the identical command returns 1061, and it returns 1062 now. Both figures are re-published, with
  the six prose sites verified to sit in the four files that sentence already names. And the register graph that
  this lane repaired in its readers was itself blind in the same way: oaif/register.py enumerated only the package
  in module_paths() and matched only the oaif prefix in its three import patterns, so the derived
  implementation_location lists lost 181 pointers net — 290 gone and 109 repointed — because 135 rows named
  oaif/native.py and 87 named oaif/native_pins.py, and 17 rows each named oaif/__init__.py,
  oaif/profile_registry.py, oaif/value.py and oaif/wire.py, which are reached through the lane and so
  disappeared with it. That is the vacuous-field-of-view
  class again, in the generator rather than the test, and invisible to any run because register-verify returns 0
  over the shrunken artifact. The lane is in the graph now and the register gained a method to keep it there,
  which is what takes the published census to 1056. The repair is deliberately length-neutral — twelve lines
  added, twelve removed, with the import alternation written into the existing patterns rather than into a new
  constant and the rationale carried here instead of in a comment block — because this corpus cites
  oaif/register.py by line number at twenty-eight sites (fourteen of them :1637), and an edit that shifts a
  file by 23 lines silently moves every one of them off its statement.
- The digest-index gate at tests/test_digest_index.py is reported in the quarantine commit as already red
  before any move existed, which makes it pre-existing at the base of this wave rather than derived-record
  staleness. It is re-pinned by python -m oaif digest-index, the form the consolidated job runs at
  .github/workflows/verify.yml:763; no digest-index record under governance/ is tracked at this tip, so the
  re-pin lands in the evidence directory, not in a committed file. Because a digest is pinned elsewhere,
  this lane preferred append-only and length-neutral edits wherever a cited location had to stay put:
  tests/test_spec_claims.py's new method sits after the last one, so the :836 gate the leaf comment cites
  and the :235 line the release-acceptance matrix cites both still resolve.

Dated 2026-12-23, at the revision this wave publishes: every item in this list is now closed, and the
closure is measured rather than asserted. governance/baseline-4.0.0.json is re-pinned at 652 file rows
over the folded tree, its source revision the census commit, and python -m oaif baseline-verify returns
652 files verified. The disposition this programme records is BLOCKED. The freeze manifest holds no such key
for it: the record-key gates call the absent field release_eligibility, and where a predecessor of this file
said the manifest carried it under that name, that was a false location -- it stands here as a correction
rather than being repeated. What the manifest does keep is its `status` field, and its value is
FROZEN_REVIEW_CANDIDATE, the literal the writer returns rather than one typed in here. Neither statement is
an approval, a review, an attestation or a release decision. The completion
register is re-published over the widened graph at 477 rows and 1,966 implementation_location tokens, and
register-verify returns its full census at rc 0. governance/normative-status.json re-keys to 653 rows
equal to the tracked path set in both directions, 22 rows on the lane and none on the pre-move paths,
every row still NOT_RECORDED. The review census is re-named to the content commit it measures and holds
650 rows, and the status record and census both re-derive byte-identically in their write-free check
mode. The ledger seed carries no pre-move key. governance/verification.md publishes 1056 test methods and
the grep figure 1062. And the digest-index gate, reported above as already red before any move existed,
is now green: built to a scratch destination outside the tree and verified, it reports status MATCH over
29 artifacts, zero changed paths, zero unindexed paths, zero record problems and freeze_agreement AGREE
with no diverged or unfrozen path, with approval still NOT_ASSESSED. No digest-index record is tracked at
this tip, so that closure cost the repository nothing and the re-pin remains a run artifact, as this
section said it would.

Not red, but worth naming: the coverage job no longer instruments the native lane at all, because
.coveragerc keeps source = oaif and coverage-report.yml dropped the facade path. The campaign's execution
is evidenced by the consolidated verdict, not by a percentage. A reader who expects a native coverage
number will find none, which is the intended shape of a quarantine rather than an omission.

## 6. The register rows, and where they are

This lane did not edit governance/relocation/relocation-register.csv. The G-2 lane's relocated collection
rows land in the same file — 102 of them per its brief, against the 99-row census the register carries at
this tip — and a shared-file merge is how a wave loses rows. The corrected 22 native rows are therefore
written outside the repository, to scratch/g3-native-rows.csv, in the register's own column order, for the
orchestrator to fold. Folding them replaces 22 rows and adds none, so this lane leaves the register's row
count exactly as it found it.

The rows are machine-validated before commit of anything else: 22 data rows, header identical to the
register's 10 columns, every proposed_destination present in git ls-files, dispositions limited to the
two owner-decision terms, LF bytes throughout. The path column deliberately keeps the pre-move key
(oaif/native.py and friends) while proposed_destination carries the tracked path, so the orchestrator
re-keys the derived ledger seed against a stable join.

## 7. Surface

The last measured row of governance/relocation/published-surface-budget-2026-12-23.md:33 records 371
files and 6,540,332 B against the 6,710,886 B early-warning ceiling. The post-move figure is the
orchestrator's to take with a run and this lane does not estimate it. This file costs 13,857 B and adds
one served document to a headroom the lane brief describes as roughly 19 KB after the other lanes'
folds, which is why it carries no path in backticks and no directory span: its cost is its own bytes and
nothing else. The budget file records what the alternative looks like — a draft of it named a directory
as a span and expanded 90 files and 2,878,756 B.

Dated 2026-12-23, in the orchestrator's fold: the figure in that sentence is the lane's own snapshot and is
already two revisions behind. The blob this file carries at ff74a03 is 14,525 B, because §5 grew when the
test-method count in it was corrected to the merged tip, and the paragraph above about repaired readers adds
§3's two further findings, taking the file to 15,831 B. That is the self-reference the budget file names as
a pattern, running here on the file that quotes the pattern: the sentence is true one edit before its own
final wording. Net of the wave, the fold removes more from the surface than prose like this adds — 22 newly
resolving citations came to 690,587 B and 28 dead-ended ones released 825,694 B — and the post-fold figure
stays the orchestrator's to take with a run rather than estimate here.

Corrected in place, same day, by the orchestrator's fold: the claim that the fold removes more from the
published surface than prose adds it is FALSE as a net statement, and it was built from two citation
deltas -- 690,587 B newly resolving against 825,694 B released -- that were never a measurement of the
record. Measured on the built record at this revision the surface is 437 files and 8,138,229 B: inside
the publisher's caps by 75 files and 250,379 B, so the site builds, and over the early-warning ceiling
of 6,710,886 B by 1,427,343 B and 28 files, so both halves of the F-10 assertion fail. The wave's own
hand-written figures above stood at 371 files and 6,540,332 B with 170,554 B of headroom, which is the
number every lane believed it was spending against. One part of that growth is this fold's: re-publishing
the register takes its served artifact from 789,049 B to 809,658 B, and the fold also added a directory
citation of its own in a governance paragraph, which cost 332,834 B and 6 files before measuring caught
it and flattening it returned them. The rest is the corpus, and owner decision F-11 already filed the
consequence: the de-spanning remedy is exhausted, so this is an owner decision about the budget and not a
citation to delete. The figures, the per-document attribution and the fact that nothing was de-spanned to
improve them are recorded in the surface budget file and in that request as dated rows, not here.

Dated 2026-12-24, at the commit that answers F-11: the ceiling named twice above belongs to this file's own
date, and one bound has moved since. `oaif/status.py:108` now multiplies by 10, so the publisher refuses at
10,485,760 B and the four-fifths warning line every figure above was measured against is now 8,388,608 B. No
row above is restated -- 6,710,886 B is what the warning was when each was taken -- and the answer that moved
it, together with the measurement showing that no remaining prose narrowing could have paid the debt, is
`governance/owner-decisions-2026-12-24.md`.
