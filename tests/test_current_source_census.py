"""Structural checks for the non-normative current-source census."""
import json
import re
import unittest
from pathlib import Path

from governance.validate_inventory import validate_inventory, valid_digest, valid_path

ROOT = Path(__file__).resolve().parents[1]
HEX40 = re.compile(r"[0-9a-f]{40}")


def same_counts(actual, expected):
    if isinstance(expected, dict):
        return (isinstance(actual, dict) and actual.keys() == expected.keys()
                and all(same_counts(actual[k], value) for k, value in expected.items()))
    return type(actual) is int and actual == expected


def validate_census(data, inventory):
    errors = []
    if not isinstance(data, dict):
        return ["census must be an object"]
    if validate_inventory(inventory):
        return ["invalid historical inventory"]
    expected_baseline = {"path": "governance/interface-inventory.json",
                         "source_revisions": inventory["source_revisions"],
                         "entry_count": len(inventory["entries"])}
    baseline_metadata = data.get("baseline_inventory")
    if (baseline_metadata != expected_baseline or not isinstance(baseline_metadata, dict)
            or type(baseline_metadata.get("entry_count")) is not int):
        errors.append("baseline metadata does not match historical inventory")
    if data.get("format") != "oaif.current-source-census.review-input/1":
        errors.append("unexpected census format")
    if data.get("status") != "NON_NORMATIVE_REVIEW_INPUT":
        errors.append("census must remain non-normative")
    sources = data.get("sources")
    if not isinstance(sources, dict) or set(sources) != {"zarc-labs/ZARC", "zarc-labs/ZARC-Studio"}:
        errors.append("census must identify exactly both source repositories")
        sources = {}
    for repository, source in sources.items():
        if not isinstance(source, dict) or not valid_digest(source.get("commit"), HEX40) or not valid_digest(source.get("tree"), HEX40):
            errors.append(f"{repository}: source commit and tree must be full Git IDs")
        elif source.get("recursive_tree_complete") is not True:
            errors.append(f"{repository}: source tree must be explicitly complete")
        elif type(source.get("blob_count")) is not int or source["blob_count"] < 0:
            errors.append(f"{repository}: blob count must be a non-negative integer")
    rows = data.get("entries")
    if not isinstance(rows, list) or not rows:
        return errors + ["entries must be a non-empty list"]
    baseline = {(r.get("repository"), r.get("path")): r for r in inventory.get("entries", []) if isinstance(r, dict)}
    seen = set()
    actual_by_repo = {r: {"total": 0, "unchanged": 0, "changed": 0, "absent": 0} for r in sources}
    for i, row in enumerate(rows):
        prefix = f"entry {i}"
        if not isinstance(row, dict):
            errors.append(f"{prefix}: entry must be an object")
            continue
        repository, path = row.get("repository"), row.get("path")
        if not isinstance(repository, str) or not valid_path(path):
            errors.append(f"{prefix}: invalid repository or path identity")
            continue
        key = (repository, path)
        if key in seen:
            errors.append(f"{prefix}: duplicate repository path")
        seen.add(key)
        prior = baseline.get(key)
        if prior is None:
            errors.append(f"{prefix}: path is not in the historical inventory")
            continue
        source = sources.get(row.get("repository"))
        if not isinstance(source, dict):
            errors.append(f"{prefix}: unknown source repository")
            continue
        if row.get("category") != prior.get("category") or row.get("historical_revision") != prior.get("revision") or row.get("historical_git_blob") != prior.get("git_blob"):
            errors.append(f"{prefix}: historical identity differs from baseline inventory")
        if row.get("current_revision") != source.get("commit"):
            errors.append(f"{prefix}: current revision differs from source metadata")
        current_blob = row.get("current_git_blob")
        status = row.get("status")
        if current_blob is None:
            expected = "ABSENT"
        elif not isinstance(current_blob, str) or not HEX40.fullmatch(current_blob):
            errors.append(f"{prefix}: invalid current Git blob identity")
            expected = None
        else:
            expected = "UNCHANGED" if current_blob == prior.get("git_blob") else "CHANGED"
        if status != expected:
            errors.append(f"{prefix}: status contradicts recorded blob identities")
        if status not in ("UNCHANGED", "CHANGED", "ABSENT"):
            errors.append(f"{prefix}: unknown status")
        if row.get("rights_clearance") != "NOT_RECORDED":
            errors.append(f"{prefix}: rights status must not be inferred")
        if row.get("normative_admission") is not False:
            errors.append(f"{prefix}: census must not admit normative material")
        if row.get("repository") in actual_by_repo and status in ("UNCHANGED", "CHANGED", "ABSENT"):
            actual_by_repo[row["repository"]]["total"] += 1
            actual_by_repo[row["repository"]][status.lower()] += 1
    if seen != set(baseline):
        errors.append("census path set does not exactly match the historical inventory")
    summary = data.get("summary")
    if not isinstance(summary, dict) or not same_counts(summary.get("total"), len(rows)):
        errors.append("summary total does not match entries")
    elif not same_counts(summary.get("by_repository"), actual_by_repo) or not same_counts(summary.get("overall"), {
        "total": len(rows),
        "unchanged": sum(v["unchanged"] for v in actual_by_repo.values()),
        "changed": sum(v["changed"] for v in actual_by_repo.values()),
        "absent": sum(v["absent"] for v in actual_by_repo.values()),
    }):
        errors.append("summary counts do not match entries")
    return errors


class CurrentSourceCensusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.census = json.loads((ROOT / "governance/current-source-census.json").read_text(encoding="utf-8"))
        cls.inventory = json.loads((ROOT / "governance/interface-inventory.json").read_text(encoding="utf-8"))

    def test_published_census_is_consistent_with_historical_inventory(self):
        self.assertEqual(validate_census(self.census, self.inventory), [])

    def test_changed_status_must_match_blob_identity(self):
        data = json.loads(json.dumps(self.census))
        row = next(item for item in data["entries"] if item["status"] == "CHANGED")
        row["status"] = "UNCHANGED"
        self.assertTrue(any("contradicts" in error for error in validate_census(data, self.inventory)))

    def test_census_cannot_claim_rights_or_normative_approval(self):
        data = json.loads(json.dumps(self.census))
        data["entries"][0]["rights_clearance"] = "CLEARED"
        data["entries"][0]["normative_admission"] = True
        errors = validate_census(data, self.inventory)
        self.assertTrue(any("rights status" in error for error in errors))
        self.assertTrue(any("must not admit" in error for error in errors))

    def test_malformed_census_fields_are_reported(self):
        for key, value in (("repository", []), ("path", {}), ("status", [])):
            with self.subTest(key=key):
                data = json.loads(json.dumps(self.census))
                data["entries"][0][key] = value
                self.assertTrue(validate_census(data, self.inventory))
        for inventory in (None, {}, {"entries": [None]}):
            with self.subTest(inventory=inventory):
                self.assertIn("invalid historical inventory", validate_census(self.census, inventory))

    def test_baseline_metadata_and_exact_integer_counts(self):
        for mutation in (
            lambda d: d["baseline_inventory"].update(entry_count=158.0),
            lambda d: d["baseline_inventory"].update(path="other.json"),
            lambda d: d["summary"].update(total=158.0),
            lambda d: d["summary"]["overall"].update(unchanged=155.0),
            lambda d: d["summary"]["overall"].update(absent=False),
            lambda d: d["summary"]["by_repository"]["zarc-labs/ZARC"].update(absent=False),
            lambda d: d["sources"]["zarc-labs/ZARC"].update(commit=int("1" * 40)),
        ):
            data = json.loads(json.dumps(self.census))
            mutation(data)
            self.assertTrue(validate_census(data, self.inventory))

    def test_census_must_cover_exactly_the_historical_path_set(self):
        data = json.loads(json.dumps(self.census))
        data["entries"].pop()
        self.assertTrue(any("path set" in error for error in validate_census(data, self.inventory)))


if __name__ == "__main__":
    unittest.main()
