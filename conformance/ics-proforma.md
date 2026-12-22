# OAIF Implementation Conformance Statement — proforma

Status: PROPOSED / REVIEW ONLY / NON-NORMATIVE. This is a form, not a certificate and not an
authority. No ICS filed against it has been received, evaluated or accepted; the body that would
receive one does not exist — see `conformance/clause.md` §5. A filed ICS is a self-declaration under
that clause and confers nothing.

## 1. Who may file, and what filing means

Any implementer may file an ICS describing what it can evidence. Filing:

- is not an admission, an approval, a qualification, a certification or a release authorization;
- does not make the filer "OAIF-conformant" as a status, because no such status is defined here and no
  mark exists;
- creates no recipient obligation. `specification/references.md` records that no body has been
  designated to receive such a claim and no tool in this repository evaluates one.

An ICS is worth exactly its evidence column. A proforma filled with plausible values and no digest is
worse than one left largely unanswered, which is why §6 makes the all-`NOT_OBTAINED` filing legal.

## 2. Notation

### 2.1 Requirement class (how much the specification asks)

| Mark | Name | Meaning in OAIF today |
| --- | --- | --- |
| `M` | mandatory | the statement binds every implementation that claims the level named in §4.1 |
| `O` | optional | the statement binds only an implementation that declares the related profile or extension |
| `P` | prohibited | the statement forbids the behaviour; implementing it is a conformance **failure**, not extra credit |
| `U` | unclassified | no class exists in any authority; the default for every row until a classification is authored |

**Measured limit that decides this table.** No `M`/`O`/`P` classification exists anywhere in the
repository today. There is nothing to reproduce because there is nothing to find:
`governance/capability-matrix.json` declares `implementation_status` and `verification_status` per
capability (`oaif/semantics.py:808` and `oaif/semantics.py:809`), not requirement class, and the 35
`CAP-*` entries carry no `mandatory` field. The word "mandatory" in this repository belongs to a
different axis: it is a property of one consumer requirement record
(`schemas/consumer-requirement.schema.json:5`, "mandatory capabilities"), decided per deployment, not a
register-wide classification. Therefore **every `M`/`O`/`P` cell in a filed ICS is `U` until an
authority is authored**, and this file proposes the author rather than inventing the values. Rows
quoted from `specification/core.md` §7 carry the verb the bullet actually uses, which is evidence about
the sentence, not a granted class.

### 2.2 Implementation answer (what the filer does)

Closed vocabulary, reused from the existing matrix states rather than invented: `IMPLEMENTED`,
`PARTIALLY_IMPLEMENTED`, `NOT_IMPLEMENTED` (`oaif/semantics.py:808`).

### 2.3 Evidence answer (what anyone can check)

Closed vocabulary, reused from the ladder at `oaif/register.py:148`: `EVIDENCE_RECORDED` (with a path
plus digest), `PARTIALLY_VERIFIED`, `NOT_RUN`, plus the external-source tokens
`OBTAINED_AT=<revision>`, `NOT_OBTAINED`, `SECONDARY_ONLY` defined in `conformance/statement-map.md` §2.
An `IMPLEMENTED` answer whose evidence answer is `NOT_RUN` is a legal row and an unbacked claim; the
form makes that visible rather than preventing it, because prevention would require an evaluator that
does not exist.

### 2.4 Prohibited notation

An ICS MUST NOT contain: "certified", "accredited", "approved", "registered", "fully compliant",
"complete", "100 %", a compliance mark, a person's name as reviewer or approver, a fabricated CI run id,
a fabricated digest, or an unqualified `clause N` locator (see `tests/test_architecture_inventory.py:45`
and `conformance/clause.md` §7). Presence of any of these voids the filing.

## 3. Header block (all fields mandatory to fill or to mark `NOT_OBTAINED`)

| Field | Value rule | Example of an honest value |
| --- | --- | --- |
| 3.1 Implementation name and version | free text, filer-owned | `example-checker 0.3.0` |
| 3.2 Filing timestamp | real clock time of filing, else `NOT_RECORDED` | `2026-12-22` |
| 3.3 Contract revision claimed against | one of `identities` in `governance/compatibility.json` | `4.0.0` |
| 3.4 Grammar version claimed against | exact token, no prefix match | `oaif/4.0.0` |
| 3.5 Document shape | required because one token names two shapes | `reference-dialect-3` |
| 3.6 Conformance corpus version | `profile_version` of the corpus used | `4.0.0` |
| 3.7 Conformance level | exactly one of `contract-only`, `executable-standard`, `diagnostic` (`conformance/profiles.md`) | `contract-only` |
| 3.8 Technology mapping versions | list, else `NONE_CLAIMED` | `4.0.0` for 73 rows, `NONE_CLAIMED` for devices |
| 3.9 Toolchain actually executed | name and version, else `NOT_RUN` | `CPython 3.12 — checker only; no target compiler` |
| 3.10 **External standard version claimed against** | edition, part and dated source, else `NOT_OBTAINED` | see §5 |
| 3.11 Erratum state consumed | list of `OAIF-E-N` ids (`conformance/errata.md`), else `NONE_PUBLISHED` | `NONE_PUBLISHED` |
| 3.12 Recipient body | role name, `VACANT` | `oaif-ics-recipient (VACANT) — AWAITING_OWNER_APPOINTMENT` |

## 4. Capability and statement sections

### 4.1 The global question

> **Are all mandatory capabilities implemented?**

Allowed answers: `YES`, `NO`, `UNDETERMINED`.

**The correct answer to this question in every filing today is `UNDETERMINED`, and the reason is the
register's, not the filer's:** no mandatory/optional classification exists (§2.1), so the set the
question quantifies over is undefined. An ICS that answers `YES` MUST attach the classification
document it used, identified by path and digest; if it cannot, the answer is void and the row becomes
`UNDETERMINED — no classification authority exists`. This is stated plainly instead of quietly treating
the 8 `IMPLEMENTED` capabilities in `governance/capability-matrix.json` as a mandatory core: measured,
those 8 sit among 25 `PARTIALLY_IMPLEMENTED` and 2 `NOT_IMPLEMENTED`, and every capability's
`verification_status` is `PARTIALLY_VERIFIED` (33) or `NOT_RUN` (2). Reproduce with:
`python -c "import json,collections;d=json.load(open('governance/capability-matrix.json',encoding='utf-8'))['capabilities'];print(collections.Counter(v['implementation_status'] for v in d.values()),collections.Counter(v['verification_status'] for v in d.values()))"`

### 4.2 Capability table skeleton

One row per `CAP-*` id — 35 of them across the 8 domains measured in
`governance/capability-matrix.json`. Column set, with the reference implementation's values shown only
as what this repository declares about itself (they are not a template answer for anyone else):

| Capability | Class | Implementation | Evidence | Known limitation |
| --- | --- | --- | --- | --- |
| `CAP-VALIDATION` | `U` | — | — | — |
| … all 35 … | `U` | — | — | — |
| Totals | — | — | — | 35 rows; 0 classified |

Rules: a `PARTIALLY_IMPLEMENTED` row MUST carry the `limitations` text the filer measured, in the filer's
own words, naming what is not carried. A row with no evidence path MUST NOT be counted toward a level.
The 4 family columns the matrix already keeps apart (`model`, `native`, `wire`, `planned`; measured
over the 140 cells: 5 `FAITHFUL`, 28 `CONDITIONAL`, 51 `REFUSED`, 56 `UNEXERCISED`) are preserved in the
proforma rather than collapsed, because collapsing them is how an ICS starts claiming more than the
matrix does.

### 4.3 Statement table skeleton

One row per identifier of `specification/core.md:99`, `OAIF2-001` … `OAIF2-105`, 105 rows, expanded from
`conformance/statement-map.md`. Columns: identifier, verb as written, class, implementation, case ids
that discharge it, evidence, exclusion reason. Two facts to keep in view:

- 24 further MUST/MUST-NOT/SHOULD/MAY verbs sit in §1–§6 of `specification/core.md` with no identifier
  and no case; they are recorded in `conformance/statement-map.md` as `STATEMENT_WITHOUT_ID`, and an ICS
  MAY NOT claim them.
- Zero `OAIF2-*` ids appear anywhere under `tck/` — `grep -rlE "OAIF2-[0-9]{3}" tck/ | wc -l` → 0 — so
  for a `contract-only` filing the "case ids" column is empty by fact, not by laziness.
  `OAIF2-067` forbids claiming an identifier the register does not state, and nothing here forbids
  claiming one the register states but no case discharges — that gap is closed by the merge rule in
  `conformance/statement-map.md` §5.

## 5. External standard section

An ICS records which external standard version an implementation claims against, and the claim is
severable from OAIF: `conformance/clause.md` §6 makes the two systems independent.

| Standard | Edition/version the filer claims against | Source of that edition | OAIF statements mapped | Permitted OAIF-side wording |
| --- | --- | --- | --- | --- |
| ITU-T SG21 SDV recommendation | `NOT_OBTAINED` | — | 0 | none; do not name it in an OAIF claim |
| UNECE R155 | `NOT_OBTAINED` | — | 0 | none |
| UNECE R156 | `NOT_OBTAINED` | — | 0 | none |
| GB 44495-2024 | `NOT_OBTAINED` | — | 0 | none |
| GB 44496-2024 | `NOT_OBTAINED` | — | 0 | none |
| EU AI Act, Articles 9–15 as named in the owner's directive | `SECONDARY_ONLY` | owner's directive text, not the Official Journal | 0 | none |
| ISO 26262 series | `NOT_OBTAINED` | — | 0 | none |
| ISO 21448 | `NOT_OBTAINED` | — | 0 | none |
| ISO/SAE 21434 | `NOT_OBTAINED` | — | 0 | none |

A filer that *has* the document replaces `NOT_OBTAINED` with `OBTAINED_AT=<revision>` plus the URL it
read, and still gets zero OAIF mappings until `conformance/statement-map.md` gains rows — so the mapping
column, not the edition column, is what gates an external claim. Acquisition roles for the unread
documents are named in that file and in `governance/compatibility.json`; every one is `VACANT`.

## 6. The legal all-`NOT_OBTAINED` filing

This is a complete, admissible filing. It is included because the alternative — a form that pressures a
filer into inventing an edition — is the failure mode this whole wave is written against.

```
3.1  example-checker 0.3.0
3.2  2026-12-22
3.3  4.0.0
3.4  oaif/4.0.0
3.5  reference-dialect-3
3.6  4.0.0
3.7  contract-only
3.8  NONE_CLAIMED
3.9  NOT_RUN
3.10 NOT_OBTAINED — no external standard text obtained by this filer
3.11 NONE_PUBLISHED
3.12 oaif-ics-recipient (VACANT) — AWAITING_OWNER_APPOINTMENT
4.1  UNDETERMINED — no mandatory/optional classification authority exists
4.2  35 rows, all class U, all evidence NOT_RUN
4.3  105 rows, all class U, all implementation NOT_IMPLEMENTED, all case ids []
5    9 rows, all NOT_OBTAINED or SECONDARY_ONLY, all mappings 0
6    Declarations: 1 refusal reproduced (TCK-INVALID_INPUTS, matched token lexical_source);
     35 canonicalisation vectors reproduced; everything else unevidenced.
7    Declared gaps: the 11 deferring kit activities listed below, unedited.
```

Nothing above is a claim of conformance. The filing is valid, published, and says almost nothing —
which is what the evidence supports.

## 7. Deferral section (mandatory content)

An ICS MUST list the kit activities that assert no portable verdict for the level claimed, copied from
`python -m oaif.tck run`. Measured for the reference implementation: 11 of 20 cases carry an external
deferral — 5 to `INDEPENDENT_IMPLEMENTATION_VERIFIED`, 3 to `NATIVE_TARGET_INTEROPERABILITY_VERIFIED`,
3 to `PHYSICAL_HARDWARE_QUALIFIED` — and 9 close at `REFERENCE_IMPLEMENTATION_EXECUTED`. Dropping this
section, or restating a deferred activity as passed because its fixture executed, voids the filing.

## 8. Declaration block

| Field | Allowed value |
| --- | --- |
| Filer statement | "The evidence cited above is the evidence this filer has. It is not an independent review, and no conformance mark is claimed or implied." |
| Human signature | `NOT_RECORDED` — a person slot in this repository's own records is `VACANT` or `NOT_RECORDED`; an agent-authored ICS MUST NOT present itself as human-approved |
| Agent-authored work | actor `DELEGATED_AGENT` plus the real date, and never labelled an approval |
| Witness / lab | role name, `VACANT` |

## 9. Validity rules a future evaluator would apply

1. Header §3 fully populated or explicitly `NOT_OBTAINED`; no blank cell.
2. The §3.3–§3.6 tuple resolves to exactly one row of `governance/compatibility.json`; otherwise
   `REFUSED_UNKNOWN_COMBINATION`.
3. Every `IMPLEMENTED` answer names at least one case id or vector id with a digest.
4. §4.1 answer is `UNDETERMINED` unless a classification authority is cited by path and digest.
5. §5 mapping counts equal the counts in `conformance/statement-map.md`; a larger number is a defect.
6. §7 reproduces the deferral census of the run it cites, byte-for-byte on the numbers.
7. No term from §2.4 appears.

`CHECK_NOT_IMPLEMENTED`: in wave 3 a document-level assertion should enforce rules 1, 4, 5 and 7 for
every file under `conformance/`, and should assert that `governance/compatibility.json` still resolves
each tuple an ICS uses. The assertion belongs to the existing `OAIF2-067` row (claims bind to stated
identifiers) and the existing `OAIF2-095` row (a report states its rungs and its deferred stage and
carries no approval); no new requirement row is proposed here, because the closing prose of
`specification/requirements.md` is itself asserted at `tests/test_traceability.py:226`.

## 10. Owner-gated items

These parts of the ICS cannot become effective without a human decision, and are listed as such rather
than described as done:

- the recipient role at §3.12 — `AWAITING_OWNER_APPOINTMENT`;
- the mandatory/optional classification that §2.1 and §4.1 wait on — `AWAITING_OWNER_APPOINTMENT`;
- any mark, logo or label — no mark policy exists, and `specification/references.md` says a policy needs
  a named authority, a defined process, an appeal path and a rights review.
