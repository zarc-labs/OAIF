# Safety-attribute vocabulary for contracts — DRAFT proposal, recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT**. Authored 2026-12-21 in branch `gap/issue-357-safety-vocabulary` at
`9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main). Filed against OAIF issue #357
("Safety-attribute vocabulary for contracts: ISO 26262 / 21434 / 21448 / SOTIF / ASPICE",
labels include `owner-gated`). This is a proposal about attribute **names and semantics** a
contract could carry to *reference* functional-safety, cyber-security, SOTIF and process-maturity
evidence. It admits nothing: no `extensions/register.json` row, no catalog row, no schema edit and
no normative obligation is made or implied. Admission of any part of this vocabulary is an
**owner-only** decision; the owner review checkpoint below records that separation.

Non-claims: no ISO 26262 / 21434 / 21448 / ASPICE compliance, conformance, certification,
qualification, assessment or approval is claimed or implied anywhere in this record. No ISO or VDA
affiliation exists or is implied. No safety-standard text was read; every statement about a
standard below comes from the verified industry survey
(`inputs/industry-sdv-stack-survey-2026-12-21.md`, Layer 4, of the 2026-12-21 gap study) or from
this repository's own files, and clause-level content is UNVERIFIED. Safety attributes are
contract metadata, not runtime behaviour: nothing proposed here is a safety monitor, a runtime
enforcement, or a certification scheme (`specification/architecture.md` names "automatically
generated safety cases, ... ISO certification" as a non-goal).

## 1. Reproduced AB-11 probes (measurement, not assertion)

Probe method per issue #357: term count in `json.dumps(bindings/catalog.json)` serialized. Run at
the branch base and re-run against the issue's pinned revision `6724cbac`:

```
python - <<'EOF'
import json
cat = json.load(open('bindings/catalog.json', encoding='utf-8'))
ser = json.dumps(cat)
for t in ['26262','21434','21448','SOTIF','ASPICE','SOME/IP','ISO 15118','zzznotatechnology']:
    print(t, ser.count(t))
EOF
```

Output at `9540a155` (and identical at `6724cbac`, re-derived via `git show
6724cbac:bindings/catalog.json`):

| Term | Count | Reading |
| --- | --- | --- |
| `26262` | 0 | no catalog row names ISO 26262 |
| `21434` | 0 | no catalog row names ISO/SAE 21434 |
| `21448` | 0 | no catalog row names ISO 21448 |
| `SOTIF` | 0 | no catalog row names SOTIF |
| `ASPICE` | 0 | no catalog row names ASPICE |
| `SOME/IP` (positive control) | 6 | probe is not vacuous |
| `ISO 15118` (positive control) | 5 | probe is not vacuous |
| `zzznotatechnology` (negative control) | 0 | synthetic token returns zero |

Catalog census re-measured at the same revision: 120 entries, 73 `EXECUTABLE_SLICE`, 47
`PLANNED_NOT_TESTED`, 0 qualified (re-measure: `python -c "import json,collections;print(collections.Counter(e['state'] for e in json.load(open('bindings/catalog.json'))['entries']))"`).

`specification/references.md` names ISO 26262 (:48), ISO 21448 (:49) and ISO/SAE 21434 (:50) at
series level only, each with edition `NOT_VERIFIED`. The string `ASPICE` appears in that file 3
times, all inside the 2026-12-20 defect note recording a *refused* citation ("version 3.1" without
a part) — it is not a reference entry, and the file itself states that no ASPICE entry was added
because its title, part and edition could not be verified from that host.

**Correction to the issue body.** Issue #357 states `schemas/profiles.json` carries "14 profiles".
Measured: **19 profiles** at both `6724cbac` and the branch base
(`embedded, realtime, safety, secure, stateful, stateless, asynchronous, streaming, distributed,
adaptive, ai, agent, robotics, hpc, accelerated, iot, cloud, simulation, diagnostics`;
re-measure: `python -c "import json;print(len(json.load(open('schemas/profiles.json'))['profiles']))"`).
The `safety` and `secure` profiles exist as described; only the count is corrected. All other
premises of the issue body were reproduced as stated above.

## 2. What already carries safety-adjacent metadata in this tree (measured)

| Carrier | Location | Fields / behaviour |
| --- | --- | --- |
| `facets.safety` | `schemas/interface.schema.json:1017` | `context`, `assumptions`, `failure_response`, `evidence_ref` — all four required, all prose/locator; the schema's own description states the facet is "a documentation record" and asserts no analysis, assurance level, qualification or approval |
| `facets.trust` | `schemas/interface.schema.json` | `identity`, `policy_ref`, `integrity`, `confidentiality`, `audit`, `revocation` |
| `facets.ai.uncertainty` | `schemas/interface.schema.json` | free-text uncertainty declaration (named in the GSDV-48 disposition as a nearest carrier) |
| `facets.simulation.scenario_ref` | `schemas/interface.schema.json` | free-text scenario locator (GSDV-48 disposition) |
| `safety` / `secure` profiles | `schemas/profiles.json` | `safety` requires facets `safety, timing, trust`; `secure` requires `trust` |
| reference checker refusals | `oaif/contract.py:681,692,725,820,957` | physical effect requires `safety`+`timing` facets; best-effort timing refused on physical/safety paths; `failure_response` pinned concrete; AI facet on a physical path requires a safety facet |
| specification stance | `specification/profiles.md:36` | "A reference is a future or existing artifact locator, not evidence of approval... Safety classification and analyses remain independent." |
| requirement row | `specification/requirements.md:22` | OAIF2-016 physical effects require safety and timing constraints |
| campaign bucket | `schemas/qualification.schema.json:171` | `trust_and_safety` qualification campaign |

The string `ASIL` occurs **0** times across `oaif/*.py`, `schemas/*.json` and `specification/*.md`
(re-measure: `grep -rn ASIL oaif/*.py schemas/*.json specification/*.md | wc -l`), matching the
GSDV-47 row of `research/global-sdv-coverage-2026-12-18/dispositions.md`.

Key structural constraint: the facet key set in `schemas/interface.schema.json` is **closed**
(`additionalProperties: false` on the facet node; `:698` records that no `patternProperties` block
exists anywhere in the published schema tree and that a test refuses one). A new safety-attribute
vocabulary therefore **cannot** be added as core facet keys by this record or by an agent; it would
be a normative change to a published model. That is why the sketch in section 4 rides in the
`extensions/` record style as a draft, and why the existing four-field `facets.safety` is treated
as the in-tree anchor rather than replaced.

## 3. Industry anchor (survey summaries only; clause content UNVERIFIED)

From the verified industry survey Layer 4 (public summaries; no standard text read here):

- **ISO 26262 (survey cites 2022, 2nd ed.)** — functional safety; the survey states ASIL
  decomposition pushes interface contracts to carry safety-attribute annotations (safety-related
  communication, FFI). Note: `specification/references.md` holds the edition `NOT_VERIFIED`; the
  survey's edition claim is not re-verified by this record.
- **ISO/SAE 21434 (survey cites :2021)** — cybersecurity engineering; the survey states interfaces
  are explicit cyber artefacts (TARA on interfaces).
- **ISO 21448 (survey cites :2022)** — safety of the intended functionality (SOTIF).
- **Automotive SPICE (VDA QMC, based on ISO/IEC 330xx)** — the survey states interface contracts
  are work products in SYS.3/SWE.4 process lines. Again note: `references.md` deliberately carries
  no ASPICE entry; this record does not add one.

None of these edition claims is verified by this record; `specification/references.md` remains the
authority on what this repository may assert, and it asserts series-level only.

## 4. DRAFT vocabulary sketch (extension-record style, NOT admitted)

Proposed as a future `extensions/` record of kind SEMANTICS (sketch below; `extensions/register.json`
currently holds 4 provisional records, 0 admitted, and this record adds nothing to it). Every
attribute is a **declaration or locator**: names a thing an author asserts or a thing elsewhere, and
never computes, verifies or grants. Design rules inherited from the tree's own stance:

1. A reference is an artifact locator, not evidence of approval (`specification/profiles.md:36`).
2. Never assign a safety classification (ASIL or otherwise) by interface alone — the recorded GSDV-47
   obligation text; classification contexts are *pointers into* an item/HARA analysis, not the
   analysis.
3. No attribute's presence asserts adequacy; the reader must infer nothing from the vocabulary's
   use any more than the existing `facets.safety` description allows.
4. Hardware/HIL obligations stay hardware-dependent and are never a simulated pass.

Attribute groups (draft names; the record-style namespace would be owner-assigned):

| Draft attribute | Kind | Semantics | Nearest in-tree carrier |
| --- | --- | --- | --- |
| `safety_classification_context_ref` | locator | Pointer to the item definition / hazard analysis work product in which this interface's classification context is decided. Declares *where* the context lives; assigns no class. | `facets.safety.context` (prose) |
| `safety_assumption_refs` | locators | Pointers to safety-assumption records this interface rests on. | `facets.safety.assumptions` (prose array) |
| `safe_state_ref` | locator | Pointer to the declared safe state relevant to this interface's consumers. | none (new) |
| `fault_reaction_ref` | locator | Pointer to the declared fault-reaction expectation; complements the pinned `failure_response` string. | `facets.safety.failure_response` |
| `safety_evidence_links` | structured locators | Typed evidence pointers: `{kind, uri, revision}` per item; retrieval, digest-checking and adequacy assessment all stay outside the contract. | `facets.safety.evidence_ref` (single prose) |
| `tara_artefact_ref` | locator | Pointer to the TARA / cyber-risk-analysis artefact in which this interface was analysed (ISO 21434 survey anchor). | none (new; GSDV-50 records TARA-on-interfaces unmapped) |
| `cyber_assumption_refs` | locators | Pointers to cybersecurity assumptions this interface rests on. | `facets.trust.policy_ref` (partial) |
| `odd_ref` | locator | Pointer to the operational-design-condition / ODD record bounding intended functionality (ISO 21448 survey anchor). | none (new) |
| `performance_limitation_refs` | locators | Pointers to performance-limitation analyses (SOTIF survey anchor). | none (new) |
| `scenario_provenance_ref` | locator | Pointer to scenario/validation provenance for the interface's intended function. | `facets.simulation.scenario_ref` |
| `process_evidence_ref` | locator | Pointer to a process work product (ASPICE SYS.3/SWE.4 lines per the survey) evidencing this contract's lifecycle. Declares no capability level and no assessment result. | none (new) |

Deliberately **not** proposed: any attribute that carries an ASIL/CAL value, a capability level, a
risk score, a pass/fail verdict, or an approval. Those are outcomes of analyses this repository
holds no text for and may not assess (issue #357's own non-claims; OAIF2-016's independent safety
assessment is pending).

Illustrative sketch (documentation only — not a schema, not a register row, not admitted):

```json
{
  "_draft_note": "NOT ADMITTED. Illustrative shape only; namespace, admission, schema and vectors are owner acts.",
  "kind": "SEMANTICS",
  "admission_sketch": {"state": "PROVISIONAL_INTENT_ONLY", "outstanding": ["INDEPENDENT_REVIEW", "RIGHTS_EDITION_PROVENANCE", "OWNER_NORMATIVE_APPROVAL"]},
  "attributes": {
    "safety_classification_context_ref": {"type": "string", "meaning": "locator into an item/HARA work product; assigns no class"},
    "tara_artefact_ref": {"type": "string", "meaning": "locator into a cyber-risk-analysis artefact; asserts no security property"},
    "odd_ref": {"type": "string", "meaning": "locator into an ODD record; bounds nothing at runtime"},
    "process_evidence_ref": {"type": "string", "meaning": "locator into a lifecycle work product; asserts no capability level"}
  }
}
```

## 5. Boundaries that stay blocked

- GSDV-47's blocker stands: `EXTERNAL_SPECIFICATION_REQUIRED` (no ISO 26262 edition held) and
  `INDEPENDENT_ASSESSMENT_REQUIRED`. Nothing in this draft substitutes for either.
- GSDV-48 stays `RECORDED_DEFERRED_NEEDS_EVIDENCE`; this draft contributes only the locator sketch
  for its two nearest fields, not a SOTIF mapping.
- No catalog row may carry safety attributes without an owner act (frozen byte surface;
  `governance/baseline-4.0.0.json` is off-limits to direct agent edit; the freeze-manifest republish
  is the branch's last commit and adds no catalog content).
- `normative_admission` is `NOT_APPROVED` (`governance/release-gates.json`); RFC 2119 terms in
  `specification/core.md:5` are "subject to normative approval". This draft therefore uses SHALL /
  SHOULD nowhere as obligation language; it proposes names, not obligations.

## 6. Owner review checkpoint (admission decision separated from drafting)

- **Drafting (this record, agent):** complete as of 2026-12-21; vocabulary names, semantics and
  non-claims are the agent's delegated-decision output.
- **Owner checkpoint (reserved):** (1) whether the vocabulary proceeds at all; (2) namespace and
  admission state of any extension record; (3) whether any catalog row may reference the
  vocabulary; (4) the GSDV-47 obligation text as refined in the companion draft
  (`research/gsdv-47-obligation-refinement-draft-2026-12-21.md`). None of these is decided here,
  and no decision in this record binds the owner.

Companion draft: `research/gsdv-47-obligation-refinement-draft-2026-12-21.md`.