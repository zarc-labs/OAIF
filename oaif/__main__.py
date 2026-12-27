"""Offline OAIF contract authoring and conformance checker."""
import argparse
import json
import sys
from typing import Any

from . import __version__, baseline
from .catalog import summary as binding_summary
from .composition import pinned_contract_limit, validate_composition
from .contract import (InvalidContract, canonical, compare, digest, inspect, load,
                       validate, validate_binding)
from .value import validate_value
from .wire import PAYLOAD_MAX_OCTETS, decode, encode, openapi, plan


def _text(value: object) -> str:
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "&#124;").replace("\n", " ")


def card(document: dict[str, Any]) -> None:
    print(f"# {_text(document['id'])} — {_text(document['version'])}\n")
    print(_text(document["description"]))
    print(f"\n**Contract digest:** `{digest(document)}`")
    print("\n| Member | Kind | Types / access |\n| --- | --- | --- |")
    for name, member in sorted(document["members"].items()):
        values = ", ".join(f"{key}: {_text(member[key])}" for key in
                           ("type", "input", "output", "feedback", "access", "execution", "unit", "range")
                           if key in member)
        print(f"| {_text(name)} | {_text(member['kind'])} | {values} |")


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=f"OAIF {__version__} offline contract checker")
    sub = p.add_subparsers(dest="command", required=True)
    for command in ("validate", "inspect", "normalize", "card", "compare", "binding", "value"):
        q = sub.add_parser(command); q.add_argument("contract")
        if command in ("compare", "binding", "value"): q.add_argument("other")
    q = sub.add_parser("composition"); q.add_argument("composition"); q.add_argument("contracts", nargs="+"); q.add_argument("--flow-model")
    q = sub.add_parser("wire-plan"); q.add_argument("contract"); q.add_argument("member"); q.add_argument("profile")
    for command in ("wire-encode", "wire-decode", "wire-openapi"):
        q = sub.add_parser(command); q.add_argument("contract"); q.add_argument("plan")
        if command == "wire-encode": q.add_argument("value"); q.add_argument("--event-id")
        if command == "wire-decode": q.add_argument("hex")
    sub.add_parser("baseline-verify")
    q = sub.add_parser("baseline-build"); q.add_argument("--verdict-run", type=int, required=True); q.add_argument("--verdict-tests", type=int, required=True); q.add_argument("--verdict-revision", required=True); q.add_argument("--revision"); q.add_argument("--out")
    q = sub.add_parser("binding-catalog"); q.add_argument("--require-complete", action="store_true"); q.add_argument("--remaining", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(sys.argv[1:] if argv is None else argv)
    try:
        if args.command == "baseline-verify": print(json.dumps(baseline.verify(), sort_keys=True)); return 0
        if args.command == "baseline-build": print(json.dumps(baseline.write(args.verdict_run, args.verdict_tests, args.verdict_revision, args.revision, args.out), sort_keys=True)); return 0
        if args.command == "binding-catalog":
            result = binding_summary(include_remaining=args.remaining); print(json.dumps(result, sort_keys=True))
            return 2 if args.require_complete and result["completion"] != "COMPLETE" else 0
        if args.command == "composition":
            if len(args.contracts) > pinned_contract_limit(): raise InvalidContract("contracts: too many supplied contracts")
            result = validate_composition(load(args.composition), [load(path) for path in args.contracts], load(args.flow_model) if args.flow_model else None)
            print(json.dumps(result, sort_keys=True)); return 2 if result["unresolved"] else 0
        if args.command.startswith("wire-"):
            document = validate(load(args.contract))
            if args.command == "wire-plan": result = plan(document, args.member, args.profile)
            else:
                wire_plan = load(args.plan)
                if args.command == "wire-encode": print(encode(document, wire_plan, args.value, event_id=args.event_id).hex()); return 0
                if args.command == "wire-decode":
                    if len(args.hex) > 2 * PAYLOAD_MAX_OCTETS or len(args.hex) % 2 or any(c not in "0123456789abcdefABCDEF" for c in args.hex): raise InvalidContract("wire: expected bounded hexadecimal octets")
                    result = decode(document, wire_plan, bytes.fromhex(args.hex))
                else: result = openapi(document, wire_plan)
            print(json.dumps(result, sort_keys=True)); return 0
        if args.command in ("validate", "inspect"):
            document = load(args.contract)
            if args.command == "validate": print(canonical(validate(document))); return 0
            result = inspect(document); print(json.dumps(result, sort_keys=True)); return 2 if result["unadmitted_required_extensions"] else 0
        document = validate(load(args.contract))
        if args.command == "normalize": sys.stdout.buffer.write(canonical(document) + b"\n")
        elif args.command == "compare": print(json.dumps(compare(document, load(args.other)), sort_keys=True))
        elif args.command == "binding": print(json.dumps(validate_binding(document, load(args.other)), sort_keys=True))
        elif args.command == "value": validate_value(document, load(args.other)); print(json.dumps({"status": "VALID_REVIEW_VALUE", "wire_conformance": "NOT_ASSESSED"}))
        elif args.command == "card": card(document)
        return 0
    except (InvalidContract, OSError) as exc:
        print(f"OAIF validation refused: {exc}", file=sys.stderr); return 2


if __name__ == "__main__":
    raise SystemExit(main())
