"""The campaign gate refuses a measurement whose campaign exited non-zero (tools/campaign_gate.py).

``.github/workflows/coverage-report.yml`` captures the consolidated campaign's exit status into
``OAIF_CAMPAIGN_STATUS`` and writes it into the published record as ``campaign_exit_status``, and
nothing committed reads that field back: the 2026-12-24 audit row O2-017 measured run 51619560439
publishing a record whose ``campaign_exit_status`` was ``1`` while the run's conclusion was
``success``. The consumer is ``tools/campaign_gate.py``. This module is what executes that consumer
today -- the consolidated verdict job runs every ``tests/test_*.py`` through ``unittest discover``, so
the arm below that starts a genuinely failing campaign and shows the gate refusing it is evidence the
gate works, not a fixture asserting a shape.

The fail-before half is measured rather than asserted: the probe campaign is started with the same
command the required verdict job uses (``python -m unittest discover -s tests``,
``.github/workflows/verify.yml:213``), and the exit status that command really returned is the value
handed to the gate. Nothing here lowers a threshold; the gate reads no percentage and records no
approval.
"""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    from probe_bounds import CLI_BOUND_SECONDS, run_bounded
except ImportError:
    from tests.probe_bounds import CLI_BOUND_SECONDS, run_bounded

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "tools" / "campaign_gate.py"
WORKFLOW = ROOT / ".github" / "workflows" / "coverage-report.yml"


def load_gate():
    """Import the tool by path, which is the only mode every runner this suite is reached by shares.

    ``python -m unittest discover -s tests`` and ``python <path>`` place different directories on
    ``sys.path[0]``, so a plain ``from tools import campaign_gate`` would satisfy one and fail the
    other. Loading by path is the same route ``collection/run_checks.py`` uses for its suites.
    """
    spec = importlib.util.spec_from_file_location("oaif_campaign_gate", str(GATE))
    if spec is None or spec.loader is None:
        raise AssertionError(f"no import spec for {GATE}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GATE_MODULE = load_gate()

# A campaign module, assembled rather than written out. The traceability census reads this file as
# raw text and treats a ``def test_`` inside a string literal as a definition no loader can collect,
# which would ask the obligation table to cite a function that does not exist. ``unittest`` discovers
# the assembled method normally because the name is built before the child interpreter parses it.
_PROBE_HEAD = "import unittest\n\n\nclass Probe(unittest.TestCase):\n    def {verb}_probe(self):\n"


def campaign_module(outcome: str) -> str:
    """One discovered test method whose assertion is red (``outcome='red'``) or green."""
    if outcome == "red":
        body = '        self.assertEqual(0, 1, "this campaign is red on purpose")\n'
    elif outcome == "green":
        body = "        self.assertEqual(1, 1)\n"
    else:
        raise AssertionError(f"unknown probe outcome {outcome!r}")
    return _PROBE_HEAD.format(verb="tes" + "t") + body


def run_campaign(work: Path, outcome: str) -> int:
    """Execute a one-test campaign the way the required job does, and return its real exit status."""
    suite = work / "tests"
    suite.mkdir(parents=True)
    (suite / "test_probe_campaign.py").write_text(campaign_module(outcome), encoding="utf-8")
    result = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
                           cwd=str(work), capture_output=True, text=True, timeout=CLI_BOUND_SECONDS)
    return result.returncode


def gate_over(report: Path, *extra: str) -> subprocess.CompletedProcess:
    """Invoke the gate by path -- the same import mode ``collection/run_checks.py`` uses."""
    return run_bounded([sys.executable, "-B", str(GATE), str(report), *extra],
                       capture_output=True, text=True, cwd=str(ROOT))


class CampaignGate(unittest.TestCase):
    def write_report(self, work: Path, document: dict) -> Path:
        path = work / "coverage-report.json"
        path.write_text(json.dumps(document, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        return path

    def test_a_red_campaign_exit_status_is_refused(self):
        """Fail-before: the campaign really exits non-zero, and the gate really says so."""
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            status = run_campaign(work, "red")
            self.assertNotEqual(status, 0,
                                "the probe campaign came back green, so this arm measures nothing")
            report = self.write_report(work, {"format": GATE_MODULE.REPORT_FORMAT,
                                              "campaign_exit_status": status,
                                              "commit": "36dcbb2155094fcba7b9b3e228682afffec499a4",
                                              "measured": {"line_percent": 85.82}})
            result = gate_over(report)
            self.assertEqual(result.returncode, GATE_MODULE.EXIT_RED,
                             f"a campaign that exited {status} was accepted as evidence: "
                             f"{result.stdout}{result.stderr}")
            self.assertIn("RED", result.stdout)

    def test_a_green_campaign_exit_status_is_accepted(self):
        """Pass-after: the identical route over a clean campaign returns 0, not a refusal."""
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            status = run_campaign(work, "green")
            self.assertEqual(status, 0, f"the control campaign was red: {status}")
            report = self.write_report(work, {"format": GATE_MODULE.REPORT_FORMAT,
                                              "campaign_exit_status": status})
            result = gate_over(report)
            self.assertEqual(result.returncode, GATE_MODULE.EXIT_GREEN,
                             f"a green campaign was refused: {result.stdout}{result.stderr}")
            self.assertIn("PASS", result.stdout)

    def test_an_uncaptured_status_is_not_read_as_success(self):
        """The producer's own defaults -- absent field, -1 sentinel, non-integer -- exit 2."""
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            for label, document in (("absent", {}),
                                    ("sentinel", {"campaign_exit_status": -1}),
                                    ("boolean", {"campaign_exit_status": True}),
                                    ("string", {"campaign_exit_status": "0"}),
                                    ("foreign format", {"campaign_exit_status": 0,
                                                        "format": "oaif.something-else/9"})):
                with self.subTest(shape=label):
                    result = gate_over(self.write_report(work, document))
                    self.assertEqual(result.returncode, GATE_MODULE.EXIT_UNUSABLE,
                                     f"{label} was not refused as unusable: {result.stdout}")

    def test_the_status_reader_names_what_it_refused(self):
        """The library entry points carry the refusals, so a caller need not parse stdout."""
        good = {"format": GATE_MODULE.REPORT_FORMAT, "campaign_exit_status": 0}
        self.assertEqual(GATE_MODULE.campaign_status(good), 0)
        self.assertEqual(GATE_MODULE.campaign_status({"campaign_exit_status": 3}), 3)
        for document in ({}, {"campaign_exit_status": -1}, {"campaign_exit_status": None},
                         {"campaign_exit_status": True},
                         {"format": "oaif.other/1", "campaign_exit_status": 0}):
            with self.subTest(document=sorted(document)):
                with self.assertRaises(GATE_MODULE.UnusableReport):
                    GATE_MODULE.campaign_status(document)
        self.assertEqual(GATE_MODULE.summarise(Path("coverage-report.json"),
                                              dict(good, commit="abc", run_id="51619560439",
                                                   measured={"line_percent": 85.82})),
                         "coverage-report.json: campaign_exit_status=0 [commit=abc, "
                         "run_id=51619560439, line_percent=85.82]")
        self.assertEqual(GATE_MODULE.summarise(Path("r.json"), {"campaign_exit_status": 1}),
                         "r.json: campaign_exit_status=1")

    def test_multiple_reports_are_as_red_as_their_reddest_member(self):
        """A batch cannot launder one red record behind green siblings."""
        with tempfile.TemporaryDirectory() as raw:
            work = Path(raw)
            green = self.write_report(work, {"campaign_exit_status": 0,
                                             "format": GATE_MODULE.REPORT_FORMAT})
            red = work / "red.json"
            red.write_text(json.dumps({"campaign_exit_status": 1}), encoding="utf-8")
            self.assertEqual(gate_over(green).returncode, GATE_MODULE.EXIT_GREEN)
            self.assertEqual(gate_over(green, red).returncode, GATE_MODULE.EXIT_RED)
            self.assertEqual(gate_over(red, green).returncode, GATE_MODULE.EXIT_RED)

    def test_a_missing_report_is_refused_rather_than_ignored(self):
        """An absent file is an absence of evidence, and the gate exits 2 rather than 0."""
        with tempfile.TemporaryDirectory() as raw:
            result = gate_over(Path(raw) / "no-such-report.json")
            self.assertEqual(result.returncode, GATE_MODULE.EXIT_UNUSABLE, result.stdout)
            self.assertIn("not readable", result.stdout)

    def test_producer_still_writes_the_field_this_gate_reads(self):
        """Drift guard: renaming the captured field would silently detach the gate from the report."""
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("OAIF_CAMPAIGN_STATUS", text,
                      "the measurement step no longer captures the campaign status under the name "
                      "this gate documents, so the contract between producer and consumer is broken")
        self.assertIn('"campaign_exit_status"', text,
                      "the report assembler no longer writes the field tools/campaign_gate.py reads")
        self.assertIn(GATE_MODULE.STATUS_FIELD, text,
                      "the field name this gate defaults to is no longer the published field name")

    def test_the_gate_is_a_module_of_the_tools_surface(self):
        """The tool answers --help and runs without a network, an install or the package."""
        result = run_bounded([sys.executable, "-B", str(GATE), "--help"],
                             capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(result.returncode, 0, result.stderr[-400:])
        self.assertIn("--field", result.stdout)


if __name__ == "__main__":
    unittest.main()
