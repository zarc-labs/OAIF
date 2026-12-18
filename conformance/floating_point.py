# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Python implementation of the review-only floating-point semantic model.

Contract: ``oaif.floating-point-review/1`` as specified by
``specifications/draft-floating-point-model.md`` (OAIF-STD-009, DRAFT, review
only). This module is the second implementation the floating-point review
campaign needed: it is written from the specification clauses below rather
than transliterated from ``conformance/floating_point.mjs``, and it works in
exact rational arithmetic (``fractions.Fraction``) so no host rounding mode can
leak into a result.

Status honesty: both implementations were authored in the same remediation
campaign by the same agent, so Python/Node agreement is a cross-language
consistency check and NOT independent oracle verification. The oracle for every
vector is the committed expectation in
``test-vectors/floating-point-model-v2.json`` (which supersedes the frozen
``-v1`` file, retained unexecuted as history), which
``tests/test_floating_point_model.py`` asserts each implementation against.
No normative admission and no IEEE-754 conformance claim beyond what the
executed vectors prove; arithmetic operations, NaN payload policies and
cross-language qualification remain unspecified here.

Clause map (specification section -> implementation):

* "Numerical bit patterns"  -> ``_decode``/``inspect``: binary16/binary32/
  binary64 bit widths, hex-of-width/4 lowercase input, the six finite and
  non-finite classes, full NaN fraction field preserved in inspection only.
* "Finite conversion" rational input rules -> ``from_rational``: separate
  Boolean sign, canonical decimal strings capped at 400 characters, refusal of
  negative magnitudes, zero denominators, unreduced values, coercions and
  unknown formats.
* "The selected mode is exact (reject nonrepresentable), nearest-even,
  nearest-away, toward-zero, toward-positive or toward-negative" and
  "Rounding occurs once in the target lattice, including the subnormal range"
  -> ``_round_to_lattice`` performs one quantisation step.
* "a magnitude above the target's largest finite value returns OVERFLOW before
  rounding in every mode; no infinity or saturation is returned" ->
  ``_quantize`` compares the exact magnitude with ``_largest_finite`` first;
  this is a deliberate conservative review policy, not the IEEE 754 overflow
  rule (see the clause and its edition note in the specification).
* "NONFINITE refuses infinity and both NaN classes in numerical conversions" ->
  ``convert``/``to_integer`` return ``NONFINITE`` for any non-finite source.
* "Signed zero is preserved in format conversion and rational encoding; integer
  zero is unsigned in mathematical meaning" -> ``_quantize`` keeps the sign bit
  for a zero magnitude, ``to_integer`` returns the decimal string "0".
* "Underflow means an inexact result that is zero or subnormal after rounding
  (tininess after rounding). An exactly representable subnormal is not
  underflow" -> ``underflow = inexact and encoded_exponent_field == 0``.
* "Exact-mode inexactness refuses without a value" -> ``INEXACT`` with no
  value/bits.
* "Bounded integer conversion rounds once then checks caller-selected inclusive
  decimal min/max; no wrapping/clamping" -> ``to_integer``.
* "The evaluator is stateless and has no destination side effects" -> pure
  functions over the validated model table.
"""
from fractions import Fraction
import json
from math import gcd
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_FORMAT = "oaif.floating-point-review/1"
VECTOR_FORMAT = "oaif.floating-point-vectors/1"
# The executed vector revision, and the frozen -v1 revision retained as
# unexecuted history. The -v1 file stays byte-identical at the blob pinned by
# governance/2026-12-16-exact-main-review-register.json; publishing the additive
# -v2 revision and moving the selection here is what keeps that pin true while
# still allowing new cases to be executed. tests/test_numeric_vector_revision_freeze.py
# checks the -v1 bytes, this selector, and the same literal in
# conformance/check-floating-point.mjs and tests/test_floating_point_model.py.
CURRENT_VECTOR_FILE = "test-vectors/floating-point-model-v2.json"
HISTORICAL_VECTOR_FILE = "test-vectors/draft-floating-point-model-v1.json"
# The one format table the clause "The machine-readable model specifies
# binary16 (5 exponent, 10 fraction, bias 15), binary32 (8, 23, 127) and
# binary64 (11, 52, 1023)" admits, in the order the model file lists them.
FORMATS = (
    {"id": "binary16", "exponent_bits": 5, "fraction_bits": 10, "bias": 15},
    {"id": "binary32", "exponent_bits": 8, "fraction_bits": 23, "bias": 127},
    {"id": "binary64", "exponent_bits": 11, "fraction_bits": 52, "bias": 1023},
)
# Ordered exactly as the clause enumerates them; "exact" means refuse when the
# value is not representable, and the directed modes follow the sign semantics
# described in _round_to_lattice.
ROUNDING_MODES = ("exact", "nearest-even", "nearest-away", "toward-zero",
                  "toward-positive", "toward-negative")
MODEL_KEYS = ("format", "status", "normative_admission", "formats",
              "rounding_modes")
MAX_DECIMAL_CHARS = 400
_UNSIGNED_DECIMAL = re.compile(r"\A(?:0|[1-9][0-9]*)\Z")
_SIGNED_DECIMAL = re.compile(r"\A(?:0|-?[1-9][0-9]*)\Z")


def _invalid():
    """Refusal shape: no value and no bits, per "Refused conversions have no
    value or bits"."""
    return {"status": "INVALID"}


def _is_plain_object(value):
    return isinstance(value, dict)


def _canonical_decimal(text, signed=False):
    """Canonical decimal string rule: at most 400 characters, no whitespace,
    no leading zeros, and a sign only where the clause allows one."""
    if not isinstance(text, str) or len(text) > MAX_DECIMAL_CHARS:
        return False
    if any(character.isspace() for character in text):
        return False
    pattern = _SIGNED_DECIMAL if signed else _UNSIGNED_DECIMAL
    return pattern.match(text) is not None


def _floor_log2(value):
    """Largest e with 2**e <= value, for an exact positive Fraction."""
    estimate = value.numerator.bit_length() - value.denominator.bit_length()
    while value < Fraction(2) ** estimate:
        estimate -= 1
    while value >= Fraction(2) ** (estimate + 1):
        estimate += 1
    return estimate


class FloatingPoint:
    """A stateless evaluator bound to one validated review model table."""

    def __init__(self, model):
        table = self._validate(model)
        self._formats = {spec["id"]: spec for spec in table}

    @staticmethod
    def _validate(model):
        """Refuse a model that is not the review contract, per the clause that
        names the three formats and the six modes; unknown or mutated tables
        are a fixture defect rather than a conversion input."""
        if not _is_plain_object(model):
            raise TypeError("floating-point review model must be an object")
        if set(model) != set(MODEL_KEYS):
            raise TypeError("floating-point review model keys are not exact")
        if model["format"] != MODEL_FORMAT:
            raise TypeError("unknown floating-point review model contract")
        if model["status"] != "REVIEW_ONLY":
            raise TypeError("floating-point review model must be REVIEW_ONLY")
        # "Status: REVIEW ONLY ... not a claim of full IEEE 754 conformance":
        # a model asserting admission is not this review model.
        if model["normative_admission"] is not False:
            raise TypeError("review model may not claim normative admission")
        formats = model["formats"]
        if not isinstance(formats, list) or len(formats) != len(FORMATS):
            raise TypeError("review model must declare exactly three formats")
        for index, expected in enumerate(FORMATS):
            declared = formats[index]
            if not _is_plain_object(declared) or set(declared) != set(expected):
                raise TypeError("review model format keys are not exact")
            for key, value in expected.items():
                # Exact type and value: a boolean standing for 1/0, or a drifted
                # bias, is a different model rather than a variant of this one.
                if type(declared[key]) is not type(value) or declared[key] != value:
                    raise TypeError("review model format parameter drift")
        modes = model["rounding_modes"]
        if (not isinstance(modes, list) or len(modes) != len(ROUNDING_MODES)
                or any(not isinstance(mode, str) for mode in modes)
                or list(modes) != list(ROUNDING_MODES)):
            raise TypeError("review model rounding modes are not exact")
        return FORMATS

    # ---- bit decoding -----------------------------------------------------

    def _decode(self, format_id, bits):
        """Return the class and exact magnitude of a numerical bit pattern.

        The clause makes the input "numerical bits, not memory bytes", accepted
        as "exactly 4, 8 or 16 lowercase hex characters respectively".
        """
        spec = self._formats.get(format_id)
        if spec is None or not isinstance(bits, str):
            return None
        width = 1 + spec["exponent_bits"] + spec["fraction_bits"]
        if len(bits) != width // 4 or bits != bits.lower():
            return None
        if any(character not in "0123456789abcdef" for character in bits):
            return None
        raw = int(bits, 16)
        negative = bool(raw >> (width - 1))
        fraction_mask = (1 << spec["fraction_bits"]) - 1
        field = (raw >> spec["fraction_bits"]) & ((1 << spec["exponent_bits"]) - 1)
        fraction = raw & fraction_mask
        top = (1 << spec["exponent_bits"]) - 1
        if field == top:
            if fraction == 0:
                return {"negative": negative, "kind": "infinity", "magnitude": None}
            quieting = 1 << (spec["fraction_bits"] - 1)
            return {"negative": negative,
                    "kind": "quiet-nan" if fraction & quieting else "signaling-nan",
                    "magnitude": None, "fraction": fraction}
        if field == 0:
            if fraction == 0:
                return {"negative": negative, "kind": "zero", "magnitude": Fraction(0)}
            # "subnormal magnitude is F * 2^(1-bias-p)"
            magnitude = Fraction(fraction) * Fraction(2) ** (1 - spec["bias"] - spec["fraction_bits"])
            return {"negative": negative, "kind": "subnormal", "magnitude": magnitude}
        # "Normal magnitude is (2^p + F) * 2^(E-bias-p)"
        significand = (1 << spec["fraction_bits"]) + fraction
        magnitude = Fraction(significand) * Fraction(2) ** (
            field - spec["bias"] - spec["fraction_bits"])
        return {"negative": negative, "kind": "normal", "magnitude": magnitude}

    # ---- rounding in the target lattice ----------------------------------

    @staticmethod
    def _round_to_lattice(scaled, negative, mode):
        """Round the exact positive Fraction ``scaled`` to an integer lattice
        index once, honouring the sign for the two directed modes.

        Returns (index, inexact) or None when the mode is ``exact`` and the
        value is not representable, which the clause turns into a refusal
        without a value.
        """
        index = scaled.numerator // scaled.denominator
        remainder = scaled - index
        if remainder == 0:
            return index, False
        if mode == "exact":
            return None
        twice = 2 * remainder
        if mode == "toward-zero":
            up = False
        elif mode == "toward-positive":
            up = not negative
        elif mode == "toward-negative":
            up = bool(negative)
        elif mode == "nearest-away":
            # Deliberate deviation from the IEEE 754 default: this review model
            # exposes ties-away as its own mode, and nearest-even (below) stays
            # the mode the host comparison uses.
            up = twice >= 1
        elif mode == "nearest-even":
            up = twice > 1 or (twice == 1 and index % 2 == 1)
        else:
            return None
        return index + (1 if up else 0), True

    @staticmethod
    def _largest_finite(spec):
        """(2 - 2^-p) * 2^emax as an exact rational, with emax = bias."""
        hidden = 1 << spec["fraction_bits"]
        shift = spec["bias"] - spec["fraction_bits"]
        value = Fraction(2 * hidden - 1) * Fraction(2) ** shift
        return value

    def _quantize(self, spec, negative, magnitude, mode):
        """Encode an exact non-negative magnitude into one format, or refuse."""
        if magnitude < 0:
            return _invalid()
        if magnitude == 0:
            # "Signed zero is preserved in format conversion and rational
            # encoding": the encoding of a zero magnitude is the sign bit alone.
            bits = self._encode(spec, negative, 0, 0)
            return {"status": "OK", "bits": bits, "inexact": False,
                    "underflow": False}
        if magnitude > self._largest_finite(spec):
            # OVERFLOW before rounding, in every mode; no infinity, no clamp.
            return {"status": "OVERFLOW"}
        fraction_bits = spec["fraction_bits"]
        hidden = 1 << fraction_bits
        emin = 1 - spec["bias"]
        unbiased = _floor_log2(magnitude)
        normal = unbiased >= emin
        exponent = unbiased if normal else emin
        scaled = magnitude * Fraction(2) ** (fraction_bits - exponent)
        rounded = self._round_to_lattice(scaled, negative, mode)
        if rounded is None:
            return {"status": "INEXACT"}
        index, inexact = rounded
        if not normal and index >= hidden:
            # The rounded subnormal reached the hidden-bit boundary, so the
            # result is the minimum normal value: encoded field 1, fraction 0.
            return {"status": "OK", "bits": self._encode(spec, negative, 1, 0),
                    "inexact": inexact, "underflow": False}
        if normal and index == 2 * hidden:
            index = hidden
            exponent += 1
            if exponent > spec["bias"]:
                return {"status": "OVERFLOW"}
        if normal:
            field = exponent + spec["bias"]
            fraction = index - hidden
        else:
            field = 0
            fraction = index
        return {"status": "OK", "bits": self._encode(spec, negative, field, fraction),
                "inexact": inexact,
                # Tininess after rounding: an inexact result whose encoded
                # exponent field is zero. An exact subnormal is NOT underflow.
                "underflow": bool(inexact and field == 0)}

    @staticmethod
    def _encode(spec, negative, field, fraction):
        width = 1 + spec["exponent_bits"] + spec["fraction_bits"]
        raw = (negative << (width - 1)) | (field << spec["fraction_bits"]) | fraction
        return format(raw, "0{}x".format(width // 4))

    # ---- the four operations ---------------------------------------------

    def inspect(self, format_id, bits):
        """Classify a bit pattern; "Inspection is not conversion"."""
        decoded = self._decode(format_id, bits)
        if decoded is None:
            return _invalid()
        result = {"status": "OK", "kind": decoded["kind"],
                  "negative": decoded["negative"]}
        if decoded["kind"] == "infinity":
            return result
        if decoded["kind"] in ("quiet-nan", "signaling-nan"):
            # Inspection preserves the full fraction field; the model does NOT
            # specify payload propagation, see "Finite conversion".
            result["fraction"] = str(decoded["fraction"])
            return result
        result["numerator"] = str(decoded["magnitude"].numerator)
        result["denominator"] = str(decoded["magnitude"].denominator)
        return result

    def from_rational(self, format_id, value, mode):
        """Encode an exact reduced rational, refusing anything unreduced."""
        spec = self._formats.get(format_id)
        if (spec is None or mode not in ROUNDING_MODES
                or not _is_plain_object(value)
                or set(value) != {"negative", "numerator", "denominator"}
                or not isinstance(value["negative"], bool)
                or not _canonical_decimal(value["numerator"])
                or not _canonical_decimal(value["denominator"])):
            return _invalid()
        numerator = int(value["numerator"])
        denominator = int(value["denominator"])
        if denominator == 0:
            return _invalid()
        # "unreduced values ... refuse": the caller must supply the canonical
        # reduced form, so a common factor between the two decimal strings is a
        # refusal, not something to silently normalise. gcd(0, d) == d, so a
        # zero magnitude is only canonical as 0/1.
        if gcd(numerator, denominator) != 1:
            return _invalid()
        return self._quantize(spec, value["negative"],
                              Fraction(numerator, denominator), mode)

    def convert(self, source, bits, target, mode):
        """Reformat a finite value; non-finite sources are refused."""
        spec = self._formats.get(target)
        decoded = self._decode(source, bits)
        if decoded is None or spec is None or mode not in ROUNDING_MODES:
            return _invalid()
        if decoded["magnitude"] is None:
            # "NONFINITE refuses infinity and both NaN classes in numerical
            # conversions: NaN propagation, payload conversion and infinity
            # arithmetic are not specified."
            return {"status": "NONFINITE"}
        return self._quantize(spec, decoded["negative"], decoded["magnitude"], mode)

    def to_integer(self, format_id, bits, output):
        """Round once, then test the caller-selected inclusive decimal bounds."""
        decoded = self._decode(format_id, bits)
        if (decoded is None or not _is_plain_object(output)
                or set(output) != {"min", "max", "rounding"}
                or not _canonical_decimal(output["min"], signed=True)
                or not _canonical_decimal(output["max"], signed=True)
                or output["rounding"] not in ROUNDING_MODES):
            return _invalid()
        low = int(output["min"])
        high = int(output["max"])
        if low > high:
            return _invalid()
        if decoded["magnitude"] is None:
            return {"status": "NONFINITE"}
        magnitude = decoded["magnitude"]
        if magnitude.denominator == 1:
            index, inexact = magnitude.numerator, False
        else:
            rounded = self._round_to_lattice(magnitude, decoded["negative"],
                                             output["rounding"])
            if rounded is None:
                return {"status": "INEXACT"}
            index, inexact = rounded
        value = -index if decoded["negative"] else index
        if value < low or value > high:
            # No wrapping and no clamping in this profile.
            return {"status": "OVERFLOW"}
        # "integer zero is unsigned in mathematical meaning"
        return {"status": "OK", "value": str(value), "inexact": inexact}


def make_floating_point(model):
    """Factory mirroring the Node entry point so both take the same model file."""
    return FloatingPoint(model)


def load_model(path=None):
    return json.loads((path or (ROOT / "idl" / "draft-floating-point-model-v1.json"))
                      .read_text(encoding="utf-8"))


def load_vectors(path=None):
    return json.loads((path or (ROOT / CURRENT_VECTOR_FILE))
                      .read_text(encoding="utf-8"))


def run(vectors=None):
    """Evaluate the committed vectors and report every disagreement.

    Returns a report dict; exit status 0 only when the Python implementation
    reproduces every committed expectation.
    """
    document = vectors or load_vectors()
    engine = make_floating_point(load_model())
    operations = {"inspect": engine.inspect, "fromRational": engine.from_rational,
                  "convert": engine.convert, "toInteger": engine.to_integer}
    mismatches = []
    for vector in document["vectors"]:
        actual = operations[vector["operation"]](*vector["args"])
        if json.dumps(actual) != json.dumps(vector["expected"]):
            mismatches.append({"id": vector["id"], "expected": vector["expected"],
                               "actual": actual})
    return {"executed": len(document["vectors"]), "mismatches": mismatches}


def main(argv):
    # Bare LF output on every platform, matching the other evaluators.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(newline="")
    report = run()
    print(json.dumps(report, indent=2))
    return 1 if report["mismatches"] else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
