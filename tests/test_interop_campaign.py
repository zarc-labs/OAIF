# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import unittest
from conformance.interop_campaign import campaign
from conformance.envelope_json import decode


def local_consumer(raw):
    try:
        record = decode(raw)
    except ValueError:
        return {"status":"INVALID"}
    return dict(status="OK",producer=record["producer"],stream=record["stream"],
                epoch=record["epoch"],sequence=record["sequence"],clock=record["clock"],
                observation_status=record["status"],value_ppm=record.get("value_ppm"))


class InteropCampaignTests(unittest.TestCase):
    def test_campaign_with_python_test_double(self):
        report = campaign(local_consumer)
        self.assertEqual(report["status"],"PASS")
        self.assertEqual(report["product_execution"],"NOT RUN")
        self.assertTrue(all(r["status"]=="PASS" for r in report["results"]))

    def test_consumer_disagreement_refuses(self):
        with self.assertRaises(ValueError):
            campaign(lambda raw: {"status":"INVALID"})
