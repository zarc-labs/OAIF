# Authority model and normative classification

**Status of this document:** informative about status, normative about the resolution rule. See
section 1.3.
**Recorded:** 2026-12-22, actor `DELEGATED_AGENT`, baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c`.
**Review status:** `NOT_RECORDED`. No human reviewer, approver or sign-off exists for any statement
here, and an agent-authored classification is not an independent review. Nothing in this file
admits anything. `governance/release-gates.json` records `normative_admission: APPROVED` by the owner
decision of 2026-12-24 at `governance/adr/normative-admission-2026-12-24.md` (which reaches the specification set), `release_authorization: GRANTED` by the owner decision of 2026-12-26 at `governance/owner-decisions-2026-12-26.md` (which authorises a tag and publishes none), and `independent_review: NOT_RUN`. Neither decision reaches this document, which
classifies standing rather than admitting, releasing or qualifying anything, and this document changes no gate value.

## 1. Why this file exists

The repository already states the two halves of the problem and never joins them.

* `specification/core.md:5` — "The authoritative candidate structure is
  `schemas/interface.schema.json`, with semantics in this document and the profiles document; the
  reference checker is not a substitute for the specification. Any contradiction blocks admission
  until resolved."
* `governance/README.md` — "The specification, schemas and machine-readable profile registry
  describe the candidate; the checker and examples are reference authoring artifacts. A discrepancy
  blocks admission."

Both sentences name a problem and both stop at "blocks". Neither says which artifact wins, what a
reader does in the meantime, or what happens when the disagreement is with a document this
repository does not own. That gap is measurable, not theoretical:

| Measured at baseline | Where |
| --- | --- |
| Two schema documents declare the same identity token `const "oaif/4.0.0"` | `schemas/interface.schema.json:1456`, `collection/dialect4/schema.json:7` |
| Their `required` sets share only `format`, the token field itself: `['format','id','version','description','members']` versus `['format','identity','revision','purpose','types','interactions']`. This row said "disjoint" until 2026-12-23, which the second list contradicts in the same sentence | same two lines; measured by `test_identity_token_has_exactly_the_declared_claimants` |
| No record conforms to both grammars: each root closes itself with `additionalProperties: false` while requiring a member the other document never declares — `identity` on one side, `id` on the other | same two lines; gated by `test_the_two_identity_claimants_admit_no_common_record` |
| No document names a winner | fork F-4, reopened 2026-12-22 |
| `governance/capability-matrix.json` and `governance/architecture-coverage.json` are authored inputs with no writer anywhere in the tree | `oaif/register.py:77` reads the matrix; the repo admits the class of problem at `tests/test_evidence_classes.py:167` |
| All 35 `CAP-*` entries in the capability matrix carry `status: null` | `python -c "import json;m=json.load(open('governance/capability-matrix.json'));print(len(m['capabilities']),sum(v['status'] is None for v in m['capabilities'].values()))"` → `35 35` |

**Dated correction, 2026-12-23 (owner decision G-1).** The first and last rows above describe the
baseline and no longer describe this tree. `schemas/interface.schema.json:1459` now declares
`const "oaif/3.0.0"` and `collection/dialect4/schema.json:7` is the sole in-tree claimant to
`"oaif/4.0.0"`, so there is one claimant per token and F-4's "no document names a winner" is closed —
the winner is dialect 4, and the interface schema is classified `compatibility` (section 2.5) rather
than demoted to `historical`. The two `required` sets in row two, the `additionalProperties: false`
closure in row three and their one shared member `format` are untouched by that decision; the line
number moved from `:1456` to `:1459` with the const and the added `x-oaif-*` fields, and
`governance/adr/derive-normative-status.py` now reads both from the schemas instead of transcribing
them. Reproduce the census:

```
python -c "import json;a=json.load(open('schemas/interface.schema.json'))['properties']['format'];b=json.load(open('collection/dialect4/schema.json'))['properties']['format'];print(a['const'],b['const'])"
```

Reproduce the two sets and their one shared member yourself:

```
python -c "import json;a=json.load(open('schemas/interface.schema.json'))['required'];b=json.load(open('collection/dialect4/schema.json'))['required'];print(a);print(b);print(sorted(set(a)&set(b)))"
```

The exclusion in the row above is not left to this paragraph to argue:
`tests/test_artifact_classes.py` re-derives both sets from the committed documents, asserts the
intersection is `format` alone, and observes through the validator that each grammar refuses a record
carrying the other's member.

### 1.3 What this document is

Section 2 through section 6 are **normative in form** — they use MUST/MUST NOT to state how a
reader resolves a disagreement — and section 6's register plus section 7's divergences are **informative
records** of a classification no human has approved. This split is deliberate: a classification
that has not been reviewed cannot bind anyone, while the rule for resolving a conflict is useless
if it too can be disregarded. A future CCB decision may change section 2–6; only a decision under
`governance/change-control.md` may change the register rows in section 6.

## 2. The five statuses

Each status is defined by what it permits an author to write and what it forbids, not by the
directory a file sits in. The fifth, `compatibility`, was added on 2026-12-23 under owner decision
G-1; sections 2.1–2.4 are unchanged by it.

### 2.1 `normative`

Permits: RFC 2119 / RFC 8174 obligation keywords addressed to an implementer (`specification/core.md:5`
adopts that vocabulary "subject to normative approval"); statements of what a conforming document
must contain; structural constraints a validator enforces; refusal conditions.

Forbids: carrying an obligation that no register row can cite a basis for; being silent about its
own status; depending on a term that `governance/terminology.md` records as unapproved (that file
states the rule); stating a MUST whose only support is a generated or executable artifact — see
section 4.

A `normative` row is **proposed normative** until `normative_admission` moves. It moved on 2026-12-24,
by the owner decision at `governance/adr/normative-admission-2026-12-24.md`, which admits the rows as they stood in the frozen candidate's bytes; an
edit to any of those paths after that revision inherits nothing. The register itself still reads each row
as `normative` with `review_status` `NOT_RECORDED`, because that file records classification and
derivation, not the admission act. Measured at this tip: 29 rows classified `normative`, not the 30 an
earlier reading of this document carried
(`python -c "import json,collections;print(collections.Counter(v['status'] for v in json.load(open('governance/normative-status.json'))['rows'].values()).most_common())`).

### 2.2 `informative`

Permits: description, illustration, registers of measured state, generated projections, test
evidence, tooling, governance records, example fixtures.

Forbids: originating an obligation. If an informative document needs to say MUST, it quotes a
normative document and names it at the point of use; an unattributed MUST in an informative
document is a defect and is corrected by removing the keyword or by promoting the document with a
change request.

Requires: the informative banner, section 3.

### 2.3 `rationale`

Permits: argument, alternatives considered, non-goals, design history, measured refusals, open
questions. research/ (45 rows) and `specification/architecture.md` hold this status.

Forbids: being cited as the reason a conformance claim is true. Rationale may explain why an
obligation exists; it cannot establish that one does. A rationale document MAY state "no obligation
follows from this section" and that statement is itself not an obligation.

### 2.4 `historical`

Permits: evidence of what was true at a named revision or date — `governance/baseline-4.0.0.json`
(one digest row per tracked file at one commit), `governance/design-freeze.md`, the 21 test modules
the reconstruction retires (`disposition: ARCHIVE` or `SUPERSEDE` in the migration ledger).

Forbids: editing. A historical row is append-only; a correction is a dated addition beside the
original, never a rewrite (the rule `specification/assurance.md` already states for evidence
records). It also forbids being read as live identity: the `3.0.0` in
`governance/missions/oaif-3.0.0-global-sdv-mission.md` is part of a historical mission identifier,
not a current version claim, and this repository must not rewrite history to make it one.

### 2.5 `compatibility`

Added 2026-12-23 by owner decision G-1 (`governance/owner-decisions-2026-12-23.md`), which named a
single normative grammar and left `schemas/interface.schema.json` in force as the representation that
the 25 declarations under collection/contracts/ were authored in. It sits between 2.1 and 2.4:
like a `normative` row it is a shape a live record can conform to, and like a `historical` row it is
not the definition of the current format.

Permits: being the grammar of record for a named, closed population of existing documents; carrying
its own bare identity token (`oaif/3.0.0` at `:1459`), which must be a token no other in-tree schema
claims; being validated against; being cited as the source of a field's meaning *within its own
language*; publishing a declared projection into the successor grammar.

Forbids: originating an obligation for a new author — the normative record grammar is
`collection/dialect4/schema.json` and a document written today in the compatibility grammar is
not a 4.0.0 record; sharing an identity token with the normative grammar; being rewritten so its
records "become" successor records (the projection is a mapping, not an edit — the same rule as
section 2.4); being called a dialect of one grammar with the normative language, which section 5.3
and `grammar/DECISION.md` refuse.

Requires: a declared carrier for every capability it holds that the successor grammar lacks, or a
documented successor for it — `grammar/capability-matrix.md`; a named supported mapping and an explicit
statement of what is out of its scope — `governance/compatibility.json`; and the banner in section 3.

A `compatibility` row is a *standing*, not a byte-level judgement. G-1 changed the const this schema
declares and nothing else about how its records are read: no record in the 3.0 corpus was rewritten to
`4.0.0` and no file was deleted by the decision.

## 3. Required banner text

The banner is the whole of an informative document's status claim; a reader who never opens the
register must still be able to tell what they are holding. The exact strings below are the only
accepted forms.

Informative:

> **Informative.** This document states no obligation of its own and grants no conformance claim.
> Any MUST, MUST NOT, SHOULD or MAY appearing in it is quoted from a normative document named at
> the point of use. Where it describes a rule, the rule's authority is that document and not this
> one. Where it reports a status, that status is a record and not an approval.

Rationale:

> **Rationale.** This document explains why things are as they are. It states no obligation, and no
> conformance claim may rest on it. An alternative recorded here is not a permitted choice.

Historical:

> **Historical record.** This document records a state that held at a named revision or date. It is
> append-only; a later correction is added beside the original with its own date rather than
> replacing it. It states no present obligation.

Compatibility (added 2026-12-23 under owner decision G-1). In prose documents:

> **Compatibility representation.** This artifact defines a shape that existing records conform to and
> that new authors MUST NOT target. It states no obligation of the current release; the normative
> grammar is named here and the supported mapping between the two is declared, with its limits, in
> `governance/compatibility.json`.

A JSON Schema cannot carry a prose banner, so `schemas/interface.schema.json` carries the same claim in
three machine-readable fields — `x-oaif-normative-status: "COMPATIBILITY"`,
`x-oaif-grammar-identity` naming its own bare token, and `x-oaif-successor` naming the successor file —
and `specification/core.md:5` was amended the same day to stop calling it the authoritative structure.

Normative documents carry no banner; their status is asserted by a row in
`governance/normative-status.json`, because a document declaring itself normative in its own prose
is circular.

## 4. Authority for each artifact class

| Artifact class | Rank | Basis |
| --- | --- | --- |
| Admitted external executable standard, via a declared mapping | 0 | section 5.4 only |
| Normative prose (`specification/*.md`, 11 rows) | 1 | it is the only place obligations are written |
| JSON Schema (`schemas/*.schema.json`, `schemas/profiles.json`, 16 rows) | 1 for structure, 2 for meaning | `specification/core.md:5` names it the authoritative *candidate structure* |
| Authored governance record | 3 | reports state; `status: null` in the capability matrix is the model behaviour |
| Generated artifact (sdk/, `governance/completion-register.json`, `governance/completion-dashboard.md`, projections) | 4 | restates a declaration; it can be wrong and cannot be right about meaning |
| Executable/reference checker (oaif/) and tests (tests/) | 5 | `specification/core.md:5`, `governance/README.md` |
| Example fixtures (examples/, collection/test_fixtures/) | 6 | labelled non-normative at `collection/README.md:14` |
| Rationale, research, historical | no rank | never resolve anything |

## 5. The resolution rule for disagreement

This is the operative section.

### 5.1 Prose versus schema: split by question, not by rank

Structural validity is decided by the schema. Semantic obligation is decided by the prose.

* A schema that accepts a document the prose forbids is **under-specified**, and the prose governs:
  the document does not conform. The schema is a necessary condition, never a sufficient one.
* A schema that refuses a document the prose requires is **over-constrained**, and the prose
  governs; the schema is a defect raised against it.
* Where the prose requires something no schema can express (ordering dependence, cross-document
  invariants, the "deterministic interpretation" a registered extension needs per
  `specification/core.md:95`), the gap is recorded as a limitation in the clause that needs it. It
  is not read away by the absence of a constraint, and it is not silently promoted to "permitted".

### 5.2 Generated and executable artifacts never win

A generated file that disagrees with the declaration it restates is a defect in the generator, not
a second authority. `oaif/vocabulary.py` implements exactly this stance for the profile blocks it
owns: it regenerates the restatement and refuses a target whose committed bytes are not already its
own canonical form (`oaif/vocabulary.py:219`). The same rule generalises: a disagreement between a
committed artifact and its source is resolved by regenerating the artifact or by fixing the source,
never by letting the artifact's bytes stand as evidence of intent.

Tool output is evidence that a run happened. It is not the acceptance criterion. `oaif/outcome.py`
and the refusal census exist to show this: the refusal is the normative result, the diagnostic is
not (`specification/core.md:89`).

### 5.3 Two in-tree claimants to one identity token

Where two documents both claim the same identity token and neither is declared the winner — the
measured F-4 case — the rule is **suspension, not precedence**:

1. Both claims are suspended from conformance effect. Neither is operative. The register records the
   suspension in each row's `basis` (`schemas/interface.schema.json`,
   `collection/dialect4/schema.json`).
2. The disagreement is opened as a CR of class `conflict` under `governance/change-control.md` and
   blocks admission, which is what `specification/core.md:5` and `governance/README.md` already
   say a discrepancy does.
3. No reader may repair the suspension by preference, by recency, by which one a tool implements, or
   by which one has more bytes. Only a CCB decision naming the surviving identity closes it.
4. While suspended, an implementation MAY conform to either shape only by stating which, and MAY NOT
   claim conformance to "the `oaif/4.0.0` format", because that token currently has two
   incompatible readings.

Suspension was chosen over picking a winner because picking either existing artifact now carries a
declared semantic loss: dialect 4 is a second complete grammar with `ACTION_STATES` and
`ACTION_TRANSITIONS` at `collection/dialect4/model.py`, a vocabulary disjoint from dialect 3's
`$defs/outcome`, `facets` and `profiles`. Demoting it destroys capability; promoting it destroys the
interface schema named at `specification/core.md:5`. Note that this citation is to a
non-allowlisted path prefix — see section 8.

**This section's F-4 case is closed; the rule stands.** Owner decision G-1 of 2026-12-23 named the
surviving identity, which is the only act step 3 of the rule allowed to end the suspension, and the
census in `tests/test_artifact_classes.py` now sees one claimant per bare token rather than two
claimants per token. What the decision did NOT do is retire this section: the rule still governs any
future pair of documents that both claim one bare token, and the four steps are still the only lawful
route out of such a state — a reader may not repair a suspension by preference, recency, byte count or
which implementation a tool happens to have. Two of the section's premises survive the closure
unchanged and are the reason it is worth keeping: the two `required` sets still share only `format`, so
the split was of *standing* and not of a shared language, and dialect 4's `ACTION_STATES` vocabulary is
still what made the demotion of either side a real loss — which is why `grammar/capability-matrix.md` section 7 now carries a dated disposition for each of the
seven capabilities the compatibility grammar holds and the normative one does not — one refused successor,
two stated losses, one partial successor whose rest is carried by named artifacts outside the grammar, and
three declared carriers outside the grammar — and why the 25 records under collection/contracts/ keep
their bytes. Rewritten 2026-12-23: the sentence this replaces claimed "a declared carrier or documented
successor for each of the seven", which two of the seven do not have, and a disposition that reads as a
successor where the projector only refuses is how an obligation gets recorded as closed without closing.
That section also states what its key-absence derivation cannot see: D4 narrows `representation` from 14
values to 5 and refuses a member-level `unit` rather than dropping it, neither of which is a missing key. `specification/core.md:5` was amended the same day, so
the "promoting it destroys the interface schema named at `specification/core.md:5`" horn of the dilemma
is closed from the prose side as well as the schema side.

### 5.4 An external executable-standard authority

External documents (AUTOSAR CAPI, Eclipse S-CORE, ITU-T, ISO, ASAM, UNECE, a national body) have **no
direct authority in OAIF at all**, and this is not a shortfall but the design:

* An external document overrides OAIF prose only through a **declared, pinned, admitted mapping** —
  a row in `specification/references.md` carrying an edition provenance of `(url)` or
  `(catalogue YYYY-MM-DD)`, plus an alignment obligation stated in a normative document, plus the
  rights entry the same file demands of a version-bearing binding record.
* Absent such a mapping, an external standard is a **conflict to be dispositioned**, never a silent
  override. The repository's own register shows why: nearly every entry that would matter here reads
  `NOT_VERIFIED` — AUTOSAR, Eclipse S-CORE, ASAM, ISO 26262, ISO 21448, ISO/SAE 21434 among them —
  and `specification/references.md` states plainly that "No licensed standard's text was read in
  producing this register, and no clause-level citation appears in it."
* A conflict with an admitted external authority is resolved in favour of the external document for
  the **mapped interface only**, and the CR that records it must name the edition. It never resolves
  questions outside that mapping's declared scope.
* When the mapping's edition cannot be verified, the row stays `NOT_VERIFIED`. `bindings/catalog.json`
  sets the standard to follow: its Korean TTA row (around `:1761`) declines to author a grammar on a
  national standard nobody opened, on the ground that doing so "would present an unverified
  structural equivalence as a Korean profile this repository has never opened."

## 6. Register

`governance/normative-status.json` is keyed by the 560 paths tracked at the baseline revision —
reproduce with `git ls-tree -r --name-only \
b2e702d79866ad94709fb7c55e52c2c57d22b25c | wc -l` → `560`. Each row carries `status`, `basis` and
`review_status`, and every `review_status` reads `NOT_RECORDED`.

**Dated note, 2026-12-23 (owner fork F-6).** The key set is the baseline's, and it stays that way by
construction: this register is a snapshot of one revision, not a live inventory. Measured at the tip
that folded the collection's unittest suites into tests/, `git ls-files | wc -l` reads **628**, so 68
tracked paths — the fifteen reconstruction deliverables among them — have no row, and five rows whose
keys name `collection-4.0.0/test_*.py` or `collection-4.0.0/dialect4/test_*.py` point at locations the
same decision moved to tests/. `governance/adr/derive-normative-status.py` is therefore not to be run
from a post-baseline checkout: its `tracked_paths()` reads the working index, so re-deriving there
rewrites the key set rather than reproducing the committed bytes. No test in tests/ reads this file,
so nothing here is gate-enforced in either direction, and re-deriving it is a separate act from the
fold, not a coupling of it.

**Same note, later on 2026-12-23.** The second-authority removal that followed the fold added one tracked
file, `tests/collection_lane.py`, so `git ls-files | wc -l` now reads **629** and 69 paths lack a row
against the same 560-row baseline key set. The register is still a snapshot of `b2e702d`; it was not
re-derived, and nothing above changes because of the new file except this figure.

Counts, reproducible with
`python -c "import json;print(json.load(open('governance/normative-status.json'))['counts'])"`:

| status | rows |
| --- | --- |
| normative | 30 |
| informative | 460 |
| rationale | 46 |
| historical | 24 |
| **total** | **560** |

**Dated re-measure, 2026-12-23 (owner decision G-1).** The table above is the `b2e702d` key set and is
left intact; the register on this branch was re-derived against the tracked index at the revision G-1
landed on. Reproduce with
`python -c "import json;print(json.load(open('governance/normative-status.json'))['counts'])"`:

| status | rows | delta against the table above |
| --- | --- | --- |
| informative | 548 | +88 |
| rationale | 47 | +1 |
| normative | 29 | −1 |
| historical | 24 | 0 |
| compatibility | 1 | +1 (new status, section 2.5) |
| **total** | **649** | +89 |

The `−1 / +1` pair is G-1 and nothing else: `schemas/interface.schema.json` moved from `normative` to
`compatibility`, and `collection/dialect4/schema.json` remains the register's only `normative`
schema outside `schemas/`. So the 29 normative rows are 11 in specification/, 15 in schemas/
(`schemas/profiles.json` plus 14 `*.schema.json` — `interface.schema.json` is the row that left this
population, and `schemas/README.md` remains `informative`), `LICENSE`, `NOTICE`, and the dialect 4
schema. `git ls-files | wc -l` returns **649** at this revision with **0** rows naming an untracked path
and **0** tracked paths lacking a row — the coverage assertion
`tests/test_normative_status.py::test_ns_the_register_covers_every_tracked_path` measures exactly that
in both directions, so §6.3's "75 tracked-and-unclassified" population is closed here rather than
carried. Reproduce the per-area split with:

```
python -c "import json,collections;d=json.load(open('governance/normative-status.json'))['rows']; \
print(collections.Counter((k.split('/')[0] if '/' in k else '(root)',v['status']) for k,v in d.items()))"
```

Rules R1–R16 and the per-path overrides are in `governance/adr/derive-normative-status.py`, which
wrote the file; rerunning it reproduces the bytes and `--check` reports divergence without writing.
The register consumes the migration ledger's `disposition` and `artifact_class` columns, so a row
cannot silently contradict its own disposition: all 21 `ARCHIVE`/`SUPERSEDE` paths are `historical`,
and every `REGENERATE` path is `informative`.

### 6.1 This lane's own files, classified here rather than in the register

The register is keyed to the 560 paths tracked at the baseline revision. The fourteen files wave 2 lane
W2-A adds were untracked when it was derived, and a register that classified its own output could not be
reproduced from a clean checkout (see `governance/adr/0005-register-derivation.md`). They are recorded
here, and a wave-3 re-derivation must place them in the register under the same statuses:

| Path | Status | Basis |
| --- | --- | --- |
| `governance/authority-model.md` | normative (process), self-declared at §1.3 | the resolution rule; `review_status` `NOT_RECORDED` |
| `governance/change-control.md` | normative (process), proposed | CR and gate rules; unratifiable until a board exists |
| `governance/decision-model.md` | informative | role definitions; every person slot `VACANT` |
| `governance/terminology.md` | informative record, normative workflow | §1 keeps definitions in `specification/interoperability.md` |
| `governance/ipr-policy.md` | informative | not legal advice; `rights_clearance` stays `NOT_RECORDED` |
| `governance/tool-qualification.md` | informative | it qualifies nothing; §1 disclaims safety value |
| `governance/maturity-model.md` | informative | assessment, not admission |
| `governance/normative-status.json` | informative | a derived record; no row is reviewed |
| `governance/adr/0001`–`0005` (five records) | historical | dated records of decisions taken 2026-12-22 by `DELEGATED_AGENT`, each `Proposed`, none ratified |
| `governance/adr/derive-normative-status.py` | informative | the derivation itself; it fixes no meaning |

`git ls-files | wc -l` after this commit returns `574`: 560 tracked at baseline plus these fourteen.

### 6.2 Integrator correction at wave-2 merge, 2026-12-22

Measured on the merged integration tree, which then carried six lanes rather than this lane alone; the census at the revision this review froze is §6.3:

- `git ls-files | wc -l` returns **627**, not `560` and not the `574` stated at the end of §6.1. That
  figure was true of this lane's own commit only. The reproduction command in §6 therefore no longer
  yields `560` on the merged tree. The clause this bullet replaced -- "the register's **row count** is
  still 560 because its key set is deliberately frozen to the baseline revision" -- was **wrong when it
  was written**, and is corrected here rather than left to decay: `python -c` over the register gives
  **476** rows at `b2e702d` and 476 at this revision, and the register has no path-keyed set at all
  (top level: `by_domain, counts, fields, format, profile_version, record_classes, rows, shared, status,
  vocabularies`). 560 was the tracked-file census at `b2e702d`, a different artifact's number.
- Re-measured 2026-12-23 at `446e1dd`: `git ls-files | wc -l` returns **630**, and
  `governance/baseline-4.0.0.json` carries **629** `{path, sha256, size}` rows with itself excluded. Both
  figures move with every lane, so they are quoted dated; the formula (tracked minus one) is the part
  that does not decay.
- §6.1 classifies this lane's fourteen files. Fifty-three of the wave's other additions
  (grammar/, docs/, `VERSION`, governance/attributes/, governance/ownership/,
  governance/platforms/, governance/relocation/, conformance/) are classified **neither** in the
  register **nor** in §6.1. They are unclassified, not implicitly informative.
- Re-deriving the register with today's ruleset was measured and **refused**, because `classify()` has
  no rule for these areas: all 67 additions collapse to `informative` under
  `R16; ledger UNLISTED/unclassified -- repository configuration or policy at the tree root`, which
  would label grammar/ — the authoritative grammar under §8 — and `VERSION` — the single version
  authority under §7 — as root configuration. Reproduce from a checkout, with `MIGRATION_LEDGER` set to your own copy of the migration ledger CSV (an out-of-tree working input, not carried in this repository):

  ```
  python -c "import importlib.util,pathlib,collections,sys; \
  s=importlib.util.spec_from_file_location('d','governance/adr/derive-normative-status.py'); \
  m=importlib.util.module_from_spec(s); s.loader.exec_module(m); \
  L=m.load_ledger(pathlib.Path(sys.argv[1])); \
  new=[p for p in m.tracked_paths() if p not in L]; \
  print(len(new), collections.Counter(m.classify(p,{})[0] for p in new))" "$MIGRATION_LEDGER"
  ```

  Wave 3 must add rules for those areas before re-deriving, and each new rule needs its own ADR under
  governance/adr/. This is recorded as a defect in the wave-3 check plan, not closed here.

  **Correction on 2026-12-23 (owner decision N1, portable provenance).** The reproduction command above
  took its ledger argument as a checkout directory on one machine, so it could not run anywhere else; it
  now takes it from the caller as `MIGRATION_LEDGER`. Two consequences measured in this session, at
  revision `b06fda3`. The command is not self-contained: the ledger is not carried in this repository
  (`git ls-files | grep -c "migration-ledger"` → 0 lines), so a reader must supply their own copy. And the
  figure 67 is tree-dependent rather than revision-pinned, because `tracked_paths()` runs `git ls-files`
  against the working checkout instead of the baseline the module declares — re-running the command as
  published here yields **68** additions, all `informative`. The recorded 67 is superseded at this
  revision by that measurement, not rewritten retroactively; a future pass should pin the figure to a
  revision as §6 already had to do for 560.

No status in §6.1 is changed by this section, and no review, approval or ratification is recorded.

### 6.3 Re-measurement at the 4.0.0 review close, 2026-12-23

The §6.2 figures are the wave-2 merge tree and the 2026-12-23 correction above it. Re-measured at the
revision this review froze (`git ls-files | wc -l`, `git show <rev>:governance/normative-status.json`):

- tracked files → **630** (the §6.2 figure 627 and the §6.1 figure 574 are each true of their own tree);
- register rows → **560**, unchanged, and `counts` reproduces it: informative 460 + normative 30 +
  historical 24 + rationale 46 = 560, because the key set is frozen to `baseline_revision`
  `b2e702d79866ad94709fb7c55e52c2c57d22b25c`;
- tracked-and-unclassified → **75**: governance 45, docs 7, grammar 7, tests 7, root 4
  (`.editorconfig`, `CHANGELOG.md`, `GOVERNANCE.md`, `VERSION`), conformance 4, tools 1. One joined
  the population since §6.2: `tests/path_import_probe.py`, added with the collection-harness import
  repair. So the finding stands as a census, not a count: `classify()` still has no rule for any of
  these areas, and grammar/ -- the authoritative grammar under §8 -- remains unclassified;
- register rows naming paths that are no longer tracked → **5**: `collection-4.0.0/dialect4/test_behavior.py`,
  `collection-4.0.0/dialect4/test_dialect4.py`, `collection-4.0.0/dialect4/test_engineering.py`,
  `collection-4.0.0/test_authoring.py`, `collection-4.0.0/test_layout.py`. Owner decision F-6 moved
  those five files to tests/, and the register was not re-derived, so each one now appears twice --
  once as a ghost row naming an absent path and once as an unclassified tracked path. The 5 ghosts and
  5 of the 7 unclassified tests/ rows are the two halves of one move, not ten findings;
- the coverage assertion §6.2 asks for is still declared and still unimplemented, in the register's own
  words: `limitations[3]` reads "No automated check reads this register in wave 2 by design. The
  intended assertion is recorded in the wave-2 report as CHECK_NOT_IMPLEMENTED", and
  `governance/adr/0001-normative-status-taxonomy.md:58` records the same `CHECK_NOT_IMPLEMENTED` for
  "every tracked path appears exactly once". Adding that gate at this revision would fail on the 75
  paths above, and §6.2's stated reason for refusing to re-derive still holds: re-derivation needs the
  out-of-tree `MIGRATION_LEDGER` input this repository does not carry, and each new classification rule
  needs its own ADR. This section therefore records the measured gap and names the precondition.

  Superseded on 2026-12-23, in both of its load-bearing clauses. The gate exists:
  `tests/test_normative_status.py::test_ns_the_register_covers_every_tracked_path` compares the register's
  keys against `git ls-files` in both directions and refuses a vacuous pass, and
  `governance/adr/derive-normative-status.py` now needs no `MIGRATION_LEDGER` -- the seed that replaces it
  is `governance/relocation/normative-status-ledger-seed.csv`, tracked, and
  `test_ns_the_register_rebuilds_from_tracked_inputs` reproduces the committed rows from it and refuses a
  tampered one. The 75 paths are gone because the register was re-derived: the five ghost rows naming the
  F-6-moved suites are absent from it (`collection-4.0.0/dialect4/test_behavior.py` and its four siblings
  return `False` to a key lookup), and the unclassified tests/ and grammar/ rows are classified by the
  rules that landed with the re-derivation, each with an ADR. The limitation string in the artifact reads
  the same way now; what remains open here is not the check but the review, which the check cannot perform:
  every row still reads `review_status: NOT_RECORDED`.

No status in §6.1 or §6.2 is changed by this section, and no review, approval or ratification is recorded.

## 7. Divergences from the migration ledger, declared

The ledger's `reason` column calls ten of the twelve `specification/*.md` files normative prose
(nine verbatim, `specification/core.md` as "Normative core prose"); this register agrees for all ten.
It diverges on one: `specification/architecture.md`, whose ledger row describes it by content
("Holds the resource/liveness non-claims … the explicit refusal at :241") rather than as normative
prose, is classified `rationale` here. That is the only disagreement, and it is recorded here rather
than left implicit.

Two further points where this register declines to over-claim:

* `specification/requirements.md` rows are labelled "Proposed obligation" by that file itself, and
  the register's `normative` status does not promote them.
* The claim at `tests/test_evidence_classes.py:167` that `tests/test_capability_matrix.py` "the tree
  does not contain" is false at this baseline: the file exists and holds 22 test methods
  (`grep -c "def test_" tests/test_capability_matrix.py` → `22`). This is a defect in an informative
  governance record, and it is exactly the failure mode this document exists to name: prose about an
  executable artifact that the artifact contradicts.

## 8. What this file does not do

It classifies; it does not admit, approve, release or qualify. It adds no obligation to
`specification/requirements.md` and no row to `governance/completion-register.json`. It implements
no check: the intended assertion — that every tracked path appears exactly once in
`governance/normative-status.json`, that every `review_status` is `NOT_RECORDED`, and that any two
documents declaring the same `const` identity token with disjoint `required` sets are both marked
suspended — is recorded as `CHECK_NOT_IMPLEMENTED` for wave 3, joining the existing `OAIF2-*`
traceability rows rather than creating a new obligation row.

Correction, dated 2026-12-23. The paragraph above was true when wave 2 wrote it and is superseded in two
ways. First, all three limbs now have gates. `tests/test_normative_status.py` carries
`test_ns_the_register_covers_every_tracked_path` (the exactly-once assertion, over `git ls-files` rather
than the schema glob the earlier census walked) and `test_ns_no_row_records_a_review` (every
`review_status` reads `NOT_RECORDED`); the duplicate-claimant limb is the identity-token census in
`tests/test_artifact_classes.py` -- `test_identity_token_has_exactly_the_declared_claimants`,
`test_identity_census_sees_a_claim_it_has_never_been_given`,
`test_identity_claimants_are_the_rows_the_register_labels`, renamed from
`..._register_suspends` when owner decision G-1 of 2026-12-23 closed the fork, and
`test_the_two_identity_claimants_admit_no_common_record` -- cited from the existing `OAIF2-076` row, as
this paragraph said the join would be, with no new obligation identifier allocated. Second, the third
limb's own wording was wrong: the two claimants do not have disjoint `required` sets. They share
`format` -- the very field the token is declared on -- and each closes its root with
`additionalProperties: false` while requiring a member the other never declares, which is why the gate
asserts that no record conforms to both rather than that the required lists are disjoint. The mechanism
is section 5 of this file and `docs/known-limitations.md` §9. `governance/normative-status.json` is
regenerated from the tracked index by `governance/adr/derive-normative-status.py`, which now derives the
`const` line number, the required list and the property set from the two schemas instead of transcribing
them, so the drift this register published (`:1458` for a declaration at `:1456`) cannot recur silently.
Nothing here admits, approves or qualifies anything; the check existing is not a review happening.

One structural limit is worth naming here because it will hide a future defect:
`tests/test_architecture_inventory.py:42` recognises a `path:line` citation only when its first
segment is one of `oaif, schemas, tests, specification, governance, research, bindings, conformance,
.github`. Citations to `collection/…`, `docs/…`, `sdk/…`, `examples/…`, `tck/…` or
`extensions/…` — including section 5.3's citation of `collection/dialect4/model.py`, which is
load-bearing — are not rejected, they are simply never checked. Record it as a defect for wave 3.
