# Module set

Normative module-set assembly.

This module supplies a single portable container for the semantic library, static composition, local timing, engineering interaction, representation classification, typed values, physical measurements and the engineering domain catalog. It uses its own format token oaif.module-set/1; it provides an explicitly scoped engineering profile assembly, not deployed behavior.

## Normative assembly
Apply module-set.schema.json under JSON Schema 2020-12. Its URN references resolve to the exact supplied schemas listed below. Resolve them only from the supplied distribution; no implicit network or substitution.

| URN (`$id`) | Schema file |
|---|---|
| urn:oaif:composition:1 | composition.schema.json |
| urn:oaif:domain-catalog:1 | domain-catalog.schema.json |
| urn:oaif:interaction-contract:1 | interaction.schema.json |
| urn:oaif:engineering-package:1 | engineering-package.schema.json |
| urn:oaif:measurement-document:1 | measurement-document.schema.json |
| urn:oaif:module-set:1 | module-set.schema.json |
| urn:oaif:semantic-library:1 | semantic-library.schema.json |
| urn:oaif:representation-mappings:1 | representations.schema.json |
| urn:oaif:timing-domain:1 | timing.schema.json |
| urn:oaif:value-document:1 | value-document.schema.json |

Validate the embedded documents in the order stated below.

| Rule | Requirement |
|---|---|
| MS-R01 | semantic-core is required; the semantic library is required and must be fully admitted under SEMANTICS.md. |
| MS-R02 | static-assembly is selected exactly when a composition is present. Apply COMPOSITION.md against the actual admitted semanticLibrary member, not an external substituted document. |
| MS-R03 | local-timing is selected exactly when a timing document is present. Apply TIMING.md. Clock identities do not refer to component instances within this language. |
| MS-R04 | Unknown and duplicate profiles refuse. Missing or unexpected modules refuse. A semantic refusal in any embedded module refuses the whole module set. Do not ignore a selected failed module or claim partial admission. |
| MS-R05 | Module-set format, identity and version are independent of each embedded module and release version. Unknown format tokens shall be refused. |
| MS-R06 | engineering-interactions is selected exactly when interaction is present; apply INTERACTION.md against the actual admitted semanticLibrary member and, if selected, the actual timing member. No external clock context is permitted. |
| MS-R07 | representation-classification is selected exactly when representations is present; apply REPRESENTATIONS.md against the actual admitted semanticLibrary member. |
| MS-R08 | typed-values is selected exactly when values is present. Apply VALUE-DOCUMENT.md to the entries in values using the actual admitted semanticLibrary and, if selected, timing members of this module set. A timestamp-bearing entry without a timing context refuses. |
| MS-R09 | physical-measurements is selected exactly when measurements is present. A timing member and local-timing profile are required. Apply MEASUREMENT-DOCUMENT.md to measurements using the actual admitted semanticLibrary and timing members; embedded or substituted alternate contexts are not admitted. |
| MS-R10 | engineering-domain-catalog is selected exactly when domainCatalog is present. Apply DOMAIN-CATALOG.md. The catalog must contain exactly one library with the actual semanticLibrary identity and version and the same canonical bytes; missing or differing identity/content refuses (MODULE_CATALOG_LIBRARY). No catalog library may replace the core library or implicitly extend local named-type resolution. |

Apply embedded modules in order: library, composition, timing, interaction, representations, values, measurements, domain catalog. Within a module follow its stated rule order. The extended example and cases use the seven base profiles; the domain example and cases exercise the optional eighth domain catalog profile; refusal codes are module-specific. A projection must remove the corresponding member when it removes a profile, and retain every required dependency. The values and measurements members reuse the authoritative module-set context rather than repeating it.

The semantic pass is required even if every sub-schema is valid. The local scope is limited to declared assembly, local timing, engineering interaction declarations and finite histories, abstract representation classification, typed values, physical measurement documents and explicit domain catalog relationships; all other profile and binding obligations require separately defined modules. No production execution, deployment, independent implementation or physical qualification follows from an admitted set.

## Cases
module-set.cases.json applies JSON Pointer set/remove mutations to a fresh module-set.example.json. The reference library is embedded and the example includes three selected profiles. SCHEMA means structural refusal. Component-specific semantic refusal codes are defined in the selected modules; ADMIT means both structural and all required semantic passes. The extended corpus applies the same mutation convention to its seven-profile fixture. module-set.domain.cases.json applies the same convention to module-set.domain.example.json, a core-library and domain-catalog fixture. Cases are portable expected outcomes, not reports of independent implementation.
