# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import json
from pathlib import Path
import subprocess
import unittest
from governance.build_consumer_handoff import handoff
from governance.build_draft_profile_bundle import bundle

ROOT = Path(__file__).resolve().parents[1]


class ConsumerHandoffTests(unittest.TestCase):
    def test_refuse_unrelated_report(self):
        revision = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        archive = bundle(ROOT,revision)
        with self.assertRaises(ValueError):
            handoff(ROOT,revision,archive,{"source_commit":"0"*40})
