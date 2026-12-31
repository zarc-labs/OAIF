# JSON encoding

An OAIF JSON document is one UTF-8 JSON text representing an object. Parse exactly one complete text, allowing only JSON whitespace outside its value. No byte-order mark, duplicate object property name, unpaired Unicode surrogate, non-finite numeric token or trailing non-whitespace content is admitted. JSON numbers used in declarations must be interpreted consistently with the schema and the exact-value rules of the applicable module. Values requiring unrestricted integer precision are encoded by the decimal-string fields specified in SEMANTICS.md.

Object property order has no semantic significance; array order has semantic significance. JSON text spelling is distinct from its decoded value; this encoding module does not define a general byte-level canonical serialization algorithm. The restricted artifact-identity serialization is specified separately in ENGINEERING-PACKAGE.md. Schema lexical patterns consume the entire string; a trailing line terminator is not accepted as part of an identifier, version, digest or decimal string. A producer shall not require consumers to infer information from whitespace or object member order.

| Rule | Requirement |
|---|---|
| EN-R01 | Decode exactly one UTF-8 JSON object and refuse a byte-order mark or trailing non-whitespace. |
| EN-R02 | Refuse duplicate object names, unpaired surrogates and non-finite numeric tokens. |

encoding.cases.json contains synthetic UTF-8 text strings and portable expected parsing outcomes. PARSE_ADMIT means only that the encoding is well formed; it does not mean the result is a schema-valid OAIF document. PARSE_REFUSE means the text is not one well-formed UTF-8 JSON object under the rules above. An encoding outcome refuses only as PARSE_REFUSE: EN-R01 and EN-R02 are both decided at parse time, so no EN_* refusal code exists and no module-specific code applies to an encoding failure.
