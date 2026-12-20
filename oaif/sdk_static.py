"""Round-trip program emitters for the three compiled static targets.

Held apart from oaif/sdk_emitters.py because they are the long ones: C, C++ and Rust each need a real
byte cursor, since none of the three has a JSON facility in the standard library this generator may
assume. The shared spine, the bound-expression table and the literal helpers come from sdk_emitters.

Each program does the same five things, unrolled over the fields the generator resolved from the
contract: build the record from the published review value, render the canonical document, scan the
rendered bytes back and compare every field against the record, apply each declared ceiling and show
an over-ceiling size being refused, then print `OAIFSDK <slug> <hex> <octets>`.
"""
from __future__ import annotations

from .sdk_emitters import _cstr, _key, _sizes, _snake, _spine


# --------------------------------------------------------------------------------------------
# C
# --------------------------------------------------------------------------------------------
def _c_build(shape: dict) -> list[str]:
    lines = []
    for row in shape["fields"]:
        field, carrier = row["field"], row["carrier"]
        value = shape["value"][field]
        if carrier == "string":
            lines.append(f'    strcpy(built.{field}, "{value}");')
        elif carrier == "optional_string":
            lines.append(f"    built.has_{field} = {0 if value is None else 1};")
            if value is not None:
                lines.append(f'    strcpy(built.{field}, "{value}");')
        elif carrier == "string_list":
            lines.append(f"    built.n_{field} = {len(value)};")
            for index, item in enumerate(value):
                lines.append(f'    strcpy(built.{field}[{index}], "{item}");')
        elif carrier == "string_map":
            keys = sorted(value)
            lines.append(f"    built.n_{field} = {len(keys)};")
            for index, key in enumerate(keys):
                lines.append(f'    strcpy(built.{field}_key[{index}], "{key}");')
                lines.append(f'    strcpy(built.{field}_val[{index}], "{value[key]}");')
        else:
            lines.append(f'    strcpy(built.{field}_tag, "{value["tag"]}");')
            lines.append(f'    strcpy(built.{field}_value, "{value["value"]}");')
    return lines


def RT_C(slug, shape, ident, value_format, document, mappings, refusals):
    rec = "oaif_" + _snake(shape["record"])
    octets = len(document.encode("utf-8"))
    lines = _spine(slug, shape, ident, value_format, "//")
    lines += ["", "#include <stdio.h>", "#include <string.h>", "", '#include "oaif_contract.h"', "",
              f"#define RENDER_LEN {octets}", "", "static char g_text[RENDER_LEN + 1];",
              "static size_t g_len;", "static size_t g_at;", "",
              "static void put(const char *text) {", "    size_t size = strlen(text);",
              "    memcpy(g_text + g_len, text, size);", "    g_len += size;", "}", "",
              "static int within(long size, long bound) {", "    return size <= bound;", "}", "",
              f"static void render(const {rec} *rec) {{",
              "    put(" + _cstr('{"format":"') + ");", "    put(VALUE_FORMAT);",
              "    put(" + _cstr('","type":"') + ");", "    put(RECORD_NAME);",
              "    put(" + _cstr('","value":{') + ");"]
    for index, row in enumerate(shape["fields"]):
        field, carrier = row["field"], row["carrier"]
        lines.append("    put(" + _cstr(_key(index, field)) + ");")
        if carrier == "string":
            lines += ['    put("\\"");', f"    put(rec->{field});", '    put("\\"");']
        elif carrier == "optional_string":
            lines += [f"    if (rec->has_{field}) {{ put(\"\\\"\"); put(rec->{field});",
                      '        put("\\""); } else { put("null"); }']
        elif carrier == "string_list":
            lines += ['    put("[");', f"    for (size_t i = 0; i < rec->n_{field}; ++i) {{",
                      '        if (i) put(",");', '        put("\\"");',
                      f"        put(rec->{field}[i]);", '        put("\\"");', "    }",
                      '    put("]");']
        elif carrier == "string_map":
            lines += ['    put("{");', f"    for (size_t i = 0; i < rec->n_{field}; ++i) {{",
                      '        if (i) put(",");', '        put("\\"");',
                      f"        put(rec->{field}_key[i]);", '        put("\\":\\"");',
                      f"        put(rec->{field}_val[i]);", '        put("\\"");', "    }",
                      '    put("}");']
        else:
            lines += [f'    put("{{\\"tag\\":\\""); put(rec->{field}_tag);',
                      f'    put("\\",\\"value\\":\\""); put(rec->{field}_value);',
                      '    put("\\"}");']
    lines += ['    put("}}");', "    g_text[g_len] = 0;", "}", "",
              "static int expect(const char *text) {", "    size_t size = strlen(text);",
              "    if (memcmp(g_text + g_at, text, size) != 0) { return 0; }",
              "    g_at += size;", "    return 1;", "}", "",
              "static int quoted(char *into, size_t cap) {",
              '    if (!expect("\\"")) { return 0; }', "    size_t start = g_at;",
              '    while (g_at < g_len && g_text[g_at] != \'"\') { ++g_at; }',
              "    if (g_at >= g_len) { return 0; }", "    size_t size = g_at - start;", "    ++g_at;",
              "    if (size + 1 > cap) { return 0; }", "    memcpy(into, g_text + start, size);",
              "    into[size] = 0;", "    return 1;", "}", "",
              f"static int readback(const {rec} *rec) {{", "    char scratch[256];", "    g_at = 0;",
              "    if (!expect(" + _cstr('{"format":') + ")) { return 0; }",
              "    if (!quoted(scratch, sizeof scratch)",
              "        || strcmp(scratch, VALUE_FORMAT) != 0) { return 0; }",
              "    if (!expect(" + _cstr(',"type":') + ")) { return 0; }",
              "    if (!quoted(scratch, sizeof scratch)",
              "        || strcmp(scratch, RECORD_NAME) != 0) { return 0; }",
              "    if (!expect(" + _cstr(',"value":{') + ")) { return 0; }"]
    for index, row in enumerate(shape["fields"]):
        field, carrier = row["field"], row["carrier"]
        lines.append("    if (!expect(" + _cstr(_key(index, field)) + ")) { return 0; }")
        if carrier == "string":
            lines += ["    if (!quoted(scratch, sizeof scratch)",
                      f"        || strcmp(scratch, rec->{field}) != 0) {{ return 0; }}"]
        elif carrier == "optional_string":
            lines += [f"    if (rec->has_{field}) {{",
                      "        if (!quoted(scratch, sizeof scratch)",
                      f"            || strcmp(scratch, rec->{field}) != 0) {{ return 0; }}",
                      '    } else if (!expect("null")) { return 0; }']
        elif carrier == "string_list":
            lines += ['    if (!expect("[")) { return 0; }',
                      f"    for (size_t i = 0; i < rec->n_{field}; ++i) {{",
                      '        if (i && !expect(",")) { return 0; }',
                      "        if (!quoted(scratch, sizeof scratch)",
                      f"            || strcmp(scratch, rec->{field}[i]) != 0) {{ return 0; }}",
                      '    }', '    if (!expect("]")) { return 0; }']
        elif carrier == "string_map":
            lines += ['    if (!expect("{")) { return 0; }',
                      f"    for (size_t i = 0; i < rec->n_{field}; ++i) {{",
                      '        if (i && !expect(",")) { return 0; }',
                      "        if (!quoted(scratch, sizeof scratch)",
                      f"            || strcmp(scratch, rec->{field}_key[i]) != 0) {{ return 0; }}",
                      '        if (!expect(":")) { return 0; }',
                      "        if (!quoted(scratch, sizeof scratch)",
                      f"            || strcmp(scratch, rec->{field}_val[i]) != 0) {{ return 0; }}",
                      '    }', '    if (!expect("}")) { return 0; }']
        else:
            lines += ['    if (!expect("{\\"tag\\":")) { return 0; }',
                      "    if (!quoted(scratch, sizeof scratch)",
                      f"        || strcmp(scratch, rec->{field}_tag) != 0) {{ return 0; }}",
                      '    if (!expect(",\\"value\\":")) { return 0; }',
                      "    if (!quoted(scratch, sizeof scratch)",
                      f"        || strcmp(scratch, rec->{field}_value) != 0) {{ return 0; }}",
                      '    if (!expect("}")) { return 0; }']
    lines += ['    if (!expect("}}")) { return 0; }', "    return g_at == g_len ? 1 : 0;", "}", "",
              "static void report(const char *why) {",
              f'    fputs("OAIFSDK {slug} refused: ", stderr);', "    fputs(why, stderr);",
              '    fputs("\\n", stderr);', "}", "", "int main(void) {", f"    {rec} built;",
              "    memset(&built, 0, sizeof built);"]
    lines += _c_build(shape)
    good, over = _sizes("c", shape)
    lines += ["", "    " + rec + " *const rec = &built;",
              "    render(rec);", "    if (g_len != RENDER_LEN) { report(\"byte count\"); return 1; }",
              "    if (!readback(rec)) { report(\"readback\"); return 2; }"]
    for real, ceiling in good:
        lines.append(f"    if (!within({real}, {ceiling})) {{ report(\"bound\"); return 3; }}")
    for real, ceiling in over:
        lines.append(f"    if (within({real}, {ceiling})) {{ report(\"over-bound\"); return 4; }}")
    lines += ['    static const char digits[] = "0123456789abcdef";',
              f'    fputs("OAIFSDK {slug} ", stdout);', "    for (size_t i = 0; i < g_len; ++i) {",
              "        unsigned char byte = (unsigned char) g_text[i];",
              "        putchar(digits[byte >> 4]);", "        putchar(digits[byte & 15]);", "    }",
              '    printf(" %zu\\n", g_len);', "    return 0;", "}"]
    return "\n".join(line.rstrip() for line in lines) + "\n"


# --------------------------------------------------------------------------------------------
# C++
# --------------------------------------------------------------------------------------------
def _cpp_build(shape: dict) -> list[str]:
    lines = []
    for row in shape["fields"]:
        field, carrier = row["field"], row["carrier"]
        value = shape["value"][field]
        if carrier == "string":
            lines.append(f'    rec.{field} = "{value}";')
        elif carrier == "optional_string":
            lines.append(f"    rec.{field} = {value is not None and f'std::optional<std::string>(\"{value}\")' or 'std::nullopt'};")
        elif carrier == "string_list":
            lines.append(f"    rec.{field} = {{{', '.join(f'\"{item}\"' for item in value)}}};")
        elif carrier == "string_map":
            lines.append(f"    rec.{field} = {{{', '.join(f'{{\"{key}\", \"{value[key]}\"}}' for key in sorted(value))}}};")
        else:
            lines.append(f'    rec.{field} = {{"{value["tag"]}", "{value["value"]}"}};')
    return lines


def RT_CPP(slug, shape, ident, value_format, document, mappings, refusals):
    name = shape["record"]
    octets = len(document.encode("utf-8"))
    lines = _spine(slug, shape, ident, value_format, "//")
    lines += ["", "#include <cstddef>", "#include <cstdio>", "#include <optional>", "#include <string>",
              "", '#include "oaif_contract.hpp"', "", f"constexpr std::size_t RENDER_LEN = {octets};",
              "", "namespace {", "", "struct Cursor {", "    const std::string *text;",
              "    std::size_t at = 0;", "};", "",
              "bool expect(Cursor &cur, const std::string &lit) {",
              "    if (cur.text->compare(cur.at, lit.size(), lit) != 0) { return false; }",
              "    cur.at += lit.size();", "    return true;", "}", "",
              "bool quoted(Cursor &cur, std::string &into) {",
              '    if (!expect(cur, "\\"")) { return false; }',
              "    const std::size_t found = cur.text->find('\"', cur.at);",
              "    if (found == std::string::npos) { return false; }",
              "    into = cur.text->substr(cur.at, found - cur.at);", "    cur.at = found + 1;",
              "    return true;", "}", "",
              "bool within(std::size_t size, std::size_t bound) { return size <= bound; }", "",
              f"std::string render(const {name} &rec) {{", "    std::string out;",
              '    out += "{\\"format\\":\\"";', "    out += VALUE_FORMAT;",
              '    out += "\\",\\"type\\":\\"";', "    out += RECORD_NAME;",
              '    out += "\\",\\"value\\":{";']
    for index, row in enumerate(shape["fields"]):
        field, carrier = row["field"], row["carrier"]
        lines.append('    out += "' + _key(index, field).replace('"', '\\"') + '";')
        if carrier == "string":
            lines.append('    out += "\\"" + rec.' + field + ' + "\\"";')
        elif carrier == "optional_string":
            lines += [f"    out += rec.{field} ? \"\\\"\" + *rec.{field} + \"\\\"\" : \"null\";"]
        elif carrier == "string_list":
            lines += [f"    for (std::size_t i = 0; i < rec.{field}.size(); ++i) {{",
                      '        if (i) { out += ","; }',
                      f'        out += (i ? "" : "[") + "\\"" + rec.{field}[i] + "\\"";', "    }",
                      f'    out += rec.{field}.empty() ? "[]" : "]";']
        elif carrier == "string_map":
            lines += [f"    for (std::size_t i = 0; i < rec.{field}.size(); ++i) {{",
                      '        if (i) { out += ","; }',
                      f'        out += (i ? "" : "{{") + "\\"" + rec.{field}[i].first +'
                      ' "\\"":\\"" + rec.{field}[i].second + "\\"";', "    }",
                      f'    out += rec.{field}.empty() ? "{{}}" : "}}";']
        else:
            lines += [f'    out += "{{\\"tag\\":\\"" + rec.{field}.first + "\\",\\"value\\":\\"" +',
                      f'        rec.{field}.second + "\\"}}";']
    lines += ['    out += "}}";', "    return out;", "}", "",
              f"bool readback(const {name} &rec, const std::string &text) {{", "    Cursor cur{&text, 0};",
              "    std::string scratch;", '    if (!expect(cur, "{\\"format\\":")) { return false; }',
              "    if (!quoted(cur, scratch) || scratch != VALUE_FORMAT) { return false; }",
              '    if (!expect(cur, ",\\"type\\":")) { return false; }',
              "    if (!quoted(cur, scratch) || scratch != RECORD_NAME) { return false; }",
              '    if (!expect(cur, ",\\"value\\":{")) { return false; }']
    for index, row in enumerate(shape["fields"]):
        field, carrier = row["field"], row["carrier"]
        key = '"' + _key(index, field).replace('"', '\\"') + '"'
        lines.append(f"    if (!expect(cur, {key})) {{ return false; }}")
        if carrier == "string":
            lines += ["    if (!quoted(cur, scratch) || scratch != rec." + field + ") { return false; }"]
        elif carrier == "optional_string":
            lines += [f"    if (rec.{field}) {{",
                      f"        if (!quoted(cur, scratch) || scratch != *rec.{field}) {{ return false; }}",
                      "    } else if (!expect(cur, \"null\")) { return false; }"]
        elif carrier == "string_list":
            lines += ['    if (!expect(cur, "[")) { return false; }',
                      f"    for (std::size_t i = 0; i < rec.{field}.size(); ++i) {{",
                      '        if (i && !expect(cur, ",")) { return false; }',
                      "        if (!quoted(cur, scratch) || scratch != rec." + field +
                      f"[i]) {{ return false; }}", "    }", '    if (!expect(cur, "]")) { return false; }']
        elif carrier == "string_map":
            lines += ['    if (!expect(cur, "{")) { return false; }',
                      f"    for (std::size_t i = 0; i < rec.{field}.size(); ++i) {{",
                      '        if (i && !expect(cur, ",")) { return false; }',
                      "        if (!quoted(cur, scratch) || scratch != rec." + field +
                      f"[i].first) {{ return false; }}",
                      '        if (!expect(cur, ":")) { return false; }',
                      "        if (!quoted(cur, scratch) || scratch != rec." + field +
                      f"[i].second) {{ return false; }}", "    }",
                      '    if (!expect(cur, "}")) { return false; }']
        else:
            lines += ['    if (!expect(cur, "{\\"tag\\":")) { return false; }',
                      "    if (!quoted(cur, scratch) || scratch != rec." + field +
                      ".first) { return false; }",
                      '    if (!expect(cur, ",\\"value\\":")) { return false; }',
                      "    if (!quoted(cur, scratch) || scratch != rec." + field +
                      ".second) { return false; }",
                      '    if (!expect(cur, "}")) { return false; }']
    lines += ['    if (!expect(cur, "}}")) { return false; }', "    return cur.at == text.size();",
              "}", "", "void report(const char *why) {",
              f'    std::fprintf(stderr, "OAIFSDK {slug} refused: %s\\n", why);', "}", "", "}", "",
              "int main() {", f"    {name} rec;"]
    lines += _cpp_build(shape)
    good, over = _sizes("cpp", shape)
    lines += ["    const std::string text = render(rec);",
              "    if (text.size() != RENDER_LEN) { report(\"byte count\"); return 1; }",
              "    if (!readback(rec, text)) { report(\"readback\"); return 2; }"]
    for real, ceiling in good:
        lines.append(f"    if (!within({real}, {ceiling})) {{ report(\"bound\"); return 3; }}")
    for real, ceiling in over:
        lines.append(f"    if (within({real}, {ceiling})) {{ report(\"over-bound\"); return 4; }}")
    lines += ['    static const char digits[] = "0123456789abcdef";',
              f'    std::printf("OAIFSDK {slug} ");', "    for (const char raw : text) {",
              "        const unsigned char byte = static_cast<unsigned char>(raw);",
              '        std::printf("%c%c", digits[byte >> 4], digits[byte & 15]);', "    }",
              '    std::printf(" %zu\\n", text.size());', "    return 0;", "}"]
    return "\n".join(line.rstrip() for line in lines) + "\n"


# --------------------------------------------------------------------------------------------
# Rust
# --------------------------------------------------------------------------------------------
def _rust_build(shape: dict) -> list[str]:
    lines = []
    for row in shape["fields"]:
        field, carrier = row["field"], row["carrier"]
        value = shape["value"][field]
        if carrier == "string":
            lines.append(f'        {field}: "{value}".to_string(),')
        elif carrier == "optional_string":
            lines.append(f"        {field}: {value is not None and f'Some(\"{value}\".to_string())' or 'None'},")
        elif carrier == "string_list":
            inner = ", ".join(f'"{item}".to_string()' for item in value)
            lines.append(f"        {field}: vec![{inner}],")
        elif carrier == "string_map":
            inner = ", ".join(f'("{key}".to_string(), "{value[key]}".to_string())'
                              for key in sorted(value))
            lines.append(f"        {field}: vec![{inner}],")
        else:
            lines.append(f'        {field}: ("{value["tag"]}".to_string(), '
                         f'"{value["value"]}".to_string()),')
    return lines


def RT_RUST(slug, shape, ident, value_format, document, mappings, refusals):
    name = shape["record"]
    octets = len(document.encode("utf-8"))
    lines = _spine(slug, shape, ident, value_format, "//")
    lines += ["", '#[allow(dead_code, clippy::all)]', 'include!("oaif_contract.rs");', "",
              "use std::process::exit;", "", f"const RENDER_LEN: usize = {octets};", "",
              "fn within(size: usize, bound: usize) -> bool {", "    size <= bound", "}", "",
              f"fn render(rec: &{name}) -> String {{", "    let mut out = String::new();",
              '    out.push_str("{\\"format\\":\\"");', "    out.push_str(VALUE_FORMAT);",
              '    out.push_str("\\",\\"type\\":\\"");', "    out.push_str(RECORD_NAME);",
              '    out.push_str("\\",\\"value\\":{");']
    for index, row in enumerate(shape["fields"]):
        field, carrier = row["field"], row["carrier"]
        key = '"' + _key(index, field).replace('"', '\\"') + '"'
        lines.append(f"    out.push_str({key});")
        if carrier == "string":
            lines += ['    out.push(\'"\'); out.push_str(&rec.' + field + '); out.push(\'"\');']
        elif carrier == "optional_string":
            lines += [f"    match &rec.{field} {{",
                      "        Some(value) => { out.push('\"'); out.push_str(value); out.push('\"'); }",
                      "        None => out.push_str(\"null\"),", "    }"]
        elif carrier == "string_list":
            lines += [f"    out.push('[');", f"    for (index, item) in rec.{field}.iter().enumerate() {{",
                      "        if index != 0 { out.push(','); }",
                      "        out.push('\"'); out.push_str(item); out.push('\"');", "    }",
                      "    out.push(']');"]
        elif carrier == "string_map":
            lines += ["    out.push('{');", f"    for (index, pair) in rec.{field}.iter().enumerate() {{",
                      "        if index != 0 { out.push(','); }",
                      "        out.push('\"'); out.push_str(&pair.0);",
                      "        out.push_str(\"\\\":\\\"\"); out.push_str(&pair.1); out.push('\"');",
                      "    }", "    out.push('}');"]
        else:
            lines += ["    out.push_str(\"{\\\"tag\\\":\\\"\");", f"    out.push_str(&rec.{field}.0);",
                      "    out.push_str(\"\\\",\\\"value\\\":\\\"\");",
                      f"    out.push_str(&rec.{field}.1);", "    out.push_str(\"\\\"}\");"]
    lines += ['    out.push_str("}}");', "    out", "}", "",
              "fn expect(text: &str, at: &mut usize, lit: &str) -> bool {",
              "    if text[*at..].starts_with(lit) {", "        *at += lit.len();", "        return true;",
              "    }", "    false", "}", "", "fn quoted(text: &str, at: &mut usize) -> Option<String> {",
              '    if !expect(text, at, "\\"") { return None; }', "    let rest = &text[*at..];",
              "    let found = rest.find('\"')?;", "    *at += found + 1;",
              "    Some(rest[..found].to_string())", "}", "",
              f"fn readback(rec: &{name}, text: &str) -> bool {{", "    let mut at: usize = 0;",
              '    if !expect(text, &mut at, "{\\"format\\":") { return false; }',
              "    if quoted(text, &mut at).as_deref() != Some(VALUE_FORMAT) { return false; }",
              '    if !expect(text, &mut at, ",\\"type\\":") { return false; }',
              "    if quoted(text, &mut at).as_deref() != Some(RECORD_NAME) { return false; }",
              '    if !expect(text, &mut at, ",\\"value\\":{") { return false; }']
    for index, row in enumerate(shape["fields"]):
        field, carrier = row["field"], row["carrier"]
        key = '"' + _key(index, field).replace('"', '\\"') + '"'
        lines.append(f"    if !expect(text, &mut at, {key}) {{ return false; }}")
        if carrier == "string":
            lines += [f"    if quoted(text, &mut at).as_deref() != Some(rec.{field}.as_str()) {{",
                      "        return false;", "    }"]
        elif carrier == "optional_string":
            lines += [f"    match &rec.{field} {{",
                      "        Some(want) => {",
                      "            if quoted(text, &mut at).as_deref() != Some(want.as_str()) {",
                      "                return false;", "            }", "        }",
                      '        None => { if !expect(text, &mut at, "null") { return false; } }', "    }"]
        elif carrier == "string_list":
            lines += ['    if !expect(text, &mut at, "[") { return false; }',
                      f"    for (index, item) in rec.{field}.iter().enumerate() {{",
                      '        if index != 0 && !expect(text, &mut at, ",") { return false; }',
                      "        if quoted(text, &mut at).as_deref() != Some(item.as_str()) {",
                      "            return false;", "        }", "    }",
                      '    if !expect(text, &mut at, "]") { return false; }']
        elif carrier == "string_map":
            lines += ['    if !expect(text, &mut at, "{") { return false; }',
                      f"    for (index, pair) in rec.{field}.iter().enumerate() {{",
                      '        if index != 0 && !expect(text, &mut at, ",") { return false; }',
                      "        if quoted(text, &mut at).as_deref() != Some(pair.0.as_str()) {",
                      "            return false;", "        }",
                      '        if !expect(text, &mut at, ":") { return false; }',
                      "        if quoted(text, &mut at).as_deref() != Some(pair.1.as_str()) {",
                      "            return false;", "        }", "    }",
                      '    if !expect(text, &mut at, "}") { return false; }']
        else:
            lines += ['    if !expect(text, &mut at, "{\\"tag\\":") { return false; }',
                      f"    if quoted(text, &mut at).as_deref() != Some(rec.{field}.0.as_str()) {{",
                      "        return false;", "    }",
                      '    if !expect(text, &mut at, ",\\"value\\":") { return false; }',
                      f"    if quoted(text, &mut at).as_deref() != Some(rec.{field}.1.as_str()) {{",
                      "        return false;", "    }",
                      '    if !expect(text, &mut at, "}") { return false; }']
    lines += ['    if !expect(text, &mut at, "}}") { return false; }', "    at == text.len()", "}", "",
              "fn report(why: &str) -> ! {",
              f'    eprintln!("OAIFSDK {slug} refused: {{why}}");', "    exit(1);", "}", "", "fn main() {",
              f"    let rec = {name} {{"]
    lines += _rust_build(shape)
    good, over = _sizes("rust", shape)
    lines += ["    };", "    let text = render(&rec);",
              "    if text.len() != RENDER_LEN { report(\"byte count\"); }",
              "    if !readback(&rec, &text) { report(\"readback\"); }"]
    pairs = ", ".join(f"({real}, {ceiling})" for real, ceiling in good)
    overs = ", ".join(f"({real}, {ceiling})" for real, ceiling in over)
    lines += [f"    for (size, bound) in [{pairs}] {{", "        if !within(size, bound) {",
              '            report("bound");', "        }", "    }",
              f"    for (size, bound) in [{overs}] {{", "        if within(size, bound) {",
              '            report("over-bound");', "        }", "    }",
              "    const DIGITS: &[u8; 16] = b\"0123456789abcdef\";",
              f'    print!("OAIFSDK {slug} ");', "    for byte in text.as_bytes() {",
              "        print!(\"{}{}\", DIGITS[(byte >> 4) as usize] as char,",
              "            DIGITS[(byte & 15) as usize] as char);", "    }",
              '    println!(" {}", text.len());', "}"]
    return "\n".join(line.rstrip() for line in lines) + "\n"


ROUNDTRIPS = {"c": RT_C, "cpp": RT_CPP, "rust": RT_RUST}


def describe() -> list[str]:
    """The static round-trip emitters this module carries, by dialect key."""
    return sorted(ROUNDTRIPS)


if __name__ == "__main__":
    # Standalone entry point, spelled `python -m oaif.sdk_static` in the engineering guide: it
    # lists the three compiled static targets whose byte cursors live here. Listing names is the
    # whole claim; nothing here compiles or runs any of them.
    for name in describe():
        print(name)
