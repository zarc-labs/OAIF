# Common semantic vocabulary — review proposal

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
C uses exact-width typed inputs. A language adapter must check range and
meaning before invoking a binding. These distinctions are deliberate;
a JSON lexical encoding profile and conversions must be separately reviewed.

Outcome names are contract-specific until the common status vocabulary is
admitted. No implicit mapping between LOST, unavailable, INVALID, refusal
and overflow is established by similar names. A refused operation may not
invent a result. Stateful transitions define any explicitly allowed
failure effects; otherwise refusal preserves state.

No existing draft revision or historical candidate is overwritten by this
informative vocabulary.
