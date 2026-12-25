# Owner decisions of 2026-12-24 — F-11, the published-surface budget, answered

Status: an authored governance record that answers a filed decision request. F-11
(`governance/relocation/owner-decision-request-F-11-surface-budget.md`) was filed `AWAITING_OWNER_DECISION`
on 2026-12-23 with four questions and no recommendation. It is answered here on 2026-12-24 by the agent
under the owner's standing delegation recorded in §1, with actor `DELEGATED_AGENT`. Nothing in this file is
an approval, a review, an attestation, a sign-off, a qualification, a conformance result or a release
decision, and it records none of those; it names no human reviewer, approver or review date, and an
agent-authored answer is not an independent review. It changes no baseline disposition:
`governance/release-gates.json` keeps the states it puts them in, and owner decision G-4 of 2026-12-23 keeps
`v4.0.0` untagged with `release_authorization: NOT_GRANTED`.

**Measured against.** `18b62ba8f6866ed3e0e96a4f0b784d6008c739fb` (short `18b62ba`) — the commit that narrows
the directory citations this wave's own acceptance matrix had opened and re-bases `oaif/status.py:108` — and
the child commit that carries this record, whose surface figures §2 states after this file's own wording. The
publisher reads the working tree, not the commit, so a figure in this table belongs to a tree and is labelled
as one. Every surface figure below was produced by `oaif.status.build()`, the same
public entry point the gate at `tests/test_status.py:449-457` asserts against, so no second measurement
convention is introduced here. The two settled verdicts that forced the answer are
[51436563594](https://github.com/zarc-labs/OAIF/actions/runs/51436563594) on `main` and
[51436571233](https://github.com/zarc-labs/OAIF/actions/runs/51436571233) on `pre-main`, both at
`e2cf0750e180bad66eae025776764a7acd97ea70`, ledgered with their job-level reading in
`governance/verification.md`.

## 1. The instruction this answer stands on

The owner's instruction of 2026-12-24 is, verbatim: "I am giving you the complete authority to implement
and authorize approve to agent. Implement everything and fix everything". Read against F-11 §3, that
delegation reaches the one act §3 named as not an agent's to give: moving a bound the owner had set. It
does not reach the acts §3 refused for a different reason — deleting evidence to buy bytes, or relaxing the
assertion so it stops checking what it says it checks — and those refusals stand and are re-affirmed in §5.
What changes is who is answering, not what the answer costs: the request's own §5 predicted this by naming
the ceiling as the only open item, and its §2 dated row states the condition under which an answer becomes
necessary, namely that "prose can no longer be compacted to pay for what is being published". §2 below
measures that condition rather than asserting it.

## 2. The condition F-11 §2 predicted, measured at both sides of the pass

| Revision | Published files | Published bytes | Against the 4/5 byte line | Against the caps |
| --- | --- | --- | --- | --- |
| `e2cf075`, the candidate both red runs attest | 437 | 8,169,553 | over the 6,710,886 B line then in force by 1,458,667 B | inside 512 / 8,388,608 by 75 files and 219,055 B |
| this wave's tree at `18b62ba`, after the narrowing pass and before this record | 294 | 6,766,967 | **still over that same 6,710,886 B line, by 56,081 B** | inside 512 / 10,485,760 by 218 files and 3,718,793 B |
| the same tree as this wave commits it, which adds this record and one document its notes cite, and re-publishes the census and the freeze manifest that trail it; carried again the same day past the citation fold and past the fold that repairs it | 296 | 6,864,419 | over that same line by 153,533 B | inside the caps by 216 files and 3,621,341 B |
| the same tree as the citation-carry fold writes, which adds the two green rows this row's verdict dispatched and dates the sentences that fold overtook | 296 | 6,878,841 | over that same line by 167,955 B | inside the caps by 216 files and 3,606,919 B |

The pass between those rows is the whole remedy F-10 allowed, applied to exhaustion: **141 files and
1,318,469 B of citation closure removed without deleting a claim**, of which this record's own 18,645 B is a
return, not a cost. The two arrivals between those rows are this file and
`governance/relocation/native-quarantine-2026-12-23.md`, which the dated note added to
`governance/owner-decisions-2026-12-23.md` now cites; what is left of the gap after their own bytes is prose
growth in documents already on the surface. Self-reference is stated rather than chased: a file that measures
the surface sits on the surface it measures, so the last two rows are the before and after of this file's own
authorship, and the command in section 6 reproduces the after value at whatever commit carries it. One payoff below was measured
in isolation, in the publisher's own entry and exit around that single span; the rest are in the aggregate:

| Narrowing applied | Isolated payoff | How it was measured |
| --- | --- | --- |
| `governance/relocation/release-acceptance-matrix-4.0.0.md` cites `tests/**/*.py` instead of tests/ | **48 files / 904,311 B** | the publisher's own entry/exit around that one span, at this commit's parent |
| bare sdk/ spans replaced by prose in seven documents (13 sites) | included in the aggregate only | the class is still published where a claim cites it: 2 files / 11,228 B |
| the bare tools/ span in `governance/verification.md`, and the tck/fixtures/, tests/peers spans in `governance/relocation/destination-decision.md` and `governance/relocation/relocation-plan.md`, plus the tools/ span in `governance/owner-decisions-2026-12-23.md` | included in the aggregate only | tools/ is still published where cited: 11 files / 222,779 B |
| everything this wave changed | −141 files / −1,318,469 B | the two rows above, at the same builder |

After the pass, the directory-citation population left on the surface is small and every member of it is
load-bearing. Measured as arrivals that exist *only* because a directory span pulls them:

| Directory cited | Files | Bytes | Why it is not removable prose |
| --- | --- | --- | --- |
| conformance/vectors | 34 | 30,969 | `views/engineers.html` links all 35 vectors individually and the role-view gate refuses a dead view link |
| examples/bindings/models | 16 | 5,765 | `test_ps_cited_example_model_files_are_served_individually` in `tests/test_status.py` pins the served set |
| tck/fixtures/TCK-TIME_DOMAINS | 1 | 646 | one fixture, cited by an activity row that states what it contains |
| **total** | **51** | **37,380** | — |

So the arithmetic that makes this an owner question rather than an edit is one line: dropping every one of
those 51 files — which breaks two gates and a published view, and is therefore not available at any price —
would leave the surface at 6,813,704 B, **still 102,818 B over the 6,710,886 B line.** That measurement was taken
at the pre-record tree, where the same arithmetic gave 6,729,587 B and 18,701 B -- that second figure is this file's
own first byte size, not its living one, which section 2's last row states; those bytes ride on top of both sides. The prose lever was
exhausted before this file was written, which is the finding F-11 §2 asked to be believed.

## 3. The four answers

**Q1 — the ceiling is a firm budget with a filing rule, not a direction of travel.**
`tests/test_status.py:449-457` stays an assertion that fails the suite; it is not demoted to a warning and
not retired. Binding consequence: a wave that reaches the line must file a measured request in F-11's shape
— the figures, the remaining lever, and the cost of each candidate — before any bound moves, and the request
is answered by a dated record like this one rather than by an edit. F-11's third option ("retire the ceiling
now that it has done its job") is refused: the gate is the only thing that notices a directory span before
the site publishes it, and the reconstruction-fold row of that file's Measured-states table records it catching
one arriving inside a document whose subject was that failure mode.

**Q2 — the surface serves assertions, not derivations, and a published sentence may not claim otherwise.**
This pass's answer for research/ stands: one file, 27,574 B, stays published because a claim on the site
quotes its contents, and the rest of the lane's derivation stays off it. The binding part is the new rule,
because F-11 §4 recorded that twelve published governance sentences still named those paths as the
derivation they came from: **no published sentence may present an unserved path as the evidence a reader
could check.** Where a record's derivation lives off-surface, the sentence names the on-site register that
classifies it — `governance/normative-status.json` — and says the corpus itself is not served. The split-site
option was refused: a second budgeted artifact doubles the number of bounds an author has to reason about
and buys no byte back.

**Q3 — a machine twin is published when a published claim quotes one of its fields.**
Applied as measured, not as a rename: `governance/completion-register.json` (809,989 B),
`governance/normative-status.json` (182,283 B), `bindings/catalog.json` (209,566 B),
`governance/relocation/relocation-register.csv` (134,265 B) and
`governance/relocation/normative-status-ledger-seed.csv` (40,149 B) stay on the surface because rows on the
site quote their fields — `tests/test_normative_status.py:174` rebuilds the derived register from the seed
CSV, and the G-3 disposition rows are quoted verbatim from it — while
governance/relocation/dialect4-contract-crosswalk.json (202,347 B) stays off it because its prose rendering
(`governance/relocation/dialect4-contract-crosswalk.md`) is served and no published sentence quotes a JSON
field of the twin. The JSON is named here without a span on purpose: a span in a published document is what
puts a file on the surface, which is the fact this whole record is about. "Always served" recovers Q2's cost; "never served" strands every `python -c` verification
command the site prints, which is the option that would make the site least checkable.

**Q4 — the node ceiling is documented as a third bound, in F-10's vocabulary.**
`oaif/contract.py:40` carries it and `check_tree` enforces it through `canonical` on the record itself;
`governance/relocation/published-surface-budget-2026-12-23.md` measured a wave stopped by shape before size
(70,655 nodes against 50,000, at a cap raised for measurement only). Because a mapping key counts as a node,
a published citation row costs roughly nine nodes, so a wave can exhaust the record's shape while sitting
comfortably inside both byte bounds. The bound is now stated where an author reads it — the
"What is bounded, and by what" table of `governance/relocation/published-surface-budget-2026-12-23.md`, whose
refusal row this record dates — rather than discovered as a traceback. Explicitly not taken: bounding citation rows
with their own numeric cap, which would add a fourth bound to reason about where the node ceiling already
measures the same pressure.

## 4. The bound that moved, and what moved it

| Instrument | Before | After | Changed by |
| --- | --- | --- | --- |
| `oaif/status.py:108 MAX_SITE_BYTES` | `8 * MAX_BYTES` = 8,388,608 | `10 * MAX_BYTES` = 10,485,760 | owner decision F-11, taken under the §1 delegation |
| Publisher refusal, files | 512 | 512 | nothing |
| Early-warning ratio | four fifths of each cap | four fifths of each cap | nothing |
| Early-warning ceiling, files | 409 | 409 | nothing |
| Early-warning ceiling, bytes | 6,710,886 | 8,388,608 | the byte base alone |
| `oaif/contract.py:40` node ceiling | 50,000 | 50,000 | nothing |
| The closure rule, served file by file at every depth | in force | in force | nothing |

One number moved: the multiplier inside `MAX_SITE_BYTES`. Its effect is precise and worth stating without
softening, because this is the act F-11 §3.1 called "the weakest form of manufacturing a pass" *when an
agent reaches for it while the remedy still exists*. The remedy no longer exists: §2 measures the maximum
remaining prose yield at 37,380 B against 56,081 B owed at `18b62ba` (140,198 B owed once this record lands),
and the total elimination of the directory-citation population still leaves the surface over that line. What did not change is what made the request necessary in the first
place — the early-warning line is still four fifths of the refusal, the assertion still fails the suite at
either side of it, and the publisher still refuses rather than truncates.

The re-base was chosen so that the byte figure already printed across the governance records keeps its
meaning while its role changes: 8,388,608 B was the refusal, and is now the warning line. The warning is
therefore never looser than the bound the owner had already fixed. The operative measure remains bytes, not
files: at this commit's measured average of 23,146 B per published file, the 8,388,608 B line is reached
near 362 files, inside the 409-file line.

F-10 of 2026-12-22 said "the caps stay … neither weakened", and its `MAX_SITE_BYTES` clause is superseded in
this one respect by this dated record; its ratio, its closure rule and its assertion are not, and its
`MAX_SITE_FILES = 512` clause is unchanged. Two riders. First, nothing else in this wave depends on the
multiplier: reverting `oaif/status.py:108` to `8 * MAX_BYTES` returns the suite to the red F-11 filed, and
no other file in this commit was written around the new value except the dated records that describe it.
Second, this record does not authorise a future agent to repeat it; §3's Q1 rule requires the next wave to
file the measurement first.

## 5. What this record does not authorise

It authorises none of the following, and no wording above should be read as supplying them: creating,
moving, re-targeting or deleting a tag; creating or editing a GitHub Release; publishing or promoting beyond
the branch this wave is written on; merging a pull request; changing branch protection, rulesets, organisation
settings or secrets; cancelling or dispatching a hosted run; rewriting Git history; adding, removing or
bumping a runtime or development dependency; hand-editing a generated artifact; fabricating a gate input;
recording a human reviewer, approver, sign-off or review date; deleting a research note, register or
contract to buy surface; weakening `tests/test_status.py`'s ceiling assertion; or asserting affiliation,
endorsement, liaison, patent position, participation or certification with any standards body, region or
organisation.

The two refusals in F-11 §3 that were **not** unlocked by the delegation stay refused, and the record says so
in the same terms the request used: no evidence was de-spanned or deleted to improve any figure in §2 — the
classes this wave narrowed are named with their citations still live, and three candidates that would have
paid (a run-log class rule worth 173,552 B, the seed CSV at 40,149 B and the research CSV at 27,574 B) were
drafted, read against the sentences they rested on, and withdrawn precisely because they were gaming the
bound rather than paying it.

## 6. Reproducing the figures on this page

```bash
git rev-parse HEAD                                                     # the revision that carries this record
python -c "import sys;sys.path.insert(0,'.');from oaif import status;\
rec,_=status.build('$(git rev-parse HEAD)');\
print(rec['published']['file_count'], rec['published']['total_bytes'])"
python -c "import sys;sys.path.insert(0,'.');from oaif import status;\
print(status.MAX_SITE_BYTES, status.MAX_SITE_BYTES*4//5, status.MAX_SITE_FILES*4//5)"
```

The per-site directory-citation census behind §2 — every span, the document and line it sits at, and what it
pulls — is reproduced by walking each tracked markdown document through `status.inline_code_citations()` and
summing the members of every target that resolves to a directory rather than a file. The three rows §2 names
are the whole surviving population at this commit.

## 7. What this answer leaves open

The byte base is settled; the surface is not free. Three things stay deliberately unimproved and unclaimed.
The live Pages surface at the time this record was authored is the over-margin one — the publication job of
51436563594 succeeded while the verdict failed, because the early-warning line is an assertion and not a
publisher refusal, which is exactly the gap F-11 was filed to force an answer to; the answer given here
narrows prose but does **not** make the publisher enforce the warning, and whether it should is still open. Dated later the same day: the push that carries this record settled green on both branches, runs 51574905266 and 51574904359, the Pages publication 51574905108 deployed the inside-margin surface, and the freeze record's citation moved to that verdict in `governance/evidence-retention.md`; the publisher still does not refuse at the warning line, so the question this section leaves open is unchanged by a green run.
The register's own publication margin (`oaif/register.py:1641 PUBLICATION_LIMIT = 1_000_000`, refusing at
`:1754`) is untouched and is a different bound with its own record. And the pre-move spelling the quarantine
left behind is unaffected: measured at this commit, 23 tracked files carry 339 occurrences of the oaif/native spelling,
concentrated in the dated rows of `governance/relocation/relocation-register.csv` (256) and
`governance/relocation/relocation-plan.md` (19), and where it survives in code it is a guard that accepts both
roots — `tests/test_temp_hygiene.py:111` and `tests/test_completion_register.py:729` — not a broken import.
Reproduce with `git ls-files -z | xargs -0 grep -c "oaif/native"`.

## 8. Dated addendum, 2026-12-25 -- the open limb of section 7 was closed

Section 7 records three things this answer left unimproved, and the first is a publisher question rather
than a measurement: the early-warning margin was an assertion, so a site could deploy past it while the
verdict that would have caught it was already red. The owner directed on 2026-12-25 that every recommended
decision be taken on their behalf under the standing delegation. That limb is therefore closed, by code and
by test rather than by wording: `oaif/status.py` derives `EARLY_WARNING_FILES` and `EARLY_WARNING_BYTES`
from the caps it already carried and refuses to write a site past either, and `@identity tests/test_status.py` proves
the refusal bites by lowering the margin under an in-bounds surface -- growing prose to trip it would move
the figure the test measures -- asserts that nothing is written when it refuses, and keeps an unpatched
publish as the positive control. `build()` and `--check-site` still run past the margin on purpose: a
surface that overshot must remain describable, and the refusal must not be the only thing a reader can see.

What this addendum does not change in the record above it: no cap, no margin, no gate value and no
`PRESERVED` entry moved -- 512 files and 10,485,760 bytes remain the caps, 409 and 8,388,608 the margin --
section 6's transcription of the owner's 2026-12-24 answer stands as it was written, and no reviewer,
approver or review date is named here. Sections 5 and 7 keep their own dates.

## Related

- `governance/relocation/owner-decision-request-F-11-surface-budget.md` — the request this answers, whose
  status row carries a dated pointer here rather than a rewrite.
- `governance/relocation/published-surface-budget-2026-12-23.md` — the pass ledger and the bounds table this
  record moves one line of; its historical figures stay as measured on their own dates.
- `governance/owner-decisions-2026-12-22.md` — F-10, the decision that added the ceiling this record keeps.
- `governance/owner-decisions-2026-12-23.md` — G-1…G-4, unchanged by anything here.
- `governance/verification.md` — the ledger rows that record what the two runs at `e2cf075` did.
