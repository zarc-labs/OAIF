# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle verification-disposition computation over the 90 draft-increment
candidate requirements.

Single source of truth shared by the review document
(``docs/verification-bundle-disposition-review.md``) and its regression test
(``tests/test_verification_bundle_disposition_review.py``). Inputs are the read-only
``requirements/draft-increment-01/candidates.json`` and
``requirements/draft-increment-01/review-evidence-index.json``; nothing here
modifies them and nothing claims normative admission.

Case binding (finding OAIF-C07)
-------------------------------
A disposition of ``executable-test`` used to be granted whenever the candidate's
free-text ``method`` field happened to contain the substring ``test``, with the
cited files copied from a hand-maintained index. That is a claim, not evidence:
measured at this revision, 58 rows carried ``executable-test`` while ZERO of the
90 requirement ids appeared anywhere inside the files those rows cited.

This module now requires an obligation -> case binding, and validates it against
the repository instead of trusting prose:

``CASE_BINDINGS[requirement]`` lists ``<path>#<Class.method>`` cites. A cite is
VALIDATED only when (a) the file exists, (b) it declares that test case, and
(c) the requirement id literally appears inside that case's source, i.e. the
case states which obligation it executes. ``validate_binding`` re-reads the
files, so a binding cannot survive the test being deleted or rewritten.

Disposition rules (applied in order, deterministically):

1. Evidence-index disposition ``EXTERNAL_OR_APPROVAL_GATE``
   -> ``external-gate``; references the indexed review tests that carry the
   owner-gated admission/review evidence.
2. Evidence-index disposition ``RESEARCH_LEAD_ONLY``
   -> ``analysis``; these are exactly the requirements without explicit case
   links, so each receives a deliberate analysis disposition tied to its
   candidate record (research-lead gated; executable cases remain open).
3. A VALIDATED case binding -> ``executable-test``. The binding, not the method
   string, is what earns the class; a candidate whose method says ``test`` but
   which no executing case names is refused that class.
4. Otherwise -> ``review`` (or ``analysis`` when no design reference is indexed).

The previous hand-written ``OAIF-REQ-C030`` promotion is gone: that requirement
now reaches ``executable-test`` the same way every other row does, through a
validated binding on the offline bundle tests.
"""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = "requirements/draft-increment-01/candidates.json"
INDEX = "requirements/draft-increment-01/review-evidence-index.json"

# verification-bundle supplementary artifacts cited for requirements they directly exercise.
SUPPLEMENTS = {
    "OAIF-REQ-C011": ["test-vectors/d08-golden-numeric-v1.json"],
    "OAIF-REQ-C012": ["test-vectors/d08-golden-observation-v1.json"],
    "OAIF-REQ-C013": ["test-vectors/d08-golden-observation-v1.json"],
    "OAIF-REQ-C014": ["test-vectors/d08-golden-envelope-v1.json"],
    "OAIF-REQ-C015": ["test-vectors/d08-golden-envelope-v1.json"],
    "OAIF-REQ-C016": ["test-vectors/d08-golden-envelope-v1.json"],
    "OAIF-REQ-C021": ["conformance/verification_version_compat.py"],
    "OAIF-REQ-C022": ["conformance/verification_version_compat.py"],
    "OAIF-REQ-C025": ["test-vectors/d08-golden-binary32-v1.json"],
    "OAIF-REQ-C028": ["conformance/verification_crosslang_aggregate.py"],
    "OAIF-REQ-C030": ["conformance/verification_bundle.py", "tests/test_verification_bundle.py"],
    "OAIF-REQ-C073": ["test-vectors/d08-golden-observation-v1.json",
                      "test-vectors/d08-golden-numeric-v1.json",
                      "test-vectors/d08-golden-binary32-v1.json",
                      "test-vectors/d08-golden-envelope-v1.json"],
    "OAIF-REQ-C078": ["test-vectors/d08-golden-binary32-v1.json"],
    "OAIF-REQ-C082": ["test-vectors/d08-golden-observation-v1.json"],
}

# Obligation -> executing case. Each cite names the test file AND the case inside
# it; validate_binding() proves the requirement id is stated at that location.
MM = "tests/test_review_metamodel.py#ReviewMetamodelTests."
QR = "tests/test_quantity_review.py#QuantityReviewTests."
OR = "tests/test_outcome_review.py#OutcomeReviewTests."
RR = "tests/test_representation_review.py#RepresentationReviewTests."
BR = "tests/test_behavior_review.py#BehaviorReviewTests."
SP = "tests/test_stateful_profiles.py#StatefulProfileTests."
EN = "tests/test_observation_envelope_profile.py#EnvelopeTests."
GS = "tests/test_governed_service_profile.py#GovernedServiceTests."
OP = "tests/test_observation_profile.py#ObservationProfileTests."
ST = "tests/test_structured_type_model.py#StructuredTypeModelTest."
CR = "tests/test_compatibility_review.py#CompatibilityReviewTests."
NR = "tests/test_communication_review.py#CommunicationReviewTests."
MD = "tests/test_measurement_diagnostic_profiles.py#MeasurementDiagnosticTests."
CS = "tests/test_counter_sdk_review.py#CounterSDKReviewTests."
CA = "tests/test_candidate_alignment.py#CandidateAlignmentTests."
CI = "tests/test_candidate_requirements_increment.py#CandidateRequirementsTests."
RC = "tests/test_review_conformance_runner.py#ReviewConformanceRunnerTests."
DP = "tests/test_draft_profile_bundle.py#DraftProfileBundleTests."
RB = "tests/test_review_bundle.py#ReviewBundleTests."
NP = "tests/test_numeric_profile.py#NumericProfileTests."
B32 = "tests/test_binary32_profile.py#Binary32Tests."
GV = "tests/test_verification_bundle_golden_vectors.py#GoldenVectorSchemaTests."
VB = "tests/test_verification_bundle.py#BundleExecutionEvidenceTests."

CASE_BINDINGS = {
    "OAIF-REQ-C002": [MM + "test_valid", MM + "test_reversed_integer_bounds",
                      MM + "test_noncanonical_integer_bound", QR + "test_catalog_structure"],
    "OAIF-REQ-C003": [QR + "test_all_vectors", QR + "test_catalog_structure",
                      MM + "test_dimension_mismatch"],
    "OAIF-REQ-C004": [MM + "test_programme_d_identities_are_mapped",
                      MM + "test_series_base_pin_is_not_rewritten", OR + "test_catalog_trace"],
    "OAIF-REQ-C005": [RR + "test_python_fixtures", RR + "test_js_fixtures",
                      MM + "test_lost_clock_cannot_have_time_fields"],
    "OAIF-REQ-C006": [MM + "test_valid", MM + "test_evidence_revision_holds_the_cited_sources"],
    "OAIF-REQ-C007": [MM + "test_false_admission", MM + "test_absent_specification_is_refused"],
    "OAIF-REQ-C008": [CR + "test_candidate_profiles_preserved"],
    "OAIF-REQ-C009": [CR + "test_js_vectors", CR + "test_existing_negotiation_comparison"],
    "OAIF-REQ-C011": [MM + "test_zero_scale_denominator", NP + "test_invalid_noninteger_inputs",
                      NP + "test_all_positions_reject_signed_32_bit_range_overflow",
                      RR + "test_python_fixtures"],
    "OAIF-REQ-C012": [OP + "test_registry_and_review_vectors", QR + "test_catalog_structure"],
    "OAIF-REQ-C013": [OP + "test_registry_and_review_vectors"],
    "OAIF-REQ-C014": [SP + "test_clock_vectors", EN + "test_freshness"],
    "OAIF-REQ-C015": [SP + "test_clock_vectors", EN + "test_vectors"],
    "OAIF-REQ-C016": [RR + "test_python_fixtures", EN + "test_vectors"],
    "OAIF-REQ-C017": [SP + "test_sequence_vectors", EN + "test_streams_and_epoch"],
    "OAIF-REQ-C018": [EN + "test_streams_and_epoch", SP + "test_sequence_vectors"],
    "OAIF-REQ-C019": [GS + "test_vectors", BR + "test_existing_transition_table",
                      BR + "test_governed_source_behavior"],
    "OAIF-REQ-C020": [GS + "test_vectors", SP + "test_service_vectors", SP + "test_invalid_graphs"],
    "OAIF-REQ-C021": [CR + "test_existing_negotiation_comparison", SP + "test_negotiation_vectors"],
    "OAIF-REQ-C023": [NR + "test_vectors"],
    "OAIF-REQ-C024": [NR + "test_vectors"],
    "OAIF-REQ-C025": [RR + "test_python_fixtures", RR + "test_js_fixtures", B32 + "test_vectors"],
    "OAIF-REQ-C027": [CS + "test_installed_native_consumers"],
    "OAIF-REQ-C028": [RC + "test_registry_inventory", RC + "test_missing_tool_is_not_pass"],
    "OAIF-REQ-C030": [DP + "test_exact_commit_reproducibility_and_offline_inspection",
                      VB + "test_build_without_execution_reports_cannot_claim_pass"],
    "OAIF-REQ-C038": [MD + "test_diagnostics"],
    "OAIF-REQ-C044": [MD + "test_measurement"],
    "OAIF-REQ-C048": [CI + "test_candidate_scope_and_trace"],
    "OAIF-REQ-C072": [ST + "test_review_campaign"],
    "OAIF-REQ-C073": [GV + "test_every_file_covers_positive_negative_and_boundary"],
    "OAIF-REQ-C074": [MD + "test_measurement"],
    "OAIF-REQ-C075": [CA + "test_alignment_and_generation", CA + "test_profile_graph"],
    "OAIF-REQ-C076": [MM + "test_missing_attribute", MM + "test_missing_rationale",
                      MM + "test_worked_disposition_requires_a_contract_row"],
    "OAIF-REQ-C077": [CS + "test_generation"],
    "OAIF-REQ-C078": [RR + "test_python_fixtures", B32 + "test_noninteger"],
    "OAIF-REQ-C080": [CR + "test_js_vectors"],
    "OAIF-REQ-C082": [OP + "test_registry_and_review_vectors", GV + "test_reference_vectors_exist_and_are_review_only"],
    "OAIF-REQ-C083": [EN + "test_freshness", SP + "test_clock_vectors"],
    "OAIF-REQ-C084": [SP + "test_sequence_vectors", GS + "test_vectors"],
    "OAIF-REQ-C085": [NR + "test_vectors"],
    "OAIF-REQ-C086": [NR + "test_vectors"],
    "OAIF-REQ-C087": [NR + "test_vectors"],
    "OAIF-REQ-C088": [CR + "test_js_vectors", CR + "test_candidate_profiles_preserved"],
    "OAIF-REQ-C089": [RB + "test_refuse_unlisted_files_in_committed_candidate_tree",
                      RB + "test_exact_revision_and_reproducibility"],
}

# Requirements whose claim was previously executable-test and is now recorded at
# its honest lower class, with the blocking scope. Nothing here is a pass claim.
UNBOUND_NOTES = {
    "OAIF-REQ-C026": "NO_EXECUTING_CASE: no test publishes or compares a measured/analyzed "
                     "resource bound; owner decision required on which bound is claimed",
    "OAIF-REQ-C064": "NO_EXECUTING_CASE: no work-package register exists in the tree to check "
                     "against declared evidence; blocking scope = governance work packages",
    "OAIF-REQ-C079": "NO_EXECUTING_CASE: no executing case maps binding-level error outcomes to "
                     "semantic contract outcomes for a declared binding",
    "OAIF-REQ-C081": "NO_EXECUTING_CASE: the review SDK builds and links but no case asserts a "
                     "no-heap/static-allocation configuration",
}

FUTURE_PROFILE_NOTE = ("DESIGN_REVIEW_ONLY: the cited case asserts verification_plan state "
                       "PLANNED_NOT_EXECUTED, so no executing case exists for this obligation")
for _requirement in ("OAIF-REQ-C036", "OAIF-REQ-C037", "OAIF-REQ-C039", "OAIF-REQ-C040",
                     "OAIF-REQ-C041", "OAIF-REQ-C042", "OAIF-REQ-C043", "OAIF-REQ-C045",
                     "OAIF-REQ-C046", "OAIF-REQ-C047"):
    UNBOUND_NOTES[_requirement] = FUTURE_PROFILE_NOTE

DISPOSITIONS = ("executable-test", "analysis", "review", "external-gate")
BOUND = "BOUND"
UNBOUND = "UNBOUND"


def load_inputs(root=ROOT):
    candidates = json.loads((Path(root) / CANDIDATES).read_text(encoding="utf-8"))
    index = json.loads((Path(root) / INDEX).read_text(encoding="utf-8"))
    records = {record["id"]: record for record in candidates["records"]}
    rows = {row["requirement"]: row for row in index["rows"]}
    if sorted(records) != sorted(rows) or len(records) != 90:
        raise ValueError("candidate/index requirement sets disagree")
    return candidates, records, index, rows


def _case_source(source, tree, case):
    """Return the source text of ``Class.method`` (or ``method``) inside a parsed file."""
    def found(node):
        return ast.get_source_segment(source, node) or ""

    parts = case.split(".")
    if len(parts) == 2:
        holder, method = parts
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name == holder:
                for inner in node.body:
                    if isinstance(inner, ast.FunctionDef) and inner.name == method:
                        return found(inner)
        return None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == case:
            return found(node)
    return None



def validate_binding(root, requirement, cite):
    """Return (ok, reason). Proves the case exists and states the requirement id."""
    path, _, case = cite.partition("#")
    if not case:
        return False, f"binding {cite} names no case identifier"
    file = Path(root) / path
    if not file.is_file():
        return False, f"cited test file absent: {path}"
    source = file.read_text(encoding="utf-8")
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return False, f"cited test file does not parse: {path} ({error})"
    segment = _case_source(source, tree, case)
    if segment is None:
        return False, f"case absent from {path}: {case}"
    if requirement not in segment:
        return False, (f"{path}#{case} does not state {requirement}; the case does not "
                       "declare which obligation it executes")
    if "def test" not in segment:
        return False, f"{path}#{case} is not a test case"
    return True, ""


def binding_state(root, requirement):
    """Classify one requirement's obligation -> case binding."""
    cites = CASE_BINDINGS.get(requirement, [])
    checked = [(cite,) + validate_binding(root, requirement, cite) for cite in cites]
    valid = [cite for cite, ok, _reason in checked if ok]
    invalid = [{"cite": cite, "reason": reason} for cite, ok, reason in checked if not ok]
    if valid:
        return BOUND, valid, invalid, ""
    if cites:
        reasons = "; ".join(row["reason"] for row in invalid) or "no declared cite"
        return UNBOUND, [], invalid, "BINDING_FAILED: " + reasons
    return UNBOUND, [], [], UNBOUND_NOTES.get(
        requirement, "NO_EXECUTING_CASE: no case in the tree names this requirement")


def disposition_for(requirement, record, row, binding, binding_note):
    """Return (disposition, references, note) for one requirement."""
    if row["disposition"] == "EXTERNAL_OR_APPROVAL_GATE":
        references = [item["path"] for item in row.get("related_tests", [])]
        return "external-gate", references, \
            "owner-gated admission/review evidence; no track-local closure"
    if row["disposition"] == "RESEARCH_LEAD_ONLY":
        references = [f"{CANDIDATES}#{requirement}"]
        return "analysis", references, \
            "no explicit case link; research-lead gated analysis disposition"
    if binding == BOUND:
        references = [item["path"] for item in row.get("related_tests", [])]
        note = ""
        if "test" not in record["method"]:
            note = (f"reaches executable-test through a validated case binding, not through "
                    f"the candidate method string ('{record['method']}')")
        return "executable-test", references, note
    references = ([item["path"] for item in row["related_design"]] if row.get("related_design")
                  else [item["path"] for item in row["related_tests"]] if row.get("related_tests")
                  else [f"{CANDIDATES}#{requirement}"])
    fallback = "review" if row.get("related_design") else "analysis"
    return fallback, references, binding_note


def compute_all(root=ROOT):
    _candidates, records, _index, rows = load_inputs(root)
    results = {}
    for requirement in sorted(records):
        binding, valid, invalid, note = binding_state(root, requirement)
        disposition, references, extra = disposition_for(
            requirement, records[requirement], rows[requirement], binding, note)
        reasons = list(dict.fromkeys(part for part in (extra, note) if part))
        results[requirement] = {
            "domain": records[requirement]["domain"],
            "method": records[requirement]["method"],
            "indexed_disposition": rows[requirement]["disposition"],
            "disposition": disposition,
            "references": references,
            "binding": binding,
            "bindings": valid,
            "binding_failures": invalid,
            "supplements": SUPPLEMENTS.get(requirement, []),
            "note": "; ".join(reasons),
        }
    return results


def summary(results):
    counts = {name: 0 for name in DISPOSITIONS}
    for row in results.values():
        counts[row["disposition"]] += 1
    return counts


def binding_summary(results):
    """Measured obligation -> case coverage, the number the claim used to hide."""
    return {
        "requirements": len(results),
        "bound": sum(1 for row in results.values() if row["binding"] == BOUND),
        "unbound": sum(1 for row in results.values() if row["binding"] == UNBOUND),
        "executable_test": sum(1 for row in results.values()
                               if row["disposition"] == "executable-test"),
        "executable_test_unbound": sum(1 for row in results.values()
                                       if row["disposition"] == "executable-test"
                                       and row["binding"] != BOUND),
        "cases_cited": sum(len(row["bindings"]) for row in results.values()),
        "cases_cited_distinct": len({cite for row in results.values()
                                    for cite in row["bindings"]}),
    }
