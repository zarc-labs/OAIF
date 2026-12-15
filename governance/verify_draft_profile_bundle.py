"""Inspect a bounded draft package without extraction or product checkout."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

INDEX = "draft-profile-index.json"
MAX_BYTES = 2 * 1024 * 1024


def verify(raw, expected_sha256, expected_commit):
    def require(condition, message):
        if not condition:
            raise ValueError(message)
    require(0 < len(raw) <= MAX_BYTES, "invalid archive size")
    require(re.fullmatch(r"[a-f0-9]{64}", expected_sha256) is not None
            and hashlib.sha256(raw).hexdigest() == expected_sha256, "archive digest mismatch")
    require(re.fullmatch(r"[a-f0-9]{40}", expected_commit) is not None, "invalid commit identity")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = archive.infolist()
        names = [entry.filename for entry in members]
        require(names == sorted(set(names)) and INDEX in names, "invalid member inventory")
        require(sum(entry.file_size for entry in members) <= MAX_BYTES, "invalid expanded size")
        require(all(entry.compress_type == zipfile.ZIP_STORED and not entry.is_dir()
                    and entry.date_time == (1980, 1, 1, 0, 0, 0)
                    and re.fullmatch(r"(?:registry|specifications|schemas|test-vectors)/[A-Za-z0-9._-]+", entry.filename)
                    is not None and entry.filename.rsplit("/", 1)[-1] not in {".", ".."}
                    or entry.filename == INDEX and entry.compress_type == zipfile.ZIP_STORED
                    for entry in members), "invalid archive member")
        index = json.loads(archive.read(INDEX))
        require(index["schema"] == "oaif.draft-profile-bundle/1"
                and index["source_commit"] == expected_commit
                and index["status"] == "REVIEW_ONLY" and index["normative_admission"] is False
                and index["rights_clearance"] == "NOT RECORDED"
                and index["source_authentication"] == "NOT VERIFIED", "invalid review index")
        require(set(index["files"]) == set(names) - {INDEX}, "index coverage mismatch")
        for name, pin in index["files"].items():
            data = archive.read(name)
            require(pin == {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()},
                    "member digest mismatch")
        registry = json.loads(archive.read("registry/draft-interfaces.json"))
        require(registry["status"] == "REVIEW_ONLY" and registry["normative_admission"] is False,
                "invalid registry status")
        ids = [entry["id"] for entry in registry["entries"]]
        require(sorted(set(ids)) == sorted(ids) == index["contracts"], "contract inventory mismatch")
        required = {"registry/draft-interfaces.json"}
        for entry in registry["entries"]:
            require(entry["status"] == "DRAFT" and entry["rights_clearance"] == "NOT_RECORDED",
                    "unexpected admission")
            for field in ("specification", "vectors", "schema"):
                if field in entry:
                    required.add(entry[field])
        require(required == set(index["files"]), "registry member coverage mismatch")
    return {"status": "REVIEW_INTEGRITY_PASS", "source_commit": expected_commit,
            "contracts": index["contracts"], "source_authentication": "NOT VERIFIED",
            "normative_admission": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--expected-commit", required=True)
    args = parser.parse_args()
    if args.archive.stat().st_size > MAX_BYTES:
        parser.exit(1, "archive too large\n")
    try:
        report = verify(args.archive.read_bytes(), args.expected_sha256, args.expected_commit)
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as error:
        parser.exit(1, f"draft bundle refused: {error}\n")
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
