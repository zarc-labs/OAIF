# Draft read-only observation profile 1.0

Status: REVIEW PROPOSAL, not normative, not a production or safety contract.
This original proposal extends the review dimensions in draft-semantic-profile.md.
Its provisional identifier does not establish an approved namespace. It defines
a normalized dimensionless observation, not an actual vehicle signal or actuator.
Rights, independent review and normative admission remain pending.

## Semantics

A record describes a read-only observation from a producer, not an instruction
to change state. Consumers admit a record only if every rule below holds.
Rejection conveys no authority and changes no consumer state. This profile
does not authenticate the producer, prove freshness, or establish clock
synchronization by itself.

- contract is exactly draft.oaif.observation/1; major=1 and minor=0.
  Other versions are incompatible for this receiver; no implicit downgrade.
- producer, epoch and clock_domain are case-sensitive ASCII identifiers, 1–64
  characters, starting with a letter, followed by letters, digits, dot,
  underscore or hyphen. Their allocation is external; equality is exact.
- sequence and timestamp_ms are nonnegative mathematical integers at most
  9007199254740991. Sequence is scoped to producer and epoch; timestamp_ms is
  scoped to clock_domain and epoch. Do not compare timestamps across different
  domains or epochs. This stateless profile does not enforce ordering or replay
  detection. Epoch changes must be handled by the enclosing consumer.
- quality is synchronized or local. Synchronized requires uncertainty_us,
  an integer from 0 to 4294967295, expressing a declared absolute uncertainty
  bound in microseconds. Local forbids uncertainty_us; no cross-clock accuracy
  is asserted. Neither label establishes actual clock trust.
- unit is exactly "1" (dimensionless). Available status requires value_ppm,
  an integer 0 through 1000000 inclusive, representing value_ppm / 1000000.
  Unavailable status forbids value_ppm (absence is not zero).
- mandatory is an empty array in revision 1.0. Unknown mandatory features are
  refused. Optional metadata, when present, is an object and is ignorable;
  it cannot alter the required meaning. Unknown top-level fields are refused.
- Boolean values are not integers. The schema and validators operate on parsed
  data values, not raw JSON bytes. Canonical encoding, duplicate JSON names,
  numeric lexical precision, transport limits, authentication, and stateful
  freshness/ordering rules are outside this review profile.

## Verification

The proposed JSON Schema is at schemas/draft-observation-v1.json. A common
machine-readable vector set is at test-vectors/draft-observation-v1.json.
Two separately coded review validators (Python and JavaScript) evaluate the
same cases, together with the existing JSON Schema validator. Agreement
demonstrates illustrative semantic consistency only, not independent
organizational review or full interoperable automotive implementations.

Run the Python tests with the existing standalone test command. Run
`node conformance/check-observations.mjs` for the JavaScript vector check.
No product checkout or network is needed after verification dependencies
are installed. Node is needed only for the cross-language review check.

No existing product contract, candidate archive, release pin or authority
is changed by this proposal.
