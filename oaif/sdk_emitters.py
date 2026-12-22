"""Per-language source emitters for `python -m oaif.sdk build`.

Split from oaif/sdk.py, which owns the contract reading, the mapping tables and the manifest. This
module owns syntax only: given the shape oaif/sdk.py resolved from one contract, it writes the text
of that language's tree.

Two products come out of it.

**oaif_contract.<ext>** -- the declared surface. Emitted for every target whose dialect below carries
declaration forms: the contract identity, each named type, each declared bound. A target whose syntax
the table does not carry emits no declaration file, and the manifest says so rather than substituting
a placeholder.

**oaif_roundtrip.<ext>** -- the byte proof. Emitted only for the targets whose toolchain this host was
measured to have, because an unrun program is a claim nobody checked. It builds the published review
value through the declarations, renders the canonical `oaif.value/4.0.0` document, reads the rendered
bytes back into a record, compares them field by field, applies each declared bound, shows a
violation being refused, and prints the rendered bytes as hexadecimal on one line:

    OAIFSDK <slug> <hex> <octets>

tests/test_sdk.py runs the line and requires the hexadecimal to decode to the bytes whose sha256
manifest.json pinned from `oaif.contract.canonical`, so a generated SDK that disagrees with the
reference checker about this contract fails the suite rather than passing a build.

Review value nodes are the four the carrier set admits for this shape -- a string, null, an array of
strings, an object of strings, and a tag/value pair -- so no target reproduces a decimal renderer here,
and a node outside that class is refused by oaif/sdk.py rather than approximated.
"""
from __future__ import annotations

from . import GRAMMAR_IDENTITY
from .sdk import CARRIERS, _check_literal, _decl_lines, _header, _identity, fail


def _lit(node, quote='"', null="null") -> str:
    """A normalised node as an escape-free literal. The carrier check already refused escapes."""
    if node is None:
        return null
    if isinstance(node, str):
        return quote + _check_literal(node, "literal") + quote
    if isinstance(node, list):
        return "[" + ", ".join(_lit(item, quote, null) for item in node) + "]"
    if isinstance(node, dict):
        return "{" + ", ".join(f"{_lit(key, quote, null)}: {_lit(node[key], quote, null)}"
                               for key in sorted(node)) + "}"
    fail("literal", f"a node of type {type(node).__name__} is outside the carrier set {CARRIERS}")


def _title(token: str) -> str:
    return "".join(part.capitalize() for part in token.split("_") if part) or token


def _camel(token: str) -> str:
    parts = [part for part in token.split("_") if part]
    if not parts:
        return token
    return parts[0].lower() + "".join(part.capitalize() for part in parts[1:])


def _snake(token: str) -> str:
    out = []
    for index, char in enumerate(token):
        if char.isupper() and index and not token[index - 1].isupper():
            out.append("_")
        out.append(char.lower())
    return "".join(out)


def _kebab(token: str) -> str:
    return _snake(token).replace("_", "-")


# --------------------------------------------------------------------------------------------
# Dialects. One row states how a target writes a comment, a constant, a bound, a type alias, an
# enum and a record. A target absent from this table emits no declaration file.
# --------------------------------------------------------------------------------------------
def _c_fields(shape: dict) -> list[str]:
    lines = []
    for row in shape["fields"]:
        field, carrier = row["field"], row["carrier"]
        node = shape["value"][field]
        if carrier == "string":
            lines.append(f"    char {field}[{_width(node, row['bound']) + 1}];")
        elif carrier == "optional_string":
            lines.append(f"    int has_{field};")
            lines.append(f"    char {field}[{_width(node, 0) + 1}];")
        elif carrier == "string_list":
            lines.append(f"    size_t n_{field};")
            lines.append(f"    char {field}[{max(len(node), 1)}][{_item_width(node) + 1}];")
        elif carrier == "string_map":
            keys, vals = sorted(node), [node[k] for k in sorted(node)]
            lines.append(f"    size_t n_{field};")
            lines.append(f"    char {field}_key[{max(len(node), 1)}][{_width(keys, 0) + 1}];")
            lines.append(f"    char {field}_val[{max(len(node), 1)}][{_width(vals, 0) + 1}];")
        else:
            lines.append(f"    char {field}_tag[{_width(node['tag'], 0) + 1}];")
            lines.append(f"    char {field}_value[{_width(node['value'], 0) + 1}];")
    return lines


def _width(node, bound) -> int:
    if node is None:
        return 1
    if isinstance(node, str):
        return max(len(node), bound or 0, 1)
    if isinstance(node, list):
        return max([len(item) if isinstance(item, str) else 1 for item in node] + [1])
    return max([len(key) for key in node] + [1])


def _item_width(node: list) -> int:
    return max([len(item) if isinstance(item, str) else 1 for item in node] + [1])


DIALECTS: dict[str, dict] = {
    "C": {
        "file": "oaif_contract.h", "comment": "//", "guard": "OAIF_SDK_C_CONTRACT_H",
        "prelude": ["#include <stddef.h>", "#include <stdint.h>", "#include <string.h>"],
        "constant": lambda name, value: f'static const char {name}[] = "{value}";',
        "bound": lambda name, bound: (f"#define {name} {bound}" if bound is not None
                                      else f"/* {name}: the declaration sets no ceiling */"),
        "alias": lambda name, kind, detail: f"/* {name}: {kind} -- {detail} */\n"
                                           f"typedef const char *oaif_{_snake(name)};",
        "enum": lambda name, codes: "typedef enum {\n" + ",\n".join(
            f"    OAIF_{name.upper()}_{label.upper()} = {codes[label]}"
            for label in sorted(codes)) + f"\n}} oaif_{_snake(name)};",
        "generic_record": lambda name, fields: f"typedef struct {{\n" + "\n".join(
            f'    const char *{label};  /* {_snake(label)} */' for label in fields)
            + f"\n}} oaif_{_snake(name)};",
        "typed_record": lambda name, shape: f"typedef struct {{\n" + "\n".join(
            _c_fields(shape)) + f"\n}} oaif_{_snake(name)};",
        "roundtrip": "c",
    },
    "C++": {
        "file": "oaif_contract.hpp", "comment": "//",
        "prelude": ["#include <cstddef>", "#include <cstdint>", "#include <optional>",
                    "#include <string>", "#include <utility>", "#include <vector>"],
        "constant": lambda name, value: f'inline constexpr const char *{name} = "{value}";',
        "bound": lambda name, bound: (f"inline constexpr std::size_t {name} = {bound};"
                                     if bound is not None else f"// {name}: no ceiling declared"),
        "alias": lambda name, kind, detail: f"// {name}: {kind} -- {detail}\n"
                                           f"using {name} = std::string;",
        "enum": lambda name, codes: f"enum class {name} : int {{\n" + ",\n".join(
            f"    {label} = {codes[label]}" for label in sorted(codes)) + "\n};",
        "generic_record": lambda name, fields: f"struct {name} {{\n" + "\n".join(
            f"    std::string {label};" for label in fields) + "\n};",
        "typed_record": lambda name, shape: f"struct {name} {{\n" + "\n".join(
            f"    {CPP_CARRIER[row['carrier']]} {row['field']};" for row in shape["fields"])
            + "\n};",
        "roundtrip": "cpp",
    },
    "Rust": {
        "file": "oaif_contract.rs", "comment": "//", "prelude": [],
        "constant": lambda name, value: f'pub const {name}: &str = "{value}";',
        "bound": lambda name, bound: (f"pub const {name}: usize = {bound};" if bound is not None
                                      else f"// {name}: no ceiling declared"),
        "alias": lambda name, kind, detail: f"// {name}: {kind} -- {detail}\n"
                                           f"pub type {name} = String;",
        "enum": lambda name, codes: "#[derive(Debug, PartialEq, Eq, Clone, Copy)]\n"
                                    f"pub enum {name} {{\n" + "\n".join(
                                        f"    {label} = {codes[label]}," for label in sorted(codes))
                                    + "\n}",
        "generic_record": lambda name, fields: "#[derive(Debug, PartialEq, Eq, Clone)]\n"
                                              f"pub struct {name} {{\n" + "\n".join(
                                                  f"    pub {label}: String," for label in fields)
                                              + "\n}",
        "typed_record": lambda name, shape: "#[derive(Debug, PartialEq, Eq, Clone)]\n"
                                           f"pub struct {name} {{\n" + "\n".join(
                                               f"    pub {row['field']}: "
                                               f"{RUST_CARRIER[row['carrier']]},"
                                               for row in shape["fields"]) + "\n}",
        "roundtrip": "rust",
    },
    "Python": {
        "file": "oaif_contract.py", "comment": "#", "prelude": ["from __future__ import annotations",
                                                               "", "import enum"],
        "constant": lambda name, value: f'{name} = "{value}"',
        "bound": lambda name, bound: (f"{name} = {bound}" if bound is not None
                                      else f"# {name}: no ceiling declared"),
        "alias": lambda name, kind, detail: f"# {name}: {kind} -- {detail}\n{name} = str",
        "enum": lambda name, codes: f"class {name}(enum.IntEnum):\n" + "\n".join(
            f"    {label} = {codes[label]}" for label in sorted(codes)),
        "generic_record": lambda name, fields: f"class {name}:\n    \"\"\"A declared record; the "
                                              "round-trip program builds the record named by "
                                              "RECORD_NAME.\"\"\"\n" + "\n".join(
                                                  f"    {label}: str" for label in fields),
        "typed_record": lambda name, shape: f"class {name}:\n    \"\"\"The record this tree "
                                           "round-trips, one attribute per carrier.\"\"\"\n"
                                           + "\n".join(f"    {row['field']}: "
                                                       f"{PY_CARRIER[row['carrier']]}"
                                                       for row in shape["fields"]),
        "roundtrip": "python",
    },
    "JavaScript": {
        "file": "oaif_contract.mjs", "comment": "//",
        "prelude": ["import { Buffer } from \"node:buffer\";", "export {};"],
        "constant": lambda name, value: f"export const {_camel(name)} = \"{value}\";",
        "bound": lambda name, bound: (f"export const {_camel(name)} = {bound};" if bound is not None
                                     else f"// {name}: no ceiling declared"),
        "alias": lambda name, kind, detail: f"// {name}: {kind} -- {detail}",
        "enum": lambda name, codes: "export const " + _title(name) + " = {" + ", ".join(
            f"{label}: {codes[label]}" for label in sorted(codes)) + "};",
        "generic_record": lambda name, fields: "export function make" + _title(name) + "() {\n    return {"
            + ", ".join(f'{label}: ""' for label in fields) + "};\n}",
        "typed_record": lambda name, shape: "export function make" + _title(name) + "() {\n    return {"
            + ", ".join(f"{row['field']}: null" for row in shape["fields"]) + "};\n}",
        "roundtrip": "script", "typed": False, "ext": "mjs",
    },
    "TypeScript": {
        "file": "oaif_contract.ts", "comment": "//",
        "prelude": ["import { Buffer } from \"node:buffer\";", "export {};"],
        "constant": lambda name, value: f"export const {_camel(name)}: string = \"{value}\";",
        "bound": lambda name, bound: (f"export const {_camel(name)}: number = {bound};"
                                     if bound is not None else f"// {name}: no ceiling declared"),
        "alias": lambda name, kind, detail: f"// {name}: {kind} -- {detail}\nexport type {_title(name)}"
                                           " = string;",
        "enum": lambda name, codes: "// Node strips annotations but does not transform an enum "
            "declaration,\n// so codes travel as a frozen object literal instead.\nexport const "
            + _title(name) + " = Object.freeze({\n" + ",\n".join(
                f"    {label}: {codes[label]}," for label in sorted(codes)) + "\n});",
        "generic_record": lambda name, fields: "export interface " + _title(name) + " {\n"
            + "\n".join(f'    {label}: string;' for label in fields) + "\n}\n\nexport function make"
            + _title(name) + "(): " + _title(name) + " {\n    return {"
            + ", ".join(f'{label}: ""' for label in fields) + "};\n}",
        "typed_record": lambda name, shape: "export interface " + _title(name) + " {\n" + "\n".join(
            f"    {row['field']}: {TS_CARRIER[row['carrier']]};"
            for row in shape["fields"]) + "\n}\n\nexport function make" + _title(name) + "(): "
            + _title(name) + " {\n    return {" + ", ".join(
                f"{row['field']}: {TS_EMPTY[row['carrier']]}" for row in shape["fields"])
            + "};\n}",
        "roundtrip": "script", "typed": True, "ext": "ts",
    },
    "Java": {
        "file": "OaifContract.java", "comment": "//", "prelude": [],
        "constant": lambda name, value: f'    public static final String {name} = "{value}";',
        "bound": lambda name, bound: (f"    public static final long {name} = {bound}L;"
                                     if bound is not None else f"    // {name}: no ceiling declared"),
        "alias": lambda name, kind, detail: f"    // {name}: {kind} -- {detail}",
        "enum": lambda name, codes: f"    public enum {name} {{\n" + ",\n".join(
            f"        {label}({codes[label]})" for label in sorted(codes))
            + ";\n        public final int code;\n\n        " + name + "(int value) {\n"
            + "            this.code = value;\n        }\n    }",
        "generic_record": lambda name, fields: f"    public static final class {name} {{\n"
            + "\n".join(f"        public String {label};" for label in fields) + "\n    }",
        "wrapper": "public final class OaifContract {\n\n    private OaifContract() {\n    }\n",
        "close": "}",
    },
    "Kotlin": {
        "file": "OaifContract.kt", "comment": "//", "prelude": [],
        "constant": lambda name, value: f'const val {_camel(name)}: String = "{value}"',
        "bound": lambda name, bound: (f"const val {_camel(name)}: Long = {bound}L" if bound is not None
                                     else f"// {name}: no ceiling declared"),
        "alias": lambda name, kind, detail: f"// {name}: {kind} -- {detail}\ntypealias {name} = String",
        "enum": lambda name, codes: f"enum class {name}(val code: Int) {{\n" + ",\n".join(
            f"    {label}({codes[label]})" for label in sorted(codes)) + "\n}",
        "generic_record": lambda name, fields: f"data class {name}(\n" + ",\n".join(
            f'    var {_camel(label)}: String = ""' for label in fields) + "\n)",
    },
    "C#": {
        "file": "OaifContract.cs", "comment": "//", "prelude": ["using System;",
                                                               "using System.Collections.Generic;"],
        "constant": lambda name, value: f'    public const string {name} = "{value}";',
        "bound": lambda name, bound: (f"    public const long {name} = {bound};"
                                     if bound is not None else f"    // {name}: no ceiling declared"),
        "alias": lambda name, kind, detail: f"    // {name}: {kind} -- {detail}",
        "enum": lambda name, codes: f"    public enum {name} {{\n" + ",\n".join(
            f"        {label.title().replace('_', '')} = {codes[label]}"
            for label in sorted(codes)) + "\n    }",
        "generic_record": lambda name, fields: f"    public sealed class {name}\n    {{\n"
            + "\n".join(f"        public string {label.title().replace('_', '')} {{ get; set; }}"
                        for label in fields) + "\n    }",
        "wrapper": "namespace Oaif.Sdk\n{\n    public static class OaifContract\n    {\n",
        "close": "    }\n}",
    },
    "Go": {
        "file": "oaif_contract.go", "comment": "//", "prelude": [], "package": "package oaif",
        "constant": lambda name, value: f'const {_title(name)} = "{value}"',
        "bound": lambda name, bound: (f"const {_title(name)} uint64 = {bound}" if bound is not None
                                     else f"// {name}: no ceiling declared"),
        "alias": lambda name, kind, detail: f"// {name}: {kind} -- {detail}\ntype {_title(name)} string",
        "enum": lambda name, codes: f"type {_title(name)} int\n\nconst (\n" + "\n".join(
            f"    {_title(name)}{_title(label)} {_title(name)} = {codes[label]}"
            for label in sorted(codes)) + "\n)",
        "generic_record": lambda name, fields: f"type {_title(name)} struct {{\n" + "\n".join(
            f"    {_title(label)} string" for label in fields) + "\n}",
    },
    "Swift": {
        "file": "OaifContract.swift", "comment": "//", "prelude": ["import Foundation"],
        "constant": lambda name, value: f'public let {_camel(name)}: String = "{value}"',
        "bound": lambda name, bound: (f"public let {_camel(name)}: Int = {bound}"
                                     if bound is not None else f"// {name}: no ceiling declared"),
        "alias": lambda name, kind, detail: f"// {name}: {kind} -- {detail}\n"
                                           f"public typealias {name} = String",
        "enum": lambda name, codes: f"public enum {name}: Int {{\n" + "\n".join(
            f"    case {_camel(label)} = {codes[label]}" for label in sorted(codes)) + "\n}",
        "generic_record": lambda name, fields: f"public struct {name} {{\n" + "\n".join(
            f'    public var {_camel(label)}: String = ""' for label in fields) + "\n}",
    },
    "WebAssembly": {
        "file": "oaif_contract.wat", "comment": ";;",
        "prelude": ["(module $oaif_sdk", "  (memory (export \"memory\") 1)"],
        "constant": lambda name, value: f'  ;; {name} = "{value}"',
        "bound": lambda name, bound: (f"  ;; {name} = {bound}" if bound is not None
                                     else f"  ;; {name}: no ceiling declared"),
        "alias": lambda name, kind, detail: f"  ;; {name}: {kind} -- {detail}",
        "enum": lambda name, codes: "  ;; enum " + name + " -- " + ", ".join(
            f"{label}={codes[label]}" for label in sorted(codes)),
        "generic_record": lambda name, fields: f"  ;; record {name} -- " + ", ".join(fields),
        "close": ")",
        "note": True,
    },
    "WIT/WASI": {
        "file": "oaif_contract.wit", "comment": "//",
        "prelude": [f"package oaif:structured@{GRAMMAR_IDENTITY};", "", "interface review {"],
        "constant": lambda name, value: f'    // {name} = "{value}"',
        "bound": lambda name, bound: (f"    // {name} = {bound} (the idl carries no ceiling)"
                                     if bound is not None else "    // no ceiling declared"),
        "alias": lambda name, kind, detail: f"    // {name}: {kind} -- {detail}\n"
                                           f"    type {_kebab(name)} = string;",
        "enum": lambda name, codes: f"    enum {_kebab(name)} {{\n" + ",\n".join(
            f"        {_kebab(label)}" for label in sorted(codes)) + "\n    }",
        "generic_record": lambda name, fields: f"    record {_kebab(name)} {{\n" + ",\n".join(
            f"        {_kebab(label)}: string" for label in fields) + "\n    }",
        "close": "}", "world": True,
    },
}

PY_CARRIER = {"string": "str", "optional_string": "str | None", "string_list": "list[str]",
              "string_map": "list[tuple[str, str]]", "tagged": "tuple[str, str]"}
CPP_CARRIER = {"string": "std::string", "optional_string": "std::optional<std::string>",
               "string_list": "std::vector<std::string>",
               "string_map": "std::vector<std::pair<std::string, std::string>>",
               "tagged": "std::pair<std::string, std::string>"}
TS_CARRIER = {"string": "string", "optional_string": "string | null",
              "string_list": "string[]", "tagged": "{ tag: string; value: string }",
              "string_map": "Array<[string, string]>"}
RUST_CARRIER = {"string": "String", "optional_string": "Option<String>",
                "string_list": "Vec<String>", "tagged": "(String, String)",
                "string_map": "Vec<(String, String)>"}

TS_EMPTY = {"string": '""', "optional_string": "null", "string_list": "[]",
            "string_map": "[]", "tagged": '{ tag: "", value: "" }'}

NOTES = {
    "C": "C11 headers and libc only. Core C has no bound string type, so each ceiling is a macro and "
         "the round-trip program applies it. A declared array keeps its length as a type dimension.",
    "C++": "C++17 standard library only. std::string carries no ceiling, so each declared bound is a "
           "constant the round-trip applies.",
    "Rust": "Rust 2021 edition, no crate dependency. String carries no ceiling, so each declared "
            "bound is a constant the round-trip applies.",
    "Python": "Python 3.11+ standard library only. json.dumps with sort_keys and (\",\", \":\") is the "
              "same canonical spelling oaif/contract.py uses.",
    "JavaScript": "Node 22+ with no package dependency: the module uses node:buffer only.",
    "TypeScript": "Node 22+ strips the annotations and runs the file; a separate type check needs tsc, "
                  "which this host does not have, and the manifest records that.",
    "Java": "Plain Java source, no dependency. Java has no unsigned integer primitive, listed as a "
            "loss. No round-trip program: this host has no javac, so an emitted one would be a claim "
            "nobody ran.",
    "Kotlin": "Plain Kotlin against the JDK. No round-trip program: this host has no kotlinc.",
    "C#": "Plain C# with no package reference. No round-trip program: this host has no dotnet.",
    "Go": "One package, no module dependency. Go has no enum type, listed as a loss. No round-trip "
          "program: this host has no go toolchain.",
    "Swift": "Plain Swift against the standard library. No round-trip program: this host has no swiftc.",
    "WebAssembly": "WebAssembly text format. The core value model carries i32, i64, f32 and v128 only: "
                   "no string, list, map, nullable or record type exists, so the contract's structured "
                   "declarations cannot be declared and every such construct is refused by name. No "
                   "wat assembler exists on this host, so the module is not assembled or run.",
    "WIT/WASI": "The wit idl, emitted by this generator because no wit-bindgen exists on this host. "
                "The idl carries no maximum byte length, no fixed-length list and no map type, so "
                "those ceilings are comments rather than types, and each is refused by name in the "
                "manifest.",
}


# --------------------------------------------------------------------------------------------
# The declared surface.
# --------------------------------------------------------------------------------------------
def emit_contract(slug: str, doc: dict, surface: dict, shape: dict, mappings: list, refusals: list,
                  value_format: str) -> dict[str, str]:
    dialect = DIALECTS.get(slug)
    if dialect is None:
        return {}
    ident = _identity(doc)
    header = _header(f"OAIF {slug} SDK surface", doc, mappings, refusals,
                     NOTES.get(slug, ""), dialect["comment"])
    body = list(header) + dialect["prelude"]
    if "guard" in dialect:
        body = [f"#ifndef {dialect['guard']}", f"#define {dialect['guard']}"] + body
    if "package" in dialect:
        body += [dialect["package"], ""]
    if "wrapper" in dialect:
        body.append(dialect["wrapper"])
    pairs = [("CONTRACT_FORMAT", ident["format"]), ("CONTRACT_ID", ident["id"]),
             ("CONTRACT_SHA256", ident["sha256"]), ("CONTRACT_VERSION", ident["version"]),
             ("RECORD_NAME", shape["record"]), ("VALUE_FORMAT", value_format)]
    for name, value in pairs:
        body.append(dialect["constant"](name, _check_literal(value, name)))
    body.append("")
    for name, kind, detail in _decl_lines(doc, surface):
        spec = surface["types"][name]["spec"]
        if name == shape["record"] and "typed_record" in dialect:
            body.append(dialect["typed_record"](name, shape))
        elif kind == "enum":
            body.append(dialect["enum"](name, spec["values"]))
        elif kind == "record":
            body.append(dialect["generic_record"](name, sorted(spec["fields"])))
        elif kind in ("scalar", "text", "bytes", "nullable", "sequence", "array", "map", "union"):
            body.append(dialect["alias"](name, kind, detail))
        else:
            body.append(f"{dialect['comment']} {name}: kind {kind} -- {detail}")
        body.append("")
    for row in shape["fields"]:
        body.append(dialect["bound"](f"{row['field'].upper()}_BOUND", row["bound"]))
    if "world" in dialect:
        body += ["", "    world structured_review {", "        export review;", "    }"]
    if "close" in dialect:
        body.append(dialect["close"])
    if "guard" in dialect:
        body += ["", f"#endif /* {dialect['guard']} */"]
    text = "\n".join(line.rstrip() for line in body) + "\n"
    return {dialect["file"]: text}


# --------------------------------------------------------------------------------------------
# The byte proof.
# --------------------------------------------------------------------------------------------
def emit_roundtrip(slug: str, doc: dict, shape: dict, mappings: list, refusals: list,
                   value_format: str, document: str) -> dict[str, str]:
    dialect = DIALECTS.get(slug)
    if dialect is None or "roundtrip" not in dialect:
        return {}
    ident = _identity(doc)
    if dialect["roundtrip"] in ("python", "script"):
        maker = globals()["RT_" + dialect["roundtrip"].upper()]
    else:
        from .sdk_static import ROUNDTRIPS
        maker = ROUNDTRIPS[dialect["roundtrip"]]
    text = maker(slug, shape, ident, value_format, document, mappings, refusals)
    return {f"oaif_roundtrip.{dialect.get('ext') or RT_EXT[dialect['roundtrip']]}": text}


RT_EXT = {"c": "c", "cpp": "cpp", "rust": "rs", "python": "py", "script": "mjs"}


def _spine(slug: str, shape: dict, ident: dict, value_format: str, comment: str) -> list[str]:
    """The provenance block each round-trip program carries."""
    return [f"{comment} OAIF {slug} review-value round-trip", comment,
            f"{comment} Generated by oaif/sdk.py. Regenerate with `python -m oaif.sdk build`.",
            f"{comment} Contract {ident['id']} {ident['version']} digest {ident['sha256']}",
            f"{comment} Source value examples/values/structured.json, type {shape['record']}, "
            f"{len(shape['fields'])} fields", comment,
            f"{comment} The program builds the record, renders the canonical document, reads it back,",
            f"{comment} compares every field, applies every declared bound and shows a violation of one",
            f"{comment} being refused. It prints: OAIFSDK {slug} <hex> <octets>",
            f"{comment} tests/test_sdk.py requires that hexadecimal to decode to the bytes whose",
            f"{comment} sha256 manifest.json pinned from oaif.contract.canonical."]


def _bounds(shape: dict) -> list:
    """(field, carrier, bound, violation kind, violation size, violation text) per declared ceiling."""
    rows = []
    for row in shape["fields"]:
        field, carrier, bound = row["field"], row["carrier"], row["bound"]
        if bound is None:
            rows.append((field, carrier, None, None, 0, ""))
        elif carrier in ("string", "optional_string"):
            rows.append((field, carrier, bound, "bytes", bound + 1, "x" * (bound + 1)))
        elif row["declared_as"] == "array":
            rows.append((field, carrier, bound, "length", bound + 1, ""))
        elif carrier == "string_list":
            rows.append((field, carrier, bound, "items", bound + 1, "")
                        )
        else:
            rows.append((field, carrier, bound, "items", bound + 1, "")
                        )
    return rows


def _sizes(lang: str, shape: dict) -> tuple[list, list]:
    """(checked size, over-bound size) expressions per declared ceiling, in the target's syntax."""
    good, over = [], []
    for row in shape["fields"]:
        field, carrier, bound = row["field"], row["carrier"], row["bound"]
        if bound is None:
            continue
        ceiling = {"c": f"{field.upper()}_BOUND", "cpp": f"{field.upper()}_BOUND",
                   "rust": f"{field.upper()}_BOUND", "python": f"surface.{field.upper()}_BOUND",
                   "script": f"surface.{_camel(field)}Bound"}[lang]
        if lang == "c":
            real = (f"(long) strlen(rec->{field})" if carrier == "string" else
                    f"(long) (rec->has_{field} ? strlen(rec->{field}) : 0)"
                    if carrier == "optional_string" else f"(long) rec->n_{field}")
        elif lang == "cpp":
            real = (f"rec.{field}.size()" if carrier == "string" else
                    f"(rec.{field} ? rec.{field}->size() : std::size_t(0))"
                    if carrier == "optional_string" else f"rec.{field}.size()")
        elif lang == "rust":
            real = (f"rec.{field}.len()" if carrier == "string" else
                    f"match &rec.{field} {{ Some(v) => v.len(), None => 0 }}"
                    if carrier == "optional_string" else f"rec.{field}.len()")
        elif lang == "python":
            real = (f"len(rec.{field})" if carrier != "optional_string"
                    else f"(len(rec.{field}) if rec.{field} is not None else 0)")
        else:
            real = (f"rec.{field}.length" if carrier != "optional_string"
                    else f"(rec.{field} === null ? 0 : rec.{field}.length)")
        good.append((real, ceiling))
        over.append((f"{ceiling} + 1" if lang != "c" else f"(long) {ceiling} + 1", ceiling))
    return good, over


# --------------------------------------------------------------------------------------------
# The byte proof, per target whose toolchain this host has.
# --------------------------------------------------------------------------------------------
def _cstr(text: str) -> str:
    """One C string literal holding `text`, which the carrier check kept free of control characters."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _key(index: int, field: str) -> str:
    """The document text that introduces one field, comma included after the first."""
    return ("," if index else "") + '"' + field + '":'

def RT_PYTHON(slug, shape, ident, value_format, document, mappings, refusals):
    def node(row, rec="rec"):
        field, carrier = row["field"], row["carrier"]
        return {"string": f"{rec}.{field}", "optional_string": f"{rec}.{field}",
                "string_list": f"list({rec}.{field})", "string_map": f"dict({rec}.{field})",
                "tagged": '{"tag": %s[0], "value": %s[1]}' % (f"{rec}.{field}", f"{rec}.{field}")
                }[carrier]

    def build(row):
        field, carrier = row["field"], row["carrier"]
        value = shape["value"][field]
        if carrier == "string_map":
            inner = ", ".join(f'("{key}", "{value[key]}")' for key in sorted(value))
            return f"    rec.{field} = [{inner}]"
        if carrier == "tagged":
            return f"    rec.{field} = (\"{value['tag']}\", \"{value['value']}\")"
        return f"    rec.{field} = {_lit(value, null='None')}"

    good, over = _sizes("python", shape)
    lines = _spine(slug, shape, ident, value_format, "#")
    lines += ["", "import json", "import sys", "", "import oaif_contract as surface", "", "",
              "def render(rec) -> str:", "    value = {}"]
    lines += [f'    value["{row["field"]}"] = {node(row)}' for row in shape["fields"]]
    lines += ["    return json.dumps({\"format\": surface.VALUE_FORMAT,",
              "                       \"type\": surface.RECORD_NAME, \"value\": value},",
              "                       ensure_ascii=False, separators=(\",\", \":\"),",
              "                       sort_keys=True)", "", "",
              "def readback(rec, text: str) -> bool:", "    parsed = json.loads(text)",
              "    if parsed[\"format\"] != surface.VALUE_FORMAT:", "        return False",
              "    if parsed[\"type\"] != surface.RECORD_NAME:", "        return False",
              "    value = parsed[\"value\"]"]
    for row in shape["fields"]:
        lines += [f'    if value["{row["field"]}"] != {node(row)}:', "        return False"]
    lines += ["    return True", "", "", "def within(size: int, bound: int) -> bool:",
              "    return size <= bound", "", "", "def main() -> int:",
              "    rec = getattr(surface, surface.RECORD_NAME)()"]
    lines += [build(row) for row in shape["fields"]]
    lines += ["    text = render(rec)", "", "    if len(text.encode(\"utf-8\")) != "
              f"{len(document.encode('utf-8'))}:",
              "        sys.stderr.write(\"OAIFSDK length mismatch\\n\")", "        return 1",
              "    if not readback(rec, text):",
              "        sys.stderr.write(\"OAIFSDK readback mismatch\\n\")", "        return 2",
              f"    for size, bound in ({', '.join(f'({s}, {b})' for s, b in good)}):",
              "        if not within(size, bound):",
              "            sys.stderr.write(\"OAIFSDK bound violated\\n\")", "            return 3",
              f"    if any(within(size, bound) for size, bound in "
              f"({', '.join(f'({s}, {b})' for s, b in over)})):",
              "        sys.stderr.write(\"OAIFSDK bound predicate accepted an over-bound size\\n\")",
              "        return 4", "    raw = text.encode(\"utf-8\")",
              f"    print(\"OAIFSDK\", \"{slug}\", raw.hex(), len(raw))", "    return 0", "", "",
              "if __name__ == \"__main__\":", "    raise SystemExit(main())"]
    return "\n".join(lines) + "\n"


def RT_SCRIPT(slug, shape, ident, value_format, document, mappings, refusals):
    typed = DIALECTS[slug]["typed"]
    ext = DIALECTS[slug]["ext"]
    a = ": any" if typed else ""
    na = ": number" if typed else ""
    ba = ": boolean" if typed else ""
    sa = ": string" if typed else ""

    def node(row, rec="rec"):
        field, carrier = row["field"], row["carrier"]
        return {"string": f"{rec}.{field}", "optional_string": f"{rec}.{field}",
                "string_list": f"[...{rec}.{field}]", "string_map": f"Object.fromEntries({rec}.{field})",
                "tagged": f'{{ tag: {rec}.{field}.tag, value: {rec}.{field}.value }}'}[carrier]

    def assign(row):
        field, carrier = row["field"], row["carrier"]
        value = shape["value"][field]
        if carrier == "string_map":
            inner = ", ".join(f"[\"{key}\", \"{value[key]}\"]" for key in sorted(value))
            return f"    rec.{field} = [{inner}];"
        if carrier == "tagged":
            return f'    rec.{field} = {{ tag: "{value["tag"]}", value: "{value["value"]}" }};'
        return f"    rec.{field} = {_lit(value)};"

    good, over = _sizes("script", shape)
    lines = _spine(slug, shape, ident, value_format, "//")
    if typed:
        lines += ["", "// Node 22+ strips these annotations and runs the file. That is a run, not a type",
                  "// check: no tsc exists on this host, and manifest.json records the distinction."]
    lines += ["", 'import { Buffer } from "node:buffer";',
              f'import * as surface from "./oaif_contract.{ext}";', "",
              f"function render(rec{a}){sa} {{",
              f"    const value{': any' if typed else ''} = {{}};"]
    lines += [f"    value.{row['field']} = {node(row)};" for row in shape["fields"]]
    lines += ["    return JSON.stringify({ format: surface.valueFormat,",
              "        type: surface.recordName, value });", "}", "",
              f"function readback(rec{a}, text{sa}){ba} {{", "    const parsed = JSON.parse(text);",
              "    if (parsed.format !== surface.valueFormat) { return false; }",
              "    if (parsed.type !== surface.recordName) { return false; }",
              "    const value = parsed.value;"]
    for row in shape["fields"]:
        carrier = row["carrier"]
        field = row["field"]
        left = {**{"string": f"value.{field}", "optional_string": f"value.{field}",
                   "string_list": f"JSON.stringify(value.{field})",
                   "string_map": f"JSON.stringify(value.{field})",
                   "tagged": f"JSON.stringify(value.{field})"}}[carrier]
        right = {"string": f"rec.{field}", "optional_string": f"rec.{field}",
                 "string_list": f"JSON.stringify(rec.{field})",
                 "string_map": f"JSON.stringify(Object.fromEntries(rec.{field}))",
                 "tagged": f'JSON.stringify({{ tag: rec.{field}.tag, value: rec.{field}.value }})'
                 }[carrier]
        lines += [f"    if ({left} !== {right}) {{ return false; }}"]
    lines += ["    return true;", "}", "",
              f"function within(size{na}, bound{na}){ba} {{", "    return size <= bound;", "}", "",
              f"function main(){na} {{", f"    const rec{a} = surface."
              f"make{_title(shape['record'])}();"]
    lines += [assign(row) for row in shape["fields"]]
    lines += ["    const text = render(rec);",
              f"    if (Buffer.from(text, \"utf8\").length !== {len(document.encode('utf-8'))}) {{",
              "        process.stderr.write(\"OAIFSDK length mismatch\\n\"); return 1;", "    }",
              "    if (!readback(rec, text)) {",
              "        process.stderr.write(\"OAIFSDK readback mismatch\\n\"); return 2;", "    }"]
    for real, ceiling in good:
        lines += [f"    if (!within({real}, {ceiling})) {{",
                  "        process.stderr.write(\"OAIFSDK bound violated\\n\"); return 3;", "    }"]
    for real, ceiling in over:
        lines += [f"    if (within({real}, {ceiling})) {{",
                  "        process.stderr.write(\"OAIFSDK bound accepted an over-bound size\\n\");",
                  "        return 4;", "    }"]
    lines += ["    const raw = Buffer.from(text, \"utf8\");",
              '    process.stdout.write("OAIFSDK ' + slug + ' " + raw.toString("hex")',
              '        + " " + String(raw.length) + "\\n");', "    return 0;", "}", "",
              "process.exitCode = main();"]
    return "\n".join(lines) + "\n"


def describe() -> list[str]:
    """The dialect table this module carries, one mission language per row."""
    return sorted(DIALECTS)


if __name__ == "__main__":
    # Standalone entry point, spelled `python -m oaif.sdk_emitters` in the engineering guide:
    # it prints the dialect table the generator emits from, so a reader can see which languages
    # carry a declaration form, which carry a round-trip program and which carry neither.
    for name in describe():
        dialect = DIALECTS[name]
        print(f"{name}: {dialect['file']}"
              + (" + oaif_roundtrip" if "roundtrip" in dialect else " (declaration only)"))
