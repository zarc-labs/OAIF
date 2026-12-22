# OAIF — Open Automotive Interface Framework

**Branch: `4.0.0` · Development candidate · Not a normative or qualified release**

The [OAIF 4.0.0 collection](../collection-4.0.0/README.md) is the starting point for this branch. It contains 205 traced draft features, 25 source contracts and 25 independent 4.0.0 projections containing 410 observation/event interactions. It also contains an offline study reference implementation, a portable conformance corpus and Python, ECMAScript and Rust representation SDK examples.

| Start here | Purpose |
| --- | --- |
| [Contract-only architecture boundary](../governance/contract-only-scope.md) | OAIF versus provider and external lab responsibilities; remaining repository separation |
| [Collection and repository map](../collection-4.0.0/README.md) | Scope, folder responsibilities and remaining admission criteria |
| [Independent 4.0.0 dialect](../collection-4.0.0/dialect4/README.md) | Grammar, types, declared behavior and commands |
| [Collection manifest](../collection-4.0.0/manifest.json) | Feature and source contract inventory |
| [Projection index](../collection-4.0.0/dialect4/collection-index.json) | Native 4.0.0 declaration index |
| [Standards crosswalk](../collection-4.0.0/standards-crosswalk.json) | Research only; no qualification claim |
| [Implementation tracker](https://github.com/zarc-labs/OAIF/issues/448) | Open feature and release criteria |

## Verify locally

For the independent contract-only lane, install `requirements.txt` and run `python collection-4.0.0/dialect4/check_contracts.py`. This requires neither a native SDK nor the historical source checkout. The broader development checks below remain separate evidence.

With Python 3.12 and Node.js installed, run from the repository root:

```sh
python -m pip install -r requirements.txt
python collection-4.0.0/run_checks.py --oaif-root /path/to/oaif-main-ecc57329
```

The source-collection check uses the exact OAIF main revision `ecc5732910b31f8d948769e92dbae208250ad9d4` because those source declarations retain the 3.0.0 grammar before projection. The workflow checks out that revision without persisted credentials. Its package version, examples, specifications and earlier test records must not be read as 4.0.0 conformance evidence. Domain-specific behavior, native technology bindings, production SDKs and independent qualification are not yet complete.
