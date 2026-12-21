# W3C WoT TD / Binding Registry ↔ OAIF concept mapping — DRAFT, recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT mapping note**, authored 2026-12-21 in branch `gap/issue-355-wot-td2` at
`9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main), filed under OAIF issue #355. This
note is a **draft pending owner admission**: it proposes no catalog row, no crosswalk entry and no
specification change, and it takes effect as guidance for nothing until the owner admits it. All
rows below are conceptual analogies recorded for owner review — no equivalence, conformance,
compatibility or interoperability claim is made or implied in either direction.

## Boundary this note respects

`specification/interoperability.md:5` (measured at `9540a15`): "The candidate defines binding review
records, not a discovery wire protocol or automatic runtime deployment tool." Every comparison below
is therefore **offline and review-only**: OAIF artifacts are compared as reviewed documents, not as
runtime participants. This note uses no discovery or runtime-execution language for OAIF; where the
WoT side has a runtime or discovery concept, the row says so and records that OAIF has no analogue.

WoT-side facts come from the dated public sources listed in the companion tracking record
`research/wot-td2-binding-registry-tracking-2026-12-21.md` (all fetched 2026-12-21); the body-level
census stays in `research/standards-body-alignment-2026-12-21.md` and is not restated here.

## Concept mapping table (draft analogies only)

| WoT TD / Binding Registry concept (as recorded in the dated sources) | OAIF concept (in-tree, at `9540a15`) | Relationship recorded |
| --- | --- | --- |
| Thing Description instance: metadata + Interaction Affordances (Property/Action/Event) + data schemas, JSON/JSON-LD serialization (TD 2.0 FPWD, source 3) | Semantic contract: `id`/`version`/`members`/`types` per `specification/core.md` and `schemas/interface.schema.json`; digest-pinned normalized bytes | Analogy: both declare technology-neutral interaction meaning. Difference: an OAIF contract is a versioned, digest-pinned review artifact admitted through repository gates; a TD instance is a self-describing document intended for runtime consumption. No equivalence. |
| Thing Model: template of affordances with reduced communication metadata, from which TD instances are derived (TD 2.0 FPWD §1.2, source 3) | OAIF contract as meaning-first artifact decoupled from any target technology; binding choice recorded separately | Analogy only: both separate "what interactions exist" from "how they are represented on the wire". OAIF has no derivation/generation mechanism recorded here. |
| Forms and protocol bindings: protocol-specific metadata per affordance; TD Context Extensions add bindings (TD 2.0 FPWD §7–8, source 3) | Binding declaration + binding review record: `schemas/binding.schema.json` maps every contract member to target identifiers with status `exact/conditional/lossy/unsupported` (`specification/interoperability.md:34`, `:295`) | Analogy: both describe how an abstract interaction is represented by a target technology. Difference: an OAIF binding review record is an offline review artifact whose classifications are proposals until independently tested; a Form is wire-facing metadata. OAIF records lossy/unsupported semantics explicitly; the recorded WoT sources describe no equivalent disposition taxonomy. |
| WoT Binding Registry: registry-track document; entries are rows with lifecycle `Initial -> Current -> Superseded/Obsolete`, custodian, submitters and reviewers; stable links and immutable versioned content; pilot phase, placeholder table only (source 4) | Catalog rows with states (`EXECUTABLE_SLICE`, `PLANNED_NOT_TESTED`, …) plus the qualification gate and binding review records (`specification/interoperability.md:57`, `bindings/README.md` global binding program) | Analogy of governance shape only: both maintain a governed list of admissible bindings with lifecycle/status and review roles. Differences: the WoT registry is a W3C process registry for wire-level protocol bindings; the OAIF catalog is a review surface for binding research, and OAIF admission is owner-gated. No submission or transition mechanism is proposed here. |
| Registry evidence rules: transition to `Current` requires implementation experience, test reports, independent reviews (source 4) | OAIF qualification evidence and executable slices; "A tested slice does not establish full native-stack compatibility" (`specification/interoperability.md:57`) | Analogy: both require implementation evidence before a binding is recommended, and both record that partial evidence is not full compatibility. OAIF qualification states remain governed by repository gates; nothing here assesses or upgrades any state. |
| WoT Profile (WOT-PROFILES, November 2020, cited in the FPWD bibliography); charter restricted to cross-domain vocabularies (source 1) | OAIF `profiles` and `facets` (`specification/core.md`, `specification/profiles.md`) | Weak analogy: both specialize a core model with rule sets. The charter's cross-domain restriction is recorded as the whitespace observation in the tracking record — observation only, no target or opportunity claim. |
| Provider/consumer side: TD instances hosted by Things or externally; Consumers process TDs at runtime (FPWD abstract, source 3) | Provider offers and consumer requirements as engineering inputs, "not automatically trusted advertisements" (`specification/interoperability.md:5`) | Boundary row, not an analogy: OAIF explicitly defines no discovery wire protocol and no runtime deployment tool; offers/requirements are reviewed inputs. WoT Discovery and WoT Runtime have **no OAIF analogue recorded here**. |

## No-mapping rows (recorded explicitly)

- **Discovery**: WoT Discovery is outside this note; OAIF defines no discovery wire protocol
  (`specification/interoperability.md:5`). No comparison is drafted.
- **Runtime/servient/execution**: TD processing, Servents and binding-instance execution on the wire
  (sources 3–4) have no OAIF analogue; OAIF remains review-only and offline.
- **Security schemes**: TD `securityDefinitions`/security vocabulary (source 3) is not mapped; OAIF
  security policy appears in consumer requirements, and mapping it would be a normative exercise
  reserved for the owner.

## Owner-gating

If the owner ever admits a TD 2.0 / Binding Registry catalog row or crosswalk entry, this draft is
input material for that act, not the act itself. The admission channel recorded today is proposal 1
of `research/standards-body-alignment-2026-12-21.md`. Until then this file admits nothing, changes
nothing and obligates nothing.

## What this note does NOT claim

- No conformance, qualification, certification, compatibility or acceptance claim about WoT TD 1.1,
  TD 2.0, the WoT Binding Registry or any OAIF artifact; no W3C affiliation.
- No equivalence claim between any row above; every row is a recorded analogy for owner review.
- No discovery, runtime, wire-protocol or deployment language for OAIF; OAIF stays review-only.
- No TD 2.0 draft-content assertions; the FPWD is cited for structure-level concepts only, per the
  tracking record's source list and issue #355's non-goals.
- No catalog or `specification/` edit; the mapping is DRAFT pending owner admission.
- No reviewer, approver or signer identity is named or implied anywhere in this note.