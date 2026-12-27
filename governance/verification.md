# OAIF verification boundary

The mandatory OAIF verification lane is provider-free and contract-level.

It may verify:

- tracked-file and manifest integrity;
- JSON/YAML structural validity;
- canonicalization and identifier rules;
- contract references, constraints and profile completeness;
- portable conformance vectors;
- documentation and governance consistency.

It does not verify:

- runtime execution or deployment;
- native protocol stacks or hardware;
- performance, timing or safety;
- production SDKs;
- external implementation interoperability;
- product acceptance or consumer cutover.

A local or hosted pass is evidence for the checked OAIF revision only. It is not independent approval. External peer evidence is conditional on promoting an external interoperability or qualification claim.

## Hosted verdict ledger

| Run | Revision | Trigger | Evidence |
| --- | --- | --- | --- |
| [51876660536](https://github.com/zarc-labs/OAIF/actions/runs/51876660536) | `c5403df254c782fa5d0edff943ac072ba441ee3e` | `push` | `success`; 1,144 tests reported by the hosted run |
