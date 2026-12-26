"""Offline authoring and trace inspection for the experimental edition."""
import argparse
import json
from pathlib import Path

from native import generate
from composition import compose
from model import decode, replay, validate


def read(path):
    return decode(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["validate", "normalize", "card", "replay", "compose", "generate", "value", "compare", "inspect", "convert", "schema"])
    parser.add_argument("contract", nargs="?")
    parser.add_argument("--module")
    parser.add_argument("--traces")
    parser.add_argument("--view")
    parser.add_argument("--lock")
    parser.add_argument("--output")
    parser.add_argument("--member")
    parser.add_argument("--input")
    parser.add_argument("--against")
    parser.add_argument("--next-module")
    parser.add_argument("--source-type")
    parser.add_argument("--target-type")
    parser.add_argument("--decimal")
    args = parser.parse_args()
    if args.command == "schema":
        if args.contract:
            parser.error("schema takes no contract")
        from grammar import grammar
        print(json.dumps(grammar(), sort_keys=True, indent=2))
        return
    if not args.contract:
        parser.error("contract path required")
    try:
        bundle = read(args.contract)
        canonical = validate(bundle)
        if args.command == "convert":
            from quantities import transform
            print(json.dumps(transform(bundle, args.source_type, args.target_type, args.decimal)))
        elif args.command == "compare":
            from evolution import assessment
            if not (args.module and args.against and args.next_module):
                parser.error("compare requires --module, --against and --next-module")
            result = assessment(bundle, read(args.against), args.module, args.next_module)
            print(json.dumps(result, sort_keys=True))
            if result["verdict"] == "REVISION_REUSED":
                parser.exit(1)
        elif args.command == "inspect":
            from composition import digest
            print(json.dumps({key: dict(sha256=digest(mod), imports=mod["imports"],
                                         properties=sorted(mod["properties"]),
                                         interactions=sorted(mod.get("interactions", {})),
                                         streams=sorted(mod.get("streams", {})),
                                         observations=sorted(mod.get("observations", {}).get("members", {})))
                              for key, mod in bundle["modules"].items()}, sort_keys=True))
        elif args.command == "value":
            from observations import accept
            profile = bundle["modules"].get(args.module, {}).get("observations")
            if not profile or not args.member or not args.input:
                parser.error("value requires an observation module, --member and --input")
            print(json.dumps(accept(profile, args.member, read(args.input)), sort_keys=True))
        elif args.command == "generate":
            if not args.output:
                parser.error("generate requires --output")
            print(json.dumps(generate(bundle, args.output), sort_keys=True))
        elif args.command == "compose":
            if not args.view:
                parser.error("compose requires --view")
            lock = read(args.lock) if args.lock else None
            if args.lock and not isinstance(lock, dict):
                parser.error("expected a lock object")
            print(json.dumps(compose(bundle, read(args.view), lock), sort_keys=True))
        elif args.command == "normalize":
            print(canonical)
        elif args.command == "validate":
            print("valid experimental contract")
        elif args.command == "card":
            for key, module in sorted(bundle["modules"].items()):
                print(key)
                for name, stream in sorted(module.get("streams", {}).items()):
                    print("  ", name, *stream["profiles"], "capacity", stream["capacity"])
                for name, obs in sorted(module.get("observations", {}).get("members", {}).items()):
                    print("  ", name, obs["role"], obs["availability"], obs["payload"])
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
            from streams import verify_stream
            stream_map = bundle["modules"].get(args.module, {}).get("streams", {})
            print(json.dumps({key: (verify_stream if key in stream_map else replay)(bundle, args.module, key, trace)
                              for key, trace in traces.items()}, sort_keys=True))
    except (OSError, ValueError) as exc:
        parser.exit(1, str(exc) + "\n")


if __name__ == "__main__":
    main()
