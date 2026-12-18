# Exact dependency and representation negotiation — review increment 1

> **Specification:** OAIF-STD-007 · **Version:** 1.0.0 · **Status:** DRAFT — review only · **Contract:** unregistered · See [`README.md`](README.md) for the specification registry.

Status: REVIEW ONLY. Refs #57–60, #89–90. This separate, unregistered
model extends the exact-revision negotiation principles of the existing
draft-negotiated-admission profile to a finite graph. The original Python
pair negotiator remains untouched and its five existing fixtures are
reused as regression inputs. No normative admission, runtime authority,
production release, schema migration or product cutover is implied.

## Identity and inputs

The local caller supplies a trusted review catalogue of contract IDs,
exact numeric triples (0 through 65535 per component), semantic digests,
representation IDs and mapping digests, known features and conditional
or unconditional dependencies. Both endpoints explicitly offer exact
contract revisions, matching digests, representations and features.
Version labels alone never establish semantic compatibility. No ranges,
prerelease labels or inferred compatibility between different revisions
are supported in this increment. A structural subset from PR #89 is not
a semantic identity and cannot substitute for either digest. SHA-256
strings are compared to the supplied trusted catalogue, not computed
from artifact bytes by the resolver; authenticity, byte verification,
source provenance and release approval remain separate external gates.
The illustrative catalogue uses synthetic digests, not released artifacts.

## Version domain

Every version component in this model is drawn from one domain, recorded
in [`idl/version-domain-v1.json`](idl/version-domain-v1.json) as clauses
OAIF-CL-VDM-001 through OAIF-CL-VDM-011: an unsigned integer from 0 through
65535 inclusive, written with at most five decimal digits and never with a
leading zero. Two arities are deliberately distinct and neither is accepted
where the other is required. A revision triple `major.minor.patch` carries
the versioning-policy, dependency and release-identity contracts,
including the exact revision lists above. An endpoint revision pair
`major.minor` carries compatibility negotiation in the stateful profile.
The pair is named separately rather than described as a triple with an
ignored tail, because negotiation never reads a patch component.

Malformed input is INVALID everywhere. A component above 65535, a sixth
digit, a leading zero, a sign, surrounding whitespace, a non-integer value
or the wrong arity is rejected; no evaluator coerces, clamps, truncates or
re-reads it. The grammar alone does not enforce the bound, since
`0|[1-9][0-9]{0,4}` admits 99999, so every evaluator asserts the numeric
bound separately. `metamodel/versioning_model.py`,
`metamodel/versioning_model.mjs`, `metamodel/compatibility_review.py`,
`metamodel/compatibility_review.mjs`, `metamodel/communication_review.py`,
`metamodel/communication_review.mjs` and `conformance/stateful.mjs` declare
`MAX_COMPONENT` together with `MAX_COMPONENT_DIGITS`, and
[`idl/draft-versioning-policy-v1.json`](idl/draft-versioning-policy-v1.json)
declares `grammar.max_component`. Before this clause existed the domain
disagreed with itself: `metamodel/versioning_model.py` accepted 1.0.70000,
1.0.65536 and 9999999999.0.0 while
`metamodel/compatibility_review.py` rejected all three.
[`tests/test_versioning_model.py`](tests/test_versioning_model.py) now reads
the bound declaration out of each module's source text and compares it to
the record without executing any evaluator, so a future widening at one
site fails on its own.

## Endpoint compatibility rules

The endpoint negotiation the stateful profile describes enforces rules the
registered profile never stated. They are clauses now, and they are
vectors. An endpoint is malformed unless its key set is exactly `contract`,
`revisions`, `offered` and `required`; a surplus key is as invalid as a
missing one (OAIF-CL-VDM-005). `contract` is a non-empty identifier
(OAIF-CL-VDM-008). `revisions` is a non-empty list of unique two-component
pairs within the domain above (OAIF-CL-VDM-001, OAIF-CL-VDM-003,
OAIF-CL-VDM-006). `offered` and `required` are duplicate-free identifier
lists and `required` is a subset of `offered` (OAIF-CL-VDM-009). Two valid
endpoints are INCOMPATIBLE when their contract names differ, when they share
no revision pair, or when a feature either side requires is not mutually
offered; otherwise the selection is the greatest common pair and the
selected features are the sorted intersection of both offers
(OAIF-CL-VDM-007, OAIF-CL-VDM-010).
[`test-vectors/d08-version-compat-v1.json`](test-vectors/d08-version-compat-v1.json)
carries the boundary cases: 65535 against 65536, duplicate revision pairs,
a missing and an extra endpoint key, a required feature outside `offered`,
and pair-versus-triple arity confusion. Every expectation there is tagged
SPECIFICATION_CLAUSE with the clause it derives from. The probe matrices in
the same file are a review expectation, not a standard; the harness reports
them as REVIEW_EXPECTATION_NOT_A_STANDARD, and the negotiated-admission
profile must say so once its pin moves.

## Implementation independence

The Python and JavaScript evaluators here were authored in one campaign and
are transliterations of a single algorithm: same guard order, same integer
ceiling for uncertainty growth, same `elapsed > holdover` degradation test,
same original-anchor arithmetic. Their agreement is cross-language evidence
and must not be cited as independent organizational conformance. The pairs
are named under implementation_independence in `idl/version-domain-v1.json`.
What the clause set does require of them is agreement by clause, so
[`tests/test_stateful_profiles.py`](tests/test_stateful_profiles.py) runs
both `conformance/stateful.py` and `conformance/stateful.mjs` over every
case above and fails on any divergence.

## Selection

One revision per contract, one representation per selected revision,
and all mutually offered catalogue-known features are selected. Required
features from either endpoint and from all active dependency constraints
MUST be selected. A conditional dependency activates whenever its named
feature is selected; an unconditional dependency always activates.
No optional feature is silently removed to repair an unsatisfied graph.
Root and dependency revision sets are exact allowed lists, not ranges.
Every dependency target and allowed revision MUST exist in the catalogue.

Search picks the next unresolved required contract in ascending ASCII
order, tries available revisions greatest numeric triple first, and
chooses the lexically first representation whose ID and digest match
both endpoints and the catalogue. It backtracks across revision
choices when constraints conflict or a selected graph is cyclic.
A completed selection is returned in deterministic dependency-before-
consumer order. Unreachable cycles do not affect a selection.
This is a deterministic first solution, not a global optimization.
Unrelated advertised contracts are not included. No hidden network or
installation operation occurs.

The review model bounds contracts to 32, revisions per contract to 16,
representations per revision to 16, features and dependencies to 32.
A search visits at most 4096 states (an explicit lower caller limit MAY
be selected). INVALID means malformed request; malformed catalogue raises
TypeError; NO_SOLUTION means search exhausted without an acyclic compatible
selection; LIMIT means the search budget was exhausted and no conclusion
about feasibility follows. All non-OK outcomes omit the plan. A returned
plan is a proposal for a review session, not authorization to install,
activate or execute a provider. No product state is modified.

## Verification

Run node conformance/check-dependency-negotiation.mjs or the existing
standalone unittest discovery. The synthetic review vectors exercise
exact selection, numeric ordering, representation digest mismatch,
transitive constraints, backtracking, cycles, conditional dependencies,
feature mismatch, search exhaustion, malformed input and deterministic
ordering. The existing pair negotiation regression remains separate.
The registry-driven conformance report is unchanged because this increment
is unregistered. Real contract artifact byte verification, independently
reviewed schema migration, different representation semantic equivalence,
cross-language graph implementation, all earlier semantic model integration
and qualification of ZARC and Studio remain outstanding.
