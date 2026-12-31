# JSON encoding

An OAIF JSON document is one UTF-8 JSON text representing an object. Parse exactly one complete text, allowing only JSON whitespace outside its value. No byte-order mark, duplicate object property name, unpaired Unicode surrogate, non-finite numeric token or trailing non-whitespace content is admitted. JSON numbers used in declarations must be interpreted consistently with the schema and the exact-value rules of the applicable module. Values requiring unrestricted integer precision are encoded by the decimal-string fields specified in SEMANTICS.md.

Object property order has no semantic significance; array order has semantic significance. JSON text spelling is distinct from its decoded value; this language does not specify a byte-level canonical serialization algorithm. A producer shall not require consumers to infer information from whitespace or object member order.

| Rule | Requirement |
|---|---|
| EN-R01 | Decode exactly one UTF-8 JSON object and refuse a byte-order mark or trailing non-whitespace. |
| EN-R02 | Refuse duplicate object names, unpaired surrogates and non-finite numeric tokens. |

encoding.cases.json contains synthetic UTF-8 text strings and portable expected parsing outcomes. PARSE_ADMIT means only that the encoding is well formed; it does not mean the result is a schema-valid OAIF document.
