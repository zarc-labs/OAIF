"""Non-normative source-dialect reference fixture for regression tests.

All interactions operate on caller-supplied synthetic data. No network,
hardware, deployment, automotive control, or external service is involved.
"""
from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path
from typing import Any

from oaif.contract import MAX_TOKEN, InvalidContract, load, validate
from oaif.value import validate_value

HERE = Path(__file__).resolve().parent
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


class StudyService:
    """Typed reference provider for the independently declared study contract."""

    def __init__(self) -> None:
        self.contract = load(HERE.parent.parent / "study" / "contract.json")
        validate(self.contract)

    def check(self, typ: str, data: Any, error: str = "invalid_input") -> None:
        try:
            validate_value(self.contract, {
                "format": "oaif.value/3.0.0", "type": typ, "value": data,
            })
        except (InvalidContract, ValueError, TypeError) as exc:
            raise StudyError(error) from exc

    def invoke(self, operation: str, request: Any) -> Any:
        spec = self.contract["members"].get(operation)
        if spec is None or spec["kind"] != "operation":
            raise StudyError("unknown_case")
        self.check(spec["input"], request)
        handlers = {
            "convert": self._convert,
            "summarize": self._summarize,
            "compare": self._compare,
            "coverage": self._coverage,
        }
        try:
            data = handlers[operation](request)
            self.check(spec["output"], data, "out_of_range")
            return data
        except StudyError as exc:
            self.check(spec["errors"]["study_error"], exc.code)
            raise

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


class BatchStudy:
    """Caller-driven local action, with no background task or physical authority.

    Each step processes one validated case and returns typed progress.
    Cancellation is synchronous between steps and is not an undo operation.
    Partial results are not exposed as a successful terminal result.
    """

    def __init__(self, service: StudyService) -> None:
        self.service = service
        self.state = "idle"
        self._cases: list[dict] = []
        self._results: list[dict] = []
        self.error: str | None = None

    def start(self, cases: Any) -> dict:
        if self.state != "idle":
            raise StudyError("invalid_state")
        self.service.check("Cases", cases)
        if not cases:
            raise StudyError("empty_samples")
        unique_labels([c["label"] for c in cases])
        # Copy only typed plain data; a caller mutating the original cannot alter a study.
        self._cases = json.loads(json.dumps(cases, ensure_ascii=False))
        self.state = "running"
        return self.progress()

    def progress(self) -> dict:
        data = {"completed": str(len(self._results)), "total": str(len(self._cases))}
        self.service.check("Progress", data)
        return data

    def step(self) -> dict:
        if self.state != "running":
            raise StudyError("invalid_state")
        case = self._cases[len(self._results)]
        try:
            summary = self.service.invoke("summarize", case["data"])
            self._results.append({"label": case["label"], "summary": summary})
            if len(self._results) == len(self._cases):
                self.service.check("Results", self._results, "out_of_range")
                self.state = "succeeded"
        except StudyError as exc:
            self.state = "failed"
            self.error = exc.code
            raise
        return self.progress()

    def cancel(self) -> None:
        if self.state != "running":
            raise StudyError("invalid_state")
        self.state = "cancelled"

    def result(self) -> list[dict]:
        if self.state != "succeeded":
            raise StudyError("invalid_state")
        self.service.check("Results", self._results)
        return json.loads(json.dumps(self._results, ensure_ascii=False))

    def reset(self) -> None:
        if self.state not in ("succeeded", "cancelled", "failed"):
            raise StudyError("invalid_state")
        self.state, self._cases, self._results, self.error = "idle", [], [], None
