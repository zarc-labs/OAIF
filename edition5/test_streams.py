import unittest

from author import read
from pathlib import Path
from streams import verify_stream

ROOT = Path(__file__).parent


class Streams(unittest.TestCase):
    def setUp(self):
        self.bundle = read(ROOT / "stream.json")
        self.module = next(iter(self.bundle["modules"]))
        self.spec = self.bundle["modules"][self.module]["streams"]["speed"]
        self.rows = read(ROOT / "stream-trace.json")["speed"]

    def verify(self):
        return verify_stream(self.bundle, self.module, "speed", self.rows)

    def test_interleaved(self):
        self.assertEqual(self.verify(), dict(instances=2, delivered=2, lost=0, blocked=1))

    def test_full(self):
        self.rows[3] = dict(self.rows[2], seq=1)
        with self.assertRaisesRegex(ValueError, "E_BACKPRESSURE"):
            self.verify()

    def test_expired(self):
        self.rows[9]["at_ms"] = 12
        with self.assertRaisesRegex(ValueError, "E_TIME"):
            self.verify()
        self.rows[9].update(event="expired", role="provider")
        self.assertEqual(self.verify()["lost"], 1)

    def test_discard(self):
        self.spec["recovery"] = "discard"
        with self.assertRaisesRegex(ValueError, "E_FIFO"):
            self.verify()
        del self.rows[9]
        self.assertEqual(self.verify()["lost"], 1)

    def test_instance_bound(self):
        self.spec["instances"] = 1
        with self.assertRaisesRegex(ValueError, "E_INSTANCE"):
            self.verify()

    def test_wrong_order(self):
        self.rows[6]["seq"] = 1
        with self.assertRaisesRegex(ValueError, "E_FIFO"):
            self.verify()

    def test_disconnect(self):
        del self.rows[8]
        with self.assertRaisesRegex(ValueError, "E_OFFLINE"):
            self.verify()

    def test_contract(self):
        self.spec["capacity"] = True
        with self.assertRaisesRegex(ValueError, "E_STREAM_BOUND"):
            self.verify()

    def test_profile_review(self):
        from profile_review import dispositions
        from inventory import read
        rows = dispositions()
        self.assertEqual(rows.keys(), read("schemas/profiles.json")["profiles"].keys())
        self.assertFalse(any(row["automatic_translation"] for row in rows.values()))
        self.assertEqual(rows["streaming"]["status"], "PARTIAL")
        self.assertEqual(rows["safety"]["status"], "BLOCKED_EXTERNAL")
