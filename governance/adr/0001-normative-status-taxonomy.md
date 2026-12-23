# ADR-0001 — The normative-status taxonomy: four statuses, one register row per tracked path

**Status:** Proposed (agent-authored), not ratified.
**Date:** 2026-12-22 · **Decider:** `DELEGATED_AGENT` · **WP served:** WP-01
**Artifact:** `governance/normative-status.json`, `governance/authority-model.md`

## Context

The tree has 560 tracked files and no statement, anywhere, of which of them oblige anything. The words
`normative` and `non-normative` appear in scattered places — `specification/core.md:5` names the schema
the authoritative candidate structure, `governance/README.md` calls the checker and examples "reference
authoring artifacts", `collection-4.0.0/README.md:14` labels fixtures "Non-normative reference
implementations" — and nothing collects them. A reader who wants to know whether a given file can be
cited as a reason for a conformance condition has to infer it per document, which is how a generated
file ends up being quoted as authority.

A classification scheme was needed for the register. The options genuinely available were:

* **A — binary** (`normative` / `informative`), the minimal distinction;
* **B — four statuses**, splitting out documents that *explain* from documents that *record a past
  state*;
* **C — the W3C-style five** (normative, informative, editorial, plus per-section rather than per-file
  marking);
* **D — per-section classification** instead of per-file, which is finer-grained but unregistrable here.

## Decision

**B: `normative`, `informative`, `rationale`, `historical`, keyed per tracked path.**

* `rationale` is separate because research/ is 45 of the 560 paths and the target architecture treats
  it as a *live derivation input* that register rows generate from, not as an archive and not as a
  description of what an implementation must do. A binary scheme would have to call it `informative`
  and lose the distinction that matters most in a dispute: "this describes the rule" versus "this argues
  for the rule".
* `historical` is separate because the migration ledger already decides this way: 20 paths are
  `ARCHIVE` and 1 `SUPERSEDE`, all of them retired test and peer modules. Calling a retired module
  `informative` invites a reader to use it as current evidence; `specification/assurance.md`'s own
  evidence rule ("a superseded finding is corrected by a dated addition beside the original instead of a
  rewrite") is a statement about a *class* of document, so the class needs a name.
* Per-file, not per-section, because the register is keyed by `git ls-files` and must be derivable by a
  command. A per-section scheme would be a hand-maintained second authority over prose, which is the
  failure mode `oaif/vocabulary.py:1-37` was written to remove.
* Every row carries `review_status: NOT_RECORDED`, all 560 of them. This is not a placeholder: a status
  assigned by an agent is a proposal, and the field exists so that no later reader can mistake it for a
  reviewed classification.

## Consequences

* 30 rows are `normative`, 460 `informative`, 46 `rationale`, 24 `historical` — and 460 `informative`
  is the correct shape, not a shortfall. Most of the tree is code, tests, fixtures, generated SDK trees
  and research notes; a classification that made more of it normative would be lying.
* Two `normative` rows (`schemas/interface.schema.json`, `collection-4.0.0/dialect4/schema.json`) carry a
  suspension in their `basis` instead of a winner. The taxonomy needed no new state for that, and it was
  tempting to invent one; §5.3 of the authority model is the mechanism instead.
* The classification must be re-derived when the file set changes. That is a real maintenance cost, and
  `governance/adr/derive-normative-status.py --check` exists so the cost is a rerun rather than a drift
  nobody notices.
* A `CHECK_NOT_IMPLEMENTED` is recorded for wave 3: that every tracked path appears exactly once, that
  every `review_status` is `NOT_RECORDED`, and that no `normative` row lives outside specification/,
  `schemas/`, the two rights records and the declared-suspension exception.

## Amendment, 2026-12-23 (wave 6)

The text above is left as written. Three of its statements are superseded by measurement, each named.

* **Two of the three `CHECK_NOT_IMPLEMENTED` limbs are now gates.**
  `tests/test_normative_status.py::test_ns_the_register_covers_every_tracked_path` asserts the first --
  every tracked path appears exactly once, in both directions, against `git ls-files`, with a control that
  refuses a vacuous pass -- and `test_ns_no_row_records_a_review` asserts the second, that every
  `review_status` is `NOT_RECORDED`. The third limb, that no `normative` row lives outside
  `specification/`, `schemas/`, the two rights records and the declared-suspension exception, **holds but is
  not gated**: `governance/normative-status.json` has 30 `normative` rows, 16 under `schemas/`, 11 under
  `specification/`, plus `LICENSE`, `NOTICE` and `collection-4.0.0/dialect4/schema.json`, the last being the
  declared suspension this record's own Consequences section names. A command for that split is in
  `governance/authority-model.md` §8's correction.
* **"all 560 of them" is a revision-bound figure.** 560 rows at `b3ee4be`, 636 at `31e88e3`, and the count at
  the tip this wave publishes, every one still `NOT_RECORDED`. The invariant is row-set equality with
  `git ls-files`, not a constant; see ADR-0005's later amendment.
* **The consequence counts moved with the row set, in one column only.** This record published 30
  `normative` / 460 `informative` / 46 `rationale` / 24 `historical`. Measured at the tip this wave
  publishes: 30 / 543 / 46 / 24. The `informative` growth is the wave's own new paths plus the previously
  unkeyed remainder of the tracked set, and no row changed status to get there -- which is the point of
  deriving rather than authoring. Reproduce with `python -c "import json,collections;print(collections.Counter(r['status'] for r in json.load(open('governance/normative-status.json',encoding='utf-8'))['rows'].values()))"`.
  The row-set figures come from `git ls-files` and the same file; ADR-0005's later amendment carries both.

