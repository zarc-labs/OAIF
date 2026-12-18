# Verification boundary

The candidate reference checker was exercised locally on Python 3.12 with the versions specified in requirements.txt, including JSON Schema checks, every authored example, matching YAML/JSON digests, exact bounds, invalid sources, unresolved and cyclic types, profile conflicts, trust/effect rules, state and adaptation, buffer and frame constraints, binding record validation, comparison and CLI, exact semantic review-value representations and bounds across primitive, structured and tensor types. The previous expansion executed 34 test methods successfully, including external type identity and refusal of unassessed review values, unsupported required extensions, explicit member availability, mandatory state transition preservation and exact pinned composition graphs. The corresponding tests are kept in tests/test_contract.py, tests/test_value.py and tests/test_future_interoperability.py. This campaign is a self-review of a reference authoring checker, not independent review or validation of a runtime or external standard binding.

The GitHub workflow has the consolidated verification job and a read-only token; repository protection, DCO, external license clearance, independent approval and exact release approval remain separate. Dependency versions and action commits are fixed for the candidate, but package hashes and independent supply-chain qualification are not provided. CI must report actual runs and failures. Hardware, external mappings, provider behavior, safety certification, production readiness and consumer adoption are not assessed by the checker.

## Binding reference exercise campaign

The candidate global catalog contains 103 technology targets: 9 executable
reference slices and 94 planned/not-tested targets. It is not complete worldwide
qualification. The latest local expanded campaign ran 46 test methods with all
passing (Python 3.12.16 and Node.js 24.24.0, installed dependencies checked).
The wire campaign covers 450 bidirectional Python/Node data exchanges, 320 ordered
same-member cross-binding value projections, known byte vectors, malformed inputs,
pin/range/context refusal and actual synthetic loopback HTTP GET, CloudEvents
HTTP POST and Modbus TCP fixed read exchanges. Separately, a local supplemental
MessagePack 1.2.4 library check passed 50 bidirectional sample exchanges using
the same uint32 scope; this optional oracle is not a mandatory CI dependency.
The peer is a separate implementation maintained in the same project; it is not
external independent review, a qualified vendor stack or certification.
No actual vehicle network, physical devices or accelerator was used.
No catalog entry is fully qualified. The strict completion command exits 2
and reports BLOCKED. The required candidate verification job runs the tests
and requires Node.js; missing required tools do not count as a pass.
Full native protocol, hardware, runtime, safety/security qualification and
independent approval remain NOT RUN. See [binding program](../bindings/README.md).
