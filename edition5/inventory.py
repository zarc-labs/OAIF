"""Produce a deterministic review queue from repository evidence."""
from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "b3ca6031bb3332088b571b04a903b5566852548c"


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def inventory():
    records = {}

    def add(kind, key, path):
        successor = f"5/{kind}/{key}"
        if not key or successor in records:
            raise ValueError(f"invalid or duplicate successor {successor}")
        records[successor] = dict(source=path, original=key, kind=kind,
                                  disposition="review-required")

    register = "governance/completion-register.json"
    for row in read(register)["rows"]:
        add(row["record_class"], row["id"], register)
    for path, field, kind in [
        ("schemas/profiles.json", "profiles", "profile"),
        ("bindings/catalog.json", "entries", "catalog"),
    ]:
        for item in read(path)[field]:
            add(kind, item if isinstance(item, str) else item["id"], path)
    root = "collection/dialect4/"
    for doc in read(root + "collection-index.json")["documents"]:
        path = root + doc["source"]
        contract = read(path)
        key = contract["identity"]
        add("document", key, path)
        names = set(contract["interactions"])
        if key != doc["identity"] or len(names) != doc["member_count"]:
            raise ValueError(path)
        for name in names:
            add("member", key + "/" + name, path)
            if name + "_event" in names:
                add("topic", key + "/" + name, path)
        for name in contract["types"]:
            add("type", key + "/" + name, path)
    counts = Counter(row["kind"] for row in records.values())
    return dict(reference=BASE, counts=counts, successors=records)


if __name__ == "__main__":
    print(json.dumps(inventory(), sort_keys=True, indent=2))
