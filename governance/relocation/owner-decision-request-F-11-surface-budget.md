# Owner decision request — the surface budget after the 2026-12-23 narrowing pass

**Filed:** 2026-12-23, actor `DELEGATED_AGENT`, against the candidate carried on `4.0.0` /
`pre-main` / `main` at `b3ee4be` plus this wave. **Status:** `DECIDED 2026-12-24` — the owner chose the
citation-rule option, recorded in section 6; it was `AWAITING_OWNER_DECISION` as filed.
**Review status:** `NOT_RECORDED` — this file names no reviewer, no approver and no review date, and
an agent-authored request is not a decision (`governance/decision-model.md` §4).
**Answered 2026-12-24.** The four questions of section 4 are answered, with the measurements that forced
them, in `governance/owner-decisions-2026-12-24.md`. The status above is the state as filed and is kept rather
than rewritten. Two rows of section 1's table are superseded by that answer and are named here so a reader of
this file alone is not misled: the publisher's byte refusal is now 10,485,760 (`oaif/status.py:108`,
`MAX_SITE_BYTES = 10 * MAX_BYTES`), so the four-fifths early-warning line it feeds is now 8,388,608 B instead
of 6,710,886 B. The file bound of 512, the four-fifths ratio, the closure rule and the assertion at
`tests/test_status.py:449-457` are unchanged, and section 3's three refusals stand as refusals: no figure in
this file was improved by deleting evidence.

## 1. What is in force, unchanged

| Instrument | Value | Site |
| --- | --- | --- |
| Publisher refusal on the surface, files | 512 | `oaif/status.py:109`, enforced at `:326` and `:517` (were `:252` and `:422` before section 6's rule landed) |
| Publisher refusal on the surface, bytes | 8,388,608 | `oaif/status.py:108`, enforced at `:328` and `:519` (were `:254` and `:424`) |
| Early-warning ceiling, both measures | four fifths (409 files / 6,710,886 B) | `tests/test_status.py:440`, added by owner decision F-10 of 2026-12-22 |
| Node ceiling on the record itself | 50,000 | `oaif/contract.py:40`, reached through `canonical` → `check_tree` |

F-10 states that "caps stay, neither weakened" and answers the pressure question by adding the
ceiling *instead* of raising a cap, with the remedy named in the assertion text: de-span a token, or
narrow a directory citation to a file one. This request exists because that remedy has now been
applied to exhaustion and the ceiling is close to being the operative bound rather than the margin.

## 2. The measured pressure

Every figure below is re-derivable with the two commands in
governance/relocation/published-surface-budget-2026-12-23.md, which also carries the per-class
ledger of the pass.

| State | Files | Bytes | Ceiling headroom |
| --- | --- | --- | --- |
| `b3ee4be`, the candidate the release gates describe | 344 | 5,811,015 | 899,871 B |
| this branch's tip before the pass | no record builds | 11,618,475 B of citation closure over 614 files and 7,478 rows; the record walk hits 70,655 nodes | refused twice |
| this branch's tip after the pass, this request and the budget record held aside | 369 | 6,516,779 | 194,107 B |
| this branch's tip as committed, including both records | 371 | 6,536,582 | **174,304 B** |
| the same tree after the two verification-ledger rows this settlement required, measured before the rows added to these two records in the same commit | 371 | 6,540,332 | **170,554 B** |
| the same tree after the two `governance/verification.md` ledger rows this settlement required, these two records held aside | 371 | 6,540,332 | **170,554 B** |
| the reconstruction fold, dated 2026-12-23, measured at its content commit | 437 | 8,138,229 | **none — over by 1,427,343 B and 28 files**; caps still hold with 75 files and 250,379 B to spare |
| the crosswalk probe re-point, dated 2026-12-23, measured on `3150fd0` plus the probe re-point, before this row's own bytes and before the census and manifest re-pins | 437 | 8,152,749 | **none — over by 1,441,863 B and 28 files**; caps still hold with 75 files and 235,859 B to spare |
| the CI-repair fold, dated 2026-12-23, measured at `58c3cfc` before the census and manifest re-pins that must follow it | 437 | 8,140,017 | **none — over by 1,429,131 B and 28 files**; caps still hold with 75 files and 248,591 B to spare. The file count is unchanged and the byte count moved +1,788 B from the row above: +1,034 B across the 15 paths that fold changed, and +758 B in the seven generated views because the register those views render grew 331 B. Nothing was de-spanned to improve the figure

The pass shed 5,508,414 B of citation closure in nine classes, of which the last three were the ones
that stopped costing nothing: the research derivation class (21 files, 427,814 B), the crosswalk's
machine twin (202,347 B) and one prose-shaped span. Everything still cited is something a published
sentence verifies itself against -- the machine registers published counts are taken from, the 35
conformance vectors `views/engineers.html` links, the checker and test modules cited by path, the
binding catalog, and the normative corpus.


**Dated 2026-12-23, on the row above.** The prediction in section 1 came true one wave later, and this
row is the measurement of it, not a new request. Two consequences are worth separating. The publisher
still succeeds, so nothing about the site is broken: the record builds at 430 closure files over 1,458
published citation rows with zero unpublished rows and 441,061 B of generated pages, and the node walk
is nowhere near 50,000. What fails is the early-warning assertion itself, both halves of it, at
tests/test_status.py:440 and :455 -- which is that assertion doing the job F-10 gave it, reporting that
prose can no longer be compacted to pay for what is being published.

Where the bytes actually are, measured the same way: **122 of the 430 closure files (1,680,786 B) are
published because one single document cites them.** Two documents carry almost all of it -- this wave's
acceptance matrix holds 50 files / 919,405 B (every entry a test module cited by path because a row
quotes its assertion) and the 2026-12-23 owner-decision record holds 14 files / 329,756 B. The remaining
33 sole-cited files are split across 20 documents and none of them is large. So the choice is narrower
than "de-span everything": it is whether a governance record's evidence pointers should publish the
source they point at, which is question Q1 of section 4 arriving with a price attached, and whether the
answer is a markup rule for test sources or a raised ceiling.

One honest negative belongs here too. The fold that produced this row added a directory citation of its
own, in a paragraph about the surface, and cost 332,834 B and 6 files before it was caught by measuring
rather than by running: flattening it recovered both. That is the failure mode class 3 of the pass
ledger reproducing itself in a document whose subject is that class, and it is the strongest argument in
this file for asserting the bound against the built record instead of trusting an author to avoid it.

No cap, ceiling or assertion was changed to produce any figure above, nothing was de-spanned to buy a
better number, and no decision recorded here is made: the status stays AWAITING_OWNER_DECISION and this
file still names no reviewer, approver or decision date.

**Dated correction, 2026-12-25.** The sentence immediately above was true when this request was filed on
2026-12-23 and it is kept verbatim rather than rewritten, because it is the as-filed state of a request
that has since been answered. It is no longer true in the present tense: the owner answered on
2026-12-24, chose the citation-rule option, and that decision is recorded in section 6 and carried in this
file's own header, which now reads `DECIDED 2026-12-24`. So this file carried a present-tense
`AWAITING_OWNER_DECISION` below a `DECIDED` header from the moment that header was re-pinned until this
correction landed, which is the self-contradiction class the OAIF citation-currency tracker exists to catch,
and it was this file's own defect rather than a reader's misreading. What the correction does *not* touch:
the no-reviewer clause still holds, measured at the revision this fold carries — rights_clearance stays
`NOT_RECORDED` in governance/release-gates.json, the
gate table there still carries exactly one decision record (`normative_admission`, actor `PROJECT_OWNER`),
`release_authorization` stays `NOT_GRANTED`, and no reviewer, approver or review date is named by any
sentence added here. Enforcing the answered rule in the publisher is a separate open limb, recorded as such
in section 6 and not claimed by this correction.

## 3. Why this is a decision and not an edit

Three moves are available to an agent and each is refused here for a stated reason:

1. **Raise `MAX_SITE_BYTES` or `MAX_SITE_FILES`.** Owner-set, and F-10 is on record keeping them. An
   agent changing a publication bound it was told to keep would be the weakest form of manufacturing
   a pass.
2. **Relax `test_published_surface_stays_inside_its_early_warning_margin`.** It is the gate F-10
   commissioned. Making it tolerant is the same act as deleting it, and `governance/verification.md`
   would keep citing a green suite that no longer checks what it says it checks.
3. **Keep de-spanning.** The remaining candidates carry published claims, and the site's own module
   docstring is the standard being violated on purpose: "the governance records the published claim
   rests on are served beside it", "so the candidate specification is not served with dead
   references". A surface that passes its budget by deleting its evidence is a worse instrument than
   one that reports a budget problem.

## 4. The four questions

Options are named, not recommended. Each row states what choosing it moves.

### Q1 -- Is the ceiling a budget or a direction of travel?

At 174,304 B the ceiling absorbs roughly one more register or one more crosswalk-scale record.
Visible options: treat it as firm until the next release and require each wave that reaches it to
file a request like this one; treat it as a soft signal and let a wave pass with the overage
recorded; or retire the ceiling now that it has done its job of forcing the pass. What it moves:
whether `tests/test_status.py:440` stays a failure, a warning or nothing.

### Q2 -- Does the published surface serve derivation, or only assertions?

This pass answered "only assertions" for research/ on the strength of
`governance/normative-status.json` classifying every path under it as `rationale` -- "states no
obligation". Twelve published governance sentences still name those paths as the derivation they came
from, now without publishing them. Visible options: keep this pass's answer; restore the class and
answer Q1 first; or split the site so derivation is published as a separate, separately budgeted
artifact. What it moves: whether an attribute or ownership claim can be checked by a reader who only
has the site.

### Q3 -- What publishes a machine twin?

governance/relocation/dialect4-contract-crosswalk.json (202,347 B) was dropped because its prose
rendering is served and the module design says "a fact is published once". `governance/completion-
register.json` (793,859 B), `governance/normative-status.json` and `bindings/catalog.json` are
machine records whose role views also render them and which **are** served. Visible options: a twin
is served when a claim quotes one of its fields (so the registers above stay and the crosswalk stays
out), or twins are always served (Q2's cost recurs), or twins are never served and only their
renderings are (which strands every `python -c` verification command the site publishes). What it
moves: about a megabyte, and whether on-site commands are runnable on-site.

### Q4 -- Which bound governs, the byte cap or the node ceiling?

The pre-pass build refused on both, and the record's node walk (70,655 against 50,000) would have
refused even at a larger byte cap: `check_tree` counts a mapping key as a node, so citation rows cost
about nine nodes each. A wave can therefore be stopped by the record's shape before it is stopped by
its size, and only one of those two is currently documented as a publication limit. Visible options:
document the node ceiling as a third bound in F-10's vocabulary; bound citation rows explicitly; or
leave it as an implementation detail agents discover by being refused. What it moves: whether the
next oversized wave learns the cause from a message or from a traceback.

## 5. What was done under the standing delegation, and what was not

Done, without waiting: the narrowing pass itself, its measured record, and this request. Not done,
because those are not the agent's to give: any change to a cap, ceiling or assertion; any deletion of
a research note, register or contract; any tag, release or other external representation; and any
statement that a decision recorded here has been made.

## 6. The owner's answer, dated 2026-12-24

The owner answered this request on 2026-12-24 through the product's decision prompt, and the answer was
**fix the citation rule**. Neither of the two moves section 3 refuses was taken: `MAX_SITE_FILES` stays
512 and `MAX_SITE_BYTES` stays 8,388,608 at `oaif/status.py:108-109`, and
`test_published_surface_stays_inside_its_early_warning_margin` at `tests/test_status.py:440` and `:455`
is unmodified, unweakened and still FAILED on this tree. Section 5's last clause describes this file as
filed on 2026-12-23 and stays true: no agent decided anything here. What follows is the transcription of
an owner decision, which is the one act that was available.

**Correction to the sentences above, dated 2026-12-24 at the merge.** They were true of the branch they were
written on and are false of the tree this rule now merges into. `oaif/status.py:108` reads
`MAX_SITE_BYTES = 10 * MAX_BYTES`, so the early-warning line the assertion derives is 8,388,608 B rather than
the 6,710,886 B quoted above, and the surface at that revision was 296 files / 6,878,841 B -- **167,955 B over
the line this request asked to be kept**, not the 153,533 B of section 2's last row, which was measured before
the census re-key and the manifest re-pin that trail it. The owner was shown both figures at the fork and chose
to keep the re-based bound and take the citation rule for what it verifies rather than for the bytes it sheds.
The two paragraphs above stay as what was transcribed on 2026-12-24; this is the dated state of the tree.

What that choice changed in the rule's own measurements, all re-run over the merged tree: the surface is
**288 files / 6,671,820 B**, inside the raised line by 1,716,788 B and -- because three further governance
citations of test modules were converted -- inside the original 6,710,886 B line by 39,066 B. Fourteen modules
carry identity rows and **eight** are withheld, where section 6 above recorded twelve. The
differential moved off tests/test_layer_contract.py, which the merged tree no longer marks, onto
tests/evidence_class_samples.py; `python -m unittest tests.test_status` reports `Ran 37 tests`, `OK`. The
four-module shortfall is the coupling this file already states: a mark only withholds bytes where no other span
still cites the module, and the narrowing pass that landed on `main` rewrote the prose that carried six of the
original marks. Marks follow prose; they do not survive it. The three figures above are stated at the tree this
merge commits, self-reference included, and before the census re-key and manifest re-pin that trail it -- the
same disclosure section 2's rows carry.

**Second correction, dated 2026-12-24 at the capability fold.** The binding in that last sentence is what makes
the paragraph need a sibling rather than an edit. main has since taken the capability fold, whose grammar
adjudication carries citations of its own, and a fold moves this surface by more than the bytes it edits.
Measured over the tree this fold's content commit writes, again before the census re-key, the register and the
manifest re-pin that trail it: **339 files / 7,577,131 B** -- inside the raised 8,388,608 B early-warning line by
811,477 B, and OVER the original 6,710,886 B line by 866,245 B. The identity population keeps its shape: 14
modules carry 17 rows, because rows key per citing document rather than per module, and 8 of the 14 are withheld.
So the 6,710,886 B line section 2 measured against no longer describes this repository at any recent tip, which
is the cost the owner priced when re-basing the bound: the bound moved rather than the prose being narrowed to
fit an obsolete figure. Nothing above is rewritten, and each figure names the tree it measured.

**The rule as implemented.** A governance record may name a test source by identity instead of publishing
it: a code span holding the reserved word, a space and a root-relative path pins that module's SHA-256 in
the built record's `document_citations.identity` rows and serves no bytes for it. `IDENTITY_RX` in
`oaif/status.py` admits exactly one spelling -- @identity, one run of spaces or tabs, one path, nothing else,
inside one code span -- and `identity_refusal` refuses every other use with a named reason before the marker
buys anything: NOT_A_GOVERNANCE_RECORD (only a document under the governance directory may use it),
NOT_A_TEST_SOURCE (only a path under the test directory, resolved after normpath, so a path that walks out
of tests/ is refused as the module it lands on), OUTSIDE_REPOSITORY, TARGET_IS_A_DIRECTORY,
TARGET_NOT_IN_REPOSITORY and TARGET_NOT_A_PLAIN_FILE. A refusal fails the build with the reason and the
citing document in the message, which is what keeps this narrow: a marked directory is an error, a marked
path that is not in the repository is an error, and a marked span cannot stand in for a directory span. The
marker only ever publishes *less*; it cannot widen what a citation serves, so the estate rule "a cited path
is a published path" and the zero-gap assertion in `@identity tests/test_status.py` keep their full force, and
`IDENTITY_MEANING` is published beside the rows so a reader knows what they attest (nothing about approval)
and how to reproduce a digest (`git show <commit>:<path> | sha256sum`). The derivation still reads no tree:
`layer_reads("status")` stays empty, and the digest of a marked module comes from the blob set the build
already holds.

One consequence of writing this section is worth its own sentence, because it is the rule proving itself on
the document that describes it. The first draft quoted two illegal spellings in code spans, as code spans
are the only way to show a citation, and the build refused: `status: governance/relocation/owner-decision-
request-F-11-surface-budget.md: identity citation of 'tests' is refused (NOT_A_TEST_SOURCE)`. The spans are
now plain text. A governance record cannot demonstrate a refused marker by writing it, which is the same
class as the budget record's class-7 prose-shaped span and the correct behaviour for a rule that is meant to
bind prose: the reserved word is honoured wherever it appears in a span, including in the sentence that
explains it.

**What it measured, at `e2cf075` plus this change.** Reproduced with the two commands in
governance/relocation/published-surface-budget-2026-12-23.md; the baseline column is the same derivation
with the three edited paths served at their HEAD bytes.

| Measure | `e2cf075` | this change | delta |
| --- | --- | --- | --- |
| Built record | 437 files / 8,169,860 B | 437 files / 8,191,219 B | 0 files / **+21,359 B** |
| Citation closure | 430 files / 7,728,040 B over 1,485 rows | 430 files / 7,749,399 B over 1,478 rows | 0 files / +21,359 B / -7 rows |
| Identity rows | 0 | 8 | +8 |
| Unpublished citation rows | 0 | 0 | 0 |
| Early-warning ceiling | over by 28 files / 1,458,974 B | over by 28 files / 1,480,333 B | worse by 21,359 B |
| Publisher caps | 75 files / 218,748 B inside | 75 files / 197,389 B inside | 21,359 B spent |

The +21,359 B is fully attributed and is all self-reference: `oaif/status.py` grew 5,923 B,
`@identity tests/test_status.py` grew 13,091 B and the acceptance matrix grew 2,345 B, and all three were already on
the surface. No path joined and none left. **The rule recovered nothing, and that is the finding.** Eight
test modules the acceptance matrix cites by path were converted to identity references and not one byte
came off the surface, because the same document names the test directory with a trailing-slash code span
-- line 318, in a paragraph whose claim *is* about the whole directory -- and a directory span serves every
member whatever the file-level citations say. The marked modules are 275,206 B of the 92 files /
2,082,499 B that that one span publishes.

**The de-span that was offered, refused, and then taken -- and what the refusal got wrong.** Measured with
that span flattened to prose and nothing else changed: **387 files / 7,261,060 B** -- inside the 409-file
ceiling by 22 files, still **over the byte ceiling by 550,174 B**. Measured with the identity conversions
*and* the span narrowed: **364 files / 6,666,694 B**, inside both limbs, with 45 files and 44,192 B to spare.
The intermediate reading concluded the narrowing bought neither limb, and it erred by measuring the two acts
apart: while a directory span stands it serves every member whatever the file-level citations say, so an
identity mark over those same modules sheds nothing on its own, and a de-span alone leaves the modules that
prose cites individually still publishing. Neither move closes the budget; the pair does. That is the shape
of the answer, and the earlier prediction is kept above as what was measured before the combination was run.

**Correction to section 2's attribution, measured at this revision.** The figures in the 2026-12-23
paragraph were taken over a closure state that no longer holds. Re-measured: **108 files / 1,359,705 B**
are published because exactly one document cites them, not 122 / 1,680,786; 73 of them (959,663 B) arrive
only through a *directory* span, so no file-level marker or de-span of a single token reaches them; and
`governance/owner-decisions-2026-12-23.md` holds **zero** citations of the test directory at all -- its
14-file cost is a citation of the tools tree that it shares with `governance/verification.md`, which is why
nothing in that record was converted. The superseded figures stay above as what was recorded on 2026-12-23
rather than being erased. At the final state of this wave the same census reads **41 files / 434,897 B**
sole-cited and **32 test modules / 874,726 B** still served, which is the residue this paragraph priced.

**What the rule bought, and what it cost.** The bytes are the budget answer: 73 files and 1,536,321 B off the
surface against an overage of 28 files and 1,492,129 B. The three non-budget effects stand as filed -- a cited
test module's identity is now verifiable at the built revision rather than asserted by prose, the matrix's
reliance is machine-readable on the site that makes the claim, and a future wave that narrows a directory
citation to file citations gets bytes back for the price of the spans it adds. One honest cost belongs here:
the method-count sentence in the acceptance matrix claims 1,069 methods over the whole test tree, and the site
no longer serves that tree, so a reader recounts it by running the published command against the commit this
record names instead of reading served modules. Nothing in the corpus is quoted less; fewer blobs are served.

**What is still open, and what was not done.** The ceiling now holds, so Q1 is answered in the direction the
owner chose -- the bound stayed and the citation rule changed -- but 44,192 B is roughly one governance record
of median size, so the pressure this file describes is unchanged in kind and the next wave meets it the same
way or files again. Q2, Q3 and Q4 stay unanswered: no twin policy was set, the node ceiling is still
undocumented as a bound, and the seven derivation paths this pass withheld were not restored. Not done here:
no push, no tag, no release, no hosted run and no CI result claimed -- `python -m unittest tests.test_status`
was run locally and reports `Ran 37 tests in 26.062s`, `OK`, and `@identity tests/test_status.py` is the only module
that measures this rule. Nothing outside this worktree was touched.

**Third dated correction, 2026-12-25: the enforcement limb closed.** Section 2's correction above left
one thing open -- that enforcing the answered rule in the publisher was a separate decision -- and
`governance/owner-decisions-2026-12-24.md` section 7 records why that mattered: the publication job of
run 51436563594 succeeded while the verdict failed, because the four-fifths margin was an assertion and
nothing asked the writer. The owner directed on 2026-12-25 that all recommended decisions be taken on
their behalf under the standing delegation, and this is that decision taken. `oaif/status.py` now derives
`EARLY_WARNING_FILES` and `EARLY_WARNING_BYTES` from the same caps, and `--site` refuses to write a
surface past either one while `build()` still computes the record, so an overshot surface stays
describable at the moment it becomes unpublishable. `@identity tests/test_status.py` pins both halves: the refusal
names the margin, the cap and the rule it enforces, and writes nothing; an unpatched call publishes; and
the two tests now read one derivation rather than restating four-fifths twice. What did not move: no cap,
margin or `EXPECTED_GATES`/`PRESERVED` value was edited -- 512 files and 10,485,760 bytes are still the
caps and 409 and 8,388,608 the margin -- no gate changed state, no reviewer, approver or review date is
recorded, and the file-level rule from F-11 above still asks a citation to withhold source bytes rather
than asking the site to grow.
