/**
 * Review-only conformance check for the negotiated-admission profile negotiation model.
 *
 * Runs every negotiated-admission vector (negotiation, selection, composition, resource)
 * through the JavaScript metamodel, asserts each outcome matches the expected
 * projection, verifies input immutability and structured refusals, and
 * rejects mutated catalogs. Prints a canonical JSON summary; exits non-zero
 * on any failure.
 */
import {readFileSync} from 'node:fs';
import {compose, negotiate, selectCapabilities, DIMENSIONS, REFUSAL_STATUSES}
  from '../metamodel/profile_declaration_model.mjs';

const read = name => JSON.parse(readFileSync(new URL('../test-vectors/' + name, import.meta.url), 'utf8'));
// Canonical form must match the Python checker: sort object keys recursively.
const canon = v => v === null || typeof v !== 'object'
  ? JSON.stringify(v)
  : Array.isArray(v) ? '[' + v.map(canon).join(',') + ']'
  : '{' + Object.keys(v).sort().map(k => JSON.stringify(k) + ':' + canon(v[k])).join(',') + '}';
const clone = x => JSON.parse(JSON.stringify(x));
const check = (ok, id) => {if (!ok) throw new Error(id);};

function checkOutcome(result, expected, id, expectMatrix = false) {
  check(result !== null && typeof result === 'object', id + ': not a structured outcome');
  const status = result.status;
  check(typeof status === 'string' && status.length > 0, id + ': missing status');
  check(status === expected.status, id + ': status ' + status);
  if (status === 'OK' && expectMatrix) {
    check(result.matrix !== undefined, id + ': missing matrix');
    check(canon(Object.keys(result.matrix).sort()) === canon([...DIMENSIONS].sort()), id + ': matrix dimensions');
    check(Object.values(result.matrix).every(v => v === 'COMPATIBLE' || v === 'INCOMPATIBLE'), id + ': matrix verdicts');
    check(Object.values(result.matrix).every(v => v === 'COMPATIBLE'), id + ': OK with incompatible dimension');
  } else if (result.matrix !== undefined) {
    check(canon(Object.keys(result.matrix).sort()) === canon([...DIMENSIONS].sort()), id + ': matrix dimensions');
    check(Object.values(result.matrix).every(v => v === 'COMPATIBLE' || v === 'INCOMPATIBLE'), id + ': matrix verdicts');
    if (status !== 'OK')
      check(Object.values(result.matrix).some(v => v === 'INCOMPATIBLE'), id + ': refusal without incompatible dimension');
  }
  if (status === 'OK') {
    for (const key of Object.keys(expected))
      check(Object.hasOwn(result, key), id + ': missing result key ' + key);
  } else {
    check(REFUSAL_STATUSES.includes(status), id + ': unknown refusal status');
    check(result.details !== null && typeof result.details === 'object' &&
      Object.keys(result.details).length > 0, id + ': empty refusal details');
  }
  for (const key of Object.keys(expected))
    check(Object.hasOwn(result, key), id + ': missing result key ' + key);
  const projected = Object.fromEntries(Object.keys(expected).map(k => [k, result[k]]));
  check(canon(projected) === canon(expected), id + ': outcome mismatch');
}

function runVector(run, inputs, expected, id, expectMatrix = false) {
  const before = canon(inputs);
  const result = run();
  check(canon(inputs) === before, id + ': input mutated');
  checkOutcome(result, expected, id, expectMatrix);
  return result;
}

function invalidCatalogMutations() {
  return [
    ['normative-admission', d => {d.normative_admission = true;}],
    ['approved-status', d => {d.status = 'APPROVED';}],
    ['wrong-format', d => {d.format = 'other';}],
    ['empty-profiles', d => {d.profiles = [];}],
    ['duplicate-profile', d => {d.profiles.push(clone(d.profiles[0]));}],
    ['self-requiring-capability', d => {d.profiles[0].capabilities[0].requires = [d.profiles[0].capabilities[0].id];}],
    ['zero-resource-amount', d => {d.profiles[0].capabilities[0].resources[0].amount = 0;}],
    ['self-dependency', d => {d.profiles[1].depends.push({id: d.profiles[1].id, revision: d.profiles[1].revision});}],
    ['unknown-dependency', d => {d.profiles[0].depends.push({id: 'missing.profile', revision: '1.0.0'});}],
    ['unknown-exclusion', d => {d.profiles[0].excludes.push({id: 'missing.profile', revision: '1.0.0'});}],
    ['duplicate-capability', d => {d.profiles[0].capabilities.push(clone(d.profiles[0].capabilities[0]));}],
    ['empty-representations', d => {d.profiles[0].capabilities[0].representations = [];}],
    ['depends-cycle', d => {
      d.profiles[0].depends = [{id: 'beta.controller', revision: '2.1.0'}];
      d.profiles[1].depends = [{id: 'alpha.telemetry', revision: '1.0.0'}];
    }],
  ];
}

const catalog = read('d06-abstract-catalog-v1.json');
const negotiation = read('d06-negotiation-vectors-v1.json');
const resources = read('d06-resource-requirement-vectors-v1.json');
for (const [document, fmt] of [[negotiation, 'oaif.d06-negotiation-vectors/1'],
                               [resources, 'oaif.d06-resource-vectors/1']]) {
  check(document.format === fmt, 'vector format');
  check(document.status === 'REVIEW_ONLY', 'vector status');
  check(document.normative_admission === false, 'vector admission');
}
const ids = [...negotiation.negotiation_vectors, ...negotiation.selection_vectors,
  ...negotiation.composition_vectors, ...resources.vectors].map(v => v.id);
check(new Set(ids).size === ids.length, 'duplicate vector ids');

let negotiationCount = 0, selectionCount = 0, compositionCount = 0, resourceCount = 0, refusals = 0;
for (const v of negotiation.negotiation_vectors) {
  const provider = clone(v.provider), consumer = clone(v.consumer);
  runVector(() => negotiate(catalog, provider, consumer), {provider, consumer}, v.expected, v.id, true);
  negotiationCount++;
}
for (const v of negotiation.selection_vectors) {
  const profile = clone(v.profile), requested = clone(v.requested);
  runVector(() => selectCapabilities(catalog, profile, requested), {profile, requested}, v.expected, v.id);
  selectionCount++;
}
for (const v of negotiation.composition_vectors) {
  const refs = clone(v.refs);
  runVector(() => compose(catalog, refs), {refs}, v.expected, v.id);
  compositionCount++;
}
for (const v of resources.vectors) {
  const provider = clone(v.provider), consumer = clone(v.consumer);
  runVector(() => negotiate(catalog, provider, consumer), {provider, consumer}, v.expected, v.id, true);
  resourceCount++;
}
for (const v of [...negotiation.negotiation_vectors, ...resources.vectors,
    ...negotiation.selection_vectors, ...negotiation.composition_vectors])
  if (v.expected.status !== 'OK') refusals++;

const validProvider = {profile: {id: 'alpha.telemetry', revision: '1.0.0'}, offers: ['sampling']};
const validConsumer = {profile: {id: 'beta.controller', revision: '2.1.0'},
  needs: [{id: 'sampling'}], representations: ['parsed-json'], budget: {memory_bytes: 8192}};
let invalidCatalogs = 0;
for (const [name, mutate] of invalidCatalogMutations()) {
  const broken = clone(catalog);
  mutate(broken);
  for (const outcome of [negotiate(broken, validProvider, validConsumer),
      selectCapabilities(broken, validProvider.profile, ['sampling']),
      compose(broken, [validProvider.profile])]) {
    check(outcome.status === 'INVALID_CATALOG', 'bad catalog ' + name);
    check(outcome.details !== null && typeof outcome.details === 'object' &&
      Object.keys(outcome.details).length > 0, 'bad catalog details ' + name);
    invalidCatalogs++;
  }
}
let invalidEndpoints = 0;
const badProviders = [
  {profile: {id: 'alpha.telemetry'}, offers: ['sampling']},
  {profile: {id: 'alpha.telemetry', revision: '1.0.0'}, offers: []},
  {profile: {id: 'alpha.telemetry', revision: '1.0.0'}, offers: ['sampling'], extra: 1},
];
const badConsumers = [
  {profile: {id: 'beta.controller', revision: '2.1.0'},
    needs: [{id: 'sampling'}, {id: 'sampling'}], representations: ['parsed-json'], budget: {}},
  {profile: {id: 'beta.controller', revision: '2.1.0'},
    needs: [{id: 'sampling', version: '01.2.3'}], representations: ['parsed-json'], budget: {}},
  {profile: {id: 'beta.controller', revision: '2.1.0'},
    needs: [{id: 'sampling'}], representations: [], budget: {}},
  {profile: {id: 'beta.controller', revision: '2.1.0'},
    needs: [{id: 'sampling'}], representations: ['parsed-json'], budget: {memory_bytes: -1}},
];
for (const endpoint of badProviders) {
  check(negotiate(catalog, endpoint, validConsumer).status === 'INVALID_ENDPOINT', 'bad provider endpoint');
  invalidEndpoints++;
}
for (const endpoint of badConsumers) {
  check(negotiate(catalog, validProvider, endpoint).status === 'INVALID_ENDPOINT', 'bad consumer endpoint');
  invalidEndpoints++;
}

const summary = {
  composition_vectors: compositionCount,
  format: 'oaif.d06-negotiation-check/1',
  invalid_catalogs: invalidCatalogs,
  invalid_endpoints: invalidEndpoints,
  negotiation_vectors: negotiationCount,
  normative_admission: false,
  refusal_outcomes: refusals,
  resource_vectors: resourceCount,
  selection_vectors: selectionCount,
  status: 'PASS',
};
console.log(canon(summary));