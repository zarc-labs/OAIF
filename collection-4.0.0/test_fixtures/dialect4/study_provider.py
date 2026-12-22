"""Non-normative reference provider fixture for independent 4.0 study operations."""
import sys
from pathlib import Path
from model import Contract, read_json, ModelError

HERE = Path(__file__).resolve().parent
COLLECTION = HERE.parent.parent
sys.path.insert(0, str(HERE.parent))
from study_math import StudyMath, StudyError


class Provider(StudyMath):
    def __init__(self):
        self.contract = Contract(read_json(COLLECTION / "dialect4" / "study-contract.json"))

    def invoke(self, name, request):
        self.contract.calculation_request(name, request)
        handlers = {"convert": self._convert, "summarize": self._summarize,
                    "compare": self._compare, "coverage": self._coverage}
        try:
            result = handlers[name](request)
            try:
                return self.contract.calculation_result(name, result)
            except ModelError as exc:
                raise StudyError("out_of_range") from exc
        except StudyError as exc:
            self.contract.value("StudyError", exc.code)
            raise ModelError(exc.code) from exc
