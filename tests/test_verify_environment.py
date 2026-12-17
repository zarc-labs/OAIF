# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Exercise verification inventory with isolated synthetic wheel fixtures."""
from email.message import Message
from hashlib import sha256
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
import zipfile

from governance.verify_environment import inventory


class VerificationEnvironmentTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.wheelhouse = Path(temporary.name)
        self.wheel = self.wheelhouse / "example-1.0-py3-none-any.whl"
        with zipfile.ZipFile(self.wheel, "w") as archive:
            archive.writestr("example-1.0.dist-info/METADATA",
                             "Metadata-Version: 2.4\nName: example\nVersion: 1.0\n")
        self.digest = sha256(self.wheel.read_bytes()).hexdigest()
        self.lock = f"example==1.0 --hash=sha256:{self.digest}\n".encode()

    def dist(self, name="example", version="1.0"):
        meta = Message()
        meta["Name"] = name
        meta["License-Expression"] = "MIT"
        return SimpleNamespace(metadata=meta, version=version)

    def test_inventory_matches_locked_wheel_and_installed_version(self):
        report = inventory(self.lock, self.wheelhouse,
                           [self.dist(), self.dist("pip", "25.0")])
        self.assertEqual(report["status"], "LOCKED_WHEELS_AND_INSTALLED_VERSIONS_MATCH")
        self.assertEqual(report["distributions"][0]["wheel"]["sha256"], self.digest)
        self.assertEqual(report["distributions"][0]["declared_license_expression"], "MIT")
        self.assertEqual(report["distributions"][0]["license_concluded"], "NOASSERTION")
        self.assertEqual(report["bootstrap_tooling"][0]["name"], "pip")
        self.assertEqual(report["installed_file_integrity"], "NOT VERIFIED")

    def test_version_drift_and_unexpected_distribution_are_refused(self):
        with self.assertRaisesRegex(ValueError, "installed version mismatch"):
            inventory(self.lock, self.wheelhouse, [self.dist(version="2.0")])
        with self.assertRaisesRegex(ValueError, "unexpected installed distribution"):
            inventory(self.lock, self.wheelhouse, [self.dist(), self.dist("other")])

    def test_unlocked_wheel_and_missing_install_are_refused(self):
        with self.assertRaisesRegex(ValueError, "installed distributions do not cover"):
            inventory(self.lock, self.wheelhouse, [])
        self.wheel.write_bytes(b"not the locked wheel")
        with self.assertRaisesRegex(ValueError, "wheel digest not uniquely locked"):
            inventory(self.lock, self.wheelhouse, [self.dist()])


if __name__ == "__main__":
    unittest.main()
