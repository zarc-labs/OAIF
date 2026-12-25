# Stakeholder engineering guide

## Begin with a question, not a protocol

Customer: What observable behavior is needed? What is unacceptable?
Architect: Which interface already exists? What constraints, dependencies, operating modes and evidence are required?
Supplier: Which exact revision and target mapping? What test evidence must be delivered?
Developer: What type and interaction is implemented? Which runtime is permitted?
Tester: Which positive, negative, boundary, lifecycle, timing and failure cases establish observable conformance?
Safety/security reviewer: Which assumptions, authority, failure and trust requirements need independent evidence?
AI tool: Which typed capabilities may be discovered, and which actions are actually authorized?

Work in an interface card or form in any tool, then export a single contract. Choose a reverse-domain identity you control, add a clear description, choose a property/operation/action/event/stream, describe types, select only relevant profiles, add the facets they require, validate, discuss the card, and freeze an exact digest/version through the governance process. Use a binding only when a specific implementation technology is selected. Reuse an existing rights-cleared definition rather than duplicating it.

## Reference commands

Run from the repository root with installed requirements. This list and the checker's own parser are
kept equal by derivation (`tests/test_cli_surface.py` reads the registered subcommands and this
document), so a command that is undocumented, or documented but unreachable, fails the suite instead
of surprising an engineer. Status fields that say `NOT_ASSESSED`, `NOT_VERIFIED`, `NOT_IMPLIED`,
`NOT_PERFORMED` or `NOT_EXPRESSED` state a real limit: the checker resolves no URI, reads no clock,
registers nothing, connects nowhere and approves nothing. One parser holds two surfaces here, and which commands belong to which is stated under "Two surfaces inside one parser" at the end of this section and printed by the checker's own `--help`.

### Author a contract
- `python -m oaif validate CONTRACT`: returns exit 0 only for a valid candidate contract; result contains canonical digest and profiles, plus external semantics status. Exit 2 on invalid source or schema/semantic error.
- `python -m oaif inspect CONTRACT`: returns base-model review, external type names and unadmitted mandatory extension IDs; exit 2 for unknown mandatory semantics, and no external content validation.
- `python -m oaif normalize CONTRACT`: deterministic JSON file representation.
- `python -m oaif card CONTRACT`: Markdown view of contract identity, members, types, profiles and facets; not normative.
- `python -m oaif compare OLD NEW`: conservative declaration comparison; output status IDENTICAL, SAME_DECLARATION, DIFFERENT_ID or NOT_PROVEN, not a runtime qualification verdict.
- `python -m oaif binding CONTRACT BINDING`: checks candidate binding record structure and source coverage/digest, not actual target behavior; read the mapping disposition even on exit 0.
- `python -m oaif value CONTRACT VALUE_FILE`: checks a portable review value against declared type/member, not actual runtime encoding.
- `python -m oaif composition GRAPH CONTRACT... [--flow-model FLOW]`: checks exact contract pins, declared roles and required edges offline; the optional FLOW document carries the member-level flow model (dependencies, transformations, component isolation boundaries and end-to-end paths) reviewed beside the graph, and its absence is reported, never assumed. Exit 2 for incomplete required connections, an invalid graph or a flow model that contradicts it. No deployment authority.
- `python -m oaif architecture-review DEPLOYMENT [CONTRACT...]`: checks a deployment description against the 29 architecture classes offline: substrate placement, admission of a nesting, whether the host substrate can host the guest, nesting cycles, duplicate names, ownership-boundary contradictions and, for each supplied contract, timing ceilings against member obligations and state against persistence. Exit 2 on a refused description. `deployment_conformance` and `runtime_behaviour` are `NOT_ASSESSED_BY_REFERENCE_TOOL` and `approval` is `NOT_GRANTED` on every accepted result.
- `python -m oaif architecture-coverage`: prints the per-class coverage summary read from `governance/architecture-coverage.json`: the state counts, the group counts, and each class rebuilt as a root component on every substrate it presupposes and reviewed, so `placeable` counts what the checker can actually describe rather than what the table lists. `approval` is `NOT_GRANTED`. A row claiming an exercised architecture without a device citation is a refusal, so the summary reports what OAIF has described and never what a vehicle has done.

### Intake a review record without its contract
- `python -m oaif review-value VALUE_DOCUMENT`: structural intake of one `oaif.value/4.0.0` document; schema, shape and identity only, with `type_resolution` and `value_semantics` reported as `NOT_ASSESSED`. Resolve the contract with `value` for semantics.
- `python -m oaif review-payload ENVELOPE_DOCUMENT [CONTRACT]`: structural intake of one `oaif.review-payload/4.0.0` offline envelope plus its canonical 1 MiB byte bound; supplying the contract compares its exact pin and reports `contract_pin` `CHECKED`. Delivery and approval are `NOT_EXPRESSED` and `NOT_ASSESSED`.

### Compare a provider offer with a consumer requirement
These are the offline review inputs `specification/interoperability.md:5` describes. They are engineering inputs, never trusted advertisements, discovery entries or connection permission.
- `python -m oaif offer OFFER CONTRACT [--as-of INSTANT]`: checks one offer against the exact contract it pins: contract identity, advertised capabilities restricted to optional members, ordered operating bounds, provider identity, qualification evidence reference and validity interval; `--as-of` requires that instant to be covered inside the interval. Qualification evidence stays `NOT_VERIFIED` and deployment eligibility `NOT_ASSESSED`.
- `python -m oaif requirement REQUIREMENT CONTRACT`: checks one consumer requirement against the contract it expects: exact pin, mandatory capabilities restricted to optional members, compatible mappings, security profiles declared by the pinned contract, effects covering every relied-upon member and an optional provider identity constraint. `authorization` is `NOT_IMPLIED`.
- `python -m oaif match REQUIREMENT CONTRACT OFFER... [--binding BINDING...] --as-of INSTANT [--require-match]`: policy-constrained matching over exactly the supplied records at one explicit instant. Every candidate is `MATCHED` or `REFUSED` with reason codes for contract identity, validity, provider identity, unverified binding, blocked or incompatible mapping, unsupported capability and operating-bound or unit mismatch, each with the offending fields. An
operating bound is compared in the direction that requirement bound's `relation` declares (`covers`,
`within` or `equal`), and the qualification condition follows the trust-bearing profiles of the pinned
contract unioned with the requirement's own unless the requirement positively declares
`security.trust_posture` `WAIVED`; the reported `trust_policy_posture` and `trust_policy_declared`
make which of those imposed the condition attributable. `selection` stays `NOT_PERFORMED`: no candidate is chosen, nothing is proven redundant or failover-ready, and no binding outside the supplied records is consulted. Exit 2 only when `--require-match` is set and nothing matched.

### Execute a bounded reference slice
- `python -m oaif wire-plan CONTRACT MEMBER PROFILE`: exact pinned single-member wire plan; see [binding program](../bindings/README.md) for the admitted profiles, no remote connection capability.
- `python -m oaif wire-encode CONTRACT PLAN VALUE [--event-id ID]`: canonical octets for one plan, hex-encoded for transfer only.
- `python -m oaif wire-decode CONTRACT PLAN HEX`: recovers the review value and rejects malformed or noncanonical octets; occurrence ID and source stay separate from the value.
- `python -m oaif wire-openapi CONTRACT PLAN`: restricted OpenAPI view of one HTTP plan, not a deployed service description.
- `python -m oaif model-plan CONTRACT MEMBER PROFILE`: exact restricted native-syntax model plan.
- `python -m oaif model-export CONTRACT PLAN`: emits the projection the plan pins; unrepresentable semantics are refused, never dropped.
- `python -m oaif model-assess CONTRACT PLAN ARTIFACT`: proves an artifact carries exactly the projection the plan pins. For the native text families that comparison is byte-for-byte; for the structured YAML and JSON families the artifact is re-parsed and compared by canonical content, so a reordered document still matches while non-JSON input, unsupported fields and added content are refused. `model-export` serialises a structured projection with sorted keys, a stated indent, no non-ASCII escaping beyond JSON's own and one final LF, so a checked-in artifact is reproducible without depending on the order the checker happened to build it in.
- `python -m oaif native-plan CONTRACT MEMBER PROFILE`: provider-free native review-slice declaration (no adapter import or execution); exercise adapters through the test campaign.

### Exchange a review value offline
- `python -m oaif payload-pack CONTRACT VALUE`: canonical `oaif.review-payload/4.0.0` envelope bytes carrying a review value; optional exchange, no mandatory wire encoding.
- `python -m oaif payload-unpack CONTRACT ENVELOPE`: recovers that value and refuses a noncanonical or mismatched envelope.

### Collect evidence and read coverage
- `python -m oaif qualification-template TARGET`: empty evidence report for any catalog entry; filling it is not release approval.
- `python -m oaif qualification-assess REPORT [--artifact ID=PATH]`: offline evidence intake; a report whose artifacts are present still ends at `EVIDENCE_PRESENT_REVIEW_REQUIRED` and exits 2 otherwise.
- `python -m oaif binding-catalog [--remaining] [--require-complete]`: global target register summary; `--remaining` lists the individual unimplemented targets and `--require-complete` checks the deliberately blocked qualification gate.

### Pin normative artifact provenance
- `python -m oaif digest-index [--out FILE] [--summary]`: the canonical digest index over the declared normative artifacts (`specification/*.md`, `schemas/*.json`, `bindings/catalog.json`), recording exact-byte digests, media types, per-document canonical digests and the `artifactRef` identity shape `schemas/interface.schema.json:1430` requires; `--out` writes the normalized file form and `--summary` reports counts per group. A digest binds bytes, not identity, and the record carries `revision` `NOT_RECORDED` plus `approval` `NOT_ASSESSED` because this tool records neither.
- `python -m oaif digest-index-verify RECORD`: recomputes every entry from disk and reports changed, unreadable and unindexed paths plus record problems (a normative artifact the record never indexed is drift, so it refuses the MATCH verdict rather than certifying a clean tree), then cross-checks the same paths against the freeze inventory in `freeze_agreement` (`AGREE`, `STALE_FREEZE`, `DIVERGENT`, `NOT_COMPARABLE`); exit 2 on any drift. Neither index is an approval and neither replaces the other's authority.
- `python -m oaif digest-index-pins RECORD`: projects one index into the three shapes an author needs: `artifactRef` pins, the catalog canonical digest a qualification report must carry, and qualification-report-safe artifact identities.

### Check the controlled freeze
- `python -m oaif baseline-verify`: re-hashes every tracked file against the freeze manifest at `governance/baseline-4.0.0.json` and refuses duplicate, absolute, symlinked, missing or changed artifacts; exit 2 on any drift. The consolidated CI job runs this command as its own step, and the manifest is an integrity record, not a signature.
- `python -m oaif baseline-build --verdict-run RUN --verdict-tests COUNT --verdict-revision REV [--revision REV] [--out FILE]`: the manifest writer, run only as the final commit of a change and only against a measured settled verdict; all three verdict flags are required precisely because a manifest that invents CI facts would attest to a verification that never happened. Never edit the manifest by hand.
- `python -m oaif register-summary [--domain D] [--status S] [--all] [--json]`: the completion register as a work list. The default omits rows already reported complete, `--domain` and `--status` filter to one dashboard domain or implementation state and refuse a value the register does not use, and `--json` writes the whole machine-readable register. It reports measured reach only: it admits no release and qualifies no binding.
- `python -m oaif register-verify`: re-derives the register, the dashboard and the qualification plan from the tree and refuses a committed copy that has drifted, a row that claims completion while naming an external blocker, an integration status the section 21 gate contradicts, and a disposition that grants this repository independent verification of itself; exit 2 on any of them.
- `python -m oaif register-build`: regenerates `governance/completion-register.json`, `governance/completion-dashboard.md` and `governance/external-qualification-plan.md` together, and refuses a tree with uncommitted tracked changes, because a register written over unstaged edits describes a state nobody committed. Never edit any of the three by hand.

### Run the campaign
- `python -m unittest discover -s tests -v`: mandatory cross-language, model and native API campaigns; provision native prerequisites listed in [the program](../bindings/README.md). The consolidated CI job verifies the frozen inventory through the CLI as its own step.

The generated Pages surface comes from a separate module entry point, `python -m oaif.status`
(`--commit`, `--site`, `--check-site`), invoked by the publishing workflow; it is not a subcommand of
this checker and asserts nothing about approval.

The profile vocabulary blocks inside the machine-readable schemas have their own module entry point,
`python -m oaif.vocabulary` (`--write` to regenerate the derived blocks in place, report-only by
default). It regenerates only blocks whose declaration is elsewhere and asserts nothing about approval.

The technology compatibility kit is a separate module entry point, `python -m oaif.tck`
(`verify` to check the kit's own pins against the tree, `run` to execute every committed case, `case ID` to execute
one). An independent implementer runs it against their own implementation and compares the reported
measurements with the case's expectation; the kit reads `tck/kit.json` and the case files, never
OAIF's internal test helpers, which is why it can serve as an oracle outside this repository. A report
states which evidence rungs the case reached and which it did not, and its `approval` field is
`NOT_ASSESSED`: the kit exercises an implementation, it certifies nothing and promotes nothing along
the ladder by itself.

Extension admission has its own module entry point too, `python -m oaif.extensions` (`--check` to
re-derive every verdict in the register, which is the default, `--summary` for the register census,
`--assess INTERFACE` to evaluate one interface document's extension declarations, `--admit KEY` to
report what admitting one extension identity -- `key` or `key/version` -- would take, `--json`). It reads `extensions/register.json`,
the pinned specification and schema bytes behind each record, and the vectors beside them. A record it
accepts is a registered extension with verified provenance, not an approved one: independent approval
is a decision this tool reports as outstanding and can never make for itself, and an unadmitted
required extension is refused rather than ignored.

The language SDK generator has its own module entry point, `python -m oaif.sdk` (`build --out PATH` to
export every language demonstration to a fresh directory outside the repository from the pinned example contract and review value, `verify --out PATH` to
re-read the exported trees against their manifests and refuse drift). It emits source only: every
tree states its toolchain as `GENERATED_NOT_COMPILED`, the generator runs no toolchain, and the
completion register cites no publication or reproduction digest for a tree. Its two helper modules
carry the same spelling -- `python -m oaif.sdk_emitters` prints the dialect table it emits from and
`python -m oaif.sdk_static` lists the three static round-trip emitters -- and neither asserts a
build fact.

The CLI reports errors without tracebacks for expected invalid input; exit 0 for a successfully executed comparison includes NOT_PROVEN so check its status, not merely exit code. This is a minimal local authoring tool, not a generated SDK or deployment service.

### Two surfaces inside one parser

`python -m oaif` registers thirty-six subcommands and owner decision F-5 of 2026-12-22 -- recorded in
governance/owner-decisions-2026-12-22.md, row F-5 -- kept every one of them in this parser rather than
moving the record-keeping commands into a tools directory. Keeping them is not the same as calling them
one surface. The checker's own `--help` prints this split, and `oaif/__main__.py` declares the
self-record group in `SELF_RECORD_COMMANDS`, so the two lists below and their counts are read from the
parser's registrations rather than copied from a record: `tests/test_cli_surface.py` refuses a guide
whose lists stop agreeing with the parser.

**Specification surface -- 24 commands.** Each resolves a document the caller brings -- a contract, a
binding record, a review value, an offer, a requirement, a composition, a deployment description, a wire
or model plan, a projected artifact, a review envelope, an interoperability record -- against the
specification. These are the commands a consumer implementing OAIF works in, and they are the ones
documented under the task headings above:
`architecture-review`, `binding`, `card`, `compare`, `composition`, `inspect`, `match`, `model-assess`,
`model-export`, `model-plan`, `native-plan`, `normalize`, `offer`, `payload-pack`, `payload-unpack`,
`requirement`, `review-payload`, `review-value`, `validate`, `value`, `wire-decode`, `wire-encode`,
`wire-openapi`, `wire-plan`.

**Self-record and gate bookkeeping -- 12 commands.** Each reads or writes a record this repository
maintains about itself, and no member of this group is part of the specification surface a consumer
implements against: `architecture-coverage`, `baseline-build`, `baseline-verify`, `binding-catalog`,
`digest-index`, `digest-index-pins`, `digest-index-verify`, `qualification-assess`,
`qualification-template`, `register-build`, `register-summary`, `register-verify`.

The records they touch are the ones named by the sections above: the freeze manifest at
`governance/baseline-4.0.0.json`, the completion register trio `governance/completion-register.json`,
`governance/completion-dashboard.md` and `governance/external-qualification-plan.md`, the binding target
catalog at `bindings/catalog.json`, the architecture-coverage table at
`governance/architecture-coverage.json`, and the digest index over this repository's own normative
artifacts. The qualification pair belongs here because a report it accepts is bound to this catalog:
oaif/qualification.py stamps the catalog's canonical digest and its next action into every template and
refuses a report that names a different catalog, so a qualification verdict is always about this
repository's target register and never about a technology catalog of the reader's own.

Two consequences are the reason the split is published rather than assumed. First, an output from the
second group is a statement about OAIF's own records, not about an implementation: `architecture-coverage`
reports what this repository has described and never what a vehicle has done, its `approval` is
`NOT_GRANTED`, and the `register-` and `baseline-` commands exist so a CI lane can refuse a committed
record that has drifted from the tree it describes. Nothing in this group qualifies, approves or certifies
an implementation outside this repository, and none of it widens a specification obligation. Second,
keeping the twelve here is a deliberate act, not an oversight: an engineer who runs the checker for a
contract should also be able to run the commands that maintain the gates around it, which is what the
owner decided against the alternative of moving them out.

One placement above does not follow this split. `architecture-coverage` is listed under "Author a
contract" because its subject is the architecture classes the specification declares, while the division
here puts it on the self-record side because the table it prints is this repository's own coverage
record. Where the two groupings disagree, this one is the specification-surface boundary.

## Packaging and tooling

Use UTF-8, consistent namespaces, QA-reviewed templates, a single canonical semantic model and reference digest. A spreadsheet view must preserve required/optional/null distinction and exact numbers as text; unrepresentable fields must reject or be explicitly displayed using a structured field, never dropped. A visual editor can show progressive panels (basic, engineering, integration, assurance) with profile-dependent requiredness. User-friendly errors should identify the exact field and why it matters. For localization, preserve stable machine identifiers; English descriptions are recommended for cross-company exchange and may be translated non-normatively. No proprietary tool or cloud is mandatory.

The included examples are synthetic authoring test inputs. Not genuine OEM interfaces, not industry-qualified mappings, no control access or deployment capability. Validating them establishes only the stated checker scope.

## Implementation and adoption roadmap

1. Independent review of the type model, reference checker and exact normalization; compare alternative existing technologies (IFEX, OMG IDL, Smithy, TypeSpec) through bounded prototypes.
2. Expand sample contracts and independently generated language validators; validate schema with external tools; produce compile-time native binding for a minimal property.
3. Build real mappings for VSS/IFEX, ARXML, Protobuf/OMG IDL, secure HTTP/event formats, ROS 2 and WIT with explicit loss reports; rights review every included artifact.
4. Implement qualified reference bindings and independent consumer/provider tests, including bounded binary/ABI, high-rate streams and stateful behavior.
5. Provide ZARC-Studio visual forms, catalog, comparison, scenario authoring, generated acceptance package and evidence import. Keep ZARC runtime independent of authoring tools.
6. Demonstrate smallest embedded, high-performance computer, disconnected IoT, robot simulation and AI tensor scenarios; measure against target-specific budgets.
7. Only then authorize exact normative release and approved downstream cutover; retain product rollback path. No migration shims for earlier OAIF contracts are required by the clean-sheet baseline.

## Usability acceptance targets (to be measured; not claims)

A new engineer understands core vocabulary in 15 minutes; creates a basic interface in under 5 minutes; reads a card in under 1 minute; finds a catalog entry in under 30 seconds; receives precise field-level validation feedback. Evaluate representative customers, suppliers, architects and test engineers, including accessibility, localization and offline usage. Zero mandatory commercial tooling and zero silently accepted loss of required semantics are design goals. Report measured results, sample sizes, conditions and improvement actions; use human-centered design guidance (ISO 9241-210) and applicable quality evaluation standards.
