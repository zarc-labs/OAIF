"""Offline authoring and trace inspection for the experimental edition."""
import argparse
import json
from pathlib import Path

from model import decode, replay, validate


def read(path):
    return decode(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["validate", "normalize", "card", "replay"])
    parser.add_argument("contract")
    parser.add_argument("--module")
    parser.add_argument("--traces")
    args = parser.parse_args()
    try:
        bundle = read(args.contract)
        canonical = validate(bundle)
        if args.command == "normalize":
            print(canonical)
        elif args.command == "validate":
            print("valid experimental contract")
        elif args.command == "card":
            for key, module in sorted(bundle["modules"].items()):
                print(key)
                for name, prop in sorted(module["properties"].items()):
                    print("  ", name, prop["access"], prop["type"])
                for name, spec in sorted(module.get("interactions", {}).items()):
                    print("  ", name, *spec["profiles"])
                    for event, edge in sorted(spec["transitions"].items()):
                        print("    ", event, edge["role"], edge["from"], "->",
                              edge["to"], edge["outcome"], edge["deadline_ms"], "ms")
        else:
            if not args.traces or not args.module:
                parser.error("replay requires --traces and --module")
            traces = read(args.traces)
            if not isinstance(traces, dict) or not traces:
                parser.error("expected a nonempty trace map")
            print(json.dumps({key: replay(bundle, args.module, key, trace)
                              for key, trace in traces.items()}, sort_keys=True))
    except (OSError, ValueError) as exc:
        parser.exit(1, str(exc) + "\n")


if __name__ == "__main__":
    main()
