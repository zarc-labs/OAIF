# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Bind the platform-coverage register to the workflow files it describes (OAIF-B06).

governance/platform-coverage.json states, per leg, which runner image it uses and
whether it gates the required consolidated verdict. A prose claim about platform
coverage is only worth what its gate is worth, so this module recomputes that claim
from the YAML text at HEAD: the job inventory, each ``runs-on`` label, each job
``name``, the verdict's ``needs`` edges and the verdict's own inventory-count guard
must all equal the register. Adding, removing, unpinning or silently
de-gating a leg reddens this test instead of drifting the claim quietly.

The parser is deliberately dependency-free: CI installs only tests/requirements.txt
into the verification venv, and that lock carries no YAML library, so a
PyYAML-based test would be skipped or would error in the very environment it is
meant to police. ``test_parser_recovers_the_known_job_inventory`` is the positive
control: it proves the scan finds the Linux legs before any absence claim is made.
"""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "governance" / "platform-coverage.json"
REVIEW_WORKFLOW = ".github/workflows/standalone-review.yml"
USES_RE = re.compile(r"^\s*-?\s*uses:\s*([^\s@]+)@([0-9a-f]{40})\s*$")
COUNT_GUARD_RE = re.compile(r"len\(results\) != (\d+)")
NEEDS_INLINE_RE = re.compile(r"^\s*needs:\s*\[([^\]]*)\]\s*$")


def parse_jobs(text):
    """Recover {job_id: {name, runs_on, needs}} from a workflow's jobs block."""
    jobs = {}
    current = None
    in_jobs = False
    in_needs = False
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.startswith("jobs:"):
            in_jobs = True
            continue
        if not in_jobs:
            continue
        if raw[0] not in " \t":
            in_jobs = False          # dedent out of the jobs block
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()
        if indent == 2:
            current = stripped.split(":", 1)[0]
            jobs[current] = {"name": None, "runs_on": None, "needs": [], "if": None}
            in_needs = False
            continue
        if current is None:
            continue
        if indent == 4:
            in_needs = False
            key, _, value = stripped.partition(":")
            value = value.strip()
            if key == "runs-on":
                jobs[current]["runs_on"] = value
            elif key == "name":
                jobs[current]["name"] = value
            elif key == "if":
                jobs[current]["if"] = value
            elif key == "needs":
                inline = NEEDS_INLINE_RE.match(raw)
                if value and inline:
                    jobs[current]["needs"] = [p.strip() for p in inline.group(1).split(",") if p.strip()]
                elif value == "[]":
                    jobs[current]["needs"] = []
                else:
                    in_needs = True
        elif indent == 6 and in_needs and stripped.startswith("- "):
            jobs[current]["needs"].append(stripped[2:].strip())
    return jobs


def runs_on_labels(text):
    return re.findall(r"^\s*runs-on:\s*(\S+)\s*$", text, re.MULTILINE)


def uses_pins(text):
    return {m.group(1): m.group(2) for m in (USES_RE.match(l) for l in text.splitlines()) if m}


def executable_lines(text):
    """Workflow text with whole-line comments removed.

    The OAIF-B06 claims are about what a runner executes, not about prose that
    names the thing being forbidden: a comment may say "no runner.os guard here"
    without tripping the guard assertion.
    """
    return "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))


def leg_body(text, leg):
    start = text.index(f"\n  {leg}:")
    end = text.index("\n  verdict:", start)
    return text[start:end]


class PlatformCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.register = json.loads(REGISTER.read_text(encoding="utf-8"))
        cls.texts = {w["path"]: (ROOT / w["path"]).read_text(encoding="utf-8")
                     for w in cls.register["workflows"]}
        cls.parsed = {path: parse_jobs(text) for path, text in cls.texts.items()}

    def test_parser_recovers_the_known_job_inventory(self):
        """Positive control: the scan sees the Linux legs it claims to see."""
        review = self.parsed[REVIEW_WORKFLOW]
        self.assertIn("terminology", review)
        self.assertIn("verify", review)
        self.assertEqual(review["terminology"]["runs_on"], "ubuntu-24.04")
        self.assertEqual(review["verify"]["runs_on"], "ubuntu-24.04")
        self.assertEqual(review["verdict"]["needs"],
                         ["terminology", "verify", "platform-macos", "platform-windows"])
        self.assertEqual(len(review), 6)

    def test_register_lists_every_job_and_nothing_that_is_not_there(self):
        for workflow in self.register["workflows"]:
            with self.subTest(workflow=workflow["path"]):
                yaml_jobs = self.parsed[workflow["path"]]
                registered = {job["id"] for job in workflow["jobs"]}
                self.assertEqual(registered, set(yaml_jobs),
                                 "platform-coverage register does not match the workflow jobs")
                self.assertEqual(len(workflow["jobs"]), len(yaml_jobs),
                                 "a job id is listed twice in the register")
                for job in workflow["jobs"]:
                    actual = yaml_jobs[job["id"]]
                    self.assertEqual(job["runs_on"], actual["runs_on"],
                                     f"{job['id']} runs-on drifted from the register")
                    self.assertEqual(job["name"], actual["name"],
                                     f"{job['id']} job name (and therefore its check context) drifted")
                    self.assertEqual(job["platform"],
                                     {"ubuntu-24.04": "linux", "windows-2022": "windows",
                                      "macos-15": "macos"}.get(actual["runs_on"], "unknown"),
                                     f"{job['id']} platform label is wrong")

    def test_gating_inventory_equals_the_verdict_needs(self):
        review = self.texts[REVIEW_WORKFLOW]
        workflow = next(w for w in self.register["workflows"] if w["path"] == REVIEW_WORKFLOW)
        gating = [job["id"] for job in workflow["jobs"] if job["gates_verdict"]]
        verdict_id = self.register["after"]["verdict_job_id"]
        self.assertEqual(self.parsed[REVIEW_WORKFLOW][verdict_id]["needs"], gating,
                         "the verdict needs edges and the register gating set disagree")
        required = [j for j in workflow["jobs"] if j.get("required_context")]
        self.assertEqual([j["id"] for j in required], [verdict_id],
                         "exactly one leg may carry the required verdict context")
        self.assertEqual(self.register["after"]["verdict_needs"], gating)
        self.assertEqual(self.register["after"]["verdict_context"],
                         self.parsed[REVIEW_WORKFLOW][verdict_id]["name"])
        # The count guard inside the verdict script must equal the real inventory,
        # otherwise the guard that catches a dropped needs edge is itself stale.
        guards = COUNT_GUARD_RE.findall(review)
        self.assertEqual(guards, [str(len(gating))],
                         "verdict inventory guard does not match the needs inventory")

    def test_non_linux_gating_legs_exist_on_both_platforms(self):
        workflow = next(w for w in self.register["workflows"] if w["path"] == REVIEW_WORKFLOW)
        gating = {j["id"]: j for j in workflow["jobs"] if j["gates_verdict"]}
        platforms = sorted(j["platform"] for j in gating.values())
        self.assertEqual(platforms, ["linux", "linux", "macos", "windows"],
                         "the required verdict no longer consolidates a Linux, macOS and Windows leg")
        self.assertEqual(self.register["after"]["non_linux_gating_legs"],
                         sum(1 for j in gating.values() if j["platform"] != "linux"))
        self.assertNotIn("native-windows", gating,
                         "the self-declared coverage-only native build leg must stay out of the verdict")

    def test_no_leg_is_guarded_away_by_runner_os(self):
        for path, text in self.texts.items():
            with self.subTest(workflow=path):
                code = executable_lines(text)
                self.assertNotIn("runner.os", code,
                                 f"{path} hides a platform behind a runner.os condition instead of fixing the step")
                self.assertNotIn("env.OS", code)
                self.assertIsNone(re.search(r"if:\s*runner\.", code))

    def test_actions_are_sha_pinned_and_match_the_recorded_convention(self):
        recorded = self.register["pinning"]["actions"]
        for path, text in self.texts.items():
            lines = [m for m in (USES_RE.match(l) for l in text.splitlines()) if m]
            pins = {m.group(1): m.group(2) for m in lines}
            self.assertTrue(pins, f"{path} produced no action pins; the scan is broken")
            declared = len(re.findall(r"^\s*-?\s*uses:", text, re.MULTILINE))
            self.assertEqual(declared, len(lines),
                             f"{path} has a uses: reference that is not a full 40-hex SHA pin")
            for action, digest in pins.items():
                with self.subTest(workflow=path, action=action):
                    if action in recorded:
                        self.assertEqual(recorded[action], digest,
                                         f"{action} pin in {path} differs from the register")
                    else:
                        # Upload, pages and deploy pins belong to legs this record
                        # does not own; they must still be full SHAs, never tags.
                        self.assertEqual(len(digest), 40)

    def test_legs_execute_the_python_suite_and_the_node_checks(self):
        for leg in ("platform-macos", "platform-windows"):
            with self.subTest(leg=leg):
                body = executable_lines(leg_body(self.texts[REVIEW_WORKFLOW], leg))
                self.assertIn("-m unittest discover -s tests", body,
                              f"{leg} does not run the python test suite")
                self.assertIn("node conformance/check-observations.mjs", body)
                self.assertIn("node conformance/check-binary32.mjs", body)
                self.assertIn("require-hashes", body)
                self.assertIn("--require-production", body)
                self.assertIn('test "$?" -eq 2', body,
                              f"{leg} does not assert the SAME production refusal as Linux")
                self.assertIsNone(re.search(r"(?m)^\s*sha256sum\b", body),
                                  f"{leg} still runs the Linux-only sha256sum CLI")
                self.assertNotIn("sha256sum -c", body)
                self.assertNotIn("upload-artifact", body)

    def test_recorded_before_state_matches_the_declared_defect(self):
        before = self.register["before"]
        self.assertEqual(before["non_linux_gating_legs"], 0)
        self.assertEqual(before["verdict_needs"], ["terminology", "verify"])
        self.assertEqual(sorted(l["runs_on"] for l in before["legs"]),
                         sorted(["ubuntu-24.04"] * 7 + ["windows-2022"]))

    def test_platform_guards_list_is_empty_and_limitations_are_stated(self):
        self.assertEqual(self.register["platform_guards_used"], [])
        self.assertTrue(self.register["recorded_limitations"])
        self.assertEqual(self.register["schema"], "oaif.platform-coverage/1")
        self.assertIs(self.register["normative_admission"], False)
        self.assertIs(self.register["production_claim"], False)

    def test_every_runs_on_label_is_registered(self):
        registered = {j["runs_on"] for w in self.register["workflows"] for j in w["jobs"]}
        for path, text in self.texts.items():
            self.assertEqual(set(runs_on_labels(text)) - registered, set(),
                             f"{path} uses a runner image the register does not name")
        self.assertEqual(registered, set(self.register["pinning"]["images"].values()))

    def test_a_de_gated_leg_is_reported(self):
        broken = json.loads(json.dumps(self.register))
        workflow = broken["workflows"][0]
        for job in workflow["jobs"]:
            if job["id"] == "platform-macos":
                job["gates_verdict"] = False
        gating = [j["id"] for j in workflow["jobs"] if j["gates_verdict"]]
        self.assertNotEqual(gating, self.parsed[REVIEW_WORKFLOW]["verdict"]["needs"])


if __name__ == "__main__":
    unittest.main()
