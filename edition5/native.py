"""Generate fixed-point quantity helpers and portable boundary vectors."""
import hashlib
import json
from pathlib import Path

from quantities import kind
from model import number, require, validate

MAX = 2**63 - 1


def describe(bundle):
    canonical = validate(bundle)
    rows = {}
    for module, content in sorted(bundle["modules"].items()):
        for name, spec in sorted(content["types"].items()):
            ref = module + "/" + name
            fields = [spec[k] for k in ("min", "max", "step")]
            digits = max(len(s.partition(".")[2]) for s in fields)
            scale = 10**digits
            low, high, step = [int(number(s) * scale) for s in fields]
            require(max(scale, abs(low), abs(high), step, high-low) <= MAX,
                    "E_FIXED_RANGE " + ref)
            symbol = "oaif_" + hashlib.sha256(ref.encode()).hexdigest()[:20]
            require(symbol not in rows, "E_SYMBOL")
            cases = {low: True, high: True}
            if low != high:
                cases[low + step] = True
                cases[high - step] = True
                if step > 1:
                    cases[low + 1] = False
            if low > -MAX:
                cases[low - 1] = False
            if high < MAX:
                cases[high + 1] = False
            rows[symbol] = dict(reference=ref, kind=kind(spec), unit=spec["unit"], scale=scale,
                                low=low, high=high, step=step,
                                cases=sorted(cases.items()))
    require(rows, "E_NO_QUANTITIES")
    return dict(source_sha256=hashlib.sha256(canonical.encode()).hexdigest(),
                representation="signed fixed point", quantities=rows)


def generate(bundle, directory):
    metadata = describe(bundle)
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    c = ["#ifndef OAIF_GENERATED_QUANTITIES_H", "#define OAIF_GENERATED_QUANTITIES_H",
         "#include <stdint.h>", "#include <stdbool.h>"]
    rust = ["#![no_std]"]
    ts = []
    ct = ['#include "quantities.h"', "int main(void) {"]
    rt = ["extern crate quantities;", "fn main() {"]
    jt = ['import * as q from "./quantities.js";']
    for symbol, row in metadata["quantities"].items():
        lo, hi, step, scale = (row[k] for k in ("low", "high", "step", "scale"))
        c.extend([f"#define {symbol.upper()}_SCALE INT64_C({scale})",
                  f"static inline bool {symbol}(int64_t x) {{",
                  f"    return x >= ({lo}LL) && x <= ({hi}LL) &&",
                  f"           (x - ({lo}LL)) % {step}LL == 0;", "}"])
        rust.extend([f"pub const {symbol.upper()}_SCALE: i64 = {scale};",
                     f"pub fn {symbol}(x: i64) -> bool {{",
                     f"    ({lo}..={hi}).contains(&x) && (x - ({lo})) % {step} == 0", "}"])
        ts.extend([f"export const {symbol.upper()}_SCALE = {scale}n;",
                   f"export function {symbol}(x: bigint): boolean {{",
                   f"  return x >= {lo}n && x <= {hi}n && (x - ({lo}n)) % {step}n === 0n;", "}"])
        for x, expected in row["cases"]:
            truth = str(expected).lower()
            ct.append(f"    if ({symbol}({x}LL) != {truth}) return 1;")
            rt.append(f"    assert_eq!(quantities::{symbol}({x}), {truth});")
            jt.append(f"if (q.{symbol}({x}n) !== {truth}) throw Error('{symbol} {x}');")
    files = {"quantities.h": c + ["#endif"], "quantities.rs": rust,
             "quantities.ts": ts, "check.c": ct + ["    return 0;", "}"],
             "check.rs": rt + ["}"], "check.ts": jt}
    for path, lines in files.items():
        (out / path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "vectors.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return metadata
