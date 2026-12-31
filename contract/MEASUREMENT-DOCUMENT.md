# Physical measurement document

This contract specifies scalar physical observations, including estimated and unavailable values. It is not a measurement device, coordinate transformation, statistical model, or physical validation standard.

## Admission

Apply ENCODING.md, measurement-document.schema.json, SEMANTICS.md and TIMING.md before applying these rules.

| Rule | Normative requirement | Refusal |
|---|---|---|
| MD-R01 | Measurement identifiers shall be unique within the document. Quantity, unit and observation resolve in the embedded semantic library and timing domain respectively. The unit dimension shall equal the quantity dimension. A frame shall resolve if specified; null explicitly declares that no frame is identified. | MEAS_DUPLICATE, MEAS_QUANTITY, MEAS_UNIT, MEAS_DIMENSION, MEAS_OBSERVATION, MEAS_FRAME |
| MD-R02 | The unit designated canonical by a used quantity shall have scale 1 and offset 0. This intentionally strengthens SL-R04 for the physical-measurements profile: the reported canonical value and uncertainty must be expressed directly in that unit, without a second affine conversion. For a present observation, canonicalValue = value × scale + offset and canonicalUncertainty = absoluteUncertainty × scale, using exact rational arithmetic. Uncertainty is a nonnegative absolute bound, not a confidence interval or standard deviation. An affine offset is never applied to an uncertainty. | MEAS_CANONICAL_UNIT, MEAS_CANONICAL_VALUE, MEAS_CANONICAL_UNCERTAINTY |
| MD-R03 | All value and canonical value numerators fit signed 64-bit, all uncertainty numerators fit unsigned 64-bit, and all denominators fit positive unsigned 64-bit. Every rational is reduced; zero is 0/1. Intermediate arithmetic shall not silently wrap, saturate or round. | MEAS_BOUND, MEAS_RATIONAL |
| MD-R04 | Measured and estimated observations shall carry the value and uncertainty, their canonical equivalents and a source description. All observations shall identify a source. Unavailable observations shall carry a reason and shall not carry a numeric value or uncertainty. Unavailable is distinct from numeric zero. A referenced time observation describes its own clock and timing uncertainty, not the physical uncertainty. | SCHEMA |

## Scope and portable cases

The equivalent canonical values preserve the identified quantity, not merely a dimension vector. Consumers shall not infer a frame transformation, calibration, physical validity, or independent approval from the source description. In particular, measured and estimated denote the producer's declared status, not verification of the observation. The example deliberately contains fictional observations only.

measurement-document.cases.json applies each mutation to a fresh copy of the example according to the corpus conventions in SEMANTICS.md.
