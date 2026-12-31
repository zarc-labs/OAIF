# OAIF — Open Automotive Interface Framework

OAIF is a contract-only specification for portable engineering information. The sole product release identity is [VERSION](VERSION). Format identifiers and declaration versions identify their own grammar or object; they are independent of the product release identity.

## Start with the specification

Use a [module set](contract/MODULE-SET.md) to assemble one authoritative semantic library and selected engineering profiles; explicitly selected domain catalogs may compose additional exact libraries. Begin with the [complete reference example](contract/module-set.extended.example.json); for exchange between organizations, see the [engineering package and component passport](contract/ENGINEERING-PACKAGE.md). Synthetic examples demonstrate admission only, not actual supplier approval or deployed behavior.

| Contract | Normative text | Schema | Examples and conformance |
|---|---|---|---|
| JSON encoding | [Encoding](contract/ENCODING.md) | — | [Parsing cases](contract/encoding.cases.json) |
| Module set | [Profiles](contract/MODULE-SET.md) | [Schema](contract/module-set.schema.json) | [Minimal example](contract/module-set.example.json), [minimal cases](contract/module-set.cases.json), [complete example](contract/module-set.extended.example.json), [complete cases](contract/module-set.extended.cases.json), [integrated domain example](contract/module-set.domain.example.json), [integrated domain cases](contract/module-set.domain.cases.json) |
| Semantic library | [Semantics](contract/SEMANTICS.md) | [Schema](contract/semantic-library.schema.json) | [Example](contract/semantic-library.example.json), [declaration cases](contract/semantic-library.cases.json), [exact-value cases](contract/semantic-library.values.json) |
| Composition | [Typed assembly](contract/COMPOSITION.md) | [Schema](contract/composition.schema.json) | [Example](contract/composition.example.json), [cases](contract/composition.cases.json) |
| Engineering interactions | [Interaction](contract/INTERACTION.md) | [Schema](contract/interaction.schema.json) | [Example](contract/interaction.example.json), [cases](contract/interaction.cases.json) |
| Timing | [Time domains](contract/TIMING.md) | [Schema](contract/timing.schema.json) | [Example](contract/timing.example.json), [declaration cases](contract/timing.cases.json), [exact-value cases](contract/timing.values.json) |
| Representation classification | [Representations](contract/REPRESENTATIONS.md) | [Schema](contract/representations.schema.json) | [Example](contract/representations.example.json), [cases](contract/representations.cases.json) |
| Typed values | [Value documents](contract/VALUE-DOCUMENT.md) | [Schema](contract/value-document.schema.json) | [Example](contract/value-document.example.json), [cases](contract/value-document.cases.json) |
| Physical measurements | [Measurement documents](contract/MEASUREMENT-DOCUMENT.md) | [Schema](contract/measurement-document.schema.json) | [Example](contract/measurement-document.example.json), [cases](contract/measurement-document.cases.json) |
| Engineering domain catalog | [Domain catalog](contract/DOMAIN-CATALOG.md) | [Schema](contract/domain-catalog.schema.json) | [Example](contract/domain-catalog.example.json), [cases](contract/domain-catalog.cases.json) |
| Engineering package | [Package and passport](contract/ENGINEERING-PACKAGE.md) | [Schema](contract/engineering-package.schema.json) | [Example](contract/engineering-package.example.json), [cases](contract/engineering-package.cases.json) |

The [trace index](contract/trace.json) connects normative rule identifiers to their conformance cases and the refusal codes those cases assert. The examples demonstrate selected feature sets rather than every member feature. Read normative text as well as schema: schema admission alone is insufficient.

## Verify the specification

Retrieve the exact OAIF source revision and the companion [OAIF-verification repository](https://github.com/zarc-labs/OAIF-verification) at the `dependencies.verifierRevision` recorded in [release.json](release.json). From that verifier checkout, install its pinned requirements and run:

```sh
python -m pip install -r clean-release/requirements.txt
python -B clean-release/contract_regression.py /path/to/oaif
```

Check the output for zero failures and agreement with the release inventory. The portable corpus and synthetic checker probes do not establish independent implementation, consumer acceptance or actual release authorization.

## Scope

The contract defines engineering declarations and their admission rules. It does not provide a runtime, middleware, device drivers, SDK, deployment system, physical safety qualification, or technology-specific interoperability guarantee. The domain catalog supports explicit cross-library records, finite lossless record exchange witnesses, coordinate transformation witnesses and declared external mapping relationships. It can be admitted independently or with an explicitly selected module-set profile. Cross-library imports within a semantic library, runtime control and validated external technology interoperability remain outside the defined language. Consumers must refuse unsupported documents rather than infer meanings.

No ZARC or ZARC-Studio consumer interoperability, physical qualification or runtime realization is asserted by this contract-only release candidate. Those would require evidence of the corresponding implementation, and are separate adoption milestones.

The companion verifier exercises the portable declaration, exact-value and JSON encoding cases. Publication requires the actual evidence and decisions described in [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md). See [release.json](release.json) for the tracked artifact inventory and current decision state.

## Project governance

[Contributing](CONTRIBUTING.md) · [Governance](GOVERNANCE.md) · [Release checklist](RELEASE_CHECKLIST.md) · [Support](SUPPORT.md) · [Security reporting](SECURITY.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [License](LICENSE) · [Notice](NOTICE)

## Independent language interpretation

Independent evaluators in C++, Rust, Python, TypeScript, Java and C# should use the exact same pinned specification and corpus, and report implementation identity and revision, toolchain version, case-by-case observed outcomes, differences and reproducibility instructions. Compare complete declaration, exact-value and encoding outcomes, including unsigned 64-bit symbols, reduced rational arithmetic, IEEE finite bit patterns, Unicode scalar encoding and exact canonical document identity. No evaluator is deemed independent because it translates the companion checker or because it passes JSON Schema alone. Reports belong outside OAIF proper; no language-specific implementation is normative here. No independent language results are currently recorded.
