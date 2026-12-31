# Edition 6 to Edition 7 transition carrier

Proposed Edition 7 increment. This is a conservative compatibility mechanism, not a native Edition 7 conversion. The source specification remains OAIF 6.0.1 with format oaif/6.0.0, and the complete unmodified Edition 6 normative language remains applicable to the enclosed source bundle.

| Rule | Requirement |
|---|---|
| ET-R01 | Validate edition-transition.schema.json, resolving the exact Edition 6 bundle and candidate module-set schema identities from the distribution. Format tokens shall not be relabelled. |
| ET-R02 | The sourceBundle shall preserve the complete admitted Edition 6 JSON value, with no fields discarded, renamed, defaulted or coerced. Extraction returns that value. JSON whitespace and property order are not preserved. Apply all Edition 6 semantic obligations to the source before packing and after extraction. |
| ET-R03 | An optional candidateModules document shall be admitted separately under MODULE-SET.md. The relationship is independent: no equivalence, automatic mapping or shared execution meaning is inferred. |
| ET-R04 | Any native conversion requires separately specified mappings and proof of losslessness for each applicable obligation. A carrier is not a native conversion and must not be presented as one. Unsupported conversions refuse. |

edition-transition.inventory.json enumerates every Edition 6 top-level schema field and every classified source artifact at the pinned baseline. All are retained, not replaced by incomplete candidate modules. The nine reference bundles named in the inventory provide structural and JSON-value preservation fixtures using their existing source paths, avoiding duplicate copies of them.

edition-transition.cases.json applies JSON Pointer set operations followed by removes to edition-transition.example.json. SCHEMA means structural refusal. ADMIT is expected admission subject to complete source and candidate semantic evaluation. Focused structural regression is not evidence that all those semantic obligations ran. The carrier is deliberately not labelled oaif/7.0.0. Consumers that cannot interpret the candidate may extract the source unchanged, provided they implement the existing Edition 6 semantics.

No deployment, operation, transported behavior, hardware, technology interoperability or production qualification is implied.
