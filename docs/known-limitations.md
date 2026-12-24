# Known limitations

A consolidated register of what this repository cannot currently do, cannot currently prove, and has
not done. Each entry names the artifact that shows it, so the limitation can be re-checked rather than
trusted. Where a limitation is a decision the owner has not taken, it is listed as open rather than
described as nearly finished.

This page states a measured position at a revision. It is not a plan, a risk register or an apology,
and it grants nothing. Nothing here is an approval or a review, and no date is recorded as a decision
date unless the artifact itself carries one.

The headline, before the detail: OAIF is a **contract-only interface specification**, and the
whole-repository version of that boundary is **not yet satisfied**.
`governance/contract-only-scope.md:41` says so in those words, and
[`docs/non-goals.md`](non-goals.md) states what the framework declines to be.

---

## 1. Nothing in the completion register is qualification-complete

`governance/completion-register.json` carries 477 rows at this tip and carried 476 at `b3ee4be`; the
row the wave added is `OAIF2-106`. Their `qualification_status` values are:

| Value | Rows |
| --- | --- |
| `NOT_RUN` | 475 |
| `BLOCKED_EXTERNAL` | 1 |
| `QUALIFIED` | 0 |
| `WAIVED_WITH_DISCLOSURE` | 0 |

The vocabulary `oaif/register.py` publishes lists `QUALIFIED` as a state a row may reach, and no row
has reached it. The one row that is not simply unrun is blocked on a party outside the repository.

**Shows:** `governance/completion-register.json`, `counts.qualification_status`.

## 2. No register row's documentation criterion has been assessed

The register's eleventh acceptance criterion is `documentation_matches_implementation`. It reads
`NOT_ASSESSED` for **every row** (477 at this tip, 476 at `b3ee4be`) — not `NOT_SATISFIED`, which
would be a finding, and not
`SATISFIED`, which would be a claim nobody has earned. The gap is unmeasured rather than measured and
failed, which is the weaker position and the honest one.

**Shows:** `governance/completion-register.json`, `counts.acceptance_criteria.documentation_matches_implementation`.

## 3. The evidence ladder has nothing above its third rung

The seven rungs at `oaif/register.py:148-152` are
`STRUCTURALLY_VALIDATED`, `SEMANTICALLY_VALIDATED`, `REFERENCE_IMPLEMENTATION_EXECUTED`,
`INDEPENDENT_IMPLEMENTATION_VERIFIED`, `NATIVE_TARGET_INTEROPERABILITY_VERIFIED`,
`PHYSICAL_HARDWARE_QUALIFIED`, `INDEPENDENTLY_APPROVED`. Rungs four through seven are declared
`EXTERNAL_RUNGS` at `oaif/register.py:155` — "the fourth and beyond belong to someone outside it" —
and the register counts them at zero each.

| Rung | Rows |
| --- | --- |
| `INDEPENDENTLY_APPROVED` | 0 |
| `PHYSICAL_HARDWARE_QUALIFIED` | 0 |
| `NATIVE_TARGET_INTEROPERABILITY_VERIFIED` | 0 |
| `INDEPENDENT_IMPLEMENTATION_VERIFIED` | 0 |
| `REFERENCE_IMPLEMENTATION_EXECUTED` | 106 |
| `SEMANTICALLY_VALIDATED` | 73 |
| `STRUCTURALLY_VALIDATED` | 0 |
| `UNDECLARED` | 298 |

298 of 477 rows declare no rung at all -- 298 of 476 at `b3ee4be`, unchanged, because the row this wave
added cites the same reference-implementation rung as every other requirement row. A row with no rung
is reported as `UNDECLARED` rather than
dropped from the table, by design — `oaif/register.py:156-158` — so an absent claim stays visible
instead of becoming an invisible denominator.

**Shows:** `governance/completion-register.json`, `counts.evidence_levels`.

## 4. Not one binding target carries device-level evidence

`bindings/catalog.json` records 120 technology targets. Every entry's `qualification_state` is
`NOT_ASSESSED_BY_REFERENCE_TOOL`, and the string `DEVICE_EXERCISED` appears **0 times** in the file.
Its evidence basis splits as:

| `evidence_basis` | Entries | Meaning |
| --- | --- | --- |
| `HOST_BINDING_ONLY` | 70 | a slice ran against this repository's own host-side code |
| `NO_SLICE_RECORDED` | 47 | nothing ran |
| `ABSENCE_REFUTED` | 3 | the record states that an expected thing is absent |

`HOST_BINDING_ONLY` is the whole of the positive evidence available, and it is self-referential by
name. `oaif/catalog.py:22` defines `DEVICE_EXERCISED` as one of four permitted bases and
`oaif/catalog.py:26` makes it the only member of `DEVICE_BASES`; no row in the catalog uses it.

73 entries are `EXECUTABLE_SLICE` and 47 are `PLANNED_NOT_TESTED`. A slice proves an exercise ran, not
that a binding is qualified — `bindings/README.md` states this and the catalog's own `scope` field
states "No row implies production certification."

**Shows:** `bindings/catalog.json`; `oaif/catalog.py:22,26`.

## 5. All thirteen language representations come from one illustrative example

`oaif/sdk.py:54` sets `SOURCE_CONTRACT = "examples/structured_data.yaml"`. Every one of the 13 trees
under sdk/ — C, C++, C#, Go, Java, JavaScript, Kotlin, Python, Rust, Swift, TypeScript, WebAssembly,
WIT/WASI — names `org.example.structured_data` as its contract in its manifest. **0 of 13 manifests
reference the contract collection.** The reverse holds too: the string collection-4.0.0 appears 0
times anywhere under sdk/.

Each manifest carries `declared_constructs: 13`. Across the 13 trees there are 160 mapping rows:
105 `EXACT` and 55 `LOSSY`, plus 55 separate loss disclosures. Every tree names four limbs of the
contract it does not express in the target language — `profiles`, `facets`, `extensions`,
`description` — with a stated reason per limb. `WebAssembly` is the narrowest case: 4 mapping rows and
9 refusals where the others carry 13 mappings.

No manifest claims its code was built. Every one of the 13 has
`toolchain.status = "GENERATED_NOT_COMPILED"` and `measured_on_this_host = false`, with the generator's
own reason: "a build claim needs the toolchain to have run".

The consequence is that sdk/ demonstrates that the contract's declaration surface is *projectable*
into thirteen syntaxes. It does not demonstrate that the interface collection is projectable, and the
breadth figure should never be read as coverage of the 25 contracts in the collection.

**Shows:** `oaif/sdk.py:54`; `sdk/*/manifest.json`.

## 6. CI evidence expires and nothing mirrors it

`governance/evidence-retention.md` records the retention terms: the whole verification bundle is
uploaded once as the artifact `oaif-verification-evidence` with `retention-days: 90`, and the file
states that 90 days is the workflow's request rather than a guaranteed horizon, because the host may
shorten it to the repository or organisation ceiling and this tree "neither carries nor claims" that
ceiling.

Under "What is NOT retained" it then states: "Nothing mirrors them: there is no bucket, external
archive, second store or off-host copy declared anywhere in this repository, and this record does not
invent one." When the window closes, the console record, the run's resolved environment
(`pip-freeze.txt`), the per-run digests in `evidence-manifest.json` and the bundle's copy of that same
record all become unretrievable.

Two further consequences the record draws itself: the exact wheel versions a settled run installed
cannot be recovered from committed bytes after the window; and there is no proof that the upload leg
of any historical run succeeded, because the freeze record's `last_settled_verdict_*` fields describe a
run's outcome, not the fate of its artifact.

The record also states its own scope limit: this campaign "never executed
`.github/workflows/verify.yml` on a hosted runner", and the publish steps are checked by YAML parse
plus structural assertion only.

**Shows:** `governance/evidence-retention.md`.

## 7. The third-party dependency inventory is not reproducible from a checkout

research/third-party-inventory-2026-12-20/ answers the inventory half of audit finding OAIF-QA-036.
Its generator, `build_third_party_inventory.py`, requires `--cache CACHE`, a directory of PyPI JSON API
records — and its own README states: "The snapshot is **not** committed, and neither is the free text
inside it." No such cache exists anywhere in the tree. Running the generator from a fresh checkout
fails on the missing required argument.

The committed artifact is a CycloneDX 1.6 BOM covering 76 components (6 from `requirements.txt`, 70
from `requirements-verification.txt`); 71 name an upstream license designation and 5 do not. It
fingerprints the snapshot it read from — `oaif:snapshot:records-sha256` — so the bytes name their
evidence without reproducing it, but naming an undeposited digest is not the same as being able to
re-derive it.

The README is also explicit that the CycloneDX schema used for validation is not committed, that the
automated check enforces structural invariants from committed files alone, and that the result is a
declared-pin inventory with **no dependency graph**, **no rights determination** and **no vulnerability
assessment**. Five unresolved license names are recorded as gaps, and copyleft declarations such as
`GPL-2.0-only`, `LGPLv3` and `LGPL-3.0-only` are deliberately left unresolved because their
compatibility with distributing OAIF is the owner's `rights_clearance` decision — a gate that
`governance/release-gates.json` records as `NOT_RECORDED`.

**Shows:** research/third-party-inventory-2026-12-20/README.md;
research/third-party-inventory-2026-12-20/build_third_party_inventory.py.

## 8. A grammar notation is committed; no normative grammar exists

OAIF's structure is fixed by two JSON Schema documents and by prose in `specification/core.md` and
`specification/semantics.md`. `grammar/ebnf.txt` — added at `5c5bdbc12f4a1b5bbd41cd111f13622e8aa3c5ab`
on 2026-12-22, 35,499 bytes, 62 `::=` productions — is the first grammar notation this repository has
carried, and it does not remove the limitation. It states its own status as non-authoritative and defers
the choice between the two dialects to fork F-4, and 53 of the 113 nonterminals it references are never
defined in it, so the notation is not self-contained either. The text-level syntax — how a contract
document is tokenised and parsed — therefore still rests on the behaviour of `oaif/contract.py` and on
prose, not on productions a third party can implement against as a single authority.

The census this section carried until 2026-12-23 was true of the baseline its footer names and is false
here. It said no EBNF, BNF or equivalent was committed anywhere, that the token search returned 0 hits,
and that the tree-wide `BNF`/`EBNF`/`::=`/"production rule" search returned 19 hits, all of them ASN.1.
Measured at this revision with the commands in the reproduce block: the token pattern returns 6 lines in
two files — this section's own sentences and `grammar/ebnf.txt:1` — `::=` restricted to `*.py` returns 19
lines, all in `tools/native_v2x.py:22` onward, where the symbol is ASN.1 assignment syntax in a vendored
ETSI ITS type snippet, and `::=` across every tracked file returns 85 lines because the grammar itself
uses it. Two of those three figures were always in agreement with the tree; the third was a `--include`
scope silently applied to a sentence that said "the tree", and the 0-hit claim died with the commit that
added the grammar.

The accurate statement now is: **a grammar notation exists, and one record grammar is authoritative while
the notation is not**. Owner decision G-1 of 2026-12-23 made `collection/dialect4/schema.json` the
normative record grammar, so the sentence this section carried — that no grammar is authoritative — is
false of this revision. The notation in `grammar/ebnf.txt` still states its own status as non-authoritative
and tags every production with the dialect it describes, so the gap this section keeps is the one a reader
notices next: anyone who wants productions to implement against still has to read the schema and the
checker, because the EBNF is neither complete nor declared normative. The clause naming §9 as two
schemas disagreeing without a winner is likewise superseded — §9 carries the dated resolution.

**Shows:** `oaif/contract.py` (parser behaviour); `specification/core.md`; `grammar/ebnf.txt` and its
§0.2 status block; the searches themselves.

## 9. Two schemas both claim the format token, and no record satisfies both

**Closed on the first limb, 2026-12-23, by owner decision G-1; the second limb stands and is now intended.**
`governance/owner-decisions-2026-12-23.md` splits the bare tokens: `collection/dialect4/schema.json` is
the sole claimant to `oaif/4.0.0` and the normative record grammar, and `schemas/interface.schema.json` now
declares `oaif/3.0.0` -- the identity its own 25-record corpus already carried -- as a compatibility
grammar. Two schemas no longer claim one token. What remains true, and is now the point rather than the
defect, is that no record satisfies both grammars; `grammar/DECISION.md` §9 carries the reproduction and the
standing, and this section's remaining paragraphs are kept as the measurement the decision was taken on.

Measured at `b3ee4be6` -- the revision this section was written against -- `schemas/interface.schema.json`
and `collection-4.0.0/dialect4/schema.json` each declared
`format` as `const "oaif/4.0.0"`. Their `required` sets did not overlap beyond that token:

| Schema | `required` |
| --- | --- |
| `schemas/interface.schema.json` | `format`, `id`, `version`, `description`, `members` |
| `collection-4.0.0/dialect4/schema.json` | `format`, `identity`, `revision`, `purpose`, `types`, `interactions` |

No record conforms to both grammars, and the reason is narrower than the two lists suggest: each root
closes itself with `additionalProperties: false` while requiring a member the other document never
declares — `identity` on one side, `id` on the other — so a conformant record of either dialect is
refused by the other on the unknown-member rule alone. The reference checker never reaches that
contradiction today: `oaif/contract.py:560` takes the schema *file name* from its caller, and no module
under oaif/ passes either schema file to it. Corrected 2026-12-23: the grep this section offered as proof
(`grep -rn dialect4 oaif/*.py` returned nothing at the revision it measured) now returns one row -- a
comment at `oaif/__init__.py:32` quoting the token the schema declares, not a call site -- so the proof is
the call-site census rather than that grep. The collision is latent in the published grammar rather than observable in a
validation run. It becomes observable as soon as a document routed by the token exists.
`tests/test_artifact_classes.py` pins the pair and its one shared member
(`test_identity_token_has_exactly_the_declared_claimants`), the exclusion
(`test_the_two_identity_claimants_admit_no_common_record`), the register rows that must carry the decision
citation and the standing it assigns
(`test_identity_claimants_are_the_rows_the_register_labels`, named `..._register_suspends` while the rows
were suspended), and the census's own ability to see a claim it
has never been given (`test_identity_census_sees_a_claim_it_has_never_been_given`). The census walks every
JSON document under the tree rather than `schemas/*.schema.json`, so a third claimant cannot arrive outside
the gate's view: planting an untracked document declaring the same `const` at the repository root turned two
of these four red naming its path, and both went green when it was removed. What none of them did, at the
revision above, was choose a winner -- `governance/relocation/owner-decision-request-F-4-implementation.md`
filed the four questions that stood between that state and one authoritative grammar, and owner decision
G-1 answered them on 2026-12-23.

At `b3ee4be6` no document declared which authority wins. The two
authorities were therefore in conflict while both were committed and both were cited.
`governance/contract-only-scope.md:41` recorded the same condition from the other side: "the
independent dialect and repository-root format are not yet a unified normative grammar."

Until a winner is named, a conformance claim about "the" schema is ambiguous, and a claim that a
third-party implementation conforms to OAIF 4.0.0 cannot be scored without first asking which
authority the scorer used. That sentence was true of the baseline and is not true of this revision:
`specification/core.md:5` now names `collection/dialect4/schema.json` as the one normative record
grammar, `governance/authority-model.md` §2.5 gives the interface grammar its `compatibility` standing, and
both carry the G-1 citation, so a conformance claim about "the" schema has one referent and a scorer of a
4.0.0 record is scored against that grammar by definition. What the decision does *not* remove is the
condition in §8 -- a notation is committed and no prose productions are authoritative -- and the interface
grammar's 7 unique capabilities still owe a declared carrier or a documented successor, which
`grammar/capability-matrix.md` carries as an open item rather than as a closed one.

**Shows:** the `required` and `format` members of each file.

## 10. There are no decision records, and none will be back-filled

No `adr/` directory exists. `specification/architecture.md:241` states the position and the reason for
keeping it:

> **What is not modelled.** No decision register exists. The design decisions this file records were
> taken before the trace and gate machinery, and reconstructing a decision log for them would be
> invention, so the absence is stated rather than filled.

A reconstructed ADR set would look like completeness and be fabrication, so the gap is carried open.
Decisions are readable in `specification/architecture.md` and in the dated records under
governance/; they are not individually numbered, dated, titled or statused.

**Shows:** `specification/architecture.md:241`; absence of any ADR directory.

## 11. Eleven of twenty conformance-kit activities cannot be closed inside this repository

tck/ holds `kit.json`, 20 case files under `cases/` and 20 fixtures. The kit declares 20 activities
against the same seven-rung ladder the register uses (`tck/kit.json`, `ladder`).

11 of the 20 cases carry a non-null `external` field naming a rung the case cannot reach from inside
the repository, and what it would take. Nine cases defer nothing. The eleven defer to
`INDEPENDENT_IMPLEMENTATION_VERIFIED` (5 cases), `NATIVE_TARGET_INTEROPERABILITY_VERIFIED` (3) and
`PHYSICAL_HARDWARE_QUALIFIED` (3) — rungs four, five and six, all outside `EXTERNAL_RUNGS`'s
reach. Their `requires` texts ask for things this tree does not contain: a second implementation not
written here, a real IDL compiler and DDS target, an embedded target on which a heap ceiling can be
measured, a named target with repeated measured runs, an external policy decision point.

So the kit cannot, by construction, lift any target above the third rung. `bindings/README.md` states
the matching property from the catalog side: `python -m oaif binding-catalog --require-complete`
"intentionally exits 2 while any entry lacks independently approved qualification."

**Note on this section's evidence base.** There is **no `tck/README.md`** in this repository. tck/
contains exactly `kit.json`, `cases/` and `fixtures/`. The kit's terms are readable in `kit.json` and
in the per-case `does_not_demonstrate` and `external` fields; a reader looking for prose that explains
how to run the kit or what it may not claim will not find it there.

**Shows:** `tck/kit.json`; `tck/cases/*.json` `external` fields.

## 12. The contract-only boundary is declared, drawn, and not yet satisfied

The repository quarantines a runtime verification campaign rather than containing a driver stack. The
quarantine is recorded, not implied: `governance/contract-only-scope.md:28` lists
`oaif/native*.py`, tests/peers/, the native integration suites and `requirements-verification.txt` (the row label is quoted verbatim from that table, which still carries it; the modules it names are at tools/native*.py since owner decision G-3 on 2026-12-23, and the scope table is a record that moves with its own owner)
as "Inherited technology-specific verification implementation; outside the contract-only lane,
retained pending separate relocation and dependency review."

Measured at this revision:

- tools/native*.py is 22 modules totalling 7,248 lines, measured 2026-12-23. The 21 modules owner decision G-3 quarantined are 7,109 of those; tools/native_headers.py, which already lived in the destination root, is the 139-line remainder. The 7,100 this row carried was the same census taken at the departed oaif/ path, rounded, and is kept here as the figure it was.
- tests/peers/ is 655 lines across seven peers.
- oaif/ is 32 `.py` files as of 2026-12-23, down from the 53 this row measured, because owner decision G-3 moved the lane out of the package rather than leaving it a large share of one. The quarantined modules are still a substantial share of the repository; they are no longer part of what an installed wheel ships.

`governance/contract-only-scope.md:41` then refuses to let the table above read as completion: "The
strict whole-repository boundary is **not yet satisfied**: retained integration code and
platform-specific expanded verification still share the branch … Do not equate portable contract
success with whole-repository purification."

Two asymmetries make the gap concrete:

- `oaif/extensions.py:209` denies extension authors `subprocess`, `ctypes` and `socket` by name in a
  call-shape pattern, and `oaif/extensions.py:192-195` denylists the same words as tokens. Six of the
  21 native modules import those same three at 11 sites. The rule is enforced against the outside and
  not against the inside.
- `tests/peers/automotive_abi.c:16` includes `<linux/can.h>` and `_Static_assert`es layout from it — an
  OS- and hardware-specific header, in a repository that specifies no OS. The other six peers are
  portability or cross-language probes and are hardware-independent.

No hardware realization exists anywhere in the tree. Every CAN probe in the native slices connects with
`interface="virtual"` (`tools/native_bus.py:33,38,143,174`, `tools/native_diagnostics.py:79`), the peer C
asserts structure without opening a socket, and `oaif/wire.py` builds bytes with no socket either. What
is present was a boundary awaiting an owner decision about relocation until 2026-12-23, when owner decision
G-3 landed that relocation into tools/, and it is still not a hidden driver stack. The relocation bought no
neutrality for the destination: tools/ is now the root carrying the ctypes, socket and subprocess import
sites measured above, the vendor SDK header records and the loopback transports, which is why the decision
moved them out of the shipped package rather than renaming them. The neutrality this repository claims is
the contract's, never a directory's.

**Shows:** `governance/contract-only-scope.md:28,41`; `oaif/extensions.py:192-195,209`;
`tests/peers/automotive_abi.c:16`; `tools/native_bus.py`.

## 13. Gate states are self-attested, not externally pinned

`governance/release-gates.json:6-7` records `self_attested: true` and `external_pinned_record: false`,
and its `limitation` field explains the consequence: every gate state is enforced only by
expected-value dicts in `tests/test_release_gates.py`, in the same editable tree, "so a single commit
can move both the claim and the check together." The file adds that this is "the same class of
limitation the freeze record itself declares" and that producing an externally pinned gate record "is
an owner act that is still outstanding."

Of the 15 gates, 11 carry `evidence: null` in the file's own `gate_evidence` block. No gate is green;
twelve are open. See `GOVERNANCE.md`.

**Shows:** `governance/release-gates.json`, `gate_state_provenance` and `gate_evidence`.

## 14. Three known defects in the gates that check the gates, two of them repaired since filing

These are recorded because a green check that cannot fail is worse than a missing one.

- Repaired, and re-measured here on 2026-12-24 rather than left as filed. The reader is
  `tests/test_layer_contract.py:78` (`import_graph(root=None, bare_imports_visible=True)`), the bare
  `from . import x, y` form is read at `:108-111`, and `bare_import_edges()` at `:122` reports the
  difference between the repaired reader and the blind one so the assertion measures the repair instead of
  restating a list. Measured through that function on this tree: 3 modules and 13 edges -- `__main__` 8,
  `register` 3, `vocabulary` 2. What this bullet asserted when it was filed is no longer in the tree: the
  two module-scope reads of the campaign facade are gone, because owner decision G-3 cut them and the only
  package-side read of the lane is now the function-local import at `oaif/__main__.py:26`, while
  `oaif/vocabulary.py:54` reaches the native group through `oaif/catalog.py`. The campaign-reachability
  assertion moved with the file and now reads at `tests/test_layer_contract.py:342`, where the exemption is
  checked against the shipped package and the quarantined lane separately and a name in neither is refused.
  The 17 disagreeing modules and the two anchors this bullet first cited -- oaif/vocabulary.py line 46 and
  oaif/__main__.py line 13, as read then -- are kept here as the measurement they were, in prose rather than
  in the path-and-number form this register's walk reads: the first of those lines is blank on this tree, and
  the second is now the module-scope relative import of the eight package modules, which no longer names the
  lane, which is the whole content of the repair.
- Repaired in both limbs. `module_paths` reads `rglob("*.py")` at `tests/test_cli_surface.py:119` and
  `module_names()` is at `:123`, so a subpackage is no longer invisible and the non-recursive glob this
  bullet named is gone. The floor it also asked for exists, just not in that file:
  `tests/test_layer_contract.py:241` pins the package census at 32 modules -- 53 before owner decision G-3
  moved 21 of them to `tools/` -- `:236` requires the declared layer contract to equal that census exactly,
  and `tests/test_architecture_inventory.py:357` requires the inventory to name it again. An empty glob
  would fail all three, which is the failure the bullet said the suite could not produce.
- `tests/test_version_authority.py` scans only `IDENTITY_TREES = ("oaif", "schemas", "bindings",
  "examples", "governance")`. Root-level and `docs/` files fall outside the scan, so version-bearing
  prose added at the repository root — including `CHANGELOG.md` and this file — is ungated by that
  test. Figures on these pages are therefore maintained by measurement, not enforced by a check.

**Shows:** the cited lines.

## 15. Documentation contradicts its own module in two places

- `oaif/dds_types.py:5` says the pinned middleware is imported only when a DDS exercise runs; the
  module-scope `from cyclonedds.idl import IdlStruct` at `:17` contradicts it, because a module-scope
  import runs on any import of the module.
- `tools/native_ceremony.py:5-6` says nothing in the module touches a vendor library; `import ctypes` at
  `:15`, `find_library` at `:57` and a bound socket at `:137-138` contradict it.

Neither is a functional defect. Both are claims that the code refutes, in a repository whose entire
position is that claims must be traceable to artifacts.

## 16. Two helpers with the same shape and different bodies

`oaif/baseline.py:44-48` and `oaif/qualification.py:449-453` each define a `file_identity()` helper with
the same return shape and different bodies. Nothing detects the two drifting apart, and a reader who
assumes one canonical implementation will be wrong about one of them.

## 17. A vendor token inside the contract that declares itself vendor-neutral

`collection/dialect4/engineering-contract.json` carries `ZarcIssueReference` with pattern
`^ZARC-[A-Z0-9-]+$` at `:146`, and a `$id` pattern `^zarc\.[a-z-]+/…` around `:191-195` and `:376-379`,
inside the declaration that presents itself as vendor-neutral. The file is generated
(`collection/dialect4/**` is produced by `generate_collection.py --check`), so the fix belongs in
its generator, not in the bytes.

## 18. What is not a limitation, stated to prevent the opposite mistake

Three things this list does **not** claim:

- It does not claim the contract surface is untested. Re-measured 2026-12-23 at `446e1dd`: 1,011 test
  methods are defined across 75 `tests/test_*.py` modules, all 1,011 are cited by name in
  `specification/requirements.md` (0 uncited), and the required consolidated verdict at `715fecd` (run
  51248400925) reports `Ran 1011 tests in 175.579s` then `OK` with zero `##[error]` lines. The figures
  this bullet carried -- 949 defined, 949 cited, `Ran 949 tests` -- were the census before owner decision
  F-6 folded the collection's suites into tests/. The limitation is about *qualification*, not about
  whether the suite runs.
- It does not claim the binding catalog overstates coverage. It does the opposite: the catalog's scope
  field states "Representative worldwide evaluation register; open-ended, not exhaustive", and 73
  `EXECUTABLE_SLICE` labels are narrow by design — each carries exactly one read-only uint32 property or
  event.
- It does not claim conformance, certification or compatibility of any kind. No such claim is made
  anywhere in this repository, and `specification/architecture.md:100` lists universal lossless
  translation, ISO certification and production release among the explicit non-goals.

## Re-deriving the counts on this page

```sh
python -c "import json,collections;d=json.load(open('governance/completion-register.json'));r=d['rows'];
print(len(r), collections.Counter(x['qualification_status'] for x in r))"
python -c "import json,collections;d=json.load(open('governance/completion-register.json'));
print(d['counts']['acceptance_criteria']['documentation_matches_implementation']);
print(d['counts']['evidence_levels'])"
python -c "import json;d=json.load(open('bindings/catalog.json'));print(len(d['entries']));
print(open('bindings/catalog.json',encoding='utf-8').read().count('NOT_ASSESSED_BY_REFERENCE_TOOL'),
      open('bindings/catalog.json',encoding='utf-8').read().count('DEVICE_EXERCISED'))"
grep -n "SOURCE_CONTRACT" oaif/sdk.py
python -c "import json;print(sum(1 for p in __import__('glob').glob('sdk/*/manifest.json')
        if json.load(open(p,encoding='utf-8'))['toolchain']['status']=='GENERATED_NOT_COMPILED'))"
ls tools/native*.py | wc -l && cat tools/native*.py | wc -l && wc -l tests/peers/* | tail -1
python -c "import json,glob;c=[json.load(open(p,encoding='utf-8')) for p in glob.glob('tck/cases/*.json')];
print(len(c), sum(1 for x in c if x['external']))"
python research/third-party-inventory-2026-12-20/build_third_party_inventory.py --snapshot-date 2026-12-20
    # fails: --cache is required and no snapshot is committed
grep -rn "EBNF\|BNF\|production rule" . ; grep -rn "::=" --include="*.py" . ; grep -rn "::=" .
```

Every figure above was read at commit `b2e702d79866ad94709fb7c55e52c2c57d22b25c` (tree `cada58fe`),
560 tracked files. A later revision may disagree; re-run the commands before restating a number from
this page. One is already known to disagree: tracked files are **630** at `446e1dd` (2026-12-23,
`git ls-files | wc -l`), so any figure here that reads "of 560" or "of N tracked" carries a stale
denominator while its numerator still holds.
