# Contributing to OAIF

Preserve the contract-only boundary. OAIF owns normative language, schemas, exact portable expected results, informative examples and governance. Executable verification belongs in the companion verification repository; realization belongs in consumer projects.

- Maintain one product release version source: VERSION. Do not copy it into other tracked files.
- Keep format tokens and declaration versions independently defined; never use the product version as a grammar discriminator.
- Each normative rule requires positive and refusal cases. Keep contract/trace.json and release.json aligned.
- Resolve normative schema references from the local distribution.
- Describe unsupported behavior explicitly and reject unsupported inputs.
- Do not claim independent review, interoperability, or release approval based on an author check.
- A rule is declared by `XX-Rnn` in the first cell of a table row in a module's `.md`. The verifier counts rule identities that way, so renaming an identifier or moving it out of the first cell changes the normative rule set, not only the prose. `SL-IDENTITY` is the single sanctioned non-numbered identifier.
- contract/trace.json is a bare JSON array with one row per rule. Keys: `rule`, `document` (the `.md` file name), `cases` (case ids from `*.cases.json` and `*.values.json`), `codes` (the refusal codes those cases assert), and optional `schema` with `schemaFile` (a JSON Pointer into the schema that enforces the rule). Every case id in the corpus appears in exactly one row, and every declared rule has exactly one row.
- Corpus changes move counts the verifier compares exactly: structural declaration cases, value cases, encoding cases, traceable cases and rules. Recompute every affected count in release.json in the same change.
- New corpus files cannot be introduced. The verifier names each declaration corpus and both `*.values.json` files explicitly, so append cases to an existing file instead.
- No tracked file except VERSION may contain the product version string; this is enforced, and it is why a version-numbered changelog does not live in this repository.
- `.gitignore` does not exempt a path from the artifact inventory. The verifier enumerates files on disk, so an ignored build artifact still breaks the inventory comparison.
- The pinned verifier revision is a release dependency, not a convenience: it lives on a branch of the verification repository named in release.json `dependencies.verifierRef`.
