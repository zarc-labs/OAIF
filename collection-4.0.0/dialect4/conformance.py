"""Deterministic portable JSON-lines value corpus for OAIF 4.0.0 declarations."""
from __future__ import annotations

import copy
import json

from model import Contract, ModelError, canonical

CORPUS_FORMAT = "oaif.conformance-corpus/4.0.0"


def sample(contract: Contract, type_name: str):
    doc = contract.declaration()
    if type_name in ("uint32", "uint64", "int32", "int64", "rational"):
        return "0"
    if type_name == "bool":
        return True
    spec = doc["types"][type_name]
    form = spec["form"]
    if form == "text":
        if "min_chars" not in spec and "max_chars" not in spec:
            return ("sample" + "x" * max(0, spec.get("min_length", 0) - 6))[:spec["limit"]]
        # Construct a witness in the intersection of scalar-count and byte-count bounds.
        minimum_bytes = spec.get("min_length", 0)
        count = max(spec.get("min_chars", 0), (minimum_bytes + 3) // 4)
        extra = max(0, minimum_bytes - count)
        full, remainder = divmod(extra, 3)
        return "\U0001f600" * full + ("x\u00e9\u20ac"[remainder] if remainder else "") + "x" * (count - full - bool(remainder))
    if form == "octets":
        return "00"
    if form == "number":
        return spec["bounds"][0]
    if form == "enum":
        return next(iter(spec["symbols"]))
    if form == "list":
        return [sample(contract, spec["element"]) for _ in range(max(1, spec.get("min_length", 0)))]
    if form == "array":
        return [sample(contract, spec["element"])] * spec["length"]
    if form == "nullable":
        return None
    if form == "map":
        return {"sample"[:spec["key_limit"]]: sample(contract, spec["element"])}
    if form == "struct":
        return {name: sample(contract, field["type"])
                for name, field in spec["fields"].items()
                if field["presence"] == "required"}
    if form == "choice":
        tag, target = next(iter(spec["alternatives"].items()))
        return {"tag": tag, "value": sample(contract, target)}
    raise ModelError("unsupported corpus type")


def invalid(contract: Contract, type_name: str, valid):
    if type_name == "bool":
        return "true"
    if type_name in ("uint32", "uint64", "int32", "int64", "rational"):
        return 0
    spec = contract.declaration()["types"][type_name]
    form = spec["form"]
    if form == "struct":
        result = copy.deepcopy(valid)
        result["__unknown__"] = True
        return result
    if form == "choice":
        return {"tag": "__unknown__", "value": {}}
    if form == "enum":
        return "__unknown__"
    if form in ("list", "array", "map"):
        return "wrong-container"
    if form == "nullable":
        return {"__invalid__": True}
    if form == "text":
        return "x" * (spec["limit"] + 1)
    if form == "octets":
        return "0"
    if form == "number":
        return "not-a-number"
    return {"__invalid__": True}


def roles(interaction):
    type_names = []
    kind = interaction["interaction"]
    if kind in ("observation", "notification", "sample_series"):
        type_names.append(("value", interaction.get("value", interaction.get("sample"))))
    elif kind == "calculation":
        type_names.extend((("request", interaction["request"]), ("result", interaction["result"])))
    elif kind == "local_action":
        type_names.extend((("goal", interaction["goal"]), ("feedback", interaction["feedback"]),
                           ("result", interaction["result"])))
    else:
        raise ModelError(f"unsupported corpus interaction: {kind}")
    type_names.extend((f"error:{name}", target) for name, target in interaction.get("errors", {}).items())
    return dict(type_names)


def cases(contract: Contract):
    doc = contract.declaration()
    result = []
    for name, interaction in doc["interactions"].items():
        for role, type_name in roles(interaction).items():
            value = sample(contract, type_name)
            contract.value(type_name, value)
            result.append({"format": CORPUS_FORMAT, "contract": doc["identity"],
                           "interaction": name, "role": role, "type": type_name,
                           "expected": "accept", "value": value})
            bad = invalid(contract, type_name, value)
            try:
                contract.value(type_name, bad)
            except ModelError as error:
                result.append({"format": CORPUS_FORMAT, "contract": doc["identity"],
                               "interaction": name, "role": role, "type": type_name,
                               "expected": "reject", "value": bad, "error": str(error)})
            else:
                raise ModelError(f"corpus negative accepted: {name}/{role}")
    return result


def corpus(contract: Contract):
    return "".join(canonical(case) + "\n" for case in cases(contract))


def verify(contract: Contract, text: str):
    doc = contract.declaration()
    expected_identity = doc["identity"]
    count = 0
    for line in text.splitlines():
        case = json.loads(line)
        if case.get("format") != CORPUS_FORMAT or case.get("contract") != expected_identity:
            raise ModelError("wrong corpus identity")
        interaction = doc["interactions"].get(case.get("interaction"))
        if interaction is None or roles(interaction).get(case.get("role")) != case.get("type"):
            raise ModelError("wrong corpus interaction role")
        if case.get("expected") not in ("accept", "reject"):
            raise ModelError("unknown corpus verdict")
        accepted = True
        try:
            contract.value(case["type"], case["value"])
        except ModelError:
            accepted = False
        if accepted != (case.get("expected") == "accept"):
            raise ModelError("corpus verdict mismatch")
        count += 1
    if not count:
        raise ModelError("empty corpus")
    return count
