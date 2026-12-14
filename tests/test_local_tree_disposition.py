"""Require an explicit OAIF-local disposition for each tracked path."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "governance/local-tree-disposition.json"
DISPOSITIONS = {
    "RETAIN", "REFACTOR", "RENAME", "RELOCATE", "CONSOLIDATE", "REPLACE",
    "COMPLETE", "REMOVE", "GENERATED", "CONTROLLED EVIDENCE",
}


def validate_entries(entries, tracked):
    if not isinstance(entries, list):
        return ["entries must be a list"]
    errors = []
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict):
            errors.append("invalid disposition row")
            continue
        path = entry.get("path")
        if not isinstance(path, str) or not path:
            errors.append("missing path")
            continue
        if path in seen:
            errors.append(f"duplicate disposition: {path}")
        seen.add(path)
        if entry.get("disposition") not in DISPOSITIONS:
            errors.append(f"invalid disposition: {path}")
        for key in ("purpose", "consumers", "relevance", "steward"):
            value = entry.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"missing {key}: {path}")
    errors.extend(f"unclassified tracked path: {p}" for p in sorted(tracked - seen))
    errors.extend(f"stale disposition: {p}" for p in sorted(seen - tracked))
    return errors


class LocalTreeDispositionTests(unittest.TestCase):
    def test_complete_tracked_path_coverage(self):
        ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
        self.assertEqual(ledger["schema"], "oaif.local-tree-disposition/1")
        self.assertIs(ledger["normative_admission"], False)
        raw = subprocess.check_output(
            ["git", "-C", str(ROOT), "ls-files", "-z"]
        )
        tracked = {p.decode("utf-8", errors="surrogateescape")
                   for p in raw.split(b"\0") if p}
        self.assertEqual(validate_entries(ledger["entries"], tracked), [])

    def test_new_removed_and_duplicate_paths_are_reported(self):
        row = dict(path="old", disposition="RETAIN", purpose="example",
                   consumers="example", relevance="example", steward="example")
        self.assertEqual(validate_entries([row], {"old"}), [])
        errors = validate_entries([row, row], {"new"})
        self.assertIn("duplicate disposition: old", errors)
        self.assertIn("unclassified tracked path: new", errors)
        self.assertIn("stale disposition: old", errors)

    def test_missing_metadata_and_invalid_disposition_are_reported(self):
        row = dict(path="a", disposition="APPROVED")
        errors = validate_entries([row], {"a"})
        self.assertIn("invalid disposition: a", errors)
        self.assertIn("missing consumers: a", errors)
