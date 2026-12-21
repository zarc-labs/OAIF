# GSDV-47 obligation-text refinement — DRAFT, recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT**. Authored 2026-12-21 in branch `gap/issue-357-safety-vocabulary` at
`9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main), against OAIF issue #357
(`owner-gated`). This refines the *proposed text* of coverage obligation GSDV-47
("Functional safety interface obligations") from
`research/global-sdv-coverage-2026-12-18/coverage-obligations.csv` row 48. It is a research
proposal only: the CSV row is not edited, no obligation is admitted, and `normative_admission`
stays `NOT_APPROVED` (`governance/release-gates.json`; RFC 2119 terms in `specification/core.md:5`
are "subject to normative approval").

Non-claims: no ISO 26262 compliance, conformance, certification, qualification, assessment or
approval is claimed or implied. No ISO 26262 text was read; the GSDV-47 blocker
`EXTERNAL_SPECIFICATION_REQUIRED` stands and nothing here replaces it.

## 1. The row as recorded (verbatim)

From `coverage-obligations.csv` at the branch base (re-measure:
`grep '"GSDV-47"' research/global-sdv-coverage-2026-12-18/coverage-obligations.csv`):

- title: Functional safety interface obligations
- proposed obligation: "Declare safety assumptions, safety classification context, safe state,
  fault reaction expectations and evidence links; never assign ASIL by interface alone."
- acceptance evidence: "Independent safety review against applicable ISO 26262 work products."
- related candidate: OAIF2-016
- status: `RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED;INDEPENDENT_ASSESSMENT_REQUIRED]`

Cross-references named by the issue: GSDV-48 (SOTIF/AD assurance,
`RECORDED_DEFERRED_NEEDS_EVIDENCE`, `UNMAPPED`) and, per the GAP-REPORT §4 citation of the issue
body, GSDV-50 (security lifecycle evidence, TARA-on-interfaces unmapped, `OAIF2-029`). Both are
referenced here only as anchors; neither row is edited.

## 2. Current in-tree carriers the refinement must compose with (measured)

- `facets.safety` (`schemas/interface.schema.json:1017`): required `context`, `assumptions`,
  `failure_response`, `evidence_ref` — prose/locators; the schema states the facet asserts no
  analysis, assurance level or approval.
- `oaif/contract.py:957-958`: a physical-effect member without `safety`+`timing` facets is refused;
  `:725` pins `failure_response` concrete; `:681` refuses best-effort timing on physical/safety
  paths; `:820` requires a safety facet for an AI facet on a physical path.
- `specification/profiles.md:36`: "A reference is a future or existing artifact locator, not
  evidence of approval... Safety classification and analyses remain independent."
- OAIF2-016 (`specification/requirements.md:22`): physical effects require safety and timing
  constraints; independent safety assessment pending.
- `ASIL` occurs 0 times in `oaif/*.py`, `schemas/*.json`, `specification/*.md` (re-measure:
  `grep -rn ASIL oaif/*.py schemas/*.json specification/*.md | wc -l`).

## 3. Proposed refinement text (DRAFT — not admitted, not normative)

Refinement of the GSDV-47 obligation, decomposing the recorded sentence into four checkable
propositions and one prohibition, each expressed in the tree's own declarative stance (no SHALL /
SHOULD obligation language is introduced by this draft):

1. **Safety assumptions are declared, not derived.** Every contract with a physical-effect member
   declares its safety assumptions (today: `facets.safety.assumptions`); the declarations are
   author statements, and the refinement adds only that a declaration may point at an external
   assumption record (`safety_assumption_refs` in the companion vocabulary draft) without the
   pointer's target being retrieved, checked or credited here.
2. **Classification context is a locator, never a class.** A contract may reference the work
   product in which its safety-classification context is decided
   (`safety_classification_context_ref`); the contract itself carries no ASIL/CAL value, and no
   reader may infer one. This codifies the recorded prohibition — "never assign ASIL by interface
   alone" — as the vocabulary's design rule: the interface names *where* classification lives,
   because classification is an item-level analysis outcome (`specification/profiles.md:36`:
   "Safety classification and analyses remain independent").
3. **Safe state and fault reaction are declared expectations.** The refinement names the two
   declared-response slots explicitly: safe-state reference (`safe_state_ref`, new locator) and
   fault-reaction expectation (today `facets.safety.failure_response`, pinned concrete by
   `oaif/contract.py:725`). Both describe intent; adequacy "must be assessed for the specific
   physical system" (`specification/profiles.md:36`) — hardware/HIL assessment is hardware-
   dependent and never a simulated pass.
4. **Evidence links are locators with revision, not evidence.** The single prose `evidence_ref`
   may become typed locators (`{kind, uri, revision}`, `safety_evidence_links` in the companion
   draft) so that a reviewer knows *which revision* of *what* is pointed at; retrieval, digest
   verification and adequacy all stay outside the contract, per the existing facet's stated
   non-claims.
5. **Prohibition (unchanged, strengthened in scope).** No attribute, facet or extension in this
   refinement may carry a classification value, a pass/fail verdict or an approval; the presence of
   any safety vocabulary asserts documentation only.

## 4. What the refinement does NOT do

- It does not admit an obligation: admission requires the owner's normative act
  (`specification/core.md:5`), which is not taken here.
- It does not map ISO 26262: no edition is held, `EXTERNAL_SPECIFICATION_REQUIRED` stands, and the
  acceptance evidence ("independent safety review against applicable ISO 26262 work products")
  remains `INDEPENDENT_ASSESSMENT_REQUIRED` and unrun.
- It does not edit `coverage-obligations.csv`, `dispositions.md`, `extensions/register.json`,
  `bindings/catalog.json` or `governance/baseline-3.0.0.json`.
- It does not resolve GSDV-48 (SOTIF stays deferred, needs evidence) or GSDV-50 (TARA-on-interfaces
  stays unmapped); it only shares the locator discipline with them.

## 5. Owner review checkpoint

Drafting (agent, delegated decisions) is complete as of 2026-12-21. Reserved for the owner:
whether this obligation text is admitted in any form, whether the companion vocabulary proceeds,
and the disposition of GSDV-47's two blockers. No decision here binds the owner.

Companion draft: `research/safety-attribute-vocabulary-draft-2026-12-21.md`.