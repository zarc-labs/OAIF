# Published surface budget -- the 2026-12-23 narrowing pass

Status: MEASURED RECORD / NON-NORMATIVE / REVIEW ONLY. Nothing here is approved, admitted,
qualified or certified, and no reviewer, actor or decision date is recorded. Every figure was
measured on the revision named beside it; the reproduction command is given once, below, so a
reader can re-derive all of them rather than trust this file.

## What is bounded, and by what

Three separate bounds govern the candidate status surface, and only the first two are the site's own:

This table is the live map, so it is re-derived rather than remembered. One command reproduces every
figure in the Value column from the source constants --
`python -c "from oaif import status; print(status.MAX_BYTES, status.MAX_SITE_BYTES, status.MAX_SITE_FILES, status.MAX_SITE_BYTES * 4 // 5, status.MAX_SITE_FILES * 4 // 5)"`
-> `1048576 10485760 512 8388608 409` (run 2026-12-24 at `85f69e3`, and again at the integrated tree `a0f09ee`, where `oaif/status.py` is 647 lines) -- and the decision column names who
set each bound, so a re-base has one place to update. The locators were re-measured the same day: this
table cited `oaif/status.py:108`/`:109`/`:326`/`:328`/`:517`/`:519` and `tests/test_status.py:440`/`:455`, then again to `:117`/`:118`/`:369-372`/`:567-570` and `:505`/`:520` before this fold,
eight positions that had already moved out from under it -- `oaif/status.py` is 619 lines at `85f69e3`
against 474 at `e2cf075`, and `:108` now carries a comment while the multiplier sits at `:117`. They are
given by symbol with the line beside it, because the symbol is the durable half.

| Bound | Value | Owner decision that set it | Where it is asserted, re-measured 2026-12-24 |
| --- | --- | --- | --- |
| Publisher refusal, files | 512 | F-10 of 2026-12-22 (cap kept, warning added) | `MAX_SITE_FILES = 512` at `oaif/status.py:119`; refused during the walk at `:387-388` and again at `:433`, re-checked on the assembled surface at `:595-596` (this row cited `:109`, `:326` and `:517`, the pre-F-11 record `:252`/`:422`; only positions moved, never this bound -- the bound F-10 declined to weaken) |
| Publisher refusal, bytes | 10,485,760 = 10 x `MAX_BYTES` (1,048,576) | multiplier re-based 8 -> 10 by F-11 of 2026-12-24 | `MAX_SITE_BYTES = 10 * MAX_BYTES` at `oaif/status.py:118`; refused at `:389-390`, re-checked at `:597-598` (this row published 8,388,608 while the multiplier stood at 8, and 8,388,608 is now the *warning* line below, not the refusal) |
| Early-warning ceiling, files | 409 = four fifths of 512 | F-10 of 2026-12-22 | `test_published_surface_stays_inside_its_early_warning_margin` at `tests/test_status.py:524`, `file_ceiling` at `:533` |
| Early-warning ceiling, bytes | 8,388,608 = four fifths of 10,485,760 | F-10's ratio applied to F-11's cap | same test, `byte_ceiling` at `:534` -- this figure is what the table recorded as the refusal for a day |
| Record self-limit, tree nodes | 50,000 | named as a third published bound by F-11's answer to its own Q4 | `MAX_NODES = 50_000` at `oaif/contract.py:40`, enforced by `check_tree` through `canonical` on the record itself |

F-10 keeps the closure rule and both caps untouched and adds the early-warning ceiling instead, so
a wave is told to narrow its prose *while prose can still be compacted* rather than after the
publisher refuses. The remedy that decision names is a citation remedy: de-span a token, or narrow a
directory citation to a file one. This file records the pass that applied it.

## Measured states

| Revision | Published files | Published bytes | Record tree nodes | Build verdict |
| --- | --- | --- | --- | --- |
| `b3ee4be66669e742033a3a48876c42e82519b568` (`main` = `pre-main` = 4.0.0) | 344 | 5,811,015 | -- | succeeds; 899,871 B of ceiling headroom |
| `cc7d556` (this branch's tip, before the pass) | -- | -- | 70,655 | **refused twice**. At the committed caps: `status: published surface exceeds 8388608 bytes`. With both caps lifted for measurement only, the citation closure is 614 files / 11,618,475 B over 7,478 citation rows, and the build still refuses at `source: parsed node or depth limit exceeded`: contract.check_tree, which counts a mapping key as a node, walks 70,655 nodes in the record against `contract.MAX_NODES` = 50,000. No record total exists at this revision because the record never finishes serialising |
| this tree, with these two records held aside | 369 | 6,516,779 | 12,118 | succeeds; 194,107 B and 40 files of headroom under the early-warning ceiling. Measured this way because the pass is what is being measured, and this file plus the F-11 request are themselves part of the surface it describes. The citation closure alone is 362 files / 6,090,805 B, so the pass shed 5,527,670 B of closure and cut the record's node walk by 58,537 |
| this tree as committed | 371 | 6,536,582 | 12,507 | succeeds; **174,304 B and 38 files of headroom** under the early-warning ceiling, 1,852,026 B and 141 files under the publisher's caps. Citation closure 364 files / 6,110,061 B over 1,166 rows. The two records added 2 files / 19,803 B and 389 nodes to the surface, and their own directory citations had to be flattened: a draft of this file cited `` `research/` `` and expanded 90 files / 2,878,756 B, which is the failure mode the F-10 ceiling exists to catch and the reason it is asserted against the built record rather than against prose |
| the same tree after the two ledger rows this settlement required were added to `governance/verification.md` (the failed run `51314115498` and the settled run `51317565190`), measured before the rows added to these two records in this same commit | 371 | 6,540,332 | 12,535 | succeeds; 170,554 B of headroom under the early-warning ceiling. No new file: prose added to a document already on the surface costs its own bytes and nothing else, which is the cheap case. Pinned to the content commit deliberately -- the census and manifest re-pins that must follow it change both figures, and their values belong to a later dated row rather than to this one, for the reason given in the last section |
| de50148 (this branch's tip as of the G-1 wave) -- the clean baseline the wave sits on | 371 | 6,554,799 | 12,577 | succeeds; 156,087 B and 38 files of ceiling headroom. Citation closure 364 files / 6,128,278 B over 1,176 rows |
| the same tip with the G-1 / post-G-1 wave applied (182 modified paths, 0 added), measured at the state this record ships in | 374 | 6,690,765 | 13,943 | succeeds; **20,121 B and 35 files** of ceiling headroom, 1,697,843 B and 138 files under the publisher's caps. Citation closure 367 files / 6,262,460 B over 1,341 rows -- +3 files, +134,182 B and +165 rows over the baseline. The three newly published paths are governance/owner-decisions-2026-12-23.md, governance/relocation/destination-decision.md and grammar/capability-matrix.md, 60,636 B together, each reached by exact file spans (10 spans in 8 documents, 1 in 1, and 7 in 6); the remaining 73,546 B is the growth of paths HEAD already served. No directory span was added, and nothing dropped out of the closure. **Self-reference:** this file is on the surface it measures, so the row is true one edit before its own final wording and moves by the bytes of that wording; the first two figures in it read 374 / 6,687,077 until the section below this table was written. Reproduce both, at whatever commit carries this file, with the two commands that follow |

| d3a2be1 (the G-1 content commit) from a clean checkout, measured when the research lane arrived on top of it | 374 | 6,691,418 | -- not measured; this row exists to fix the baseline a delta computes from | succeeds; 19,468 B and 35 files of ceiling headroom. **653 B above the row above**, which was measured mid-wave before the last content edits landed — that row stays as dated text and this is the figure to subtract from |
| e7a991d (recon/research-sources: the W3C Process capture, the AUTOSAR and ITU-T re-reads, and the four governance corrections they required) | 374 | 6,695,292 | -- | succeeds; **15,594 B and 35 files** of ceiling headroom, 1,693,316 B and 138 files under the publisher's caps. **+3,874 B and +0 files** over the row above: the two new records live under research/ and are cited by nothing, so they publish nothing, and the whole cost is prose growth in four documents already on the surface (governance/maturity-model.md, governance/attributes/regulatory-register.md, governance/attributes/digital-twin-attributes.md, research/standards-body-alignment-2026-12-21.md) plus two length-preserving line-number repoints. No directory span, no new file span, nothing dropped out of the closure. **Self-reference, reproduced:** writing this row into the file it measures moved that file's own contribution and took the record from 6,695,292 to 6,696,444 — 1,152 B — leaving 14,442 B of headroom; the two figures in this row are the before and after of its own authorship |
| the research lane, two commits later (the CAPI publisher read and the statement-map supersession it forced), measured before the row in this cell was written | 374 | 6,698,005 | -- | succeeds at that measurement; 12,881 B of ceiling headroom before this row's own wording, **11,381 B after it (6,699,505 B, 374 files, measured post-edit and stated here rather than chased back into the cell)**. The delta is **+1,281 B over the previous commit's final measured value of 6,696,724 B** — note that this is not the 6,695,292 the row above prints, because that row and the commit that followed it each moved the figure after measurement, which is the self-reference class this file keeps recording instead of hiding. All of the growth is prose in documents already on the surface (conformance/statement-map.md and this file); still zero newly published files. **Correction to the row above:** the sentence that introduced the reproduce block below was consumed by the edit that added these two rows, and is restored with them — the same dropped-sentence class this lane hit once before mid-wave, caught by reading the file rather than trusting the edit result. test_normative_status stays FAILED(failures=2) identically before and after this lane, verified by stashing the work and re-running: the same two derived-record tests, with the new paths joining an already-failing uncovered set rather than creating a new class |

| the reconstruction fold, measured at the content commit that carries this row (before the census and manifest re-pins that must follow it) | 437 | 8,138,229 | **over by 1,427,343 B and 28 files**; still 75 files and 250,379 B inside the publisher's caps, so the build succeeds | `tests/test_status.py:440` and `:455` both fail: the surface is past four fifths of each cap while the caps themselves hold. Closure 430 files / 7,697,168 B over 1,458 published citation rows, with **zero** not-published rows, so no gap was opened; the record carries 7 generated entries totalling 441,061 B. **This fold's own cost was a directory span, and it is gone:** a paragraph added to GOVERNANCE.md cited that directory in backticks and took the closure to 436 files / 8,025,588 B; flattening it to prose returned 6 files and 332,834 B, which is class 3 of the ledger above arriving through the smallest possible edit, and is why F-10 asserts the bound against the built record rather than against prose. Measured with the verbatim command below. Attribution of what remains: **122 files / 1,680,786 B are published because exactly one document cites them**, of which 50 files / 919,405 B hang on this wave's acceptance matrix (all test modules, cited by path for their assertions) and 14 files / 329,756 B on the owner-decision record. Nothing was de-spanned to make this row read better, because the request below says the remedy is exhausted; the figures are filed there instead |
| `3150fd0` plus the crosswalk pair re-pointed at the container whose add history the probes describe, measured at this state before the row's own bytes and with the census and manifest re-pins still pending | 437 | 8,152,749 | **over by 1,441,863 B and 28 files**; still 75 files and 235,859 B inside the publisher's caps, so the build succeeds | `tests/test_status.py:440` and `:455` still fail, unchanged in kind: the surface sits past four fifths of each cap while the caps hold. The file count is the row above's because no citation was added or removed -- the two probes changed the answer they publish, not the paths they name, and the container spelling they now carry is already published by this record without backticks, so it costs nothing beyond the command strings and the note. Nothing was de-spanned, de-cited or relaxed to hold the figure down; the ceiling remains the owner decision requested in governance/relocation/owner-decision-request-F-11-surface-budget.md |

| `58c3cfc` (the CI-repair fold: readers widened to both relocated roots, the crosswalk re-anchored on its new root, the five uncited controls named, the register re-derived), measured at this commit before the census and manifest re-pins that must follow it | 437 | 8,140,017 | **over by 1,429,131 B and 28 files**; still 75 files and 248,591 B inside the publisher's caps, so the build succeeds | `tests/test_status.py:440` and `:455` still fail, unchanged in kind: the surface sits past four fifths of each cap while the caps themselves hold. The file count did not move; the bytes did, and the movement is measured rather than estimated. The 15 paths this fold changed are +1,034 B of blob bytes between them -- the largest single spend is the 753 B `specification/requirements.md` took to cite the five test functions, then 501 B of dated correction in the quarantine record -- while the crosswalk pair gave 1,029 B back by dropping the `collection-4.0.0/` spelling. Closure therefore rose 7,697,168 -> 7,698,198 B, and the 7 generated entries rose 441,061 -> 441,819 B because the re-derived register (809,658 -> 809,989 B) is what those views render. Total 8,138,229 -> 8,140,017 B. No citation was removed, no span flattened and no assertion relaxed to hold the figure down; the ceiling remains an owner decision under F-11, filed in governance/relocation/owner-decision-request-F-11-surface-budget.md

| `e2cf075` plus the F-11 identity rule of 2026-12-24 (the rule in `oaif/status.py`, its five tests, and eight test-module citations in this wave's acceptance matrix converted to identity references), measured at this state with the two dated entries written beside this row and before this row's own wording | 437 | 8,191,219 | **over by 1,480,333 B and 28 files**; 75 files and 197,389 B inside the publisher's caps, so the build succeeds. Closure 430 files / 7,749,399 B over 1,478 published rows with **zero** unpublished rows, plus 8 identity rows pinning the digests of the converted modules. **The rule bought zero bytes and zero files**: the eight modules are served anyway by one trailing-slash citation of the test directory at matrix line 318, which serves 92 files / 2,082,499 B, and a file-level identity marker cannot un-serve what a directory span serves. The whole +21,359 B over `e2cf075`'s measured 8,169,860 B is the growth of three paths already on the surface -- `oaif/status.py` +5,923 B, `@identity tests/test_status.py` +13,091 B, the matrix +2,345 B -- which is the self-reference class this file records rather than hides. **The de-span the ceiling's own message asks for was measured and refused:** flattening that one directory span gives 387 files / 7,261,060 B, inside the file ceiling by 22 files and still **over the byte ceiling by 550,174 B**, so it would take 50 files of test source off the surface and leave the byte limb failing regardless. No cap, ceiling or assertion moved, and the file count never changed |

Reproduce the record figures from a checkout of the named revision with:


```text
python -c "import sys;sys.path.insert(0,'.');from oaif import status;\
rec,_=status.build('0123456789abcdef0123456789abcdef01234567');\
print(rec['published']['file_count'], rec['published']['total_bytes'])"
```

Reproduce a citation-closure figure, which is what the caps-lifted rows above are, with the same call
after raising both bounds -- the refusal is the point of measuring it, not an obstacle to it:

```text
python -c "import sys;sys.path.insert(0,'.');from oaif import status;\
status.MAX_SITE_BYTES=10**12;status.MAX_SITE_FILES=10**9;\
f,_,_,c=status.surface('4.0.0');print(len(f),sum(x['bytes'] for x in f),len(c['published']))"
```

The byte figures are the **built record**, which carries seven generated entries totalling 431,175 B
(index.html and the five role views plus the suggestion lane). A raw citation-closure sum understates
them by exactly that amount, which is why the pass is measured here against the record and not against
`status.surface()`.

## What the pass narrowed, by class

| # | Class | Edits | Surface effect |
| --- | --- | --- | --- |
| 1 | Duplicate predecessor-contract path spans in the wave's own crosswalk prose | 100 spans in `governance/relocation/dialect4-contract-crosswalk.md` | the gate that reads that file needs its headings and 12-character blob prefixes, not its path spans, and still passes |
| 2 | Directory spans in wave documents | 111 | each cited directory had been served file by file at every depth |
| 3 | Trailing-slash directory spans estate-wide | 161 | the largest single class; governance/, tests/, oaif/ and collection-4.0.0/ trees |
| 4 | Five heavy dated artifacts cited as blobs | 5 spans | research/oem-interface-evaluation-2026-12-20/oem-interface-evaluation.json, its third-party-inventory.cdx.json, collection-4.0.0/trace/engineering_twin.json, research/global-sdv-coverage-2026-12-18/dispositions.md, collection-4.0.0/review-census-2f2a57f.csv |
| 5 | The research derivation class | 38 spans across 14 served documents | 21 files / 427,814 B: 14 of the 15 research notes, plus the 6 tests/ modules and oaif/native_description.py -- cited as the path revision 5e06d63 held; that module is tools/native_description.py since owner decision G-3 on 2026-12-23 -- that nothing but research cited. Measured as 22 files / 455,388 B with every research edge removed; one of them, research/global-sdv-coverage-2026-12-18/coverage-obligations.csv at 27,574 B, stayed published through the specification exemption below |
| 6 | The crosswalk machine twin | 2 spans | governance/relocation/dialect4-contract-crosswalk.json, 202,347 B -- its prose rendering is published, so the crosswalk was on the site twice |
| 7 | One prose-shaped span | 1 | `` `oaif/...` `` in `governance/relocation/relocation-plan.md`: it matches no path, so it published nothing and only opened a `DIRECTORY_NOT_PUBLISHED` gap that the zero-gap assertion refuses |
| 8 | Restored after over-reach | 8 spans put back | field and member names (`profiles`, `facets`, `extensions`, `examples`, `DATA_DIRS`, governance) that the sweep had flattened although they name no location |
| 9 | One citation **added** | 1 | `conformance/vectors/` in `conformance/README.md`: the engineer view links all 35 vectors and role_views() refuses a view link the surface does not serve, so the corpus has to be cited for the site to be publishable; the 35 vectors are 31,645 B |
| 10 | Directory spans in the normative corpus itself | 12 spans over 3 files: 8 in specification/extensions.md, 3 in specification/requirements.md, 1 in specification/architecture.md | the exemption below covers the research derivation class, not directory citations: a code span naming a tree publishes that tree wherever it stands, and normative prose is where the largest trees were named. All 11 affected lines differ by backtick characters and nothing else, measured over the diff, so no normative word changed. Flattening them did move the bytes of specification/extensions.md, which governance/extensions/register.json pins as its criteria document, so build_records.py re-ran: it re-pinned that digest and, in the same pass, re-resolved stale clause pointers in four extension records from specification/core.md:95 to :105. That is the first CI-visible break this wave caused, and it is the coupling a prose-only narrowing silently carries |

## The rule this pass applied

Stated as a rule, because a future wave needs the rule rather than this ledger:

> The published surface serves the normative corpus, the gate records, the machine registers that
> published counts are taken from, the conformance corpus, and the checker and test sources cited by
> path. It does not serve a second copy of a record whose rendering it already serves, and it does
> not serve dated research derivation notes -- `governance/normative-status.json` classifies every
> path under research/ as `rationale`, which "states no obligation". A document that names one of
> those still names it: the repository path stays in the sentence and only the code span, which is
> what makes the site publish the file, goes.

`specification/**` is exempt from the last clause. A citation the normative text opens is
claim-bearing by definition, so research/global-sdv-coverage-2026-12-18/coverage-obligations.csv
stays published through `specification/requirements.md:75`.

## The G-1 wave's own pass over this ceiling (dated 2026-12-23)

The row above is the second time this ceiling has bound a wave, and the second time the wave was
writing governance prose. Measured mid-pass, before any remedy, the built record stood at **6,884,501
bytes -- 173,615 B over the early-warning ceiling** -- from edits that added no corpus and removed
nothing. The cause was the citation rule, not the content: the two change records filed against
owner decision G-1 (CR-2026-12-007 and CR-2026-12-008) named the checker paths they defect, and a
code span that names a path publishes it.

The most expensive single span was docs/versioning.md -- unspanned here for the reason this section
is about -- 8,232 bytes of prose that cites four checker modules by path: oaif/artifacts.py at 5,047 B,
oaif/digest_index.py at 31,740 B, oaif/payload.py at 2,689 B and oaif/sdk_emitters.py at 39,984 B,
79,460 B of module tree behind one short document. That is the class-1 and class-3 failure mode of the
table above arriving fresh: a sentence that is *correct about the coupling* and silently pays for the
coupling. The first draft of this very section re-spanned that path and the record went 374 -> 379
files / 6,687,077 -> 6,779,082 bytes, 68,196 B over the ceiling, from one pair of backticks; the
re-measurement that caught it is the row above.

The remedy was citation-side only, exactly as F-10 prescribes. Two instances are worth naming because
they are the precedent classes, not one-off tidying: `grammar/capability-matrix.md:112` and
`governance/relocation/destination-decision.md:140`. In both the path stays in the sentence and only
the backticks go, so the claim a reader checks is unchanged and the site stops serving a module the
claim does not need served. No cap, ceiling or closure rule was touched, nothing was deleted, and
`specification/**` was left alone: that tree is exempt from the rule for the reason given below. After
the pass the built record sits at the figures in the row above -- some 20,121 bytes and 35 files of
ceiling headroom -- and `python -m unittest tests.test_status` reports 32 tests, OK, which is the gate
that asserts the F-10 ceiling rather than the publisher's caps.

What this pass does **not** do is answer F-11. It spends some 154,183 of the 174,304 bytes that the
previous row left under the ceiling (that row measured at the earlier commit; this one leaves a little
over 20,000), so the choice the owner is asked to make about the budget is now harder, not resolved: the
next wave of this size needs a decision about what the site serves, and there is no prose left to compact
that is not itself the evidence a published claim rests on.

## What this record does not claim

- No cap, ceiling or closure rule was changed by this record's pass, and no assertion was relaxed. Two anchors
  are named here because the pass re-aimed them, not because they agree: the constant pair at `oaif/status.py:118-119`
  (this row wrote `:108-109`, then `:117-118`) and the ceiling test at `tests/test_status.py:524-548` (it wrote `:440-458`, then `:505-523`) do **not**
  all carry the bounds owner decision F-10 set. `:119` `MAX_SITE_FILES = 512` does, and so does the four-fifths ratio
  the ceiling test asserts; `:118` reads `MAX_SITE_BYTES = 10 * MAX_BYTES`, the multiplier owner decision F-11 of
  2026-12-24 re-based from 8 (`governance/owner-decisions-2026-12-24.md:129` and its :151-153, which supersede F-10's
  "the caps stay" clause for the byte limb alone). **Re-aimed 2026-12-24, not relaxed:** the F-11 insertions below
  line 539 held `:440`, `:449-457`, `:455` and `:527-533` when this was written, a later fold then put 65 lines above
  that test so `:524`, `:533-534`, `:540` and `:617-623` name the same code, and the bound table's enforcement sites
  have since moved twice more; every value and anchor in that table now names the revision it was measured at.
- Nothing was deleted from the repository. All 15 research notes and both crosswalk forms remain
  tracked; the pass changed which of them the *site* serves.
- The pass is not free of couplings. A directory span in normative prose is both a publication decision
  and a pinned digest: flattening twelve of them broke three hosted gates at the first push of this
  branch (two errors and one failure over 1,048 methods in run 51314115498) until the register's own
  generator re-ran. That is the same question F-11 raises about machine twins, arriving through a pin.
- No reviewer, approval, decision date or qualification is recorded here or implied by it.
- The figures above are true of the revisions named. The register, census and freeze re-pin that
  follow this commit change several of them, and are recorded as their own dated rows rather than
  by rewriting these.
- **The ceiling is now the binding constraint, not the cap.** The base revision spent 5,811,015 of the
  6,710,886 B ceiling. This branch's tip could not build a surface at all, and clearing it for the
  commit that follows needed 5,508,414 B of citation closure shed (5,527,670 B of that is the narrowing
  itself, measured with these two records held aside) -- after which the record still sits
  725,567 B above the base and leaves 174,304 B of the ceiling unspent. The next wave that publishes
  material of this size cannot be absorbed by de-spanning, because what remains to be de-spanned is
  evidence that a published claim rests on: the machine registers published counts are taken from, the
  conformance corpus the engineer view links, the checker and test sources cited by path, and the
  attribute and ownership records whose derivation this pass already gave up. That is an owner decision
  about the budget, and it is filed as governance/relocation/owner-decision-request-F-11-surface-budget.md
  rather than being settled here by removing citations or raising a number.


## Dated 2026-12-24 -- the bound table's two byte rows moved, and what it means for this file

Owner decision F-11, answered in `governance/owner-decisions-2026-12-24.md`, re-based the multiplier inside
HEAD
`oaif/status.py:118` (this section wrote `:108`, then `:117`; later folds moved it) from 8 to 10. In the table at the head of this
file that moves two rows, not one -- the refusal and the four-fifths line derived from it -- and it
changes it in the reader's direction rather than this file's: the publisher's byte refusal is now 10,485,760 B,
so the four-fifths early-warning line it feeds is now 8,388,608 B. **8,388,608 B, which every row above
records as the refusal, is now the warning.** The file bound stays 512 with a 409-file warning, the ratio
stays four fifths, the closure rule stays served-file-by-file at every depth, and the 50,000-node row is now
named as a third published bound rather than a limit an agent discovers by being refused -- that is F-11's
answer to its own Q4, and it is why this file's own node column stayed worth measuring.

Nothing in the Measured-states table is restated. Each of its rows was taken against the 6,710,886 B line in
force on the date beside it, and rewriting a historical measurement to a new bound would destroy the only
evidence that the line was reached. The surface this branch carries when the F-11 answer lands is stated with
its own self-reference handled in that record's section 2, together with the measurement the paragraph above
predicted: after every directory citation that a published claim does not need was narrowed, the surviving
directory-citation population is 51 files over 37,380 B, all of it pinned by a gate or a view link, which is
less than the debt the old warning line had run up. Prose had stopped being the lever, and this file said so a
day before it was acted on.


## Dated 2026-12-25 -- the directory route closed again, and the escape ratchet brought under its bound

The records4 fold left this file's subject red in one place and short of headroom in another, and both were
measured before anything was written. At 3523638, the revision this lane sits on, the built surface measured
**351 files over 8,058,270 B** -- inside the 409-file and 8,388,608 B early-warning lines owner decision F-11
re-based -- while the unmarked-test-span census this file's class-3 ledger counts measured **102 occurrences
against the bound of 99** in the same test class. So the byte limb was already repaired by the earlier
defusing fold, and what remained red was the ratchet. Both were then acted on, and the two acts are recorded
separately because they cost different things.

**The directory route, again.** Two path-shaped inline spans in grammar/capability-matrix.md and one in
governance/relocation/owner-decision-request-F-4-implementation.md named *directories* rather than files: the
dialect root and its contracts directory. A directory citation is served file by file at every depth, so those
spans were putting the whole contracts tree on the published surface as a side effect of a sentence explaining
that the tree is *not* what carries a capability. Flattening them to prose moved the built surface from 351
files / 8,058,270 B to **312 files / 7,318,222 B** -- 39 files and 740,048 B -- with **zero** rows under
document_citations.not_published, so no citation became a dead reference, and with the withheld census
unchanged at 8. This is class 3 of the ledger above arriving through the smallest possible edit, and the
narrative in the matrix's D3-28 row now says plainly that the tree is named, not served, which is what the
sentence was always asserting.

**The ratchet, by the two remedies F-10 and F-11 name.** 102 became **97**, and each of the five movements is
attributed:

* two spans converted to the identity marker -- governance/verification.md line 611 (the temp-hygiene ledger
  row's citation of the status module) and line 179 (the RC-086/RC-087 paragraph's citation of the extension
  generator module). Neither moved the pinned evidence census: both paths were already among the fourteen
  identity citations that record carries, both documents were already among the ten that cite them, and both
  modules stay published by another span, so served_by remains surface for both and the withheld count held at
  8. The identity census went 19 rows to 21, which is the record gaining attestations rather than the surface
  losing bytes;
* three spans flattened to prose -- the module enumeration in the suite-figure clause of
  governance/verification.md at lines 116 and 117, which lists the modules that gained test methods rather
  than citing one as evidence. Each of those three modules is still published, by its own citation elsewhere in
  the same record, so the flattening cost no bytes at all: the surface moved 6 B, which is the six backtick
  characters removed. That is why they are the ones de-spanned and not the other three the same wave added.

**What this lane refused to do, and what is therefore still owed.** Two of the wave's added citations are the
only published citation of their module -- tests/test_record_locators.py and tests/test_conformance_vectors.py,
each named once in governance/verification.md. Either remedy for those two changes evidence rather than
presentation: marking them takes 1 module each off the published surface and moves the withheld census from 8
to 10, which the conversion guard says out loud is a change of evidence policy, and de-spanning them takes the
same bytes off without even recording a digest. Beyond those two, 55 further occurrences sit in the ten pinned
records naming modules that are *not* in the pinned fourteen but are cited two or more times, and every one of
them could carry the marker today for zero bytes lost -- it would only need the pinned identity-citation list to
grow. Growing a census the owner pinned is not this lane's act, so the surface stands at 97, the bound holds at
99 unmodified, and the question filed here for the owner is whether the fourteen should become a derived
population, which would turn the ratchet from a hand-kept list into a measurement.

No cap, ratio, bound or assertion moved in this section. The caps stay 1 MiB per file and 512 files, the
early-warning multiplier stays 4/5 as owner decision F-11 set it, the closure rule stays file-by-file at every
depth, and the only numbers that changed are the ones the builder derives from the tree.
