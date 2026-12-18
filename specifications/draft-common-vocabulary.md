# Common semantic vocabulary — review proposal

> **Specification:** OAIF-STD-003 · **Version:** 1.0.0 · **Status:** DRAFT — review proposal, not normatively admitted · **Contract:** unregistered (no `draft.oaif.*` contract ID) · See [`README.md`](README.md) for the specification registry.

Not normative. This document distinguishes mathematical meaning, parsed
representation and language binding. It does not choose a wire encoding.

| Concept | Proposed meaning |
| --- | --- |
| Contract ID | Stable semantic family identifier; not a file name or release tag |
| Revision | Exact semantic definition, independently versioned |
| Representation profile | Rules for encoding a semantic value; separately versioned |
| Binding | Language-specific types and refusal behavior; not a wire format |
| Quantity | Identified measured concept; unit and scaling are explicit |
| Clock domain | Scope within which timestamps can be compared |
| Epoch | Explicitly allocated continuity scope; never silently inferred |
| Quality | Declared confidence/usability; distinct from value availability |
| Authority | Permission to produce a claim or effect; not implied by validity |
| Provenance | Producer and configuration identities; not proof of authenticity |

Parsed observation integers are mathematical integers in the declared
range; JSON Schema and the JavaScript example therefore permit a parsed
integral number. Python observation admission accepts an exactly integral
finite float within the same bound. The native numeric Python binding
requires actual int arguments, excludes bool, and does not coerce floats.
C uses exact-width typed inputs. A language adapter MUST check range and
meaning before invoking a binding. These distinctions are deliberate;
a JSON lexical encoding profile and conversions MUST be separately reviewed.

Outcome names are contract-specific until the common status vocabulary is
admitted. No implicit mapping between LOST, unavailable, INVALID, refusal
and overflow is established by similar names. A refused operation MAY NOT
invent a result. Stateful transitions define any explicitly allowed
failure effects; otherwise refusal preserves state.

No existing draft revision or historical candidate is overwritten by this
informative vocabulary.

## Normative keywords (RFC 2119 and RFC 8179)

OAIF specification drafts and requirements records use the keywords
`MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT`, `RECOMMENDED`, `MAY` and
`OPTIONAL` with the meanings defined by RFC 2119 ("Key words for use in
RFCs to Indicate Requirement Levels", S. Bradner, IETF, March 2017) as
clarified by RFC 8179 ("Ambiguity of Uppercase vs Lowercase in RFC 2119
Key Words", B. Leiba and S. Bradner, IETF, May 2017):

- **MUST**, **MUST NOT**, **SHALL**, **SHALL NOT**: absolute requirement
  of the specification; an implementation that violates them does not
  conform.
- **SHOULD**, **SHOULD NOT**: there may exist reasons under particular
  circumstances to ignore a particular item, but the full implications
  MUST be understood and evaluated before the choice is made.
- **RECOMMENDED**: synonym for **SHOULD**.
- **MAY**: optional; a conforming implementation is permitted but not
  required to implement the item.
- **OPTIONAL**: synonym for **MAY**.

Per RFC 8179, only the uppercase spellings carry the keyword meanings;
lowercase or mixed-case occurrences of "must", "should" or "may" in
prose are ordinary English and carry no keyword force.

### Rights notice for the RFC-derived text above

The keyword definitions reproduced above are quoted from IETF documents
(RFC 2119, RFC 8179, BCP 14). Copyright (C) IETF Trust and the persons
identified as the document authors. This document is subject to BCP 78 and
the IETF Trust's Legal Provisions Relating to IETF Documents
(https://trustee.ietf.org/license-info) in effect on the date of publication
of those documents; those provisions, including the Simplified BSD License
grant applicable to code components extracted from IETF documents, describe
the rights and restrictions on the quoted text. OAIF is not an IETF document
and claims no IETF endorsement.

Recording this notice is not a rights clearance. Whether near-verbatim
reproduction of the keyword definitions in a non-IETF document distributed
under the repository's Apache-2.0 licence is within the Legal Provisions
grant is an open question tracked in
[`governance/rfc-keyword-rights-review.json`](../governance/rfc-keyword-rights-review.json)
and routed to the owner for external review; see
[`LICENSING.md`](../LICENSING.md).

These drafts are DRAFT review proposals and are not normatively admitted
(see `GOVERNANCE.md`); within a draft, a keyword expresses a
draft-level obligation of the proposed contract, pending owner admission.
The candidate SRS register (`requirements/draft-increment-01/`, generated
into `OAIF-SRS-draft.md`) uses "shall" as its single draft-level
normative modal; there "shall" carries the RFC 2119/8179 `MUST` sense at
draft level.

## Normative language

English is the sole normative language of OAIF specification drafts and
requirements records. Any translation, summary or localized rendering is
a non-normative aid; in any conflict or ambiguity, the English text
governs.
