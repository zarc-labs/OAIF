# Semantic profile reconciliation — informative review

Status: REVIEW ONLY. This is an analysis of existing draft semantics and
a proposal for subsequent work, not a normative metamodel, new registered
contract, API/ABI, licensing decision or production qualification.

Refs: #57, #58, #59; ZARC #1231. Source snapshot:
`850356c156905d2126c035e68649ca52864d4c2b`.
Registry blob `b731276bbab208cf0e4a131fec168ba4137e5f83`.
All 13 registered entries were read at that commit, together with the
nine distinct specification files and the introductory semantic profile.
No fixture execution or downstream caller qualification was performed
for this reconciliation.

## Existing draft contract mappings

All IDs below are prefixed with `draft.oaif.` and suffixed with `/1`;
all have registry revision 1.0.0. The proposed analytical dimensions
are value, context, transition/effect, refusal and dependency. They do
not override the linked specification.

| Profile and source | Value and context | Transition, effect and refusal | Semantic dependencies / outstanding review |
| --- | --- | --- | --- |
| [observation](../specifications/draft-observation-profile.md) | Dimensionless ppm [0,1000000]; producer, epoch, clock domain, sequence and ms timestamp bounded to 2^53-1; synchronized uncertainty bounded to 2^32-1 µs | Stateless read-only admission; unavailable omits value; unknown required features/fields refuse; no state change | Ordering external; clock labels do not establish trust; optional metadata explicitly ignorable |
| [numeric-scaling](../specifications/draft-numeric-profile.md) | Three signed 32-bit integers, positive denominator; exact rational; Q16.16 scale 65536 | Nearest, ties away from zero; INVALID or OVERFLOW has no value and preserves binding destination | No dependence on host float mode; no saturation, wrapping or ABI |
| [binary32-conversion](../specifications/draft-binary32-profile.md) | Unsigned 32-bit numerical bit pattern; exact finite mathematical magnitude including subnormals | Nearest integer, ties away from zero; signed zero becomes 0; exponent 255 INVALID; rounded signed-32 overflow refuses | Not a general floating-point arithmetic or wire profile; no host layout assumption |
| [clock-quality](../specifications/draft-stateful-profile.md#clock-quality-draftoaifclock-quality1) | Anchor/domain/epoch; ms time, µs uncertainty, bounded to 2^53-1; ppm drift | Exact ceiling growth; synchronized, holdover or latched LOST; INVALID preserves state | External anchor authority and epoch uniqueness; no implied clock trust |
| [record-sequence](../specifications/draft-stateful-profile.md#record-sequencing-draftoaifrecord-sequence1) | Admitted observation; selected producer, epoch, domain; sequence/time | Strict increase in sequence and nonregressing time; gaps allowed; refusal preserves state | observation/1; external epoch action; no durable replay or delivery assurance |
| [service-lifecycle](../specifications/draft-stateful-profile.md#service-lifecycle-draftoaifservice-lifecycle1) | Unique service IDs, dependency DAG, deadline and preconditions | Explicit transition graph; readiness requires transitive dependencies; cascade degradation; rejection unchanged | Dependency and time admission; no implied hardware effect |
| [compatibility](../specifications/draft-stateful-profile.md#compatibility-draftoaifcompatibility1) | Contract ID, exact supported major/minor pairs, offered and required feature sets | Greatest exact common pair; mutually offered requirements; intersection of offers; refuse incompatible | Same labels alone do not prove semantic identity; no automatic conversion |
| [observation-envelope](../specifications/draft-observation-envelope-profile.md) | Typed dimensionless ppm; producer, stream, quantity, build, configuration, epoch, clock; time and uncertainty bounded to 2^53-1 | Lost clock implies unavailable; separate freshness and registered sequencing; retired epochs retained; rejected observations preserve state | observation identifier grammar and clock-quality projection; distinct uncertainty bound from observation/1; no automatic registry allocation |
| [governed-service](../specifications/draft-governed-service-profile.md) | Immutable configuration, service DAG, deadline and monotonic request/completion times | Lifecycle plus STARTING→STOPPED; explicit recovery; immutable event sequence; refusal preserves state | service-lifecycle semantics extended, not substituted; persistence and clock trust external |
| [negotiated-admission](../specifications/draft-negotiated-admission-profile.md) | Contract, exact revision, semantic digest, shared representation and features | Greatest numerical eligible revision; lexically first shared representation; local validator admission; reject mismatch | Registry/digest and observation-envelope validator; representation IDs distinct from semantic IDs |
| [envelope-json](../specifications/draft-envelope-json-profile.md) | Admitted envelope; ASCII JSON; nonnegative decimal integers; max 4096 bytes | Canonical byte equality on decoding; reject duplicate members and noncanonical or malformed input | observation-envelope/1; no general JSON canonicalization or authenticity claim |
| [resource-measurement](../specifications/draft-measurement-diagnostic-profiles.md#resource-measurement) | Explicit quantity-unit pairs; scope and origin; integer bounds to 2^53-1; ns intervals | Available value vs unavailable reason; exact counter delta only for equal context, nonoverlapping windows and nonregressing counter | No host-to-target inference; memory peak not a counter; reset/wrap requires new context |
| [diagnostic-correlation](../specifications/draft-measurement-diagnostic-profiles.md#diagnostic-correlation) | Allocated correlation group; unique producer IDs, quality, clock/epoch, timestamp and build/configuration digests | At most one metadata record per producer; malformed/unknown/duplicate refuses collection; sorted received/missing sets | COMPLETE is coverage, not validity or temporal alignment; no payload or actuation |

### Source identity index

| Specification path under specifications/ | Git blob |
| --- | --- |
| draft-observation-profile.md | f3d14fe587f3c8b533b67c2488244905c9e3632d |
| draft-numeric-profile.md | d6b082c24e57b3a3e2c5efd46ff38e2576ff2f13 |
| draft-binary32-profile.md | 856ffb787e3b96e0f9c1d718feaf70419dda0fb9 |
| draft-stateful-profile.md | ac8ac30e6b4f13361206a7d8f4bf3608a24b8715 |
| draft-observation-envelope-profile.md | 1c966ab29242e48e8d83265eb2deadb92ea566ce |
| draft-governed-service-profile.md | 4a13cb92bedfca697d47a7e8d37fddf858590986 |
| draft-negotiated-admission-profile.md | 5ddd98db4cafa14c94739b8beb1273afc8f6284b |
| draft-envelope-json-profile.md | 56700c4e2a320879b50c511eb990f0444058ca78 |
| draft-measurement-diagnostic-profiles.md | 31c43f17740bd1fe5c2b1bedcf580ba5083a9de5 |
| draft-semantic-profile.md (introductory, unregistered) | ea4e52801a40da02ccda00963ea508c0bb0a188a |

## Next semantic design increment — proposals only

Do not widen existing bounds or retrofit representations in place.
A future portable type vocabulary needs explicit per-profile selection:
boolean, bounded signed/unsigned integer, exact rational/fixed point,
finite floating-point value or explicit bit pattern, enum, identifier,
text/bytes, optional value, record, tagged union and bounded sequence/map.
Every selection needs a value domain, size/range, equality, invalid-value
policy, default/absence policy and representation capacity. A boolean must
not silently become an integer. A type's semantic range and its binding's
capacity are separate. No implicit default for missing required data.

For general physical quantities, review a dimension vector over seven
base dimensions (length, mass, time, electric current, thermodynamic
temperature, amount of substance, luminous intensity) plus quantity kind.
Dimension equality is necessary but not sufficient for convertibility
(e.g. absolute temperature versus temperature difference; energy versus
torque). Propose exact rational scales and offsets for eligible units,
mapping to a declared reference quantity by q_ref = a*q + b, a > 0.
A conversion from unit A to unit B is (a_A*q_A+b_A-b_B)/a_B.
Offsets apply only to compatible absolute quantities; differences have
zero offset. Never convert unavailable to zero. Reject mismatched kinds,
unknown units, invalid scales and unsupported domains. Round once at
the selected target boundary with its explicitly chosen policy and
check the target's representable interval. Logarithmic and context-
dependent conversions need separate reviewed semantics.

Floating-point work must distinguish value-level versus bit-preserving
contracts, finite/NaN/infinity treatment, signed-zero policy, rounding,
subnormal handling, overflow and host-mode independence. The existing
binary32 conversion profile does not select policies for other operations
or binary64. A general rule must not contradict its existing refusal
behavior. Structured types must specify absent vs explicit unavailable
vs present, tagged alternatives, ordering, duplicates, unknown fields,
extension semantics, nesting and collection bounds.

For errors, keep profile-defined outcomes and their effects. A possible
cross-profile classification separates malformed input, unsupported
meaning or revision, range overflow, invalid state, missing dependency,
expired deadline, and unavailable observation. Do not treat an admitted
unavailable observation as a refused input or replace distinct profile
errors with a single success/failure flag. A mapping must preserve
observable value, effect, refusal and context, or declare incompatibility.

## Proposed representation-independent review cases

These are new conceptual cases, not executable or passed tests.
Exact conversion cases use hypothetical future quantities, not current
OAIF interface extensions.

| Case | Expected semantic outcome |
| --- | --- |
| Q01: 1.5 m to cm (exact factors) | 150 cm, unchanged quantity kind |
| Q02: 0 °C absolute to K | 273.15 K, exact rational 5463/20 |
| Q03: 10 °C temperature difference to K difference | 10 K difference; no offset |
| Q04: absolute temperature to temperature difference | Refuse incompatible kind |
| Q05: energy to torque despite equal dimensions | Refuse without explicit reviewed semantic mapping |
| Q06: unavailable source with valid unit | Preserve unavailable; do not fabricate numeric value |
| Q07: conversion to bounded integer where exact result is outside target range after rounding | OVERFLOW, no result; preserve destination where required |
| Q08: integer 9007199254740993 offered to a binding incapable of exact representation | Refuse or use an explicitly negotiated lossless representation, never round silently |
| Q09: binary32 negative zero converted under existing profile | OK, integer 0 |
| Q10: unknown field in a closed record | Refuse; do not confuse with designated optional metadata |
| Q11: incompatible mandatory feature despite matching revision | Refuse admission |
| Q12: loss of clock usability followed by an otherwise valid reading | Preserve latched loss under existing clock-quality rules until authorized new anchor |
| Q13: reference conversion with zero or unknown scale | Refuse invalid conversion definition |

## Qualification sequence

1. Review the mapping table against actual validators, schemas, vector
   sections, generation inputs and caller paths at pinned revisions.
2. Agree portable type, quantity and outcome vocabulary and write
   separately identified, machine-readable review proposals. Do not
   silently alter the existing 13 contract revisions.
3. Add positive, negative, boundary and round-trip vectors with reviewed
   expected semantic results; test refusal and state preservation.
4. Execute the standalone registry-driven tests on an exact commit.
   Independently authored implementations must exercise semantic rather
   than merely byte equality where representations differ.
5. Review rights, independent conformance, compatibility and source
   census; keep unresolved material outside normative packages.

No admission, release, migration, independent approval or successful
execution is implied by this review. Existing ZARC contract authority,
consumer pins, published tags and historical evidence are unchanged.
