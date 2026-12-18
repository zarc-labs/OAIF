import json
from pathlib import Path
import unittest
from conformance.measurement import admit_measurement, counter_delta, correlate

ROOT = Path(__file__).resolve().parents[1]


def fixture(name):
    return json.loads((ROOT / "test-vectors" / name).read_text())


class MeasurementDiagnosticTests(unittest.TestCase):
    def test_measurement(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C044, OAIF-REQ-C074 (see conformance/verification_disposition.py).
        f = fixture("draft-resource-measurement-v1.json")
        for v in f["vectors"]:
            self.assertEqual(admit_measurement(v["record"]),v["expected"],v["id"])
        for v in f["delta"]:
            self.assertEqual(list(counter_delta(v["before"],v["after"])),v["expected"],v["id"])

    def test_diagnostics(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C038 (see conformance/verification_disposition.py).
        for v in fixture("draft-diagnostic-correlation-v1.json")["vectors"]:
            self.assertEqual(list(correlate(v["allocation"],v["records"])),v["expected"],v["id"])
