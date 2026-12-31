# Edition 7 candidate semantic-library compatibility and migration
Status: proposed normative module; not an approved release. Provenance: delegated engineering implementation 2026-12-31.

This document defines old-consumer compatibility for the semantic-library/1 module only. It does not claim whole-bundle compatibility with Edition 6. Compare admitted libraries of the same identity, not arbitrary JSON objects; identity mismatch is reported before admission of a different format. The comparison results are compatible, unchanged, breaking or not-comparable. A compatible change means every previously admitted declaration in the old library remains available with the same meaning and representation. It does not establish application behavior.

## Comparison rules
| ID | Rule |
|---|---|
| SC-R01 | Different library identity or format is not-comparable. No implicit interpretation across formats. |
| SC-R02 | Compare entity tables by stable id. Preserve every old entity; removing an old entity is breaking. Adding a separately identified entity is compatible if the complete new library remains admitted. Never infer equivalence from similar names or text. |
| SC-R03 | An existing unit or quantity must remain structurally identical, including the exact dimension, rational transformation, canonical unit and meaning. Any change is breaking. |
| SC-R04 | An existing frame must remain structurally identical, including axes, parent and description. Any change is breaking. |
| SC-R05 | For an existing type, kind and all existing fields and symbol declarations must remain identical. Type declaration changes, including enum or flag additions, bound widening and optional record-field additions, are breaking under this conservative module. A future revised compatibility profile may relax specific rules only with evidence. |
| SC-R06 | Object-key ordering is not significant. Array ordering within existing declarations is significant. Top-level entity-table order does not affect this old-consumer comparison, but may change the document's canonical byte identity. |
| SC-R07 | If the same version identifies different semantic content (top-level table ordering alone is excluded from this comparison), report breaking, even if the change would otherwise be compatible. Equal contents and equal version are unchanged; equal contents with different version are compatible subject to the monotonic version rule. Compare dotted numeric version components as nonnegative integers; a changed version must be greater, not lexicographically greater. |
| SC-R08 | A breaking change requires a higher library major version; the comparison result remains breaking even when the version is increased. A backwards-compatible content addition requires a higher major or minor version. A version-only increment may be a patch increment. Report version policy separately from structural classification. |

## Input and output
The portable cases operate on semantic-library.example.json. Apply each mutation to a fresh copy. Replacement/add/remove uses JSON Pointer; append to an array is denoted by a final "-" segment. Validate the two libraries before comparison. When an edition or library identity differs, report not-comparable and versionPolicy not-applicable. Other inadmissible inputs receive input-refused. Structural equality is defined on parsed JSON values, excluding the version and ignoring top-level entity-table order. For a structural change without a version increment, classification is breaking with versionPolicy refused. For an otherwise compatible addition with a patch-only increment, classification is compatible with versionPolicy refused; version policy and semantic classification are separate.

An admitted comparison is not release approval. A version increment never alters an existing meaning by itself.

## Edition 6 to Edition 7
No automatic Edition 6 bundle migration is declared in this increment. An edition 6 bundle remains an edition 6 bundle. The semantic library may be authored separately using explicit operator-reviewed meanings and unit definitions. Preserve source identifiers and record unavailable data as unresolved instead of guessing. A migration specification must define the exact source format, admitted fields, transformation and unsupported fields, identity correspondence, expected outputs and refusal conditions before claiming migration support.
