"""Build a deterministic, unsigned draft review package, not a normative release."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

from governance.build_review_bundle import ROOT, git, require
from governance.validate_census import committed_bytes

REGISTRY = "registry/draft-interfaces.json"
INDEX = "draft-profile-index.json"


def bundle(repo, revision):
    registry_bytes = committed_bytes(repo, revision, REGISTRY)
    registry = json.loads(registry_bytes)
    require(registry["status"] == "REVIEW_ONLY" and registry["normative_admission"] is False,
            "review registry required")
    entries = registry["entries"]
    require(isinstance(entries, list) and entries, "empty registry")
    files = {REGISTRY: registry_bytes}
    identities = set()
    for entry in entries:
        require(entry["id"] not in identities and entry["status"] == "DRAFT"
                and entry["rights_clearance"] == "NOT_RECORDED", "invalid draft entry")
        identities.add(entry["id"])
        for field in ("specification", "vectors", "schema"):
            if field not in entry:
                continue
            name = entry[field]
            parts = name.split("/")
            require(len(parts) == 2 and parts[0] in {"specifications", "test-vectors", "schemas"}
                    and parts[1] not in {"", ".", ".."}, "invalid draft path")
            files[name] = committed_bytes(repo, revision, name)
    index = {"schema": "oaif.draft-profile-bundle/1", "source_commit": revision,
             "status": "REVIEW_ONLY", "normative_admission": False,
             "source_authentication": "NOT VERIFIED", "rights_clearance": "NOT RECORDED",
             "contracts": sorted(identities),
             "files": {name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                       for name, data in sorted(files.items())}}
    files[INDEX] = (json.dumps(index, indent=2, sort_keys=True) + "\n").encode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    raw = bundle(ROOT, args.commit)
    with args.output.open("xb") as file:
        file.write(raw)
    print(hashlib.sha256(raw).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
