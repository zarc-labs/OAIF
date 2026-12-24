# Owner decision request — the surface budget after the 2026-12-23 narrowing pass

**Filed:** 2026-12-23, actor `DELEGATED_AGENT`, against the candidate carried on `4.0.0` /
`pre-main` / `main` at `b3ee4be` plus this wave. **Status:** `AWAITING_OWNER_DECISION`.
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
| Publisher refusal on the surface, files | 512 | `oaif/status.py:109`, enforced at `:252` and `:422` |
| Publisher refusal on the surface, bytes | 8,388,608 | `oaif/status.py:108`, enforced at `:254` and `:424` |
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
