"""Generate offline representation SDK artifacts from a validated declaration."""
import keyword
import json
from pathlib import Path
from model import Contract, DIALECT_IDENTITY, ModelError, require, canonical, syntax_vocabulary


def python_sdk(contract: Contract):
    doc = contract.declaration()
    types = doc["types"]
    def ref(t):
        return {"uint32":"str","uint64":"str","int32":"str","int64":"str","rational":"str","bool":"bool"}.get(t, t)
    for t in types:
        require(not keyword.iskeyword(t) and t not in {"TypedDict","Literal","NotRequired","TypeAlias","Annotated","str","bool","list","dict","object","INTERACTIONS"}, "Python SDK incompatible identifier")
    lines = [f"# Generated from an OAIF {DIALECT_IDENTITY} contract; representation aliases, not runtime validation.",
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
    vocabulary = syntax_vocabulary()
    used = sorted({spec["syntax"] for spec in doc["types"].values()
                   if spec["form"] == "text" and "syntax" in spec})
    payload = {
        "alphabet_vocabulary": vocabulary["alphabet_vocabulary"],
        "classes": {name: {"parts": vocabulary["classes"][name]["parts"]} for name in used},
    }
    # Generated local descriptor and exact-value checker; no transport.
    return (f"// Generated OAIF {DIALECT_IDENTITY} declaration; no network or device binding.\n"
            "export const declaration = " + canonical(doc) + ";\n"
            "export const syntaxClasses = " + canonical(payload) + ";\n"
            "export function interaction(name) {\n"
            "  if (!Object.hasOwn(declaration.interactions, name)) throw new Error('unknown interaction');\n"
            "  return structuredClone(declaration.interactions[name]);\n"
            "}\n" + (Path(__file__).resolve().parent / "sdk-js-runtime.mjs").read_text(encoding="utf-8"))


def rust_sdk(contract: Contract):
    """Generate a dependency-free Rust representation module; validation remains external."""
    doc = contract.declaration()
    types = doc["types"]
    reserved = {
        "as", "break", "const", "continue", "crate", "else", "enum", "extern",
        "false", "fn", "for", "if", "impl", "in", "let", "loop", "match",
        "mod", "move", "mut", "pub", "ref", "return", "self", "Self", "static",
        "struct", "super", "trait", "true", "type", "unsafe", "use", "where",
        "while", "async", "await", "dyn", "abstract", "become", "box", "do",
        "final", "macro", "override", "priv", "typeof", "unsized", "virtual",
        "yield", "try",
    }
    for type_name, spec in types.items():
        require(type_name not in reserved | {"String", "Vec", "Option", "BTreeMap"},
                "Rust SDK incompatible type identifier")
        if spec["form"] == "struct":
            require(not (set(spec["fields"]) & reserved), "Rust SDK incompatible field identifier")
        if spec["form"] == "enum":
            require(not (set(spec["symbols"]) & reserved), "Rust SDK incompatible enum identifier")
        if spec["form"] == "choice":
            require(not (set(spec["alternatives"]) & reserved), "Rust SDK incompatible choice identifier")

    def ident(value):
        # Keep the declared spelling for wire metadata. Raw identifiers also
        # compile in earlier editions where gen is not a keyword.
        return "r#gen" if value == "gen" else value

    def ref(type_name):
        return {"uint32": "String", "uint64": "String", "int32": "String",
                "int64": "String", "rational": "String", "bool": "bool"}.get(type_name, ident(type_name))

    lines = [
        f"// Generated from an OAIF {DIALECT_IDENTITY} contract; representations only, no runtime or transport.",
        "#[allow(unused_imports)]",
        "use std::collections::BTreeMap;",
        "",
    ]
    done = set()

    def emit(type_name):
        if type_name in done or type_name not in types:
            return
        spec = types[type_name]
        form = spec["form"]
        if form in ("list", "array", "nullable", "map"):
            emit(spec["element"])
        elif form == "struct":
            for field in spec["fields"].values():
                emit(field["type"])
        elif form == "choice":
            for alternative in spec["alternatives"].values():
                emit(alternative)
        derives = "#[derive(Clone, Debug, PartialEq)]"
        if form == "struct":
            lines.extend((derives, f"pub struct {ident(type_name)} {{"))
            for field_name, field in spec["fields"].items():
                rust_type = ref(field["type"])
                if field["presence"] == "optional":
                    rust_type = f"Option<{rust_type}>"
                lines.append(f"    pub {ident(field_name)}: {rust_type},")
            lines.extend(("}", ""))
        elif form == "enum":
            lines.extend(("#[allow(non_camel_case_types)]", derives, f"pub enum {ident(type_name)} {{"))
            lines.extend(f"    {ident(symbol)}," for symbol in spec["symbols"])
            lines.extend(("}", ""))
        elif form == "choice":
            lines.extend(("#[allow(non_camel_case_types)]", derives, f"pub enum {ident(type_name)} {{"))
            lines.extend(f"    {ident(tag)}({ref(target)})," for tag, target in spec["alternatives"].items())
            lines.extend(("}", ""))
        elif form in ("list", "array"):
            lines.extend((f"pub type {ident(type_name)} = Vec<{ref(spec['element'])}>;", ""))
        elif form == "nullable":
            lines.extend((f"pub type {ident(type_name)} = Option<{ref(spec['element'])}>;", ""))
        elif form == "map":
            lines.extend((f"pub type {ident(type_name)} = BTreeMap<String, {ref(spec['element'])}>;", ""))
        else:
            lines.extend((f"pub type {ident(type_name)} = String;", ""))
        done.add(type_name)

    for type_name in sorted(types):
        emit(type_name)
    lines.append("pub const INTERACTIONS: &[(&str, &str, &str)] = &[")
    for name, interaction in doc["interactions"].items():
        value_type = interaction.get("value", interaction.get("sample", interaction.get("request", "")))
        lines.append(f"    ({name!r}, {interaction['interaction']!r}, {value_type!r}),".replace("'", "\""))
    lines.extend(("];", ""))
    return "\n".join(lines)
