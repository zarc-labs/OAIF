# Owner decisions of 2026-12-22 — reconstruction forks F-1…F-10 and three new items

Status: an authored governance record. It transcribes answers the project owner gave through the product's
decision prompt on 2026-12-22, and it is not an approval, a review, an attestation, a sign-off or a release
decision, and it records none. No human reviewer, approver or review date is stated or implied here; the
decisions are attributed to the owner role, and every implementation act in this programme is
agent-authored, which is never an independent review. Nothing in this file changes any baseline disposition:
signing, qualification records, conformance bands and acceptance evidence stay exactly as the records that
own them state them.

## 1. Why this file exists

The reconstruction working papers raised forks that an agent must not settle alone: they change authority,
delete semantics, widen gates or spend programme effort. Twelve were put to the owner with the measured cost
of each option. This is the binding record of those answers, and the only place they are collected.

## 2. The decisions

| Ref | Question | Owner's decision | Binding consequence |
| --- | --- | --- | --- |
| F-8 | The completion register had 59 B of headroom; wave 3's pending checks need about 2,288 B | Give the register publisher its own bound, decoupled from the parser's input census | `oaif/register.py:1637` now reads `PUBLICATION_LIMIT = 1_000_000`, an independent literal. `oaif/contract.py:38 MAX_BYTES` is untouched, so the parser's DoS floor did not move. Headroom 213,627 B |
| F-4 | Two complete, disjoint grammars both claim the identity `oaif/4.0.0` with disjoint required sets | Define a union grammar and prove each side's unique capability has a carrier in it | Neither existing artifact is demoted. The 5-state action lifecycle, the primitive vocabulary, the lexical regexes and the syntax classes must all have a declared carrier before "one authoritative grammar" may be claimed |
| F-6 | The required consolidated verdict executes 949 of 1,011 test methods on this branch | Fold the 62 collection methods into the discovery root | The consolidated verdict will run 1,011 methods. Needs the 62 names cited into existing rows, which F-8 now makes possible. No workflow trigger, filename or freeze-row surgery. **Implemented 2026-12-23, and the projection was wrong in both directions.** Measured at the lane base: 62 `def test_` spans under `collection-4.0.0/`, of which 48 live in the five unittest suites and 14 in `collection-4.0.0/test_fixtures/source_study/test_study.py`, a reference fixture the collection harness loads by path with a `--oaif-root` argument the consolidated job does not provision. The four suites and the layout suite moved to `tests/`, so discovery now collects 1003 methods from the tree, not 1,011; `governance/verification.md` carries that figure under its own gate. The names were cited into sixteen existing rows by subject, not into one. The move does rename the frozen paths, and `collection-4.0.0/run_checks.py` now addresses every leg repository-relative. |
| D1 | Thirteen committed governance and grammar records cite the campaign's own working papers, which are not in the repository | Commit the fifteen deliverables into the repository | The dangling pointers resolve rather than being rewritten. This decision makes the site budget of F-10 live for about twenty new documents |
| AR-01 | Whether the specification itself should claim OAIF owns the shared contracts | Amend `specification/architecture.md` to record OAIF ownership, with ZARC retaining runtime and present-in-force authority until a declared cutover | `governance/ownership/register.json` may move `directive_claim_source_status` off `SECONDARY_ONLY` for the ownership rows. Caveat carried forward: 22 shared record types still have no OAIF carrier, so the claim is scoped to what has one |
| F-10 | Whether to keep "a cited directory is served file by file, at every depth" | Keep citation closure intact and add a gate that measures the published surface before prose lands | `oaif/status.py` and the closure assertion in `tests/test_status.py` are not weakened. A new pre-land check states the fraction of the caps and fails beyond it |
| F-1 | The §5 native campaign lives inside the importable package | Quarantine it in place, strengthen the label, and fix the boundary test that currently passes vacuously | No relocation of 21 modules, 655 peer lines or 117 test methods. The vacuous-pass fix is required, not optional |
| F-2 | 13 language kits are emitted from one example contract, not from the collection | Declare the demo scope honestly rather than re-emit | `oaif/sdk.py` keeps `org.example.structured_data` as its source contract and the manifest says so. No conformance claim is strengthened, since every binding row is `NOT_ASSESSED_BY_REFERENCE_TOOL` and no slice is device-exercised |
| F-5 | Whether bookkeeping subcommands belong in the specification package | Keep all 36 and document the split | `python -m oaif` remains 25 spec-facing plus 11 self-record commands, with the split stated where a reader will find it |
| F-7 | What becomes of the single-valued `access` field | Carry it and narrow it to `const "read"` | The 3-value enum in `schemas/interface.schema.json` and the unreachable branch at `oaif/contract.py:1091-1092` go. The field stays because it is enforced at `oaif/contract.py:1089` and `collection-4.0.0/dialect4/project.py:48`. An earlier recommendation to delete it is withdrawn. **Implemented 2026-12-23.** The row above names the branch by the line it held at the baseline; that line no longer exists. The change also removed a second guard this table never measured, at `oaif/wire.py` (the branch then standing at :169), and one TCK case's stated refusal reason: `TCK-CONCURRENCY` no longer refuses for a missing effect, it refuses because the grammar admits no writable access |
| N1 | Twenty-three spans across nine tracked files hardcode host paths | Rewrite them to portable provenance | Committed records name a repository, branch and commit, never a checkout directory on one machine. Touches `governance/authority-model.md:297`, `governance/adr/derive-normative-status.py:13` and the rows of `governance/ownership/register.json`. **Corrected on 2026-12-23:** re-measured at the lane base this census is 25 spans in 11 files, not 23 in 9. The recorded figure came from a git grep -E alternation that cannot work as written in Git Bash: its lowercase-drive arm is rewritten into the drive-letter form by MSYS path conversion before git sees it, and its escaped-backslash arm loses a level of quoting and degrades to a pattern with no separator at all, so the three backslash-separated spans were never matched and never counted. The lane used a quoting-safe scan instead (git ls-files, then a literal substring search for each of the three spellings), which is what a re-count should use. The 23-in-9 figure stands as what was recorded on 2026-12-22, superseded rather than erased |
| N2 | Two research records cited scratch directories that no longer exist | Accept the recorded loss | `research/reference-audit-2026-12-20.md` and `research/reference-provenance-2026-12-21.md` state that their intermediates are unretrievable and that re-verification means re-fetching. No archive is asserted and no re-run is authorised here |

## 3. What these decisions do not authorise

They authorise none of the following, and no wording in this file should be read as supplying them:
publishing or promoting anything to `main` or `pre-main`; creating, moving, re-targeting or deleting a tag;
creating or editing a release; merging a pull request; changing branch protection, rulesets, organisation
settings or secrets; cancelling or dispatching a hosted run; rewriting history; adding, removing or bumping a
runtime or development dependency; hand-editing a generated artifact; fabricating a gate input; or recording
a human reviewer, approver, sign-off or review date.

## 4. Open items this file deliberately leaves open

The union grammar (F-4) is a design and conformance programme, not an edit; it has no acceptance evidence at
this revision and none is claimed. The 22 undeclared shared record types still need a per-type
classification decision, which is routed as `governance/ownership/acquisition-register.md` OQ-3 and is not
answered above. Whether the register's new bound needs its own compaction policy is unmeasured: the bound is
now large enough that the register will not reach it through prose alone, so the warning at
`oaif/register.py:1750` will fire later than it used to, and later warning is a real cost of F-8.

## 5. What this deliverable does not establish

It does not establish that any decision above is correct, only that it was taken by the owner role in answer
to a measured question. It does not establish that the implementation of any decision has landed: only F-8
is implemented at the revision this record was written into, and every other row is a directive to later
work. It does not discharge any obligation of `specification/assurance.md`, and it records no reviewer,
approval or date of review.
