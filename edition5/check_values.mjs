import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { accept } from "./values.mjs";

const read = file => JSON.parse(readFileSync(new URL(file, import.meta.url), "utf8"));
const bundle = read("exchange.json");
const traces = read("traces.json");
const machines = bundle.modules["org.example.exchange@1.0.0"].interactions;
assert.deepEqual(Object.keys(traces).sort(), Object.keys(machines).sort());
for (const [name, rows] of Object.entries(traces)) {
  for (const row of rows) {
    const spec = machines[name].transitions[row.event].payload;
    const value = accept(bundle, spec, row.value);
    assert.deepEqual(JSON.parse(JSON.stringify(value)), row.value);
    assert.throws(() => accept(bundle, spec, null), RangeError);
  }
}
const temp = "org.example.units@1.0.0/temperature";
for (const value of ["-40", "-0.1", "0", "85"]) accept(bundle, temp, value);
for (const value of ["85.1", "-40.1", "0.01", "-0", "0.0", "1\n", "1e0", 1])
  assert.throws(() => accept(bundle, temp, value), RangeError);
for (const value of [true, -1, 0.1, 4294967296])
  assert.throws(() => accept(bundle, "uint32", value), RangeError);
const ref = "org.example.units@1.0.0";
bundle.modules[ref].types.precise = {min:"0", max:"9007199254740993", step:"0.1"};
accept(bundle, ref + "/precise", "9007199254740992.9");
assert.throws(() => accept(bundle, ref + "/precise", "9007199254740992.99"), RangeError);
console.log("Passed value checks for", Object.keys(traces).length, "reference exchanges");
