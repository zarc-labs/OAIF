# Known limitations and release blockers

OAIF's scope is a portable interface and contract specification. This document states the current candidate's limitations; live counts and gate states belong to the derived [completion dashboard](../governance/completion-dashboard.md), [completion register](../governance/completion-register.json), [binding catalog](../bindings/catalog.json) and [release gates](../governance/release-gates.json), not to independently maintained prose. Historical audit measurements remain identified by their original revision in the repository history and controlled evidence records. Nothing on this page is an independent assessment, approval or release authorization.

## 1. No qualification-complete register row

The completion register reports zero `QUALIFIED` rows and zero gate-ready records. Its `counts.qualification_status` is the authoritative current census. `NOT_RUN` and `BLOCKED_EXTERNAL` are not release approval. No waiver may be inferred from absent qualification.

## 2. Documentation-to-implementation assessment is incomplete

The `documentation_matches_implementation` criterion is not independently assessed. A machine trace, generated census or line scan does not establish semantic agreement. The completion register exposes the actual assessed/unassessed counts.

## 3. Evidence stops at reference implementation execution

The register's higher rungs—independent implementation verification, native target interoperability, physical hardware qualification and independent approval—require evidence outside the authorship/reference checker. The current counts report zero on each. Reproducible reference tests do not establish independently qualified interoperability.

## 4. Binding qualification is incomplete

No catalog entry is device-qualified. Each target has a declared support/disposition and qualification state. Executable reference slices exercise a limited mapping, not a fully qualified implementation or end-to-end stack. Required semantics that are unsupported or lossy must be refused; optional degradation requires explicit contract permission. See [interoperability](../specification/interoperability.md) and [binding catalog](../bindings/catalog.json).

## 5. Language representation and SDK evidence is scoped

The language-specific SDK example trees are reference representation examples for one illustrative source contract. Compilation and local round trips are not proof of arbitrary-language binding equivalence, ABI safety, production readiness or runtime qualification. The normative contract checker has no required SDK, middleware or vendor runtime. The SDK and native integration campaign remain pending separate relocation.

## 6. CI evidence retention and provenance

Hosted artifacts have finite retention. Evidence must be exported to controlled, access-governed storage with exact source commit, toolchain identities, digests, retention and restore checks; no complete durable external mirror has been established here. CI evidence must be tied to the revision actually tested. A prior settled ancestor run cannot attest later bytes. See [evidence retention](../governance/evidence-retention.md) and [verification](../governance/verification.md).

## 7. Dependency and rights clearance

The third-party inventory is a declared-pin BOM. It does not reproduce the external snapshot, authenticate wheel bytes, establish a complete resolved dependency graph, resolve rights or substitute for vulnerability assessment. The production release requires reproducible, authenticated supply-chain inputs and real rights clearance. See the repository’s dated third-party inventory methodology and notice, and the release gates.

## 8. Normative grammar and informative notation

The authoritative record grammar is [the independent dialect schema](../collection/dialect4/schema.json) under the recorded G-1 decision; its semantic constraints are specified separately. [EBNF notation](../grammar/ebnf.txt) remains informative and does not completely specify or replace normative semantics. Any contradiction blocks release. This is not a claim that the compatibility implementation implements the complete normative grammar.

## 9. Compatibility and normative grammars are distinct

The compatibility schema and normative schema have distinct format tokens, canonical addresses and field sets. Neither is silently used as a substitute for the other. The compatibility source projection is intentionally limited; capabilities without normative carriers or documented successors remain open in [the capability matrix](../grammar/capability-matrix.md). The root compatibility CLI and normative standalone checker remain separate pending migration. This does not establish universal zero-loss translation.

## 10. Decision evidence is not retroactively invented

Current recorded decisions reside in [governance authority model](../governance/authority-model.md) and dated governance records. Decisions predating the trace and gate machinery cannot be retroactively fabricated. A reviewed record must identify its actual actor, baseline, rationale and date, with independently pinned evidence where required.

## 11. Conformance kit requires external execution

The [TCK](../tck/kit.json) declares activities, fixtures, evidence classes and external obligations. Its case records name independent implementations, native targets, real hardware or external authority where necessary. A successful local checker execution must not close those activities.

The local dialect corpus now requires complete accept/reject role coverage, exact declaration digest and revision, strict Unicode JSON and rejection of missing, duplicate or wrong-declaration cases. The finite corpus is still not exhaustive over the value space or a substitute for independent cross-stack, cross-layer interoperability evidence.

## 12. Whole-repository contract-only boundary remains open

The provider-free verification route checks normative declarations, the example and generated corpus without a native SDK. The repository still retains compatibility source inputs, SDK representations, technology-specific native tests and historical evidence. Removing them from the active tree requires a controlled archive and verified replacement of dependent verification and trace obligations; relabeling these files is not relocation. [Contract-only scope](../governance/contract-only-scope.md) identifies the boundary and remaining work.

## 13. Gate claims need external authority and Automotive SPICE

The release record is self-attested. Independent signatures, pinned approval evidence, rights clearance, binding and production qualification, security and trust qualification and supply-chain integrity remain outstanding; `release_authorization` moved to `GRANTED` by the owner decision of 2026-12-26 at `governance/owner-decisions-2026-12-26.md`, which authorises a tag that does not exist and supplies none of the evidence the rest of this list names. Automotive SPICE assessment is mandatory: the project target is Capability Level 2 for each applicable process in an agreed scope using the assessment baseline documented in [governance](../governance/README.md). Only a competent independent assessor with actual objective evidence may determine ratings; no report is supplied. CI cannot award a capability level. See [release gates](../governance/release-gates.json).

## 14. Gate and version consistency limitations

The source of the package release version is [VERSION](../VERSION); grammar/profile/contract and external technology identities are separate categories. Gate records retain a release identity to bind evidence, not to become another authoring authority. The version check refuses a stale gate record rather than transferring an approval. A complete future-release regeneration and publication exercise is still required. The repository versioning policy distinguishes these identifiers.

The required GitHub verdict retains its exact protection context and runs portable checks before native dependencies. Coverage evidence uses a common instrument pin and both event-specific report types; it reports failed measurements honestly. Coverage thresholds require an actual owner-approved scope and policy. Security scans and the complete hosted verdict are required at the exact candidate revision.

## 15. Reference implementation dependency boundaries

The DDS declaration module imports its optional pinned middleware when loaded; it is not a portable runtime dependency of the standalone normative checker. The native ceremony module contains host and SDK helper calls, not just abstract contract descriptions. These are implementation-side dependencies to relocate, not normative contract obligations.

## 16. Byte identity and evidence intake

The freeze/digest-index reader and qualification artifact intake each produce exact SHA-256 and byte count but address different trust boundaries. Qualification intake rejects untrusted types and bounds reads with platform-specific safe file-opening primitives. Freeze integrity is not authentication; any consolidation must preserve the stronger untrusted artifact intake constraints and prove equivalent behavior, not substitute the weaker reader.

## 17. Vendor-specific measured profiles are not universal semantics

The engineering declaration and identifier vocabulary include source-measured ZARC and ZARC-Studio names, including source-specific identifier patterns. These are explicit mapping/profile evidence, not mandatory vendor-specific identifiers for every OAIF contract. External source schema rights, source-pin remeasurement, agreed upper bounds and equivalent independent mappings still require review. The core grammar must remain neutral.

## 18. What the current verification does not imply

The candidate is tested, but a check result is not approval of the repository, a safety/security certification, a production-qualified binding, compatibility with arbitrary technologies, a consumer cutover authorization, or permission to publish a stable release. Main promotion and historical ref/release deletion require the full gate sequence, verified archive, and exact signed stable commit. No incomplete requirement is waived by editing a document or changing a count.
