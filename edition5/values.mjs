// Value-level adapter for validated edition 5 bundles. No transport or runtime.
function check(ok, reason) {
  if (!ok) throw new RangeError(reason);
}

function decimal(text) {
  check(typeof text === "string" && text !== "-0" &&
    /^-?(?:0|[1-9][0-9]{0,63})(?:\.[0-9]{0,63}[1-9])?(?![\s\S])/.test(text), "decimal");
  const [whole, fraction = ""] = text.split(".");
  return BigInt(whole + fraction.padEnd(64, "0"));
}

export function accept(bundle, spec, value) {
  if (typeof spec === "string") {
    if (spec === "name") {
      check(typeof value === "string" && /^[a-z][a-z0-9_]{0,62}(?![\s\S])/.test(value), "name");
    } else if (spec === "flag") {
      check(typeof value === "boolean", "flag");
    } else if (spec === "uint32") {
      check(Number.isInteger(value) && value >= 0 && value <= 4294967295, "uint32");
    } else {
      const [module, key] = spec.split("/");
      const type = bundle.modules[module].types[key];
      const n = decimal(value);
      const low = decimal(type.min);
      check(n >= low && n <= decimal(type.max) && (n-low) % decimal(type.step) === 0n, "quantity");
    }
  } else if (Object.hasOwn(spec, "fields")) {
    check(value !== null && typeof value === "object" && !Array.isArray(value) &&
      Object.keys(value).length === Object.keys(spec.fields).length, "record");
    for (const [field, child] of Object.entries(spec.fields)) {
      check(Object.hasOwn(value, field), "missing field");
      accept(bundle, child, value[field]);
    }
  } else if (Object.hasOwn(spec, "enum")) {
    check(spec.enum.includes(value), "enum");
  } else {
    check(Array.isArray(value) && value.length >= spec.min && value.length <= spec.max, "array");
    for (const item of value) accept(bundle, spec.item, item);
  }
  return value;
}
