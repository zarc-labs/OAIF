import json
from pathlib import Path
import unittest
from conformance.envelope import admit, map_projection, freshness, register, consume, replace_epoch

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "test-vectors/draft-observation-envelope-v1.json").read_text())


class EnvelopeTests(unittest.TestCase):
    def test_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C015, OAIF-REQ-C016 (see conformance/verification_disposition.py).
        for v in FIXTURE["vectors"]:
            with self.subTest(case=v["id"]):
                self.assertEqual(admit(v["record"]), v["expected"])
        for v in FIXTURE["projections"]:
            self.assertEqual(map_projection(v["input"]), v["expected"])

    def test_freshness(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C014, OAIF-REQ-C083 (see conformance/verification_disposition.py).
        r = FIXTURE["vectors"][0]["record"]
        self.assertEqual(freshness(r, "clock.a", "epoch.a", 110, 10), "OK")
        self.assertEqual(freshness(r, "clock.a", "epoch.a", 111, 10), "STALE")
        self.assertEqual(freshness(r, "clock.a", "epoch.a", 99, 10), "FUTURE")
        self.assertEqual(freshness(r, "clock.b", "epoch.a", 110, 10), "INCOMPATIBLE")

    def test_streams_and_epoch(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C017, OAIF-REQ-C018 (see conformance/verification_disposition.py).
        r = FIXTURE["vectors"][0]["record"]
        registry, result = register({}, r)
        self.assertEqual(result, "OK")
        registry, result = consume(registry, r)
        self.assertEqual(result, "OK")
        self.assertEqual(consume(registry, r), (registry, "OUT_OF_ORDER"))
        other = dict(r, stream="stream.b")
        registry, result = register(registry, other)
        self.assertEqual(result, "OK")
        registry, result = consume(registry, other)
        self.assertEqual(result, "OK")
        lost = dict(FIXTURE["vectors"][-1]["record"], sequence=2)
        registry, result = consume(registry, lost)
        self.assertEqual(result, "OK")
        regression = dict(r, sequence=3, clock=dict(r["clock"], timestamp_ms=99))
        self.assertEqual(consume(registry, regression), (registry, "OUT_OF_ORDER"))
        next_epoch = dict(r, epoch="epoch.b", sequence=0)
        self.assertEqual(consume(registry, next_epoch), (registry, "INCOMPATIBLE"))
        registry, result = replace_epoch(registry, next_epoch)
        self.assertEqual(result, "OK")
        self.assertEqual(replace_epoch(registry, r), (registry, "REFUSED"))
        self.assertEqual(consume(registry, next_epoch)[1], "OK")
