# Typed engineering values

value-document.schema.json identifies a native document containing an admitted semantic library, optional timing declarations and typed entries. Apply the structural schema, the embedded library's complete semantics, and applicable timing semantics before evaluating each value. It does not represent a transported or measured value by itself.

| Rule | Requirement |
|---|---|
| VD-R01 | Entry IDs shall be unique; a primitive name is used directly, while a named type is referenced by its local identifier prefixed with @; every named type shall resolve locally (VALUE_DUPLICATE, VALUE_TYPE). |
| VD-R02 | Integer primitives and fixed storage values are canonical decimal strings, with no leading zeroes, plus sign or negative zero, and within their exact storage bounds (VALUE_INTEGER). Fixed values represent raw storage, interpreted under SEMANTICS.md. |
| VD-R03 | Finite float16, float32 and float64 values are respectively four, eight and sixteen lowercase hexadecimal digits representing IEEE binary16, binary32 and binary64 bit patterns in most-significant-digit-first order. All-ones exponent patterns refuse (VALUE_FLOAT). Signed zero is distinguishable. Arithmetic and conversion are not inferred. |
| VD-R04 | Enumeration values shall equal a declared symbol; flags shall contain only declared flag bits. Both use canonical nonnegative decimal strings within declared widths (VALUE_ENUM, VALUE_FLAGS). |
| VD-R05 | Records are objects with exactly the declared required fields plus any declared optional fields. All present fields are recursively admitted by their declared types (VALUE_RECORD). Array values have the exact declared length; sequence values have at most the declared capacity. Both recursively admit every element (VALUE_LENGTH). Optional values are null or an admitted element. Variants contain exactly tag and value; the tag selects a declared alternative and the value shall admit under that alternative (VALUE_VARIANT). |
| VD-R06 | Boolean values are JSON booleans. String values are Unicode scalar sequences. Byte values are arrays of JSON integer tokens from zero through 255; Boolean values, fractional spellings and exponent spellings are not octets even when numerically equivalent. Bounded text and byte values additionally satisfy declared byte or octet limits (VALUE_TYPE, VALUE_LENGTH). |
| VD-R07 | Duration is a signed 64-bit canonical decimal string denoting nanoseconds. Timestamp is exactly clock and ticks; the clock resolves in the admitted timing module and ticks is a signed 64-bit canonical decimal string interpreted in that clock's declared tick unit (VALUE_CLOCK); invalid duration integers refuse as VALUE_INTEGER. No cross-clock conversion or civil-time inference is made. |

value-document.example.json uses synthetic values only. value-document.cases.json applies JSON Pointer set operations followed by removes. SCHEMA is structural refusal; VALUE_* and any embedded module-specific refusal indicate semantic refusal. ADMIT means both passes. A document may reference its local clock identity, but the language does not interpret it as a timestamp from a physical measured device.

## Map, tensor and rational values

| Rule | Requirement |
|---|---|
| VD-R08 | A map value is a JSON object; key count shall not exceed maxEntries and each nonempty Unicode scalar key's UTF-8 byte length shall not exceed maxKeyUtf8Bytes (VALUE_MAP). Recursively admit every value by valueType. A tensor value is a flat JSON array of exactly the product of its declared shape (VALUE_LENGTH), in row-major logical order, last index varying fastest; admit each element against its numeric element type. A rational value is an object containing exactly numerator and denominator, canonical decimal strings with signed 64-bit numerator, positive unsigned 64-bit denominator, reduced to lowest terms (VALUE_RATIONAL). No implicit conversion, precision loss or layout inference is permitted. |
