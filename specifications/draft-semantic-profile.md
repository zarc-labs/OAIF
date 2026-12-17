# Draft semantic profile — review proposal

> **Specification:** OAIF-STD-018 · **Version:** 1.0.0 · **Status:** DRAFT — review proposal · **Contract:** unregistered · See [`README.md`](README.md) for the specification registry.

Status: non-normative original proposal. No approved specification version, namespace, wire format, extracted contract, product pin or license is established here. Context: ZARC CR-003 and issues #1227/#1231. This proposal is independently readable without product checkouts.

## Separation of contract and realization

A contract identifier and revision identify meaning, not a particular programming language, runtime, encoding, OS or transport. Separate the semantic definition, representation profile, mapping revision and implementation identity. A representation MUST NOT redefine quantity, authority, validity, effect or error semantics. An adapter that cannot preserve those properties MUST report incompatibility rather than fabricate an equivalent representation.

## Proposed review dimensions

| Dimension | Candidate specification obligation | Required review evidence |
| --- | --- | --- |
| Identity | Stable identifier and independently versioned semantic revision | Unambiguous registry resolution; identity collision tests |
| Values | Explicit value kind, units, scale, finite bounds and null/unknown semantics where applicable | Boundary fixtures including unit and representation mismatch |
| Lifecycle | Allowed states and transitions, prerequisites and failure outcomes | Transition table and invalid-transition cases |
| Time | Declared clock domain, epoch, freshness and uncertainty where relevant | Cross-clock and unavailable-time cases |
| Authority | Distinguish observation from proposal and authorized effects | Role and effect review; no implied reverse authority |
| Error | Defined failure category, diagnostic and effect on existing state | Negative tests showing rejection and unchanged state where required |
| Compatibility | Explicit producer/consumer direction, version ranges, mandatory features and negotiated profile | Positive and negative compatibility vectors |
| Mapping | Exact encoding edition, mapping revision, capacity and semantic preservation | Independent comparison and reproducible generation |

## Candidate compatibility rules

Version numbers alone do not prove compatibility. A receiver MUST understand every mandatory feature and the effective meaning of a record. A declared optional addition can be compatible only if older consumers are explicitly permitted to ignore it and its omission cannot alter mandatory behavior. A changed unit, meaning, required field, authority or error effect needs a reviewed incompatible-change disposition or an explicit conversion with proven semantics. Reject unnegotiated major revisions; do not silently downgrade. An implementation's supported range, a schema's revision and an encoding's edition are separate identities.

## Original synthetic review vectors

These are proposed conceptual cases, not tests of any existing ZARC or Studio implementation. The illustrative read-only record is a laboratory scalar observation with integer value in a synthetic unit, allowed inclusive range 0–10, status available or unavailable, and a declared semantic major revision 1. No actual vehicle signal, protocol, actuator or operational authority is defined.

| Case | Input description | Proposed outcome |
| --- | --- | --- |
| S01 | Available value 0 with agreed major 1 and declared unit | Admit |
| S02 | Available value 10 with agreed major 1 and declared unit | Admit |
| S03 | Available value 11 | Refuse out-of-range value |
| S04 | Available value with a different unit and no conversion | Refuse incompatible meaning |
| S05 | Unavailable observation with no numeric value | Admit explicit unavailable state |
| S06 | Unavailable observation carrying a numeric value as current | Refuse contradictory state |
| S07 | Major 2 offered to major-1-only consumer | Refuse incompatible revision |
| S08 | Unknown mandatory semantic feature | Refuse unsupported feature |
| S09 | Explicitly ignorable optional metadata | Admit without changing mandatory meaning |
| S10 | Read-only observation interpreted as an actuation request | Refuse the unrelated authority |

In this illustrative fixture only, the record MUST be a mapping with the declared fields; an unknown top-level field is not presumed ignorable. The optional metadata container is explicitly designated ignorable and MUST be a mapping. The mandatory-feature container, when present, MUST be a list and MUST be empty for this receiver. Malformed record or extension-container types are refused without changing observation meaning. These rules do not select a normative wire encoding.

The executable examples in tests/test_draft_semantic_profile.py are self-checks of the proposal; an independently implemented harness and independently reviewed expected outcomes remain required. These cases are intentionally illustrative; they do not establish conformance or safety qualification.

## Exit gates

Before a normative candidate: complete rights and public-surface classification, choose a reviewed version and profile vocabulary, resolve canonical encoding and numeric precision rules, specify API/ABI per selected profile, and execute independent positive, negative, boundary and compatibility fixtures. Publish immutable provenance and digests only after approval. Keep existing product contract authority and consumer pins unchanged until an approved cutover and verified compatibility.
