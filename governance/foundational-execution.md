# Foundational baseline execution — proposed work sequencing

The 120 owner-approved project-direction decisions are recorded in [foundational-decisions.json](foundational-decisions.json). This record supplements rather than overwrites the 14 December policy. The prospective licenses, DCO, immutable version policy, protected review workflow and separate normative/release gates remain consistent. No existing product authority, artifact license, independent evidence or publication authorization changes. OAIF-001–120 in this record identify decisions, not requirements or existing issue numbers.

## First engineering increments

| Work | Decision anchors | Exit evidence |
| --- | --- | --- |
| Requirements derivation | 001–016, 092, 114 | Controlled needs and measurable requirements; each decision mapped or explicitly scoped out; clauses, methods and evidence state |
| Pinned full-tree and caller audit | 015, 090–091, 099 | Exact current OAIF and downstream tree IDs, per-file dispositions, caller/dependency review and gap reconciliation |
| Architecture and metamodel | 002–014, 017–028, 093–095, 106 | Reviewed semantic model and authoritative definitions, deterministic artifacts, cross-profile compatibility |
| Essential profile family | 021–024, 107–108 | Existing draft reuse; coherent typed observations, time, identity, lifecycle, compatibility, numeric and communication semantics |
| Standalone bindings and tooling | 018, 027, 053, 097–101, 109–112 | Installable declared bindings, offline kits, per-contract test execution, reproducibility and platform/resource evidence |
| Adoption and additional domains | 029–044, 059–072, 118 | Scope and mapping review; optional profiles developed in dependency order, outside 1.0 unless admitted |
| Governance and external qualification | 045–058, 073–088, 113–120 | Per-contract rights, independent implementation evidence, actual branch enforcement, exact immutable package and separate authorized release decision |

The sequencing is an engineering proposal, not an additional owner decision or evidence that these work packages are complete. Before changing existing functionality, inspect actual source and tests at the current revision; avoid duplicate implementations. No automatic promotion or merging without the independent review and applicable verification required by OAIF-082. External legal, independent qualification and release gates cannot be inferred from code or tests.

## Refreshed starting point

The base for this change is pre-main 17f30351c2ff65135b2456ae1ec89916fa860c0b. It has advanced since the earlier 76-file main audit and includes a CMake SDK, an observation envelope IDL and generated metadata, JavaScript stateful code, additional review profiles and consumer handoff tooling. These are path-level observations, not proof of functional or normative completeness. Reaudit these implementations before assigning work. The previous findings are historical and must not be blindly reimplemented.
