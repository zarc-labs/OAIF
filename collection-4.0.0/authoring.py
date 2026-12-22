"""Read-only local OAIF 4.0.0 collection authoring and documentation API.

This is a catalogue of declarations, not discovery or a runtime binding.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent


class CollectionError(ValueError):
    """Collection data does not agree with the declared inventory."""


def read_json(path: Path) -> dict:
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise CollectionError(f"duplicate key in {path.name}: {key}")
            result[key] = value
        return result

    obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs)
    if not isinstance(obj, dict):
        raise CollectionError(f"expected object: {path.name}")
    return obj


class Collection:
    """Immutable-by-copy, local declaration inventory with exact member trace."""

    def __init__(self, root: Path = HERE) -> None:
        self.root = Path(root)
        manifest = read_json(self.root / "manifest.json")
        if manifest["format"] != "oaif.collection/4.0.0":
            raise CollectionError("unsupported collection format")
        self._features: dict[str, dict] = {}
        self._contracts: dict[str, dict] = {}
        self._families = read_json(self.root / manifest["standards_register"])["families"]
        self._load(manifest)

    def _file(self, rel: str, folder: str) -> Path:
        # A collection is a directory of native documents, not arbitrary resources.
        p = Path(rel)
        if p.parent.as_posix() != folder or p.suffix != ".json":
            raise CollectionError(f"unexpected collection path: {rel}")
        return self.root / p

    def _load(self, manifest: dict) -> None:
        identities = set()
        for rel in manifest["contract_paths"]:
            doc = read_json(self._file(rel, "contracts"))
            if rel in self._contracts or doc["id"] in identities:
                raise CollectionError("duplicate contract")
            if doc["format"] != manifest["contract_dialect"] or doc["version"] != "4.0.0":
                raise CollectionError(f"contract version mismatch: {rel}")
            self._contracts[rel] = doc
            identities.add(doc["id"])
        members = set()
        trace_paths = set()
        for rel in manifest["trace_paths"]:
            if rel in trace_paths:
                raise CollectionError("duplicate trace path")
            trace_paths.add(rel)
            trace = read_json(self._file(rel, "trace"))
            if trace["format"] != "oaif.collection.trace/4.0.0":
                raise CollectionError(f"trace version mismatch: {rel}")
            for item in trace["items"]:
                ident = item["id"]
                if ident in self._features:
                    raise CollectionError(f"duplicate feature: {ident}")
                doc = self._contracts.get(item["path"])
                if doc is None or item["contract_id"] != doc["id"]:
                    raise CollectionError(f"unresolved contract: {ident}")
                try:
                    prop = doc["members"][item["member"]]
                    event = doc["members"][item["event"]]
                    data_type = doc["types"][item["data_type"]]
                except KeyError as exc:
                    raise CollectionError(f"unresolved declaration: {ident}") from exc
                if prop["kind"] != "property" or event["kind"] != "event" or prop["type"] != event["type"]:
                    raise CollectionError(f"member mismatch: {ident}")
                fields = data_type["fields"]
                if set(fields) != set(item["field_semantics"]) or any(
                    fields[k]["type"] != v["type"] for k, v in item["field_semantics"].items()
                ):
                    raise CollectionError(f"field mismatch: {ident}")
                if not set(item["standards_families"]) <= set(self._families):
                    raise CollectionError(f"unresolved standards family: {ident}")
                for key in (item["member"], item["event"]):
                    address = (item["path"], key)
                    if address in members:
                        raise CollectionError(f"duplicate member: {ident}")
                    members.add(address)
                self._features[ident] = item
        expected = manifest["feature_ids"]
        if len(expected) != len(set(expected)) or set(expected) != set(self._features):
            raise CollectionError("feature inventory mismatch")
        if members != {(p, k) for p, d in self._contracts.items() for k in d["members"]}:
            raise CollectionError("untraced member in collection")

    def list(self, query: str = "") -> list[dict]:
        """Stable ordering by feature identifier; match identifier, title and scope."""
        needle = query.casefold()
        return [
            {k: item[k] for k in ("id", "title", "scope", "url", "contract_id", "disposition")}
            for ident, item in sorted(self._features.items())
            if needle in (ident + " " + item["title"] + " " + item["scope"]).casefold()
        ]

    def describe(self, ident: str) -> dict:
        if ident not in self._features:
            raise CollectionError(f"unknown feature: {ident}")
        item = self._features[ident]
        doc = self._contracts[item["path"]]
        return copy.deepcopy({
            "format": "oaif.collection.description/4.0.0",
            "feature": item,
            "property": doc["members"][item["member"]],
            "event": doc["members"][item["event"]],
            "standards": {k: self._families[k] for k in item["standards_families"]},
        })

    def contract(self, ident: str) -> dict:
        """Return the full native declaration, preserving shared type definitions."""
        if ident not in self._features:
            raise CollectionError(f"unknown feature: {ident}")
        return copy.deepcopy(self._contracts[self._features[ident]["path"]])

    def summary(self) -> dict:
        return {
            "format": "oaif.collection.summary/4.0.0",
            "features": len(self._features),
            "documents": len(self._contracts),
            "members": sum(len(d["members"]) for d in self._contracts.values()),
            "payload_fields": sum(len(r["field_semantics"]) for r in self._features.values()),
            "standards_families": len(self._families),
            "status": "DEVELOPMENT_CANDIDATE",
        }

    def documentation(self, query: str = "") -> str:
        """Generate deterministic readable catalogue from the source trace."""
        lines = ["# OAIF 4.0.0 authoring catalogue", "",
                 "Draft interface descriptions, not qualified runtime bindings.", ""]
        for row in self.list(query):
            item = self.describe(row["id"])["feature"]
            lines += [f"## {item['id']} — {item['title']}", "", item["scope"], "",
                      f"Native contract: `{item['contract_id']}`",
                      f"Property: `{item['member']}`; optional event: `{item['event']}`", "",
                      "| Payload field | Type | Unit | Explanation |",
                      "| --- | --- | --- | --- |"]
            esc = lambda x: str(x).replace("|", "\\|").replace("\n", " ")
            for key, value in item["field_semantics"].items():
                lines.append("| " + " | ".join(esc(x) for x in (
                    key, value["type"], value["unit"] or "—", value["meaning"]
                )) + " |")
            lines += ["", item["explanation"]["unavailable"],
                      item["explanation"]["behavior_boundary"], "",
                      f"Standards candidates: {', '.join(item['standards_families'])}.",
                      f"Source issue: {item['url']}", ""]
        return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("summary")
    for name in ("list", "documentation"):
        command = commands.add_parser(name)
        command.add_argument("--query", default="")
    for name in ("describe", "contract"):
        command = commands.add_parser(name)
        command.add_argument("feature_id")
    args = parser.parse_args(argv)
    try:
        catalogue = Collection()
        if args.command == "documentation":
            print(catalogue.documentation(args.query), end="")
            return 0
        if args.command == "summary":
            result: Any = catalogue.summary()
        elif args.command == "list":
            result = catalogue.list(args.query)
        elif args.command == "describe":
            result = catalogue.describe(args.feature_id)
        else:
            result = catalogue.contract(args.feature_id)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (CollectionError, OSError, KeyError, TypeError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
