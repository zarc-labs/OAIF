"""Generated-vocabulary gate: the derived schema blocks must be what their declarations say.

oaif/vocabulary.py owns eleven regions across six committed schema files. Nothing else in this
repository proves those regions still equal the profile registry and the layer slice lists they are
derived from, so these tests run the generator's own verdict, its module entry point, and the byte
stability the entry point's output depends on.
"""
import json
import os
import subprocess
import sys
import unittest

from oaif import vocabulary
from oaif.contract import ROOT


def run_vocabulary(*args, seed=None):
    env = dict(os.environ) if seed is None else dict(os.environ, PYTHONHASHSEED=str(seed))
    return subprocess.run([sys.executable, "-m", "oaif.vocabulary", *map(str, args)], cwd=ROOT,
                          env=env, capture_output=True, text=True, timeout=120)


class ProfileVocabulary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = vocabulary.verify()

    def test_pv_committed_schema_blocks_match_their_declarations(self):
        self.assertEqual(self.report["status"], "IN_SYNC", self.report["drift"])
        self.assertEqual(self.report["drift"], [])
        self.assertEqual(self.report["underived_literals"], [],
                         "a schema restates profile vocabulary the generator does not own")
        self.assertEqual(self.report["blocks"], sorted(block.id for block in vocabulary.DERIVED_BLOCKS))
        self.assertTrue(self.report["blocks"], "the generator derives no block at all")

    def test_pv_block_sizes_come_from_the_declarations(self):
        counts = vocabulary.count_report()
        self.assertEqual(counts["contract_profiles"], len(vocabulary.PROFILE_REGISTRY))
        self.assertEqual(counts["generated_blocks"], len(vocabulary.DERIVED_BLOCKS))
        self.assertEqual(counts["generated_files"],
                         len({block.name for block in vocabulary.DERIVED_BLOCKS}))
        profiles = json.loads((ROOT / "schemas" / vocabulary.INTERFACE_SCHEMA)
                              .read_text(encoding="utf-8"))["properties"]["profiles"]
        self.assertEqual(profiles["items"]["enum"],
                         vocabulary.contract_vocabulary(vocabulary.PROFILE_REGISTRY))
        self.assertEqual(profiles["maxItems"], counts["contract_profiles"])

    def test_pv_module_entry_point_reports_the_in_process_verdict(self):
        run = run_vocabulary()
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout), self.report)

    def test_pv_entry_point_bytes_do_not_depend_on_hash_seed(self):
        first, second = run_vocabulary(seed=0), run_vocabulary(seed=1)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(first.stdout, second.stdout,
                         "a committed schema region changed with PYTHONHASHSEED, so the generator "
                         "emits a set where it must emit a declaration order")

    def test_pv_every_block_target_resolves_in_its_own_file(self):
        ids = [block.id for block in vocabulary.DERIVED_BLOCKS]
        self.assertEqual(len(ids), len(set(ids)), "two blocks name one schema location")
        for block in vocabulary.DERIVED_BLOCKS:
            with self.subTest(block=block.id):
                self.assertTrue((ROOT / "schemas" / block.name).is_file())
                document = vocabulary.read_stable(block.name)
                container, key = vocabulary.locate(document, block.pointer, block.id)
                self.assertIn(key, container)


if __name__ == "__main__":
    unittest.main()
