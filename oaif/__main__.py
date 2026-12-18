"""Candidate CLI: python -m oaif --help."""
import argparse
import json
import sys
from .contract import InvalidContract, canonical, compare, digest, load, validate, validate_binding
from .value import validate_value

def safe_text(v):
    # Escape markup; the card can be rendered by a Markdown application.
    return str(v).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("|","&#124;").replace("\n"," ")

def card(doc):
    print(f"# {safe_text(doc['id'])} — {safe_text(doc['version'])}")
    print("\n"+safe_text(doc["description"]))
    print("\n**Candidate contract digest:** `"+digest(doc)+"`")
    print("\n| Member | Kind | Types / access |\n| --- | --- | --- |")
    for name,m in sorted(doc["members"].items()):
        v = ", ".join(f"{k}: {safe_text(m[k])}" for k in ("type","input","output","feedback","access","execution","unit","range","effect") if k in m)
        print(f"| {safe_text(name)} | {safe_text(m['kind'])} | {v} |")
    print("\n**Profiles:** core"+(", "+", ".join(doc["profiles"]) if doc.get("profiles") else ""))
    print("\n## Full contract (generated view)\n\n"+json.dumps(doc,sort_keys=True,ensure_ascii=True,indent=2).replace("`","\\u0060").replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026").join(["```json\n","\n```"]))
    print("\nReview only. Runtime qualification not assessed.")

def main():
    parser = argparse.ArgumentParser(description="OAIF 2.0.0 candidate authoring checker")
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("validate","normalize","card","compare","binding","value"):
        p = sub.add_parser(cmd)
        p.add_argument("contract")
        if cmd in ("compare","binding","value"): p.add_argument("other")
    args = parser.parse_args()
    try:
        doc = validate(load(args.contract))
        if args.command == "validate":
            print(json.dumps({"status":"VALID_CANDIDATE","sha256":digest(doc),"profiles":doc.get("profiles",[]),"runtime_conformance":"NOT_ASSESSED"}, sort_keys=True))
        elif args.command == "normalize":
            sys.stdout.buffer.write(canonical(doc)+b"\n")
        elif args.command == "compare":
            print(json.dumps(compare(doc,load(args.other)),sort_keys=True))
        elif args.command == "binding":
            validate_binding(doc,load(args.other))
            print(json.dumps({"status":"VALID_REVIEW_RECORD","wire_equivalence":"NOT_ASSESSED"}))
        elif args.command == "value":
            validate_value(doc,load(args.other))
            print(json.dumps({"status":"VALID_REVIEW_VALUE","wire_conformance":"NOT_ASSESSED"}))
        else:
            card(doc)
        return 0
    except InvalidContract as exc:
        print(f"OAIF validation refused: {exc}",file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
