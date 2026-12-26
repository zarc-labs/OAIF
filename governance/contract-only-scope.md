# OAIF 4.0.0 contract-only architecture boundary

OAIF is an interface and contract specification, not an implementation platform. Its normative content must be hardware-, operating-system-, middleware-, language- and vendor-neutral. A contract may describe a hardware-facing boundary or map an abstract value to a named technology without requiring that device or technology to author, validate, or exchange the declaration.

## Ownership

| Area | OAIF responsibility | External implementation responsibility |
| --- | --- | --- |
| Interface identity, types, units, semantics and constraints | Specify and validate | Implement |
| Interaction, lifecycle and quality-of-service semantics | Specify observable obligations | Execute and measure |
| Technology representation | Declarative mapping and portable example vectors | Native integration and platform-specific transport |
| Conformance | Portable fixtures, expected verdicts and evidence vocabulary | Execute against independent implementations and labs |
| Simulation and physical behavior | Specify input/output contracts | ZARC-Studio or another external laboratory |
| Hardware, drivers and execution engines | No implementation dependency | ZARC or other providers |

## Repository disposition at the current development stage

The contract-only lane is the materialized independent 4.0.0 declarations, schema, value checker and fixtures in collection/dialect4/. Its standalone check requires Python and the existing JSON Schema library only. It deliberately does not import the source-dialect service, invoke a provider, compile a native SDK or require a legacy checkout. It is not a hardware or application qualification.

| Area | Disposition |
| --- | --- |
| schemas/, specification/, examples/, conformance/, tck/ | Candidate contract/reference material. Normative admission was recorded 2026-12-24 by `governance/adr/normative-admission-2026-12-24.md` as the owner's act on the frozen candidate; owner decision G-1 and `specification/core.md` identify the independent dialect as normative and the former interface grammar as compatibility. Remaining capabilities, compatibility CLI migration and binding obligations still require explicit successors and independent evidence |
| bindings/ | Declarative mapping inventory; retain without implying implementation qualification |
| collection/contracts/ and `trace/` | Preserved source declarations and trace evidence; not the independent 4.0.0 dialect |
| collection/study/ | Preserved source-dialect declaration and synthetic example only |
| collection/test_fixtures/ | All local study reference providers and behavior examples; non-normative test-only code, not part of portable contract verification |
| Generated SDKs | Not tracked. The deterministic example generator exports and verifies ephemeral language trees outside the source checkout. It is not a published SDK or implementation qualification. |
| tools/native*.py, tests/peers/, native integration suites and requirements-verification.txt (the path moved out of the package on 2026-12-23 under owner decision G-3; this row's "retained pending separate relocation and dependency review" is half-settled: the relocation landed, the dependency review has not) | Inherited technology-specific verification implementation; outside the contract-only lane, retained pending separate relocation and dependency review |
| governance/, research/ | Preserve active obligation, provenance and assessment records. Superseded working papers and the historical collection review snapshot are retired from the candidate; see [retired artifacts](relocation/retired-artifacts.json) for exact source and digests. |
| oaif/ (32 modules; the `oaif/native*.py` exclusion matched nothing after 2026-12-23 and is kept as the dated scope it was written against) and tests/ outside the native and peer suites | The contract-only core: value and semantics rules, schema materialization, CLI, registers and their gates. In the lane; the portable check re-implements its own subset independently in collection/dialect4/ rather than importing this package |
| .github/ (workflows, issue and pull-request templates, `dependabot.yml`) | Repository-hosting material, not contract content. Gated: workflow citations are pinned in `tests/test_architecture_inventory.py`, pin coverage in `tests/test_cli_surface.py` |
| extensions/ (record schema, records, register) | Extension framework reference material; declarative records only, no executable extension |
| tools/ | 24 tracked files (22 tools/native* modules plus tools/review_census.py and tools/version_sync.py) after owner decision G-3 moved the native lane here on 2026-12-23; source-only, because pyproject.toml binds packages = ["oaif"], so nothing in this root ships in a wheel; outside the contract-only lane and outside the portable check, and NOT hardware-independent — it is where the vendor SDK header records and the ctypes, socket and subprocess sites live. Before the move this row read "Single repository-local helper", which counted one file |
| `build_records.py` | Generator for `extensions/records/*.json` and `extensions/register.json`. Placement is a root-level convenience, not a contract artifact. It is re-run, unlike the statement this row carried until 2026-12-25: the extension-generator suite copies the tracked inventory into a temporary root, runs the generator there, and refuses any artifact whose bytes diverge from the committed ones outside a named stale list, and separately refuses an import that writes or a register whose pin no longer matches (`test_the_generator_republishes_what_the_tree_carries`, O2-015). What stays ungated is the placement itself rather than the output: the path is named by the review census, by the normative-status derivation and by the freeze manifest, so moving it under `tools/` re-keys three lead-derived records before any test would notice the move. |
| Root documentation and licensing files (`README.md`, `CONTRIBUTING.md`, `NOTICE`, `LICENSE`, `SECURITY.md`, `SUPPORT.md`, `CODE_OF_CONDUCT.md`, `CODEOWNERS`) | Project governance surface; not normative contract content |

The independent 4.0 study behavior suite now shares only pure synthetic arithmetic through `test_fixtures/study_math.py`; it does not load the legacy source validator. `python collection/run_checks.py --portable` runs eight independent collection checks, including generated representation evidence and the engineering identifier-syntax equivalence suite. The two preserved historical source checks still require the pinned reference validator. The portable lane already required Node and Rust for generated-SDK evidence, so the identifier-syntax ECMAScript mirror introduces no new dependency. The standalone contract check remains the smaller Python-only, provider-free lane.

`collection/generate_engineering.py` is **not** part of the portable lane: it measures the twelve ordinary engineering document schemas, which live in the ZARC and ZARC-Studio repositories outside this one. Its outputs (`dialect4/syntax-classes.json`, `dialect4/engineering-document-mapping.json`) are committed contract material pinned by source Git blob SHA, and the portable checks re-derive their census from those artifacts rather than re-measuring the sources. The measured identifier vocabulary is declarative contract content; the agreed upper bounds for the unbounded source formats remain `OPEN` owner decisions and are not invented here.

The strict whole-repository boundary is **not yet satisfied**: retained integration code and platform-specific expanded verification still share the branch, and the independent dialect and repository-root format are not yet a unified normative grammar. Do not equate portable contract success with whole-repository purification. Do not remove historical or trace evidence merely to make a qualification claim. A release must have one authoritative contract grammar, a portable mandatory authoring/conformance lane, and a separate external implementation/qualification programme.

## CI execution and scope

The required consolidated verification verdict runs the provider-free normative contract check and generated-artifact drift checks before provisioning native dependencies, retaining the existing native test and evidence steps until their independently qualified external replacements are admitted. The standalone collection workflow remains available to exercise the provider-free route without a native SDK. Its legacy-source and external mapping jobs remain distinct from that route. Both push and pull-request coverage reports now share `coverage-report.yml` and one instrument version, with event-specific jobs, preserved report formats and a manual selector. Advisory failures remain visible; artifacts are retained before a red campaign is propagated. Neither coverage nor CI results confer independent qualification or release authorization. No process-assessment gate is imposed on the contract specification.

## Portable contract verification

From a repository checkout with Python and the declared authoring dependencies:

```sh
python collection/dialect4/check_contracts.py
```

This verifies the materialized collection index, independent 4.0.0 schema, declarations and accept/reject value cases. Physical qualification and external virtual-lab execution remain separate from this check. No real-time, physical behavior or runtime integration claim follows from a pass.


## External reference-verification destination

Owner-directed destination: [zarc-labs/OAIF-verification](https://github.com/zarc-labs/OAIF-verification), private companion repository. Its initial [locked source transfer](https://github.com/zarc-labs/OAIF-verification/commit/a7875e0d5d83ea4e969ead43b83bc3bdeb0086e2) preserves 48 source artifacts, including the native verification code, test peers and pinned environment, and locks all 50 historical native reference profiles to predecessor revision `375c31866d393bcd2ff56307db25efa4daa2400f`. The transferred tree was byte-verified, not independently qualified. The companion first exercises that exact predecessor; OAIF must not claim a later candidate was verified by that campaign. Retain the in-tree executable lane during migration until the companion runs against the replacement contract-only tree with complete traceability and no discarded obligations.

The initial companion campaign and its retry were blocked before execution. No source test result or current-candidate qualification was produced by either attempt. Hosted execution must be restored before the successor lane can be validated.
