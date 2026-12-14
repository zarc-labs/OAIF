# OAIF — Open Automotive Interface Framework

**Status: project bootstrap; no normative specification or release is approved.**

OAIF is a proposed vendor-neutral framework of automotive interface specifications and independently executable conformance contracts. It is intended to support multiple implementations without requiring any particular runtime, operating system, hardware vendor, engineering tool or cloud service.

## Relationship to the ecosystem

- OAIF: proposed authority for reviewed, rights-cleared public interoperability definitions.
- [ZARC](https://github.com/zarc-labs/ZARC): reference implementation and runtime platform; retains its present contract authority until an approved OAIF cutover.
- [ZARC-Studio](https://github.com/zarc-labs/ZARC-Studio): engineering workbench, simulation orchestration and digital twin tooling.

OAIF must be independently consumable and testable without either product checkout. Product internals, vehicle-specific data, restricted third-party material and product requirements are not automatically OAIF specifications.

## Transition

The controlling transition is [ZARC #1231](https://github.com/zarc-labs/ZARC/issues/1231), coordinated through [#1219](https://github.com/zarc-labs/ZARC/issues/1219). Classification and provenance precede extraction. Approved immutable releases precede consumer migration; both consumers must pass compatibility checks before duplicate authoring authority is retired.

No specification, API rename, license selection, trademark clearance, certification or release approval is asserted by this bootstrap. Existing product contracts and published versions remain unchanged. Licensing and rights clearance for subsequent contributions and extracted material remain explicit review gates.

This repository currently provides project direction only; it is not an implemented or recognized international standard.
