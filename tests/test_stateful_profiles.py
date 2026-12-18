import json
from pathlib import Path
import subprocess
import unittest
from conformance.stateful import anchor, project, begin_sequence, observe, service_registry, transition, negotiate, MAX

ROOT = Path(__file__).resolve().parents[1]


class StatefulProfileTests(unittest.TestCase):
    def test_clock_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C014, OAIF-REQ-C015, OAIF-REQ-C083 (see conformance/verification_disposition.py).
        fixture = json.loads((ROOT / "test-vectors/draft-stateful-v1.json").read_text())
        for case in fixture["clock"]:
            with self.subTest(case=case["id"]):
                clock = anchor(*case["anchor"])
                for step in case["steps"]:
                    clock, result = project(clock, *step["input"])
                    self.assertEqual(list(result), step["expected"])

    def test_invalid_anchor(self):
        for args in (("d","e",0,0,1,2,0,2,10),
                     ("d","e",0,0,2,1,0,0,10),
                     ("d","e",0,0,2,1,1000001,2,10)):
            with self.assertRaises(ValueError):
                anchor(*args)

    def test_sequence_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C017, OAIF-REQ-C018, OAIF-REQ-C084 (see conformance/verification_disposition.py).
        fixture = json.loads((ROOT / "test-vectors/draft-stateful-v1.json").read_text())
        observation = json.loads((ROOT / "test-vectors/draft-observation-v1.json").read_text())["vectors"][0]["record"]
        for case in fixture["sequence"]:
            with self.subTest(case=case["id"]):
                state = begin_sequence(observation["producer"], observation["epoch"], observation["clock_domain"])
                for step in case["steps"]:
                    before = state
                    state, result = observe(state, dict(observation, **step["changes"]))
                    self.assertEqual(result, step["expected"])
                    if result != "OK":
                        self.assertEqual(state, before)

    def test_service_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C020 (see conformance/verification_disposition.py).
        fixture = json.loads((ROOT / "test-vectors/draft-stateful-v1.json").read_text())
        for case in fixture["service"]:
            with self.subTest(case=case["id"]):
                deps = case["dependencies"]
                states = service_registry(deps)
                for step in case["steps"]:
                    previous = dict(states)
                    states, result = transition(deps, states, *step["input"])
                    self.assertEqual(result, step["expected"])
                    self.assertEqual(states, step["states"])
                    if result != "OK":
                        self.assertEqual(states, previous)

    def test_invalid_graphs(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C020 (see conformance/verification_disposition.py).
        for deps in ({"a":["a"]}, {"a":["b"]}, {"a":["b"],"b":["a"]}, {"a":[],"b":["a","a"]}):
            with self.assertRaises(ValueError):
                service_registry(deps)

    def test_negotiation_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C021 (see conformance/verification_disposition.py).
        fixture = json.loads((ROOT / "test-vectors/draft-stateful-v1.json").read_text())
        for case in fixture["compatibility"]:
            with self.subTest(case=case["id"]):
                self.assertEqual(list(negotiate(case["left"], case["right"])), case["expected"])


# --- OAIF-M05 / OAIF-C08: the compatibility contract as clause-agreement -----
# conformance/stateful.py and conformance/stateful.mjs enforce four rules the
# registered profile never stated, and take a NUMERIC maximum where the profile
# said "lexicographically". Those rules are now clauses in
# idl/version-domain-v1.json (OAIF-CL-VDM-001..010) and the boundary cases live
# in test-vectors/d08-version-compat-v1.json, because
# test-vectors/draft-stateful-v1.json is byte-frozen by
# governance/semantic-release-scope-review.json and cannot be edited without an
# owner pin refresh.
#
# The two stateful evaluators were authored in one campaign and are
# transliterations of a single algorithm, so this pair is cross-language
# agreement evidence rather than independent conformance. Passing this test
# therefore proves they agree BY CLAUSE, which is what the clause set demands;
# it does not prove independent organizational implementation.
D08 = ROOT / "test-vectors/d08-version-compat-v1.json"


class CompatibilityClauseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(D08.read_text(encoding="utf-8"))
        cls.domain = json.loads((ROOT / "idl/version-domain-v1.json")
                                .read_text(encoding="utf-8"))

    def test_cases_are_clause_derived_and_registered(self):
        self.assertEqual(self.fixture["format"], "oaif.d08-version-compat-vectors/1")
        self.assertEqual(self.fixture["version_domain"], "idl/version-domain-v1.json")
        stated = {c["id"] for c in self.domain["clauses"]}
        for case in self.fixture["compatibility_boundary_cases"]:
            with self.subTest(case=case["id"]):
                self.assertIn(case["clause"], stated,
                              f"{case['id']} cites {case['clause']}, which the contract no longer states")
                self.assertEqual(case["derivation"], "SPECIFICATION_CLAUSE")

    def test_python_enforces_every_stated_rule(self):
        for case in self.fixture["compatibility_boundary_cases"]:
            with self.subTest(case=case["id"]):
                self.assertEqual(list(negotiate(case["left"], case["right"])),
                                 case["expected"], f"{case['id']} violates {case['clause']}")

    def test_endpoint_key_set_is_exact(self):
        # OAIF-CL-VDM-005, proven structurally rather than by one vector.
        good = {"contract": "draft.x/1", "revisions": [[1, 0]],
                "offered": ["a"], "required": []}
        self.assertEqual(negotiate(dict(good), dict(good))[0], "OK")
        for extra in ({"note": "x"}, {"digest": "0" * 64}):
            self.assertEqual(negotiate({**good, **extra}, dict(good))[0], "INVALID")
        for key in ("contract", "revisions", "offered", "required"):
            missing = {k: v for k, v in good.items() if k != key}
            self.assertEqual(negotiate(missing, dict(good))[0], "INVALID")

    def test_selection_is_numeric_not_lexicographic(self):
        # The profile's old wording would select 1.9; both evaluators select 1.10.
        left = {"contract": "draft.x/1", "revisions": [[1, 9], [1, 10]],
                "offered": ["a"], "required": []}
        status, result = negotiate(left, dict(left))
        self.assertEqual(status, "OK")
        self.assertEqual(result["revision"], [1, 10])
        self.assertEqual(max(tuple(x) for x in left["revisions"]), (1, 10))

    def test_javascript_agrees_clause_by_clause(self):
        # Both languages must satisfy the same clause set, not merely the same
        # fixtures. This is the requirement the independence note imposes.
        script = (
            "import {negotiate} from %r;\n"
            "import {readFileSync} from 'node:fs';\n"
            "const d=JSON.parse(readFileSync(%r,'utf8'));\n"
            "const out=d.compatibility_boundary_cases.map(c=>[c.id,JSON.stringify(negotiate(c.left,c.right))]);\n"
            "process.stdout.write(JSON.stringify(out));\n"
            % ("./conformance/stateful.mjs", "./test-vectors/d08-version-compat-v1.json"))
        run = subprocess.run(["node", "--input-type=module", "-e", script],
                             cwd=ROOT, capture_output=True, text=True, timeout=60, check=True)
        actual = {cid: json.loads(raw) for cid, raw in json.loads(run.stdout)}
        self.assertEqual(len(actual), len(self.fixture["compatibility_boundary_cases"]))
        for case in self.fixture["compatibility_boundary_cases"]:
            with self.subTest(case=case["id"]):
                self.assertEqual(actual[case["id"]], case["expected"],
                                 f"stateful.mjs disagrees with {case['clause']}")

    def test_independence_record_is_honest(self):
        record = self.domain["implementation_independence"]
        self.assertEqual(record["status"], "NOT_INDEPENDENT")
        self.assertEqual(record["finding"], "OAIF-C08")
        paths = {tuple(sorted(p["paths"])) for p in record["pairs"]}
        self.assertIn(("conformance/stateful.mjs", "conformance/stateful.py"), paths)
        for pair in record["pairs"]:
            self.assertTrue(pair["evidence"].strip())
            self.assertTrue(pair["conclusion"].strip())
            # The old claim was that these were separately coded; the record may
            # not quietly restore it.
            for text in (pair["evidence"], pair["conclusion"]):
                self.assertNotIn("Separately coded", text)


if __name__ == "__main__":
    unittest.main()
