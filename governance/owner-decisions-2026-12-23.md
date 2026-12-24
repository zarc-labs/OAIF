# Owner decisions of 2026-12-23 — grammar authority, active paths, the native boundary, release disposition

Status: an authored governance record. It transcribes four answers the project owner gave through the
product's decision prompt on 2026-12-23, each put to them with the measurement that forced it. It is not
an approval, a review, an attestation, a sign-off, a qualification, a conformance result or a release
decision, and it records none of those. No human reviewer, approver or review date is stated or implied
here; the decisions are attributed to the owner role and every implementation act in this programme is
agent-authored, which is never an independent review. Nothing in this file changes a baseline disposition,
a signature state, a qualification record or a conformance band: those stay exactly as the records that
own them state them (`governance/release-gates.json`).

**Measured against.** `06a2948302943e924b780a64076124cd7983a967` (short `06a2948`), the head that
`refs/heads/main`, `refs/heads/pre-main` and `refs/heads/4.0.0` all carried at the moment these four
questions were put — `git ls-remote --heads origin` returned that one SHA against three names — with 648
tracked paths and a green settled consolidated verdict (`gh run view 51345696924`, `conclusion=success`,
event `push`). Nothing below is carried from an earlier revision's figures.

## 1. Why this file exists

`governance/owner-decisions-2026-12-22.md` recorded twelve forks. Nine of them (F-2, F-5, F-6, F-7, F-8,
F-10, N1, N2, AR-01) are implemented; F-1 and F-4 were left open with their preconditions named, and
F-4's four undetermined implementation questions were filed as
`governance/relocation/owner-decision-request-F-4-implementation.md`. The owner then reissued the
reconstruction directive, and section 6 of that directive says, verbatim: "Choose a single normative
grammar" and "Do not call two incompatible authoring DSLs one grammar."

Those sentences are not compatible with row F-4 of 2026-12-22, which directs a *union* grammar and states
that "neither existing artifact is demoted". A union of two disjoint record languages under one identity
token is the arrangement section 6 forbids. The conflict is between two owner instructions eighteen hours
apart, not between an owner instruction and an agent's preference, so it is not an agent's to resolve by
choosing whichever sentence it likes. All four questions below were put with both texts in front of the
owner, and the answers are recorded against the measurement rather than against the prose.

## 2. The decisions

| Ref | Question | Owner's decision | Binding consequence |
| --- | --- | --- | --- |
| **G-1** | Two schema documents declare `const "oaif/4.0.0"` at `/properties/format` with disjoint required sets, and the published `schemas/interface.schema.json` validates 0 of the 50 contract records in this repository. Which grammar does 4.0.0 ship? | **Split the tokens; dialect 4 is the normative grammar; the interface schema is historical/compatibility under its own token.** This supersedes row F-4 of 2026-12-22 in the one respect that F-4 said "demote neither". | `schemas/interface.schema.json` carries `oaif/3.0.0`, the identity its own 25-record corpus already declares, and is labelled a compatibility grammar with a defined projection to its successor. `collection-4.0.0/dialect4/schema.json` (relocated — see G-2) is the sole claimant to `oaif/4.0.0` and the normative record grammar. Proven effect before any edit was made: with the const at `oaif/4.0.0` the schema yields 0/25 against collection-4.0.0/contracts/; changing only that const yields 25/25 (`grammar/DECISION.md` §9 carries the reproduction). The 7 capabilities the interface grammar carries and dialect 4 does not must each get a declared carrier or a documented successor in `grammar/capability-matrix.md`; "demote neither" is withdrawn, and the demotion is of *standing*, never of bytes — no record in the 3.0 corpus is rewritten to 4.0.0 and no file is deleted by this decision. |
| **G-2** | Directive section 3 names collection-4.0.0 as the anti-pattern and asks for version-independent active paths. The relocation register carries 99 rows and none of them names that directory. Measured coupling: 1,101 occurrences across 80 tracked files, plus four path-pinned derived records, against 170,554 B of published-surface headroom. Relocate? | **Relocate now, with a full ledger.** | The version-bearing segment is removed from every active path; historical evidence keeps its meaningful version labels, which section 3 permits. Every moved path gets a register row with its original identity, disposition, destination, preserved semantics and evidence pointer, and the derived records are regenerated rather than hand-edited, with the re-pin as the last commit of the wave. Where a path is a published URI (`schemas/…`, whose `$id` is `https://zarc-labs.github.io/OAIF/schemas/4/…` and which external consumers cite), the published path is retained and re-labelled instead of moved, because a moved published path is a silent break for a consumer this repository does not own. |
| **G-3** | F-1's quarantine plan proposes `tools/native.py` for the 21 `oaif/native*.py` modules and is `AWAITING_OWNER_ACCEPTANCE`, blocked on whether `oaif/__main__.py:13` and `oaif/vocabulary.py:46` may import the campaign facade at module scope. Directive section 1 puts "executable product integrations and physical/virtual laboratory realization" outside the normative contract scope. | **Accept tools/, and fix the readers first.** | The layer-reader defect is repaired before the move, so the boundary test measures the graph instead of an empty one; the two module-scope edges that the repaired reader exposes in `__main__` and `vocabulary` are removed as a precondition, not exempted after the fact. The command-line entry point and the vocabulary generator may not reach a hardware-facing module at load time. `governance/relocation/destination-decision.md`'s register-headroom arithmetic is re-measured at the revision the move lands on rather than inherited, and the sentence in `architecture-02-target.md`/`specification/architecture.md` that describes the tools/ lane as hardware-independent is amended in the same commit that puts the hardware-facing lane there. |
| **G-4** | What is the end state of this wave: `main == pre-main == 4.0.0 == 06a2948` with tags `v1.0.0` and `v3.0.0`, exactly one GitHub Release (`v1.0.0`), no `v4.0.0` tag, and `release_authorization: NOT_GRANTED`. | **Advance the candidate; no tag, no release.** | Every criterion is re-measured and republished against the final revision of this wave, and the wave hands back the tag. `release_authorization`, `normative_admission`, `rights_clearance` and `consumer_cutover` keep the states `governance/release-gates.json` puts them in, and no artifact in this wave records a reviewer, an approver, a sign-off or a review date. |

Dated 2026-12-24, at the revision this wave lands on: one code span in this file was turned into plain text,
and the words inside it are untouched. It sat in row G-3's decision cell, where the answer was transcribed as
**Accept tools/, and fix the readers first.** The span went because a backticked tools/ on a published page is a directory citation, and a directory citation puts every
tracked file under that root on the site -- 24 paths in tools/ at the revision the move landed on, measured
through the publisher's own entry point -- which is the cost owner decision F-11 of 2026-12-24 was filed to
make visible. `governance/owner-decisions-2026-12-24.md` §2 records the narrowing pass this is one line of, and
`governance/relocation/native-quarantine-2026-12-23.md` carries the destination's contents. No owner answer in
this table was re-worded, re-ordered or re-interpreted to produce a measurement.

## 3. What these decisions do not authorise

They authorise none of the following, and no wording here should be read as supplying them: creating,
moving, re-targeting or deleting a tag; creating or editing a GitHub Release; publishing or promoting
anything to `main` or `pre-main` beyond the branch this wave is written on; merging a pull request;
changing branch protection, rulesets, organisation settings or secrets; cancelling or dispatching a
hosted run; rewriting Git history; adding, removing or bumping a runtime or development dependency;
hand-editing a generated artifact; fabricating a gate input; recording a human reviewer, approver,
sign-off or review date; or asserting affiliation, endorsement, liaison, patent position, participation
or certification with any standards body, region or organisation.

G-1 settles which grammar is normative. It does not settle `rights_clearance`, which
`governance/release-gates.json` reads `NOT_RECORDED` and which the packaging note in `pyproject.toml`
names as the reason `license-files` is absent; nor does it make any regulatory, functional-safety,
SOTIF or cybersecurity determination — directive sections 1 and 7 route those to qualified independent
specialists, and governance/attributes/ and governance/platforms/ remain scope-and-ownership records,
not assessments.

## 4. The measurement behind G-1, recorded so a reader can re-derive it

Every figure below was produced at `06a2948` in this repository with `jsonschema` 4.26.0, and each is
reproducible with the commands in section 6.

| Claim | Value |
| --- | --- |
| Tracked paths at the decision revision | 648 |
| Schemas declaring a bare `oaif/4.0.0` identity const | 2 — `schemas/interface.schema.json:1456`, `collection-4.0.0/dialect4/schema.json:7` |
| Schemas declaring a *qualified* `oaif.<kind>/4.0.0` const | 16, none in collision |
| `interface.schema.json` vs collection-4.0.0/contracts/ (25 records, `format: oaif/3.0.0`) | **0/25 valid**; every refusal is the `format` const |
| `interface.schema.json` vs collection-4.0.0/dialect4/contracts/ (25 records, `format: oaif/4.0.0`) | **0/25 valid**; every refusal is `'id' is a required property` |
| `collection-4.0.0/dialect4/schema.json` vs its own corpus | **25/25 valid** |
| `collection-4.0.0/dialect4/schema.json` vs the 3.0 corpus | 0/25; every refusal is `'identity' is a required property` |
| `python -m oaif validate` against the 50 contract records in this repository | **0/50** — 25 refused on the format const, 25 on required `description` |
| Effect of changing only `interface.schema.json`'s const to `oaif/3.0.0` | **25/25** valid against the corpus it is named after |
| Portable case census | `python collection-4.0.0/dialect4/check_contracts.py` prints "25 indexed declarations, 410 members, 918 value cases", reproduced verbatim at this revision |
| Why the reported 918 differs from the earlier reported 854 | `check_contracts.py:37` asserts `(members, cases, study_cases) == (410, 820, 34)` and adds `engineering_cases` separately; 820 + 34 = 854 was the whole census before commit `93f83da` added the 64-row `engineering-conformance-corpus.jsonl`, and 820 + 34 + 64 = 918 is the whole census after it. The difference is one corpus, not a recount. |
| Binding catalog | `bindings/catalog.json`: 120 entries, `state` distributed `EXECUTABLE_SLICE` 73 / `PLANNED_NOT_TESTED` 47, every entry carrying a `reference` |

The last three rows answer the directive's section 2 instruction to recalculate the attachment's figures
against the exact selected revision and explain any difference rather than reuse it.

## 5. What this record does not establish

It does not establish that any decision above is correct, only that it was taken by the owner role in
answer to a measured question. It does not establish that any of them is implemented: this file is the
instruction, and the implementing commits are the evidence. Where an implementation contradicts a row
here, the row is the thing to read and the implementation is the thing to fix.

## 6. Reproducing the figures on this page

```bash
git rev-parse HEAD                                                     # 06a2948…
git ls-remote --heads origin | awk '{print $1}' | sort -u | wc -l       # 1  (main == pre-main == 4.0.0)
git ls-tree -r --name-only HEAD | wc -l                                # 648
python collection-4.0.0/dialect4/check_contracts.py                     # the 918-case line
python - <<'PY'
import json, glob, jsonschema
i = json.load(open("schemas/interface.schema.json"))
d = json.load(open("collection-4.0.0/dialect4/schema.json"))
def t(s, pop):
    ok = sum(jsonschema.validate(json.load(open(p)), s) is None
             for p in glob.glob(pop + "/*.json"))
    print(pop, ok, "/25", sep=" ")
t(i, "collection-4.0.0/contracts"); t(i, "collection-4.0.0/dialect4/contracts")
t(d, "collection-4.0.0/contracts"); t(d, "collection-4.0.0/dialect4/contracts")
PY
for f in collection-4.0.0/contracts/*.json collection-4.0.0/dialect4/contracts/*.json; do \
  python -m oaif validate "$f" >/dev/null 2>&1 || echo "refused $f"; done | wc -l    # 50
git log --oneline -1 --diff-filter=A -- collection-4.0.0/dialect4/engineering-conformance-corpus.jsonl
python -c "import json;e=json.load(open('bindings/catalog.json'))['entries'];\
import collections;print(len(e), collections.Counter(x['state'] for x in e))"
```

## Related

- `governance/owner-decisions-2026-12-22.md` — the twelve earlier forks; row F-4 is superseded by G-1 as
  recorded above, and rows F-1 and F-4 receive their preconditions here.
- `governance/relocation/owner-decision-request-F-4-implementation.md` — the four questions G-1 answers.
- `grammar/DECISION.md` — the reconciliation record, with the dated section that gives effect to G-1.
- `governance/maturity-model.md` criterion D1 — the criterion whose failure G-1 is intended to close.
