"""Synthetic offline arithmetic fixture shared by both declaration dialects.

Pure arithmetic only; callers validate requests and results against their contract.
"""
from __future__ import annotations

from fractions import Fraction

# The study contract uses exact rational strings of at most 80 characters.
MAX_TOKEN = 80
LIMIT = 10**12
# Values expressed in a common base unit of each dimension.
UNITS = {
    "mm": ("length", Fraction(1, 1000), Fraction(0)),
    "m": ("length", Fraction(1), Fraction(0)),
    "km": ("length", Fraction(1000), Fraction(0)),
    "g": ("mass", Fraction(1, 1000), Fraction(0)),
    "kg": ("mass", Fraction(1), Fraction(0)),
    "Wh": ("energy", Fraction(1), Fraction(0)),
    "kWh": ("energy", Fraction(1000), Fraction(0)),
    "Cel": ("temperature", Fraction(1), Fraction(27315, 100)),
    "K": ("temperature", Fraction(1), Fraction(0)),
    "one": ("dimensionless", Fraction(1), Fraction(0)),
}


class StudyError(ValueError):
    """Stable domain error category declared by the native contract."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def exact(value: Fraction) -> str:
    if abs(value) > LIMIT or max(value.numerator.bit_length(), value.denominator.bit_length()) > MAX_TOKEN * 4:
        raise StudyError("out_of_range")
    result = str(value)
    if len(result) > MAX_TOKEN:
        raise StudyError("out_of_range")
    return result


def unique_labels(labels: list[str]) -> set[str]:
    if any(not label or label.strip() != label for label in labels):
        raise StudyError("invalid_input")
    result = set(labels)
    if len(result) != len(labels):
        raise StudyError("duplicate_label")
    return result


class StudyMath:
    """Reference operations for validated synthetic study data only."""
    @staticmethod
    def _convert(req: dict) -> dict:
        dim, scale, offset = UNITS[req["source_unit"]]
        other_dim, other_scale, other_offset = UNITS[req["target_unit"]]
        if dim != other_dim:
            raise StudyError("incompatible_unit")
        base = Fraction(req["value"]) * scale + offset
        return {"value": exact((base - other_offset) / other_scale), "unit": req["target_unit"]}

    @staticmethod
    def _summarize(req: dict) -> dict:
        values = [Fraction(x) for x in req["samples"]]
        if not values:
            raise StudyError("empty_samples")
        return {
            "count": str(len(values)), "minimum": exact(min(values)),
            "maximum": exact(max(values)),
            "mean": exact(sum(values, Fraction(0)) / len(values)),
            "unit": req["unit"],
        }

    @staticmethod
    def _compare(req: dict) -> dict:
        return {"difference": exact(Fraction(req["candidate"]) - Fraction(req["baseline"])),
                "unit": req["unit"]}

    @staticmethod
    def _coverage(req: dict) -> dict:
        planned = unique_labels(req["planned"])
        observed = unique_labels(req["observed"])
        if not planned:
            raise StudyError("empty_samples")
        if not observed <= planned:
            raise StudyError("unknown_case")
        return {"planned_count": str(len(planned)), "observed_count": str(len(observed)),
                "fraction": exact(Fraction(len(observed), len(planned))),
                "missing": sorted(planned - observed)}

