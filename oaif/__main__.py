"""Candidate CLI: python -m oaif --help."""
import argparse
import json
import sys
from .contract import InvalidContract, canonical, compare, digest, inspect, load, validate, validate_binding
from .value import validate_value
from .composition import validate_composition
from .wire import plan, encode, decode, openapi
from .catalog import summary as binding_summary
from . import models,native,qualification,payload,baseline

def safe_text(v):
    # Escape markup; the card can be rendered by a Markdown application.
    return str(v).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("|","&#124;").replace("\n"," ")

def card(doc):
    print(f"# {safe_text(doc['id'])} — {safe_text(doc['version'])}")
    print("\n"+safe_text(doc["description"]))
    print("\n**Candidate contract digest:** `"+digest(doc)+"`")
    print("\n| Member | Kind | Types / access |\n| --- | --- | --- |")
    for name,m in sorted(doc["members"].items()):
        v = ", ".join(f"{k}: {safe_text(m[k])}" for k in ("type","input","output","feedback","access","execution","unit","range","effect","availability") if k in m)
        print(f"| {safe_text(name)} | {safe_text(m['kind'])} | {v} |")
    print("\n**Profiles:** core"+(", "+", ".join(doc["profiles"]) if doc.get("profiles") else ""))
    print("\n## Full contract (generated view)\n\n"+json.dumps(doc,sort_keys=True,ensure_ascii=True,indent=2).replace("`","\\u0060").replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026").join(["```json\n","\n```"]))
    print("\nReview only. Runtime qualification not assessed.")

def main():
    parser = argparse.ArgumentParser(description="OAIF 2.0.0 candidate authoring checker")
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("validate","inspect","normalize","card","compare","binding","value"):
        p = sub.add_parser(cmd)
        p.add_argument("contract")
        if cmd in ("compare","binding","value"): p.add_argument("other")
    p = sub.add_parser("composition")
    p.add_argument("composition")
    p.add_argument("contracts", nargs="+")
    p = sub.add_parser("wire-plan")
    p.add_argument("contract"); p.add_argument("member"); p.add_argument("profile")
    for cmd in ("wire-encode","wire-decode","wire-openapi"):
        p = sub.add_parser(cmd)
        p.add_argument("contract"); p.add_argument("plan")
        if cmd == "wire-encode":
            p.add_argument("value"); p.add_argument("--event-id")
        elif cmd == "wire-decode": p.add_argument("hex")
    sub.add_parser("baseline-verify")
    p = sub.add_parser("baseline-build")
    p.add_argument("--prior-run",type=int,required=True); p.add_argument("--prior-tests",type=int,required=True)
    p.add_argument("--revision"); p.add_argument("--out")
    p = sub.add_parser("binding-catalog")
    p.add_argument("--require-complete",action="store_true")
    p.add_argument("--remaining",action="store_true")
    p = sub.add_parser("model-plan");p.add_argument("contract");p.add_argument("member");p.add_argument("profile")
    for cmd in ("model-export","model-assess"):
        p=sub.add_parser(cmd);p.add_argument("contract");p.add_argument("plan")
        if cmd=="model-assess":p.add_argument("artifact")
    p=sub.add_parser("native-plan");p.add_argument("contract");p.add_argument("member");p.add_argument("profile")
    p=sub.add_parser("qualification-template");p.add_argument("target")
    p=sub.add_parser("qualification-assess");p.add_argument("report");p.add_argument("--artifact",action="append",default=[])
    for cmd in ("payload-pack","payload-unpack"):
        p=sub.add_parser(cmd);p.add_argument("contract");p.add_argument("other")
    args = parser.parse_args()
    try:
        if args.command == "baseline-verify":
            print(json.dumps(baseline.verify(), sort_keys=True));return 0
        if args.command == "baseline-build":
            print(json.dumps(baseline.write(args.prior_run,args.prior_tests,args.revision,args.out),sort_keys=True));return 0
        if args.command.startswith("payload-"):
            doc=validate(load(args.contract))
            if args.command=="payload-pack":
                sys.stdout.buffer.write(payload.pack(doc,load(args.other)))
            else:
                from .contract import MAX_BYTES
                try:
                    with open(args.other,"rb") as stream: raw=stream.read(MAX_BYTES+1)
                except OSError as exc:raise InvalidContract("payload unreadable") from exc
                sys.stdout.buffer.write(canonical(payload.unpack(doc,raw))+b"\n")
            return 0
        if args.command=="qualification-template":
            print(json.dumps(qualification.template(args.target),sort_keys=True,indent=2));return 0
        if args.command=="qualification-assess":
            supplied={}
            for item in args.artifact:
                key,sep,path=item.partition("=")
                if not sep or not key or not path or key in supplied:
                    raise InvalidContract("qualification: expected unique artifact ID=PATH")
                supplied[key]=path
            result=qualification.assess(load(args.report),supplied)
            print(json.dumps(result,sort_keys=True))
            return 0 if result["status"]=="EVIDENCE_PRESENT_REVIEW_REQUIRED" else 2
        if args.command=="native-plan":
            print(json.dumps(native.plan(validate(load(args.contract)),args.member,args.profile),sort_keys=True));return 0
        if args.command.startswith("model-"):
            doc=validate(load(args.contract))
            if args.command=="model-plan":
                result=models.plan(doc,args.member,args.profile)
            else:
                p=load(args.plan)
                if args.command=="model-export":
                    print(models.export(doc,p),end="")
                    return 0
                try:
                    with open(args.artifact,"rb") as f:raw=f.read(65537)
                    if len(raw)>65536:raise InvalidContract("artifact exceeds size limit")
                    result=models.assert_exact_projection(doc,p,raw.decode("utf-8"))
                except (OSError,UnicodeError) as exc:raise InvalidContract("artifact unreadable") from exc
            print(json.dumps(result,sort_keys=True));return 0
        if args.command == "binding-catalog":
            result=binding_summary(include_remaining=args.remaining)
            print(json.dumps(result,sort_keys=True))
            return 2 if args.require_complete and result["completion"]!="COMPLETE" else 0
        if args.command.startswith("wire-"):
            doc = validate(load(args.contract))
            if args.command == "wire-plan":
                result = plan(doc,args.member,args.profile)
            else:
                p = load(args.plan)
                if args.command == "wire-encode":
                    print(encode(doc,p,args.value,event_id=args.event_id).hex())
                    return 0
                if args.command == "wire-decode":
                    if len(args.hex)>4096 or len(args.hex)%2 or any(c not in "0123456789abcdefABCDEF" for c in args.hex):
                        raise InvalidContract("wire: expected bounded hexadecimal octets")
                    result = decode(doc,p,bytes.fromhex(args.hex))
                else: result = openapi(doc,p)
            print(json.dumps(result,sort_keys=True))
            return 0
        if args.command == "composition":
            if len(args.contracts) > 128:
                raise InvalidContract("contracts: too many supplied contracts")
            result = validate_composition(load(args.composition), [load(p) for p in args.contracts])
            print(json.dumps(result, sort_keys=True))
            return 2 if result["unresolved"] else 0
        if args.command in ("inspect", "validate"):
            result = inspect(load(args.contract))
            print(json.dumps(result, sort_keys=True))
            return 2 if result["unadmitted_required_extensions"] else 0
        doc = validate(load(args.contract))
        if args.command == "normalize":
            sys.stdout.buffer.write(canonical(doc)+b"\n")
        elif args.command == "compare":
            print(json.dumps(compare(doc,load(args.other)),sort_keys=True))
        elif args.command == "binding":
            result = validate_binding(doc,load(args.other))
            print(json.dumps(result, sort_keys=True))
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
