"""Deterministic portable JSON-lines value corpus for OAIF 4.0.0 declarations."""
from __future__ import annotations

import copy
import hashlib

from model import (Contract, ModelError, canonical, parse_json, record_format, require, syntax_alphabet, syntax_outside_alphabet,
                   syntax_sample, syntax_vocabulary)

CORPUS_FORMAT = record_format("conformance-corpus")


def _base_encode(index, alphabet, length):
    base = len(alphabet)
    digits = []
    value = index
    while value:
        digits.append(alphabet[value % base])
        value //= base
    digits.append(alphabet[0] * (length - len(digits)))
    text = "".join(reversed(digits))
    if len(text) > length:
        raise ModelError("syntax witness cannot encode the index")
    return text


def _vary_syntax(class_name, index):
    """A distinct conforming witness, derived deterministically from the class shape."""
    parts = syntax_vocabulary()["classes"][class_name]["parts"]
    variable = [i for i, part in enumerate(parts) if "alphabet" in part or "segmented" in part]
    if not variable:
        raise ModelError("a fully literal class admits only one witness")
    target = variable[-1]
    width = len(str(index)) + 1
    out = []
    for position, part in enumerate(parts):
        if "literal" in part:
            out.append(part["literal"])
        elif position == target and "alphabet" in part:
            alphabet = syntax_alphabet(part["alphabet"])
            length = max(part["min"], min(part["max"], width))
            out.append(_base_encode(index, alphabet, length))
        elif position == target:
            spec = part["segmented"]
            length = max(spec["min"], min(spec["max"], width))
            segments = [syntax_alphabet(spec["alphabet"])[0] * spec["min"]] * spec["count_min"]
            segments[-1] = _base_encode(index, syntax_alphabet(spec["alphabet"]), length)
            out.append(spec["separator"].join(segments))
        elif "alphabet" in part:
            out.append(syntax_alphabet(part["alphabet"])[0] * part["min"])
        else:
            spec = part["segmented"]
            out.append(spec["separator"].join(
                syntax_alphabet(spec["alphabet"])[0] * spec["min"] for _ in range(spec["count_min"])))
    return "".join(out)


def _unique_elements(contract, type_name, count):
    """Distinct witnesses for a unique collection; booleans have exactly two values."""
    if count == 0:
        return []
    if type_name == "bool":
        require(count <= 2, "unique boolean list requires more than two distinct values")
        return [True, False][:count]
    if type_name in ("uint32", "uint64", "int32", "int64", "rational"):
        require(count == 1, "automatic distinct witnesses for this primitive are not implemented")
        return [sample(contract, type_name)]
    spec = contract.declaration()["types"][type_name]
    if spec["form"] == "enum":
        symbols = list(spec["symbols"])
        if count > len(symbols):
            raise ModelError("unique collection needs more distinct enum symbols than declared")
        return symbols[:count]
    if spec["form"] != "text":
        require(count == 1, "automatic distinct witnesses for this type are not implemented")
        return [sample(contract, type_name)]
    values = []
    for index in range(count):
        if "syntax" in spec:
            values.append(_vary_syntax(spec["syntax"], index))
        else:
            candidate = ("sample" + "x" * max(0, spec.get("min_length", 0) - 6))[:spec["limit"]] + str(index)
            try:
                contract.value(type_name, candidate)
            except ModelError:
                if count == 1:
                    candidate = sample(contract, type_name)
                else:
                    # Preserve the measured existing witnesses; short bounded text can
                    # instead carry a padded decimal index when its declared bounds allow it.
                    width = max(len(str(count - 1)), spec.get("min_length", 0), spec.get("min_chars", 0))
                    candidate = str(index).zfill(width)
            contract.value(type_name, candidate)
            values.append(candidate)
    return values


def sample(contract: Contract, type_name: str):
    doc = contract.declaration()
    if type_name in ("uint32", "uint64", "int32", "int64", "rational"):
        return "0"
    if type_name == "bool":
        return True
    spec = doc["types"][type_name]
    form = spec["form"]
    if form == "text":
        if "syntax" in spec:
            return syntax_sample(spec["syntax"])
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
        count = max(1, spec.get("min_length", 0))
        if spec.get("unique"):
            return _unique_elements(contract, spec["element"], count)
        return [sample(contract, spec["element"]) for _ in range(count)]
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
    if form == "list" and spec.get("unique"):
        if spec["limit"] == 1:
            return [valid[0], valid[0]]
        try:
            values = _unique_elements(contract, spec["element"], max(2, spec.get("min_length", 0)))
        except ModelError:
            # A duplicate is a valid negative probe even if generation of distinct
            # witnesses is not implemented for this declared element type.
            values = valid if len(valid) >= 2 else [valid[0], valid[0]]
        return values[:-1] + [values[0]]
    if form in ("list", "array", "map"):
        return "wrong-container"
    if form == "nullable":
        # The former arbitrary object can itself be a valid map/struct value.
        element = spec["element"]
        return invalid(contract, element, sample(contract, element))
    if form == "text":
        if "syntax" in spec:
            return syntax_outside_alphabet(spec["syntax"]) * max(1, spec.get("min_chars", 0), spec.get("min_length", 0))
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
    identity = {"format": CORPUS_FORMAT, "contract": doc["identity"], "revision": doc["revision"],
                "declaration_sha256": hashlib.sha256(canonical(doc).encode("utf-8")).hexdigest()}
    result = []
    for name, interaction in doc["interactions"].items():
        for role, type_name in roles(interaction).items():
            value = sample(contract, type_name)
            contract.value(type_name, value)
            result.append({**identity, "interaction": name, "role": role, "type": type_name,
                           "expected": "accept", "value": value})
            bad = invalid(contract, type_name, value)
            try:
                contract.value(type_name, bad)
            except ModelError as error:
                result.append({**identity, "interaction": name, "role": role, "type": type_name,
                               "expected": "reject", "value": bad, "error": str(error)})
            else:
                raise ModelError(f"corpus negative accepted: {name}/{role}")
    return result


def corpus(contract: Contract):
    return "".join(canonical(case) + "\n" for case in cases(contract))


def verify(contract: Contract, text: str):
    doc = contract.declaration()
    expected = {(name, role, t, verdict)
                for name, interaction in doc["interactions"].items()
                for role, t in roles(interaction).items()
                for verdict in ("accept", "reject")}
    identity = {"format": CORPUS_FORMAT, "contract": doc["identity"], "revision": doc["revision"],
                "declaration_sha256": hashlib.sha256(canonical(doc).encode("utf-8")).hexdigest()}
    fields = set(identity) | {"interaction", "role", "type", "expected", "value"}
    require(isinstance(text, str) and text.endswith("\n"), "corpus must contain complete LF-terminated records")
    seen = set()
    # Split on LF only: valid JSON strings can contain other Unicode line separators.
    for line in text[:-1].split("\n"):
        case = parse_json(line)
        require(type(case) is dict, "corpus case must be an object")
        require(all(case.get(key) == value for key, value in identity.items()), "wrong corpus identity or declaration digest")
        verdict = case.get("expected")
        require(verdict in ("accept", "reject"), "unknown corpus verdict")
        require(set(case) == fields | ({"error"} if verdict == "reject" else set()), "wrong corpus case fields")
        if verdict == "reject":
            require(isinstance(case["error"], str) and bool(case["error"]), "missing rejection diagnostic")
        role = tuple(case.get(k) for k in ("interaction", "role", "type", "expected"))
        require(all(isinstance(x, str) for x in role) and role in expected, "wrong corpus interaction role")
        require(role not in seen, "duplicate corpus case")
        seen.add(role)
        accepted = True
        try:
            contract.value(case["type"], case["value"])
        except ModelError:
            accepted = False
        require(accepted == (verdict == "accept"), "corpus verdict mismatch")
    require(seen == expected, "incomplete corpus coverage")
    return len(seen)
