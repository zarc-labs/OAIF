# OAIF 6.0.1 release notes

The 6.0.1 specification candidate contains integer-bound corrections and later fixtures that the published `v6.0.0` archive predates. Its contract format is unchanged at `oaif/6.0.0`. The published tag and moving candidate branch must not be assumed byte-identical: identify the selected subject by exact revision and verify its own artifact inventory.

`v6.0.0` remains published and is superseded by `v6.0.1`. Its assets were built from an older `main` revision and are not rewritten in place; compare the archive with this repository before implementing a boundary rule from it alone.

Finalization direction was recorded in [issue #513](https://github.com/zarc-labs/OAIF/issues/513). That direction is not an exact-subject publication decision. The standard review process remains blocked: no independent review, rights clearance or product approval is recorded or implied, and these documents are not evidence that any untested implementation is functionally verified. The published tag's availability and the manifest's pending decision values are separate facts.

## Scope

Edition 6 defines a JSON interface language with named types, typed operations, streaming and explicit refusal rules. Profiles are composable. The core [speed example](edition6/speed.json) has no deployment or governance dependency. The [mapping catalogue](edition6/bundle.schema.json) identifies 32 limited projection subsets. These descriptions do not promise native stacks or full specification equivalence.

The distribution includes schemas, normative text, portable vectors, integration boundaries, trace records and one legacy migration fixture. The 75-record integrated profile is an optional benchmark. Its safety, reviewer, approval and evidence values are fictional. The [work register](edition6/work.json) preserves open implementation and independent evidence needs.

## Migration

Use the exact format oaif/6.0.0. Do not change only the version field on older contracts. Member identities, units, meaning, constraints, extension dependencies and mapping losses must be checked again. The supported migration handles a read-only float32 property with explicit meanings and range. Unsupported fields stop conversion. See [migration commands](edition6/INTEGRATION.md). Keep the original documents and deployment in place until the new consumer accepts the migrated contract. Roll back by restoring the original artifacts.

## Evidence and limits

The release workflow verifies declaration vectors and an isolated synthetic bench. It covers a VSS vehicle-speed leaf, KUKSA readback, local ROS 2 delivery, selected serialized messages and in-memory update recovery. It does not establish independent supplier interoperability, full vehicle behavior, safety certification, regulatory compliance or rights clearance.

Verify the ZIP against its adjacent SHA-256 file from the same trusted run. After extraction, run sha256sum -c SHA256SUMS from the OAIF-6.0.1 directory. File checksums establish byte agreement only. Review [provenance](edition6/provenance.json) and the [release checklist](RELEASE_CHECKLIST.md) separately.
