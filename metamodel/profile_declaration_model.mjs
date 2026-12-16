/**
 * Review-only profile declaration, capability selection and negotiation model.
 *
 * Vendor-neutral: operates on abstract profile declarations only, with no
 * implementation-specific assumptions. Every refusal is a structured outcome
 * (status plus details); there are no silent defaults. Nothing here admits
 * normative status, approves a profile, or authorizes a release.
 */
const FORMAT = "oaif.profile-declaration-catalog/1";
const MAX_AMOUNT = 10n ** 12n;
const TOKEN = /^[A-Za-z][A-Za-z0-9._-]{0,63}$/;
const REVISION = /^(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}$/;
const DIMENSIONS = ["capability", "version", "representation", "resource", "combination"];
const REFUSAL_STATUSES = [
  "INVALID_CATALOG", "INVALID_ENDPOINT", "UNKNOWN_PROFILE_REVISION",
  "UNKNOWN_CAPABILITY", "INVALID_SELECTION", "UNSUPPORTED_FEATURE",
  "MISSING_FEATURE_DEPENDENCY", "INCOMPATIBLE_CAPABILITY_VERSION",
  "NO_SHARED_REPRESENTATION", "RESOURCE_BUDGET_MISSING",
  "RESOURCE_UNSATISFIED", "INCOMPATIBLE_COMBINATION",
];

const obj = x => x !== null && typeof x === "object" && !Array.isArray(x);
const fields = (x, ks) => obj(x) && Object.keys(x).length === ks.length && ks.every(k => Object.hasOwn(x, k));
const token = x => typeof x === "string" && TOKEN.test(x);
const revision = x => {
  if (typeof x !== "string" || !REVISION.test(x)) return false;
  return x.split(".").every(n => Number(n) <= 65535);
};
const uniqueTokens = x => Array.isArray(x) && x.every(token) && new Set(x).size === x.length;
const amount = (x, min) => Number.isSafeInteger(x) && BigInt(x) >= BigInt(min) && BigInt(x) <= MAX_AMOUNT;
const ref = p => p.id + "@" + p.revision;
const profileRef = x => fields(x, ["id", "revision"]) && token(x.id) && revision(x.revision);
const pairList = x => Array.isArray(x) && x.every(profileRef) && new Set(x.map(ref)).size === x.length;

function acyclic(graph) {
  const remaining = new Map([...graph].map(([n, e]) => [n, new Set(e)]));
  for (const edges of remaining.values())
    for (const e of edges) if (!remaining.has(e)) throw Error("missing reference");
  while (remaining.size) {
    const roots = [...remaining].filter(([, e]) => !e.size).map(([n]) => n);
    if (!roots.length) throw Error("cycle");
    for (const n of roots) remaining.delete(n);
    for (const edges of remaining.values())
      for (const n of roots) edges.delete(n);
  }
}

function validateCatalog(doc) {
  if (!fields(doc, ["format", "status", "normative_admission", "profiles"]) ||
      doc.format !== FORMAT || doc.status !== "REVIEW_ONLY" ||
      doc.normative_admission !== false ||
      !Array.isArray(doc.profiles) || !doc.profiles.length) throw Error("catalog");
  const catalog = new Map();
  for (const profile of doc.profiles) {
    if (!fields(profile, ["id", "revision", "capabilities", "depends", "excludes"]) ||
        !token(profile.id) || !revision(profile.revision) || catalog.has(ref(profile)) ||
        !Array.isArray(profile.capabilities) || !pairList(profile.depends) ||
        !pairList(profile.excludes)) throw Error("profile");
    const capabilities = new Map();
    for (const capability of profile.capabilities) {
      if (!fields(capability, ["id", "version", "requires", "representations", "resources"]) ||
          !token(capability.id) || capabilities.has(capability.id) ||
          !revision(capability.version) || !uniqueTokens(capability.requires) ||
          !uniqueTokens(capability.representations) || !capability.representations.length)
        throw Error("capability");
      if (!Array.isArray(capability.resources) ||
          !capability.resources.every(r => fields(r, ["kind", "amount"]) && token(r.kind) && amount(r.amount, 1)) ||
          new Set(capability.resources.map(r => r.kind)).size !== capability.resources.length)
        throw Error("resource annotation");
      capabilities.set(capability.id, capability);
    }
    for (const capability of capabilities.values())
      for (const dep of capability.requires)
        if (!capabilities.has(dep)) throw Error("unknown feature requirement");
    acyclic([...capabilities].map(([id, c]) => [id, c.requires]));
    const key = ref(profile);
    if (profile.depends.some(d => ref(d) === key) || profile.excludes.some(x => ref(x) === key))
      throw Error("self reference");
    catalog.set(key, profile);
  }
  for (const [key, profile] of catalog) {
    if (profile.depends.some(d => !catalog.has(ref(d)))) throw Error("invalid dependency");
    if (profile.excludes.some(x => !catalog.has(ref(x)))) throw Error("invalid exclusion");
  }
  acyclic([...catalog].map(([key, p]) => [key, p.depends.map(ref)]));
  return catalog;
}

function selectCapabilities(doc, profile, requested) {
  let catalog;
  try { catalog = validateCatalog(doc); }
  catch (e) { return { status: "INVALID_CATALOG", details: { reason: String(e.message || e) } }; }
  if (!profileRef(profile))
    return { status: "INVALID_ENDPOINT", details: { side: "selection", reason: "profile" } };
  const key = ref(profile);
  if (!catalog.has(key))
    return { status: "UNKNOWN_PROFILE_REVISION", details: { profile: key } };
  if (!uniqueTokens(requested))
    return { status: "INVALID_SELECTION", details: { reason: "capabilities" } };
  const declared = new Map(catalog.get(key).capabilities.map(c => [c.id, c]));
  for (const capability of [...requested].sort())
    if (!declared.has(capability))
      return { status: "UNKNOWN_CAPABILITY", details: { profile: key, capability } };
  const selected = new Set(requested);
  let changed = true;
  while (changed) {
    changed = false;
    for (const capability of [...selected].sort())
      for (const dependency of declared.get(capability).requires)
        if (!selected.has(dependency)) { selected.add(dependency); changed = true; }
  }
  return { status: "OK", profile: key, selected: [...selected].sort().map(id => ({
    id, version: declared.get(id).version,
    representations: [...declared.get(id).representations].sort() })) };
}

function dependsClosure(catalog, key) {
  const closure = new Set([key]);
  let changed = true;
  while (changed) {
    changed = false;
    for (const member of [...closure].sort())
      for (const dependency of catalog.get(member).depends) {
        const target = ref(dependency);
        if (!closure.has(target)) { closure.add(target); changed = true; }
      }
  }
  return closure;
}

function compositionFailure(catalog, closure) {
  for (const member of [...closure].sort())
    for (const exclusion of catalog.get(member).excludes) {
      const target = ref(exclusion);
      if (closure.has(target)) return { excluded_by: member, excluded: target };
    }
  return null;
}

function compose(doc, refs) {
  let catalog;
  try { catalog = validateCatalog(doc); }
  catch (e) { return { status: "INVALID_CATALOG", details: { reason: String(e.message || e) } }; }
  if (!Array.isArray(refs) || !refs.every(profileRef) ||
      new Set(refs.map(ref)).size !== refs.length)
    return { status: "INVALID_SELECTION", details: { reason: "profile refs" } };
  const closure = new Set();
  for (const item of refs) {
    const key = ref(item);
    if (!catalog.has(key)) return { status: "UNKNOWN_PROFILE_REVISION", details: { profile: key } };
    for (const member of dependsClosure(catalog, key)) closure.add(member);
  }
  const failure = compositionFailure(catalog, closure);
  if (failure) return { status: "INCOMPATIBLE_COMBINATION", details: failure };
  return { status: "OK", closure: [...closure].sort() };
}

const providerShape = v => fields(v, ["profile", "offers"]) && profileRef(v.profile) &&
  uniqueTokens(v.offers) && v.offers.length > 0;
const consumerShape = v => fields(v, ["profile", "needs", "representations", "budget"]) &&
  profileRef(v.profile) && Array.isArray(v.needs) &&
  v.needs.every(n => (fields(n, ["id"]) || fields(n, ["id", "version"])) && token(n.id) &&
    (!Object.hasOwn(n, "version") || revision(n.version))) &&
  new Set(v.needs.map(n => n.id)).size === v.needs.length &&
  uniqueTokens(v.representations) && v.representations.length > 0 &&
  obj(v.budget) && Object.entries(v.budget).every(([k, val]) => token(k) && amount(val, 0));

function negotiate(doc, provider, consumer) {
  let catalog;
  try { catalog = validateCatalog(doc); }
  catch (e) { return { status: "INVALID_CATALOG", details: { reason: String(e.message || e) } }; }
  if (!providerShape(provider))
    return { status: "INVALID_ENDPOINT", details: { side: "provider", reason: "shape" } };
  if (!consumerShape(consumer))
    return { status: "INVALID_ENDPOINT", details: { side: "consumer", reason: "shape" } };
  const providerKey = ref(provider.profile), consumerKey = ref(consumer.profile);
  if (!catalog.has(providerKey))
    return { status: "UNKNOWN_PROFILE_REVISION", details: { side: "provider", profile: providerKey } };
  if (!catalog.has(consumerKey))
    return { status: "UNKNOWN_PROFILE_REVISION", details: { side: "consumer", profile: consumerKey } };
  const declared = new Map(catalog.get(providerKey).capabilities.map(c => [c.id, c]));
  for (const capability of [...provider.offers].sort())
    if (!declared.has(capability))
      return { status: "UNKNOWN_CAPABILITY",
        details: { side: "provider", profile: providerKey, capability } };
  for (const capability of [...provider.offers].sort()) {
    const missing = declared.get(capability).requires.filter(d => !provider.offers.includes(d)).sort();
    if (missing.length)
      return { status: "MISSING_FEATURE_DEPENDENCY", details: { capability, dependency: missing[0] } };
  }
  const offered = new Set(provider.offers);
  const needs = new Map(consumer.needs.map(n => [n.id, n]));
  const unsupported = [], mismatched = [], selected = [];
  for (const capability of [...needs.keys()].sort()) {
    const need = needs.get(capability);
    if (!offered.has(capability)) unsupported.push(capability);
    else if (Object.hasOwn(need, "version") && need.version !== declared.get(capability).version)
      mismatched.push(capability);
    else selected.push(capability);
  }
  const shared = new Map(), representationFailures = [];
  for (const capability of selected) {
    const common = [...declared.get(capability).representations]
      .filter(r => consumer.representations.includes(r)).sort();
    if (!common.length) representationFailures.push(capability);
    shared.set(capability, common);
  }
  const required = new Map();
  for (const capability of selected)
    for (const resource of declared.get(capability).resources)
      required.set(resource.kind, (required.get(resource.kind) ?? 0n) + BigInt(resource.amount));
  const budgetFailures = [];
  for (const kind of [...required.keys()].sort()) {
    if (!Object.hasOwn(consumer.budget, kind))
      budgetFailures.push(["RESOURCE_BUDGET_MISSING", { kind }]);
    else if (BigInt(consumer.budget[kind]) < required.get(kind))
      budgetFailures.push(["RESOURCE_UNSATISFIED", { kind, required: Number(required.get(kind)),
        available: consumer.budget[kind] }]);
  }
  const closure = new Set([...dependsClosure(catalog, providerKey),
    ...dependsClosure(catalog, consumerKey)]);
  const failure = compositionFailure(catalog, closure);
  const matrix = {
    capability: unsupported.length ? "INCOMPATIBLE" : "COMPATIBLE",
    version: mismatched.length ? "INCOMPATIBLE" : "COMPATIBLE",
    representation: representationFailures.length ? "INCOMPATIBLE" : "COMPATIBLE",
    resource: budgetFailures.length ? "INCOMPATIBLE" : "COMPATIBLE",
    combination: failure ? "INCOMPATIBLE" : "COMPATIBLE",
  };
  if (unsupported.length)
    return { status: "UNSUPPORTED_FEATURE", details: { capability: unsupported[0] }, matrix };
  if (mismatched.length) {
    const capability = mismatched[0];
    return { status: "INCOMPATIBLE_CAPABILITY_VERSION",
      details: { capability, required: needs.get(capability).version,
        offered: declared.get(capability).version }, matrix };
  }
  if (representationFailures.length)
    return { status: "NO_SHARED_REPRESENTATION",
      details: { capability: representationFailures[0] }, matrix };
  if (budgetFailures.length)
    return { status: budgetFailures[0][0], details: budgetFailures[0][1], matrix };
  if (failure) return { status: "INCOMPATIBLE_COMBINATION", details: failure, matrix };
  return { status: "OK", matrix,
    selected: [...selected].sort().map(id => ({ id, version: declared.get(id).version,
      representations: shared.get(id) })),
    closure: [...closure].sort() };
}

export { validateCatalog, selectCapabilities, compose, negotiate,
  DIMENSIONS, REFUSAL_STATUSES };