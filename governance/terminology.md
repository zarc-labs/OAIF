# Terminology authority and term lifecycle

> **Informative record, normative workflow.** The register in §4 records what this repository already
> says; it adds no obligation to the specification. The workflow in §2 and the usage rule in §3 are the
> process this lane proposes for the board to adopt, and they bind nobody until a human adopts them.

**Recorded:** 2026-12-22, actor `DELEGATED_AGENT`. **Review status:** `NOT_RECORDED`. **Effective
status:** `AWAITING_OWNER_APPOINTMENT` — no term in this register can reach `Approved` while the
approver role is `VACANT`, and §5 says plainly what that means for the specification as it stands.

## 1. Why the repository needs this file and why it does not need a new glossary

`specification/interoperability.md:282` already opens a "Terminology" section whose own introduction
states the gap: "The corpus leans on a set of terms of art that no glossary defined." It then defines
twelve terms against the artifact that fixes each meaning
(`specification/interoperability.md:289-351`).

That section stays the **definition authority**. This file does not restate its wording — a second
copy of a definition is a second place to be wrong, which is the failure mode
`oaif/vocabulary.py:1-44` exists to remove for profile names. What this file adds is the missing half:
a status column, an alignment column for external vocabularies, and a lifecycle that says who may move
a term and what an unapproved term may not be used for.

**Single-definition rule.** A term's definition lives in exactly one artifact, named in §4's `source`
column. Any other document that needs the term links to that source. If the two wordings differ,
`governance/authority-model.md` §5 decides which one is operative and a `defect` CR is opened.

## 2. Lifecycle and transition authority

```
Draft ──→ Under Review ──→ Approved ──→ Deprecated
              │                ↑  │          │
              └── rejected ─────┘  └── re-review on change to the defining artifact
```

| Edge | Who may take it | What must exist first |
| --- | --- | --- |
| (none) → Draft | any contributor, with the change | the term appears in, or is proposed for, a tracked artifact; a Draft row names its defining source or says `TO DEFINE` |
| Draft → Under Review | domain lead (or maintainer while the lead is `VACANT`) | scope statement: which artifacts use it, which external vocabulary it may align to |
| Under Review → Approved | **a human approver role only** — domain lead plus one maintainer who is not the author, recorded in a CR | the defining source is committed; the alignment column is filled or explicitly `NOT_OBTAINED`/`SECONDARY_ONLY`; the collision test in §2.1 passes |
| Approved → Under Review | anyone, on a material change to the defining artifact | a `normative` CR; approval lapses rather than persisting through a rewrite |
| Approved → Deprecated | owner decision | a replacement term, a dated record of why, and every normative use rewritten or the section retired |
| Deprecated → Draft | domain lead, on revival with new evidence | — |

No agent may take the `Under Review → Approved` edge, and no agent-recorded acceptance counts as it:
an approval is a human act (`governance/decision-model.md` §4). That is why every row in §4 stops at
`Under Review` or `Draft`.

### 2.1 Collision test before approval

A term may not be approved while the tree uses it in more than one sense unless each sense is named.
`specification/interoperability.md` already does this for **campaign** (two senses, `:300`) and **model
artifact** (three senses, `:317`), and declares a third non-normative: **observation** ("The
specification never defines the word; it is example vocabulary, not a normative term", `:323`). A new
homograph is either disambiguated with a qualified name or it blocks approval. The
`HOMOGRAPH_EXEMPTIONS` map at `oaif/vocabulary.py:145` is the executable precedent: an exemption must
name why it is not a restatement, and a stale exemption is caught because each is asserted to still
address committed content.

## 3. Usage rule

1. A document classified `normative` in `governance/normative-status.json` uses **only Approved terms**
   for anything an implementer must do, refuse or measure.
2. An unapproved term may appear in normative prose only as (a) plain language whose meaning the
   sentence states, or (b) with a forward reference to a register row and its status. It may not appear
   inside a MUST, MUST NOT, SHOULD or MAY.
3. `Draft` and `Under Review` terms may be used freely in `informative`, `rationale` and `historical`
   documents.
4. A term whose alignment column is `NOT_OBTAINED` may not be described as equivalent to, derived from,
   or compatible with the external term it names. Stating "OAIF *profile* is analogous to an ITU-T SDV
   service profile" without the primary text is exactly the prohibited move; the repository already
   refuses the same class of inference for a national grammar it never opened
   (`bindings/catalog.json`, the Korean TTA row around `:1761`).
5. Deprecating a term does not delete its row; the row stays with its date, because a published edition
   still uses it.

## 4. Terms register

Statuses are as of 2026-12-22 and none is `Approved`. `source` is where the meaning is fixed, not where
this row came from. Alignment sources use the campaign's exact tokens; every external vocabulary below
is `NOT_OBTAINED`, so no equivalence is asserted anywhere in this file.

### 4.1 Terms already defined in the specification's own terminology section

| Term | Defining source | Status | Alignment source |
| --- | --- | --- | --- |
| binding | `specification/interoperability.md:289` | Under Review | ASAM SOVD / ISO 17978-3: `NOT_OBTAINED — source document not available in this environment; acquisition owner: regional liaison (Europe)` |
| binding review record | `specification/interoperability.md:295` | Under Review | none proposed |
| campaign (two senses) | `specification/interoperability.md:300` | Under Review | none proposed |
| candidate | `specification/interoperability.md:308` | Under Review | W3C Recommendation Track vocabulary: `SECONDARY_ONLY — known from the owner's directive text, not from the primary source` |
| freeze | `specification/interoperability.md:312` | Under Review | none proposed |
| model artifact (three senses) | `specification/interoperability.md:317` | Under Review | none proposed |
| observation (declared non-normative) | `specification/interoperability.md:323` | Draft — example vocabulary, not eligible for approval as a normative term | none |
| obligation (three senses) | `specification/interoperability.md:328` | Under Review | ISO/IEC/IEEE 42010 "requirement": `SECONDARY_ONLY` |
| profile | `specification/interoperability.md:334` | Under Review | ITU-T SDV terminology: `NOT_OBTAINED … acquisition owner: regional liaison (Europe/Korea, ITU-T SG21)` |
| qualified | `specification/interoperability.md:339` | Under Review | ISO 26262 "qualification": `NOT_OBTAINED … acquisition owner: IPR contact + regional liaison (Europe)` (licensed text) |
| settled verdict | `specification/interoperability.md:344` | Draft — repository-internal process term; not proposed for normative use | none |
| slice | `specification/interoperability.md:349` | Under Review | CAAM "device abstraction": `NOT_OBTAINED … acquisition owner: regional liaison (China)` |

### 4.2 Core semantic terms (defined in prose, no glossary entry yet)

| Term | Defining source | Status | Alignment source |
| --- | --- | --- | --- |
| contract / interface | `specification/core.md:7` (field table), `:67` (member scope) | Under Review | AUTOSAR CAPI: `NOT_OBTAINED — source document not available in this environment; acquisition owner: regional liaison (North America)` |
| member | `specification/core.md:67` | Under Review | none proposed |
| availability (`required` default) | `specification/core.md:67` | Under Review | COVESA VSS availability: `NOT_VERIFIED` per `specification/references.md:15` |
| normalized JSON representation | `specification/core.md:26` | Under Review | RFC 8785: explicitly *not* claimed — `specification/core.md:26` states "This is a declared OAIF representation profile, not a claim of RFC 8785 compatibility" |
| canonical digest (SHA-256) | `specification/core.md:26` | Under Review | none proposed |
| representation profile | `specification/core.md:26` | Under Review | none proposed |
| interaction kind | `specification/core.md:65` | Under Review | none proposed |
| outcome (12 values) | `schemas/interface.schema.json` `$defs/outcome`, `specification/core.md:65` | Under Review | ASAM/ISO 17978-3 execution state: `NOT_OBTAINED … acquisition owner: regional liaison (Europe)` |
| facet (contract-scoped) | `specification/core.md:81` | Under Review | SOTIF "validity": `NOT_OBTAINED … acquisition owner: regional liaison (Europe)` |
| extension key / informational extension | `specification/core.md:93` | Under Review | none proposed |
| `required_extensions` | `specification/core.md:95` | Under Review | none proposed |
| unit (opaque lexical code) | `specification/core.md:63` | Under Review | UCUM named as a *candidate* authority only; `specification/core.md:63` states its edition and code set are not pinned here |
| range (exact endpoints, outward widening) | `specification/core.md:63` | Under Review | none proposed |
| obligation row `OAIF2-nnn` | `specification/core.md:99` | Under Review | none proposed |
| MUST / MUST NOT / SHOULD / MAY | `specification/core.md:5` | Approved only "subject to normative approval", which has not happened → Under Review | RFC 2119 / RFC 8174 — the rare row whose edition provenance is earned: `specification/references.md:13` reads `RFC 2119, RFC 8174 (url)` |

### 4.3 Profile and facet vocabulary

| Term | Defining source | Status | Alignment source |
| --- | --- | --- | --- |
| profile registry (19 profiles) | `schemas/profiles.json` (`profiles`), `specification/profiles.md:3` | Under Review | — |
| facet groups (14) | `schemas/interface.schema.json` `$defs/facets.properties` — `resource, timing, delivery, state, trust, safety, distribution, adaptation, ai, agent, compute, robotics, simulation, diagnostics` | Under Review | SAE J3016 driving modes: `NOT_OBTAINED — source document not available in this environment; acquisition owner: regional liaison (North America)` |
| `safety` profile and facet | `specification/profiles.md:9`, facet semantics from `:27` | Under Review | ISO 21448 (SOTIF): `NOT_OBTAINED … acquisition owner: regional liaison (Europe)`; only a title from a public listing exists — `specification/references.md:49` |
| `trust`, `secure` | `specification/profiles.md` (secure row), `specification/core.md:81` | Under Review | ISO/SAE 21434: `NOT_OBTAINED — … acquisition owner: regional liaison (Europe)` |
| `simulation` profile | `specification/profiles.md:24` | Under Review | ASAM OpenX: `NOT_OBTAINED — … acquisition owner: regional liaison (Europe)` |
| `ai` profile / model artifact reference | `specification/profiles.md:17`, `oaif/models.py` | Under Review | ISO/PAS 8800: `NOT_VERIFIED` per `specification/references.md` |

### 4.4 Vocabulary-mechanics terms (from `oaif/vocabulary.py`)

These are the terms of art the schema-generation story uses; they are currently defined only inside a
module docstring, which is an `informative` artifact, so none is available to normative prose.

| Term | Defining source | Status | Alignment source |
| --- | --- | --- | --- |
| contract profile | `oaif/vocabulary.py:5`, `contract_vocabulary` at `:76` | Draft | — |
| slice profile | `oaif/vocabulary.py:7`, `slice_vocabulary` at `:81` | Draft | — |
| layer profile registry | `oaif/vocabulary.py:7-8` (`wire`/`models`/`native` `PROFILES`) | Draft | — |
| derived block | `oaif/vocabulary.py:67-80` (`Block`), list at `:105` | Draft | — |
| homograph exemption | `oaif/vocabulary.py:145` | Draft | — |
| drift | `oaif/vocabulary.py:258` | Draft | — |
| underived (stray) literal | `oaif/vocabulary.py:267` | Draft | — |
| closed-world vocabulary | `oaif/vocabulary.py:40-43` | Draft | — |
| ordering contract (byte stability) | `oaif/vocabulary.py:32-38` | Draft | — |

### 4.5 Terms this lane introduced

`normative`, `informative`, `rationale`, `historical` (`governance/authority-model.md` §2, Draft);
`suspended` for a conflicting identity claim (`governance/authority-model.md` §5.3, Draft); `CR`,
`CCB`, `standards-tracking`, `domain lead`, `regional liaison`
(`governance/change-control.md` §2 and §4, `governance/decision-model.md` §2, all Draft). None is
approved, and none is used in a normative MUST anywhere except inside `governance/authority-model.md`
§5, which is normative for process only and carries its own forward reference here.

## 5. The finding this register makes unavoidable

Applied literally, §3.1 means **no normative document in this repository currently complies**, because
zero terms are Approved and the `Under Review → Approved` edge requires a human approver that does not
exist. The specification uses `profile`, `binding`, `slice`, `facet`, `obligation` and `qualified`
inside obligation statements — see `specification/core.md:5`, `:67`, `:81`, `:95`.

Two honest options, and this lane takes the second one:

1. Approve the terms now. Refused: an agent cannot approve, and an approval recorded here would be a
   fabrication of the very review the campaign forbids.
2. Record every term as unapproved, state the rule, and let the gap be visible. Chosen, with the
   consequence named: the rule becomes the first work item for a board, and the term rows are the queue.

Reproduce the register's emptiness:
`python -c "import re;t=open('governance/terminology.md',encoding='utf-8').read();print(t.count('| Approved'))"`
→ `0` (the only occurrences of the word are edge names and this sentence's own table header).

## 6. Acquisition queue (one line per external vocabulary)

| External source | Needed for | Status | Role |
| --- | --- | --- | --- |
| ITU-T SG21 SDV terminology | `profile`, `slice`, service-layer terms | `NOT_OBTAINED — source document not available in this environment; acquisition owner: regional liaison (Korea/Europe)` | liaison |
| SAE J3016 | `automation`-adjacent facet language | `NOT_OBTAINED — … acquisition owner: regional liaison (North America)` | liaison |
| ISO 21448 (SOTIF) | `safety` facet, `validity` | `NOT_OBTAINED — … acquisition owner: regional liaison (Europe)`; only a title from a public listing exists (`specification/references.md`) | liaison |
| ASAM SOVD / ISO 17978-3 | `binding`, `outcome`, status model | `NOT_OBTAINED — … acquisition owner: regional liaison (Europe)`; ASAM is a portal with no edition (`specification/references.md:27`) | liaison |
| CAAM "atomic service" / "device abstraction" catalogues | `slice`, service abstraction terms | `NOT_OBTAINED — … acquisition owner: regional liaison (China)`; CAAM has zero word-boundary occurrences in this tree | liaison |
| ISO 26262-8 (licensed) | `qualified` | `NOT_OBTAINED — … acquisition owner: IPR contact` (licensed copy required) | IPR contact |
| W3C Process Document | lifecycle wording borrowed in `governance/maturity-model.md` | `SECONDARY_ONLY — known from the owner's directive text, not from the primary source` | liaison (Europe) |

These rows are what a `defect`-free register looks like when the sources have not been read: a named
acquirer, a loud absence, and a one-line edit when the text arrives. Filling a column with a plausible
paraphrase is prohibited by §3.4 and by the campaign's external-source rule.

## 7. Intended check (`CHECK_NOT_IMPLEMENTED`, wave 3)

* that every term appearing inside a MUST/MUST NOT/SHOULD/MAY sentence of a `normative`-status document
  has an `Approved` row here — expected red today, and that is the point;
* that no row's `source` points at a line that does not contain the term (join against the tracked
  files, like the citation gate at `tests/test_architecture_inventory.py:42` already does);
* that any row whose alignment column is `NOT_OBTAINED` has no assertion of equivalence anywhere in the
  tree;
* that this file adds no definition whose wording duplicates `specification/interoperability.md:289-351`.
