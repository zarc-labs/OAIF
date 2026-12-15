"""Review-only revision-specific negotiation and envelope admission."""
import re
from dataclasses import dataclass
from conformance.observation import identifier
from conformance.envelope import CONTRACT, admit

REVISION = re.compile(r"(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})\.(0|[1-9][0-9]{0,4})")
DIGEST = re.compile(r"[a-f0-9]{64}")


def revision_key(value):
    if not isinstance(value, str) or not REVISION.fullmatch(value):
        return None
    result = tuple(map(int, value.split(".")))
    return result if all(x <= 65535 for x in result) else None


def tokens(value):
    return isinstance(value, list) and all(identifier(x) for x in value) and len(set(value)) == len(value)


def endpoint(value):
    if (not isinstance(value, dict) or set(value) != {"contract", "revisions"}
            or not isinstance(value["contract"], str) or not value["contract"]
            or not isinstance(value["revisions"], list) or not value["revisions"]):
        return None
    result = {}
    for row in value["revisions"]:
        if not isinstance(row, dict) or set(row) != {"revision", "digest", "representations", "offered", "required"}:
            return None
        key = revision_key(row["revision"])
        if (key is None or key in result or not isinstance(row["digest"], str)
                or not DIGEST.fullmatch(row["digest"])
                or not all(tokens(row[k]) for k in ("representations", "offered", "required"))
                or not row["representations"] or not set(row["required"]) <= set(row["offered"])):
            return None
        result[key] = row
    return result


@dataclass(frozen=True)
class Context:
    contract: str
    revision: str
    digest: str
    representation: str
    features: tuple


def negotiate(left, right, registry):
    l, r = endpoint(left), endpoint(right)
    if l is None or r is None:
        return "INVALID", None
    if left["contract"] != right["contract"]:
        return "CONTRACT", None
    contract = left["contract"]
    for key in sorted(l.keys() & r.keys(), reverse=True):
        a, b = l[key], r[key]
        pin = registry.get((contract, a["revision"]))
        if pin is None or a["digest"] != b["digest"] or a["digest"] != pin:
            continue
        representations = set(a["representations"]) & set(b["representations"])
        features = set(a["offered"]) & set(b["offered"])
        if representations and (set(a["required"]) | set(b["required"])) <= features:
            return "OK", Context(contract, a["revision"], pin, min(representations), tuple(sorted(features)))
    return "INCOMPATIBLE", None


def admit_record(context, record, registry):
    if not isinstance(context, Context) or registry.get((context.contract, context.revision)) != context.digest:
        return "INCOMPATIBLE"
    if (context.contract != CONTRACT or context.revision != "1.0.0"
            or context.representation != "parsed-json" or context.features):
        return "UNSUPPORTED"
    return "OK" if admit(record) else "INVALID"


def admit_encoded(context, raw, registry):
    """Review canonical representation admission; return no value on refusal."""
    from conformance.envelope_json import decode
    if not isinstance(context, Context) or registry.get((context.contract, context.revision)) != context.digest:
        return "INCOMPATIBLE", None
    if (context.contract != CONTRACT or context.revision != "1.0.0"
            or context.representation != "canonical-envelope-json" or context.features):
        return "UNSUPPORTED", None
    try:
        record = decode(raw)
    except ValueError:
        return "INVALID", None
    return "OK", record
