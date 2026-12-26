import unittest
from pathlib import Path

from model import decode
from export_api import project


class Api(unittest.TestCase):
    def setUp(self):
        self.bundle = decode(Path(__file__).with_name("exchange.json").read_text())
        self.docs = project(self.bundle)

    def test_quantity(self):
        path = self.docs["openapi"]["paths"]["/org.example.cabin@1.0.0/ambient"]
        body = path["get"]["responses"]["200"]["content"]["application/json"]["schema"]
        self.assertEqual(body["x-oaif-quantity"]["unit"], "Cel")
        self.assertRegex("-0.1", body["pattern"])
        for bad in ["-0", "0.0", "1\n", "1e2"]:
            self.assertNotRegex(bad, body["pattern"])

    def test_provider_view(self):
        doc = self.docs["asyncapi"]
        self.assertEqual(len(doc["channels"]), 32)
        for key, channel in doc["channels"].items():
            operation = doc["operations"][key]
            self.assertEqual(operation["channel"]["$ref"], "#/channels/" + key)
            event = channel["address"].split("/")[-1]
            self.assertEqual(operation["action"], "receive" if event == "request" else "send")
        self.assertEqual(len(self.docs["mapping"]["obligations"]), 33)
        self.assertFalse(self.docs["mapping"]["qualified"])

    def test_refuse_invalid(self):
        self.bundle["modules"]["org.example.units@1.0.0"]["types"]["temperature"]["step"] = "0"
        with self.assertRaises(ValueError):
            project(self.bundle)
