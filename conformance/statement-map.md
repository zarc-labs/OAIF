# Normative statement map and external trace

Status: PROPOSED / REVIEW ONLY / NON-NORMATIVE. This file is the bridge between three identity systems
that currently do not reference each other. Every row here is a measured relation or an explicitly
marked candidate; nothing here admits an obligation, maps a standard, or records a reviewer.

## 1. The problem, measured

| Identity system | Authority | Members | Traces to |
| --- | --- | --- | --- |
| Normative statements | `specification/core.md:110` (§7 register, bullets from `specification/core.md:114` to `:219`) | **106** `OAIF2-NNN` | `specification/requirements.md` rows, which cite test methods by name |
| Specification-suite cases | `tests/*.py` | **1,147** methods (1,144 earlier on 2026-12-26, 1,143 as re-measured 2026-12-25, and 1,138, 1,136, 1,133, 1,127 and 1,106 as re-measured earlier on 2026-12-25, 1,061 as re-measured on 2026-12-24, 949 before owner decision F-6 folded the collection's suites in), `^\s*(?:async\s+)?def\s+(test_\w+)` over the 81 `tests/test_*.py` modules -- the same pattern also matches 7 names in tests/evidence_class_samples.py, which the runner never collects -- so the census is of collected methods | 106 statements, via `tests/test_traceability.py:184` |
| Kit activities | `governance/missions/oaif-3.0.0-global-sdv-mission.md` §18, read by `oaif/tck.py:213` | **20** `TCK-*` cases over 48 fixture files | mission bullets **only** in the `tck` kit; `conformance/tck-statement-map.json` names 34 statements across the 20 activities, declared rather than measured |
| Canonicalisation vectors | `conformance/manifest.json:1` | **35** `OAIF-CAN-NNN` | `tests/test_conformance_vectors.py`, not to any statement |
| §12 verification areas | the owner's directive | 14 | nothing in-tree |

Three measured disconnects make this a gap rather than a relabelling exercise:

1. `grep -rlE "OAIF2-[0-9]{3}" tck/ | wc -l` → **0**. No kit case names a normative statement, and a kit
   case *cannot*: `oaif/tck.py:97` fixes the case record to a closed 13-field set with no field for an
   identifier, and `oaif/tck.py` refuses an unknown field. Measured again 2026-12-25, still 0, and the
   relation is now written beside the kit rather than inside a record the kit refuses to extend:
   `conformance/tck-statement-map.json` names, per activity, the statement rows that state what that
   activity exercises -- 20 activities reaching 34 of the 106 statements and leaving 72 with no kit
   activity named. `tests/test_tck.py` re-derives the activity and case census from the kit's own bytes,
   refuses a citation to an identifier no requirement row defines, refuses a basis the cited row does not
   carry, and refuses the map when it stops matching the 20 `verification_activity` rows the register
   carries. Naming a statement is coverage of text only: the kit's ladder records no run, so every one
   of those 20 rows stays `qualification_status: NOT_RUN`.
2. `grep -rn "OAIF-CAN" specification/requirements.md | wc -l` → **0**. No statement cites a vector; no
   case file under tck/cases/ names a vector either. Measured again 2026-12-25: that direction is
   unchanged, and the other one is now written down -- `conformance/vector-statement-map.json` names, for
   each of the 35 vectors, the statements whose rules that vector's own `normalization_rules` field
   declares. It reaches 3 of the 106 statements (`OAIF2-003`, `OAIF2-050`, `OAIF2-068`) and leaves 103
   naming no vector, which is the coverage figure `conformance/README.md` now states instead of a
   sentence. The relation is derived from vector text against statement text by
   `tests/test_conformance_vectors.py`; it is a declared trace, not an executed verdict, and it admits
   nothing.
3. The 14 §12 area labels are **SECONDARY_ONLY**: searching the 14 labels as written across
   specification/, governance/, conformance/, research/ and tck/ yields hits for only 2 of them
   (`value representation`, `version compatibility`). Reproduce with
   `git grep -niI "unicode representation" b2e702d | wc -l` → 0. Counts are taken against the baseline
   commit `b2e702d` and not against the working tree, because this very document is one of the files that
   quotes the labels.
   No file in this repository contains that list, so this document treats it as an external label set,
   not as repository vocabulary.

## 2. Identifier scheme

### 2.1 Statements

- **Adopted:** `OAIF2-NNN` exactly as `specification/core.md` §7 writes it, zero-padded to three digits,
  allocated once, never reused, never renumbered. A statement's identity is its id plus the bullet text
  at the frozen revision.
- **Proposed, not adopted:** `NS-<file>-<section>-<nn>` for a normative verb that lives outside the §7
  register. Measured population: 24 verbs in `specification/core.md` §1–§6 (8 MUST, 11 MUST NOT, 2
  SHOULD, 3 MAY — `sed -n '1,113p' specification/core.md | grep -o 'MUST NOT\|MUST\|SHOULD\|MAY' | sort | uniq -c`)
  and 33 in `specification/semantics.md` (19 MUST, 11 MUST NOT, 3 MAY) with zero ids in that file.
  Every `NS-*` row is `UNADOPTED` and MUST NOT appear in an ICS claim, because `OAIF2-067` forbids
  claiming conformance to an identifier the register does not state. Adopting one is an edit to
  `specification/core.md`, which this lane does not own and which cascades per `tests/test_traceability.py:226`.

### 2.2 Cases

| Prefix | Meaning | Allocation rule |
| --- | --- | --- |
| `TCK-*` | a kit case, one per mission §18 activity | name is `TCK-` + slug of the bullet; derived at `oaif/tck.py:213`, so it arrives with the bullet or not at all |
| `OAIF-CAN-NNN` | a canonicalisation vector | pinned in `conformance/manifest.json` with its own `sha256` |
| `test_*` | a suite method acting as a case | already bound by `tests/test_traceability.py:184`; re-measured 2026-12-26: 1,147 unique names over 1,178 citation instances, so 21 names serve more than one statement (15 twice, 3 thrice, 2 four times, 1 five times). The three methods added by the SDV correction are `test_boolean_domain_and_rust_edition`, `test_root_validator_canonical_json_and_controlled_yaml` and `test_binding_set_preserves_missing_targets_and_independence_gaps`; their names are cited in the three changed obligation rows. Earlier on 2026-12-26 this row said 1,144 over 1,175 after the publication-boundary fold added `tests/test_status.py::test_publication_boundary_refuses_every_injected_release_state` to `StatusRecordChecks` and OAIF2-027. This row said 1,143 over 1,174 on 2026-12-25, 1,136 over 1,167, then 1,133 over 1,164, earlier on 2026-12-25, 1,011 over 1,042 when it was written, 1,048 over 1,079 on 2026-12-23, 1,061 over 1,092 on 2026-12-24, 1,106 over 1,137 the same day and 1,127 over 1,158 earlier on 2026-12-25, against the same 21 multi-use names and the same multiplicity distribution each time -- the counts move with the suite, the shape of the sharing does not, and section 9 now refuses a row that stops saying so. Both halves are read from the obligation rows in `specification/requirements.md`, which `tests/test_traceability.py:136` parses: the tokens are its `TOKEN` matches per row, counted over the match list rather than a set, so a double assignment stays visible |
| `OAIF-E-N` | an erratum | see `conformance/errata.md` |
| `GAP-<NNN>` | a declared gap in this file | allocated here only, monotonic, never reused |

### 2.3 External-source tokens

Exactly three, plus the existing edition token:

- `OBTAINED_AT=<revision>` — the artifact was fetched and read in the session that wrote the row, with
  the URL quoted in the same row.
- `NOT_OBTAINED — source document not available in this environment; acquisition owner: <role>` — a role,
  never a person.
- `SECONDARY_ONLY — known from the owner's directive text, not from the primary source`.
- `NOT_VERIFIED` — the repository's own edition token, defined at `tests/test_architecture_inventory.py:46`
  and used throughout `specification/references.md`. It means "edition not checked"; it is not a synonym
  for `NOT_OBTAINED`, which means "text never opened".

**Clause-claim rule, adopted not invented.** `tests/test_architecture_inventory.py:45` defines a clause
claim as the word "clause" followed by a digit, and `tests/test_architecture_inventory.py:524` asserts
that `specification/references.md` contains none, on the stated ground that no licensed clause text was
read. This file extends that convention across conformance/: a *clause N* locator may appear only on
a row that also carries `NOT_VERIFIED` in the same row, and an unmapped row says so rather than going
blank. Precedent for the wording is `research/r155-csms-traceability-mapping-2026-12-21.md:61` — "The
regulation text has NOT been read … nothing below cites a clause number, paragraph or verbatim normative
text beyond the public summaries" — and `research/r155-csms-traceability-mapping-2026-12-21.md:126` for
ISO/SAE 21434: "not held, not mapped".

## 3. Direction A — statement to case

The mechanical trace that exists today, with its measured aggregates:

| Statement | Obligation (register §7) | Suite cases cited | Kit case | Vector | Verdict |
| --- | --- | --- | --- | --- | --- |
| `OAIF2-094` | the kit register is re-derived from the tree it claims on | 18 `test_tck_*` names | all 20 implicitly | none | **TRACED** |
| `OAIF2-095` | both directions execute; a mismatched refusal is a forged pass; rungs and deferral stated | 16 `test_tck_*` names (34 distinct across the two rows) | all 20 | none | **TRACED** |
| `OAIF2-067` | no claim against an unstated identifier | 0 kit, suite only | none | none | PARTIAL — the rule exists, nothing enforces statement↔case binding |
| `OAIF2-001` … `OAIF2-106` | — | 1,147 names over 106 rows | **2 rows cite kit methods; 104 do not** | 0 rows cite a vector | **UNBRIDGED** |

Reproduce with
`python -c "import re,pathlib;t=pathlib.Path('specification/requirements.md').read_text(encoding='utf-8');r=dict((m[0],m[2]) for m in re.findall(r'(?m)^\| (OAIF2-\d{3}) \| (.+?) \| (.+?) \|$',t));print([len(set(re.findall(r'test_tck_[A-Za-z0-9_]+',r[k]))) for k in ('OAIF2-094','OAIF2-095')])"`
→ `[18, 16]`.

The reading: the suite side is already bridged — every one of the 1,147 methods is cited by name from an
obligation row, which is what makes lost coverage visible. The kit side is bridged at exactly two
statements, and both of them are *about the kit* rather than about a subject. No statement about timing,
state, resources or performance has a kit-side trace, because the kit's identifiers come from the
mission and the statements' come from the register.

## 4. Direction B — kit activity to statement

Columns are measured except the candidate column, which is derived by searching the register's own
bullet text for the activity's subject word and is marked as a candidate for a human to confirm or
reject. `Register hits` counts bullets of `specification/core.md:114`–`specification/core.md:219`
containing that word; reproduce one row with
`sed -n '114,219p' specification/core.md | grep -ciI determinis`, which returns `0` -- the value the `TCK-DETERMINISTIC_RESULTS` row carries. The window this sentence named before the repair returns `1` for the same stem, and `binding`/`state` return 11 and 30 where the table reads 12 and 35, which is how the column was proved against the repaired range rather than assumed from it.

| Case id | Check (`oaif/tck.py:736`) | Rungs earned here | External deferral | Portable verdict? | Register hits for its subject | Candidate statement |
| --- | --- | --- | --- | --- | --- | --- |
| `TCK-SCHEMA_CONFORMANCE` | `schema_structural` | 1 | — | yes | 9 | `OAIF2-004`, `OAIF2-071` |
| `TCK-SEMANTIC_VALIDATION` | `semantic_rules` | 2 | — | yes | 9 | `OAIF2-072`, `OAIF2-073` |
| `TCK-BINDING_CONFORMANCE` | `binding_record` | 3 | `INDEPENDENT_IMPLEMENTATION_VERIFIED` | partial | 12 | `OAIF2-036`, `OAIF2-040` |
| `TCK-NATIVE_TECHNOLOGY_INTEGRATION` | `native_projection` | 3 | `NATIVE_TARGET_INTEROPERABILITY_VERIFIED` | partial | 6 | `OAIF2-049` |
| `TCK-CROSS_LANGUAGE_INTERCHANGE` | `interchange_reader` | 3 | `INDEPENDENT_IMPLEMENTATION_VERIFIED` | partial | 2 | `OAIF2-098` |
| `TCK-CROSS_IMPLEMENTATION_INTEROPERABILITY` | `published_digest` | 3 | `INDEPENDENT_IMPLEMENTATION_VERIFIED` | partial | 6 | `OAIF2-053`, `OAIF2-062` |
| `TCK-ROUND_TRIP_PRESERVATION` | `envelope_round_trip` | 3 | — | yes | 1 | `OAIF2-099` |
| `TCK-BOUNDARY_CONDITIONS` | `value_range` | 3 | — | yes | 20 | `OAIF2-008`, `OAIF2-007` |
| `TCK-INVALID_INPUTS` | `lexical_source` | 2 | — | yes | 41 | `OAIF2-004`, `OAIF2-006` |
| `TCK-VERSION_EVOLUTION` | `pinned_evolution` | 3 | — | yes | 10 | `OAIF2-005`, `OAIF2-026` |
| `TCK-STATE_TRANSITIONS` | `transition_table` | 2 | — | yes | 35 | `OAIF2-014`, `OAIF2-083` |
| `TCK-TIME_DOMAINS` | `clock_agreement` | 2 | `PHYSICAL_HARDWARE_QUALIFIED` | **no** | 0 for "time domain" | **GAP-001** — `OAIF2-013` is the nearest subject and it names clock kinds, not a measured domain |
| `TCK-RESOURCE_CONSTRAINTS` | `allocation_policy` | 2 | `PHYSICAL_HARDWARE_QUALIFIED` | **no** | 2 | **GAP-002** — `OAIF2-012` declares a bound as a requirement, not a measurement |
| `TCK-INTERRUPTED_INTERACTIONS` | `outage_disposition` | 2 | `NATIVE_TARGET_INTEROPERABILITY_VERIFIED` | **no** | 0 for "interrupt" | **GAP-003** — nearest is `OAIF2-017`, whose word is partition |
| `TCK-RECOVERY_BEHAVIOR` | `recovery_persistence` | 2 | `NATIVE_TARGET_INTEROPERABILITY_VERIFIED` | **no** | 2 | `OAIF2-014` (candidate) |
| `TCK-CONCURRENCY` | `effect_declaration` | 2 | `INDEPENDENT_IMPLEMENTATION_VERIFIED` | **no** | **0** | **GAP-004** — no §7 bullet contains the stem "concurren" |
| `TCK-PRECISION_PRESERVATION` | `exact_rational` | 3 | — | yes | 1 | `OAIF2-008` |
| `TCK-DETERMINISTIC_RESULTS` | `canonical_repeat` | 3 | — | yes | **0** | **GAP-005** — the register says "canonical" and "deterministic" nowhere; `OAIF2-003` is the nearest |
| `TCK-DEFENSIVE_AUTHORIZATION_BEHAVIOR` | `agent_exposure` | 2 | `INDEPENDENT_IMPLEMENTATION_VERIFIED` | **no** | 5 | `OAIF2-020`, `OAIF2-015` (candidate) |
| `TCK-PERFORMANCE_MEASUREMENT` | `measured_envelope` | 3 | `PHYSICAL_HARDWARE_QUALIFIED` | **no** | 0 for "perform" | **GAP-006** — `OAIF2-101` counts records, it does not measure performance |

Counts that must not be restated wrongly, all reproducible:

- `python -m oaif.tck run` publishes `activities_closed_at_reference 9` and
  `activities_deferring_external_evidence 11`. The deferral census by level is 5
  `INDEPENDENT_IMPLEMENTATION_VERIFIED`, 3 `NATIVE_TARGET_INTEROPERABILITY_VERIFIED`, 3
  `PHYSICAL_HARDWARE_QUALIFIED` —
  `python -c "import json,glob,collections;print(collections.Counter(json.load(open(p,encoding='utf-8'))['external']['level'] for p in glob.glob('tck/cases/*.json') if json.load(open(p,encoding='utf-8'))['external']))"`.
- The wave brief describes "6 of 20 activities assert no portable verdict". Measured against the kit's own
  output that figure is 11 deferrals, or 6 only under a narrower reading: 3 deferred to
  PHYSICAL_HARDWARE_QUALIFIED plus 3 deferred to NATIVE_TARGET_INTEROPERABILITY_VERIFIED, or
  equivalently the 6 activities that both defer externally and stop below
  `REFERENCE_IMPLEMENTATION_EXECUTED`. Both readings are given here so the number is not carried forward
  ambiguously; the row's own `PORTABLE` field is what a claim should use.
- No activity is closed at a rung above `REFERENCE_IMPLEMENTATION_EXECUTED`, and `oaif/tck.py:80` caps a
  report at rung 3 by construction.

### 4.1 Declared gaps carried, never promoted

`GAP-001` … `GAP-006` above are the activities whose subject the §7 register does not state in its own
words. A gap is a row with three mandatory fields: the case id, the missing statement, and the reason. It
is not a failure of the kit and not a pending fixture; it is a statement that the kit is executing
against a rule the register has never written. Closing one requires a normative edit (owner-only,
`governance/release-gates.json` records `normative_admission`), not a test.

## 5. Merge rules

1. **Every new normative statement needs at least one case.** A commit adding a bullet to
   `specification/core.md` §7, or adding an `OAIF2-NNN` row to `specification/requirements.md`, MUST add
   in the same commit either a kit case id, a vector id, or at least one `test_*` method name in that
   row's evidence column. A statement whose evidence column names no method is refused at review, and an
   `NS-*`-only statement cannot be claimed at all.
2. **Every new case needs a statement, and today cannot carry one.** The reverse rule is what the map
   actually needs, and it is blocked mechanically: `oaif/tck.py:97` is a closed 13-field set, so a case
   file with a `statements` field is refused as an unknown field. **Proposed**, since this lane may not
   edit oaif/: add one field to `CASE_FIELDS`, one validation that every element resolves to a §7
   bullet, and one register-wide assertion that the set of cited ids equals the set of activities. Until
   that lands, direction B stays CANDIDATE and no ICS may claim a statement from a kit pass.
3. **Adding to the kit is a four-way coupling.** A bullet, a check, a digest pin and a matched refusal
   must arrive together, because `oaif/tck.py:359` refuses a fixture file no input names, `oaif/tck.py:455`
   refuses a case file the register does not list, `oaif/tck.py:463` refuses a fixture tree no case names,
   and each input pins its own `sha256`. This wave therefore proposes fixtures and creates none.
4. **A case that defers is not a case that passes.** Where `external` is non-null, the row's status in any
   derived table is the deferral, never `PASSED`, even though `oaif.tck run` reports `outcomes PASSED` for
   it — the pass is of the declared rule, not of the activity's subject.
5. **Identifiers never change meaning.** A retired statement keeps its id with a superseded marker and an
   `OAIF-E-N` reference; a renumbering is a breaking change under the compatibility record.

## 6. External dimension

Every row is filled or is explicitly out of scope with a reason; none is blank. Acquisition roles are
roles, and every holder is `VACANT`.

| External instrument | Locator status | OAIF statements | Kit cases | Verdict and reason | Acquisition role |
| --- | --- | --- | --- | --- | --- |
| ITU-T SG21 SDV recommendation | `SECONDARY_ONLY` for existence; `NOT_OBTAINED` for text | 0 | 0 | OUT OF SCOPE — no clause text was read in this environment and no OAIF identifier is derived from it | `itu-t-sdv-text-acquirer` (VACANT) |
| UNECE R155 (cyber security / CSMS) | `NOT_OBTAINED`; a public URL for the text is recorded at `research/r155-csms-traceability-mapping-2026-12-21.md:67` as "existence and title only, full text not read" | 0 anchors; `research/r155-csms-traceability-mapping-2026-12-21.md:102` records that no R155 anchor exists in either register | 0 | OUT OF SCOPE — evidence-structure comparison only; `GSDV-50` carries blocker `EXTERNAL_SPECIFICATION_REQUIRED` | `unece-r155-text-acquirer` (VACANT) |
| UNECE R156 (software update) | `NOT_OBTAINED` | 0 | 0 | OUT OF SCOPE — adjacent to R155 but distinct; issue #354 (Uptane, R156 SUMS, ISO 24089) is open, so there is no OAIF side to map to | `unece-r156-text-acquirer` (VACANT) |
| GB 44495-2024 | `NOT_OBTAINED`; the token appears 0 times at the baseline — `git grep -niI "44495" b2e702d \| wc -l` → 0 | 0 | 0 | OUT OF SCOPE — the repository refuses this at the source: `bindings/catalog.json:1761` records that no grammar is authored over unopened national standards | `gb-44495-text-acquirer` (VACANT) |
| GB 44496-2024 | `NOT_OBTAINED` (0 occurrences at the baseline, same command with `44496`) | 0 | 0 | OUT OF SCOPE — as above | `gb-44496-text-acquirer` (VACANT) |
| EU AI Act, Articles 9–15 | `SECONDARY_ONLY` — the article range is named in the owner's directive, not read from the Official Journal | 0 | 0 | OUT OF SCOPE — OAIF models declared interfaces, not a risk-management process; `specification/assurance.md:3` states that no interface declaration establishes regulatory compliance | `eu-ai-act-text-acquirer` (VACANT) |
| ISO 26262 series | `NOT_VERIFIED` edition (`collection/standards-crosswalk.json` family `ISO26262`, conformance `NOT_ASSESSED`, rights `NOT_RECORDED`) | 0 | 0 | OUT OF SCOPE — part and edition not verified from a licensed text; `specification/assurance.md:3` denies that any passing check establishes functional safety | `iso-26262-rights-and-text-acquirer` (VACANT) |
| ISO 21448 (SOTIF) | `NOT_VERIFIED` 2022 catalogue entry only | 0 | 0 | OUT OF SCOPE — catalogue description read, document not read | `iso-21448-text-acquirer` (VACANT) |
| ISO/SAE 21434 | `NOT_OBTAINED`; `research/r155-csms-traceability-mapping-2026-12-21.md:126` says "not held, not mapped" | 0 | 0 | OUT OF SCOPE — named as a required external specification by `GSDV-50`, and still absent | `iso-sae-21434-text-acquirer` (VACANT) |
| ASAM (MCD-2/ODX, OpenX) | `NOT_VERIFIED`; `bindings/catalog.json` records a measured 404/403 audit for one MCD-2 path | 0 direct; `OAIF2-055`, `OAIF2-066` forbid the claim | `TCK-*` none | OUT OF SCOPE, and additionally **prohibited as a claim**: `OAIF2-055` and `OAIF2-066` state that a diagnostic or scenario exercise MUST NOT claim conformance to any ASAM specification | `asam-membership-liaison` (VACANT) |
| AUTOSAR (incl. the requested CAPI 1.0) | `NOT_VERIFIED` for the family in `specification/references.md:17`. The standalone token `CAPI` occurs on exactly two lines in-tree, both locators not readings: `research/global-sdv-coverage-2026-12-18/README.md:73` row `S37` ("AUTOSAR CAPI", `https://www.autosar.org/capi`, kind "Standards initiative") and `:95` (named among the semantic/platform targets). Reproduce: `git grep -cIE "\bCAPI\b" b2e702d` → 2 in one file. No CAPI edition is recorded anywhere in-tree, so "CAPI 1.0" is `SECONDARY_ONLY` from the owner's directive. **That last sentence is superseded as of 2026-12-23 and kept as dated text.** The publisher was read directly: autosar.org/capi titles the page "Common Adaptive Platform Implementation (CAPI)" and describes it as providing "a collaborative code base for software-defined vehicles"; its navigation names a "CAPI 1.0 Release" at /capi/capi-release, and that page's "GitHub Repository" link resolves to github.com/AUTOSAR/capi/releases/tag/v1.0.0, which returns HTTP 200. So an edition exists and is publisher-read — `VERIFIED-EDITION`, the same label reference-provenance row 17 uses for the platform releases — and it is **not** a specification family. The release page states CAPI "follows the widely-used AUTOSAR Adaptive Platform release R20-11 and has already forward-looking compatibility with some R23-11 interfaces" and "implements all 15 core functional clusters including Communication, Execution Management, Logging, and Diagnostics". That is exactly the distinction governance/compatibility.json's own note was reaching for ("an AUTOSAR platform edition, not a CAPI edition"): CAPI's normative anchor is an Adaptive Platform release, so no OAIF clause mapping can be derived from CAPI itself, and the artifact-level state below stays true — nothing was downloaded. | 0 | `TCK-BINDING_CONFORMANCE` is about binding records, not CAPI | OUT OF SCOPE — no CAPI document body was read here, so no clause anchor exists to map; lane `autosar-capi-1-0` in `governance/compatibility.json` is `NOT_OBTAINED` with `evidence: []`. Adjacent but distinct: `research/reference-provenance-2026-12-21.md:83` row 17 does name an AUTOSAR edition (R26-11, Classic and Adaptive) at `VERIFIED-EDITION`, read from the publisher pages by that survey — not re-read here, and it is not a CAPI edition | `autosar-capi-artifact-acquirer` (VACANT) |
| Eclipse S-CORE 1.x | `NOT_VERIFIED` in `specification/references.md:19`. The version is **not** unknown: `research/reference-provenance-2026-12-21.md:85` row 19 records "1.0, shipped 2026-12-15" at `VERIFIED-EDITION`, with the counter-observation that the `score` repository's latest release was `v0.8.0`. So "1.x" is corroborated in-tree at second hand. | 0 | 0 | OUT OF SCOPE — the 1.0 document body was not read here, so no clause anchor exists; catalog row `SCORE` is still `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`, which an edition name on a landing page does not move | `eclipse-score-artifact-acquirer` (VACANT) |
| AAOS / Android Automotive VHAL | `NOT_VERIFIED` in `specification/references.md:33`. `research/reference-provenance-2026-12-21.md:96` row 33 names "Android 17" at `VERIFIED-EDITION` from the cited pages, including the branch token `android17-qpr2-release`. | 0 | 0 | OUT OF SCOPE — an OS release name is not a VHAL interface edition, and nothing was fetched or compiled here; lane `aaos-sdv` is `NOT_OBTAINED` | `aaos-sdv-artifact-acquirer` (VACANT) |
| COVESA VSS / VISS, JASPAR Yoriito, OMG DDS, ISO/IEC/IEEE 42010 | `NOT_VERIFIED` per `specification/references.md` | 0 for conformance purposes | 0 | OUT OF SCOPE — design rationale only; `specification/architecture.md:216` is the model wording for such an alignment | `respective-publisher-liaison` (VACANT) |

**Standing result:** 0 of 14 external instruments have an OAIF-side mapping. That is not a formality —
it means an external conformance claim cannot be assembled from OAIF evidence even in principle today,
because there is no row to cite. The `collection/standards-crosswalk.json` register holds 31
families in the same posture (reproduce:
`python -c "import json;print(len(json.load(open('collection/standards-crosswalk.json',encoding='utf-8'))['families']))"`),
every one with `conformance: NOT_ASSESSED` and `rights: NOT_RECORDED`.

## 7. What is deliberately not done here

- **No new TCK fixture, README or note is added under tck/.** Rule §5.3 makes that a four-way change and
  this lane has no write access to `oaif/tck.py`, `tck/kit.json` or the digest pins.
- **No new `OAIF2-*` row is proposed.** `specification/requirements.md` closes with a prose obligation
  count that `tests/test_traceability.py:226` asserts, so an added row cascades into `specification/core.md`
  §7 and the register's byte ceiling (C-2).
- **No proposed fixture content is quoted as a vector.** The six additions wanted by §6 of the owner's
  working note conformance-10-portable.md — an out-of-tree document, not carried in this repository
  (`git ls-files | grep -c conformance-10-portable` → 0 lines) and therefore unreadable to a later reviewer
  from committed bytes (NFKC and line-separator handling, identity
  normalisation, per-family cardinality, an executable lifecycle trace, evolution legality, and the
  concurrency statement `GAP-004` needs) remain proposals to the owner.
- **No invented clause, article, paragraph or requirement number** for any external instrument, and no
  synthesized identifier that looks like an external scheme.

## 8. Intended checks, not implemented in this wave

`CHECK_NOT_IMPLEMENTED`, in the order a wave-3 author should write them:

1. For every `TCK-*` case id, exactly one §7 identifier is cited by the case record. Assertion wanted:
   `sorted(cited_ids_per_case) == sorted(case_ids)`, joining the existing `OAIF2-095` row. It requires the
   `statements` field proposed in §5.2, so this check is blocked on an oaif/ edit, not on authoring.
2. No `test_tck_*` method name appears in a `specification/requirements.md` evidence column other than
   the rows for `OAIF2-094` and `OAIF2-095` unless a case cites that identifier. This is the merge rule of
   §5.1 pointed at the direction that currently has 103 unbridged rows.
3. Every file under conformance/ matching the clause-claim pattern at
   `tests/test_architecture_inventory.py:45` carries `NOT_VERIFIED` on the same row, and no row in this
   file names a clause of a document marked `NOT_OBTAINED`.
4. The gap ids `GAP-001` … `GAP-006` remain present while the corresponding case carries a non-null
   `external`, so a future promotion of a deferring activity cannot erase the record that it defers.
5. `grep -c` counts quoted in `conformance/*.md` still equal the values a re-run produces, the same shape
   of gate `tests/test_spec_claims.py` already applies to prose numbers. **Landed 2026-12-24 for this file**
   — see section 9 — over the section 1 and section 2.2 figures; items 1 to 4 above stay unwritten, and they
   are the ones blocked on an edit to the `oaif` package rather than on authoring.

## 9. Re-derivation, landed 2026-12-24

Section 8 listed the checks this record wanted and did not have. Its fifth item now exists, and the
machine-readable index those counts describe is committed beside this file.

- `conformance/statement-index.json` — `oaif.conformance.statement-index/1`, one entry per obligation row
  carrying the cited methods, the citation-instance count, the kit-suite methods and any vector tokens, plus
  the section 1 aggregates and the exact recipe that produced each figure. It is written in the corpus's own
  canonical byte form — sorted keys, compact separators, one final LF — so it is digest-identifiable the way
  `conformance/manifest.json` is. It is a projection rather than an authority: the rows in
  `specification/requirements.md` remain the thing being read, and a disagreement between the two is the
  index's fault, never the register's.
- `tests/test_conformance_vectors.py::test_corpus_manifest_digests_are_self_consistent` re-derives that whole
  index from the `specification` tree, the `tests` suite, the `tck` kit and `conformance/manifest.json`, and
  refuses any row or aggregate that disagrees with the bytes, then reads the section 1 and section 2.2 figures
  out of this file's prose and
  refuses any count the tree no longer produces. A probe-control inside the same gate shows the reader sees a
  statement figure moved by one, so the comparison cannot be satisfied by a pattern that matches nothing.
  Three of those four roots are named without a trailing slash on purpose: a directory-shaped code span is a
  citation the publisher honours by serving every tracked file under it, so naming the suite root that way
  would have put the whole suite's bytes on the Pages surface. Owner decision F-11 measures that surface in
  `governance/relocation/owner-decision-request-F-11-surface-budget.md`.

Two properties of that gate are deliberate. The checks joined an existing test instead of a new module
because `tests/test_traceability.py:184` requires every defined test function to be cited by an obligation
row, and writing the gate as a new suite would therefore have meant editing `specification/requirements.md`
— a normative file this lane does not own — to add evidence for its own method names. And the section 12
area count is left unprobed: it is `SECONDARY_ONLY`, so a test comparing a written 14 against a written 14
would report an assurance this tree cannot give. What is asserted instead is that both files still say the
figure traces to nothing in-tree, so no reader can mistake it for a measurement.

This change does move figures, and it moves them only where a re-derivation says so. Re-measured at this
revision the section 1 census reads 106 statements, 1,127 methods over 81 modules,
20 activities over 48 fixtures and 35 vectors. The statement count, the module count, the kit census and
the vector census are unmoved; the method count and both citation figures moved because the traceability
repair of 2026-12-25 cited the 21 fix-wave legs that no obligation row named, and because the vector-map
method that collided by name with the kit-map method in `tests/test_tck.py` was renamed, so one name the
census had to double-count became two distinct ones. Nothing here re-derives a claim from prose: the
figures come from `tests/test_conformance_vectors.py::_derive_index`, which is the same function the
refusing gate runs. Reproduce the reading with
`python -c "import sys;sys.path.insert(0,'.');from tests import test_conformance_vectors as T;print(T._derive_index()[1])"`
and the machine-readable projection with `conformance/statement-index.json`, which is written from that
function rather than hand-edited. The earlier readings are kept above as the dated measurements they were.
The two section 2.2 citation figures had drifted from this suite and are corrected in the row above,
with each superseded pair kept visible as the day's reading it was taken on.

