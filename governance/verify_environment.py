# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Record actual locked verification environment and wheel evidence.

Run within the isolated verification environment after hash-pinned installation.
This does not certify third-party licensing or production dependencies.
"""
import argparse
from email.parser import BytesParser
import hashlib
from importlib import metadata
import json
from pathlib import Path
import platform
import re
import sys
import zipfile

from governance.build_review_bundle import parse_verification_lock, require, sha256


def normalized(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def wheel_identity(path):
    with zipfile.ZipFile(path) as archive:
        entries = [item for item in archive.infolist()
                   if item.filename.endswith(".dist-info/METADATA")
                   and item.filename.count("/") == 1]
        require(len(entries) == 1 and entries[0].file_size <= 1024 * 1024,
                f"unexpected wheel metadata: {path.name}")
        record = BytesParser().parsebytes(archive.read(entries[0]), headersonly=True)
    name, version = record.get("Name"), record.get("Version")
    require(bool(name) and bool(version), f"missing wheel identity: {path.name}")
    return name, version


def inventory(lock_bytes, wheelhouse, distributions):
    pins = {normalized(row["name"]): row for row in parse_verification_lock(lock_bytes)}
    installed = {}
    tooling = []
    for dist in distributions:
        name, version = dist.metadata.get("Name"), dist.version
        require(bool(name) and bool(version), "installed distribution identity missing")
        key = normalized(name)
        require(key not in installed, f"duplicate installed distribution: {name}")
        installed[key] = dist
        if key not in pins:
            require(key in {"pip", "setuptools", "wheel"},
                    f"unexpected installed distribution: {name}")
            tooling.append({"name": name, "version": version,
                            "scope": "ENVIRONMENT_BOOTSTRAP_NOT_LOCKED"})
    wheels = {}
    for path in sorted(Path(wheelhouse).iterdir()):
        require(path.is_file() and path.suffix == ".whl",
                f"unexpected wheelhouse entry: {path.name}")
        with path.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        # Check the locked content identity before reading package metadata.
        matches = [key for key, pin in pins.items()
                   if digest in pin["allowed_wheel_sha256"]]
        require(len(matches) == 1, f"wheel digest not uniquely locked: {path.name}")
        name, version = wheel_identity(path)
        key = normalized(name)
        require(key == matches[0] and version == pins[key]["version"],
                f"wheel identity does not match lock: {path.name}")
        require(key not in wheels, f"multiple wheels for {name}")
        wheels[key] = {"filename": path.name, "sha256": digest}
    require(set(wheels) == set(pins), "wheelhouse does not cover the verification lock")
    require(set(pins) <= set(installed), "installed distributions do not cover the lock")
    result = []
    for key, pin in sorted(pins.items()):
        dist = installed[key]
        require(dist.version == pin["version"], f"installed version mismatch: {pin['name']}")
        result.append({
            "name": pin["name"], "version": dist.version, "wheel": wheels[key],
            "declared_license_expression": dist.metadata.get("License-Expression"),
            "declared_license": dist.metadata.get("License"),
            "license_classifiers": sorted(
                value for value in (dist.metadata.get_all("Classifier") or [])
                if value.startswith("License ::")
            ),
            "license_concluded": "NOASSERTION",
        })
    return {
        "schema": "oaif.installed-verification-environment/1",
        "scope": "VERIFICATION_ONLY",
        "status": "LOCKED_WHEELS_AND_INSTALLED_VERSIONS_MATCH",
        "lock_sha256": sha256(lock_bytes),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "distributions": result,
        "bootstrap_tooling": sorted(tooling, key=lambda row: normalized(row["name"])),
        "installed_file_integrity": "NOT VERIFIED",
        "production_qualification": "NOT RUN",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lock", required=True, type=Path)
    parser.add_argument("--wheelhouse", required=True, type=Path)
    args = parser.parse_args()
    try:
        require(sys.prefix != sys.base_prefix, "isolated virtual environment required")
        report = inventory(args.lock.read_bytes(), args.wheelhouse, metadata.distributions())
    except (OSError, ValueError, TypeError, zipfile.BadZipFile) as error:
        parser.exit(1, f"Verification environment refused: {error}\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
