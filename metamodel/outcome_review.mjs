/** Review-only scoped outcome classification and clock fragment mapping. */
const LEGACY = "draft.oaif.observation/1";
const ENVELOPE = "draft.oaif.observation-envelope/1";
const REV = "1.0.0";
const U32 = 4294967295;
const U53 = Number.MAX_SAFE_INTEGER;
function object(v) { return v !== null && typeof v === "object" && !Array.isArray(v); }
function exactKeys(v, keys) {
  return object(v) && Object.keys(v).length === keys.length &&
    keys.every(k => Object.prototype.hasOwnProperty.call(v, k));
}
function token(v) {
  return typeof v === "string" && v.length >= 1 && v.length <= 64 &&
    /^[A-Za-z]/.test(v) && !/[^A-Za-z0-9._-]/.test(v);
}
function bounded(v, max) { return Number.isSafeInteger(v) && v >= 0 && v <= max; }
function identity(v) {
  return exactKeys(v, ["contract", "revision"]) &&
    (v.contract === LEGACY || v.contract === ENVELOPE) && v.revision === REV;
}
function classifyOutcome(catalog, request) {
  if (!exactKeys(request, ["contract", "revision", "facet", "label"]) ||
      Object.values(request).some(v => typeof v !== "string") ||
      catalog?.status !== "REVIEW_ONLY" || catalog.normative_admission !== false ||
      !Array.isArray(catalog.groups)) return {status: "INVALID"};
  const groups = catalog.groups.filter(g => g.contract === request.contract &&
    g.revision === request.revision && g.facet === request.facet);
  if (groups.length !== 1) return {status: "UNMAPPED"};
  const labels = groups[0].labels.filter(l => l.label === request.label);
  if (labels.length !== 1) return {status: "UNMAPPED"};
  const row = labels[0];
  return {status: "CLASSIFIED", identity: {...request},
    semantic_class: row.semantic_class, state_effect: row.state_effect};
}
function validClock(clock, contract) {
  if (!object(clock)) return false;
  const quality = clock.quality;
  if (quality === "lost") return contract === ENVELOPE && exactKeys(clock, ["quality"]);
  if (quality === "local") return exactKeys(clock, ["quality", "timestamp_ms"]) &&
    bounded(clock.timestamp_ms, U53);
  if (quality !== "synchronized" && !(quality === "holdover" && contract === ENVELOPE)) return false;
  return exactKeys(clock, ["quality", "timestamp_ms", "uncertainty_us"]) &&
    bounded(clock.timestamp_ms, U53) && bounded(clock.uncertainty_us, contract === LEGACY ? U32 : U53);
}
function projectClock(request) {
  // Normalized clock fragment only, not a full observation or sequence.
  if (!exactKeys(request, ["source", "target", "clock_domain", "epoch", "clock"]) ||
      !identity(request.source) || !identity(request.target) ||
      !token(request.clock_domain) || !token(request.epoch) ||
      !validClock(request.clock, request.source.contract)) return {status: "INVALID"};
  if (request.source.contract === request.target.contract) return {status: "UNSUPPORTED_ROUTE"};
  if (request.target.contract === LEGACY) {
    if (request.clock.quality === "holdover" || request.clock.quality === "lost")
      return {status: "UNREPRESENTABLE_QUALITY"};
    if (request.clock.quality === "synchronized" && request.clock.uncertainty_us > U32)
      return {status: "UNREPRESENTABLE_UNCERTAINTY"};
  }
  // No inferred trust, authority, freshness, cross-domain conversion or record admission.
  return {status: "OK", target: {...request.target}, clock_domain: request.clock_domain,
    epoch: request.epoch, clock: {...request.clock}};
}
function observationValue(request) {
  // Narrow ppm availability/value fragment only.
  if (!object(request) || !identity(request.profile)) return {status: "INVALID"};
  if (request.availability === "available") {
    if (!exactKeys(request, ["profile", "availability", "value_ppm"]) ||
        !bounded(request.value_ppm, 1000000)) return {status: "INVALID"};
    return {status: "FRAGMENT_VALID", availability: "available", value_ppm: request.value_ppm};
  }
  if (request.availability === "unavailable" && exactKeys(request, ["profile", "availability"]))
    return {status: "FRAGMENT_VALID", availability: "unavailable"};
  return {status: "INVALID"};
}
function runVectors(catalog, fixture) {
  function equal(a,b) {
    if (a === b) return true;
    if (!object(a) || !object(b)) return false;
    return Object.keys(a).length === Object.keys(b).length &&
      Object.keys(a).every(k => Object.prototype.hasOwnProperty.call(b,k) && equal(a[k],b[k]));
  }
  const counts = {classification:0,clock:0,availability:0};
  const seen = new Set();
  for (const row of fixture.vectors) {
    if (seen.has(row.id)) throw new Error("duplicate vector: " + row.id);
    seen.add(row.id);
    const before = JSON.stringify(row.request);
    let actual;
    if (row.kind === "classification") actual = classifyOutcome(catalog,row.request);
    else if (row.kind === "clock") actual = projectClock(row.request);
    else if (row.kind === "availability") actual = observationValue(row.request);
    else throw new Error("unknown vector kind");
    if (!equal(actual,row.expected) || JSON.stringify(row.request) !== before)
      throw new Error(row.id + ": " + JSON.stringify(actual) + " != " + JSON.stringify(row.expected));
    counts[row.kind]++;
  }
  return counts;
}
export { classifyOutcome, projectClock, observationValue, runVectors };
