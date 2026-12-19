# OAIF 2.0.0 — controlled design baseline

**Decision:** Owner-directed freeze of the complete clean-sheet review candidate, 2026-12-19. This is a fixed engineering reference point, **not an approved normative standard or production release**. No legacy support is required. Previous Git history remains intact.

> As easy to understand as a datasheet, as easy to edit as a configuration file, as precise as an engineering standard, and as portable as an open interface.
>
> Simple by default. Powerful when needed. Extensible by design. Independent forever.

## What is frozen

- One semantic contract, expressed in controlled YAML for people and deterministic JSON for machines; profiles and composition express specialized needs.
- Specifications, all schemas and profile definitions, reference authoring checker, examples, binding catalog, requirements and verification trace, dependencies, tests, and governance.
- Every tracked artifact is pinned by path, byte size and SHA-256 in [baseline-2.0.0.json](baseline-2.0.0.json). The manifest excludes itself; the exact Git commit/tree pins the manifest. The manifest is an integrity record, not a signature, and must be obtained from a trusted revision. CI verifies the full tracked file inventory and all hashes. Run `python -m oaif baseline-verify` to check the artifact bytes offline.
- Prior hosted CI evidence: 87 passing tests on the freeze input revision `932cdee7d47ff94adbf844ca27daca90bb932a30` (run 50425732087 on the default branch, run 50426015758 on `pre-main`), 158 passing tests on the merged revision `50a202412b31791ecbf24b37971e425f9de465ce` (run 50428520058) 176 passing tests on the merged revision `a6baa63647535c7dfe6986216a8b746963253cad` (run 50432398814) 183 passing tests on the merged revision `711aa5efeac5fb12594b1fc7866410d7ef9a03da` (run 50433326353) 205 passing tests on the merged revision `19bc8a52847cee428c30a2029c249f405f07a810` (run 50434999172) 207 passing tests on the merged revision `beff1eed362a4e069cb304caf077cb6dc6f8745f` (run 50437848213) and 209 passing tests on the merged revision `91ee66a34aff93a8c37b2c6ec41d7387bf01b736` (run 50438604183) and 210 passing tests on the merged revision `6e72b8bace246a6a2699219bb60d5803a1641aa8` (run 50439560122) and 211 passing tests on the merged revision `9010e0daac51e5dde79b184f0f91e932f5c32476` (run 50443346924 on `pre-main`, run 50443649360 on `main`). Each later change requires its own CI result; a prior run cannot attest to later changes.

## What is not frozen as qualified

| Scope | Status |
| --- | --- |
| Representative binding targets | 103 |
| Reference slices | 57 (15 wire, 8 model, 34 native) |
| Targets without executable reference slices | 46 |
| Independently fully qualified targets | 0 |
| Normative admission, rights, independent implementation, external/hardware/production qualification | Blocked or not run |
| Release and downstream consumer cutover | Not authorized |

Future compatibility is an extensibility obligation, not a claim that unknown standards can be mapped without assessment. A data slice is not equivalence of units, optional availability, behavior, lifecycle, authorization, timing, security, or safety. A native stack exercise is not system or device qualification. AI, robotic, deterministic, high-performance, embedded and connected profiles require target-specific requirements and proof.

## Remaining qualification

Use `python -m oaif binding-catalog --remaining` for the target-specific residual work. Use the evidence-intake workflow for every candidate binding. Evidence intake currently admits PASS, FAIL, NOT_RUN only; conditional not-applicable judgments require separate approved review policy. File intake fails closed on platforms without no-follow support. Independent evidence review, rights clearance, approved native and device environments, and appropriate performance, safety and security assessments are required before promotion. Consumer use in ZARC or other projects is not authorized by this freeze.

No blanket claim of complete world coverage, proprietary OEM compatibility, or future conformance is made. The representative catalog is not an exhaustive registry of worldwide standards or OEM interfaces.

## Change control

Do not silently edit the frozen candidate. Proposed corrections or new qualifications must identify the frozen revision, document impact and evidence, regenerate the manifest in a reviewed change, and produce a newly identifiable candidate revision with successful CI. Once a normative version is published, changes require a new version. Release authorization and any signed approval remain independent gates; a candidate freeze does not grant them.
