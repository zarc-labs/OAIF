# Tool qualification policy

> **Informative.** This document states no obligation on an implementer of OAIF and qualifies nothing.
> It records what this repository's tools can and cannot be used as evidence for, and what it would take
> for that to change.

**Recorded:** 2026-12-22, actor `DELEGATED_AGENT`, baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c`.
**Review status:** `NOT_RECORDED`.

## 1. The plain statement first

OAIF makes **no safety claim today** and this file does not create one.

* Conformance evidence is not a safety qualification. A passing check in this repository demonstrates
  that a declared document satisfies a declared structure under a declared tool version. It does not
  demonstrate that a system is safe, that a function is free of unreasonable risk, or that anything is
  fit for deployment. `specification/assurance.md:3` says the same thing about the whole project: "OAIF
  is not an assurance certificate… No interface declaration or passing authoring check establishes
  functional safety, regulatory compliance, security certification or product acceptance."
* **Downstream safety assessment stays separate and stays the consumer's.** The register in
  `specification/assurance.md` ("Safety work products this repository does not provide") lists the
  safety plan, item definition, HARA, FSC, TSC, dependent failure analysis, safety case, safety
  validation, functional safety assessment and safety manual as `NOT_APPLICABLE` or `NOT_RUN` here, each
  with "Where it must come from" naming the implementing organisation. `NOT_APPLICABLE` in that table is a
  statement about repository scope and is "not an exemption granted to any consumer".
* Nothing about tool qualification changes that boundary. A qualified tool would produce better-*attested*
  conformance evidence; attested conformance evidence is still not safety evidence. The two are different
  arguments about different things, and no amount of rigor on one side converts into the other.

## 2. Why the tool results here cannot be acceptance evidence

Measured at this baseline, reproducible in one command:

```
python -m oaif binding-catalog
```

| Field | Value |
| --- | --- |
| `catalog_entries` | 120 |
| `executable_slices` | 73 (`executable_slices` in `governance/compatibility.json` — the count of rows of `bindings/catalog.json` declaring `state` == `EXECUTABLE_SLICE`) |
| `planned_not_tested` | 47 (`PLANNED_NOT_TESTED` in the same field) |
| `device_exercised_slices` | **0** |
| `absence_refuted_slices` | 3 |
| `fully_qualified` | **0** |
| `qualification` | `NOT_ASSESSED_BY_REFERENCE_TOOL` |
| `completion` | `BLOCKED` |

**Where that `BLOCKED` actually lives, and where it does not.** The `release_eligibility` field is a key
of the **in-memory report** that `assess()` in `oaif/qualification.py` and `verify()` in
`oaif/baseline.py` return; the committed freeze manifest `governance/baseline-4.0.0.json` has no such key.
Read its own top level and the disposition field the artifact does carry is `status`, whose value at
this revision is `FROZEN_REVIEW_CANDIDATE`. An earlier draft of this section pointed a reader at the
manifest for `release_eligibility`; this correction records that the manifest does not hold it, in the
same terms `governance/evidence-retention.md` uses. Nothing here is an approval, and no figure in the
table above converts into one: `status` names the state of a frozen review candidate, not a verdict on
qualification.

Three consequences, each tied to a number above:

1. **`DEVICE_EXERCISED` appears nowhere in the catalog.** It is a legal value — one of four at
   `schemas/binding-catalog.schema.json:63` — and its definition at `:68` requires that "the proof
   reaches the target's own device, accelerator, adapter or bus, so it can only settle on qualified
   hardware". Zero of 120 rows claim it (`grep -c DEVICE_EXERCISED bindings/catalog.json` → `0`).
   Every executed slice is host-side: 70 rows declare `HOST_BINDING_ONLY`, 3 declare `ABSENCE_REFUTED`,
   47 declare `NO_SLICE_RECORDED`. A tool run on a host therefore proves a host-side property, and no
   tool result in this tree reaches a target.
   *Note the axis distinction, because conflating it is the common error:* the 73 "executed" rows are
   70 host-binding plus 3 absence-proofs. An absence proof records that a dependency the runner does not
   have was refused; it exercises no device capability. It is not a stronger grade of the same evidence.
2. **No binding is fully qualified.** `qualification_state` is `NOT_ASSESSED_BY_REFERENCE_TOOL` for all
   120 entries, and `oaif/qualification.py` answers at best `EVIDENCE_PRESENT_REVIEW_REQUIRED` (`:676`)
   with `"approval": "NOT_ASSESSED", "release_eligibility": "BLOCKED"` (`:688`). The intake's
   self-description in `specification/assurance.md` is blunt: "no output of this tool is an approval,
   certification, independent review or release authorization."
3. **The gate's nonzero exit is a deliberate refusal, not a pass.** `oaif/__main__.py:67` declares the
   `--require-complete` flag on `binding-catalog`, and `:306` returns 2 when `completion != "COMPLETE"`.
   Measured: `python -m oaif binding-catalog --require-complete >/dev/null 2>&1; echo $?` → `2`, while the
   same command without the flag exits 0. The tool exits 0 on a catalog whose completion is `BLOCKED`
   because it is reporting, not approving. Any pipeline that treats "exit 0" as "accepted" is reading a
   status as a verdict — which is the same category error `specification/core.md:89` warns about from the
   other direction: "The refusal is the normative result; the diagnostic is not."

Register-side, the same shape: `governance/completion-register.json` holds 477 rows at this tip (476 at
`b3ee4be`), of which 476 are `qualification_status: NOT_RUN` and 1 is `BLOCKED_EXTERNAL`, and 397 rows
carry an empty disposition —
verify with
`python -c "import json,collections;r=json.load(open('governance/completion-register.json'))['rows'];print(len(r),collections.Counter(x['qualification_status'] for x in r),sum(1 for x in r if not x['disposition']))"`.

## 3. What a tool result in this repository may be cited for

| Claim | Supportable today | Basis |
| --- | --- | --- |
| "this document parses and validates against `schemas/X`" | yes, as a host-side result with tool version and revision named | the checker's own refusal paths |
| "this slice exercised an in-process or loopback exchange" | yes, for the 73 `EXECUTABLE_SLICE` rows, host-side only | `evidence_basis` per row |
| "this binding is qualified" | **no** — `fully_qualified: 0` | §2 |
| "this tool output is acceptance evidence for a safety case" | **no** | §1, `specification/assurance.md` |
| "a device, controller, bus or accelerator behaved as declared" | **no** — `device_exercised_slices: 0` | §2 row 1 |
| "this check ran independently of its author" | **no** — `independent_review: NOT_RUN` | `governance/release-gates.json` |

A further standing limit applies to *all* evidence here: `governance/release-gates.json` records
`self_attested: true` and `external_pinned_record: false`, with the limitation spelled out in that file —
every gate state is enforced only by expected-value dicts in a test module in the same editable tree, so
one commit can move both the claim and the check. A self-attestation is not an independently verified
record.

## 4. What would change if OAIF ever were safety-relevant

If — and only if — the owner decided that OAIF tooling is used in the development of safety-related
systems, this repository's tools become **software tools in a safety lifecycle** and would need
qualification. The framework for that is ISO 26262-8, and this is where honesty about sources bites:

> `SECONDARY_ONLY — known from the owner's directive text, not from the primary source.` The licensed
> text of ISO 26262-8 was not read in this environment. `specification/references.md` records ISO 26262 as
> "A multi-part series cited here as a series: no part, edition or clause is asserted, because the licensed
> text is not in this repository", and the tree's own convention for an unverifiable clause claim is the
> `NOT_VERIFIED` token paired with the `clause [0-9]` detector at
> `tests/test_architecture_inventory.py:45-46`. The clause and method names below are therefore
> *directions for a future acquisition*, cited as CR-2026-12-003, not quotations of a standard.

**4.1 Confidence of use would have to be determined, not assumed.** Under the pattern the directive names,
a tool's confidence of use rises with (a) the extent to which the tool could generate an incorrect output
silently, and (b) the rigor with which the tool's own qualification is established. Both are arguments
about OAIF's checkers that today have known answers:

* *Incorrect output generated undetected* is high for this tree's core path: `oaif/vocabulary.py:212`
  refuses to regenerate a schema that is not already in the generator's canonical form precisely because
  a generator that also rewrote layout would bury a semantic change in a whole-file diff. The concern is
  real enough that the code handles it.
* *Tool confidence from usage history* is unavailable: the reference checker is single-implementation, the
  suite is self-attested (§3), and `independent_implementations: NOT_RUN` in
  `governance/release-gates.json`.

**4.2 The four qualification methods the directive names**, and what this tree could offer for each
today — all `NOT_RUN`:

| Method | What it would require here | State today |
| --- | --- | --- |
| Requirements-based evaluation of the tool | a tool requirements specification traceable to tests, plus the "tool is correct" argument | none exists; the repo has no tool-requirements artifact |
| Evaluation of the development process | an audited process for the checker's own development | `independent_review: NOT_RUN`; no process artifact binds a requirement ID to a reviewed diff (`specification/assurance.md`) |
| Qualification of an existing tool (prior use) | evidence of use in a comparable project with known results | no external use recorded; consolidated CI runs **every method the suite defines** -- 1,011 `def test_` in `tests/test_*.py` across 75 modules, and the required verdict's own log at `715fecd` reads `Ran 1011 tests in 175.579s` then `OK` -- because owner decision F-6 folded the collection's five unittest suites into `tests/`. 14 methods remain collection-side under `collection-4.0.0/test_fixtures/source_study/test_study.py`, run by `collection-4.0.0/run_checks.py` in the `4.0.0`-scoped lane: reference fixtures, not discovery targets. The row previously read "949 of a 1,011-method total, the other 62 living in collection-4.0.0/", which F-6 made false — census: `python -c "import re,pathlib;rx=re.compile(r'^\s*(?:async\s+)?def\s+(test_\w+)',re.M);f=lambda d,g:sum(len(rx.findall(p.read_text(encoding='utf-8'))) for p in pathlib.Path(d).glob(g));print(f('tests','test_*.py'),f('collection-4.0.0','*.py'))"` → `949 62` |
| Use of an open-source tool with an established case | a documented open-development history and an assessed licence | licence is Apache-2.0 (`LICENSE`), but `rights_clearance: NOT_RECORDED`, so the case is not closed |

**4.3 What would additionally be true before any of it mattered:**

1. `device_exercised_slices` > 0, with the exercise environment, compiler and configuration recorded —
   otherwise the qualification covers a host-side surrogate.
2. `fully_qualified` > 0 and each `trust_and_safety` campaign dispositioned per `oaif/qualification.py`.
3. A gate record pinned outside this tree (signed or externally attested), closing the self-attestation
   limitation §3 names.
4. Annex-of-use language stating which OAIF artifact classes are safety-relevant, because a specification
   document is not one tool: the checker, the generator, the register builder and the conformance vectors
   would each be assessed separately.

Until all four hold, the correct entry in any downstream safety case that cites OAIF tooling is:
**"confidence of use not established; independent qualification required."** Recording it that way is a
service to the consumer, not a shortfall of this repository — the alternative is a number that reads as
assurance and was never one.

## 5. Intended checks (`CHECK_NOT_IMPLEMENTED`, wave 3)

* no governance or specification document may assert that a tool output is acceptance, qualification or
  safety evidence unless a `governance/release-gates.json` gate names the evidence and its provenance is
  not `self_attested`;
* any claim of a device-reaching result must be backed by a catalog row whose `evidence_basis` is
  `DEVICE_EXERCISED` — a condition the tree satisfies zero times today;
* `--require-complete`'s nonzero exit must appear as a failing step in any release pipeline that cites it
  (asserting the exit code is 2 for the current baseline, which is the value measured in §2).
