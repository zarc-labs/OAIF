# ADR-0005 — Deriving the normative-status register, and what it deliberately excludes

**Status:** Proposed (agent-authored), not ratified.
**Date:** 2026-12-22 · **Decider:** `DELEGATED_AGENT` · **WP served:** WP-01
**Artifacts:** `governance/normative-status.json` (560 rows), `governance/adr/derive-normative-status.py`

## Context

`governance/normative-status.json` classifies every tracked path. It had to be produced by *some* method,
and the method determines whether the result is auditable:

* 560 rows hand-authored in one sitting would be 560 unreviewed judgement calls, indistinguishable in form
  from 560 guesses, and impossible to re-derive when the file set changes.
* Deriving from path prefixes alone (everything under specification/ is normative, everything under oaif/
  is not) is reproducible but blind: it would have made `specification/architecture.md` normative and
  `governance/baseline-4.0.0.json` informative, both wrong.
* Deriving from the migration ledger's `disposition` and `artifact_class` columns reuses a classification
  that was built with evidence per row, and it keeps this register honest against the ledger by construction:
  the brief requires consistency with those dispositions and forbids silent divergence.

There was also a placement question. The wave-2 write set gives this lane eight files plus `governance/adr/`,
and no `tools/` or `scripts/` path, so a generator had either to live in the ADR directory or not be kept at
all.

## Decision

**Derive, do not author; consume the ledger; keep the derivation next to the decision that created it.**

1. `governance/adr/derive-normative-status.py` holds rules R1–R16 plus an explicit per-path override table.
   Each rule emits both a status and the `basis` string, so **no basis text in the register is hand-typed**: a
   reader who doubts a row reads the rule, not the author's intent.
2. The register consumes the ledger's `disposition` and `artifact_class`. Consequences that follow
   mechanically: all 21 `ARCHIVE`/`SUPERSEDE` paths are `historical`; every `REGENERATE` path is
   `informative`; no row can contradict its own disposition without contradicting the script.
3. Overrides carry their evidence in the basis string. `schemas/interface.schema.json` names
   `specification/core.md:5` and its own `:1458` const plus the rival's `required` set; the two
   `governance/*.json` authored inputs name the absence of a writer; `bindings/catalog.json` names its own
   zero-counts.
4. **The key set is exactly the 560 paths from `git ls-files` at the baseline revision.** This lane's own
   files are *not* rows. They were untracked when the register was derived, and a register that lists its own
   output cannot be reproduced from a clean checkout — the derivation would change the answer. They are
   classified in `governance/authority-model.md` §7 instead, and the register's `limitations` array says so.
5. `review_status` is `NOT_RECORDED` for all 560 rows, with no exceptions. An agent classification is a
   proposal; the field exists so nobody downstream mistakes it for a reviewed determination.
6. Output is 2-space-indented, LF-terminated, sorted-key JSON, matching `oaif/vocabulary.py:189-190`
   (`canonical_bytes`) so the register can later be gated by the same byte-stability approach. `--check`
   compares committed bytes against a recomputation without writing, which is how wave 3 would assert it.
7. The script is hyphen-named (`derive-normative-status.py`) so it can never be imported by accident, and it
   writes exactly one file: its own output. It runs no generator, touches no digest, and — checked against
   the tree's own version gate — introduces no legacy identity token: running the `LEGACY_IDENTITY`,
   `LEGACY_SCHEMA_ID` and `LEGACY_WIT_PACKAGE` patterns from `tests/test_version_authority.py:32-36` over the
   produced JSON returns zero matches, which matters because `IDENTITY_TREES` at `:45` scans governance/.

## Consequences

* The register is 152,570 bytes of derived fact with a printed provenance, and reproducing it is one
  command: `python governance/adr/derive-normative-status.py --ledger <path to migration-ledger-03.csv>
  --check`.
* A new tracked file changes the correct answer without changing the script, which is the desired property and
  also the maintenance burden: after wave 3 lands files, the register must be re-derived and re-pinned, or it
  silently under-reports.
* Ledger coupling means this register inherits the ledger's classification errors. The divergence this lane
  found is recorded rather than absorbed: `specification/architecture.md` is `rationale` here, and
  `governance/authority-model.md` §7 says why the ledger's "normative prose" framing is not used for it.
* Placing a script inside `governance/adr/` makes the ADR directory mixed-content: five decision records plus
  one derivation. That is a deliberate trade of tidiness for auditability, and it is bounded — no other lane
  writes there, `oaif/contract.py:36` `DATA_DIRS` already contains `governance`, and nothing globs that
  directory for `.md` only. If the owner prefers, moving the script to `tools/` is a one-line change in the
  register's `generated_by` field plus this record.
* The exclusion of this lane's own files is a known, stated incompleteness: after commit, the tree has 574
  tracked paths and the register still has 560 rows. Any check added in wave 3 must compare against the
  baseline set or re-derive, not assume equality with `git ls-files` at HEAD.


## Amendment, 2026-12-23 (wave 6)

This record is left as written above; the following supersedes three of its statements and each is
named rather than quietly corrected.

* **The out-of-tree input is now tracked.** "reproducing it is one command: `python
  governance/adr/derive-normative-status.py --ledger <path to migration-ledger-03.csv> --check`" was
  not reproducible by any reader, because that ledger was never committed and exists in no revision:
  `git log --all --oneline --diff-filter=D -- '*migration-ledger*'` returns nothing and `git ls-files |
  grep -c ledger` returned 0 at `b3ee4be`. The default `--ledger` is now
  `governance/relocation/normative-status-ledger-seed.csv`, 549 rows reconstructed from the
  `ledger <DISPOSITION>/<artifact-class>` tag inside each committed row's own `basis` text, and
  `--emit-ledger-seed` rebuilds that file from the register. Verified at `b3ee4be`: rebuilding all 560
  rows in memory through `derive_rows` and comparing row by row returns zero differences in `status`
  and zero in `basis`. The reconstruction records what the register already asserted; it is not
  independent evidence that a disposition was reviewed.
* **The exclusion of a wave's own files is no longer accepted.** The final bullet above instructed a
  future check to "compare against the baseline set or re-derive, not assume equality with `git
  ls-files` at HEAD". Measured on 2026-12-23 at `b3ee4be`, that instruction is what left
  `git ls-files | wc -l` at 634 with 62 of those paths carrying a status in no document at all — the
  §6.1 prose list named 17 of them and the register held none. `governance/normative-status.json` is
  now keyed to the tracked set, so the row count and the tracked count are equal by assertion, and the
  560 inherited rows keep the status and basis they were given: the refresh added rows and relabelled
  none. Five rows whose keys named the `collection-4.0.0/test_*.py` locations owner decision F-6 moved
  on 2026-12-22 dropped out, and their moved counterparts appear under their current paths.
* **A check now reads the register.** `tests/test_normative_status.py`, obligated as OAIF2-106,
  asserts coverage in both directions, rebuilds the rows from tracked inputs with a tampered-seed
  control, refuses any row that records a review, and refuses a regeneration that loses the
  `PENDING OWNER DECISION F-1` annotation from the native family's basis. It asserts none of the
  statuses is correct. `governance/authority-model.md` §6.4 carries the dated census.
