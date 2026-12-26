"""Deterministic per-language SDK generation over one OAIF contract.

Mission section 11 asks for usable SDKs for thirteen languages and for deterministic interface
generation. Both halves are decided here: one code path turns a validated contract document into
one `sdk/<slug>/` tree per language, and the tree it writes is a function of the contract bytes
alone. Nothing in an emitted file comes from the host that ran the generator -- no timestamp, no
absolute path, no tool version, no environment variable -- so the same contract regenerates
byte-identical sources on any machine.

The honesty rule is the repository's standing one, stated for model projections at
specification/engineering-guide.md:57 ("unrepresentable semantics are refused, never dropped"). It
applies here with the same force. Every construct a contract declares is resolved against a closed
mapping table for the target language, and the answer is one of exactly three things:

* ``EXACT``    -- the language expresses the semantic as declared.
* ``LOSSY``    -- the language carries the value but one named property is disclosed as lost.
* absent       -- the language expresses nothing, so generation **refuses** and names the construct.

The resolved table is written into the tree's manifest, so a reader can see which semantics the
SDK does not hold rather than having to infer it from silence. A tree whose manifest does not match
its files is drift, and `verify()` refuses it.

Entry point: ``python -m oaif.sdk build --out PATH`` writes external trees; ``verify --out PATH``
re-derives them from the pinned contract and refuses a tree whose manifest has drifted from the
bytes emitted beside it. This module is not a subcommand of the checker CLI; like
``python -m oaif.status`` it stands alone, and it states no build fact: a toolchain claim belongs
to a run, and no run is recorded here.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath

from . import GRAMMAR_IDENTITY, INTERFACE_GRAMMAR_IDENTITY, __version__
from .contract import InvalidContract, PRIMITIVES, canonical, data_path, digest, load, validate

SDK_ROOT = "sdk"
SDK_FORMAT = f"oaif.sdk/{GRAMMAR_IDENTITY}"
RECORD_NAME = "manifest.json"
# The one carrier sentence every manifest states for its round-trip, built from the version the
# package declares so no module restates the dialect figure by hand. The figure is the *compatibility*
# identity, not the normative one: the contract this campaign generates from is an interface-grammar
# record, and owner decision G-1 of 2026-12-23 gave that language its own bare token. A reader who
# takes this sentence for a claim about the normative grammar is reading the wrong thing -- the SDK lane
# demonstrates the compatibility grammar until a dialect-4 source contract is generated from, which
# governance/relocation/release-acceptance-matrix-4.0.0.md A09 records as the remaining action.
ROUND_TRIP_CARRIER = f"canonical oaif/{INTERFACE_GRAMMAR_IDENTITY} review value bytes"
MISSION_DOC = "governance/missions/oaif-3.0.0-global-sdv-mission.md"

# The contract this campaign generates from, and the review value published beside it. Cited in
# every manifest so a reader can go back to the source rather than trusting a restatement.
SOURCE_CONTRACT = "examples/structured_data.yaml"
SOURCE_VALUE = "examples/values/structured.json"

DISPOSITIONS = ("EXACT", "LOSSY")

# Type kinds schemas/interface.schema.json $defs/namedType admits, read once so the mapping tables
# below are censused against the schema rather than against a hand-kept list.
KIND_FIELDS = {
    "scalar": ("base",), "text": ("max_bytes",), "bytes": ("max_bytes",),
    "record": ("fields",), "enum": ("values",), "union": ("variants",),
    "sequence": ("items", "max_items"), "array": ("items", "length"),
    "map": ("values", "max_items", "max_key_bytes"), "nullable": ("value",),
    "tensor": ("element", "shape", "layout"), "external": ("artifact", "media_type", "selector"),
}


def fail(where: str, message: str) -> None:
    raise InvalidContract(f"{where}: {message}")


# --------------------------------------------------------------------------------------------
# Language targets. ``slug`` is oaif.register.slug() of the mission bullet, which is the spelling
# the register joins a tree to a row on; it is not a free choice. ``compile``/``run`` name a file
# this generator actually emits for that dialect: ``sdk_emitters.emit_roundtrip`` returns None for
# every dialect whose table carries no ``roundtrip`` key, so those commands name the contract file.
# --------------------------------------------------------------------------------------------
LANGUAGES = (
    {"language": "C", "slug": "C", "ext": "c", "header": "h", "namespace": "oaif_c",
     "toolchain": "gcc", "compile": ("gcc", "-std=c11", "-pedantic", "-Wall", "-Werror",
                                     "-o", "$OUT", "oaif_roundtrip.c")},
    {"language": "C++", "slug": "C_PLUS", "ext": "cpp", "header": "hpp", "namespace": "oaif_cpp",
     "toolchain": "g++", "compile": ("g++", "-std=c++17", "-pedantic", "-Wall", "-Werror",
                                     "-o", "$OUT", "oaif_roundtrip.cpp")},
    {"language": "Rust", "slug": "RUST", "ext": "rs", "header": None, "namespace": "oaif_rust",
     "toolchain": "rustc", "compile": ("rustc", "--edition", "2021", "-D", "warnings",
                                       "-o", "$OUT", "oaif_roundtrip.rs")},
    {"language": "Python", "slug": "PYTHON", "ext": "py", "header": None, "namespace": "oaif_py",
     "toolchain": "python", "compile": (), "run": ("python", "oaif_roundtrip.py")},
    {"language": "Java", "slug": "JAVA", "ext": "java", "header": None, "namespace": "oaif_java",
     "toolchain": "javac", "compile": ("javac", "-Xlint:none", "-d", "$OUT", "OaifContract.java")},
    {"language": "Kotlin", "slug": "KOTLIN", "ext": "kt", "header": None, "namespace": "oaif_kotlin",
     "toolchain": "kotlinc", "compile": ("kotlinc", "-include-runtime", "-d", "$OUT",
                                         "OaifContract.kt")},
    {"language": "C#", "slug": "C_SHARP", "ext": "cs", "header": None, "namespace": "oaif_csharp",
     "toolchain": "dotnet", "compile": ("dotnet", "build")},
    {"language": "JavaScript", "slug": "JAVASCRIPT", "ext": "js", "header": None,
     "namespace": "oaif_js", "toolchain": "node", "compile": (),
     "run": ("node", "oaif_roundtrip.mjs")},
    {"language": "TypeScript", "slug": "TYPESCRIPT", "ext": "ts", "header": None,
     "namespace": "oaif_ts", "toolchain": "tsc", "compile": ("tsc", "--strict", "oaif_roundtrip.ts"),
     # The type-erasure limb is a separate fact from the typecheck limb: node 22.6+ runs a .ts
     # file by stripping its types, which proves the emitted program executes but proves nothing
     # about the types. Recording the two together would let an executed file read as typechecked.
     "runtime": {"toolchain": "node", "run": ("node", "oaif_roundtrip.ts"),
                 "kind": "TYPE_ERASURE_NOT_TYPECHECK"},
     "typecheck_toolchain": "tsc"},
    {"language": "Go", "slug": "GO", "ext": "go", "header": None, "namespace": "oaif_go",
     "toolchain": "go", "compile": ("go", "run", "oaif_contract.go")},
    {"language": "Swift", "slug": "SWIFT", "ext": "swift", "header": None, "namespace": "oaif_swift",
     "toolchain": "swift", "compile": ("swiftc", "-o", "$OUT", "OaifContract.swift")},
    {"language": "WebAssembly", "slug": "WEBASSEMBLY", "ext": "wat", "header": None,
     "namespace": "oaif_wasm", "toolchain": "wat2wasm",
     "compile": ("wat2wasm", "-o", "$OUT", "oaif_contract.wat")},
    {"language": "WIT/WASI", "slug": "WIT_WASI", "ext": "wit", "header": None,
     "namespace": "oaif:wit", "toolchain": "wit-bindgen",
     "compile": ("wit-bindgen", "c", "oaif_contract.wit")},
)

BY_SLUG = {entry["slug"]: entry for entry in LANGUAGES}


def language_names() -> tuple[str, ...]:
    """The mission's thirteen bullets, in the order section 11 states them."""
    return tuple(entry["language"] for entry in LANGUAGES)


# --------------------------------------------------------------------------------------------
# Mapping tables. A construct missing from its language's table is refused, so silence is never
# read as support. Notes are the disclosed loss and travel into the manifest verbatim.
# --------------------------------------------------------------------------------------------
# Primitive carriers. "EXACT" rows state a construct the language holds as declared; "LOSSY" rows
# name the property that does not survive.
PRIMITIVE_MAP: dict[str, dict[str, tuple[str, str, str]]] = {
    "C": {
        "bool": ("bool", "EXACT", ""), "unit": ("void", "EXACT", ""),
        "int8": ("int8_t", "EXACT", ""), "int16": ("int16_t", "EXACT", ""),
        "int32": ("int32_t", "EXACT", ""), "int64": ("int64_t", "EXACT", ""),
        "uint8": ("uint8_t", "EXACT", ""), "uint16": ("uint16_t", "EXACT", ""),
        "uint32": ("uint32_t", "EXACT", ""), "uint64": ("uint64_t", "EXACT", ""),
        "float32": ("float", "EXACT", "IEEE-754 binary32 as declared by the contract"),
        "float64": ("double", "EXACT", "IEEE-754 binary64 as declared by the contract"),
        # C11 names no half precision and no bfloat16. GCC offers _Float16 as an extension, and an
        # extension this gate cannot compile with -pedantic -Wall -Werror is not a representation.
        "float16": ("uint16_t", "LOSSY", "no standard half-precision type; carried as raw bits, so "
                                         "arithmetic on the declared value is not the declared value"),
        "bfloat16": ("uint16_t", "LOSSY", "no bfloat16 type; carried as raw bits"),
        "decimal": (None, None, "C has no exact decimal type and this generator emits no "
                                "third-party dependency"),
        "rational": ("oaif_rational {int64_t numerator; int64_t denominator;}", "LOSSY",
                     "the declared pair is carried exactly, but a numerator or denominator outside "
                     "int64 range is refused rather than widened"),
    },
    "C++": {
        "bool": ("bool", "EXACT", ""), "unit": ("std::monostate", "EXACT", ""),
        "int8": ("int8_t", "EXACT", ""), "int16": ("int16_t", "EXACT", ""),
        "int32": ("int32_t", "EXACT", ""), "int64": ("int64_t", "EXACT", ""),
        "uint8": ("uint8_t", "EXACT", ""), "uint16": ("uint16_t", "EXACT", ""),
        "uint32": ("uint32_t", "EXACT", ""), "uint64": ("uint64_t", "EXACT", ""),
        "float32": ("float", "EXACT", ""), "float64": ("double", "EXACT", ""),
        "float16": ("std::uint16_t", "LOSSY", "no standard half-precision type before C++23"),
        "bfloat16": ("std::uint16_t", "LOSSY", "no bfloat16 type in the standard library"),
        "decimal": (None, None, "no exact decimal type in the standard library"),
        "rational": ("struct OaifRational { std::int64_t numerator; std::int64_t denominator; }",
                     "LOSSY", "exact pair, bounded by int64"),
    },
    "Rust": {
        "bool": ("bool", "EXACT", ""), "unit": ("()", "EXACT", ""),
        "int8": ("i8", "EXACT", ""), "int16": ("i16", "EXACT", ""), "int32": ("i32", "EXACT", ""),
        "int64": ("i64", "EXACT", ""), "uint8": ("u8", "EXACT", ""), "uint16": ("u16", "EXACT", ""),
        "uint32": ("u32", "EXACT", ""), "uint64": ("u64", "EXACT", ""),
        "float32": ("f32", "EXACT", ""), "float64": ("f64", "EXACT", ""),
        "float16": (None, None, "this host's rustc does not expose a stable half-precision type, "
                                "and the generator emits no nightly gate"),
        "bfloat16": (None, None, "no bfloat16 type without an external crate"),
        "decimal": (None, None, "no exact decimal type without an external crate"),
        "rational": ("struct OaifRational { numerator: i64, denominator: i64 }", "LOSSY",
                     "exact pair, bounded by i64"),
    },
    "Python": {
        "bool": ("bool", "EXACT", ""), "unit": ("NoneType", "EXACT", ""),
        **{f"int{n}": ("int", "LOSSY", f"python int is unbounded, so the declared {n}-bit word is "
                                       "enforced by the emitted check rather than by the type")
           for n in (8, 16, 32, 64)},
        **{f"uint{n}": ("int", "LOSSY", f"python int is unbounded, so the declared {n}-bit word is "
                                        "enforced by the emitted check rather than by the type")
           for n in (8, 16, 32, 64)},
        "float32": ("float", "LOSSY", "python float is binary64; the declared binary32 grid is not "
                                      "the storage type, so the value is bounded by check not by width"),
        "float64": ("float", "EXACT", ""),
        "float16": ("int", "LOSSY", "carried as the raw binary16 bit pattern"),
        "bfloat16": ("int", "LOSSY", "carried as the raw bit pattern"),
        "decimal": ("Decimal", "EXACT", "decimal.Decimal holds the declared exact decimal"),
        "rational": ("Fraction", "EXACT", "fractions.Fraction holds the declared exact rational"),
    },
    "Java": {
        "bool": ("boolean", "EXACT", ""), "unit": ("Void", "EXACT", ""),
        "int8": ("byte", "EXACT", ""), "int16": ("short", "EXACT", ""),
        "int32": ("int", "EXACT", ""), "int64": ("long", "EXACT", ""),
        "uint8": ("short", "LOSSY", "java has no unsigned byte; widened to short and bounded by check"),
        "uint16": ("int", "LOSSY", "java has no unsigned short; widened to int"),
        "uint32": ("long", "LOSSY", "java has no unsigned int; widened to long"),
        "uint64": ("java.math.BigInteger", "LOSSY", "java has no unsigned long; carried as BigInteger"),
        "float32": ("float", "EXACT", ""), "float64": ("double", "EXACT", ""),
        "float16": ("short", "LOSSY", "no half-precision primitive before Java 20's Float16 class"),
        "bfloat16": ("short", "LOSSY", "no bfloat16 type"),
        "decimal": ("java.math.BigDecimal", "EXACT", ""),
        "rational": ("record OaifRational(java.math.BigInteger numerator,"
                     " java.math.BigInteger denominator) {}", "LOSSY",
                     "exact pair of arbitrary-precision integers; the declared word is carried by check"),
    },
    "Kotlin": {
        "bool": ("Boolean", "EXACT", ""), "unit": ("Unit", "EXACT", ""),
        "int8": ("Byte", "EXACT", ""), "int16": ("Short", "EXACT", ""),
        "int32": ("Int", "EXACT", ""), "int64": ("Long", "EXACT", ""),
        "uint8": ("Short", "LOSSY", "no unsigned byte in the published vocabulary"),
        "uint16": ("Int", "LOSSY", "no unsigned short"), "uint32": ("Long", "LOSSY", "no unsigned int"),
        "uint64": ("ULong", "LOSSY", "unsigned long is an experimental api in this target"),
        "float32": ("Float", "EXACT", ""), "float64": ("Double", "EXACT", ""),
        "float16": ("Short", "LOSSY", "no half-precision type"), "bfloat16": ("Short", "LOSSY",
                                                                              "no bfloat16 type"),
        "decimal": ("java.math.BigDecimal", "EXACT", ""),
        "rational": ("data class OaifRational(val numerator: java.math.BigInteger,"
                     " val denominator: java.math.BigInteger)", "LOSSY", "exact pair; word bounded by check"),
    },
    "C#": {
        "bool": ("bool", "EXACT", ""), "unit": ("(", "EXACT", ""),
        "int8": ("sbyte", "EXACT", ""), "int16": ("short", "EXACT", ""),
        "int32": ("int", "EXACT", ""), "int64": ("long", "EXACT", ""),
        "uint8": ("byte", "EXACT", ""), "uint16": ("ushort", "EXACT", ""),
        "uint32": ("uint", "EXACT", ""), "uint64": ("ulong", "EXACT", ""),
        "float32": ("float", "EXACT", ""), "float64": ("double", "EXACT", ""),
        "float16": ("ushort", "LOSSY", "no half-precision type; carried as raw bits"),
        "bfloat16": ("ushort", "LOSSY", "no bfloat16 type before net 7; carried as raw bits"),
        "decimal": ("decimal", "EXACT", ""),
        "rational": ("readonly record struct OaifRational(System.Numerics.BigInteger Numerator,"
                     " System.Numerics.BigInteger Denominator);", "LOSSY", "exact pair; word bounded by check"),
    },
    "JavaScript": {
        "bool": ("boolean", "EXACT", ""), "unit": ("null", "EXACT", ""),
        **{f"int{n}": ("BigInt", "LOSSY", f"javascript number is binary64, so the declared {n}-bit "
                                          "integer is carried as BigInt and bounded by check")
           for n in (8, 16, 32, 64)},
        **{f"uint{n}": ("BigInt", "LOSSY", f"the declared {n}-bit word is carried as BigInt and "
                                           "bounded by check") for n in (8, 16, 32, 64)},
        "float32": ("Number", "LOSSY", "no binary32 storage; the value is held as a double and the "
                                       "declared grid is not represented"),
        "float64": ("Number", "EXACT", ""),
        "float16": ("BigInt", "LOSSY", "carried as the raw bit pattern"),
        "bfloat16": ("BigInt", "LOSSY", "carried as the raw bit pattern"),
        "decimal": (None, None, "javascript has no exact decimal type and no standard bigint scale,"
                                " so a declared decimal would round"),
        "rational": ("{numerator: BigInt, denominator: BigInt}", "LOSSY",
                     "exact ratio of bigints; no reduction enforced by the type"),
    },
    "TypeScript": {
        "bool": ("boolean", "EXACT", ""), "unit": ("null", "EXACT", ""),
        **{f"{p}{n}": ("bigint", "LOSSY", f"the declared {p}{n} word is carried as bigint and "
                                          "bounded by check")
           for p in ("int", "uint") for n in (8, 16, 32, 64)},
        "float32": ("number", "LOSSY", "no binary32 storage; held as a double"),
        "float64": ("number", "EXACT", ""),
        "float16": ("bigint", "LOSSY", "carried as the raw bit pattern"),
        "bfloat16": ("bigint", "LOSSY", "carried as the raw bit pattern"),
        "decimal": (None, None, "typescript has no exact decimal type"),
        "rational": ("OaifRational", "LOSSY", "exact pair of bigints; reduction is not a type property"),
    },
    "Go": {
        "bool": ("bool", "EXACT", ""), "unit": ("struct{}", "EXACT", ""),
        "int8": ("int8", "EXACT", ""), "int16": ("int16", "EXACT", ""),
        "int32": ("int32", "EXACT", ""), "int64": ("int64", "EXACT", ""),
        "uint8": ("uint8", "EXACT", ""), "uint16": ("uint16", "EXACT", ""),
        "uint32": ("uint32", "EXACT", ""), "uint64": ("uint64", "EXACT", ""),
        "float32": ("float32", "EXACT", ""), "float64": ("float64", "EXACT", ""),
        "float16": (None, None, "go names no half-precision type in the standard library"),
        "bfloat16": (None, None, "go names no bfloat16 type"),
        "decimal": (None, None, "go names no exact decimal type; math/big.Float is binary"),
        "rational": ("type OaifRational struct { Numerator, Denominator *big.Int }", "LOSSY",
                     "exact pair of big.Int values; the declared word is carried by check"),
    },
    "Swift": {
        "bool": ("Bool", "EXACT", ""), "unit": ("Void", "EXACT", ""),
        "int8": ("Int8", "EXACT", ""), "int16": ("Int16", "EXACT", ""),
        "int32": ("Int32", "EXACT", ""), "int64": ("Int64", "EXACT", ""),
        "uint8": ("UInt8", "EXACT", ""), "uint16": ("UInt16", "EXACT", ""),
        "uint32": ("UInt32", "EXACT", ""), "uint64": ("UInt64", "EXACT", ""),
        "float32": ("Float", "EXACT", ""), "float64": ("Double", "EXACT", ""),
        "float16": ("UInt16", "LOSSY", "swift names no half-precision type; carried as raw bits"),
        "bfloat16": ("UInt16", "LOSSY", "swift names no bfloat16 type; carried as raw bits"),
        "decimal": (None, None, "swift has no exact decimal type in the standard library"),
        "rational": ("struct OaifRational { var numerator: Int64; var denominator: Int64 }", "LOSSY",
                     "exact pair, bounded by Int64"),
    },
    "WebAssembly": {
        # The core wasm value model is i32, i64, f32, f64 and v128. Nothing else is a value, so
        # every wider semantic is carried through memory as bytes with the loss named.
        "bool": ("i32", "LOSSY", "wasm has no boolean value type; 0 and 1 stand for the two states"),
        "unit": ("", "EXACT", "no result"),
        "int8": ("i32", "LOSSY", "no 8-bit integer type; sign extension is the module's own rule"),
        "int16": ("i32", "LOSSY", "no 16-bit integer type"),
        "int32": ("i32", "EXACT", ""), "int64": ("i64", "EXACT", ""),
        "uint8": ("i32", "LOSSY", "no unsigned 8-bit type; the word is not a type property"),
        "uint16": ("i32", "LOSSY", "no unsigned 16-bit type"),
        "uint32": ("i32", "LOSSY", "i32 is signed in the core language; the word is carried by mask"),
        "uint64": ("i64", "LOSSY", "i64 is signed in the core language"),
        "float32": ("f32", "EXACT", ""), "float64": ("f64", "EXACT", ""),
        "float16": (None, None, "core wasm names no half-precision value type"),
        "bfloat16": (None, None, "core wasm names no bfloat16 value type"),
        "decimal": (None, None, "core wasm names no exact decimal value type"),
        "rational": (None, None, "a rational is two integers, and wasm has no aggregate value type "
                                 "to carry a pair through a signature without an interface type"),
    },
    "WIT/WASI": {
        "bool": ("bool", "EXACT", ""), "unit": ("()", "EXACT", ""),
        "int8": ("s8", "EXACT", ""), "int16": ("s16", "EXACT", ""), "int32": ("s32", "EXACT", ""),
        "int64": ("s64", "EXACT", ""), "uint8": ("u8", "EXACT", ""),
        "uint16": ("u16", "EXACT", ""), "uint32": ("u32", "EXACT", ""), "uint64": ("u64", "EXACT", ""),
        "float32": ("f32", "EXACT", ""),
        "float64": ("f64", "EXACT", ""),
        "float16": (None, None, "the wit idl names no half-precision type"),
        "bfloat16": (None, None, "the wit idl names no bfloat16 type"),
        "decimal": (None, None, "the wit idl names no exact decimal type"),
        "rational": ("record oaif-rational { numerator: s64, denominator: s64 }", "LOSSY",
                     "exact pair; the wit idl has no rational type and the pair is bounded by s64"),
    },
}

# Structural kinds. A note of "" means the construct is carried as declared.
KIND_MAP: dict[str, dict[str, tuple[str, str, str]]] = {
    "C": {
        "scalar": ("typedef", "EXACT", ""), "text": ("char array plus a length", "EXACT",
                                                     "max_bytes is a declared bound the header states "
                                                     "as a constant, not a type property"),
        "bytes": ("uint8_t array plus a length", "EXACT", ""), "record": ("struct", "EXACT", ""),
        "enum": ("enum", "EXACT", ""), "union": ("tagged struct holding a union", "EXACT", ""),
        "sequence": ("counted array", "LOSSY", "max_items is a bound the emitted check applies; "
                                              "the type itself is an unbounded pointer"),
        "array": ("fixed C array of the declared length", "EXACT", ""),
        "map": ("counted array of key/value pairs", "LOSSY", "the declared key byte bound and the "
                                                             "item ceiling are checks, not type properties"),
        "nullable": ("pointer, where NULL denotes absent", "EXACT", ""),
        "tensor": ("flat array plus the declared shape", "LOSSY", "the shape is a constant list; the "
                                                                  "type carries no rank"),
        "external": (None, None, "an external type names a foreign artifact this SDK does not own, "
                                 "so no C declaration is emitted for it"),
    },
    "C++": {
        "scalar": ("using alias", "EXACT", ""), "text": ("std::string", "EXACT", ""),
        "bytes": ("std::vector<uint8_t>", "EXACT", ""), "record": ("struct", "EXACT", ""),
        "enum": ("enum class", "EXACT", ""), "union": ("std::variant", "EXACT", ""),
        "sequence": ("std::vector", "LOSSY", "the item ceiling is a check, not a container property"),
        "array": ("std::array of the declared length", "EXACT", ""),
        "map": ("std::vector of pairs", "LOSSY", "the key byte bound and item ceiling are checks"),
        "nullable": ("std::optional", "EXACT", ""),
        "tensor": ("std::vector plus a documented shape", "LOSSY", "rank is not a type property"),
        "external": (None, None, "a foreign artifact's schema is not this SDK's to declare"),
    },
    "Rust": {
        "scalar": ("type alias", "EXACT", ""), "text": ("String", "EXACT", ""),
        "bytes": ("Vec<u8>", "EXACT", ""), "record": ("struct", "EXACT", ""),
        "enum": ("enum with explicit discriminants", "EXACT", ""),
        "union": ("enum", "EXACT", ""), "sequence": ("Vec", "LOSSY", "max_items is a check"),
        "array": ("[T; N] of the declared length", "EXACT", ""),
        "map": ("Vec<(String, T)>", "LOSSY", "key byte bound and item ceiling are checks"),
        "nullable": ("Option<T>", "EXACT", ""),
        "tensor": ("Vec plus a documented shape", "LOSSY", "rank is not a type property"),
        "external": (None, None, "a foreign artifact's schema is not this SDK's to declare"),
    },
    "Python": {
        "scalar": ("type alias", "EXACT", ""), "text": ("str", "EXACT", ""),
        "bytes": ("bytes", "EXACT", ""), "record": ("dataclass", "EXACT", ""),
        "enum": ("IntEnum", "EXACT", ""), "union": ("tagged dataclass", "EXACT", ""),
        "sequence": ("list", "LOSSY", "max_items is a check"),
        "array": ("tuple of the declared length", "EXACT", ""),
        "map": ("dict", "LOSSY", "key byte bound and item ceiling are checks"),
        "nullable": ("Optional[T]", "EXACT", ""),
        "tensor": ("list plus a documented shape", "LOSSY", "rank is not a type property"),
        "external": (None, None, "a foreign artifact's schema is not this SDK's to declare"),
    },
    "Java": {
        "scalar": ("field declaration", "EXACT", ""), "text": ("String", "EXACT", ""),
        "bytes": ("byte[]", "EXACT", ""), "record": ("record", "EXACT", ""),
        "enum": ("enum", "EXACT", ""), "union": ("sealed interface with one record per variant",
                                                 "EXACT", ""),
        "sequence": ("java.util.List", "LOSSY", "max_items is a check"),
        "array": ("array of the declared length", "EXACT", ""),
        "map": ("java.util.LinkedHashMap", "LOSSY", "key byte bound and item ceiling are checks"),
        "nullable": ("reference holding null", "LOSSY", "java has no type-level distinction between "
                                                        "absent and null"),
        "tensor": ("flat array plus a documented shape", "LOSSY", "rank is not a type property"),
        "external": (None, None, "a foreign artifact's schema is not this SDK's to declare"),
    },
    "Kotlin": {
        "scalar": ("typealias", "EXACT", ""), "text": ("String", "EXACT", ""),
        "bytes": ("ByteArray", "EXACT", ""), "record": ("data class", "EXACT", ""),
        "enum": ("enum class with codes", "EXACT", ""), "union": ("sealed class", "EXACT", ""),
        "sequence": ("List", "LOSSY", "max_items is a check"),
        "array": ("Array of the declared length", "EXACT", ""),
        "map": ("LinkedHashMap", "LOSSY", "key byte bound and item ceiling are checks"),
        "nullable": ("T?", "EXACT", ""),
        "tensor": ("flat list plus a documented shape", "LOSSY", "rank is not a type property"),
        "external": (None, None, "a foreign artifact's schema is not this SDK's to declare"),
    },
    "C#": {
        "scalar": ("field declaration", "EXACT", ""), "text": ("string", "EXACT", ""),
        "bytes": ("byte[]", "EXACT", ""), "record": ("record", "EXACT", ""),
        "enum": ("enum with explicit values", "EXACT", ""),
        "union": ("abstract record with one derived record per variant", "LOSSY",
                  "c# records have no sum type, so the discriminator is a stored field"),
        "sequence": ("IReadOnlyList", "LOSSY", "max_items is a check"),
        "array": ("array of the declared length", "EXACT", ""),
        "map": ("Dictionary", "LOSSY", "key byte bound and item ceiling are checks; insertion order "
                                       "is not a dictionary property"),
        "nullable": ("T?", "EXACT", ""),
        "tensor": ("flat array plus a documented shape", "LOSSY", "rank is not a type property"),
        "external": (None, None, "a foreign artifact's schema is not this SDK's to declare"),
    },
    "JavaScript": {
        "scalar": ("object with a string carrier", "EXACT", ""), "text": ("string", "EXACT", ""),
        "bytes": ("Uint8Array", "EXACT", ""), "record": ("object", "LOSSY",
                                                         "javascript objects carry no declared field "
                                                         "set, so an extra key is not refused by the type"),
        "enum": ("frozen object of codes", "EXACT", ""),
        "union": ("tagged object {tag, value}", "EXACT", ""),
        "sequence": ("Array", "LOSSY", "max_items is a check"),
        "array": ("Array of the declared length", "LOSSY", "length is checked, not typed"),
        "map": ("Map", "LOSSY", "key byte bound and item ceiling are checks"),
        "nullable": ("null", "LOSSY", "javascript collapses absent and null into one value unless the "
                                      "emitted check distinguishes them"),
        "tensor": ("flat Array plus a documented shape", "LOSSY", "rank is not a type property"),
        "external": (None, None, "a foreign artifact's schema is not this SDK's to declare"),
    },
    "TypeScript": {
        "scalar": ("type alias", "EXACT", ""), "text": ("string", "EXACT", ""),
        "bytes": ("Uint8Array", "EXACT", ""),
        "record": ("interface", "LOSSY", "typescript interfaces are erased at run time, so an extra "
                                         "key is refused by no emitted code"),
        "enum": ("const object with a literal union", "EXACT", ""),
        "union": ("discriminated union", "EXACT", ""),
        "sequence": ("ReadonlyArray", "LOSSY", "max_items is a check"),
        "array": ("tuple of the declared length", "EXACT", ""),
        "map": ("Map", "LOSSY", "key byte bound and item ceiling are checks"),
        "nullable": ("T | null", "EXACT", ""),
        "tensor": ("flat array plus a documented shape", "LOSSY", "rank is not a type property"),
        "external": (None, None, "a foreign artifact's schema is not this SDK's to declare"),
    },
    "Go": {
        "scalar": ("type alias", "EXACT", ""), "text": ("string", "EXACT", ""),
        "bytes": ("[]byte", "EXACT", ""), "record": ("struct", "EXACT", ""),
        "enum": ("named integer type with constants", "LOSSY", "go has no enum type, so any value of "
                                                               "the named integer type is admitted"),
        "union": ("interface with one struct per variant", "EXACT", ""),
        "sequence": ("slice", "LOSSY", "max_items is a check"),
        "array": ("[N]T of the declared length", "EXACT", ""),
        "map": ("map[string]T", "LOSSY", "go maps have no defined iteration order, so the canonical "
                                         "key sort is applied by the emitted writer, not by the type"),
        "nullable": ("pointer", "LOSSY", "go has no type-level optional distinct from a nil pointer"),
        "tensor": ("flat slice plus a documented shape", "LOSSY", "rank is not a type property"),
        "external": (None, None, "a foreign artifact's schema is not this SDK's to declare"),
    },
    "Swift": {
        "scalar": ("typealias", "EXACT", ""), "text": ("String", "EXACT", ""),
        "bytes": ("Data", "EXACT", ""), "record": ("struct", "EXACT", ""),
        "enum": ("enum with raw codes", "EXACT", ""), "union": ("enum with associated values",
                                                                "EXACT", ""),
        "sequence": ("Array", "LOSSY", "max_items is a check"),
        "array": ("Array of the declared length, checked", "LOSSY", "swift has no length-typed array"),
        "map": ("Dictionary", "LOSSY", "key byte bound and item ceiling are checks; ordering is not "
                                       "a dictionary property"),
        "nullable": ("T?", "EXACT", ""),
        "tensor": ("flat array plus a documented shape", "LOSSY", "rank is not a type property"),
        "external": (None, None, "a foreign artifact's schema is not this SDK's to declare"),
    },
    "WebAssembly": {
        # A module carries no type declarations, so the whole interface limb is refused here and the
        # tree states the contract through data segments and exported accessors instead.
        "scalar": (None, None, "core wasm exports no scalar type declaration; only i32, i64, f32 and "
                               "f64 cross a signature"),
        "text": (None, None, "wasm has no string type; text lives in linear memory under an ABI this "
                             "module does not own"),
        "bytes": ("linear memory region", "LOSSY", "the region's bounds are an ABI convention, not a "
                                                   "type"),
        "record": (None, None, "core wasm has no aggregate value type"),
        "enum": (None, None, "core wasm has no enum type"),
        "union": (None, None, "core wasm has no sum type"),
        "sequence": (None, None, "core wasm has no list type"),
        "array": (None, None, "core wasm has no array value type"),
        "map": (None, None, "core wasm has no map type"),
        "nullable": (None, None, "core wasm has no optional type"),
        "tensor": (None, None, "v128 holds one lane vector, not a declared rank"),
        "external": (None, None, "a foreign artifact's schema is not this SDK's to declare"),
    },
    "WIT/WASI": {
        "scalar": ("type alias", "EXACT", ""), "text": ("string", "EXACT", ""),
        "bytes": ("list<u8>", "EXACT", ""), "record": ("record", "EXACT", ""),
        "enum": ("enum", "EXACT", ""), "union": ("variant", "EXACT", ""),
        "sequence": ("list", "LOSSY", "the wit idl carries no maximum length on a list"),
        "array": ("list", "LOSSY", "the wit idl has no fixed-length list type"),
        "map": ("list<tuple<string, T>>", "LOSSY", "the wit idl has no map type, so key uniqueness "
                                                   "is stated rather than typed"),
        "nullable": ("option<T>", "EXACT", ""),
        "tensor": ("list plus a documented shape", "LOSSY", "rank is not a type property"),
        "external": (None, None, "a foreign artifact's schema is not this SDK's to declare"),
    },
}

# Contract limbs a language SDK does not carry, with the reason the manifest discloses. Stated here
# once so every tree discloses the same set and a reader can see what the SDK is not.
NOT_EXPRESSED = (
    ("profiles", "A profile is a declaration about deployment, not about a value type, so no "
                 "target-language declaration holds it."),
    ("facets", "Facet fields rule timing, delivery, resource and trust obligations over a "
               "declaration. No language type expresses them, so the SDK states the declared "
               "bounds it can carry and leaves the rest to the checker."),
    ("extensions", "An extension namespace is carried by the contract document, and an unknown "
                   "mandatory extension is refused by the checker before any SDK is generated."),
    ("description", "Prose is not a declaration; the contract identity travels instead."),
)

# The value class this generator round-trips. Values outside it are refused rather than rendered,
# because a language emitter that silently escaped or reordered would stop being a byte proof.
VALUE_CLASS = "escape-free strings, null, objects with plain-ascii keys and arrays of those"


def sha256_hex(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def normalise_value(node, where: str):
    """Reduce a review value document to the closed carrier class this generator can render.

    Every branch either returns a node in that class or refuses. Quoted exact quantities stay
    strings, which is what the profile already requires of a range endpoint and an integer token,
    so no language has to reproduce a decimal renderer to round-trip the value.
    """
    if node is None:
        return None
    if isinstance(node, str):
        if not node.isascii() or any(ord(ch) < 0x20 or ch in "\"\\" for ch in node):
            fail(where, f"the value {node[:24]!r} is outside the carrier class this generator "
                        f"round-trips ({VALUE_CLASS}); an escape would make the emitted byte proof "
                        "language-dependent")
        return node
    if isinstance(node, bool):
        fail(where, "a boolean literal is outside the carrier class this generator round-trips")
    if isinstance(node, (int, float)):
        fail(where, f"the unquoted numeric token {node!r} is outside the carrier class; the profile "
                    "writes an exact quantity as a string, so quote it rather than widening the class")
    if isinstance(node, list):
        return [normalise_value(node[index], f"{where}[{index}]") for index in range(len(node))]
    if isinstance(node, dict):
        out = {}
        for key in sorted(node):
            if not isinstance(key, str) or not key.isascii() or not re.fullmatch(r"[A-Za-z0-9_]+", key):
                fail(f"{where}.{key}", "an object key outside [A-Za-z0-9_]+ is refused because the "
                                       "emitted reader would have to unescape it")
            out[key] = normalise_value(node[key], f"{where}.{key}")
        return out
    fail(where, f"a review value node of type {type(node).__name__} is outside the carrier class")


def contract_surface(doc: dict) -> dict:
    """The declarations an SDK carries, resolved through the contract's own type graph.

    Types are ordered by name so the emission order never follows dictionary insertion order, and
    the member list is the contract's member list. A construct the target language does not map is
    refused by the caller once per language, so the refusal names the language it belongs to.
    """
    types = doc.get("types", {})
    surface = {"types": {}, "members": {}}
    for name in sorted(types):
        spec = types[name]
        kind = spec["kind"]
        if kind not in KIND_FIELDS:
            fail(f"types.{name}", f"the schema admits no type kind {kind!r}")
        surface["types"][name] = {"kind": kind, "spec": spec}
    for name in sorted(doc["members"]):
        member = doc["members"][name]
        surface["members"][name] = {"kind": member["kind"],
                                    "type": member.get("type"),
                                    "input": member.get("input"),
                                    "output": member.get("output"),
                                    "access": member.get("access")}
    return surface


def resolve(surface: dict, slug: str) -> tuple[list, list]:
    """Every construct the contract declares, each with the target language's disposition.

    Returns (mappings, refusals). A primitive or kind with no table entry is a refusal; the generator
    then either reports the tree as refused or, for the declaration-only limb, omits nothing silently.
    """
    language = BY_SLUG[slug]["language"]
    mappings, refusals = [], []
    seen_primitives = set()

    def referenced(name):
        if name in PRIMITIVES:
            seen_primitives.add(name)

    for type_name, entry in sorted(surface["types"].items()):
        spec = entry["spec"]
        kind = entry["kind"]
        table = KIND_MAP[language].get(kind)
        if table is None or table[0] is None:
            refusals.append({"construct": f"type kind {kind}", "declared_by": f"types.{type_name}",
                             "reason": (table or ("", "", "no mapping row for this kind"))[2]})
        else:
            mappings.append({"construct": kind, "declared_by": f"types.{type_name}",
                             "target": table[0], "disposition": table[1], "disclosed_loss": table[2]})
        for child in child_types(spec):
            referenced(child)
    for member_name, member in sorted(surface["members"].items()):
        for slot in ("type", "input", "output"):
            if member.get(slot):
                referenced(member[slot])
    for primitive in sorted(seen_primitives):
        table = PRIMITIVE_MAP[language].get(primitive)
        if table is None or table[0] is None:
            refusals.append({"construct": f"primitive {primitive}",
                             "declared_by": "the contract's member or type declarations",
                             "reason": (table or ("", "", "no mapping row for this primitive"))[2]})
        else:
            mappings.append({"construct": primitive, "declared_by": "a declared member or type",
                             "target": table[0], "disposition": table[1],
                             "disclosed_loss": table[2]})
    return mappings, refusals


def child_types(spec: dict) -> list[str]:
    """The type names one declaration refers to, whatever kind it is."""
    out = []
    for slot in ("base", "items", "value", "values", "element"):
        child = spec.get(slot)
        if isinstance(child, str):
            out.append(child)
    for slot in ("variants", "fields"):
        nested = spec.get(slot)
        if isinstance(nested, dict):
            for item in nested.values():
                if isinstance(item, str):
                    out.append(item)
                elif isinstance(item, dict) and isinstance(item.get("type"), str):
                    out.append(item["type"])
    return out


def manifest(slug: str, doc: dict, source_rel: str, files: dict[str, str],
             mappings: list, refusals: list, value_document: dict | None) -> dict:
    """The record one tree carries: what was emitted, from what, and what it does not hold."""
    entry = BY_SLUG[slug]
    artifacts = {name: {"octets": len(body.encode("utf-8")),
                        "sha256": sha256_hex(body.encode("utf-8"))}
                 for name, body in sorted(files.items())}
    losses = sorted((row for row in mappings if row["disposition"] == "LOSSY"),
                    key=lambda row: (row["construct"], row["declared_by"]))
    record = {
        "artifacts": artifacts,
        "carrier_class": VALUE_CLASS,
        "contract": {"format": doc["format"], "id": doc["id"], "sha256": digest(doc),
                     "source": source_rel, "version": doc["version"]},
        "declared_constructs": len(mappings) + len(refusals),
        "format": SDK_FORMAT,
        "generator": {"entry_point": "python -m oaif.sdk build", "module": "oaif/sdk.py",
                      "package_version": __version__},
        "language": entry["language"],
        "losses": losses,
        "mappings": sorted(mappings, key=lambda row: (row["construct"], row["declared_by"])),
        "not_expressed": [{"limb": limb, "reason": reason} for limb, reason in NOT_EXPRESSED],
        "refusals": sorted(refusals, key=lambda row: row["construct"]),
        "round_trip": ({"carrier": ROUND_TRIP_CARRIER,
                        "octets": len(canonical(value_document)),
                        "sha256": sha256_hex(canonical(value_document)),
                        "source": SOURCE_VALUE} if value_document else
                       {"carrier": "none", "reason": "the contract declares no member this tree "
                                                     "round-trips"}),
        "slug": slug,
        "toolchain": {"compile_commands": list(entry["compile"]),
                      "measured_on_this_host": False,
                      "name": entry["toolchain"],
                      "status": "GENERATED_NOT_COMPILED",
                      "why": "the generator states no build fact: a build claim needs the toolchain "
                             "to have run, and no build evidence is committed for this tree"},
    }
    return json.loads(canonical(dict(record, scope=scope_of(doc, source_rel))))


# --------------------------------------------------------------------------------------------
# The carrier shape the round-trip is built over. One record field resolves to exactly one carrier,
# and a field whose declaration resolves to no carrier is refused rather than approximated, because
# an approximated field would make the emitted byte proof meaningless.
# --------------------------------------------------------------------------------------------
CARRIERS = ("string", "optional_string", "string_list", "string_map", "tagged")
MAX_RECORD_FIELDS = 32


def carrier_of(doc: dict, type_name: str, where: str) -> dict:
    """Resolve one declared type to the carrier its values arrive as.

    Exact quantities in this profile are strings, which is what lets a generated program reproduce
    canonical bytes without reimplementing a decimal renderer in thirteen languages.
    """
    types = doc.get("types", {})
    name = type_name
    seen = 0
    while name not in PRIMITIVES:
        spec = types.get(name)
        if spec is None:
            fail(where, f"the contract refers to {name!r}, which it does not declare")
        kind = spec["kind"]
        if kind == "nullable":
            inner = spec["value"]
            if inner in PRIMITIVES or types.get(inner, {}).get("kind") == "text":
                return {"carrier": "optional_string", "bound": None, "declared_as": kind,
                        "name": name}
            fail(where, f"nullable {inner!r} is outside the carrier set this generator emits")
        if kind == "sequence":
            return {"carrier": "string_list", "bound": spec["max_items"], "declared_as": kind,
                    "name": name}
        if kind == "array":
            return {"carrier": "string_list", "bound": spec["length"], "declared_as": kind,
                    "name": name}
        if kind == "map":
            return {"carrier": "string_map", "bound": spec["max_items"], "declared_as": kind,
                    "name": name}
        if kind == "union":
            return {"carrier": "tagged", "bound": None, "declared_as": kind, "name": name,
                    "tags": sorted(spec["variants"])}
        if kind == "text":
            return {"carrier": "string", "bound": spec["max_bytes"], "declared_as": kind,
                    "name": name}
        if kind == "bytes":
            return {"carrier": "string", "bound": spec["max_bytes"], "declared_as": kind,
                    "name": name}
        if kind in ("scalar", "enum"):
            return {"carrier": "string", "bound": None, "declared_as": kind, "name": name}
        fail(where, f"kind {kind!r} has no carrier this generator emits; the field is refused, not "
                    "dropped")
    return {"carrier": "string", "bound": None, "declared_as": "primitive", "name": name}


def roundtrip_shape(doc: dict, value_document: dict) -> dict:
    """The record the generated programs build, encode, decode and compare.

    The member chosen is the contract's first declared member whose type is a record, so the choice
    follows the document rather than a name written into this module.
    """
    types = doc.get("types", {})
    record_name = None
    member_name = None
    for name in sorted(doc["members"]):
        member = doc["members"][name]
        target = member.get("type") or member.get("output")
        if target in types and types[target]["kind"] == "record":
            record_name, member_name = target, name
            break
    if record_name is None:
        fail("sdk", "no member of this contract is a declared record, so no record round-trip is "
                    "generated; the refusal is stated rather than reported as a passing tree")
    fields = []
    declarations = types[record_name]["fields"]
    for field in sorted(declarations):
        spec = declarations[field]
        carrier = carrier_of(doc, spec["type"], f"types.{record_name}.{field}")
        carrier["field"] = field
        carrier["required"] = bool(spec.get("required", True))
        fields.append(carrier)
    if len(fields) > MAX_RECORD_FIELDS:
        fail("sdk", f"record {record_name} declares {len(fields)} fields, past the "
                    f"{MAX_RECORD_FIELDS} the emitted programs carry")
    if value_document["type"] != record_name:
        fail("sdk", f"the supplied review value types {value_document['type']!r}, which is not the "
                    f"record {record_name!r} the tree round-trips")
    value = normalise_value(value_document["value"], "value.value")
    if set(value) != {field["field"] for field in fields}:
        fail("sdk", "the review value's field set differs from the declared record's, so the byte "
                    "proof would not be about this contract")
    return {"member": member_name, "record": record_name, "fields": fields, "value": value}


def value_nodes(shape: dict) -> int:
    """How many rendered nodes the value holds -- the bound the static C program is sized to."""
    count = 1
    for field in shape["fields"]:
        node = shape["value"][field["field"]]
        count += 1
        if isinstance(node, list):
            count += len(node)
        elif isinstance(node, dict):
            count += len(node)
            for item in node.values():
                count += 1 if not isinstance(item, dict) else len(item)
    return count


# --------------------------------------------------------------------------------------------
# Emitters. Each returns {file name: text} for one tree. Nothing here reads a clock, the environment
# or the filesystem: the inputs are the contract document, the review value and the language rows
# above, so two calls over one contract answer with the same bytes.
# --------------------------------------------------------------------------------------------
def _identity(doc: dict) -> dict:
    return {"id": doc["id"], "version": doc["version"], "sha256": digest(doc),
            "format": doc["format"]}


def _check_literal(text: str, where: str) -> str:
    """Values arrive escape-free, so one quoting rule holds across all thirteen targets."""
    if any(ch in ('"', "\\", "\r", "\n", "\t") for ch in text):
        fail(where, f"{text!r} needs an escape, which the emitted programs refuse to invent")
    if not text.isascii():
        fail(where, f"{text!r} is not ascii, so a byte-level spelling would depend on the target's "
                    "own text encoding")
    return text


def spell(value, field: str) -> str:
    """The canonical JSON spelling of one review value node, in this profile's compact form."""
    if value is None:
        return "null"
    if isinstance(value, str):
        return '"' + _check_literal(value, field) + '"'
    if isinstance(value, list):
        return "[" + ",".join(spell(item, field) for item in value) + "]"
    if isinstance(value, dict):
        return "{" + ",".join(f'"{_check_literal(key, field)}":{spell(value[key], field)}'
                              for key in sorted(value)) + "}"
    fail(field, f"a node of type {type(value).__name__} is outside the carrier class")


def document_spelling(shape: dict, ident: dict, value_format: str) -> str:
    """The whole review value document as canonical bytes, rebuilt from the shape.

    The generated programs are sized from this and the caller refuses it if it disagrees with
    oaif.contract.canonical, so a generator that mis-spelled a field could not silently produce a
    tree whose byte proof was about something else.
    """
    inner = ",".join(f'"{field["field"]}":{spell(shape["value"][field["field"]], field["field"])}'
                     for field in shape["fields"])
    return ('{"format":"' + _check_literal(value_format, "format") + '","type":"'
            + _check_literal(shape["record"], "type") + '","value":{' + inner + "}}")


def _decl_lines(doc: dict, surface: dict) -> list[tuple[str, str, str]]:
    """The contract's named types, so a source file alone states what it was built from."""
    lines = []
    for name in sorted(surface["types"]):
        entry = surface["types"][name]
        kind, spec = entry["kind"], entry["spec"]
        if kind == "text" or kind == "bytes":
            detail = f"max_bytes {spec['max_bytes']}"
        elif kind == "nullable":
            detail = f"of {spec['value']}"
        elif kind == "sequence":
            detail = f"items {spec['items']}, max_items {spec['max_items']}"
        elif kind == "array":
            detail = f"items {spec['items']}, length {spec['length']}"
        elif kind == "map":
            detail = (f"values {spec['values']}, max_items {spec['max_items']}, "
                      f"max_key_bytes {spec['max_key_bytes']}")
        elif kind == "scalar":
            detail = f"base {spec['base']}"
        elif kind == "enum":
            detail = "codes " + ", ".join(f"{key}={spec['values'][key]}"
                                         for key in sorted(spec["values"]))
        elif kind == "union":
            detail = "variants " + ", ".join(sorted(spec["variants"]))
        elif kind == "record":
            detail = "fields " + ", ".join(sorted(spec["fields"]))
        else:
            detail = ""
        lines.append((name, kind, detail))
    return lines


def _header(title: str, doc: dict, mappings: list, refusals: list, note: str,
           comment: str) -> list[str]:
    """Provenance every tree states, including what the language does not carry."""
    exact = [row for row in mappings if row["disposition"] == "EXACT"]
    lossy = [row for row in mappings if row["disposition"] == "LOSSY"]
    lines = [f"{comment} {title}", comment,
             f"{comment} Generated by oaif/sdk.py. Regenerate with `python -m oaif.sdk build`.",
             f"{comment} Do not edit: manifest.json pins the digest of this file, so a hand edit is",
             f"{comment} drift the checker refuses rather than a change it accepts.", comment,
             f"{comment} Contract  : {doc['id']} {doc['version']}",
             f"{comment} Digest    : {digest(doc)}",
             f"{comment} Source    : {SOURCE_CONTRACT} -- scope {SCOPE_CLASS}: one example contract is projected, no collection identity is emitted, and no kit claims equivalence or qualification",
             f"{comment} Format    : {SDK_FORMAT}",
             f"{comment} Note      : {note}", comment,
             f"{comment} Carried exactly   : {len(exact)} declared constructs",
             f"{comment} Carried with loss : {len(lossy)} declared constructs, each named below and",
             f"{comment}                     listed in manifest.json -- never dropped in silence",
             f"{comment} Refused           : {len(refusals)} declared constructs, named below"]
    for row in lossy:
        lines.append(f"{comment}   LOSSY   {row['construct']} [{row['declared_by']}]: "
                     f"{row['disclosed_loss']}")
    for row in refusals:
        lines.append(f"{comment}   REFUSED {row['construct']} [{row['declared_by']}]: {row['reason']}")
    return lines


def _fields(shape: dict) -> list:
    return shape["fields"]


# --------------------------------------------------------------------------------------------
# Tree assembly and verification. The emitters write text per language; this is the join that
# turns one contract plus one review value into one committed tree, and the check that reads a
# committed tree back against its own manifest.
# --------------------------------------------------------------------------------------------
def build_tree(slug: str, doc: dict, value_document: dict) -> tuple[dict[str, str], dict]:
    """One language tree: {file name: source text} and the manifest that pins it.

    A pure function of (slug, contract, review value): no clock, no host, no environment. The
    generator's own spelling of the review value must equal `oaif.contract.canonical`'s bytes or
    the build refuses, so a tree can never pin a byte proof the reference checker disagrees with.
    """
    from .sdk_emitters import emit_contract, emit_roundtrip
    if slug not in BY_SLUG:
        fail("sdk", f"{slug!r} is not one of the mission's language rows")
    entry = BY_SLUG[slug]
    surface = contract_surface(doc)
    mappings, refusals = resolve(surface, slug)
    shape = roundtrip_shape(doc, value_document)
    value_format = value_document["format"]
    document = canonical(value_document).decode("utf-8")
    spelling = document_spelling(shape, _identity(doc), value_format)
    if spelling != document:
        fail("sdk", f"{slug}: the generator's spelling of the review value disagrees with "
                    "oaif.contract.canonical, so the tree would pin a byte proof that is not "
                    "the reference checker's")
    files = dict(emit_contract(entry["language"], doc, surface, shape, mappings, refusals,
                               value_format))
    files.update(emit_roundtrip(entry["language"], doc, shape, mappings, refusals, value_format,
                                document))
    for name, body in sorted(files.items()):
        if "\r" in body:
            fail("sdk", f"{slug}/{name}: the emitted text carries a carriage return")
    record = manifest(slug, doc, SOURCE_CONTRACT, files, mappings, refusals, value_document)
    return files, record


def manifest_bytes(record: dict) -> bytes:
    """The one committed spelling of a manifest: canonical JSON, one trailing LF."""
    return canonical(record) + b"\n"


# The repository-relative citations a manifest makes about where its declarations came from. Each
# must resolve to a committed file. #412 was this defect: every tree cited sdk/BUILD-EVIDENCE.json,
# a path no revision ever carried, so a reader following the citation reached nothing. Absence is
# recorded as a status token (toolchain.status, toolchain.why) instead of as a dangling reference.
# The third group is optional: a tree whose contract declares no round-trippable member emits a
# carrier of "none" and no source at all.
CITATION_FIELDS = (("contract", "source", True), ("generator", "module", True),
                   ("round_trip", "source", False))


def verify_tree(slug: str, doc: dict, value_document: dict,
                files: dict[str, str], record: dict) -> dict:
    """Refuse a committed tree whose manifest disagrees with the bytes beside it.

    This reads the manifest against the files as committed; it does not re-run the emitters, so
    drift between a hand edit and the pin is refused even when the generator itself moved. The
    determinism limb -- regenerating and comparing bytes -- is tests/test_sdk.py's, not this.
    Citations are read the same way: each must resolve, so a manifest cannot point a reader at an
    artifact the repository never carried.
    """
    entry = BY_SLUG.get(slug)
    if entry is None:
        fail("sdk", f"{slug!r} is not one of the mission's language rows")
    if record.get("format") != SDK_FORMAT:
        fail("sdk", f"{slug}: the manifest carries format {record.get('format')!r}, which is not "
                    f"{SDK_FORMAT!r}")
    if record.get("slug") != slug or record.get("language") != entry["language"]:
        fail("sdk", f"{slug}: the manifest names {record.get('slug')!r} "
                    f"({record.get('language')!r}), not this language row")
    contract_pin = record.get("contract", {})
    if (contract_pin.get("sha256") != digest(doc) or contract_pin.get("id") != doc["id"]
            or contract_pin.get("version") != doc["version"]):
        fail("sdk", f"{slug}: the manifest pins a contract that is not the one supplied")
    for group, field, required in CITATION_FIELDS:
        block = record.get(group, {})
        target = block.get(field)
        if target is None:
            if required:
                fail("sdk", f"{slug}: the manifest carries no {group}.{field} citation, so the "
                            "source of what it declares is unstated")
            continue
        if not isinstance(target, str) or not target:
            fail("sdk", f"{slug}: the manifest's {group}.{field} citation is {target!r}, which is "
                        "not a repository-relative path")
        if not data_path(*target.split("/")).is_file():
            fail("sdk", f"{slug}: the manifest cites {group}.{field} = {target!r}, which resolves to "
                        "no committed file; evidence this tree does not have is stated as a status "
                        "token, not cited as a dangling reference")
    artifacts = record.get("artifacts", {})
    if set(artifacts) != set(files):
        missing = sorted(set(artifacts) - set(files))
        extra = sorted(set(files) - set(artifacts))
        fail("sdk", f"{slug}: the manifest and the tree disagree about which files exist "
                    f"(manifest only: {missing}, tree only: {extra})")
    for name, pin in sorted(artifacts.items()):
        raw = files[name].encode("utf-8")
        if len(raw) != pin["octets"] or sha256_hex(raw) != pin["sha256"]:
            fail("sdk", f"{slug}/{name}: the committed bytes are not the bytes the manifest pins")
    round_trip = record.get("round_trip", {})
    if value_document is not None:
        raw = canonical(value_document)
        if (round_trip.get("carrier") != ROUND_TRIP_CARRIER
                or round_trip.get("sha256") != sha256_hex(raw)
                or round_trip.get("octets") != len(raw)):
            fail("sdk", f"{slug}: the manifest's round-trip digest is not the canonical digest "
                        "of the review value beside it")
    if record.get("toolchain", {}).get("measured_on_this_host") is not False:
        fail("sdk", f"{slug}: the manifest claims a toolchain measurement this generator does not "
                    "make")
    # The scope declaration is gated, not decorative. A tree whose manifest dropped it, widened it to
    # the collection, or narrowed the list of claims it forecloses reads as coverage the campaign does
    # not have, which is the exact misreading owner decision F-2 exists to foreclose.
    if record.get("scope") != scope_of(doc, contract_pin.get("source")):
        fail("sdk", f"{slug}: the manifest's scope declaration is not the one this generator states "
                    "for the contract it pins, so the declared demo scope has been edited or dropped")
    return {"status": "TREE_VERIFIED", "slug": slug, "files": sorted(files),
            "contract_sha256": digest(doc),
            "round_trip_sha256": round_trip.get("sha256")}


def _inputs() -> tuple[dict, dict]:
    doc = validate(load(data_path(*SOURCE_CONTRACT.split("/"))))
    value = json.loads(data_path(*SOURCE_VALUE.split("/")).read_bytes().decode("utf-8"))
    return doc, value


def _export_root(output: str | Path) -> Path:
    root = Path(output).resolve()
    if root.is_relative_to(data_path().resolve()):
        fail("sdk", "the output must be outside the contract repository")
    return root


def build_trees(output: str | Path) -> dict:
    """Write all demonstration trees into a fresh external directory."""
    doc, value = _inputs()
    root = _export_root(output)
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        fail("sdk", "the export directory must be empty")
    root.mkdir(parents=True, exist_ok=True)
    written = []
    for entry in LANGUAGES:
        slug = entry["slug"]
        files, record = build_tree(slug, doc, value)
        directory = root / slug
        directory.mkdir(parents=True, exist_ok=True)
        for name, body in sorted(files.items()):
            (directory / name).write_bytes(body.encode("utf-8"))
        (directory / RECORD_NAME).write_bytes(manifest_bytes(record))
        written.append(slug)
    return {"status": "SDK_TREES_WRITTEN", "languages": len(written), "slugs": written,
            "toolchain": "GENERATED_NOT_COMPILED",
            "note": "the trees are generated sources; no toolchain was run to compile them"}


def verify_trees(output: str | Path) -> dict:
    """Re-read every exported tree against its own manifest and refuse drift."""
    doc, value = _inputs()
    root = _export_root(output)
    if not root.is_dir() or {p.name for p in root.iterdir()} != set(BY_SLUG):
        fail("sdk", "the export must contain exactly the declared language trees")
    results = []
    for entry in LANGUAGES:
        slug = entry["slug"]
        directory = root / slug
        if not directory.is_dir():
            fail("sdk", f"{slug}: no tree was exported for {slug}")
        files = {path.name: path.read_bytes().decode("utf-8")
                 for path in sorted(directory.iterdir())
                 if path.is_file() and path.name != RECORD_NAME and path.name != "__pycache__"}
        record = json.loads((directory / RECORD_NAME).read_bytes().decode("utf-8"))
        results.append(verify_tree(slug, doc, value, files, record)["slug"])
    return {"status": "SDK_TREES_VERIFIED", "languages": len(results), "slugs": results}


# --------------------------------------------------------------------------------------------
# The declared scope of these trees, emitted into every manifest and echoed in every source header.
#
# Owner decision F-2 of 2026-12-22 settled the fork between re-emitting these trees from the
# interface collection and keeping a single-contract demonstration with its scope stated. The
# demonstration was kept, so this block is that statement. It travels with the artifact: `manifest()`
# emits it into all thirteen `sdk/<slug>/manifest.json`, `_header` echoes it into every generated
# source, and `verify_tree` refuses a committed tree whose copy has been dropped or widened.
#
# Nothing here restates a figure about the collection. The collection is not an input to this
# generator -- `build_tree` is a pure function of (slug, contract, review value), and reading a
# directory during generation would break the determinism limb `tests/test_sdk.py` enforces -- so a
# count of what the collection holds would be a copied number with no gate behind it. What the
# generator can say about its own inputs it says from those inputs: one contract is projected, and no
# identity in the collection namespace is. `tests/test_sdk.py` reads the collection's own ids at run
# time and requires each of them absent from every committed tree.
#
# This block used to sit at the end of the module rather than beside `SOURCE_CONTRACT` because four
# committed records cited `oaif/sdk.py` by line number -- :49, :52, :879 and the nested emitter import
# at :914 that `specification/architecture.md` names -- and inserting declarations ahead of them would
# have rotted those citations. Corrected 2026-12-24, measured at 85f69e3: the defence had already
# failed. `SOURCE_CONTRACT` is at :54, `DISPOSITIONS` at :57, the 'Do not edit' emitter line at :884 and
# the nested emitter import at :919, because the module grew from 1,049 lines at b2e702d to 1,140 here;
# :52 never named a symbol at all. Records now cite these by symbol name and
# tests/test_record_locators.py holds any line citation in governance/ownership or governance/relocation
# to the line it claims, so a moved declaration fails a leg instead of quietly misleading a reader.
# Python resolves these names when the functions run, so the order is still a layout
# choice, not a dependency.
# --------------------------------------------------------------------------------------------
COLLECTION_NAMESPACE = "org.zarc_labs.oaif.collection."
SCOPE_CLASS = "DECLARED_DEMO_OF_ONE_EXAMPLE_CONTRACT"

# The readings a thirteen-tree breadth figure could invite, named so a tree forecloses each of them.
SCOPE_NOT_CLAIMED = (
    "semantic equivalence between a generated kit and the reference checker",
    "reference-tool qualification of any kit, language tree or emitted source",
    "coverage of, or projection from, the interface collection",
    "conformance of any implementation to the specification",
    "that any emitted source was compiled, published or independently reproduced",
)


def scope_of(doc: dict, source_rel: str) -> dict:
    """The self-declaration one tree states about what it was generated from and what it proves."""
    return {
        "class": SCOPE_CLASS,
        "collection_identities_projected": 0,
        "collection_identity_namespace": COLLECTION_NAMESPACE,
        "contracts_projected": 1,
        "projected_from": {"format": doc["format"], "id": doc["id"], "source": source_rel,
                           "version": doc["version"]},
        "reason": "one pinned illustrative example is projected into this syntax, which shows that "
                  "the declarations of that one contract are projectable; it shows nothing about any "
                  "other contract, and the interface collection is not an input to this generator",
        "not_claimed": list(SCOPE_NOT_CLAIMED),
        "settled_by": "owner decision F-2 of 2026-12-22",
    }


if __name__ == "__main__":
    # Standalone entry point, spelled `python -m oaif.sdk` in specification/engineering-guide.md.
    # `build` regenerates every sdk/<slug>/ tree from the pinned example contract and review
    # value; `verify` re-reads the committed trees against their manifests and exits 2 on drift.
    import argparse
    import sys
    parser = argparse.ArgumentParser(description="Generate or verify external demonstration SDKs")
    parser.add_argument("command", choices=("build", "verify"))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        operation = build_trees if args.command == "build" else verify_trees
        print(json.dumps(operation(args.out), sort_keys=True))
    except InvalidContract as exc:
        sys.stderr.write(f"sdk: {exc}\n")
        raise SystemExit(2)
