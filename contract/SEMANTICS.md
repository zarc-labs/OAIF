# Semantic library
Normative semantic library.

This module addresses semantic precision, complete unsigned 64-bit symbols, fractional fixed-point offsets, bounded strings/octet sequences and field-level physical quantities. It defines declarations, not model execution, transport, or interoperability. Its format identifier is independent of the product release version.

## Admission
Apply the JSON parsing conventions in ENCODING.md and JSON Schema 2020-12 against semantic-library.schema.json. Then apply the rules below. A schema pass alone is not semantic admission. Use exact integer/rational arithmetic for the declared numbers. IDs are case-sensitive within the documented scopes. Unsupported type forms or references are refused, not inferred. This library defines only local references; cross-library record composition is explicitly scoped to DOMAIN-CATALOG.md; imports inside library declarations remain prohibited.

| Rule | Normative requirement | Refusal |
|---|---|---|
| SL-IDENTITY | The format token shall match the semantic library schema and shall not be inferred from a product release version. | SCHEMA |
| SL-R01 | IDs are unique separately in units, quantities, frames and types. | SEM_DUPLICATE_ID |
| SL-R02 | Symbol values are unique, symbol names unique, and values lie in [0, 2^bits - 1]. A flag value has exactly one set bit. The decimal string denotes the integer exactly, including values above 2^53. | SEM_DUPLICATE_SYMBOL_VALUE, SEM_DUPLICATE_SYMBOL_NAME, SEM_SYMBOL_BOUND, SEM_FLAG_BIT |
| SL-R03 | For a signed rational (offset), its numerator is in the signed 64-bit range; for a positive rational (scale), its numerator is in the positive unsigned 64-bit range. Every denominator is positive and in the unsigned 64-bit range. Reduce the ratio to lowest terms; canonical zero is 0/1. Apply the same rules to unit scale/offset and fixed scale/offset. | SEM_RATIONAL_BOUND, SEM_RATIONAL_REDUCED |
| SL-R04 | Physical dimensions are ordered exponents of length, mass, time, electric current, thermodynamic temperature, amount of substance, luminous intensity. A quantity's canonical unit must resolve locally and have its exact dimension vector. Semantic-library admission alone does not assert that a designated unit is a normalized measurement basis; the physical-measurements profile additionally requires unit scale 1 and offset 0 under MD-R02. A library with a non-normalized canonical unit may describe quantities but shall not be used to admit measurements of that quantity. | SEM_UNRESOLVED_UNIT, SEM_QUANTITY_DIMENSION |
| SL-R05 | A record field's quantity and unit occur together or neither occurs. Each resolves in its local table and their dimensions match. A quantity-bearing field must be a numeric primitive or a locally resolved fixed type. Frames, if present, resolve locally. Equal dimension or unit spelling does not imply equal quantity meaning. | SEM_FIELD_QUANTITY_PAIR, SEM_UNRESOLVED_QUANTITY, SEM_UNRESOLVED_UNIT, SEM_FIELD_DIMENSION, SEM_FIELD_TYPE, SEM_UNRESOLVED_FRAME |
| SL-R06 | Record field names are unique in their record. All named type references resolve within this library and the named composite-type dependency graph is acyclic. | SEM_DUPLICATE_FIELD, SEM_UNRESOLVED_TYPE, SEM_TYPE_CYCLE |
| SL-R07 | Each frame's axes are unique, and a parent, if supplied, resolves within this library. Parent relations form an acyclic graph. A frame's textual description is not a coordinate transform. Frame-dependent values cannot be implicitly transformed. | SEM_DUPLICATE_AXIS, SEM_UNRESOLVED_FRAME, SEM_FRAME_CYCLE |
| SL-R08 | A boundedText value is a Unicode scalar sequence whose UTF-8 byte length does not exceed maxUtf8Bytes. A boundedBytes value denotes octets with length at most maxBytes. These are value obligations; the library schema admits declarations only. | value refusal, outside the declaration corpus |
| SL-R09 | Unit transforms use canonical = value * scale + offset, where scale and offset are exact rationals. A conversion is admissible only between the same identified quantity and dimension and matching applicable frame semantics. Compute inverse by subtraction then division. Fixed type represents value = raw * scale + offset. Inverse fixed conversion applies rounding nearest-even, floor or exact rejection respectively. A result outside the integer storage domain refuses; no silent saturation. | value refusal, outside the declaration corpus |
| SL-R10 | Array types designate an element type and exact positive length; sequence types designate an element type and maximum length. Optional types designate one element type; variant types designate a finite list of unique alternative tags and types. All named references resolve locally and the complete composite type graph is acyclic. | SEM_DUPLICATE_ALTERNATIVE, SEM_UNRESOLVED_TYPE, SEM_TYPE_CYCLE, SCHEMA |

## Canonical form and examples
JSON object property order is insignificant; array order is significant. Rational strings use canonical decimal integer notation. Semantic identity requires the exact library identity, version and local identifier; version equality must not be inferred from release version. A complete library is given in semantic-library.example.json. The 64-bit highest flag and highest unsigned enumeration code are deliberate valid examples, not JSON numbers.

## Portable declaration cases
semantic-library.cases.json applies each set or remove operation to a fresh copy of the example. Operations replace existing fields, or add an optional field at its explicitly supplied pointer. Each pointer uses JSON Pointer syntax with decimal array indexes. For this corpus each mutation has one primary expected outcome. SCHEMA is structural refusal; SEM_* is semantic refusal; ADMIT means both passes. If several rules fail, report one or more reasons rather than claiming admission. No independent implementation or deployed behavior is established by these declarations.


## Portable value cases
semantic-library.values.json defines exact rational inputs and outputs. A case may replace the example's rounding or bound for that one trial; do not modify the source example. For boundedBytes, octets are integers 0 through 255. VALUE_LENGTH indicates a declared maximum exceeded; VALUE_DIMENSION indicates a dimensional mismatch; VALUE_FRACTION indicates exact conversion cannot be represented; VALUE_OVERFLOW indicates integer storage overflow. These cases are separate from declaration admission. They use the fictional local library only and establish neither device behavior nor independent interoperability.

## Bounded maps, tensors and exact rational types

| Rule | Normative requirement | Refusal |
|---|---|---|
| SL-R11 | A map has a locally resolved valueType, positive maxEntries and maxKeyUtf8Bytes. Keys are nonempty Unicode scalar strings. A tensor has a shape of one to eight positive dimensions and an element type that is a numeric primitive or a locally resolved fixed type. The exact product of dimensions shall not exceed 1048576. A rational type denotes reduced signed-rational values as specified in VALUE-DOCUMENT.md. Map values and tensor elements participate in the same acyclic named-type dependency graph as other composed types. | SEM_UNRESOLVED_TYPE, SEM_TYPE_CYCLE, SEM_TENSOR_ELEMENT, SEM_TENSOR_SIZE, SCHEMA |

These declarations define logical content only; tensor values do not prescribe hardware memory addresses, strides, accelerator placement, inference or device behavior.
