# Time domains and engineering timing budgets

Normative contract module.

This module defines exact numerical timing declarations for virtual and physical engineering descriptions. A declaration does not implement a clock, calibrate a device, guarantee deadline behavior or qualify a system. Clock identities are local to the same admitted document. No implicit cross-domain or civil-time conversion is admitted; an explicit directed correspondence may be declared.

## Declaration admission

Apply timing.schema.json under JSON Schema 2020-12 prior to the semantic pass.

| Rule | Requirement | Refusal |
|---|---|---|
| TM-R01 | IDs are unique in each of the clocks, observations and budgets tables; stage IDs are unique within each budget. Every observation and budget references a declared clock. | TIME_DUPLICATE, TIME_CLOCK |
| TM-R02 | Observation tick counts are exact signed 64-bit decimal strings. Every other numerical string in a timing document is an unsigned 64-bit integer except where TM-R03 declares a positive rational nanoseconds per tick or TM-R07 declares a signed numerator; those statements govern over this one. Tick numerator and denominator are positive and in lowest terms; deadline and freshness are positive. | TIME_BOUND, TIME_RATIONAL |
| TM-R03 | A clock has a local identity, declared kind, epoch label and positive rational nanoseconds per tick. Epoch is a descriptive identity, not a calendar conversion. Equal epoch labels do not establish clock equivalence. | TIME_RATIONAL, TIME_BOUND |
| TM-R04 | Each budget's exact stage-duration sum plus uncertainty must not exceed its deadline (equality admits). Use arbitrary precision arithmetic for derived sums, without wraparound or saturation. | TIME_DEADLINE |

## Value interpretation

| Rule | Requirement | Refusal |
|---|---|---|
| TM-R05 | Time from epoch is ticks × tickNs. Elapsed time is (toTicks − fromTicks) × tickNs, on the very same declared clock within the document. Negative elapsed values are allowed for general subtraction. Return a reduced rational number of nanoseconds; derived values may exceed the source integer domain. | TIME_CROSS_CLOCK, TIME_CLOCK |
| TM-R06 | Freshness requires both observations and the budget use the same clock, nonnegative elapsed time, and elapsed + both observations' uncertainty no greater than the chosen freshness limit. Equality admits. Budget uncertainty applies only to the stage deadline, not again to observation uncertainty. | TIME_CROSS_CLOCK, TIME_NEGATIVE_AGE, TIME_STALE, TIME_CLOCK |

No implicit conversion between distinct clocks, epochs, civil time scales or devices follows from these records. The following explicit correspondence defines a bounded mathematical relationship, not physical synchronization evidence.

## Portable cases
timing.cases.json applies operations to fresh timing.example.json. Use JSON Pointer syntax, including optional member addition and "-" array append. SCHEMA indicates structural refusal; TIME_* semantic refusal; ADMIT means both passes. timing.values.json uses the admitted example as its source; elapsed and time-from-epoch cases produce exact reduced rational results. A freshness case may override the budget freshness limit for that trial only; the override must be a positive admitted unsigned 64-bit decimal string. The multiplication and subtraction signs written in the value-interpretation rules are typographic; they denote the ordinary `*` and `-` operations and are not JSON tokens. No external timing measurement, physical calibration or implementation qualification is claimed.

## Explicit directed clock correspondence

| Rule | Requirement | Refusal |
|---|---|---|
| TM-R07 | Correspondence IDs are unique. Source and target clocks both resolve and are distinct. Rate is a strictly positive reduced rational with unsigned 64-bit components. Offset is a reduced rational with a signed 64-bit numerator and positive unsigned 64-bit denominator. The inclusive source-tick interval bounds are signed 64-bit with minimum not exceeding maximum; uncertainty is unsigned 64-bit target nanoseconds. | TIME_DUPLICATE, TIME_CLOCK, TIME_CORRESPONDENCE, TIME_BOUND, TIME_RATIONAL, TIME_INTERVAL |
| TM-R08 | Select one correspondence explicitly by its ID; an observation must use its source clock and nominal ticks must lie within the inclusive interval. Let S = observation ticks × source tickNs. Target ticks = (S × rate + offsetNs) / target tickNs. Target uncertainty = source observation uncertaintyNs × rate + correspondence uncertaintyNs. Return reduced rational targetTicks and uncertaintyNs; do not round or saturate. | TIME_CORRESPONDENCE, TIME_CLOCK, TIME_CROSS_CLOCK, TIME_INTERVAL |

A correspondence does not imply a reverse mapping, a transitive mapping, an epoch calibration or a civil-time transformation. Different correspondences may coexist with different validity intervals; consumers shall not select one implicitly. The source interval applies to nominal ticks, not the uncertainty envelope. The synthetic vectors exercise the declared mathematics only. Local elapsed and freshness rules continue to require one clock.
