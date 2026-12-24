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
| F-6 | The required consolidated verdict executes 949 of 1,011 test methods on this branch | Fold the 62 collection methods into the discovery root | The consolidated verdict will run 1,011 methods. Needs the 62 names cited into existing rows, which F-8 now makes possible. No workflow trigger, filename or freeze-row surgery. **Implemented 2026-12-23, and the projection was wrong in both directions.** Measured at the lane base: 62 `def test_` spans under collection-4.0.0/, of which 48 live in the five unittest suites and 14 in `collection-4.0.0/test_fixtures/source_study/test_study.py`, a reference fixture the collection harness loads by path with a `--oaif-root` argument the consolidated job does not provision. The four suites and the layout suite moved to tests/, so discovery now collects 1003 methods from the tree, not 1,011; `governance/verification.md` carries that figure under its own gate. The names were cited into sixteen existing rows by subject, not into one. The move does rename the frozen paths, and `collection-4.0.0/run_checks.py` now addresses every leg repository-relative. **One consequence the fold did not predict, closed the same day:** moving suites whose sources spelled the release number into the discovery root made `test_the_suite_carries_no_second_version_authority` name them -- twenty-five compared strings, from the collection-4.0.0 path to identities like `oaif.collection.summary/4.0.0`. `VERSION_PROBES` was not widened to fit; the restatements were removed, by composing every lane identity from `oaif.GRAMMAR_IDENTITY` in one new module, `tests/collection_lane.py`, which states the two coupling claims that derivation makes. That fix would itself have left a blind spot -- the census reads quoted strings and nothing else -- so the same commit added the limb that refuses a module-level identity composed from a name the module cannot show reads an authority, and it renders the `+ NAME` concatenation form `identity_expressions` misses |
| D1 | Thirteen committed governance and grammar records cite the campaign's own working papers, which are not in the repository | Commit the fifteen deliverables into the repository | The dangling pointers resolve rather than being rewritten. This decision makes the site budget of F-10 live for about twenty new documents |
| AR-01 | Whether the specification itself should claim OAIF owns the shared contracts | Amend `specification/architecture.md` to record OAIF ownership, with ZARC retaining runtime and present-in-force authority until a declared cutover | `governance/ownership/register.json` may move `directive_claim_source_status` off `SECONDARY_ONLY` for the ownership rows. Caveat carried forward: 22 shared record types still have no OAIF carrier, so the claim is scoped to what has one. **Implemented 2026-12-23.** `specification/architecture.md` now carries the paragraph under *Layers and ownership* that states it: this repository owns the contract descriptions in its collection, a consumer restates them by reference rather than by copy, ZARC and ZARC-Studio own execution, scheduling, transport and their own engineering records, and ZARC keeps present-in-force authority over contracts it has already pinned until it declares a cutover and passes compatibility verification. Ownership of a description is stated there as not authority over a deployment. The 22-type caveat is untouched and remains routed as OQ-3 |
| F-10 | Whether to keep "a cited directory is served file by file, at every depth" | Keep citation closure intact and add a gate that measures the published surface before prose lands | `oaif/status.py` and the closure assertion in `@identity tests/test_status.py` are not weakened. A new pre-land check states the fraction of the caps and fails beyond it. **Implemented 2026-12-23.** The caps stay `MAX_SITE_FILES = 512` (`oaif/status.py:109`) and `MAX_SITE_BYTES`, neither weakened, and the early warning is four fifths of each, asserted against the publisher's own output in `tests/test_status.py:449-457`: a surface past 409 files or four fifths of the byte cap fails the suite before the prose that would publish it lands. **Follow-on 2026-12-23:** the pass the remedy asked for was made and is measured class by class in `governance/relocation/published-surface-budget-2026-12-23.md`, and the budget question it leaves behind -- what the ceiling governs once the free narrowing is gone -- is filed as `governance/relocation/owner-decision-request-F-11-surface-budget.md` rather than answered here. **Follow-on 2026-12-24:** the owner answered that request with *fix the citation rule*, declining both a raised cap and a relaxed assertion; the rule is a governance record's right to name a test source by identity -- a reserved marker whose SHA-256 the published record pins while the site serves no bytes for it, honoured only for a plain file under the test directory and refused as a build failure for a directory, a missing path or any non-governance document -- and it is implemented in `oaif/status.py` with five tests in `@identity tests/test_status.py` added below line 539 so every anchor above stays where it is. Measured at `e2cf075` plus that change: 437 files / 8,191,219 B, over this ceiling by 28 files and 1,480,333 B, with the caps still holding and zero unpublished citations. The rule moved nothing on this tree -- eight converted modules stay served by one directory citation of the test tree, and flattening that citation was measured and refused because it still leaves the byte limb over by 550,174 B -- so the ceiling's verdict is unchanged and every figure, including the refusal, is in section 6 of the request record |
| F-1 | The §5 native campaign lives inside the importable package | Quarantine it in place, strengthen the label, and fix the boundary test that currently passes vacuously | No relocation of 21 modules, 655 peer lines or 117 test methods. The vacuous-pass fix is required, not optional. **Not implemented at `b2f4a33`, and the required fix costs more than this row assumed.** The boundary test the row names is not an existing test to repair: `governance/relocation/relocation-plan.md` §5 *proposes* it, with the check body and its `"the reader mis-detects"` control written out, and `grep -rn mis-detects tests/` returns nothing, so the check has never landed. Steps 1 and 2 of that plan's §4 -- land the boundary check, then replace `CAMPAIGN_MODULES = {"native"}` with the 22-member set measured in `governance/relocation/relocation-register.csv` -- are both open, and `tests/test_cli_surface.py:75` still declares the quarantine as one filename. What the row calls vacuous is the *reader* the plan warns about: `tests/test_layer_contract.py:79` tests `statement.module`, which is `None` for a bare `from . import x`, so `oaif/vocabulary.py:46` and `oaif/__main__.py:13` contribute no edges to the graph today. Measured, not assumed: repairing that reader adds 14 module-scope edges, leaves `forbidden_edges` empty, and turns `test_lc_campaign_module_is_not_reachable_from_the_checker` red on two real edges -- `__main__` and `vocabulary` each reach the campaign module `native` at module scope. The plan's own instruction is to fix the readers before the move; this tree shows the readers are hiding a coupling that has to be decided first, so the decision handed back is whether the command-line entry point may import the campaign facade at load time. See §4 |
| F-2 | 13 language kits are emitted from one example contract, not from the collection | Declare the demo scope honestly rather than re-emit | `oaif/sdk.py` keeps `org.example.structured_data` as its source contract and the manifest says so. No conformance claim is strengthened, since every binding row is `NOT_ASSESSED_BY_REFERENCE_TOOL` and no slice is device-exercised. **Implemented 2026-12-23.** `oaif/sdk.py` declares `SCOPE_CLASS = "DECLARED_DEMO_OF_ONE_EXAMPLE_CONTRACT"` and a `scope_of()` that reads the source contract out of the emitted record, `COLLECTION_NAMESPACE` names the collection's own identity prefix, and every `sdk/<slug>/manifest.json` echoes the scope. `verify_tree` refuses a tree whose scope declaration was edited or dropped, so the relabel is enforced rather than merely written. The assertion is `tests/test_sdk.py::test_every_tree_declares_the_single_contract_scope`, cited into row OAIF2-098 |
| F-5 | Whether bookkeeping subcommands belong in the specification package | Keep all 36 and document the split | `python -m oaif` remains 25 spec-facing plus 11 self-record commands, with the split stated where a reader will find it. **Implemented 2026-12-23, and the figures in this cell were stale the day they were written.** The split is now derived once in `oaif/__main__.py` (`SELF_RECORD_COMMANDS`) and printed twice from that derivation: the parser's own `--help` epilog and the `### Two surfaces inside one parser` section of `specification/engineering-guide.md`. `tests/test_cli_surface.py::test_cli_two_surfaces_are_one_declared_fact` compares all three, so no copy can drift again. Measured at `b2f4a33`: the parser registers 36 commands, 24 spec-facing and 12 self-record, not the 25 + 11 this cell stated. The 36 total agrees; the split had moved when `digest-index-pins` joined the self-record group. This cell's numbers are kept as what was decided on 2026-12-22, superseded rather than erased |
| F-7 | What becomes of the single-valued `access` field | Carry it and narrow it to `const "read"` | The 3-value enum in `schemas/interface.schema.json` and the unreachable branch at `oaif/contract.py:1091-1092` go. The field stays because it is enforced at `oaif/contract.py:1089` and `collection-4.0.0/dialect4/project.py:48`. An earlier recommendation to delete it is withdrawn. **Implemented 2026-12-23.** The row above names the branch by the line it held at the baseline; that line no longer exists. The change also removed a second guard this table never measured, at `oaif/wire.py` (the branch then standing at :169), and one TCK case's stated refusal reason: `TCK-CONCURRENCY` no longer refuses for a missing effect, it refuses because the grammar admits no writable access |
| N1 | Twenty-three spans across nine tracked files hardcode host paths | Rewrite them to portable provenance | Committed records name a repository, branch and commit, never a checkout directory on one machine. Touches `governance/authority-model.md:297`, `governance/adr/derive-normative-status.py:13` and the rows of `governance/ownership/register.json`. **Corrected on 2026-12-23:** re-measured at the lane base this census is 25 spans in 11 files, not 23 in 9. The recorded figure came from a git grep -E alternation that cannot work as written in Git Bash: its lowercase-drive arm is rewritten into the drive-letter form by MSYS path conversion before git sees it, and its escaped-backslash arm loses a level of quoting and degrades to a pattern with no separator at all, so the three backslash-separated spans were never matched and never counted. The lane used a quoting-safe scan instead (git ls-files, then a literal substring search for each of the three spellings), which is what a re-count should use. The 23-in-9 figure stands as what was recorded on 2026-12-22, superseded rather than erased. **Implemented 2026-12-23.** Measured over the whole tracked tree at `b2f4a33`: zero files name a drive-letter path, an MSYS `/c/` path or a scratch checkout directory, and the scan was proven live in the same block by a pattern that does resolve (`PUBLICATION_LIMIT` matches 12 tracked files) |
| N2 | Two research records cited scratch directories that no longer exist | Accept the recorded loss | research/reference-audit-2026-12-20.md and research/reference-provenance-2026-12-21.md state that their intermediates are unretrievable and that re-verification means re-fetching. No archive is asserted and no re-run is authorised here |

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
`oaif/register.py:1754` will fire later than it used to, and later warning is a real cost of F-8.

**Added on 2026-12-23, at the integration that pushed this branch to `main`.** Three items are open here
that this table did not carry, each with the measurement that puts it in this section rather than §2:

* F-1's own precondition, as the row now states it: a decision about `oaif/__main__.py:13` and
  `oaif/vocabulary.py:46` importing the campaign facade `oaif/native.py` at module scope. Repairing the
  layer reader is what reveals the coupling, so the reader cannot honestly be widened and the result
  absorbed into an exemption list written after the fact. Nothing in this file decides it.
* F-4 is decided and not implemented, and one record still says otherwise.
  `governance/change-control.md:210` carried "owner decision still outstanding (fork F-4)" fourteen days
  after the owner answered it. Corrected the same day to point at row F-4 of this file and to state that
  the union grammar itself has still not been written. No test reads `change-control.md`, so the
  correction moves no gate; the sentence was simply untrue.
* The second reader defect in the same passage of the relocation plan is untouched: `module_names()` at
  `tests/test_cli_surface.py:84` and `tests/test_layer_contract.py:58` glob `oaif/*.py`
  non-recursively, so a subpackage would be outside both censuses. Left as written because the plan
  already routes it to wave 3, and because widening it while the first defect above is undecided would
  only move the blind spot.

**Added again 2026-12-23, to the F-4 bullet above.** Three refinements, each measured rather than
inferred, and none of them changing what the owner decided:

* Part of F-4 has landed. `grammar/DECISION.md` §7's `CHECK_NOT_IMPLEMENTED` item 1 -- the
  duplicate-`format`-const detector -- is now four gates in `tests/test_artifact_classes.py`, and the
  census behind them walks the whole tree rather than `schemas/*.schema.json`, which is how the rival
  claimant under collection-4.0.0/ came to be visible at all. What remains unimplemented is the union
  grammar, not the check that refuses a third claim on the token.
* The remainder is **not** purely engineering, which corrects what `grammar/DECISION.md` §8 asserted the
  same day. Row F-4 fixes a direction and a constraint ("demote neither") but leaves four things
  undetermined: what a "carrier" is, whether the union is one `oneOf` schema, a superset schema or two
  schemas behind a discriminator, whether the union takes the `oaif/4.0.0` token (making both current
  schemas delegates, which is a demotion of standing if not of bytes) or a new one (leaving D1 failing),
  and where the union file lives. `governance/relocation/owner-decision-request-F-4-implementation.md`
  files those four with their consequences. Choosing them silently would be authoring the standard under
  the cover of implementing it.
* The per-type classification routed in this section to `governance/ownership/acquisition-register.md`
  OQ-3 has no destination: `grep -c OQ governance/ownership/acquisition-register.md` returns `0`, and the
  file's rows carry no identifiers of any kind. Nor can the "22" be re-derived, since no file in the tree
  defines "shared record type". The obligation stands; its address does not, and the request file re-files
  it in the open.

D1 is given effect rather than verified whole. The campaign working papers the records cite are tracked
-- `governance/relocation/relocation-plan.md`, `destination-decision.md`, `relocation-register.csv`,
`release-artifacts.md` and `release-readiness-scaffold.md` are all in the index and cited from committed
files -- but this record makes no claim that every one of the thirteen citing records now resolves: a
census of path-shaped citations in tracked markdown returns 65 strings with no file behind them, and they
are a mixture of relative references, prose examples such as `vectors/OAIF-CAN-0nn.json` and genuine
gaps. Adjudicating that census is a separate task and no deliverable here depends on it.

## 5. What this deliverable does not establish

It does not establish that any decision above is correct, only that it was taken by the owner role in answer
to a measured question. It does not establish that the implementation of any decision has landed: only F-8
is implemented at the revision this record was written into, and every other row is a directive to later
work.

**Corrected on 2026-12-23.** That sentence was true at `b2e702d` and is superseded now, and the rows carry
the dated evidence rather than this paragraph restating a count that decays. Measured at `b2f4a33`, these
have landed: F-2, F-5, F-6, F-7, F-8, F-10, N1, N2 and AR-01. These have not: F-1 (its precondition is
open, see §4) and F-4 (decided, unimplemented). D1 is given effect with its residue named rather than
counted. None of it is a claim about correctness -- the paragraph above this one still stands, and this
file records no reviewer, approval or date of review. It does not discharge any obligation of `specification/assurance.md`, and it records no reviewer,
approval or date of review.
