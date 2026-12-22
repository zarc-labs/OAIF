"""4.0 reference provider for the explicitly declared pure study operations."""
import sys
from pathlib import Path
from model import Contract, read_json, ModelError

HERE = Path(__file__).resolve().parent

class Provider:
    def __init__(self, oaif_root=None):
        # The independent 4.0 grammar is used for the public inputs and outputs.
        # Reuse the already-tested arithmetic provider, not its 3.0 declaration.
        sys.path.insert(0, str(HERE.parent / "study"))
        sys.path.insert(0, str(oaif_root or HERE.parent.parent))
        from engine import StudyService, StudyError
        self._service = StudyService()
        self._error = StudyError
        self.contract = Contract(read_json(HERE / "study-contract.json"))

    def invoke(self, name, request):
        self.contract.calculation_request(name, request)
        try:
            result = self._service.invoke(name, request)
        except self._error as exc:
            self.contract.value("StudyError", exc.code)
            raise ModelError(exc.code) from exc
        return self.contract.calculation_result(name, result)
