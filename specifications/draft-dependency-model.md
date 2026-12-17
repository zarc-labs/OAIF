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
