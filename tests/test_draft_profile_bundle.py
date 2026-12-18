import hashlib
from pathlib import Path
import subprocess
import unittest

from governance.build_draft_profile_bundle import bundle
from governance.verify_draft_profile_bundle import verify

ROOT = Path(__file__).resolve().parents[1]


class DraftProfileBundleTests(unittest.TestCase):
    def test_exact_commit_reproducibility_and_offline_inspection(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C030 (see conformance/verification_disposition.py).
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        raw = bundle(ROOT, revision)
        self.assertEqual(raw, bundle(ROOT, revision))
        digest = hashlib.sha256(raw).hexdigest()
        result = verify(raw, digest, revision)
        self.assertEqual(result["status"], "REVIEW_INTEGRITY_PASS")
        self.assertIs(result["normative_admission"], False)
        for changed, expected, commit in ((raw + b"x", digest, revision),
                                          (raw, digest, "0" * 40)):
            with self.assertRaises(ValueError):
                verify(changed, expected, commit)
