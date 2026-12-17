# Standalone draft conformance and adoption guide

The current registry contains review-only semantic proposals. No normative
contract, production release, external certification or authorized product
cutover follows from a passing report.

On a Git checkout, install the hash-pinned Python verification dependencies
using the main README, and make Node.js, a C11 compiler (`cc` and `c++`), and
CMake 3.20 or newer (`cmake` and `ctest`) available.
Run the entire standalone test suite, then:

    python -m conformance.run_review --output draft-conformance-report.json

The runner hashes the registered specification, schema and vector files,
records the Git commit and tracked worktree state, and executes the Python
profile tests, JavaScript observation and binary32 checks and C11 numeric
checks. A missing tool, failed command or dirty tracked tree is not PASS.
The report is unsigned review evidence, not proof of source authenticity.
The original clock, record sequence, service lifecycle and compatibility profiles now have separately coded Python and JavaScript review implementations. The newer governed service and negotiated-admission profiles still have Python-only state models.

To prepare an independent implementation, read the profile specification
and expected vectors directly, write a separate implementation, document
any ambiguity and report actual positive/negative/boundary results against
the same contract and fixture digests. Do not treat OAIF example validators
as the specification authority. Independent review, rights clearance,
normative admission, and approved immutable publication remain separate.

Consumers may experiment with the review material without changing their
current ZARC pins. A future admitted release must provide immutable digests,
a compatibility matrix, offline consumption and rollback instructions.
Both ZARC and ZARC-Studio must accept the identical approved artifact before
retiring duplicate authoring authority. No current authority is transferred.

## Draft package and interchange demonstration

Run `python -m conformance.exchange_observations` to send the same review
records to the separately coded JavaScript validator via a local JSON stream.
This is not a standardized wire encoding or independent organizational test.

Build `python -m governance.build_draft_profile_bundle --commit <exact-commit> --output draft-profiles-review.zip`.
The archive includes only registered draft specifications, vectors and schemas;
redistribution and normative admission remain unapproved. Verify offline with
`python -m governance.verify_draft_profile_bundle draft-profiles-review.zip --expected-sha256 <trusted-digest> --expected-commit <exact-commit>`.
The verifier uses only the Python standard library and no product checkout.
The digest must come from a trusted separate process; integrity is not authentication.

## Registry-driven execution

Every registry entry declares review-check identifiers and exact fixture identities. The consolidated runner selects the registered check adapters from that registry, runs them against an isolated archive of the exact Git commit, rejects missing execution evidence and records coverage, tool versions and fixture digests. Python results are still module-level review checks, not independently verified per-obligation coverage. The offline draft archive verifier requires the standard-library-only governance/draft_registry.py helper beside it.

## Generated representation foundation

`python -m generators.envelope --check` checks the JSON Schema and Python, JavaScript and C/C++ metadata generated from the machine-readable review IDL. Both envelope validators consume the generated metadata while retaining separately coded validation logic. This is not yet a general-purpose IDL compiler or a complete native envelope API.

## End-to-end interoperability review

Run `python -m conformance.interop_campaign --output review-interop.json` with Node.js available. The campaign uses a digest-bound negotiation, clock projection, typed envelope, canonical representation, separate JavaScript consumer, and stream sequencing. It checks synchronized, holdover, lost, incompatible revision, duplicate sequence and noncanonical refusal. The Python unit test uses a test double; the CI campaign executes Node itself. No ZARC or Studio runtime is executed by this campaign, and independent implementer review remains pending.
