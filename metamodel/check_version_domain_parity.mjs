// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
// Cross-evaluator parity reporter for the single version domain.
//
// Reads the domain contract (idl/version-domain-v1.json) and the two registered
// case sets, runs every case through the JavaScript evaluator, and prints the
// OBSERVED verdicts as JSON. It asserts nothing: tests/test_versioning_model.py
// compares these verdicts against the Python evaluator's verdicts and against
// the recorded expectations, so a divergence between the two languages fails
// the test rather than this script. One domain, two grammars, one answer.
//
// Review-only: no normative admission, no production qualification.
import {readFileSync} from "node:fs";
import {parse, compare, classify, compatible, admitSequence} from "./versioning_model.mjs";

const read = name => JSON.parse(readFileSync(new URL(name, new URL("../", import.meta.url)), "utf8"));
const domain = read("idl/version-domain-v1.json");
const vectors = read("metamodel/versioning-review-01/vectors.json");
const d08 = read("test-vectors/d08-version-compat-v1.json");

const OPS = {compare, classify, compatible, admit_sequence: admitSequence};
const show = value => JSON.stringify(value === undefined ? null : value);

// Every revision-triple site is expected to agree with these two facts; the
// digit rule and the numeric bound are re-derived from the contract, never
// restated here, so this file cannot hide a drifted constant.
const component = domain.component_domain;
const MAX_COMPONENT = component.maximum;
const MAX_COMPONENT_DIGITS = component.max_decimal_digits;
const TRIPLE_ARITY = (domain.contract_families.find(f => f.id === "revision_triple") || {}).arity;

const cases = {};
for (const row of vectors.cases) {
  cases[row.id] = row.op === "admit_sequence" ? show(admitSequence(row.input)) : show(OPS[row.op](...row.input));
}

const domain_cases = {};
for (const row of d08.version_domain_boundary_cases) {
  domain_cases[row.id] = {
    parse: show(parse(row.revision)),
    compare: show(compare(row.revision, "1.0.0")),
    classify: show(classify(row.revision, "1.0.0")),
  };
}

// Boundary probe: the ceiling is admitted, the value above it is not. Reported
// rather than asserted so the Python side decides whether the pair agrees.
const probes = {};
for (const value of ["0.0.0", "65535.65535.65535", "65536.0.0", "1.0.65536", "1.0.70000",
                     "1.00.0", "01.0.0", "1.0.0.0", "1.0", "9999999999.0.0"]) {
  probes[value] = {
    parse: show(parse(value)),
    compare: show(compare(value, "1.0.0")),
    classify: show(classify(value, "1.0.0")),
    grammar: show(value.split(".").length === TRIPLE_ARITY
      && value.split(".").every(n => n.length > 0 && n.length <= MAX_COMPONENT_DIGITS
          && /^[0-9]+$/.test(n) && (n === "0" || n[0] !== "0") && Number(n) <= MAX_COMPONENT)),
  };
}

console.log(JSON.stringify({
  schema: "oaif.version-domain-parity/1",
  status: "REVIEW_ONLY",
  normative_admission: false,
  independent_qualification: "NOT RUN",
  version_domain: domain.format,
  max_component: MAX_COMPONENT,
  max_component_digits: MAX_COMPONENT_DIGITS,
  cases,
  domain_cases,
  probes,
}));
