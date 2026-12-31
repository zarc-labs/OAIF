# Contributing to OAIF

Preserve the contract-only boundary. OAIF owns normative language, schemas, exact portable expected results, informative examples and governance. Executable verification belongs in the companion verification repository; realization belongs in consumer projects.

- Maintain one product release version source: VERSION. Do not copy it into other tracked files.
- Keep format tokens and declaration versions independently defined; never use the product version as a grammar discriminator.
- Each normative rule requires positive and refusal cases. Keep contract/trace.json and release.json aligned.
- Resolve normative schema references from the local distribution.
- Describe unsupported behavior explicitly and reject unsupported inputs.
- Do not claim independent review, interoperability, or release approval based on an author check.

## Inventory and trace shape

A rule is declared in the first cell of its normative table row. contract/trace.json is an array containing one row per rule, with document, cases, exact refusal codes derived from those cases, and optional schema plus schemaFile pointers. Cases may support more than one rule; every case must appear in at least one row. Register each new declaration corpus in the pinned verifier and release inventory together. Product identity remains only in VERSION; local format and example-declaration identities are independent. Distinct example bodies with the same semantic-library or module-set identity must have distinct declaration versions. File classification and schema-reference closure are verified.
