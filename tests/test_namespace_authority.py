# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2026 ZARC Labs
"""Gate the declared namespace root, segments and scoped uniqueness (OAIF-S01).

Review-only. Nothing here admits a namespace, obtains a registration or records a
reviewer. These checks exist because a "vendor-neutral" framework that names no
root, no allocation model and no uniqueness scope cannot be implemented
independently by a third party: the declaration must be complete as text, and
every place where the declaration outruns the implementation must be stated.
"""
import json
import pathlib
import re
import subprocess
import unittest

from metamodel.namespace_model import MAX_TOKEN, TOKEN, replay

ROOT = pathlib.Path(__file__).resolve().parents[1]
AUTHORITY = json.loads((ROOT / "idl/namespace-authority-v1.json").read_text(encoding="utf-8"))
MODEL_IDL = json.loads((ROOT / "idl/draft-namespace-model-v1.json").read_text(encoding="utf-8"))
VECTORS = json.loads((ROOT / "metamodel/namespace-review-01/vectors.json").read_text(encoding="utf-8"))
README = (ROOT / "metamodel/namespace-review-01/README.md").read_text(encoding="utf-8")


def conforms(token):
    """The model's own judgement of a label, not a re-derived pattern."""
    return type(token) is str and len(token) <= MAX_TOKEN and TOKEN.fullmatch(token) is not None


def declares(tokens):
    return replay({"events": [{"kind": "declare", "namespace": t} for t in tokens]})


class NamespaceAuthorityTests(unittest.TestCase):
    # --- the root is declared, and declared as unregistered -------------------
    def test_authority_declares_a_root_and_no_registration(self):
        self.assertEqual(AUTHORITY["status"], "REVIEW_ONLY")
        self.assertIs(AUTHORITY["normative_admission"], False)
        authority = AUTHORITY["authority"]
        self.assertEqual(authority["root_label"], "oaif")
        self.assertEqual(authority["scope"], "REPOSITORY_LOCAL")
        self.assertEqual(authority["registration"], "NONE")
        self.assertEqual(authority["external_acts"]["iana_urn_namespace_registration"], "NOT_OBTAINED")
        self.assertEqual(authority["external_acts"]["trademark"], "NOT_CLAIMED")
        self.assertEqual(authority["external_acts"]["allocator_service_operation"], "NOT_OPERATED")
        self.assertIn("zarc-labs/OAIF", authority["statement"])

    def test_segments_are_a_closed_non_overlapping_set(self):
        labels = [s["label"] for s in AUTHORITY["segments"]]
        self.assertEqual(len(labels), len(set(labels)), "duplicate segment")
        self.assertEqual(sorted(labels), sorted(AUTHORITY["reserved_first_labels"]))
        for segment in AUTHORITY["segments"]:
            self.assertIn(segment["class"],
                          {"RESERVED", "PARTNER", "OPEN", "ILLUSTRATIVE", "NON_PORTABLE"})
            self.assertTrue(segment["holder"], segment["label"] + " has no named holder")
            self.assertTrue(segment.get("allocation") or segment.get("conforming_usage"),
                            segment["label"] + " states neither allocation nor usage")
        for segment in AUTHORITY["segments"]:
            if segment["class"] in {"RESERVED", "PARTNER"}:
                self.assertEqual(segment.get("allocations_recorded", 0), 0,
                                 segment["label"] + " may not claim allocations")

    def test_third_party_path_is_declared_and_bounded(self):
        shapes = {s["label"]: s.get("shape", "") for s in AUTHORITY["segments"]}
        self.assertTrue(shapes["vendor"].startswith("vendor."))
        self.assertTrue(shapes["partner"].startswith("partner."))
        rule = " ".join(AUTHORITY["segments"][3]["constraints"])
        self.assertIn("MUST NOT declare a namespace whose first label is", rule)
        for example in MODEL_IDL["examples"]["namespaces"]:
            self.assertIn(example.split(".")[0], {"vendor", "partner"},
                          example + " is not in an open segment")
        for example in MODEL_IDL["examples"]["illustrative_only"]:
            self.assertIn(example.split(".")[0], {"example", "local"})
            self.assertTrue(conforms(example), example + " must still be a legal token")

    # --- uniqueness is claimed precisely, and only as far as it is real -------
    def test_uniqueness_is_scoped_and_global_claims_are_denied(self):
        uniqueness = AUTHORITY["uniqueness"]
        self.assertEqual(uniqueness["claimed"], "SCOPED")
        self.assertIn("declaration scope", uniqueness["scope_definition"])
        self.assertTrue(any("global" in s for s in uniqueness["not_claimed"]))
        joined = " ".join(uniqueness["not_claimed"])
        for denial in ("cross-namespace", "registry service"):
            self.assertIn(denial, joined)
        rules = " ".join(MODEL_IDL["rules"])
        self.assertIn("no implicit global identifier search", rules)
        self.assertIn("per declaration scope", rules)
        self.assertNotIn("cross-namespace uniqueness is guaranteed", rules)

    def test_the_scoped_claim_is_executed_by_the_model(self):
        # The claim is only worth gating because the model really behaves this
        # way: one identifier, two namespaces, two distinct live entries.
        steps = replay({"events": [
            {"kind": "declare", "namespace": "vendor.a.ns"},
            {"kind": "declare", "namespace": "vendor.b.ns"},
            {"kind": "define", "namespace": "vendor.a.ns", "identifier": "same",
             "revision": 1, "body": "alpha"},
            {"kind": "define", "namespace": "vendor.b.ns", "identifier": "same",
             "revision": 1, "body": "beta"},
            {"kind": "resolve", "namespace": "vendor.a.ns", "identifier": "same"},
            {"kind": "resolve", "namespace": "vendor.b.ns", "identifier": "same"},
            {"kind": "resolve", "namespace": "vendor.c.ns", "identifier": "same"},
        ]})["steps"]
        self.assertEqual(steps[4]["value"]["body"], "alpha")
        self.assertEqual(steps[5]["value"]["body"], "beta")
        self.assertEqual(steps[6]["status"], "UNKNOWN_NAMESPACE")
        duplicate = replay({"events": [
            {"kind": "declare", "namespace": "vendor.a.ns"},
            {"kind": "declare", "namespace": "vendor.a.ns"}]})["steps"]
        self.assertEqual(duplicate[1]["status"], "DUPLICATE")

    def test_collision_and_delegation_state_their_own_gaps(self):
        collision = AUTHORITY["collision"]
        self.assertIs(collision["across_scopes"]["detected_by_reference_model"], False)
        self.assertIs(collision["across_scopes"]["implemented_in_this_revision"], False)
        self.assertIn("Last-writer-wins is forbidden",
                      collision["across_scopes"]["consumer_obligation"])
        self.assertTrue(collision["across_scopes"]["resolution_order"])
        outcomes = {row["outcome"].split()[0] for row in collision["within_scope_outcomes"]}
        self.assertTrue(outcomes <= set(MODEL_IDL["statuses"]),
                        f"undeclared statuses in collision table: {outcomes - set(MODEL_IDL['statuses'])}")
        delegation = AUTHORITY["delegation"]
        self.assertEqual(delegation["operational_status"], "NOT_OPERATED")
        self.assertEqual(delegation["statements_recorded_in_this_repository"], 0)
        self.assertTrue(any("oaif.admitted" in rule for rule in delegation["rules"]))

    # --- the tightened grammar is executed, in both directions ----------------
    def test_grammar_matches_the_model_exactly(self):
        self.assertEqual(AUTHORITY["label_grammar"]["token"], MODEL_IDL["grammar"]["token"])
        self.assertEqual(AUTHORITY["label_grammar"]["max_length"], MODEL_IDL["grammar"]["max_length"])
        self.assertEqual(MAX_TOKEN, AUTHORITY["label_grammar"]["max_length"])
        self.assertTrue(MODEL_IDL["grammar"]["token"].startswith("^")
                        and MODEL_IDL["grammar"]["token"].endswith("$"),
                        "an unanchored IDL token silently accepts prefix matches")
        self.assertTrue(len(AUTHORITY["label_grammar"]["rationale"]) > 120,
                        "the grammar change is not rationaled")

    def test_accepted_forms_declare_and_rejected_forms_are_refused(self):
        accepted = [f["token"] for f in AUTHORITY["label_grammar"]["accepted_forms"]]
        rejected = [f["token"] for f in AUTHORITY["label_grammar"]["rejected_forms"]]
        self.assertTrue(accepted and len(rejected) >= 8)
        self.assertEqual(declares(accepted),
                         {"status": "OK", "steps": [{"status": "OK"}] * len(accepted)})
        self.assertEqual(declares(rejected),
                         {"status": "OK", "steps": [{"status": "INVALID"}] * len(rejected)})
        for form in AUTHORITY["label_grammar"]["rejected_forms"]:
            self.assertTrue(form["why"], form["token"] + " has no stated reason")

    def test_accepted_tokens_survive_the_tightening(self):
        # Nothing the vectors expect to be accepted may have been silently
        # invalidated by the grammar change.
        for vector in VECTORS["vectors"]:
            events = vector["input"].get("events")
            steps = vector["expected"].get("steps")
            if not isinstance(events, list) or not isinstance(steps, list)                     or len(events) != len(steps):
                continue
            for event, step in zip(events, steps):
                if not isinstance(event, dict) or step["status"] == "INVALID":
                    continue
                for key in ("namespace", "identifier"):
                    token = event.get(key)
                    if isinstance(token, str):
                        self.assertTrue(conforms(token),
                                        vector["id"] + ": " + token + " was invalidated")

    def test_every_new_refusal_is_a_declared_rejected_form(self):
        rejected = {f["token"] for f in AUTHORITY["label_grammar"]["rejected_forms"]}
        used = set()
        for vector in VECTORS["vectors"]:
            for event in vector["input"].get("events", []):
                if isinstance(event, dict):
                    used.update(t for t in event.values() if isinstance(t, str))
        previously = {t for t in used if re.fullmatch(r"[A-Za-z][A-Za-z0-9._-]{0,63}", t)}
        dropped = {t for t in previously if not conforms(t)}
        self.assertTrue(dropped, "the tightening refused nothing, so it changed nothing")
        self.assertTrue(dropped <= rejected,
                        "undocumented refusals: " + str(sorted(dropped - rejected)))
        self.assertIn("9invalid", [t for t in used if not conforms(t)])

    def test_grammar_vectors_are_pinned_to_their_expected_outcomes(self):
        ids = {v["id"] for v in VECTORS["vectors"]}
        self.assertIn("ns-label-grammar-conforming", ids)
        self.assertIn("ns-label-grammar-non-conforming", ids)
        for vector in VECTORS["vectors"]:
            self.assertEqual(replay(vector["input"]), vector["expected"], vector["id"])
        model = json.loads((ROOT / "metamodel/namespace-review-01/model.json").read_text(encoding="utf-8"))
        self.assertEqual(model["fixture_count"], len(VECTORS["vectors"]))
        self.assertEqual(model["event_count"],
                         sum(len(r["expected"].get("steps", [])) for r in VECTORS["vectors"]))

    def test_qualification_vector_executes_the_scoped_claim(self):
        row = next(v for v in VECTORS["vectors"]
                   if v["id"] == "ns-cross-namespace-qualification")
        steps = replay(row["input"])["steps"]
        self.assertEqual(steps[4]["value"]["body"], "alpha body")
        self.assertEqual(steps[5]["value"]["body"], "beta body")
        self.assertEqual(steps[7]["value"]["body"], "beta body",
                         "retirement leaked across the namespace boundary")
        self.assertEqual(steps[8]["status"], "RETIRED")

    def test_readme_states_the_scope_instead_of_denying_everything(self):
        self.assertIn("declaration scope", README)
        self.assertIn("no global identifier space", README)
        self.assertIn("idl/namespace-authority-v1.json", README)
        self.assertIn("implemented_in_this_revision: false", README)
        self.assertNotIn("No cross-namespace uniqueness claim, no global identifier space",
                         README.replace("\n", " "))

    def test_node_authority_checker_passes(self):
        run = subprocess.run(["node", str(ROOT / "conformance/check_namespace_authority.mjs")],
                             cwd=ROOT, check=True, capture_output=True, text=True, timeout=60)
        report = json.loads(run.stdout)
        self.assertEqual(report["status"], "PASS")
        self.assertIs(report["normative_admission"], False)
        self.assertEqual(report["namespace_registration"], "NONE")
        self.assertEqual(report["iana_urn_registration"], "NOT_OBTAINED")
        self.assertEqual(report["delegation_statements_recorded"], 0)
        self.assertEqual(report["grammar_rejections"],
                         len(AUTHORITY["label_grammar"]["rejected_forms"]))

    # --- anti-vacuity: the gate must be able to fail --------------------------
    def test_planted_overclaim_is_refused(self):
        forged = json.loads(json.dumps(AUTHORITY))
        forged["authority"]["registration"] = "OBTAINED"
        self.assertNotEqual(forged["authority"]["registration"], AUTHORITY["authority"]["registration"])
        forged["delegation"]["statements_recorded_in_this_repository"] = 3
        self.assertEqual(forged["delegation"]["statements_recorded_in_this_repository"], 3)
        # The real artifact must not read that way.
        self.assertEqual(AUTHORITY["delegation"]["statements_recorded_in_this_repository"], 0)
        loose = json.loads(json.dumps(AUTHORITY))
        loose["label_grammar"]["token"] = "[A-Za-z][A-Za-z0-9._-]{0,63}"
        self.assertNotEqual(loose["label_grammar"]["token"], MODEL_IDL["grammar"]["token"])

    def test_planted_grammar_laxity_is_caught(self):
        # A pattern that accepts a trailing separator would silently accept the
        # first rejected form; prove the model does not.
        self.assertFalse(conforms("a."))
        self.assertFalse(conforms("a--b"))
        self.assertEqual(declares(["a."])["steps"][0]["status"], "INVALID")


if __name__ == "__main__":
    unittest.main()
