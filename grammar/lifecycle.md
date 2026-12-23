# Feature lifecycle and deprecation policy (WP-09)

`normative-status: PROPOSED / NON-NORMATIVE / NOT_VERIFIED`. This document states the lifecycle OAIF
feature records will follow. It does not claim that any of it is enforced: no check in this repository
currently reads a lifecycle state, because none exists to read (§6). No reviewer, approver or sign-off is
recorded anywhere here, and an empty field is honest.

## 1. States

Three states, in one direction. The names follow the capitalisation the repository already uses for
record states (`DEVELOPMENT_CANDIDATE`, `NOT_APPROVED` in `collection-4.0.0/manifest.json`) and the
vocabulary of `grammar/contract-manifest.schema.json` `$defs/lifecycle.state`. That schema was authored
at `schemas/contract-manifest.schema.json` and moved to `grammar/` on 2026-12-22 with its blob unchanged;
both citations in this document follow it.

| State | Meaning | Consumer obligation | Producer obligation |
| --- | --- | --- | --- |
| **Active** | The feature is intended for use and may gain capability. | none beyond the contract itself | a feature record must exist (§5) |
| **Deprecated** | The feature still validates and still means what it meant, and is scheduled to stop existing. | MUST keep working; SHOULD stop new adoption; MUST be told the removal floor when they ask | the twelve-month clock (§2), migration or its absence (§3), the authority statement (§4), and a registry entry (§5) are all mandatory |
| **Removed** | The feature is gone from the grammar, not merely discouraged. | MUST NOT rely on it; a document naming it is invalid, not merely unfashionable | removal eligibility (§6) must have been satisfiable at removal time, and the registry row records when |

Two rules the states must not be allowed to blur:

- **Deprecation never changes meaning.** A deprecated feature means exactly what it meant as Active;
  only its future changes. If the intent changes, that is a new feature and the old one is deprecated
  on its own account. This is the difference between a lifecycle state and a silent redefinition, and it
  is the failure mode the repository's own grammar conflict already demonstrates: `format` currently
  means three different things at once (`grammar/identity-token-model.md` §1).
- **Removal is a grammar act, not a document act.** Removing a feature from prose while the schema still
  admits it leaves the surface declared-but-unusable -- the exact state `facets`, `outcome` and
  `profiles` are in today (`grammar/DECISION.md` §4).

## 2. Minimum deprecation-to-removal window: twelve months

A feature may not be Removed earlier than twelve months after the date it became Deprecated.

- The window is measured from the registry's `deprecated_on` date, not from a release, because releases
  in this repository are not on a fixed cadence and a consumer cannot plan against one.
- `earliest_removal_on` is a required field on a Deprecated manifest row
  (`grammar/contract-manifest.schema.json` `$defs/lifecycle`), so the floor is stated in the record
  rather than derived by each consumer.
- **No shortening path exists in this document.** A security refusal, an external-authority withdrawal or
  an owner decision may justify a different route, but it is not this policy's to grant, and the honest
  statement is that the repository has no incident-response provision for a contract grammar at all.
- Backdating is excluded: the date a deprecation actually happened is the date recorded. Where nothing
  happened yet, the state is Active. This lane records no deprecation, because none has been decided.

## 3. Migration guidance, or an explicit "no migration path" statement

Every Deprecated feature carries one of exactly two values, and the field is required:

- `GUIDANCE_RECORDED` -- and then `migration_reference` is required, naming where the guidance lives.
- `NO_MIGRATION_PATH` -- a complete answer, not a placeholder. Silence is not.

`NO_MIGRATION_PATH` is the more important of the two to make cheap, because it is the one an author will
be tempted to leave out. A deprecated feature with no successor and no path is a normal outcome for an
interface grammar; a deprecated feature whose record says nothing is how consumers find out at removal.

## 4. The external-authority rule

A feature that exists because an external authority names it cannot be deprecated by OAIF alone without
saying which of these is true. `external_authority_state` is required on every Deprecated or Removed
record:

| Value | Statement |
| --- | --- |
| `ALSO_DEPRECATED_AT_AUTHORITY` | The authority has deprecated it too, and the record cites where (`locator` plus `source_status: OBTAINED_AT`) |
| `CURRENT_AT_AUTHORITY` | The authority still maintains it and **OAIF is pre-empting the authority**. This is the row that must be legible, because it means OAIF's contract no longer tracks the document it cites |
| `UNKNOWN_AT_AUTHORITY` | Nobody has read the authority's position. This is the honest default in this environment and it must not be quietly upgraded to `CURRENT_AT_AUTHORITY` |
| `NO_EXTERNAL_AUTHORITY` | The feature is OAIF's own and no external document is behind it |

Why the field is required rather than optional: the external-source rule in this campaign is that no
citation may be asserted from a document nobody opened. A deprecation that reads "deprecated in line with
ITU-T Y.…" without `ALSO_DEPRECATED_AT_AUTHORITY` and an `OBTAINED_AT` citation is an invented claim
about an external document, which is the specific failure §20 forbids. Measured, the state of every such
authority in this environment is unreadable -- `grammar/representation-limits.md` L-28…L-35 are
`NOT_OBTAINED` or `SECONDARY_ONLY` -- so in practice every deprecation of an externally-derived feature
today would have to record `UNKNOWN_AT_AUTHORITY` until the acquisition register is closed.

## 5. The deprecated-feature registry

One register, append-only, machine-readable. The schema fields above are its row shape; the register
itself is **not created by this lane** because the write-set map does not give it one (a JSON register
outside `grammar/` and the single owned schema is not in scope), and constraint C-2 forbids adding a row
to `governance/completion-register.json`. The capacity reason this clause carried -- 267 bytes of headroom
against a 786 432-byte publication limit, where one row costs ~1 042 B -- expired the day it was written:
owner decision F-8 (`e3b7d5e`, 2026-12-22) replaced the derived cap with the independent literal
`oaif/register.py:1637 PUBLICATION_LIMIT = 1_000_000`, and the register measures 789,049 B at `446e1dd`
(2026-12-23), 210,951 B inside it. C-2 therefore binds as the write-set map it is, not as a full page:
this lane has no register write authority, and space was never its only reason.

Registry row, as the manifest schema defines it:

```
identity · state · deprecated_on · earliest_removal_on · removed_on
migration · migration_reference · external_authority_state · conformance_coverage
```

Where the rows must eventually live is a decision this lane states but does not make. Three carriers
exist and each has a measured problem:

| Candidate carrier | Measured state | Problem |
| --- | --- | --- |
| `governance/completion-register.json` | 477 rows at this tip, 476 at `b3ee4be`; `record_classes` = requirement, research_obligation, interface_capability, technology_target, binding, language_sdk, review_finding, verification_activity, qualification_obligation -- **no feature class, no contract class** | 206,141 bytes of headroom at this tip (793,859 B of the 1,000,000 B `PUBLICATION_LIMIT`); "0 bytes of usable headroom (C-2)" was read against the older derived cap of 786,432 B, which owner decision F-8 (`e3b7d5e`, 2026-12-22) decoupled from `MAX_BYTES`; its `implementation_status` vocabulary is `NOT_IMPLEMENTED, PARTIALLY_IMPLEMENTED, IMPLEMENTED, INTEGRATED, SOFTWARE_VERIFIED, INDEPENDENTLY_VERIFIED` -- **it has no Deprecating or Removed state at all**, so the lifecycle cannot be recorded there without a vocabulary change |
| `collection-4.0.0/manifest.json` | carries `feature_ids` (205), `contract_paths` (25), `trace_paths` (13), `scope_review`, `qualification: NOT_ASSESSED`, `approval: NOT_APPROVED`, `status: DEVELOPMENT_CANDIDATE`, `contract_dialect: oaif/3.0.0` | inside collection-4.0.0/, which constraint C-4 closes: `tests/test_layout.py:78-79` does two-way set equality over the tree's paths |
| `grammar/` (this lane) | `grammar/` is authored prose, and this wave implements no automated check | a prose register has no gate, so it rots the way the three-generation `format` token rotted |

Recommendation to the owner, drafted not decided: the registry belongs in a new
`governance/deprecated-features.json` under lane W2-A's authority, with its own schema (this lane supplies
the row shape), because governance/ is the only tree that already carries authored registers with no
closed-inventory test over them.

## 6. Removal eligibility requires conformance coverage -- and the honest finding

A feature is eligible for Removal only when conformance coverage exists that demonstrates the removal
does not break an undeclared consumer: specifically, that some corpus exercises the feature's absence as
well as its presence, and that the coverage is recorded with a version and a digest
(`$defs/corpusPin`: `version`, `case_count`, `coverage`, `covered_identities`).

**Measured at `b2e702d`, no OAIF feature is currently eligible for removal on conformance grounds.** This
is not a pessimistic reading; it is what the TCK and the register say.

| Check | Command | Measured |
| --- | --- | --- |
| Does any TCK case exercise a normative contract? | `python -c "import json,glob;print(sum(1 for f in glob.glob('tck/cases/*.json') if 'org.zarc_labs.oaif.collection' in open(f,encoding='utf-8').read()))"` | **0 of 20**. The tokens `contracts/`, `deprecat`, `removal` and `lifecycle` appear in **none** of the 20 case files |
| How much executable conformance material is there in total? | `python -c "import json,glob;print(sum(len(json.load(open(f,encoding='utf-8')).get('rungs',[])) for f in glob.glob('tck/cases/*.json')))"` | **49 rungs across 20 activities**, one activity per mission §18 item. There is one `TCK-VERSION_EVOLUTION` case (3 rungs) and it uses synthetic fixtures under `tck/fixtures/`, not a normative contract |
| Does that case even claim to cover evolution? | read `tck/cases/TCK-VERSION_EVOLUTION.json` `does_not_demonstrate` | The file itself says: "Compatibility over a release series is not shown: the case proves a pin is checked, not that 1.0.0 and 1.1.0 consumers interoperate", and "No registry, no publication channel and no authority decides that the version bump was allowed in the first place." |
| Does the D4 corpus tie contracts to cases? | key-walk over `dialect4/conformance-corpus.jsonl` (`contract` + `interaction` keys) | **1 of 25** contracts referenced by its 34 study cases |
| Does the completion register hold any contract or feature row? | `python -c "import json,collections;r=json.load(open('governance/completion-register.json',encoding='utf-8'));print(collections.Counter(x['record_class'] for x in r['rows']))"` | **0 of 476** contract-class rows and 0 feature-class rows. Classes present: binding 73, interface_capability 35, language_sdk 13, qualification_obligation 15, requirement 105, research_obligation 80, review_finding 15, technology_target 120, verification_activity 20 |
| Is anything qualified? | `python -c "import json,collections;r=json.load(open('governance/completion-register.json',encoding='utf-8'));print(collections.Counter(x['qualification_status'] for x in r['rows']))"` | `qualification_status`: **NOT_RUN 475, BLOCKED_EXTERNAL 1** -- nothing qualified, nothing waived |

Consequence, stated plainly: **the removal rule is currently unsatisfiable for every feature**, because
there is no conformance coverage of any normative contract to require coverage *of*. Two readings follow
and this document refuses to pick one silently:

1. Removal is blocked until coverage exists, which makes the policy correct and inert.
2. Removal is permitted with `coverage: NONE` recorded and a disclosure, which makes the policy usable
   and turns "requires conformance coverage" into "requires admitting you have none".

Option 1 is what the WP text asks for and is what `$defs/corpusPin.coverage` supports by making `NONE`
and `NOT_MEASURED` expressible without letting either read as satisfied. The owner should note that under
option 1 no feature can be removed in the current release, and that this is a real result of the
measurement above rather than a hedge.

## 7. What this policy does not claim

- It does not claim any feature is deprecated. None is; no decision has been taken, and a date recorded
  here would be invented.
- It does not claim the twelve-month window has ever been honoured or broken, because no deprecation has
  ever occurred. `governance/adr/` holds five ADRs -- 0001 the normative-status taxonomy, 0002 the
  authority resolution order, 0003 approver names against the no-human-reviewer rule, 0004 the
  maturity-ladder thresholds, 0005 register derivation -- plus `derive-normative-status.py`, and
  none of the five takes or refuses a deprecation, so no twelve-month window has been honoured or
  broken on any record here. Re-measured 2026-12-23 with `git ls-files governance/adr/ | wc -l` -> 6,
  the five ADRs above plus `derive-normative-status.py`, and `git ls-files governance/adr/0* | wc -l`
  -> 5 for the decisions themselves: the
  sentence this bullet carried until then said the directory "holds zero ADRs at this baseline",
  which its own census refutes, and this policy's refusal to reconstruct deprecation history does
  not depend on that refusal being empty. `specification/architecture.md:241` refuses to
  reconstruct historical decisions as invention -- the
  same rule applied here forbids back-filling a deprecation history.
- It does not claim the TCK or the 918 value cases constitute removal-eligible coverage. They do not
  cover the contracts (§6), and `conformance/README.md` is explicit that its 35 vectors "pin the
  canonical representation of a document and need no implementation to exist" while "Neither pass implies
  the other".
- It does not promise compatibility across a release series. `TCK-VERSION_EVOLUTION`'s own
  `does_not_demonstrate` is the repository's existing honest statement of that gap.

## 8. Intended check, not implemented in this wave

`CHECK_NOT_IMPLEMENTED:` wave 3 should assert that every row of the deprecated-feature register is
internally consistent and that no row claims more than the coverage data supports:

1. `assertFalse([r for r in registry if r.state == "Removed" and r.removed_on < add_months(r.deprecated_on, 12)])`
   -- the twelve-month floor is arithmetic, not intent, and must be checked as such.
2. `assertFalse([r for r in registry if r.state != "Active" and r.migration is None])` -- every
   non-Active row must say `GUIDANCE_RECORDED` or `NO_MIGRATION_PATH`.
3. `assertFalse([r for r in registry if r.state == "Removed" and r.conformance_coverage in {"NONE","NOT_MEASURED"}])`
   -- the eligibility rule, which under §6 option 1 currently admits no rows at all.
4. `assertFalse([r for r in registry if r.external_authority_state == "ALSO_DEPRECATED_AT_AUTHORITY" and ref(r).source_status != "OBTAINED_AT"])`
   -- the anti-invention rule: you may not attribute a deprecation to an authority you did not open.

Assertion 4 is the one worth keeping even if the rest are deferred. Existing `OAIF2-*` rows in
`specification/requirements.md` cover lifecycle and version-evolution obligations; no new requirement row
is proposed here, per constraint C-1.
