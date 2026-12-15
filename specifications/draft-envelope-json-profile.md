# Canonical observation envelope JSON — review representation

Contract draft.oaif.envelope-json/1, revision 1.0.0. Representation identifier
canonical-envelope-json. Review only; this deliberately restricted profile
does not claim conformance to a general-purpose JSON canonicalization standard.

The semantic value is an admitted observation-envelope/1 record. Encode as
ASCII JSON with no whitespace outside strings, objects ordered by ascending
ASCII key, arrays in order, and numbers represented as nonnegative decimal
integers with no leading zero, exponent, fraction or negative zero. Strings
in this profile are ASCII identifiers and enumerated constants. Maximum
encoded record size is 4096 bytes; no BOM, trailing newline, duplicate
member names, additional fields or unknown extensions. The decoder verifies
the entire byte sequence equals the canonical encoding of the admitted
value. Noncanonical or malformed input refuses without returning a record.
The semantic observation validator is unchanged; integral floats may be
normalized by the encoder before emitting decimal integers.

This is a deterministic representation for one review record family,
not a transport, cryptographic signature, production wire standard or
approved namespace. A digest over its bytes does not authenticate a source.
