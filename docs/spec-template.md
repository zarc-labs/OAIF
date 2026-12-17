# OAIF specification template

> **Document:** OAIF-STD-TPL · **Version:** 1.0.0 · **Status:** DRAFT — authoring template, not a normative admission

Every new OAIF specification draft MUST follow this template, and MUST be
registered in [`specifications/README.md`](../specifications/README.md)
with a stable `OAIF-STD-0NN` identifier. Filenames follow the existing
`draft-<topic>.md` convention; the stable ID, not the filename, is the
canonical reference.

## Required header block

Immediately below the H1 title, every draft MUST carry this block (values
illustrative):

```markdown
> **Specification:** OAIF-STD-0NN · **Version:** 1.0.0 · **Status:** DRAFT — <short status> · **Contract:** <provisional draft.oaif.* ID or "unregistered"> · See [`README.md`](README.md) for the specification registry.
```

- **Specification**: the stable registry ID; never reused or renumbered.
- **Version**: semantic version of the draft content; starts at 1.0.0 and
  is bumped in any reviewed change wave (see the SemVer target in
  `GOVERNANCE.md`).
- **Status**: honest current status. OAIF drafts are DRAFT review
  proposals; nothing in this directory is a normative admission, a
  production contract, or a rights clearance (see `GOVERNANCE.md`).
- **Contract**: the provisional `draft.oaif.*` contract ID from
  `registry/draft-interfaces.json`, or "unregistered" for descriptive
  models that register no contract.

Existing status prose (issue references, source bases, review caveats) is
preserved below the block; the block adds stable identity, it does not
replace the draft's own honesty statements.

## Required sections

1. **Purpose and scope** — what the draft defines and, just as
   importantly, what it deliberately does not (no wire encoding, no
   product ABI, no safety classification, unless explicitly reviewed).
2. **Normative keywords** — the draft uses `MUST`, `SHOULD`, `MAY` and
   their relatives with the meanings of RFC 2119 as clarified by RFC
   8179, per
   [`draft-common-vocabulary.md`](../specifications/draft-common-vocabulary.md#normative-keywords-rfc-2119-and-rfc-8179).
   Uppercase only; lowercase prose modals carry no keyword force.
3. **Semantic contract** — the mathematical/semantic meaning, identities
   (contract ID, revision, representation, binding) and refusals.
4. **Conformance criteria** — the checkable rules an implementation
   MUST satisfy to claim the draft profile, each traceable to a
   verification method (test vector, paired py/js validator, review
   check) named in `registry/draft-interfaces.json` where a contract is
   registered.
5. **Review status and evidence** — what has been reviewed, what remains
   pending (independent semantic review, rights clearance), and the
   source base commit where the draft registers already-implemented
   semantics.

## Normative language

English is the sole normative language of OAIF specification drafts and
requirements records. Translations are non-normative aids; the English
text governs in any conflict.

## Licensing

New specification drafts are eligible for Apache-2.0
(`governance/project-policy-decision.json`,
`governance/licensing-policy-amendment.json`); see `LICENSING.md`.
Drafts pinned by committed review evidence MUST NOT be edited without an
owner-recorded pin-refresh decision.