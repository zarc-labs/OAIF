# Standalone draft conformance and adoption guide

The current registry contains review-only semantic proposals. No normative
contract, production release, external certification or authorized product
cutover follows from a passing report.

On a Git checkout, install the hash-pinned Python verification dependencies
using the main README, and make Node.js and a C11 compiler available.
Run the entire standalone test suite, then:

    python -m conformance.run_review --output draft-conformance-report.json

The runner hashes the registered specification, schema and vector files,
records the Git commit and tracked worktree state, and executes the Python
profile tests, JavaScript observation and binary32 checks and C11 numeric
checks. A missing tool, failed command or dirty tracked tree is not PASS.
The report is unsigned review evidence, not proof of source authenticity.
The stateful profiles currently have only a Python review implementation.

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
