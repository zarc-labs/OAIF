"""Exercise existing envelope operations at exact continuity boundaries."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from conformance.envelope import MAX, consume, register, replace_epoch

ROOT = Path(__file__).resolve().parents[1]
BASE = json.loads((ROOT / "test-vectors/draft-observation-envelope-v1.json").read_text())["vectors"][0]["record"]


class SequenceContinuityReviewTests(unittest.TestCase):
    def assert_refused(self, operation, registry, record, status):
        before = deepcopy(registry)
        original = deepcopy(record)
        after, result = operation(registry, record)
        self.assertEqual(result, status)
        self.assertIs(after, registry)
        self.assertEqual(registry, before)
        self.assertEqual(record, original)

    def test_exhaustion_and_epoch_replacement(self):
        record = dict(BASE, sequence=MAX)
        registry, status = register({}, record)
        self.assertEqual(status, "OK")
        registry, status = consume(registry, record)
        self.assertEqual(status, "OK")
        self.assert_refused(consume, registry, dict(record, sequence=0), "OUT_OF_ORDER")
        self.assert_refused(consume, registry, dict(record, sequence=MAX+1), "INVALID")
        self.assert_refused(replace_epoch, registry, record, "REFUSED")
        next_record = dict(record, epoch="epoch.next", sequence=0)
        self.assert_refused(consume, registry, next_record, "INCOMPATIBLE")
        registry, status = replace_epoch(registry, next_record)
        self.assertEqual(status, "OK")
        self.assert_refused(replace_epoch, registry, record, "REFUSED")
        self.assertEqual(consume(registry, next_record)[1], "OK")

    def test_missing_context_after_restart(self):
        # A fresh process model has no continuity evidence. Receiving a record
        # cannot implicitly establish or restore a stream.
        record = dict(BASE, sequence=0)
        self.assert_refused(consume, {}, record, "INCOMPATIBLE")
        self.assert_refused(replace_epoch, {}, record, "REFUSED")
        # Explicit registration creates a new in-memory context, not proof
        # that a previously retired epoch remains retired across restarts.

    def test_refusal_preserves_context(self):
        record = dict(BASE, sequence=10)
        registry, status = register({}, record)
        self.assertEqual(status, "OK")
        registry, status = consume(registry, record)
        self.assertEqual(status, "OK")
        self.assert_refused(consume, registry, record, "OUT_OF_ORDER")
        self.assert_refused(consume, registry, dict(record, sequence=9), "OUT_OF_ORDER")
        self.assert_refused(consume, registry, dict(record, build="other"), "INCOMPATIBLE")
        self.assertEqual(consume(registry, dict(record, sequence=11))[1], "OK")

    def test_lost_clock_preserves_last_known_timestamp(self):
        record = dict(BASE, sequence=10, clock={"quality": "local", "timestamp_ms": 100})
        registry, status = register({}, record)
        self.assertEqual(status, "OK")
        registry, status = consume(registry, record)
        self.assertEqual(status, "OK")
        unavailable = dict(record, sequence=11, status="unavailable", clock={"quality": "lost"})
        unavailable.pop("value_ppm", None)
        registry, status = consume(registry, unavailable)
        self.assertEqual(status, "OK")
        self.assert_refused(consume, registry,
                            dict(record, sequence=12, clock={"quality": "local", "timestamp_ms": 99}),
                            "OUT_OF_ORDER")
        registry, status = consume(registry, dict(record, sequence=12))
        self.assertEqual(status, "OK")
        self.assert_refused(consume, registry, unavailable, "OUT_OF_ORDER")
        self.assertEqual(consume(registry, dict(record, sequence=13,
                                               clock={"quality": "local", "timestamp_ms": 101}))[1],
                         "OK")

    def test_independent_lanes(self):
        left = dict(BASE, sequence=MAX)
        right = dict(BASE, stream="stream.other", sequence=0)
        registry, status = register({}, left)
        self.assertEqual(status, "OK")
        registry, status = register(registry, right)
        self.assertEqual(status, "OK")
        registry, status = consume(registry, left)
        self.assertEqual(status, "OK")
        registry, status = consume(registry, right)
        self.assertEqual(status, "OK")
        self.assert_refused(consume, registry, dict(left, sequence=0), "OUT_OF_ORDER")
        self.assertEqual(consume(registry, dict(right, sequence=1))[1], "OK")
