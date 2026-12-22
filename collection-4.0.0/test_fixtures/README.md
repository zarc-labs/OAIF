# Non-normative reference test fixtures

This directory is test-only. Its synthetic arithmetic provider, cooperative action, and bounded sample history are examples used to exercise declared contracts. They are not OAIF product APIs, simulators, device drivers, or application runtimes. Contract declarations remain under `../study/` and `../dialect4/`; the standalone contract verifier does not load anything in this directory.

The source-dialect tests use the exact legacy authoring checkout identified in the collection manifest. Independent 4.0.0 behavior tests exercise the fixture through the separate grammar. Neither constitutes an external implementation or physical qualification.
