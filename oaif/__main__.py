"""Candidate CLI: python -m oaif --help."""
import argparse
from typing import Any
import json
import sys
from .contract import InvalidContract, canonical, compare, digest, inspect, load, validate, validate_binding
from .value import validate_value
from .architecture import coverage as architecture_coverage
from .architecture import review as review_deployment
from .composition import pinned_contract_limit, validate_composition
from .wire import plan, encode, decode, openapi, PAYLOAD_MAX_OCTETS
from .catalog import native_plan, summary as binding_summary
from . import (artifacts, baseline, digest_index, interop, models, payload,
                qualification, register)
from . import __version__

# Native plan creation is declarative. It does not import the source-only verification lane,
# discover a provider, install a vendor SDK or execute a technology adapter.

def safe_text(v: object) -> str:
    # Escape markup; the card can be rendered by a Markdown application.
    return str(v).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("|","&#124;").replace("\n"," ")

def card(doc: dict[str, Any]) -> None:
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

def build_parser() -> tuple[argparse.ArgumentParser, argparse._SubParsersAction]:
    # The single place a subcommand is registered; tests/test_cli_surface.py derives the
    # expected surface from the modules and requires a branch for every registered command.
    parser = argparse.ArgumentParser(description=f"OAIF {__version__} candidate authoring checker", epilog="", formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("validate","inspect","normalize","card","compare","binding","value"):
        p = sub.add_parser(cmd)
        p.add_argument("contract")
        if cmd in ("compare","binding","value"): p.add_argument("other")
    p = sub.add_parser("composition")
    p.add_argument("composition")
    p.add_argument("contracts", nargs="+")
    # The flow model arrives beside the composition because schemas/composition.schema.json closes
    # the composition document; validate_composition reports its absence, so the flag is optional.
    p.add_argument("--flow-model", help="member-level flow model reviewed beside the composition")
    p = sub.add_parser("architecture-review")
    p.add_argument("deployment")
    p.add_argument("contracts", nargs="*")
    sub.add_parser("architecture-coverage")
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
    p.add_argument("--verdict-run",type=int,required=True,help="hosted run id of the last settled consolidated verdict")
    p.add_argument("--verdict-tests",type=int,required=True,help="test count read from that run's own job log")
    p.add_argument("--verdict-revision",required=True,help="40-hex commit that run checked out (its head_sha)")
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
    p=sub.add_parser("qualification-assess");p.add_argument("--binding-set",action="store_true");p.add_argument("report");p.add_argument("--artifact",action="append",default=[])
    for cmd in ("payload-pack","payload-unpack"):
        p=sub.add_parser(cmd);p.add_argument("contract");p.add_argument("other")
    p=sub.add_parser("offer");p.add_argument("offer");p.add_argument("contract");p.add_argument("--as-of")
    p=sub.add_parser("requirement");p.add_argument("requirement");p.add_argument("contract")
    p=sub.add_parser("match");p.add_argument("requirement");p.add_argument("contract")
    p.add_argument("offers",nargs="+");p.add_argument("--binding",action="append",default=[])
    p.add_argument("--as-of",required=True);p.add_argument("--require-match",action="store_true")
    p=sub.add_parser("review-value");p.add_argument("document")
    p=sub.add_parser("review-payload");p.add_argument("envelope");p.add_argument("contract",nargs="?")
    p=sub.add_parser("digest-index");p.add_argument("--out");p.add_argument("--summary",action="store_true")
    p=sub.add_parser("digest-index-verify");p.add_argument("record")
    p=sub.add_parser("digest-index-pins");p.add_argument("record")
    p=sub.add_parser("register-summary")
    p.add_argument("--domain"); p.add_argument("--status")
    p.add_argument("--json",action="store_true",help="dump the whole machine-readable register")
    p.add_argument("--all",action="store_true",help="also list rows already reported complete")
    sub.add_parser("register-verify")
    sub.add_parser("register-build")
    parser.epilog = _scope_epilog(sub.choices); return parser, sub  # the F-5 split, read from this parser's own registration


def index_entries(record: dict[str, Any]) -> dict[str, Any]:
    # The projected fields every digest index entry carries. Guarding here keeps the
    # projection commands refusing a foreign document without a traceback, which is the
    # behaviour specification/engineering-guide.md promises for invalid input.
    entries = record.get("artifacts")
    fields = {"uri","version","sha256","size","media_type","canonical_sha256"}
    if not isinstance(entries, dict) or any(
        not isinstance(entry, dict) or not fields <= set(entry) for entry in entries.values()
    ):
        raise InvalidContract("digest-index: expected a record this tool emitted")
    return entries

def _run_interop_review(args: argparse.Namespace) -> int:
    """The offer / requirement / match commands: read the caller's records, print the review."""
    doc=validate(load(args.contract))
    if args.command=="offer":
        result=interop.validate_offer(load(args.offer),doc,as_of=args.as_of)
        print(json.dumps(result,sort_keys=True));return 0
    if args.command=="requirement":
        print(json.dumps(interop.validate_requirement(load(args.requirement),doc),sort_keys=True));return 0
    result=interop.match_offers(load(args.requirement),[load(p) for p in args.offers],doc,
                                [load(p) for p in args.binding],args.as_of)
    print(json.dumps(result,sort_keys=True))
    return 0 if result["matched"] or not args.require_match else 2

def _run_review_artifact(args: argparse.Namespace) -> int:
    """The review-value / review-payload commands: structural intake of a review record."""
    if args.command=="review-value":
        print(json.dumps(artifacts.validate_review_value(load(args.document)),sort_keys=True));return 0
    doc=validate(load(args.contract)) if args.contract else None
    print(json.dumps(artifacts.validate_review_payload(load(args.envelope),doc),sort_keys=True));return 0

def _run_digest_index(args: argparse.Namespace) -> int:
    """The digest-index group: build the index, verify a record against the freeze, or project it."""
    if args.command=="digest-index":
        record=digest_index.build()
        if args.out:
            print(json.dumps({"status":"INDEX_WRITTEN","path":args.out,
                              "bytes":digest_index.write(record,args.out),
                              "index_sha256":record["index_sha256"],
                              "coverage":digest_index.summary(record)},sort_keys=True));return 0
        if args.summary:
            print(json.dumps(digest_index.summary(record),sort_keys=True));return 0
        print(json.dumps(record,sort_keys=True,indent=2));return 0
    record=load(args.record)
    if args.command=="digest-index-verify":
        result=digest_index.verify(record)
        agreement=digest_index.baseline_agreement(record)
        print(json.dumps({**result,"freeze_agreement":agreement},sort_keys=True))
        return 0 if result["status"]=="MATCH" and agreement["status"]=="AGREE" else 2
    index_entries(record)
    print(json.dumps({"pins":digest_index.artifact_pins(record),
                      "catalog_sha256":digest_index.catalog_sha256(record),
                      "qualification_artifacts":digest_index.qualification_artifacts(record)},sort_keys=True));return 0

def _run_payload(args: argparse.Namespace) -> int:
    """The payload group: pack a value into the envelope, or unpack one and print it canonically."""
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

def _run_qualification_assess(args: argparse.Namespace) -> int:
    """Assess a qualification report against the artifact set the reviewer supplied on the command line."""
    supplied={}
    for item in args.artifact:
        key,sep,path=item.partition("=")
        if not sep or not key or not path or key in supplied:
            raise InvalidContract("qualification: expected unique artifact ID=PATH")
        supplied[key]=path
    result=_assess_reports(args,supplied)
    print(json.dumps(result,sort_keys=True))
    return 0 if result["status"]=="EVIDENCE_PRESENT_REVIEW_REQUIRED" else 2

def _run_model(args: argparse.Namespace) -> int:
    """The model group: plan a projection, export it, or assert an artifact is exactly it."""
    doc=validate(load(args.contract))
    if args.command=="model-plan":
        result=models.plan(doc,args.member,args.profile)
    else:
        p=load(args.plan)
        if args.command=="model-export":
            print(models.export(doc,p),end="")
            return 0
        try:
            with open(args.artifact,"rb") as f:
                raw=f.read(models.MAX_PROJECTION_BYTES+1)
            if len(raw)>models.MAX_PROJECTION_BYTES:
                raise InvalidContract("artifact exceeds the native projection bound")
            result=models.assert_exact_projection(doc,p,raw.decode("utf-8"))
        except (OSError,UnicodeError) as exc:raise InvalidContract("artifact unreadable") from exc
    print(json.dumps(result,sort_keys=True));return 0

def _run_wire(args: argparse.Namespace) -> int:
    """The wire group: plan a slice, encode a value, decode an octet string, or emit the OpenAPI view."""
    doc = validate(load(args.contract))
    if args.command == "wire-plan":
        result = plan(doc,args.member,args.profile)
    else:
        p = load(args.plan)
        if args.command == "wire-encode":
            print(encode(doc,p,args.value,event_id=args.event_id).hex())
            return 0
        if args.command == "wire-decode":
            # The accepted length is twice the payload bound the wire plan reads from
            # wire-plan.schema.json, because each octet arrives as two hexadecimal
            # characters. Restating the figure here would drift from the schema it bounds.
            if len(args.hex)>2*PAYLOAD_MAX_OCTETS or len(args.hex)%2 or any(c not in "0123456789abcdefABCDEF" for c in args.hex):
                raise InvalidContract("wire: expected bounded hexadecimal octets")
            result = decode(doc,p,bytes.fromhex(args.hex))
        else: result = openapi(doc,p)
    print(json.dumps(result,sort_keys=True))
    return 0

def _run_register_summary(args: argparse.Namespace) -> int:
    record = register.build()
    if args.json:
        sys.stdout.write(register.serialise(record).decode("utf-8"))
        return 0
    counts = record["counts"]
    lines = register.summary(record, args.domain, args.status, not args.all)
    print(f"OAIF {__version__} completion register: {counts['total']} records, "
          f"{counts['implemented']} implemented, {counts['integrated']} integrated, "
          f"{counts['software_verified']} software verified, "
          f"{counts['remaining']} remaining, "
          f"{counts['rows_with_blockers']} naming an external blocker.")
    print("\n".join(lines))
    print(f"\n{len(lines)} of {counts['total']} rows listed"
          + ("" if args.all else " (complete rows omitted; --all lists every row)"))
    return 0

def _run_register_build() -> int:
    counts = register.write()["counts"]
    print(json.dumps({"status": "REGISTER_WRITTEN", "records": counts["total"],
                      "gate_ready": counts["gate_ready"],
                      "register": register.RECORD_DOC,
                      "dashboard": register.DASHBOARD_DOC,
                      "plan": register.PLAN_DOC}, sort_keys=True))
    return 0

def _run_composition(args: argparse.Namespace) -> int:
    if len(args.contracts) > pinned_contract_limit():
        raise InvalidContract("contracts: too many supplied contracts")
    result = validate_composition(load(args.composition), [load(p) for p in args.contracts],
                                  load(args.flow_model) if args.flow_model else None)
    print(json.dumps(result, sort_keys=True))
    return 2 if result["unresolved"] else 0

def _run_architecture_review(args: argparse.Namespace) -> int:
    if len(args.contracts) > pinned_contract_limit():
        raise InvalidContract("contracts: too many supplied contracts")
    pool = {digest(document): document for document in (load(path) for path in args.contracts)}
    print(json.dumps(review_deployment(load(args.deployment), pool), sort_keys=True))
    return 0

def _run_inspect(args: argparse.Namespace) -> int:
    """Validate a declaration or inspect a compatibility record."""
    return _validate_or_inspect(args)


def main(argv: list[str] | None = None) -> int:
    # ``argv`` is the argument list without the program name, and defaults to the process's own.
    # The suite drives this function in process, and reading only ``sys.argv`` left it no way to
    # say which command it meant except by rebinding a process global that every later test in the
    # same interpreter shares; a leaked binding would be measured as a CLI argument.
    #
    # This function is the dispatcher and nothing else: every comparison against ``args.command``
    # lives here, because tests/test_cli_surface.py derives the handled command set from this
    # source unit and a branch moved into a handler would silently un-register a command. What a
    # command does lives in the named ``_run_*`` handler beside it.
    parser = build_parser()[0]
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        if args.command == "baseline-verify":
            print(json.dumps(baseline.verify(), sort_keys=True));return 0
        if args.command == "baseline-build":
            print(json.dumps(baseline.write(args.verdict_run,args.verdict_tests,args.verdict_revision,args.revision,args.out),sort_keys=True));return 0
        if args.command == "register-summary":
            return _run_register_summary(args)
        if args.command == "register-verify":
            print(json.dumps(register.verify()["counts"], sort_keys=True))
            return 0
        if args.command == "register-build":
            return _run_register_build()
        if args.command in ("offer","requirement","match"):
            return _run_interop_review(args)
        if args.command in ("review-value","review-payload"):
            return _run_review_artifact(args)
        if args.command.startswith("digest-index"):
            return _run_digest_index(args)
        if args.command.startswith("payload-"):
            return _run_payload(args)
        if args.command=="qualification-template":
            print(json.dumps(qualification.template(args.target),sort_keys=True,indent=2));return 0
        if args.command=="qualification-assess":
            return _run_qualification_assess(args)
        if args.command=="native-plan":
            print(json.dumps(native_plan(validate(load(args.contract)),args.member,args.profile),sort_keys=True));return 0
        if args.command.startswith("model-"):
            return _run_model(args)
        if args.command == "binding-catalog":
            result=binding_summary(include_remaining=args.remaining)
            print(json.dumps(result,sort_keys=True))
            return 2 if args.require_complete and result["completion"]!="COMPLETE" else 0
        if args.command.startswith("wire-"):
            return _run_wire(args)
        if args.command == "composition":
            return _run_composition(args)
        if args.command == "architecture-review":
            return _run_architecture_review(args)
        if args.command == "architecture-coverage":
            print(json.dumps(architecture_coverage(), sort_keys=True))
            return 0
        if args.command in ("inspect", "validate"):
            return _run_inspect(args)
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
        elif args.command == "card":
            card(doc)
        else:
            # Unreachable while every registered command has a branch above; kept so a new
            # registration without a handler fails visibly instead of printing a card.
            raise InvalidContract(f"internal: no handler registered for {args.command}")
        return 0
    except InvalidContract as exc:
        print(f"OAIF validation refused: {exc}",file=sys.stderr)
        return 2
    except OSError as exc:
        # Every path the CLI touches is caller-supplied, so a missing input, an unwritable --out
        # and a closed stdout (a pipe ending in `head`) are all reachable here. They are refusals,
        # not defects: a traceback would bury the reason under interpreter frames.
        print(f"OAIF I/O refused: {exc}",file=sys.stderr)
        return 2

# The whole self-record group, named command by command. Every registered command not listed here is
# specification surface. A command belongs here when its subject is a record this repository keeps
# about itself rather than a document the caller brings to be checked: the freeze manifest reader and
# writer, the completion register trio, the binding target catalog summary together with the
# qualification pair that bind every report to that catalog's digest, the architecture-coverage census
# of what OAIF has described, and the digest index over OAIF's own normative artifacts.
#
# Owner decision F-5 of 2026-12-22 kept all of them in this parser and settled the question by naming
# the split instead of moving files, because a command that maintains this repository's own gates is
# still a command an engineer of this repository runs. Nothing here is a specification obligation:
# no group member is part of the surface a consumer implements against, and none of their verdicts
# qualifies, approves or certifies an implementation outside this repository.
# specification/engineering-guide.md states the same split, group by group, with the reason.
#
# These two declarations sit after main() rather than above build_parser because five committed
# records cite this file by line number (:6, :13, :67, :158, :306, the last of them content-pinned in
# tests/test_architecture_inventory.py), and inserting ahead of them would rot those citations.
SELF_RECORD_COMMANDS = ("architecture-coverage", "baseline-build", "baseline-verify",
                        "binding-catalog", "digest-index", "digest-index-pins",
                        "digest-index-verify", "qualification-assess", "qualification-template",
                        "register-build", "register-summary", "register-verify")

def _scope_epilog(choices: dict[str, Any]) -> str:
    """The two-surface statement --help prints, counted from this parser's own registrations."""
    self_record = sorted(set(choices) & set(SELF_RECORD_COMMANDS))
    spec = sorted(set(choices) - set(SELF_RECORD_COMMANDS))
    unknown = sorted(set(SELF_RECORD_COMMANDS) - set(choices))
    if unknown:
        raise SystemExit(f"oaif: SELF_RECORD_COMMANDS names {unknown}, which this parser registers not")
    return (f"\nTwo surfaces share this parser ({len(choices)} commands). Neither is hidden here;\n"
            "both are named, so a reader can tell which side of the line a result came from.\n"
            f"\nSpecification surface -- {len(spec)} commands. Each resolves a document the caller\n"
            "brings (a contract, binding, review value, offer, requirement, composition, deployment,\n"
            "plan, projection, envelope or report) against the specification. A consumer implementing\n"
            "OAIF works in this group:\n  " + ", ".join(spec)
            + f"\n\nSelf-record and gate bookkeeping -- {len(self_record)} commands. Each reads or writes a\n"
            "record this repository maintains about itself: the freeze manifest, the completion\n"
            "register trio, the binding target catalog and the qualification pair bound to its digest,\n"
            "the architecture-coverage table, and the digest index over OAIF's own normative artifacts.\n"
            "This group is NOT part of the specification surface a consumer implements against, and\n"
            "nothing it prints qualifies, approves or certifies any implementation outside this\n"
            "repository:\n  " + ", ".join(self_record)
            + "\n\nspecification/engineering-guide.md states the same split with the reason per group.")

def _assess_reports(args: argparse.Namespace, supplied: dict[str, str]) -> dict[str, Any]:
    document = load(args.report)
    if not args.binding_set:
        return qualification.assess(document, supplied)
    if set(document) != {"targets", "contract_sha256", "reports"}:
        raise InvalidContract("qualification: expected targets, contract_sha256 and reports")
    targets, pin, reports = document["targets"], document["contract_sha256"], document["reports"]
    if not (isinstance(targets, list) and all(isinstance(t, str) for t in targets)
            and isinstance(pin, str) and isinstance(reports, dict)
            and all(isinstance(report, dict) for report in reports.values())):
        raise InvalidContract("qualification: invalid binding set")
    grouped: dict[str, dict[str, str]] = {}
    for key, path in supplied.items():
        target, separator, identifier = key.partition(":")
        if not separator or not target or not identifier:
            raise InvalidContract("qualification: expected TARGET:ID=PATH for a binding set")
        grouped.setdefault(target, {})[identifier] = path
    return qualification.assess_binding_set(targets, pin, reports, grouped)


def _validate_or_inspect(args: argparse.Namespace) -> int:
    document = load(args.contract)
    if args.command == "validate":
        from importlib import import_module
        dialect = import_module("collection.dialect4.model")
        if document.get("format") == dialect.FORMAT:
            try:
                print(dialect.canonical(dialect.Contract(document).declaration()))
            except dialect.ModelError as exc:
                raise InvalidContract(str(exc)) from exc
            return 0
    result = inspect(document)
    print(json.dumps(result, sort_keys=True))
    return 2 if result["unadmitted_required_extensions"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
