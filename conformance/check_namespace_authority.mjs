// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Machine check of the OAIF namespace authority declaration (OAIF-S01) and of
// the schema identity scheme declared for successor artifacts (OAIF-S02).
// Review-only: nothing here admits a namespace, obtains a registration or
// certifies anything.
import {readFileSync, existsSync} from "node:fs";
import assert from "node:assert/strict";
import {replay} from "../metamodel/namespace_model.mjs";

const root = new URL("../", import.meta.url);
const read = p => JSON.parse(readFileSync(new URL(p, root), "utf8"));
const authority = read("idl/namespace-authority-v1.json");
const identity = read("idl/schema-identity-v1.json");
const idl = read("idl/draft-namespace-model-v1.json");

assert(authority.status === "REVIEW_ONLY" && authority.normative_admission === false, "authority scope");
assert(identity.status === "REVIEW_ONLY" && identity.normative_admission === false, "identity scope");

// --- the root is declared, and declared as unregistered --------------------
assert(authority.authority.root_label === "oaif", "namespace root label");
assert(authority.authority.scope === "REPOSITORY_LOCAL", "authority scope is repository-local");
assert(authority.authority.registration === "NONE", "no registration may be declared");
assert(authority.authority.external_acts.iana_urn_namespace_registration === "NOT_OBTAINED", "IANA act");
assert(authority.authority.external_acts.allocator_service_operation === "NOT_OPERATED", "allocator act");

// --- segments are closed, non-overlapping and every rule names a segment ---
const labels = authority.segments.map(s => s.label);
assert(new Set(labels).size === labels.length, "duplicate segment");
assert(JSON.stringify([...labels].sort()) === JSON.stringify([...authority.reserved_first_labels].sort()),
       "segment list and reserved first-label set disagree");
const classes = new Set(authority.segments.map(s => s.class));
for (const c of classes) assert(["RESERVED", "PARTNER", "OPEN", "ILLUSTRATIVE", "NON_PORTABLE"].includes(c),
                                "unknown segment class " + c);
for (const rule of idl.rules.filter(r => r.includes("vendor.") || r.includes("partner.")))
  assert(/oaif|zarc|partner|vendor|example|local/.test(rule), "allocation rule names no segment: " + rule);

// --- uniqueness is stated as scoped, never global --------------------------
assert(authority.uniqueness.claimed === "SCOPED", "uniqueness claim");
assert(authority.uniqueness.not_claimed.some(s => /global/i.test(s)), "scoped claim must deny global uniqueness");
assert(idl.rules.some(r => r.includes("no implicit global identifier search")), "global search refusal disappeared");
// The claim is backed by an executable vector: the same identifier resolves to
// different bodies in two namespaces of one scope.
const isolation = read("metamodel/namespace-review-01/vectors.json").vectors
  .filter(v => Array.isArray(v.input.events))
  .find(v => v.input.events.filter(e => e.kind === "define").length >= 2
          && new Set(v.input.events.filter(e => e.kind === "declare").map(e => e.namespace)).size >= 2
          && new Set(v.input.events.filter(e => e.kind === "define").map(e => e.identifier)).size === 1);
assert(isolation && isolation.id === "ns-cross-namespace-qualification",
       "no cross-namespace qualification vector exists");
const steps = replay(isolation.input).steps;
const bodies = steps.filter(s => s.value).map(s => s.value.body);
assert(new Set(bodies).size >= 2 && steps[8].status === "RETIRED",
       "retirement leaked across the namespace boundary");
assert(bodies.length >= 2 &&
       "the qualification vector does not show distinct bodies per namespace");

// --- grammar vectors are machine-checked in both directions ----------------
const token = new RegExp(idl.grammar.token);
const conforms = t => token.test(t) && t.length <= idl.grammar.max_length;
for (const f of authority.label_grammar.accepted_forms) assert(conforms(f.token), "accepted form rejected: " + f.token);
for (const f of authority.label_grammar.rejected_forms) assert(!conforms(f.token), "rejected form accepted: " + f.token);
assert(authority.label_grammar.token === idl.grammar.token, "authority/model grammar drift");

// --- collision and delegation are declared, with their gaps named ---------
assert(authority.collision.across_scopes.detected_by_reference_model === false,
       "the model must not be credited with cross-scope collision detection");
assert(authority.collision.across_scopes.implemented_in_this_revision === false, "implementation state");
assert(/Last-writer-wins is forbidden/.test(authority.collision.across_scopes.consumer_obligation), "LWW refusal");
assert(authority.delegation.operational_status === "NOT_OPERATED", "delegation operational state");
assert(authority.delegation.statements_recorded_in_this_repository === 0, "no delegation may be recorded");
assert(authority.delegation.rules.some(r => r.includes("oaif.admitted")), "admitted segment is not delegable");

// --- the URN authority is disclaimed, and the successor scheme is closed ---
assert(identity.urn_namespace.registered_with_iana === false, "urn:oaif registration");
assert(identity.urn_namespace.registration_state === "NOT_OBTAINED", "urn:oaif registration state");
assert(identity.urn_namespace.scope === "LOCAL", "urn:oaif scope");
for (const legacy of identity.urn_namespace.legacy_artifacts_frozen_at_this_pin) {
  assert(existsSync(new URL(legacy.path, root)), "legacy artifact is gone: " + legacy.path);
  assert(/^urn:oaif:/.test(legacy.declared_id), "legacy identity shape");
}
assert(identity.canonical_scheme.base.startsWith("https://github.com/zarc-labs/OAIF/"),
       "canonical scheme must be repository-scoped");
assert(identity.canonical_scheme.base.endsWith("/schemas/"), "canonical scheme base shape");
const vectors = identity.conformance_vectors;
const accepts = vectors.accept.map(v => v.file + " " + v.declared_id);
const rejects = vectors.reject.map(v => v.file + " " + v.declared_id);
assert(accepts.length === 2 && accepts.length + rejects.length === 8, "identity vector count regressed");
for (const v of vectors.accept) {
  assert(v.declared_id === identity.canonical_scheme.base + v.file.split("/").pop(),
         "accept vector is not built by the declared rule: " + v.file);
  for (const r of vectors.reject) assert(r.declared_id !== v.declared_id, "accept/reject overlap");
}
const reasons = new Set(vectors.reject.map(v => v.reason));
assert(reasons.size === vectors.reject.length, "duplicate reject reason");
for (const r of vectors.reject) {
  assert(typeof r.declared_id === "string" || r.declared_id === null, "reject vector shape");
  assert(r.file.split("/").pop() !== "draft-observation-v1.json", "reject vector must not target a frozen file");
}
// The v1 artifacts keep their unregistered URN because they are digest-pinned;
// the v2 successors must carry the canonical identity.
for (const v of vectors.accept) {
  assert(existsSync(new URL(v.file, root)) || !v.file.endsWith("-v2.json"),
         "declared successor artifact missing: " + v.file);
  if (existsSync(new URL(v.file, root))) {
    const doc = read(v.file);
    assert(doc.$id === v.declared_id, "successor $id does not match the declared scheme: " + v.file);
    assert(!/^urn:oaif:/.test(doc.$id ?? ""), "successor still carries the unregistered URN: " + v.file);
  }
}
for (const legacy of identity.urn_namespace.legacy_artifacts_frozen_at_this_pin) {
  assert(read(legacy.path).$id === legacy.declared_id, "legacy $id drifted from the declaration: " + legacy.path);
}

console.log(JSON.stringify({
  schema: "oaif.namespace-authority-conformance/1",
  scope: "REVIEW_ONLY",
  segments: labels.length,
  grammar_acceptances: authority.label_grammar.accepted_forms.length,
  grammar_rejections: authority.label_grammar.rejected_forms.length,
  identity_vectors: accepts.length + rejects.length,
  qualification_vector: isolation.id,
  status: "PASS",
  normative_admission: false,
  namespace_registration: "NONE",
  iana_urn_registration: "NOT_OBTAINED",
  delegation_statements_recorded: 0,
  independent_qualification: "NOT RUN"
}));
