# Global SDV coverage register — recorded engineering dispositions (mission section 10)

Status: **recorded dispositions**, authored 2026-12-20 in branch `3.0.0-dispositions`.
Authority read before writing: `governance/missions/oaif-3.0.0-global-sdv-mission.md` sections 1, 3,
9, 10, 15 and 20; the whole of research/global-sdv-coverage-2026-12-18/ (README.md and
coverage-obligations.csv); `specification/core.md` sections 3, 4 and 7; `specification/profiles.md`;
`specification/interoperability.md`; `specification/future-interoperability.md`;
`specification/references.md`; `specification/requirements.md`; `schemas/*.json`;
`bindings/catalog.json`; `governance/release-gates.json`; `governance/register-overlay.json`;
`governance/design-freeze.md`; `oaif/register.py`; and the committed tests/ tree.

This file disposes rows. It does not implement, verify, qualify or approve anything. The completion
register keeps every one of these 80 rows at `implementation_status: NOT_IMPLEMENTED` and
`verification_status: NOT_RUN` — measured, see [Register consequences](#register-and-overlay-consequences).

## 1. What changed in `coverage-obligations.csv`

Only the `status` column of all 80 rows changed. `id`, `domain`, `priority`,
`proposed_disposition`, `title`, `proposed_coverage_obligation`, `acceptance_evidence` and
`related_candidate_requirements` were verified byte-identical to the base revision (command and
output in [§5](#5-machine-checkable-consistency-assertions)).

Before: every row read `PROPOSED_REVIEW_ONLY`. After: every row reads a recorded disposition.

The `proposed_disposition` column is deliberately untouched. It is the 2026-12-18 review's own
proposal, `tests/test_research_coverage_register.py::test_obligation_row_count_matches_the_readme_claim`
counts it against the README's published figures (80 / 20 NEW / 24 EXTEND / 30 MAP / 6 RECONCILE /
44 P0), and those figures are the review's, not mine. Where my recorded disposition differs from the
proposal, [§8](#8-where-i-overrode-the-2026-12-18-proposal) says so row by row.

The research `README.md` in this directory was **not** edited: it is an existing file outside my
writable set, and `tests/test_research_coverage_register.py::test_readme_pre_declares_figures_are_not_current_tree_counts`
pins the literal `Status: PROPOSED / REVIEW ONLY / NON-NORMATIVE` in it. That literal now describes
the review proposal columns, not the `status` column. The integrator must reconcile the two; doing
it means changing that pinned literal in a tests/ file, which I may not touch. This divergence is
reported, not hidden.

## 2. Method

Section 10 asks for seven things per obligation: confirm engineering relevance, map to an existing
requirement where genuinely equivalent, create a new requirement when needed, implement the
capability, establish verification criteria, record actual evidence, resolve duplicates and
conflicts. Four of those seven (implement, verify, record evidence, and any new requirement row)
belong to files this branch may not write — `specification/requirements.md`, `specification/core.md`,
`oaif/*`, `tests/*` are single-writer. So this document delivers the disposition plus the verification
criteria and the exact reason a capability could not be recorded as evidenced, and hands the
implementation obligations to the register as remaining dependencies.

Relevance was judged against what the row's **own** `acceptance_evidence` demands, because that is
what the register publishes as `acceptance_criteria`, not against the row's title. Three measurements
of this repository decided most cases:

1. `specification/references.md:3` — "No full-text licensed standard is reproduced and no conformance
   or legal clearance is asserted", plus its rule that a version-bearing binding record must carry a
   `rights` entry pinning the edition. The repository holds URLs, not standards.
2. `bindings/catalog.json` — 103 entries, 73 `EXECUTABLE_SLICE` whose every profile name carries
   `u32` (one uint32 member), 30 `PLANNED_NOT_TESTED`, `evidence_basis` = 70 `HOST_BINDING_ONLY` /
   30 `NO_SLICE_RECORDED` / 3 `ABSENCE_REFUTED`, **all 103** `qualification_state:
   NOT_ASSESSED_BY_REFERENCE_TOOL`. The catalog is a technology inventory: its record shape has **no
   `rights` field at all** (measured keys: `id, name, layer, regions, reference, state,
   evidence_basis, profile, profile_version, scope, qualification, qualification_state,
   exercise_kind`). Rights belong on a binding record, and the tree contains exactly one
   (`examples/temperature.binding.json`), which is a deliberately negative example.
3. `governance/release-gates.json` (values below are the leaves of its `gates` object) —
   `normative_admission: NOT_APPROVED`,
   `rights_clearance: NOT_RECORDED`, `independent_review: NOT_RUN`,
   `independent_implementations: NOT_RUN`, `external_binding_qualification: NOT_RUN`,
   `hardware_and_runtime_qualification: NOT_RUN`, `release_authorization: NOT_GRANTED`,
   `global_binding_completion: BLOCKED`.

Together these mean: a row whose substance is *a mapping onto an external system* cannot be scoped
here (the document is absent), and a row whose evidence is *a measurement or an independent act*
cannot be closed here (the hardware, the second organisation or the approval is absent). Mission
section 1 forbids manufacturing completion in exactly those cases, and section 3's list of what does
not count as finished ("a schema exists", "a README describes it", "a catalog contains its name",
"a fixture returns a value", "a protocol has been exercised using only a single uint32 value")
forbids reading this repository's own artifacts as evidence of an external result.

## 3. Disposition vocabulary

`status` = `RECORDED_<base>` optionally followed by `[tag;tag]`.

| Base token | Meaning (mission section 10) |
|---|---|
| `RECORDED_MAPPED_TO_EXISTING` | Relevance confirmed, and the requirement rows named in `related_candidate_requirements` genuinely already carry the obligation. No requirement change needed. |
| `RECORDED_REFINE_EXISTING` | Relevance confirmed; the named rows are the correct anchor but their text and their `specification/core.md` §7 clause do not yet state what the obligation asks. A requirement change is needed. |
| `RECORDED_NEW_REQUIREMENT` | Relevance confirmed; no current `OAIF2-nnn` row carries the subject, so a new requirement is needed. A named anchor may still appear in the CSV as the nearest trace lead, which is what the README calls these links. |
| `RECORDED_DEFERRED_NEEDS_EVIDENCE` | Relevance confirmed, but the obligation as written cannot be disposed as accepted from this tree: its substance or its stated evidence requires an artifact, a right, a device or an independent act this repository does not possess. The bracket names what. Retained, never deleted (section 10). |
| `RECORDED_REJECTED_JUSTIFIED` | Not adopted as an OAIF obligation, with the technical justification in [§7](#7-the-one-rejected-row). Retained, never deleted (section 10). |

Bracket tags on `RECORDED_DEFERRED_NEEDS_EVIDENCE`, `RECORDED_REFINE_EXISTING` and
`RECORDED_NEW_REQUIREMENT` are the mission section 20 external-blocker vocabulary, verbatim
(`oaif/register.py:82` `BLOCKERS`), so the integrator can lift them into
`governance/register-overlay.json` `external_blockers` without inventing a mapping:

- `EXTERNAL_SPECIFICATION_REQUIRED` — the exact edition/content of an external specification,
  catalog, signal list or interface definition is needed and is not in this tree.
- `LICENSING_AUTHORIZATION_REQUIRED` — a recorded rights/licensing determination is absent. **This
  token does not assert that a fee or a permission is needed**; it asserts that this repository has
  not assessed it (measured: the tree holds exactly one binding record, and it carries no `rights`
  entry; the 103 catalog entries have no `rights` field in their record shape; `rights_clearance:
  NOT_RECORDED`), which is what `specification/references.md` demands before an edition may be
  reproduced or a correspondence claimed.
- `PHYSICAL_HARDWARE_REQUIRED` — silicon, a bus, a device, a target or a rig is needed.
- `INDEPENDENT_ASSESSMENT_REQUIRED` — a second organisation must review, implement or approve.
- `OEM_OR_SUPPLIER_ACCESS_REQUIRED` — another party's repository, artifact or authorized interface
  description is needed.

Bracket tags on `RECORDED_REJECTED_JUSTIFIED` are rejection reasons from this file's own three-value
set: `DUPLICATES_EXISTING_REQUIREMENT`, `NOT_EXPRESSIBLE_IN_IDL`, `OUTSIDE_INTERFACE_SCOPE`.

Structural rules I imposed on myself, each machine-checked in [§5](#5-machine-checkable-consistency-assertions):

- R1 `RECORDED_MAPPED_TO_EXISTING` carries **no** bracket. Claiming an existing requirement already
  carries an obligation while admitting its evidence is unreachable would be a contradiction.
- R2 every `RECORDED_DEFERRED_NEEDS_EVIDENCE` carries at least one section 20 blocker token.
- R3 `RECORDED_MAPPED_TO_EXISTING` and `RECORDED_REFINE_EXISTING` are never applied to a row whose
  `related_candidate_requirements` is `UNMAPPED`; both tokens assert something about the named rows.
- R4 no row was left at `PROPOSED_REVIEW_ONLY`; the count of moved rows equals 80.

An empty bracket (`RECORDED_REFINE_EXISTING` / `RECORDED_NEW_REQUIREMENT` with no tag) is a positive
statement: everything needed to close that row is inside this repository, and the only thing
outstanding is our own writing, implementation and testing. 33 rows read that way.

## 4. Measured counts

Counts are produced from the CSV that this directory now carries, not from memory.

```
$ python - <<'PY'
import csv, collections
P = "research/global-sdv-coverage-2026-12-18/coverage-obligations.csv"
rows = list(csv.DictReader(open(P, newline="", encoding="utf-8")))
print("rows:", len(rows))
print("\n# base token -> count")
for k, v in sorted(collections.Counter(r["status"].split("[")[0] for r in rows).items()):
    print(f"{v:>3}  {k}")
print("\n# tag census inside brackets")
for k, v in sorted(collections.Counter(t for r in rows if "[" in r["status"]
                  for t in r["status"].split("[", 1)[1][:-1].split(";")).items(), key=lambda x: (-x[1], x[0])):
    print(f"{v:>3}  {k}")
PY
rows: 80

# base token -> count
 22  RECORDED_DEFERRED_NEEDS_EVIDENCE
  5  RECORDED_MAPPED_TO_EXISTING
 21  RECORDED_NEW_REQUIREMENT
 31  RECORDED_REFINE_EXISTING
  1  RECORDED_REJECTED_JUSTIFIED

# tag census inside brackets
 34  EXTERNAL_SPECIFICATION_REQUIRED
 14  INDEPENDENT_ASSESSMENT_REQUIRED
 13  LICENSING_AUTHORIZATION_REQUIRED
  7  PHYSICAL_HARDWARE_REQUIRED
  3  OEM_OR_SUPPLIER_ACCESS_REQUIRED
  1  DUPLICATES_EXISTING_REQUIREMENT
  1  NOT_EXPRESSIBLE_IN_IDL
```

22 + 5 + 21 + 31 + 1 = 80, and every row has exactly one base token.

The 21 distinct full `status` values, verbatim:

```
$ python - <<'PY'
import csv, collections
P = "research/global-sdv-coverage-2026-12-18/coverage-obligations.csv"
for k, v in sorted(collections.Counter(r["status"] for r in
        csv.DictReader(open(P, newline="", encoding="utf-8"))).items()):
    print(f"{v:>3}  {k}")
PY
  4  RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]
  1  RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED;PHYSICAL_HARDWARE_REQUIRED]
 10  RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]
  2  RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;OEM_OR_SUPPLIER_ACCESS_REQUIRED]
  1  RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;PHYSICAL_HARDWARE_REQUIRED]
  3  RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED]
  1  RECORDED_DEFERRED_NEEDS_EVIDENCE[OEM_OR_SUPPLIER_ACCESS_REQUIRED]
  5  RECORDED_MAPPED_TO_EXISTING
 14  RECORDED_NEW_REQUIREMENT
  1  RECORDED_NEW_REQUIREMENT[EXTERNAL_SPECIFICATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]
  3  RECORDED_NEW_REQUIREMENT[EXTERNAL_SPECIFICATION_REQUIRED]
  3  RECORDED_NEW_REQUIREMENT[INDEPENDENT_ASSESSMENT_REQUIRED]
 14  RECORDED_REFINE_EXISTING
  1  RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]
  1  RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]
  1  RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]
  6  RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED]
  3  RECORDED_REFINE_EXISTING[INDEPENDENT_ASSESSMENT_REQUIRED]
  1  RECORDED_REFINE_EXISTING[PHYSICAL_HARDWARE_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]
  4  RECORDED_REFINE_EXISTING[PHYSICAL_HARDWARE_REQUIRED]
  1  RECORDED_REJECTED_JUSTIFIED[DUPLICATES_EXISTING_REQUIREMENT;NOT_EXPRESSIBLE_IN_IDL]
```

Cross-tabulations of the same file:

```
$ python - <<'PY'
import csv, collections
P = "research/global-sdv-coverage-2026-12-18/coverage-obligations.csv"
rows = list(csv.DictReader(open(P, newline="", encoding="utf-8")))
print(collections.Counter((r["status"].split("[")[0], r["priority"]) for r in rows))
print(collections.Counter((r["status"].split("[")[0], r["proposed_disposition"]) for r in rows))
print(collections.Counter(r["status"].split("[")[0] for r in rows
      if r["related_candidate_requirements"].strip() == "UNMAPPED"))
PY
{('RECORDED_REFINE_EXISTING','P0'):24, ('RECORDED_DEFERRED_NEEDS_EVIDENCE','P1'):15,
 ('RECORDED_NEW_REQUIREMENT','P1'):11, ('RECORDED_NEW_REQUIREMENT','P0'):10,
 ('RECORDED_REFINE_EXISTING','P1'):7, ('RECORDED_DEFERRED_NEEDS_EVIDENCE','P0'):6,
 ('RECORDED_MAPPED_TO_EXISTING','P0'):4, ('RECORDED_MAPPED_TO_EXISTING','P1'):1,
 ('RECORDED_REJECTED_JUSTIFIED','P1'):1, ('RECORDED_DEFERRED_NEEDS_EVIDENCE','P2'):1}
{('RECORDED_REFINE_EXISTING','EXTEND'):15, ('RECORDED_REFINE_EXISTING','MAP'):6,
 ('RECORDED_REFINE_EXISTING','NEW'):4, ('RECORDED_REFINE_EXISTING','RECONCILE'):6,
 ('RECORDED_DEFERRED_NEEDS_EVIDENCE','MAP'):19, ('RECORDED_DEFERRED_NEEDS_EVIDENCE','EXTEND'):2,
 ('RECORDED_DEFERRED_NEEDS_EVIDENCE','NEW'):1, ('RECORDED_NEW_REQUIREMENT','NEW'):14,
 ('RECORDED_NEW_REQUIREMENT','EXTEND'):4, ('RECORDED_NEW_REQUIREMENT','MAP'):3,
 ('RECORDED_MAPPED_TO_EXISTING','EXTEND'):3, ('RECORDED_MAPPED_TO_EXISTING','MAP'):1,
 ('RECORDED_MAPPED_TO_EXISTING','NEW'):1, ('RECORDED_REJECTED_JUSTIFIED','MAP'):1}
{'RECORDED_DEFERRED_NEEDS_EVIDENCE':16, 'RECORDED_NEW_REQUIREMENT':19, 'RECORDED_REJECTED_JUSTIFIED':1}
```

The third block confirms R3 mechanically: of the 36 `UNMAPPED` rows — the count the README
publishes — 16 are deferred, 19 need a new requirement and 1 is rejected; none is claimed as
already mapped or as a refinement of a row that does not exist.

Rows whose bracket is empty (everything needed is in this repository):

```
GSDV-02, GSDV-07, GSDV-08, GSDV-09, GSDV-10, GSDV-12, GSDV-13, GSDV-14, GSDV-15, GSDV-17,
GSDV-20, GSDV-25, GSDV-26, GSDV-30, GSDV-39, GSDV-42, GSDV-43, GSDV-44, GSDV-46, GSDV-49,
GSDV-52, GSDV-60, GSDV-62, GSDV-63, GSDV-64, GSDV-68, GSDV-72, GSDV-73, GSDV-74, GSDV-76,
GSDV-77, GSDV-78, GSDV-80
```

## 5. Machine-checkable consistency assertions

These are data assertions on this directory's own files. They are deliberately **not** a tests/
module: tests/ is single-writer, and adding one here would also move the register's derived
test census and break `tests/test_traceability.py`'s citation rule for a file nobody owns yet.

- **A1** — `coverage-obligations.csv` has exactly 80 data rows and no row still reads
  `PROPOSED_REVIEW_ONLY`.
- **A2** — every `status` value begins `RECORDED_` and its base token is one of the five in §3.
- **A3** — base-token counts equal the numbers in §4: DEFERRED 22, MAPPED 5, NEW 21, REFINE 31,
  REJECTED 1, summing to 80.
- **A4** — R1–R4 hold: no `RECORDED_MAPPED_TO_EXISTING` row contains `[`; every
  `RECORDED_DEFERRED_NEEDS_EVIDENCE` row contains at least one of the five section 20 tokens; every
  `RECORDED_REJECTED_JUSTIFIED` row contains only rejection codes; no `UNMAPPED` row is disposed
  `RECORDED_MAPPED_TO_EXISTING` or `RECORDED_REFINE_EXISTING`.
- **A5** — the tag census equals the §4 list (34 / 14 / 13 / 7 / 3 / 1 / 1).
- **A6** — `id`, `domain`, `priority`, `proposed_disposition`, `title`,
  `proposed_coverage_obligation`, `acceptance_evidence` and `related_candidate_requirements` are
  unchanged against the base revision, and `id` order is unchanged.
- **A7** — the file is LF-only, 81 lines including the header, quoted on every field, and parses
  with `csv.DictReader`.

Verification run in this worktree:

```
$ python - <<'PY'
import csv, collections, subprocess
P = "research/global-sdv-coverage-2026-12-18/coverage-obligations.csv"
rows = list(csv.DictReader(open(P, newline="", encoding="utf-8")))
BASES = {"RECORDED_MAPPED_TO_EXISTING","RECORDED_REFINE_EXISTING","RECORDED_NEW_REQUIREMENT",
         "RECORDED_DEFERRED_NEEDS_EVIDENCE","RECORDED_REJECTED_JUSTIFIED"}
BLOCK = {"EXTERNAL_SPECIFICATION_REQUIRED","LICENSING_AUTHORIZATION_REQUIRED",
         "PHYSICAL_HARDWARE_REQUIRED","INDEPENDENT_ASSESSMENT_REQUIRED",
         "OEM_OR_SUPPLIER_ACCESS_REQUIRED"}
REJ = {"DUPLICATES_EXISTING_REQUIREMENT","NOT_EXPRESSIBLE_IN_IDL","OUTSIDE_INTERFACE_SCOPE"}
c = collections.Counter(r["status"].split("[")[0] for r in rows)
print("A1", len(rows) == 80, sum(1 for r in rows if "PROPOSED" in r["status"]) == 0)
print("A2", all(r["status"].split("[")[0] in BASES for r in rows))
print("A3", dict(c) == {"RECORDED_DEFERRED_NEEDS_EVIDENCE":22,"RECORDED_MAPPED_TO_EXISTING":5,
                        "RECORDED_NEW_REQUIREMENT":21,"RECORDED_REFINE_EXISTING":31,
                        "RECORDED_REJECTED_JUSTIFIED":1})
def tags(r):
    s = r["status"]
    return set(s.split("[",1)[1][:-1].split(";")) if "[" in s else set()
a4 = all(not tags(r) for r in rows if r["status"].startswith("RECORDED_MAPPED")) and \
     all(tags(r) and tags(r) <= BLOCK for r in rows if r["status"].startswith("RECORDED_DEFERRED")) and \
     all(tags(r) and tags(r) <= REJ for r in rows if r["status"].startswith("RECORDED_REJECTED")) and \
     all(r["related_candidate_requirements"].strip() != "UNMAPPED" for r in rows
         if r["status"].split("[")[0] in ("RECORDED_MAPPED_TO_EXISTING","RECORDED_REFINE_EXISTING"))
print("A4", a4)
print("A5", collections.Counter(t for r in rows for t in tags(r)) ==
      collections.Counter({"EXTERNAL_SPECIFICATION_REQUIRED":34,"INDEPENDENT_ASSESSMENT_REQUIRED":14,
                           "LICENSING_AUTHORIZATION_REQUIRED":13,"PHYSICAL_HARDWARE_REQUIRED":7,
                           "OEM_OR_SUPPLIER_ACCESS_REQUIRED":3,"DUPLICATES_EXISTING_REQUIREMENT":1,
                           "NOT_EXPRESSIBLE_IN_IDL":1}))
old = list(csv.DictReader(subprocess.run(["git","show","HEAD:"+P],capture_output=True,text=True,
        encoding="utf-8").stdout.splitlines()))
cols = [k for k in old[0] if k != "status"]
print("A6", [o["id"] for o in old] == [n["id"] for n in rows],
      all(o[k] == n[k] for o, n in zip(old, rows) for k in cols))
raw = open(P, "rb").read()
print("A7", b"\r\n" not in raw, raw.count(b"\n") == 81, raw.endswith(b"\n"),
      all(l.startswith(b'"') for l in raw.split(b"\n") if l))
PY
A1 True True
A2 True
A3 True
A4 True
A5 True
A6 True True
A7 True True True True
```

Refusal direction — the assertions were mutation-tested, not merely asserted. Each mutation below was
applied to an in-memory copy of the CSV (the file on disk was never touched by these runs), and the
expected failure was observed:

```
$ python - <<'PY'
# same A1/A3/A4/A5/A6 predicates as above, evaluated on mutated in-memory copies
print("pristine            :", A1, A3, A4, A5, A6)      # all True
m = [dict(r) for r in rows]; m[0]["status"] = "PROPOSED_REVIEW_ONLY"
print("revert GSDV-01      :", A1(m), A3(m), A5(m))      # False False False
m = [dict(r) for r in rows]
for r in m:
    if r["id"] == "GSDV-68": r["status"] += "[EXTERNAL_SPECIFICATION_REQUIRED]"
print("bracket on MAPPED   :", A4(m), A5(m))              # False False
m = [dict(r) for r in rows]
for r in m:
    if r["id"] == "GSDV-26": r["status"] = "RECORDED_REFINE_EXISTING"   # GSDV-26 is UNMAPPED
print("REFINE on UNMAPPED  :", A4(m))                     # False
m = [dict(r) for r in rows]
for r in m:
    if r["id"] == "GSDV-05": r["domain"] = "invented-domain"
print("domain edited       :", A6(rows, m))               # False
PY
pristine            : True True True True True
revert GSDV-01      : False False False
bracket on MAPPED   : False False
REFINE on UNMAPPED  : False
domain edited       : False
```

So every assertion has a demonstrated failure mode, including the two that guard against exactly the
mistake this task invites: dressing a row up as mapped (bracket test) and crediting a refinement to a
requirement that does not exist (`UNMAPPED` test).

The `UNMAPPED` clause did bite during the rewrite itself, before the file was written: an early draft
disposed GSDV-17 as `RECORDED_REFINE_EXISTING` on an anchor that could not carry the obligation, and
GSDV-26 and others were drafted as refinements although they have no `related_candidate_requirements`
at all. Those drafts were rejected against the `specification/requirements.md` text before the CSV was
rewritten, which is why the file went out in one pass. The first pass of the rewriting script then
aborted on its own token-sorting step (`ValueError: list.index`: the two rejection-reason codes are
not section 20 blocker names), the CSV was left untouched and re-verified against the base digest, and
the corrected script produced the file that [§4](#4-measured-counts) counts.

```
$ git show HEAD:research/global-sdv-coverage-2026-12-18/coverage-obligations.csv | sha256sum
fbd72dcb319f1feb632d3320d4672ce0e6764eacdce681193906f46dfb3c6b21  -
$ sha256sum research/global-sdv-coverage-2026-12-18/coverage-obligations.csv
32bcd1bc2901114ee4318c722541e730ee4103b22c28ca958b07b66f85c53859  *research/global-sdv-coverage-2026-12-18/coverage-obligations.csv
$ git diff --numstat -- research/global-sdv-coverage-2026-12-18/coverage-obligations.csv
80      80      research/global-sdv-coverage-2026-12-18/coverage-obligations.csv
```

A6 is what the 80/80 numstat cannot say alone: 80 changed lines proves the shape, the column
comparison proves only the `status` column changed. The predicates named in the mutation block are the
A1–A6 checks defined above, applied to the mutated copy.

## 6. Group reasoning, then the row record

Where the reasoning is genuinely identical it is stated once here and the member rows are named; the
table in [§9](#9-per-row-record) repeats it per row with that row's own citation and its own
missing artifact. No row is disposed only by group membership — each cites a file in this tree.

**Group D1 — external vocabulary the repository does not hold (15 rows: GSDV-18, 29, 31, 34, 35,
36, 38, 40, 53, 54, 55, 56, 57, 59, 71; plus GSDV-04 for a registry rather than a catalog).** The
verb of the obligation is *map*, *evaluate* or *assess* a named outside system (VSS/VISS/VHAL,
COVESA/KUKSA, SAE J1939/FMS/ISO 11783, ISO 15118/IEC 61851/OCPP, ISO 14229/ISO 13400/ASAM ODX-SOVD,
ASAM OSI, ASAM XIL, AUTOSAR ARXML/OMG ReqIF/SysML v2, ETSI ITS/SAE J2735, automotive data-space
contracts, UCUM). None of those documents is in this tree, and the tree says so about itself:
`specification/references.md:3` ("No full-text licensed standard is reproduced"), and for the two
in-tree touches of ASAM material, `specification/requirements.md` OAIF2-065 and OAIF2-055 record
"repository-authored schema compiled ... so no ASAM conformance" and "repository-authored document
only, so no vendor diagnostic database, ASAM conformance". A mapping cannot be scoped, let alone
tested, against content the repository has never read; and the row's own acceptance wording often
says so ("authorized simulator and exact standard editions", "Validate authorized simulated frame
mapping"). Disposition: `RECORDED_DEFERRED_NEEDS_EVIDENCE`, bracket = the missing document, plus
`LICENSING_AUTHORIZATION_REQUIRED` wherever the named document is a paid or access-restricted
ISO/SAE/ASAM/AUTOSAR edition rather than an openly published one. GSDV-04 is in this group for the
same structural reason with a different artifact: `specification/core.md` §3 states "No unit registry
is admitted by the OAIF 4.0.0 candidate; UCUM is named as a candidate authority for a future
admitted registry, and its edition and code set are not pinned here", and continues in the same
sentence that the phrase "where representable" states no obligation because "representability is not
decidable from the core".

**Group D2 — external evidence, not an external document (6 rows: GSDV-19, 32, 48, 61, 69, 79, plus
the hardware clause of GSDV-57 which is counted in D1).** The semantics could in principle be
written; the *proof the row asks
for* cannot be produced here. GSDV-19 "measure declared latency/jitter bounds in representative test
setup" with no switch and no qualified link (OAIF2-059's own wording). GSDV-32 "manufacturer
extensions". GSDV-48 "Trace applicable ISO 21448 requirements". GSDV-61 "trace from approved
software artifact" while `governance/release-gates.json` records `release_authorization:
NOT_GRANTED`. GSDV-69 "Run synchronized exact-revision consumer tests" against repositories not in
this tree. GSDV-79 "Independent review of selected standard mappings". Disposition: deferred, with
the token naming the missing act.

**Group N1 — topology, supervision and product structure with no carrier at all (the 14
unbracketed `RECORDED_NEW_REQUIREMENT` rows: GSDV-20, 26, 30, 42, 44, 46, 52, 60, 62, 63, 64, 72, 77,
78).** Measured absence, from
`grep -ril "<term>" oaif/*.py schemas/*.json specification/*.md`: `watchdog` ABSENT,
`power.domain` ABSENT, `trailer` ABSENT, `duty.cycle` ABSENT, `covariance` ABSENT,
`handedness` ABSENT, `consent` ABSENT, `jurisdiction` ABSENT. Each of these rows asks OAIF to
*declare* something its own vocabulary does not have, and each row's evidence is a repository-local
simulation or refusal test. Disposition: `RECORDED_NEW_REQUIREMENT` with no bracket — writable now,
by us, without any outside artifact. The 7 bracketed `RECORDED_NEW_REQUIREMENT` rows (GSDV-05, 23,
33, 37, 51, 65, 70) share the same "no carrier exists" reasoning but add a second, external half:
a frame-convention authority, an assessor, a battery/ODD/regulation catalogue, an independent
consumer.

**Group R1 — the core semantic rows the candidate already half-states (all 31
`RECORDED_REFINE_EXISTING` rows).** These are largely the `EXTEND` /
`RECONCILE` proposals over `oaif/contract.py`, `oaif/value.py`, `oaif/wire.py`,
`schemas/interface.schema.json` and `specification/core.md` §§3–4. The anchor requirement is right
and the semantics are partly there; what is missing is a field, an enum member or a clause. 14 of
them need nothing outside the repository (GSDV-02, 07, 08, 09, 10, 12, 13, 14, 15, 25, 39, 43, 49,
76); the other 17 carry a bracket because the row's own evidence reaches outside it — drift
measurement for GSDV-06, an independently built numeric representation for GSDV-03, format editions
for GSDV-11 and GSDV-16, target hardware for GSDV-21, 24, 28, 66, an assessor for GSDV-03, 67, 75.

**Group M1 — obligations this repository already discharges as a rule (5 rows: GSDV-17, 68, 73, 74,
80).** Discussed individually in §9. Each is mapped to a requirement whose clause states the
obligation *and* to a committed test that shows the corresponding refusal firing, which is what
lets R1 (no bracket) be honest.

## 7. The one rejected row

**GSDV-27 (hardware / P1 / proposed MAP) — `RECORDED_REJECTED_JUSTIFIED[DUPLICATES_EXISTING_REQUIREMENT;NOT_EXPRESSIBLE_IN_IDL]`**
"Device abstraction :: Map GPIO, ADC/DAC, PWM, timers, serial, SPI, I2C, DMA and sensor interfaces
via capability contracts; no driver requirement in core."

Technical justification, in the three parts the rejection tags name:

1. *It duplicates what is already normative.* "Report unsupported channels" and "no driver
   requirement in core" are already requirements with evidence: `specification/requirements.md`
   OAIF2-034 "Explicit member availability and blocked required mapping disposition", OAIF2-028
   "No mandatory runtime, cloud, vendor or AI" (`tests/test_contract.py::test_no_mandatory_runtime_dependencies`),
   OAIF2-036's catalog of implemented slices versus untested targets, and
   `specification/interoperability.md:11`, where a mapping member with no target is `unsupported`
   and the checker reports `REQUIRED_MAPPING_BLOCKED`. Accepting GSDV-27 would create a second
   obligation for a rule the register already carries, which section 10 explicitly asks me to
   resolve as a duplicate rather than add.
2. *The remainder is not expressible in an interface description language.* What makes a PWM output
   valid is duty-cycle range, polarity, dead time and clock derivation on a specific part; what
   makes an ADC reading valid is input range, reference and sampling time. `specification/profiles.md`
   closes this door already: facet values "are requirements or provider-declared constraints, not
   evidence of actual capability", and "Limits do not imply scheduling or memory guarantees without
   target evidence". A declaration cannot make a peripheral correct; only the driver and the
   silicon can, and the row itself forbids putting a driver in scope.
3. *The evidence it demands is unobtainable here, and the artifact it needs is unredistributable.*
   Measured: `bindings/catalog.json` has **no** GPIO/SPI/I2C/ADC/PWM/DMA/UART target at all (the
   scan is reproduced in [§10](#10-measurements-this-file-relies-on)), and per-peripheral behaviour
   lives in vendor datasheets which `specification/references.md` says are not reproduced and whose
   rights position is unassessed.

The row is kept, with this reason, exactly as section 10 requires ("provide a substantive technical
justification instead of deleting it to improve completion statistics"). What would change the
decision: a named, rights-cleared peripheral interface with a real target, admitted as a catalog
technology target under OAIF2-036 first — at which point the obligation belongs to a target row, not
to the coverage register. No other row was rejected. Rejecting a row is a claim that OAIF will not
carry the subject, and for 79 of 80 rows that claim is not supported: they are all engineering-relevant.

## 8. Where I overrode the 2026-12-18 proposal

`proposed_disposition` was a proposal about *what kind of work* the row implies; my base token is a
*recorded decision*. They are different axes and disagree often. Measured full crosstab, ids
abbreviated (from the same CSV):

| proposed \ recorded | MAPPED | REFINE | NEW | DEFERRED | REJECTED | total |
|---|---|---|---|---|---|---|
| MAP (30) | 17 | 11, 16, 22, 41, 45, 50 | 33, 37, 65 | 18, 19, 29, 31, 32, 34, 35, 36, 38, 40, 48, 53, 54, 55, 56, 57, 59, 61, 71 | 27 | 30 |
| EXTEND (24) | 68, 73, 80 | 01, 07, 08, 13, 14, 15, 21, 24, 25, 28, 43, 58, 67, 75, 76 | 30, 42, 44, 52 | 04, 69 | — | 24 |
| NEW (20) | 74 | 39, 47, 49, 66 | 05, 20, 23, 26, 46, 51, 60, 62, 63, 64, 70, 72, 77, 78 | 79 | — | 20 |
| RECONCILE (6) | — | 02, 03, 06, 09, 10, 12 | — | — | — | 6 |
| **total** | **5** | **31** | **21** | **22** | **1** | **80** |

The rows where that is a substantive change of mind, not a re-labelling:

- **19 of the 30 proposed mappings were deferred.** The proposal assumed the mapping is performable;
  this repository holds none of the documents being mapped to, so no mapping can be accepted as an
  obligation until the edition, its access and its rights position are on file.
- **GSDV-27 became `RECORDED_REJECTED_JUSTIFIED`** (§7).
- **GSDV-17, 68, 73, 74, 80 became `RECORDED_MAPPED_TO_EXISTING`**, because their substance is already
  a stated rule with a refusal test in this tree — including GSDV-74, which the review proposed as a
  new obligation while `oaif/register.py` already refuses exactly the promotion it asks to legislate.
- **GSDV-48 was proposed `MAP` and is deferred, not mapped** (no ISO 21448 edition, and the validation
  is independent by the row's own wording). **GSDV-79 was proposed `NEW` and is deferred** for the same
  two reasons. **GSDV-04 was proposed `EXTEND` and is deferred**: there is nothing to extend while
  `specification/core.md` §3 declines to admit a registry at all.
- **GSDV-30, 42, 44, 52 were proposed `EXTEND` and became `RECORDED_NEW_REQUIREMENT`**, and **GSDV-33,
  37, 65 were proposed `MAP` likewise**: extending an existing clause was not available because the
  subject has no clause to extend — measured in §10 for `power.domain`, `watchdog`, `consent`,
  `jurisdiction` and the missing topology vocabulary.
- **GSDV-39, 47, 49, 66 were proposed `NEW` and became `RECORDED_REFINE_EXISTING`**: the facet fields
  already exist (`ai.*`, `safety.*`, `trust.*`, the `embedded` profile plus OAIF2-012), so the right
  action is a clause edit on the nearest anchor, not a fresh requirement.
- **All 6 `RECONCILE` rows became `RECORDED_REFINE_EXISTING`.** Each names two requirement rows
  whose classes overlap (GSDV-02 types vs 006/007, GSDV-03 numerics vs 008, GSDV-06 clock vs timing,
  GSDV-09 outcome vs 014, GSDV-10 versioning vs 026/005, GSDV-12 lifecycle vs 009/010); the
  reconciliation is a clause edit, not a new obligation, and no row was found to be an outright
  duplicate of another *coverage* row.

## 9. Per-row record

Reading: **Basis examined** is the in-tree evidence the decision rests on; **What would change it**
is the concrete act that would move the row. All 80 rows, none omitted.

| Row | Recorded disposition | Basis examined (in this tree) | What would change it |
|---|---|---|---|
| GSDV-01 Canonical semantic IR | `RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED]` | OAIF2-001 (one implementation-independent contract model), OAIF2-003 (deterministic canonical JSON + digest); `oaif/contract.py`, `oaif/value.py`, `oaif/digest_index.py` unify type/member/outcome/facet identity with revision and digest. Not unified: quantity identity — `specification/core.md` §3 makes `unit` opaque lexical with "no dimension, no alias and no conversion" | A quantity-identity decision (see GSDV-04), plus one IR digest pinned across two generated bindings |
| GSDV-02 Portable primitive/composite types | `RECORDED_REFINE_EXISTING` | OAIF2-006 (closed core type system, unresolved/cyclic refusal, external formats pinned), OAIF2-007 (bounded structures, enum/union, nullable/optional) with `test_vb_nullable_optional_are_distinct_in_closed_records`, `test_vb_fabricated_structural_members_are_refused`; UTF-8 normalization exists for canonical bytes (`test_canonical_sorting_and_utf8`) | A clause adding per-profile length limits and a stated unknown-enum-member policy; boundary vectors per profile |
| GSDV-03 Numerical semantics | `RECORDED_REFINE_EXISTING[INDEPENDENT_ASSESSMENT_REQUIRED]` | OAIF2-008 (exact numeric limits, no silent precision loss) with `test_vb_integer_primitive_domain_edges`, `test_vb_float_widths_signed_zero_and_nonfinite`; `specification/core.md` §3 resolves float endpoint rounding in-spec and forbids silent decimal/rational conversion | Golden/property vectors run against a representation built by someone else; this tree's second programs are repository-authored (`tests/peers`, `test_idc_independent_encoder_matches_the_committed_records`) |
| GSDV-04 Quantity/dimensional system | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]` | `specification/core.md` §3: "No unit registry is admitted by the OAIF 4.0.0 candidate; UCUM is named as a candidate authority for a future admitted registry, and its edition and code set are not pinned here"; `schemas/interface.schema.json#/$defs/unit` is a lexical check only; dimensional reasoning is delegated to `required_extensions` | Pinning a named registry edition and rights position in `specification/references.md`, then a refusal test for equal-dimension conversions is writable |
| GSDV-05 Coordinate/orientation semantics | `RECORDED_NEW_REQUIREMENT[EXTERNAL_SPECIFICATION_REQUIRED]` | `schemas/interface.schema.json` robotics facet declares frames, reference_frame, convention and time_semantics (the last two as free text); OAIF2-022; `specification/profiles.md`: "Unit conversions, transforms, calibration, uncertainty and physical safety require domain evidence". Measured absent: handedness, axis order, rotation representation, covariance | A requirement stating which frame attributes are mandatory and machine-checkable; an external frame-convention authority for any transform claim; physical evidence for covariance validity |
| GSDV-06 Clock domains and timestamps | `RECORDED_REFINE_EXISTING[PHYSICAL_HARDWARE_REQUIRED]` | timing facet clock is `{id, kind ∈ monotonic|utc|simulation|external}`; `specification/profiles.md` "A clock synchronization uncertainty must be accounted for"; composition rule "One clock identifier names one clock domain" and "Timestamps from distinct clock domains are not comparable without a declared remapping". No epoch, resolution, uncertainty or holdover field | Adding those fields locally; the row's restart/drift/holdover/wrap evidence needs a real clock source |
| GSDV-07 Continuity and ordering | `RECORDED_REFINE_EXISTING` | OAIF2-009 (property/operation/action/event/stream), OAIF2-010, delivery facet reliability/ordering/history/overflow/deduplication | A declared gap/duplicate indicator and a resynchronisation rule; restart, gap, duplicate and out-of-order vectors per profile |
| GSDV-08 Identity and topology | `RECORDED_REFINE_EXISTING` | OAIF2-005 stable domain identity and independent contract/version dialect with `test_identity_newline_and_compare_type_distinction`, `test_authority_is_declared_exactly_once`; `#/$defs/name` id rules. No vehicle/ECU/zone/channel/sensor/ephemeral scope vocabulary | A clause enumerating identity scopes and their namespace/privacy rules; collision, replacement and expiry scenarios are local |
| GSDV-09 Outcome taxonomy | `RECORDED_REFINE_EXISTING` | `#/$defs/outcome` is a closed 12-value enum (accepted, succeeded, rejected, failed, cancelled, timeout, unavailable, invalid, unauthorized, stale, unsupported, conflict); `specification/core.md` §4 separates acceptance phase from terminal outcome; OAIF2-014 | Adding the delivery-phase and degraded-operation categories the enum lacks, with invariants and per-class state/output checks |
| GSDV-10 Compatibility and evolution | `RECORDED_REFINE_EXISTING` | OAIF2-026 explicit conservative change classification ("stronger directional proof pending"), OAIF2-037 exact single-member wire pin; `test_comparison` | Splitting one conservative class into declared semantic/source/ABI/wire/timing/behavioural axes plus migration and deprecation vocabulary; mixed-version matrix is our own pair of artifacts |
| GSDV-11 Wire representations | `RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED]` | `oaif/wire.py` PROFILES (json_u32/RFC 8259, cbor_u32/RFC 8949, websocket_json_u32/RFC 6455), `schemas/wire-plan.schema.json` slice bounds and a width-basis partition that refuses an unlisted or doubly-declared profile; OAIF2-037; OAIF2-032 external artifact identity/media type/bounds | Exact protobuf/CDR/Avro editions on file, and unknown-field plus canonicalization vectors for each admitted representation |
| GSDV-12 Service lifecycle | `RECORDED_REFINE_EXISTING` | OAIF2-009/010/014, state facet (states, transitions, persistence, recovery), outcome enum; composition refuses contradictions rather than resolving them | A declared-vs-effective-readiness clause and dependency-loss propagation; transition matrix and dependency failure fixtures |
| GSDV-13 Service discovery and registry | `RECORDED_REFINE_EXISTING` | OAIF2-017 with `test_hard_realtime_discovery`; distribution facet discovery {static,startup,dynamic}; `schemas/provider-offer.schema.json` valid_from/valid_to but self-described as "not a trusted advertisement, discovery entry or deployment authorization" | Promoting the offer record's validity interval and lease policy into a requirement; absent/duplicate/stale/incompatible advertisement vectors |
| GSDV-14 Request and response | `RECORDED_REFINE_EXISTING` | OAIF2-010 (acceptance and terminal outcome; "MUST NOT present cancellation as guaranteed reversal"), delivery deduplication `idempotent`, outcomes `conflict`/`timeout` | Correlation, bounded-completion, retry-policy and an uncertain-completion category; timeout/duplicate/provider-restart vectors against `tests/peers` |
| GSDV-15 Events and subscriptions | `RECORDED_REFINE_EXISTING` | OAIF2-009 event/stream, delivery history/queue_depth/overflow. Snapshot-vs-delta, subscription lifecycle, filtering absent; backpressure is listed as not covered in `specification/future-interoperability.md:32` | Those four declarations plus subscribe/unsubscribe, producer-loss, bounded-queue and late-join vectors |
| GSDV-16 Communication QoS | `RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED]` | delivery + timing + resource facets, OAIF2-010/012; no durability, priority or bandwidth field; DDS slice is one uint32 RTPS observation and UPROTOCOL is `PLANNED_NOT_TESTED` | The named QoS vocabularies on file, and a demonstration under congestion of exactly what is declared |
| GSDV-17 Transport independence | `RECORDED_MAPPED_TO_EXISTING` | OAIF2-039 "Demonstrate same-member cross-binding data projections and real local protocol exchanges within declared slice" with `tests/test_wire_interop.py::test_all_profiles_bidirectional_independent_peer`, `test_tcp_actual_loopback_fragmented_frame`, `test_coap_actual_loopback_*`, `test_native_zenoh_keyexpr_loopback`, `test_http_actual_loopback_openapi_peer`; OAIF2-036 catalog records each transport's own scope; `specification/profiles.md` "never assume pointer validity or zero-copy capability"; `specification/interoperability.md:123` a match is "never connection permission, never proof of redundancy" | Nothing: the obligation's normative content — do not equate guarantees, record differences — is already a requirement with locally produced evidence. Adding the remaining transports is existing OAIF2-036 catalog work, not a new obligation |
| GSDV-18 Vehicle bus interoperability | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]` | CAN-CLASSIC/CAN-FD/CAN-XL/LIN/J1939 are `EXECUTABLE_SLICE`, each one uint32-shaped; J1939 scope: "no address claim, source-arbitration, TP.RTS/CTS handshake, SPN layout, diagnostic message, baud rate, cable, transceiver or electronic control unit hardware is exercised"; FLEXRAY `PLANNED_NOT_TESTED`; no ISO/SAE editions held | The exact ISO 11898 / ISO 15765 / ISO 13400 / SAE J1939 / LIN editions with a recorded rights position, then per-frame-versus-signal mapping records |
| GSDV-19 Time-sensitive networking | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;PHYSICAL_HARDWARE_REQUIRED]` | OAIF2-059 `test_native_tsn_8021q_frame` is pinned-frame encoding/dissection "only, so no switch, no qu[alified link]"; PTP slice `ptp_v2_timing_u32`; the row's evidence is a latency/jitter measurement | IEEE 802.1/802.1AS/1588 editions on file and a TSN-capable test network to measure against |
| GSDV-20 Distributed/domain/zonal topology | `RECORDED_NEW_REQUIREMENT` | OAIF2-017, OAIF2-011/035 composition (exact pins, resolved required roles, explicit blocked state). No node/zone/gateway/failure-domain vocabulary exists | A requirement declaring topology-independent nodes, zones, gateways and failure domains; two reference layouts composed from one service graph, both repository-authored |
| GSDV-21 Real-time execution | `RECORDED_REFINE_EXISTING[PHYSICAL_HARDWARE_REQUIRED]` | timing facet class/deadline_ns/freshness_ns/jitter_ns/period_ns/miss-response; OAIF2-013 ("measurement pending"); profiles.md refuses reading declarations as scheduling guarantees. No activation model, priority field or overload outcome | The declaration half is local; the row's MCU/HPC deadline evidence needs a target |
| GSDV-22 OS and runtime portability | `RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED]` | OAIF2-028 "No mandatory runtime, cloud, vendor or AI" with `test_no_mandatory_runtime_dependencies`; OAIF2-036 catalog carries AUTOSAR-CLASSIC, AUTOSAR-ADAPTIVE, AGL, SOAFEE, SCORE as `PLANNED_NOT_TESTED` with `NO_SLICE_RECORDED`; the README's own next step is "exact releases and license checks outstanding" | The per-OS interface audits: exact releases plus licence checks the tree has not performed |
| GSDV-23 Mixed-criticality partition contracts | `RECORDED_NEW_REQUIREMENT[INDEPENDENT_ASSESSMENT_REQUIRED]` | adaptation facet isolation {none,shared,process,partition}; safety facet; `specification/profiles.md` "Safety classification and analyses remain independent"; no requirement names partition boundaries or inter-partition contracts | Writing the declaration requirement now; the row's "approved test evidence" belongs to an assessor |
| GSDV-24 Memory ownership | `RECORDED_REFINE_EXISTING[PHYSICAL_HARDWARE_REQUIRED]` | compute facet transfer {copied,borrowed,shared}, lifetime {copied,owner_retained,transferred}, synchronization, max_inflight; tensor `#/$defs` with 15 element types incl. bfloat16/decimal/rational; resource facet allocation enum; OAIF2-021 ("target measurement pending"). Alignment and device-memory domains are listed not-covered in `specification/future-interoperability.md:32` | Buffer lifecycle and capacity vectors across native bindings that are wider than one uint32, on declared platforms |
| GSDV-25 Resource capability and budgets | `RECORDED_REFINE_EXISTING` | OAIF2-012 finite resource requirements with `test_cp_payload_bound_may_not_shrink_across_a_seam`, `test_cp_memory_budget_may...`; resource facet is four fields only | Adding storage/energy/bandwidth/thermal/accelerator budgets and a measured-vs-supplied provenance mark on every resource claim; admission and refusal vectors are local |
| GSDV-26 Power and energy lifecycle | `RECORDED_NEW_REQUIREMENT` | No power-domain, wake/sleep or derating vocabulary anywhere in `oaif/*.py`, `schemas/*.json` or `specification/*.md` (measured: `power.domain` ABSENT); state facet can carry a mode graph once a requirement asks | A requirement declaring power-state, brownout and thermal-derating metadata; the row's simulated-transition evidence is local |
| GSDV-27 Device abstraction | `RECORDED_REJECTED_JUSTIFIED[DUPLICATES_EXISTING_REQUIREMENT;NOT_EXPRESSIBLE_IN_IDL]` | See [§7](#7-the-one-rejected-row): OAIF2-034, OAIF2-028, OAIF2-036, `specification/interoperability.md:11` `unsupported`/`REQUIRED_MAPPING_BLOCKED`; zero peripheral targets in the catalog; profiles.md refuses declarations as capability | A named, rights-cleared peripheral interface admitted as a catalog target first |
| GSDV-28 Heterogeneous computing | `RECORDED_REFINE_EXISTING[PHYSICAL_HARDWARE_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]` | compute facet devices enum; CUDA is `ABSENCE_REFUTED` on a runner with "no NVIDIA driver, no CUDA runtime library and no accelerator ... No accelerator, no device, no kernel launch, no device memory, no numerics on hardware and no CUDA session is exercised"; ONNX "Actual ONNX Runtime 1.32 ... uint32 Identity graph. No generic model import, arbitrary operator, AI inference quality or accelerator qualification"; `specification/future-interoperability.md:32` disclaims precision/quantization/batching/alignment/device synchronization/actual compute guarantees | An accelerator that is actually present, plus a second implementation to compare within declared tolerances |
| GSDV-29 Vehicle signal access | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]` | OAIF2-042 restricted projections with unrepresentable-semantics refusal; VSS catalog scope "Exact restricted synthetic read-only uint32 vspec leaf/branch projection and round-trip assessment; no VSS toolchain, catalog import or full model qualification"; VISS, ANDROID-VHAL, YORIITO all `PLANNED_NOT_TESTED`; the catalog has no rights field and `gates.rights_clearance: NOT_RECORDED` | The VSS/VISS catalog, KUKSA data service definitions and AOSP VHAL property list at pinned editions with recorded rights, then mapping records against `schemas/binding.schema.json` |
| GSDV-30 Abstract command intent | `RECORDED_NEW_REQUIREMENT` | member `access` {read,write,readwrite} and `effect` {read_only,logical_write,physical}; OAIF2-015/016 with `test_cs_physical_effect_requires_concrete_bounds`, `test_cs_agent_unrestricted_authority_refused`; `specification/profiles.md` "AI output is data, not authority to execute physical actions". No authority, arbitration, validity-interval or confirmation field | A requirement separating observation from authorized intent; authorization/conflict/expiry checks in simulation are local, and the row itself excludes any real-vehicle actuation procedure |
| GSDV-31 Motion and chassis vocabulary | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED]` | No chassis vocabulary; validating chassis *units* requires a signal catalogue and a unit registry that `specification/core.md` §3 declines to admit | A pinned chassis signal catalogue plus the GSDV-04 registry decision |
| GSDV-32 ICE and hybrid powertrain | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;OEM_OR_SUPPLIER_ACCESS_REQUIRED]` | "manufacturer extensions"; no powertrain target in `bindings/catalog.json`; REGIONAL-OEM scope states "no rights-cleared artifact was obtained or assessed in the recorded environment" | Authorised OEM extension definitions and the SAE J1939/ISO edition for the public part |
| GSDV-33 EV battery and propulsion | `RECORDED_NEW_REQUIREMENT[EXTERNAL_SPECIFICATION_REQUIRED]` | The absence/range/unit machinery exists today (`typeRef`, `range` with `#/$defs/exactEndpoint`, nullable/optional distinct, outcomes `unavailable`/`stale`, OAIF2-004 refusal of malformed/oversized input); the battery vocabulary itself (SOC/SOH/contactor) does not appear anywhere | A requirement for a domain vocabulary package; any correspondence claim to a real BMS needs that catalogue |
| GSDV-34 Charging and grid interaction | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]` | ISO15118, CHADEMO, GBT-CHARGING all `PLANNED_NOT_TESTED`; OCPP slice `ocpp_j_data_u32`; the row's evidence says "authorized simulator and exact standard editions" | The ISO/IEC/OCPP editions and an authorized conformance simulator |
| GSDV-35 Body and comfort | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED]` | No body/comfort vocabulary; the in-tree VSS projection is a single synthetic uint32 leaf, so "preserve unsupported properties" cannot be demonstrated against a real body catalogue | A pinned body-signal catalogue at a stated edition |
| GSDV-36 Perception and sensor fusion | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]` | OAIF2-065 `test_native_osi_sensor_view` is "repository-authored schema compiled and carried through the pinned protobuf runtime only, so no ASAM conformance"; measured absent: covariance, sensor-fusion vocabulary; `ai.uncertainty` and `robotics.time_semantics` are free text | The ASAM OSI edition with a recorded rights position, and a typed uncertainty representation the IDL does not have |
| GSDV-37 Driving assistance status | `RECORDED_NEW_REQUIREMENT[EXTERNAL_SPECIFICATION_REQUIRED]` | No ODD/degradation vocabulary; state facet plus outcome enum can carry mode and availability transitions once a requirement names them; profiles.md forbids reading the declaration as a capability | A requirement for assistance-mode/ODD/degradation semantics (simulation evidence is local); an ODD authority for any correspondence claim |
| GSDV-38 Infotainment and occupant services | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED]` | ANDROID-VHAL `PLANNED_NOT_TESTED`; no VHAL property list in the tree. The other half of the row — separating infotainment from safety-critical authority — is already carried by OAIF2-015/016/028 and is **not** deferred here | The AOSP VHAL release, its licence position, and a display/audio/profile vocabulary |
| GSDV-39 AI model lifecycle | `RECORDED_REFINE_EXISTING` | ai facet model_format/model_ref/model_version/artifact_sha256/intended_use/uncertainty/fallback; OAIF2-019 with `test_mp_ai_facet_clauses_are_refused_by_name`, `test_mp_profile_and_extension...`; `examples/ai_perception.yaml`; `specification/profiles.md`: "example digests are synthetic and not verified", "AI output is data, not authority to execute physical actions". Not carried: calibration identity, pinned input/output schema, typed confidence, fallback evidence links | A clause widening OAIF2-019 to calibration, I/O schema pinning and fallback evidence; the row's offline synthetic-data evidence needs nothing outside this repository |
| GSDV-40 Diagnostic services and status | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]` | SOVD and OTX `PLANNED_NOT_TESTED`; UDS `uds_isotp_u32`, DOIP `doip_uds_tcp_u32`, ODX `odx_dop_u32` all single-member; OAIF2-055 "pinned-library encoding and dissection of a repository-authored document only, so no vendor diagnostic database, ASAM conformance" | ISO 14229 / ISO 13400 / SAE J1979 / ASAM ODX and SOVD editions, plus authorised diagnostic data |
| GSDV-41 Calibration and parameter management | `RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED]` | OAIF2-056 `test_native_xcp_can` "pinned-model request framing, checksum dissection and CAN transport filtering only, so no XCP slave, electronic control unit"; OAIF2-057 A2L description exercise; typed parameter domains are expressible with type + range + unit; OAIF2-026/052 carry controlled change | The ASAM XCP/A2L editions for any claimed correspondence; sandbox validation, invalid-value refusal and version-mismatch tests are local |
| GSDV-42 Persistence and storage | `RECORDED_NEW_REQUIREMENT` | state facet persistence {volatile,durable} and recovery {reset,restore,reconcile}, with profiles.md's own limit "Persistence means contract-visible state retention, not automatic durable storage". No transaction, consistency or migration vocabulary | A requirement naming durability, consistency, transactions, migration and storage limits; power-loss and interrupted-write simulation is local |
| GSDV-43 Configuration and variants | `RECORDED_REFINE_EXISTING` | OAIF2-011 compose profiles and reject incompatible declarations, OAIF2-035 offline exact-pinned composition with resolved required roles and explicit blocked state, OAIF2-052 immutable artifact pins and drift detection | A clause adding immutable config identity, hardware/software applicability and dependency/conflict resolution rules; incompatible-variant refusal is already testable |
| GSDV-44 Application packaging and deployment | `RECORDED_NEW_REQUIREMENT` | `schemas/consumer-requirement.schema.json` ("target-specific performance or availability needs; not a discovery request, authorization or deployment decision"), `schemas/composition.schema.json`, the `embedded` profile. No requirement names software identity, dependency, installation-state or health semantics | A requirement for deployment declarations; note the ceiling — an interface describes deployment intent and never performs it |
| GSDV-45 OTA and software maintenance | `RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED]` | OAIF2-030 no silent release admission, certification or cutover, with `test_release_gates_non_approval_preserved`; state facet transitions and persistence; `governance/release-gates.json` `release_authorization: NOT_GRANTED`. No update staging, rollback/forward, compatibility or inventory semantics; no Uptane/TUF edition held | The Uptane/TUF edition for any claimed mapping; interrupted-update behaviour on isolated virtual targets is local |
| GSDV-46 Health and fault supervision | `RECORDED_NEW_REQUIREMENT` | diagnostics facet health_semantics/correlation/redaction_policy are free-text; measured absent: `watchdog`; no heartbeat, fault-domain or degraded-state vocabulary | A requirement declaring heartbeat, fault domain, watchdog policy and degraded state; fault injection in an isolated simulator is local |
| GSDV-47 Functional safety interface obligations | `RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]` | OAIF2-016 physical effects require safety and timing constraints with `test_cs_physical_effect_requires_concrete_bounds`; safety facet context/assumptions/failure_response/evidence_ref; profiles.md "A reference is a future or existing artifact locator, not evidence of approval" and "Safety classification and analyses remain independent". Measured absent: the string "ASIL" occurs nowhere in `oaif/*.py`, `schemas/*.json` or `specification/*.md` | ISO 26262 at a pinned edition and an independent assessor; the prohibition on reading a classification off an interface is worth a clause now |
| GSDV-48 SOTIF and automated driving assurance | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]` | ISO 21448 not held; the nearest carriers are `ai.uncertainty` and `simulation.scenario_ref` (free text); OAIF2-065/066 say the OSI and OpenSCENARIO material in the tree is repository-authored, not ASAM conformance | The ISO 21448 edition, an independent validation of boundary scenarios, and a typed uncertainty representation |
| GSDV-49 Trust and authorization semantics | `RECORDED_REFINE_EXISTING` | trust facet identity {local,mutual,federated}/policy_ref/integrity/confidentiality/audit/revocation; OAIF2-015 ("enforcement pending"), OAIF2-020 with `test_mp_agent_facet_capability_and_effect_clauses_are_refused`; profiles.md "No actual credentials, keys or secret material" and "A model's own assertion or a tool annotation cannot enforce access". No authorization scope, session validity or trust-boundary field | A clause adding scope/session/boundary declarations; access-policy and invalid-credential refusal with synthetic fixtures is local |
| GSDV-50 Security lifecycle evidence | `RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]` | OAIF2-029 external standards evaluation, licensing and provenance; OAIF2-047 evidence intake with independently authorised exemptions and `test_reject_stale_catalog_and_unsubstantiated_assertions`; `oaif/qualification.py`. No SBOM, vulnerability-response or incident-status semantics; ISO/SAE 21434 not held; no authorised build pipeline | The 21434 and UNECE R155/R156 editions, an authorised pipeline for signed-artifact verification, and a reviewer |
| GSDV-51 Privacy and data governance | `RECORDED_NEW_REQUIREMENT[INDEPENDENT_ASSESSMENT_REQUIRED]` | diagnostics facet redaction_policy; OAIF2-024 diagnostics correlation and privacy; `specification/assurance.md` retention covers evidence, not personal data. Measured absent: `consent`, `jurisdiction`; no data-category, purpose, minimization, locality or deletion field | A requirement declaring data category, purpose, retention, locality and deletion with no compliance inference; the row states its own jurisdiction-specific review requirement |
| GSDV-52 Vehicle-to-cloud and fleet | `RECORDED_NEW_REQUIREMENT` | distribution facet connectivity {connected,intermittent,offline} and partition {reject,local_fallback,store_forward} already model offline queueing; OAIF2-041 real local protocol exchanges. No tenant boundary or reconciliation semantics | A requirement for tenant scope and reconciliation; disconnect/reconnect/duplicate simulation is local |
| GSDV-53 Cooperative mobility | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]` | ETSI-ITS `etsi_its_cam_uper_u32` and SAE-J2735 `sae_j2735_bsm_uper_u32` are single-member observations; 3GPP-V2X, CHINA-LTE-V2X, KOREA-TTA-ITS `PLANNED_NOT_TESTED`; `governance/register-overlay.json` records for TARGET-3GPP-V2X that the repository states "no rights, access or feasibility study that would explain the absence" | ETSI EN / SAE J2735 editions plus the regional type-approval positions the row's radio-profile clause depends on |
| GSDV-54 Truck, bus and trailer | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]` | FMS `PLANNED_NOT_TESTED`; J1939 slice carries "no SPN layout"; measured absent: `trailer`, `duty.cycle`; ISO 11783/SAE J1939 editions not held. The vehicle-combination identity half is genuinely OAIF's own and is recorded as the follow-on, not as an accepted disposition | The J1939/FMS/ISO 11783 editions; then combination identity needs its own row |
| GSDV-55 Off-highway and specialty | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]` | ISOBUS `PLANNED_NOT_TESTED`; no agricultural/mining/construction target set; ISO 11783 not held; the research README records regional evidence as outstanding for these segments | The ISO 11783/ISOBUS editions and an equipment interface to map against |
| GSDV-56 Co-simulation and virtual time | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]` | FMI `fmi3_cs_u32` exercised "using actual available headers or SDK" for one member (OAIF2-045); OSI/OpenSCENARIO in-tree are repository-authored and disclaim ASAM conformance (OAIF2-065/066); the row's evidence is "cross-tool execution", and no second simulator toolchain is held; simulation facet has time_mode/seed/replay/scenario_ref but no requested-vs-reached time | ASAM OpenX and FMI/SSP editions with rights, plus a second licensed simulator to execute against |
| GSDV-57 MIL/SIL/PIL/HIL/VIL | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED;PHYSICAL_HARDWARE_REQUIRED]` | No ASAM XIL provider in the tree; the evidence needs two providers, one of them physical. Not deferred: the "distinguish simulated from physical evidence" half, which OAIF2-044/047 already require and `oaif/register.py` refuses at the evidence rung — this is why the row is deferred rather than rejected | Two licensed test providers and a PIL/HIL rig |
| GSDV-58 Measurement and trace | `RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]` | OAIF2-048 `test_native_mdf_channel`, OAIF2-056 `test_native_xcp_can`; sample identity, clock, unit and provenance fields exist in the core model; trace alignment is not covered (`specification/future-interoperability.md:32`); ASAM MDF/ODS editions not held | The ASAM MDF/ODS editions; metadata round-trip with declared loss is local |
| GSDV-59 Architecture and requirements exchange | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]` | REQIF slice `reqif_attribute_u32` is one attribute observation; AUTOSAR-CLASSIC/ADAPTIVE `PLANNED_NOT_TESTED`; no SysML v2 target; AUTOSAR ARXML access is restricted and OMG editions are not held. The "without duplicating proprietary schemas" constraint is already OAIF2-032 | The ReqIF/SysML v2/ARXML editions with a recorded rights position |
| GSDV-60 Tool and generator contracts | `RECORDED_NEW_REQUIREMENT` | OAIF2-052 freeze exact candidate artifacts and detect drift (`test_exact_frozen_inventory`, `test_reject_modified_baseline_record`), OAIF2-068 standalone derivation corpus, `oaif/baseline.py`, `oaif/digest_index.py`. No requirement names tool capability, artifact I/O or execution provenance | A requirement for generator contracts; regenerating identical artifacts from pinned inputs is local |
| GSDV-61 Production and end-of-line | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]` | The evidence needs an "approved software artifact" and `governance/release-gates.json` records `gates.release_authorization: NOT_GRANTED` and `gates.normative_admission: NOT_APPROVED`; the register's only non-`NOT_RUN` qualification row is `GATE-global_binding_completion` = `BLOCKED_EXTERNAL`, so the binding program this obligation belongs to is itself recorded as blocked; OPCUA slice `opcua_variable_u32`; no OPC UA companion specification held | An approval from a party outside this repository, and the OPC UA edition |
| GSDV-62 Service, repair and replacement | `RECORDED_NEW_REQUIREMENT` | OAIF2-026 conservative change classification, OAIF2-034 explicit member availability and blocked required mapping, `schemas/binding.schema.json` unsupported/lossy classification. No component-substitution identity, service history or repair-data scope | A requirement for substitution identity and service-data scope; replacement and incompatible-firmware refusal are locally simulable |
| GSDV-63 Decommissioning and reuse | `RECORDED_NEW_REQUIREMENT` | trust facet revocation {required,not_applicable} is the only carrier; nothing names ownership transfer, erasure or component reuse | A requirement naming them; synthetic ownership transfer and erasure records are local |
| GSDV-64 Internationalization and accessibility | `RECORDED_NEW_REQUIREMENT` | canonical UTF-8 key ordering (OAIF2-003, `test_canonical_sorting_and_utf8`) and stable machine identity (OAIF2-005) exist; no language/locale/regional-unit/accessibility field, and `specification/core.md` §3 makes a regional-unit difference a mapping decision rather than a conversion | A requirement separating display locale from machine identity; multilingual and regional variant fixtures are local |
| GSDV-65 Regulatory applicability | `RECORDED_NEW_REQUIREMENT[EXTERNAL_SPECIFICATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]` | OAIF2-030 and `governance/release-gates.json` already forbid inferring certification from metadata; the only jurisdiction-shaped vocabulary in the tree is `bindings/catalog.json` `regions`, where 99 of 103 entries say `global`. No requirement lets a contract declare jurisdiction, vehicle category, market or effective revision. Measured absent: `jurisdiction` | A requirement for applicability *declaration* with an explicit no-compliance-inference rule; the regulation set itself and the jurisdiction-specific legal review are outside this repository |
| GSDV-66 Affordable deployment and scaling | `RECORDED_REFINE_EXISTING[PHYSICAL_HARDWARE_REQUIRED]` | `schemas/profiles.json` `embedded` (required facet resource), OAIF2-012 budgets, OAIF2-027 offline authoring and generated views, OAIF2-028 no mandatory vendor runtime, and the pinned offline dependency sets in `requirements.txt` / `requirements-verification.txt`. No dependency-budget or footprint claim class distinct from resource limits | A clause adding dependency budgets; the row's constrained reference target demonstration needs hardware |
| GSDV-67 Independent conformance | `RECORDED_REFINE_EXISTING[INDEPENDENT_ASSESSMENT_REQUIRED]` | OAIF2-067 joins every obligation identifier to a normative clause and demands obligation-specific evidence; OAIF2-050 independent reproduction of canonical bytes; OAIF2-040 blocks binding admission where independent conformance, rights and evidence are absent; `conformance/vectors` exists. `specification/references.md` states no conformance program or designated body exists. `governance/release-gates.json` `independent_implementations: NOT_RUN` | Two organisationally independent implementations passing the applicable vectors and disclosing exceptions — which this repository cannot supply for itself |
| GSDV-68 Specification ownership and rights | `RECORDED_MAPPED_TO_EXISTING` | `specification/references.md:3` states the obligation and its limits ("No full-text licensed standard is reproduced and no conformance or legal clearance is asserted", the edition-pinning rule for version-bearing records, `rights_pinned: NOT_PINNED` beside `licence_clearance: NOT_ASSESSED`, "public visibility is not permission to copy", and that the right to describe conformance is separate); OAIF2-029 and OAIF2-052; `governance/design-freeze.md` pins every tracked artifact by path, byte size and SHA-256; `governance/release-gates.json` records the ungranted admissions; `tests/test_release_gates.py`, `test_baseline.py`, `test_freeze_integrity.py` | Nothing: the obligation is a gate mechanism and this document is an instance of it operating. The `NOT_RECORDED`/`NOT_APPROVED` values are the gate's expected output, not a missing capability |
| GSDV-69 Consumer migration | `RECORDED_DEFERRED_NEEDS_EVIDENCE[OEM_OR_SUPPLIER_ACCESS_REQUIRED]` | `governance/design-freeze.md` pins only this repository's own artifacts; governance/ contains no consumer/provider census; the research README's gate 7 states that increment "does not close issues or change consumer pins"; OAIF2-030 carries the no-silent-cutover rule the row's second half needs | Read access to the OAIF/ZARC/Studio pins and their CI, plus a recorded coordinated authority decision from the owning parties |
| GSDV-70 Supplier interface delivery | `RECORDED_NEW_REQUIREMENT[INDEPENDENT_ASSESSMENT_REQUIRED]` | `schemas/provider-offer.schema.json` and `schemas/consumer-requirement.schema.json` are exactly a handoff pair, and `oaif/interop.py` refuses to read a match as permission; OAIF2-035 resolved required roles, OAIF2-047 evidence intake. No requirement mandates the handoff record's version, assumption, assurance, maintenance and replacement fields | A requirement naming the supplier-handoff contract; validation against an organisationally independent consumer is outside this repository |
| GSDV-71 Data spaces and commercial portability | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;OEM_OR_SUPPLIER_ACCESS_REQUIRED]` | No data-space contract, entitlement model or participant agreement is in the tree; the research README records that several regions lack sufficient evidence. Not deferred: the "separate technical validity from entitlement" principle, already carried by `specification/interoperability.md:123` and OAIF2-015/030 — which is why this row is deferred rather than rejected | The space contracts and participant entitlement documents with their rights positions |
| GSDV-72 Energy efficiency and sustainability | `RECORDED_NEW_REQUIREMENT` | resource facet has no energy or thermal dimension; OAIF2-012 budgets; profiles.md refuses reading limits as guarantees. The measured-vs-supplied distinction the row wants already exists as provenance in `oaif/qualification.py` but not as a resource claim class | A requirement declaring energy scope and thermal/power budgets with provenance; comparing measured against supplied evidence is local |
| GSDV-73 External mapping quality | `RECORDED_MAPPED_TO_EXISTING` | OAIF2-025 optional binding with exact source reference and declared loss, OAIF2-029, OAIF2-032 (exact external artifact identity, media type, bounds, refuse unassessed content); `specification/interoperability.md:11` requires per-member classification exact/conditional/lossy/unsupported with enumerated losses, reports `REQUIRED_MAPPING_BLOCKED`, and states "Consumers MUST read the disposition, never infer connection permission from an exit code or presence of evidence references"; `schemas/binding.schema.json` carries the `rights` block; `tests/test_interop_records.py`, `test_interop_matching_semantics.py`. Finding recorded instead of a bracket: across the whole tree there is exactly **one** binding artifact, `examples/temperature.binding.json`, and it is a negative example (`technology: "Unimplemented example mapping"`, `technology_version: "proposal"`, `classification: "unsupported"`, `target: null`, no `rights`), and the 103 catalog entries have no rights field in their record shape at all — the rule is mapped, and no admitted mapping yet exists that could breach it | Nothing: no new obligation is needed. What is needed is compliance with OAIF2-025/032, which is implementation work |
| GSDV-74 Evidence scope and test independence | `RECORDED_MAPPED_TO_EXISTING` | OAIF2-044 "Distinguish wire, model and native exercise evidence and enumerate remaining technology-specific work"; OAIF2-047 verifies explicit artifact identity, campaign completeness, independently authorised exemptions, retention, trace disposition and stale-catalog refusal "without inferring approval"; `oaif/register.py` `EVIDENCE_LEVELS` / `EXTERNAL_RUNGS` with `tests/test_completion_register.py::test_register_refuses_a_self_granted_independent_verification`, `::test_register_refuses_an_unattributed_external_evidence_rung`, `::test_a_row_naming_a_blocker_is_excluded_from_every_count`, and `tests/test_assurance_evidence.py::test_agent_recorded_review_cannot_pass_the_independent_campaign` | Nothing: the row asks for a promotion refusal and that refusal exists and is refusal-tested. Granting the upper rungs stays outside this repository by design |
| GSDV-75 Binding and API quality | `RECORDED_REFINE_EXISTING[INDEPENDENT_ASSESSMENT_REQUIRED]` | OAIF2-025 declared loss, OAIF2-042 restricted projections with unrepresentable-semantics refusal, per-entry catalog `scope` and `qualification` strings. Threading, language-exception mapping, ABI and alignment rules are not stated per binding; `specification/future-interoperability.md:32` disclaims alignment and shared-memory lifetime | A clause per binding family for ownership, error mapping, cancellation, threading, ABI, alignment and platform matrix; independent consumers compiled outside this repository |
| GSDV-76 Logs, metrics and correlation | `RECORDED_REFINE_EXISTING` | diagnostics facet health_semantics/correlation/redaction_policy, OAIF2-024 with `test_cs_effectful_member_requires_audit_trail`, delivery overflow as a drop policy. No severity vocabulary, event identity, causal correlation identifier, operational-log retention bound or dropped-event accounting | A clause adding them; cross-provider correlation and incomplete-trace handling are locally testable |
| GSDV-77 Availability and failover | `RECORDED_NEW_REQUIREMENT` | `specification/interoperability.md:123` states a match is "never proof of redundancy"; distribution facet partition; adaptation isolation; OAIF2-017 partition behaviour. No redundancy role, failover state, continuity scope or degraded-service reporting | A requirement declaring those; simulated provider loss and recovery are local, and the row itself requires continuity to stay distinct from safety certification |
| GSDV-78 Vehicle product line and feature capability | `RECORDED_NEW_REQUIREMENT` | OAIF2-034 explicit member availability and blocked required mapping; OAIF2-011/035 profile composition refuses incompatible declarations. No market/trim/hardware/software variant identity and no entitlement-vs-availability separation | A requirement for variant and entitlement declarations; base/premium profile composition over synthetic variants is local |
| GSDV-79 Secure communication requirements | `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]` | trust facet integrity/confidentiality/identity/revocation plus the `secure` profile carry the declaration half, and OAIF2-015 already refuses reading enforcement off metadata. The row's own evidence is "Independent review of selected standard mappings and synthetic policy/conformance vectors": no TLS/IPsec/MACsec/Wi-Fi edition is held and the review is, by its wording, independent | The selected security-standard editions on file and an independent reviewer; the synthetic policy and conformance vectors are ours to write |
| GSDV-80 Artifact and data provenance | `RECORDED_MAPPED_TO_EXISTING` | OAIF2-029 provenance, OAIF2-047 evidence intake with stale-catalog refusal, OAIF2-051 exact contract identity syntax and hash in qualification reports with `test_exact_contract_pin_and_hash`, `test_reject_stale_catalog_and_unsubstantiated_assertions`, `test_artifacts_verified_but_approval_never_inferred`; `oaif/digest_index.py`, `oaif/baseline.py`, `tests/test_freeze_integrity.py`; "distinguish claims from verified facts" is implemented as a refusal and refusal-tested | Nothing: the obligation is carried and its refusal is demonstrated. Widening it to every artifact class is implementation work |

## 10. Measurements this file relies on

Each is reproducible from the repository root at the commit carrying this file.

```
$ python - <<'PY'
import json, collections, pathlib, csv
e = json.load(open("bindings/catalog.json", encoding="utf-8"))["entries"]
print("catalog entries:", len(e))
print("state:", dict(collections.Counter(x["state"] for x in e)))
print("evidence_basis:", dict(collections.Counter(x["evidence_basis"] for x in e)))
print("qualification_state:", dict(collections.Counter(x["qualification_state"] for x in e)))
print("entries carrying a non-empty rights field:", sum(1 for x in e if x.get("rights")))
print("profiles not ending in _u32:", [x["profile"] for x in e if x["profile"] and not x["profile"].endswith("_u32")])
print("peripheral-register targets (GPIO/SPI/I2C/ADC/PWM/DMA/UART/SERIAL):",
      [x["id"] for x in e if any(k in x["id"]+x["name"] for k in
       ("GPIO","SPI","I2C","ADC","PWM","DMA","UART","SERIAL"))] or "NONE")
print("binding artifacts in tree:", [str(p) for p in pathlib.Path(".").rglob("*.binding.json")])
PY
catalog entries: 103
state: {'EXECUTABLE_SLICE': 73, 'PLANNED_NOT_TESTED': 30}
evidence_basis: {'HOST_BINDING_ONLY': 70, 'NO_SLICE_RECORDED': 30, 'ABSENCE_REFUTED': 3}
qualification_state: {'NOT_ASSESSED_BY_REFERENCE_TOOL': 103}
entries carrying a non-empty rights field: 0
profiles not ending in _u32: ['can_payload_u32_le', 'tcp_u32_be', 'udp_u32_be']
peripheral-register targets (GPIO/SPI/I2C/ADC/PWM/DMA/UART): NONE
binding artifacts in tree: ['examples\\temperature.binding.json']
```

The three non-`_u32` profile names are still single-uint32 profiles with a byte-order suffix.

```
$ for t in ASIL consent jurisdiction covariance handedness watchdog trailer duty.cycle power.domain; do
    printf "%-14s -> " "$t"
    grep -ril "$t" oaif/*.py schemas/*.json specification/*.md 2>/dev/null | tr '\n' ' '
    echo
  done
ASIL           ->
consent        ->
jurisdiction   ->
covariance     ->
handedness     ->
watchdog       ->
trailer        ->
duty.cycle     ->
power.domain   ->
```

```
$ grep -ril "sparse" oaif/*.py schemas/*.json specification/*.md
specification/future-interoperability.md
$ grep -n "sparse" specification/future-interoperability.md
11:| Data | bounded primitives, aggregate and tensor types, external artifact pins | Foreign formats and recursive, graph, sparse or specialized models require their own checked semantics |
32:| ONNX, DLPack, Arrow, accelerator APIs, HPC | tensor and typed inference/compute operations, device/resource profiles, external model/schema pin | Dynamic/symbolic/sparse shapes, precision/quantization, graph semantics, shared-memory lifetime, alignment, device synchronization, batching, backpressure and actual compute/resource guarantees |
```

Both occurrences are in the column that lists what is **not** covered. `quantization` appears only at
line 32, likewise.

## 11. Mission section 15 — what an interface description language can and cannot carry

Section 15 asks for "sufficient interface semantics" for 20 subjects, and asks that when hardware is
absent the difference between host-level verification, simulation, emulation and genuine hardware
execution be *distinguished*. That last instruction is the frame for this whole section: OAIF can
state which of those four an evidence claim belongs to; it cannot decide the question for you.

The ceiling is set by the specification's own words, quoted rather than paraphrased:

- `specification/profiles.md`, facet semantics: "Values are requirements or provider-declared
  constraints, not evidence of actual capability."
- same section: "Limits do not imply scheduling or memory guarantees without target evidence."
- safety facet: "A reference is a future or existing artifact locator, not evidence of approval."
- ai facet: "Digest is the SHA-256 of exact model content measured by provider; example digests are
  synthetic and not verified. AI output is data, not authority to execute physical actions."
- compute facet: "never assume pointer validity or zero-copy capability."
- robotics facet: "Unit conversions, transforms, calibration, uncertainty and physical safety require
  domain evidence."
- simulation facet: "Simulation evidence cannot stand in for physical validation."
- closing sentence of the facet section: "None of the above measures anything."

Per section 15 subject — **can express** means a field or enum exists whose absence a checker refuses;
**cannot express** means no declaration in `schemas/interface.schema.json` would make the claim true.
Rows: see the bracketed identifiers.

| Section 15 subject | OAIF can express today | OAIF cannot express here | Row |
|---|---|---|---|
| Model identity and versioning | `ai.model_format`, `ai.model_ref`, `ai.model_version`, `ai.artifact_sha256` (64-hex pattern), all required; refusal of an ai facet clause not named (`test_mp_ai_facet_clauses_are_refused_by_name`) | That the digest corresponds to a real artifact — profiles.md says the in-tree digests are synthetic and unverified; measured: the ONNX slice executes one `uint32` Identity graph and disclaims "AI inference quality" | GSDV-39 |
| Inference inputs and outputs | typed members with `#/$defs/typeRef`, `range`, `unit`; member-kind coverage | Which tensor an operator actually consumes, and any semantic relation between an input and its output | GSDV-39 |
| Tensor and batch semantics | tensor element type (15-value enum incl. bfloat16, decimal, rational, bool) and declared shape | Batching — named as not covered (`specification/future-interoperability.md:32`); dynamic and symbolic shapes likewise | GSDV-24, 28 |
| Sparse representations | nothing | Sparse layout is not a type and the tree states sparse models "require their own checked semantics" | GSDV-28 |
| Quantization | the dtype an element claims to be | Precision/quantization semantics, scale/zero-point, accumulated error; named not covered | GSDV-28, 39 |
| Confidence and uncertainty | presence of a required `ai.uncertainty` **string** | A confidence value's meaning, calibration or validity — no distribution, interval or calibration type exists; `robotics.time_semantics` and `safety.assumptions` are free text in the same way | GSDV-39, 36, 48 |
| Model lifecycle | `ai.*` identity plus OAIF2-026 change classification and OAIF2-030 release refusal | Rollout, monitoring, drift and withdrawal state — the state facet could carry them only if a requirement named them | GSDV-39, 45 |
| Accelerator capabilities | `compute.devices` enum {cpu,gpu,npu,fpga,dsp,other}, `max_inflight` | Whether a device is present, its memory, its numerics. Measured: CUDA's `evidence_basis` is `ABSENCE_REFUTED` precisely because "no NVIDIA driver, no CUDA runtime library and no accelerator" exist on the runner, and the row ends "No accelerator, no device, no kernel launch, no device memory, no numerics on hardware and no CUDA session is exercised" | GSDV-28 |
| Buffer ownership | `compute.lifetime` {copied,owner_retained,transferred}, `compute.transfer` {copied,borrowed,shared} | Whether an implementation honours them; OAIF2-021's own text says "target measurement pending" | GSDV-24 |
| Device memory domains | nothing — no memory-domain vocabulary | Device vs host vs unified memory as a checked concept; `specification/future-interoperability.md:32` lists shared-memory lifetime as not covered | GSDV-24, 28 |
| Alignment and synchronization | `compute.synchronization` {none,explicit,fence,event} | Byte alignment rules, fence semantics, actual ordering; alignment is listed not covered | GSDV-24, 28, 75 |
| Zero-copy data exchange | the *absence* of a claim: profiles.md "never assume pointer validity or zero-copy capability", borrowed/shared requires explicit synchronization | Zero-copy itself — a declaration cannot establish handle validity across a process or device boundary | GSDV-24, 28 |
| AI fallback | `ai.fallback` and `compute.fallback` as required declarations | That the fallback works, or that it is safe; and per mission section 14 AI output is never authority to act | GSDV-39, 28 |
| Robotics actions | member kinds `operation` / `action` (`specification/core.md` §4: action = long-duration goal, typed progress, terminal success/failure/cancellation) with async acceptance plus terminal outcome; OAIF2-010 refuses presenting cancellation as reversal | A goal's executability, and any ROS 2 action behaviour. Measured: the ROS2 scope ends "No ROS 2 daemon, discovery service, DDS participant, publisher, subscriber, service, action, topic, quality-of-service policy, shared-memory or network transport, robot or message lifecycle is exercised" | GSDV-14, 15, 05 |
| Motion goals | `action` member kind plus state facet plus the closed outcome enum | Trajectory, feasibility, obstacle or kinematic content — outside an IDL entirely | GSDV-30, 05 |
| Progress reporting | `action`'s typed feedback in the interaction-kind table | Progress rate, completeness, or what "60 %" means | GSDV-14, 46 |
| Coordinate frames | `robotics.frames` (unique, bounded 128), `robotics.reference_frame` (must be declared), `convention`, `time_semantics`; the invariant "Named transitions and frame references resolve" refuses a dangling frame | Handedness, axis order, transform validity, covariance — measured absent from the tree; profiles.md requires domain evidence for transforms and calibration | GSDV-05, 36 |
| Sensor fusion | per-member frame, clock and unit identity declarations, plus `unavailable`/`stale` outcomes | Correspondence between two sources' frames/times, and any confidence arithmetic; the ASAM OSI edition is not held (GSDV-36 deferred) | GSDV-36 |
| Simulation time | `simulation.time_mode` {virtual,real} with the checked invariant that virtual requires a simulation clock and real cannot use one; `seed`; `replay` {deterministic_required,best_effort}; `scenario_ref` | Requested-versus-reached time, state save/restore, and whether a replay reproduces; profiles.md: "Simulation evidence cannot stand in for physical validation" | GSDV-56, 05, 23 |
| Human supervision | `agent.approval` {read_only,explicit_for_effects,always}, `trust.identity`, required safety assumptions | Authority itself. `specification/profiles.md`: "A model's own assertion or a tool annotation cannot enforce access"; `test_cs_agent_unrestricted_authority_refused` | GSDV-30, 49, 51 |

Consequences I want on the record rather than buried:

1. **The free-text fields are the honest seam.** `ai.uncertainty`, `robotics.convention`,
   `safety.assumptions`, `diagnostics.health_semantics` are bounded strings. They let a contract say
   *where* the semantics live; they cannot make a checker understand them. Any row disposed as
   `RECORDED_NEW_REQUIREMENT` in this area is a proposal to replace prose with a checked enumeration,
   not a claim that the prose is currently meaningless.
2. **No section 15 row is disposed as satisfied**, because no section 15 evidence can be produced by
   a candidate whose every executable slice is one uint32 member (measured in §10) — which is exactly
   the case mission section 3 lists as "not finished".
3. **Hardware absence is recorded, not disguised.** The CUDA entry's `ABSENCE_REFUTED` basis is the
   strongest available demonstration of this rule in the tree: the runner had no driver, the tool
   reported the refusal, and the catalog published that as the evidence basis instead of calling the
   target qualified.

## 12. Register and overlay consequences

Measured by rebuilding the register in memory against the edited CSV and comparing it with the
committed `governance/completion-register.json` (`oaif/register.build()`; nothing was written):

```
$ python - <<'PY'
import sys, json; sys.path.insert(0, ".")
from oaif import register
rec = register.build()
old = json.loads(open("governance/completion-register.json", encoding="utf-8").read())
byid = {r["id"]: r for r in old["rows"]}
fields = {k for r in rec["rows"] for k in r if r[k] != byid[r["id"]].get(k)}
print("counts identical:", rec["counts"] == old["counts"])
print("changed fields:", fields)
print("changed rows:", sum(1 for r in rec["rows"] if r != byid[r["id"]]))
print("dashboard unchanged:", register.dashboard(rec) == open("governance/completion-dashboard.md", encoding="utf-8").read())
PY
counts identical: True
changed fields: {'known_limitations'}
changed rows: 80
dashboard unchanged: True
```

So the integrator has exactly these things to land, and no more:

1. **Regenerate the two derived files** (`python -m oaif register-build`, then re-pin
   `governance/baseline-4.0.0.json`). Until then `tests/test_completion_register.py::test_register_commits_and_round_trips_without_drift`
   fails with "governance/completion-register.json has drifted from the repository it describes" —
   observed in this worktree. It is the only failure this change causes in that module (22 tests,
   1 error). `tests/test_research_coverage_register.py` passes unchanged (3 tests OK), because it
   counts `proposed_disposition`, not `status`.
2. **`governance/completion-register.json` — 80 `known_limitations` strings change**, each from
   `... register status PROPOSED_REVIEW_ONLY.` to `... register status RECORDED_<...>.` Example,
   verbatim as derived:
   `Priority P0; proposed EXTEND; register status RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED].`
3. **`governance/completion-dashboard.md` does not change at all.** No count moves, because
   `oaif/register.py:399` hard-codes `implementation_status: NOT_IMPLEMENTED` and
   `verification_status: NOT_RUN` for every `research_obligation` row. **Dispositioning 80 rows
   produced zero completion progress**, which is the point.
4. **`governance/register-overlay.json` `records.research_obligation._default` is now false in two
   places and must be re-derived.** Proposed replacement text:
   - `remaining_dependencies`: currently `"Every row of the coverage register is PROPOSED_REVIEW_ONLY,
     so mission section 10's disposition is outstanding for all of them."` → replace with something
     measured, e.g. `"Mission section 10's disposition is recorded for all 80 rows; 5 are mapped to
     existing requirements, 31 need a requirement refinement, 21 need a new requirement, 22 are
     deferred for external evidence and 1 is rejected with justification. No row is implemented, so
     every one remains NOT_IMPLEMENTED/NOT_RUN until its own disposition is executed."`
   - `next_action`: currently `"Adopt or reject the proposed disposition in research/global-sdv-coverage-2026-12-18/coverage-obligations.csv,
     then implement the obligation the adopted disposition names."` → the first clause is done; it
     should now name the second clause only.
   - Consider per-id entries for the 22 deferred rows carrying `external_blockers` from the bracket,
     and for the 5 mapped rows a `known_limitations` that states the requirement they map to.
5. **A warning about lifting my bracket tokens into `external_blockers`.**
   `tests/test_completion_register.py::test_a_row_naming_a_blocker_is_excluded_from_every_count`
   means that adding blockers moves those rows out of every domain count, including `remaining`.
   That is the honest classification, but it will *reduce* the reported remaining-work figure without
   implementing anything. If the overlay takes the blockers, the dashboard's `external_blockers`
   column must rise by the same amount, and `governance/verification.md`'s snapshot numbers must be
   re-measured, not edited to match (`tests/test_spec_claims.py` binds them). Measured on the
   committed register, before any overlay change of mine: the `IMPLEMENTED_STATES` ladder reads
   `NOT_IMPLEMENTED` 206 / `PARTIALLY_IMPLEMENTED` 73 / `IMPLEMENTED` 144 / `INTEGRATED` 0 /
   `SOFTWARE_VERIFIED` 0 / `INDEPENDENTLY_VERIFIED` 0, the verification ladder reads `NOT_RUN` 206 /
   `PARTIALLY_VERIFIED` 146 / `SOFTWARE_VERIFIED` 71, `remaining` is 279, `rows_with_blockers` is 0,
   every `external_blockers` key is 0, `qualification_status` has exactly one non-`NOT_RUN` row
   (`GATE-global_binding_completion` = `BLOCKED_EXTERNAL`, a gate row and not one of mine), and
   `by_class.research_obligation` is 80 of 423 total rows.
6. **`tests/test_completion_register.py::test_coverage_dispositions_stay_unreviewed_until_recorded`
   now passes vacuously for its conditional half.** Zero rows carry `PROPOSED_REVIEW_ONLY`, so the
   `if statuses[row["id"]] == "PROPOSED_REVIEW_ONLY":` body no longer executes; the assertions above
   it still run over all 80 rows and still pass (population length equals `by_class.research_obligation`,
   non-empty `acceptance_criteria`, non-empty `requirement_reference`). The gate must be re-derived to
   pin the new measured state — e.g. assert
   the base-token census DEFERRED 22 / MAPPED 5 / NEW 21 / REFINE 31 / REJECTED 1 and that no row
   reads `RECORDED_MAPPED_TO_EXISTING` with an external blocker. **Move count: 80 of 80 rows, all out
   of `PROPOSED_REVIEW_ONLY`, distributed as §4 records.** I did not touch that test.
7. **`research/global-sdv-coverage-2026-12-18/README.md` line 3** still says "Status: PROPOSED /
   REVIEW ONLY / NON-NORMATIVE" while the CSV now carries recorded dispositions, and the pinned
   literal in `tests/test_research_coverage_register.py` keeps it there. Either the README gains a
   pointer to this file alongside a test change, or the divergence stands and a reader is misled.
   That is an integrator decision on single-writer files; I flag it and leave both untouched.
8. **No requirement rows, core.md clauses, parser commands or engineering-guide bullets are needed**
   by this change, so nothing is proposed for `specification/requirements.md`,
   `specification/core.md`, `oaif/__main__.py` or `specification/engineering-guide.md`. The
   `RECORDED_NEW_REQUIREMENT` dispositions in §9 are a backlog statement for whoever lands those
   requirement rows, and each names the requirement it would refine or replace.

### 12.1 Integrator record, 2026-12-20 — what actually landed

Written after the merge, against the tree at the revision that carries this file. Where it differs
from the proposal above, this record governs; the items above are left as the reviewing agent
measured them.

- **Item 4 was resolved by derivation, not by rewording the overlay.** `_default` for
  `research_obligation` now states only `implementation_status` and `verification_status`. Its
  `next_action` and `remaining_dependencies` are gone because both are per-verb facts the CSV
  already carries: `oaif/register.py` reads each row's `RECORDED_<verb>[tokens]` status and derives
  `disposition`, `disposition_reasons`, `external_blockers`, `next_action` from `DISPOSITION_ACTION`
  and `remaining_dependencies` from `DISPOSITION_DEBT`. A single class-wide sentence would have gone
  stale the next time a row was re-dispositioned, which is the failure mode mission section 3 rule 3
  exists to prevent. `build()` merges a derived dependency with an overlay-entered one rather than
  letting the overlay replace it, so an overlay still cannot delete an obligation the authority
  states.
- **Item 5's warning came true in the measured way.** 46 of the 80 rows name a blocker, so the
  register's `rows_with_blockers` moved from 0 to 46 without anything being implemented. That is the
  honest classification, and the dashboard's `external_blockers` column rose to meet it.
- **Item 6 is closed.** `test_coverage_dispositions_stay_unreviewed_until_recorded` no longer exists;
  `tests/test_completion_register.py::test_coverage_dispositions_are_recorded_and_carry_their_consequences`
  pins the verb census (5 mapped / 31 refine / 21 new / 1 rejected / 22 deferred = 80), requires all
  five verbs to still be exercised, refuses a mapped row that also names a blocker, and shows the
  refusals firing by substituting one status cell in a copy of the real CSV — with a positive control
  proving the substitution is surgical and that the untouched register still builds.
- **Item 7 is closed.** `research/global-sdv-coverage-2026-12-18/README.md` now points at this file
  and its literal is reconciled with the recorded state, together with the test that pinned it.

## 13. Claims this file deliberately does not make

- **No obligation is implemented, verified, integrated or qualified.** All 80 rows remain
  `NOT_IMPLEMENTED` / `NOT_RUN` in the register; §12 proves no count moved.
- **No row is "accepted" in the sense of admitted to the specification.** `RECORDED_MAPPED_TO_EXISTING`
  says an existing requirement already covers the subject; it does not say that requirement is
  satisfied. `specification/requirements.md` OAIF2-069's own clause governs here: an `UNMAPPED` row
  is an admitted gap and "closing it needs a binding and its evidence, not a reworded row".
- **No organisation was consulted.** No OEM, Tier-1, Tier-2, semiconductor vendor, tooling vendor,
  standards body or regulator was contacted, and none of the 55 sources in the research README was
  re-fetched for this file: they were surfaced by the 2026-12-18 review at overview/extract level.
  The 2026-12-20 review kept that matrix as `research/oem-coverage-2026-12-20/matrix.csv`; the file
  is **not tracked in this repository** (`git ls-files | grep -c oem-coverage` returns 0 at this
  revision, measured 2026-12-23), so the citation is to an artifact a reader cannot open. The claim
  itself does not depend on it: every family row in this file records `not consulted` as its honest
  value, which is what the matrix carried.
- **No compatibility is inferred from an organisation's name**, which mission section 9 forbids, and
  no company is listed as having an SDV platform, since the research README states "Listing a company
  is not evidence that it has an SDV platform or participates in OAIF".
- **No standards document is asserted to be unobtainable, expensive or unlicensed** — only that this
  repository does not hold it and has not assessed its rights position. `LICENSING_AUTHORIZATION_REQUIRED`
  is defined in §3 accordingly.
- **No hardware, model, accelerator, network or vehicle was exercised** by this change; the CUDA and
  ROS 2 catalog scopes are quoted precisely because they state what was *not* reached.
- **No independent verification, conformance, certification or release admission** is implied by any
  disposition. `governance/release-gates.json` is unchanged and still reads `normative_admission:
  NOT_APPROVED`, `rights_clearance: NOT_RECORDED`, `independent_review: NOT_RUN`,
  `release_authorization: NOT_GRANTED`.
- **No claim that 22 deferrals are permanent.** Each names its blocking artifact; §9's last column is
  the unlock condition. Equally, no claim that the 33 unbracketed rows are *easy* — only that nothing
  outside this repository is needed to attempt them.
- **No claim that the 2026-12-18 review's relevance judgements were right in substance.** The README
  describes its `related_candidate_requirements` links as "preliminary trace leads rather than
  verified equivalence"; my dispositions read the rows' text against `specification/core.md` §7 and
  `specification/requirements.md`, and §8 records where that disagreed with the proposal.
- **No identity column was edited.** `id`, `domain` and `related_candidate_requirements` were audited
  and found internally consistent with their own gates (A6, and the 36-`UNMAPPED` figure still
  matches the README), so no correction was made and none is claimed. `GSDV-27`'s domain tag `hardware`
  and `GSDV-32`'s `powertrain` look like the two weakest tags in the file — both are mapped by
  `oaif/register.py:123` `GSDV_DOMAIN` to an existing dashboard domain, so neither forces a new tag
  and neither was renamed.

## 14. What the integrator should treat as the finding, not the paperwork

The disposition exercise produced one structural result worth more than the 80 tokens: **this
repository cannot perform the majority of its own `MAP` proposals, and that is not a scheduling
problem.** 19 of the 30 rows proposed as mappings are deferred because the *content being mapped to
is absent* — no ISO/SAE/ASAM/AUTOSAR/OMG/ETSI edition, no VSS or VHAL catalog, no OEM interface, no
data-space contract. `specification/references.md` requires a `rights` entry on every
version-bearing binding record; the tree holds exactly one binding record, it is a deliberate negative example
(`technology: "Unimplemented example mapping"`, `technology_version: "proposal"`, `classification: "unsupported"`,
`target: null`, no `rights`), and no catalog entry records rights at all; the gate register says
`rights_clearance: NOT_RECORDED` and `global_binding_completion: BLOCKED`. A wave that implements more
uint32 slices without first landing pinned external editions will produce the same 73 executable
slices and the same 22 unmappable mappings. The cheapest next increment in this area is a rights
and edition register, not another binding profile.
