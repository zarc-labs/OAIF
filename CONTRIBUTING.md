# Contributing to OAIF

Preserve the contract-only boundary. OAIF owns normative language, schemas, exact portable expected results, informative examples and governance. Executable verification belongs in the companion verification repository; realization belongs in consumer projects.

- Maintain one product release version source: VERSION. Do not copy it into other tracked files.
- Keep format tokens and declaration versions independently defined; never use the product version as a grammar discriminator.
- Each normative rule requires positive and refusal cases. Keep contract/trace.json and release.json aligned.
- Resolve normative schema references from the local distribution.
- Describe unsupported behavior explicitly and reject unsupported inputs.
- Do not claim independent review, interoperability, or release approval based on an author check.
