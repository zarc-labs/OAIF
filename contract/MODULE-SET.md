# Module set

Normative module-set assembly.

This module supplies a single portable container for the semantic library, static composition, local timing, engineering interaction and representation classification modules. It uses its own format token oaif.module-set/1; it provides an explicitly scoped engineering profile assembly, not deployed behavior.

## Normative assembly
Apply module-set.schema.json under JSON Schema 2020-12. Its five URN references are exact local references to semantic-library.schema.json, composition.schema.json, timing.schema.json, interaction.schema.json and representations.schema.json, respectively. Resolve them from the supplied distribution, not an implicit network or substituted schema. Then validate all embedded documents in this order.

| Rule | Requirement |
|---|---|
| MS-R01 | semantic-core is required; the semantic library is required and must be fully admitted under SEMANTICS.md. |
| MS-R02 | static-assembly is selected exactly when a composition is present. Apply COMPOSITION.md against the actual admitted semanticLibrary member, not an external substituted document. |
| MS-R03 | local-timing is selected exactly when a timing document is present. Apply TIMING.md. Clock identities do not refer to component instances within this language. |
| MS-R04 | Unknown and duplicate profiles refuse. Missing or unexpected modules refuse. A semantic refusal in any embedded module refuses the whole module set. Do not ignore a selected failed module or claim partial admission. |
| MS-R05 | Module-set format, identity and version are independent of each embedded module and release version. Unknown format tokens shall be refused. |
| MS-R06 | engineering-interactions is selected exactly when interaction is present; apply INTERACTION.md against the actual admitted semanticLibrary member. |
| MS-R07 | representation-classification is selected exactly when representations is present; apply REPRESENTATIONS.md against the actual admitted semanticLibrary member. |

Apply embedded modules in order: library, composition, timing, interaction, representations. Within a module follow its stated rule order. The extended example and cases use all five profiles; IQ_* and BM_* refusal codes are module-specific. Removing both new profiles and their corresponding modules yields the reduced three-profile scope.

The semantic pass is required even if every sub-schema is valid. The local scope is limited to declared assembly, local timing, engineering interaction declarations and finite histories and abstract representation classification; all other profile and binding obligations require separately defined modules. No production execution, deployment, independent implementation or physical qualification follows from an admitted set.

## Cases
module-set.cases.json applies JSON Pointer set/remove mutations to a fresh module-set.example.json. The reference library is embedded and the example includes three selected profiles. Expected SCHEMA is structural refusal; CMP_*, TIME_* and SEM_* are refusals defined by the corresponding module; ADMIT means both structural and all required semantic passes. Cases are portable expected outcomes, not reports of independent implementation.
