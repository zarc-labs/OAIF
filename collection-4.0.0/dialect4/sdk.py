"""Generate Python and ECMAScript offline SDK artifacts from a validated declaration."""
import keyword
import json
from pathlib import Path
from model import Contract, ModelError, require, canonical


def python_sdk(contract: Contract):
    doc = contract.declaration()
    types = doc["types"]
    def ref(t):
        return {"uint32":"str","uint64":"str","int32":"str","int64":"str","rational":"str","bool":"bool"}.get(t, t)
    for t in types:
        require(not keyword.iskeyword(t) and t not in {"TypedDict","Literal","NotRequired","TypeAlias","Annotated","str","bool","list","dict","object"}, "Python SDK incompatible identifier")
    lines = ["# Generated from an OAIF 4.0.0 contract; representation aliases, not runtime validation.",
             "from __future__ import annotations",
             "from typing import TypedDict, Literal, NotRequired, TypeAlias", ""]
    done = set()
    def emit(t):
        if t in done or t not in types:
            return
        d = types[t]
        f = d["form"]
        if f in ("list","array","nullable","map"):
            emit(d["element"])
        if f == "struct":
            for item in d["fields"].values():
                emit(item["type"])
        if f == "choice":
            for item in d["alternatives"].values():
                emit(item)
        if f == "struct":
            entries = []
            for k, item in d["fields"].items():
                typ = ref(item["type"])
                if item["presence"] == "optional":
                    typ = f"NotRequired[{typ}]"
                entries.append(f"{k!r}: {typ}")
            lines.append(f"{t} = TypedDict({t!r}, {{{', '.join(entries)}}})")
        elif f in ("list","array"):
            lines.append(f"{t}: TypeAlias = list[{ref(d['element'])}]")
        elif f == "nullable":
            lines.append(f"{t}: TypeAlias = {ref(d['element'])} | None")
        elif f == "map":
            lines.append(f"{t}: TypeAlias = dict[str, {ref(d['element'])}]")
        elif f == "enum":
            lines.append(f"{t}: TypeAlias = Literal[{', '.join(repr(k) for k in d['symbols'])}]")
        elif f == "choice":
            lines.append(f"{t}: TypeAlias = dict[str, object]  # tagged choice; verify with Contract.value")
        else:
            lines.append(f"{t}: TypeAlias = str")
        done.add(t)
    for t in sorted(types):
        emit(t)
    lines += ["", "INTERACTIONS = " + repr(doc["interactions"]), ""]
    return "\n".join(lines)


def javascript_sdk(contract: Contract):
    doc = contract.declaration()
    # Generated local descriptor and exact-value checker; no transport.
    return ("// Generated OAIF 4.0.0 declaration; no network or device binding.\n"
            "export const declaration = " + canonical(doc) + ";\n"
            "export function interaction(name) {\n"
            "  if (!Object.hasOwn(declaration.interactions, name)) throw new Error('unknown interaction');\n"
            "  return structuredClone(declaration.interactions[name]);\n"
            "}\n" + (Path(__file__).resolve().parent / "sdk-js-runtime.mjs").read_text(encoding="utf-8"))
