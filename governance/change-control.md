# Change control board and change-request process

> **Informative as to people, normative as to process.** No person is named here and none can be:
> every membership slot is `VACANT`, and this process has no power until it is ratified. Its effective
> status is `AWAITING_OWNER_APPOINTMENT` (see `governance/decision-model.md` §8).

**Recorded:** 2026-12-22, actor `DELEGATED_AGENT`, baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c`.
**Review status:** `NOT_RECORDED`.

## 1. Scope

A change request (CR) is the only record that may carry a disposition against a tracked artifact. CRs
cover the whole tree, including the frozen candidate: `CONTRIBUTING.md` already states that accepting a
dependency update "is an owner decision under freeze change control" and that "opening the pull
request is not acceptance of it". This file makes that machinery concrete.

Wave 2 implements no automated CR check. §8 states the assertions wave 3 should enforce.

### 1.1 CCB composition, by role

The Change Control Board is the deliberative body for every class in §4 except `editorial`, which stays
with maintainers under lazy consensus. Membership is defined by role because no person may be recorded
here (`governance/adr/0003-approver-names.md`).

| Seat | Count | Holds | Occupancy |
| --- | --- | --- | --- |
| Chair (rotating maintainer) | 1 | agenda; no vote on the seat's own change; casts no tie-breaking vote on a `normative` or `interface-breaking` item | `VACANT` |
| Maintainers | ≥3, none an author of the item under review | quorum body for every class | `VACANT` as an appointed set; `@zarc-labs/maintainers` is the routing handle in `CODEOWNERS:2` |
| Domain lead for each affected domain | 1 per domain named in `governance/capability-matrix.json` (8 domains) | first reading of an in-domain item; owns its `standards-tracking` CRs | `VACANT` × 8 |
| Release manager | 1 | presents gate state; may not authorize what they execute | `VACANT` |
| IPR contact | 1 | required seat for `rights` and for any `standards-tracking` item needing a licensed text | `VACANT` |
| Security contact | 1 | required seat for `security` | `VACANT` |
| Owner | 1 | decides `interface-breaking`, `release-gate`, `conflict` and `rights` outcomes | holds the repository; not recorded |
| Recording secretary | 1 | minutes, CR field updates, disposition dates | may be `DELEGATED_AGENT`; records no approval |

* **Quorum** — chair or acting chair, two maintainers, and the domain lead of every affected domain. An
  affected domain with a `VACANT` lead still needs quorum from the remaining seats, and the minutes state
  that the domain was unrepresented rather than treating the gap as consent.
* **Recusal** — an author may not sit as approver on their own item; a recused seat is recorded as recused,
  not as absent.
* **Cadence** — once per cycle, plus emergency sessions for `security`. A `standards-tracking` item is
  dispositioned within 30 days of being raised (§7).
* **What the board may not do** — move a gate value in `governance/release-gates.json` without the owner,
  record a human approval on someone's behalf, or declare a term approved while the approver role is
  `VACANT`.

Because every seat except the owner's is `VACANT`, this board cannot currently convene. That is stated
rather than implied: the process below is complete, the body is not, and §9's CRs are open on that basis.

## 2. The CR artifact

One CR is one record. Required fields — a CR missing any of them is not open, it is malformed, and a
malformed CR does not count against a release gate.

| Field | Meaning | Allowed values |
| --- | --- | --- |
| `id` | stable identifier | `CR-<cycle>-<nnn>`, never reused |
| `title` | one line | free text |
| `opened` | date the CR was raised | `YYYY-MM-DD`, real dates only |
| `actor` | who raised it | `DELEGATED_AGENT`, `OWNER`, `MAINTAINER`, `DOMAIN_LEAD`, `CONTRIBUTOR` |
| `class` | §4 | one of the §4 classes |
| `affected_paths` | paths this CR can change | repository-relative paths or a glob |
| `trigger` | what made this necessary | measured fact, external publication, defect, request |
| `proposal` | the change sought | one paragraph plus the artifact that shows it |
| `impact` | normative, structural, compatibility, tooling, rights | per-axis: `none` / `stated` / `breaking` |
| `duplicate_of` | canonical CR id, or empty | §5 |
| `disposition` | §3 | `OPEN`, `IN_REVIEW`, `ACCEPTED`, `REJECTED`, `DEFERRED`, `CLOSED-FIXED`, `SUSPENDED` |
| `blocks_release` | whether §6 counts it | `true` / `false`, with the reason |
| `decision_record` | where the outcome lives | a path in governance/, or `NOT_RECORDED` |
| `approver` | the human acceptance | `NOT_RECORDED` until a human records it themselves |
| `approval_date` | the human date | `NOT_RECORDED` until a human records it themselves |

The last two rows exist because of a standing campaign rule: a CR is never credited with a human
reviewer, approver or sign-off that did not happen. `DELEGATED_AGENT` actions are recorded with the
real date; human fields stay `NOT_RECORDED`. This is written up in
`governance/adr/0003-approver-names.md`.

## 3. States

```
OPEN → IN_REVIEW → { ACCEPTED | REJECTED | DEFERRED | CLOSED-FIXED }
                  ↘ SUSPENDED (conflict: neither side operative, §7 of authority-model)
```

`DEFERRED` requires a named reopening condition; a DEFERRED without one is re-opened to OPEN by the
chair. `SUSPENDED` is only for a disagreement between two claimants of equal standing, and while a CR
is SUSPENDED the claims it names are not operative for conformance.

## 4. Change classes and the approval matrix

| Class | Covers | Deliberation | Acceptance needed | Target |
| --- | --- | --- | --- | --- |
| `editorial` | wording, links | lazy consensus, 72 h | 1 maintainer | 1 week |
| `defect` | a wrong measured statement, a failing gate, a broken link in a register | lazy consensus | 1 maintainer; author may not self-accept | 2 weeks |
| `non-normative` | research, examples, registers, generated records | lazy consensus, 72 h | 1 maintainer + domain lead if in-domain | 2 weeks |
| `normative` | `specification/*.md`, `schemas/*.schema.json`, `schemas/profiles.json`, approved terms | consensus, else vote | owner + 2 maintainers, none an author | 1 cycle |
| `conflict` | two artifacts claiming one identity or one rule (§5.3) | named, minuted | owner decision; suspension until then | blocking |
| `compatibility` | a change a prior reader would feel | full review window, wide review encouraged | owner + 2 maintainers | 1 cycle |
| `interface-breaking` | a `required` set, an identity token, a vocabulary member | two-thirds vote after the window | owner | next major |
| `release-gate` | a gate value in `governance/release-gates.json` | evidence-shaped | owner only; an agent may propose, never set | at release |
| `rights` | licence, patent, third-party text | closed | owner + IPR contact | blocking |
| `security` | a vulnerability or embargo | closed | owner + security contact | per `SECURITY.md` |
| `standards-tracking` | §7 | board | domain lead disposition, owner for any external claim | 30 days to disposition, not to closure |

Every acceptance in this matrix is a *role* acceptance. No row may be satisfied by naming a person who
did not record it.

## 5. Duplicate handling

* Search by `affected_paths` and by the trigger, not by title: the same collision is described
  differently by two authors more often than the reverse.
* The **earliest open CR is canonical**; a later one becomes a duplicate and carries its evidence
  across in a dated addition rather than being closed silently. `duplicate_of` is set on the later one.
* A duplicate is still counted for deliberation: two independent reports of one defect raise its
  priority, and the count is recorded on the canonical CR ("raised independently 2×").
* Closing a canonical CR while a duplicate is open is refused; the duplicate inherits the disposition
  or is reopened.
* Two CRs that propose *different* fixes to one defect are not duplicates: they merge into the
  canonical CR as options, and the vote is on the option, recorded with both.
* A CR against a path that no longer exists at the head revision is closed as `REJECTED` with the
  revision named, not left to accumulate.

## 6. The release gate rule

**No unresolved CR that affects the proposed release may stand at the gate.** Made checkable:

* *Affects* means: `affected_paths` intersects the release surface (the package, the schemas,
  specification/, conformance/, bindings/, the freeze manifest), **or** `blocks_release` is
  `true`, **or** the CR's disposition is `SUSPENDED` on an identity token the release declares.
* *Unresolved* means any state other than `CLOSED-FIXED`, `REJECTED`, or an `ACCEPTED` whose
  `decision_record` names the commit that implemented it.
* `DEFERRED` counts as unresolved unless the deferral names a release in which the item lands;
  "later" is not a condition.
* A CR whose `approver` is `NOT_RECORDED` cannot close a gate: an agent-authored acceptance is not a
  human approval, and the release record must show a human who accepted it.
* The gate check emits a list, not a boolean, so the reason a release is blocked survives the meeting.

Applying the rule to the current `4.0.0` candidate, at this baseline: it **fails**. CR-2026-12-001
below is `SUSPENDED` on exactly the identity token the candidate declares, so the gate is closed by
the first clause. Independently, at this baseline `git tag | grep -i "4\.0\.0"` returned nothing (exit 1)
against 41 tags whose only release-shaped ones are `v1.0.0` and `v3.0.0`: no `v4.0.0` tag, no release record,
and `release_authorization: NOT_GRANTED` — a value the owner moved to `GRANTED` on 2026-12-26 by
`governance/owner-decisions-2026-12-26.md`, which mints no tag and records no approver; this document moves no gate, accepts no CR and creates no release.

## 7. Standards tracking

A twelfth class the directive asks for, and the one most likely to rot.

**Trigger.** ITU-T, AUTOSAR, ISO, IEC, ASAM, UNECE, SAE, or a regional body (SAC/TC114, CAAM-derived
work, JASPAR, ETRI/TTA, an Eclipse SDV WG output) publishes, amends, withdraws or re-issues a document
that OAIF cites, maps against, or intends to align terminology with. Also triggered by the discovery
that OAIF asserted something about such a document that was never read — which is the ordinary state
of this register today.

**Rules.**
1. A tracking CR is opened within 30 days of the board learning of the publication, and it is opened
   even when nobody has read the document; the CR's first content is the acquisition request.
2. The CR names the publisher, the exact identifier, the edition or version, and the access route. A
   rolling portal is not an edition: `specification/references.md` says so of AUTOSAR and ASAM, and its
   `(url)` / `(catalogue YYYY-MM-DD)` provenance rule is the form a tracking CR must reach.
3. Until the primary text is in hand, every assertion derived from it carries
   `SECONDARY_ONLY — known from the owner's directive text, not from the primary source`, or
   `NOT_OBTAINED — source document not available in this environment; acquisition owner: <role>`.
   Inventing a clause number, an identifier or a requirement count is prohibited.
   `specification/references.md` records two defects of precisely that shape that had to be answered as
   unfounded rather than corrected.
4. Disposition is one of: `no-impact`, `terminology`, `mapping`, `alignment-obligation`,
   `blocking-conflict`. `alignment-obligation` and `blocking-conflict` are D7/D3 acts: only the owner
   may state that OAIF aligns with anything (`research/standards-body-alignment-2026-12-21.md:9`
   already forbids the repository from implying such a claim).
5. A dispositioned CR links the row in `specification/references.md` or `bindings/catalog.json` it
   changes, and the register moves from `NOT_VERIFIED` to a dated provenance in the same commit.
   `NOT_VERIFIED` is a finding and stays until evidence replaces it.
6. The board reviews open tracking CRs every cycle. Stale ones are escalated per
   `governance/decision-model.md` §7 rather than silently deferred.

## 8. Intended checks (`CHECK_NOT_IMPLEMENTED`, wave 3)

* every file under a CR register dir parses with all fourteen §2 fields present;
* no CR has an `approver` or `approval_date` value while the campaign rule requires `NOT_RECORDED`
  (the positive control being that a CR naming a person fails);
* a release refuses to build while any CR with `blocks_release: true` or `disposition: SUSPENDED`
  names an identity token present in the release surface;
* every `standards-tracking` CR older than 30 days has a disposition.
These would join existing `OAIF2-*` traceability rows; no new obligation row is proposed.

## 9. CR register — opened in this campaign

Recorded here because `governance/cr/` is not in this lane's write set; a wave-3 owner may move these
records to their own directory. All were opened on 2026-12-22 by `DELEGATED_AGENT`. Approver and
approval date are `NOT_RECORDED` for every one: none of them has been accepted by a human, and an
agent raising a CR is not a decision on it.

### CR-2026-12-001 — filled template, and a real conflict

| Field | Value |
| --- | --- |
| `id` | CR-2026-12-001 |
| `title` | Two schema documents claim the identity token `oaif/4.0.0` with disjoint required sets; no winner is declared |
| `opened` | 2026-12-22 |
| `actor` | DELEGATED_AGENT |
| `class` | conflict (interface-breaking by consequence) |
| `affected_paths` | `schemas/interface.schema.json`, `collection/dialect4/schema.json`, `collection/dialect4/model.py`, `specification/core.md`, `specification/requirements.md` |
| `trigger` | Measured at baseline: `schemas/interface.schema.json:1456` and `collection/dialect4/schema.json:7` both declare `const "oaif/4.0.0"`; the first requires `['format','id','version','description','members']`, the second `['format','identity','revision','purpose','types','interactions']`. Neither grammar is a superset of the other. |
| `proposal` | Do not pick a winner in wave 2. Both claims are SUSPENDED for conformance effect under `governance/authority-model.md` §5.3; the owner decides which identity the token carries, or issues a union grammar and declares the loss or carrier for each side's unique capability (`$defs/outcome`, `facets`, `profiles` on one side; `ACTION_STATES`/`ACTION_TRANSITIONS`, `PRIMITIVES`, the syntax-class vocabulary on the other). |
| `impact` | normative: stated · structural: breaking · compatibility: breaking · tooling: stated · rights: none |
| `duplicate_of` | (empty) |
| `disposition` | SUSPENDED |
| `blocks_release` | true — the token is the candidate's own identity, so §6's third clause applies |
| `decision_record` | `governance/adr/0002-authority-resolution-order.md`; **corrected 2026-12-23** -- fork F-4 was decided on 2026-12-22 (define a union grammar and prove each side's unique capability has a carrier in it), recorded in `governance/owner-decisions-2026-12-22.md` row F-4, and it is still unimplemented: no union grammar has been written, so this row's `SUSPENDED` disposition and `blocks_release` stand |
| `approver` | NOT_RECORDED |
| `approval_date` | NOT_RECORDED |

### CR-2026-12-001, dated sibling — decided by owner, implemented in a tree, still not closable here

2026-12-23. Two of this row's cells described a state that no longer holds, and neither cell has been
rewritten: `blocks_release` and `disposition` stay as published, because §6's fourth clause makes an
agent-authored closure impossible and this file records no human approver.

* The conflict is **decided**. Owner decision G-1 in `governance/owner-decisions-2026-12-23.md` splits the
  bare token: `collection/dialect4/schema.json` is the sole claimant to `oaif/4.0.0`, and
  `schemas/interface.schema.json` speaks `oaif/3.0.0` as a compatibility grammar. That answers the
  `proposal` cell's first fork ("the owner decides which identity the token carries") and satisfies the
  second limb of `governance/maturity-model.md` D1's criterion — "or the conflict is resolved by a recorded
  owner decision" — which is why D1 carries a dated re-measure there rather than a quiet pass.
* The decision is **implemented in a working tree, not in a closed record**. The retokening is uncommitted
  at the time of writing, no register at this revision attests to it, and its own verification is the suite
  plus a re-published freeze manifest — so this row remains `SUSPENDED` on §6's first clause and the gate
  still fails. The rule itself lives in `governance/authority-model.md` §5.3; `governance/adr/0002` carries a
  dated amendment of 2026-12-23 that records the detector landing and corrects its discriminator.
* What G-1 did **not** do is make the packaged checker read the normative grammar; that is CR-2026-12-007,
  and the coupling this row's identity fork hid — a checker path comparing a grammar segment to a release
  segment — is CR-2026-12-008.

### CR-2026-12-002 — standards tracking: terminology sources

| Field | Value |
| --- | --- |
| `id` / `title` | CR-2026-12-002 — obtain primary texts for six external vocabularies used by `governance/terminology.md` |
| `opened` / `actor` | 2026-12-22 / DELEGATED_AGENT |
| `class` | standards-tracking |
| `affected_paths` | `governance/terminology.md`, `specification/references.md` |
| `trigger` | ITU-T SDV terminology; SAE J3016; ISO 21448 (SOTIF); ASAM SOVD and ISO 17978-3; CAAM "atomic service" and "device abstraction". None is readable in this environment; `specification/references.md:27` leaves ASAM at `NOT_VERIFIED` and its ISO rows carry no part or edition. |
| `proposal` | Regional liaison (role) obtains edition-identified primary text; each term row moves from `NOT_OBTAINED` to `OBTAINED_AT=<revision>` with the URL read. No term is approved from a secondary description. |
| `impact` | normative: stated · structural: none · compatibility: none · tooling: none · rights: stated (licensed text) |
| `duplicate_of` | (empty) |
| `disposition` | OPEN — acquisition owner: regional liaison (Europe for ASAM/ISO, North America for SAE, China for CAAM) |
| `blocks_release` | false; it blocks term approval, not the release |
| `decision_record` | NOT_RECORDED |
| `approver` / `approval_date` | NOT_RECORDED / NOT_RECORDED |

### CR-2026-12-003 — standards tracking: ISO 26262-8 tool qualification

`class` standards-tracking; `opened` 2026-12-22; `actor` DELEGATED_AGENT; `affected_paths`
`governance/tool-qualification.md`, `specification/references.md`, `specification/assurance.md`;
`trigger` the directive's TCL/qualification-method content rests on ISO 26262-8 Clause 11, whose text
is not in this repository — `specification/references.md` records ISO 26262 as a series with "no part,
edition or clause … asserted, because the licensed text is not in this repository"; `proposal` obtain
the licensed part and edition, then replace every `SECONDARY_ONLY` marker in `tool-qualification.md`;
`disposition` OPEN, acquisition owner: regional liaison (Europe) with the IPR contact for the licensed
copy; `blocks_release` false; `decision_record`, `approver`, `approval_date` `NOT_RECORDED`.

### CR-2026-12-004 — governance: approver-name conflict ratification

`class` normative (governance); `opened` 2026-12-22; `actor` DELEGATED_AGENT; `affected_paths`
`governance/change-control.md`, `governance/decision-model.md`, `governance/terminology.md`; `trigger`
the wave-2 directive asks for named approvers and review dates while the standing campaign rule
forbids recording a human reviewer; `proposal` roles fully specified, every person slot
`VACANT`/`NOT_RECORDED`, and the resolution recorded as agent-proposed in
`governance/adr/0003-approver-names.md` — **not owner-ratified**; `disposition` OPEN,
`AWAITING_OWNER_APPOINTMENT`; `blocks_release` true, because §6's fourth clause means no CR closed by
an agent can clear a gate and the board has no members; `impact` normative: stated, rights: none;
`duplicate_of` empty; `decision_record` `governance/adr/0003-approver-names.md`; approver and date
`NOT_RECORDED`.

### CR-2026-12-005 — defect: an informative record contradicts the tree

`class` defect; `opened` 2026-12-22; `actor` DELEGATED_AGENT; `affected_paths`
`@identity tests/test_evidence_classes.py`; `trigger` the comment at `tests/test_evidence_classes.py:167` states
that `specification/semantics.md` section 11 cites a `tests/test_capability_matrix.py` "which the tree
does not contain" and that "the matrix shape is asserted nowhere"; the file exists and holds 22 test
methods (`grep -c "def test_" tests/test_capability_matrix.py` → `22`), and `specification/semantics.md:207`
names it; `proposal` correct the comment, or state which part of the shape rule the existing tests do
not reach — the choice needs the module owner, so it is a CR and not an edit by this lane;
`disposition` OPEN; `blocks_release` false; `approver`/`approval_date` `NOT_RECORDED`.

### CR-2026-12-006 — defect: citation prefixes outside the allowlist are unchecked

`class` defect; `opened` 2026-12-22; `actor` DELEGATED_AGENT; `affected_paths`
`tests/test_architecture_inventory.py`, `governance/authority-model.md`; `trigger` the `CITATION`
pattern at `tests/test_architecture_inventory.py:42` recognises only `oaif, schemas, tests,
specification, governance, research, bindings, conformance, .github`; a citation to
`collection/…`, `docs/…`, `sdk/…`, `examples/…`, `tck/…` or `extensions/…` fails silently — it
is never checked rather than failing; `proposal` widen the alternation, or make a non-allowlisted
`path:line` citation an error; `disposition` OPEN; `blocks_release` false;
`approver`/`approval_date` `NOT_RECORDED`.

### CR-2026-12-007 — defect: the shipped checker validates the compatibility grammar only

`class` defect (tooling, with a release-representation consequence); `opened` 2026-12-23; `actor`
DELEGATED_AGENT; `affected_paths` `oaif/contract.py`, `oaif/composition.py`,
oaif/composition_dimensions.py, `specification/core.md`, `governance/compatibility.json`,
`oaif/__main__.py`; `trigger` measured on this tree: `python -m oaif validate
collection-4.0.0/contracts/*.json` is 25 pass / 0 fail, over
`collection-4.0.0/dialect4/contracts/*.json` it is 0 pass / 25 fail with first refusal `$: 'description' is
a required property`. The cause is one line per lane: `oaif/contract.py:1007` calls
`structural(doc, "interface.schema.json")`, and `oaif/composition.py:93,109` with
`oaif/composition_dimensions.py:92` read `$defs/facets` and `$defs/member` from that same compatibility
schema. So the packaged command is the *compatibility* grammar's checker, while `specification/core.md:5`
names the dialect-4 record language as the one normative grammar — a consumer that follows the normative
sentence cannot validate its own record with the tool this repository ships, and `oaif --help` says nothing
about which grammar it reads. `proposal` two remedies, priced: (a) route a bare `oaif/4.0.0` record to the
normative schema and retarget the composition lane's `$defs` reads, which is a build with its own
acceptance evidence and lands the normative checker inside the package; or (b) state the limit — the
packaged `validate` is the compatibility checker and the normative grammar's checker is
collection/dialect4/check_contracts.py — in `specification/core.md`, the CLI help and
docs/versioning.md, which is a sentence and moves nothing. This wave took neither silently: the
`governance/compatibility.json` amendment of 2026-12-23 records the measured split and names this row.
`disposition` OPEN — owner decision, because (a) changes what the candidate ships and (b) changes what the
candidate claims; `blocks_release` true under §6's first clause (specification/ and the package are both
on the release surface, and the candidate's normative grammar is unvalidatable by its own CLI);
`approver`/`approval_date` `NOT_RECORDED`.

### CR-2026-12-008 — defect: a checker path compared a grammar segment to a release segment

`class` defect (already repaired in this wave); `opened` and `implemented` 2026-12-23; `actor`
DELEGATED_AGENT; `affected_paths` `oaif/composition.py`, `specification/profiles.md`,
tests/test_composition_semantics.py; `trigger` `check_dialect` required every pinned contract's bare
`format` to agree with the profile registry identifier on the major segment. Owner decision G-1 makes that
bare token a *grammar* identity and `schemas/profiles.json`'s `format` a release-qualified
`oaif.profiles/4.0.0` token, so the rule asked two independently governed figures to be equal — the §4
coupling the split exists to remove — and became unsatisfiable rather than merely wrong: every supplied
contract passes through `validate()` (`oaif/composition.py:871`, which forces the compatibility const, so
a document that could satisfy the dialect rule could never reach it. 42 methods across
tests/test_composition_semantics.py, `_scopes`, `_flows` and `_dimensions` failed on the one predicate.
`proposal` and `implementation` the contract half now admits exactly one identity,
`oaif.composition.CONTRACT_GRAMMAR_IDENTITY` derived from `INTERFACE_GRAMMAR_IDENTITY` and never from the registry
token, and refuses anything else: a foreign family, an unreadable major, a qualified satellite token, a
mixing of grammars, and the normative token itself. The registry/composition/authority coherence checks are
untouched, so the change strengthens the refusal set; the previously-accepted shape is now a named test arm
in `test_cp_profile_dialect_mismatch_is_refused`. `specification/profiles.md:54` was amended the same day
with the reason, because the code and the normative sentence must not disagree. `disposition`
IMPLEMENTED-IN-TREE — not `CLOSED-FIXED`, because under §6 a closure names a commit that implemented it and
this work is uncommitted while the register re-publication is still ahead; `blocks_release` false on its
own account (the defect is repaired and covered by tests), and the row is listed so the normative-sentence
change is visible to whoever accepts it; `approver`/`approval_date` `NOT_RECORDED`.

## 10. What is deliberately absent

No CR is marked ACCEPTED, no gate value is moved, no register row is added, and no tag or release is
created. Four of the six CRs above are open and one is SUSPENDED precisely because closing them
requires a human decision this campaign cannot supply.
