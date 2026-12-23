"""Classifier fixtures for ``tests/test_evidence_classes.py``, kept out of the test census.

These six strings are source text that the evidence-class classifier parses to prove its own
behavioural/static split, its delegation rule and its assertion-site count. They are fixtures, not
tests: nothing here is collected, and no obligation cites them.

They live in a module whose name discovery never collects, because ``tests/test_traceability.py``
censuses ``tests/test_*.py`` as raw text with ``^\\s*def\\s+(test_...)`` and reads every match as a
defined test function. A ``def test_`` inside a string literal matches that pattern, so a fixture
held in a ``test_*.py`` module is censused as a definition the loader can never collect, and the
census gate then reports it as coverage that does not exist. Moving the fixtures here leaves the
gate reading only real definitions; the gate itself is unchanged.
"""

BEHAVIOURAL_SAMPLE = """
import unittest
from oaif.value import validate_value
class Sample(unittest.TestCase):
    def test_calls_the_checker(self):
        validate_value(None, None)
"""

STATIC_SAMPLE = """
import unittest
from pathlib import Path
class Sample(unittest.TestCase):
    def test_reads_the_document(self):
        self.assertEqual(Path("specification/core.md").read_text(encoding="utf-8"), "")
"""

DELEGATED_SAMPLE = """
import unittest
from oaif.value import validate_value
def check():
    validate_value(None, None)
class Sample(unittest.TestCase):
    def test_via_a_helper(self):
        check()
"""

BOUNDED_PROBE_SAMPLE = """
import unittest
from probe_bounds import run_bounded
class Sample(unittest.TestCase):
    def test_hands_work_to_a_peer_program(self):
        run_bounded(["node", "probe.mjs"], capture_output=True)
    def test_reads_committed_objects(self):
        run_bounded(["git", "show", "HEAD"], capture_output=True)
"""

REFUSAL_SAMPLE = """
class Sample(unittest.TestCase):
    def test_via_a_refusal_helper(self):
        refuse()
def refuse():
    raise AssertionError("expected a refusal")
"""

EMPTY_SAMPLE = """
class Sample(unittest.TestCase):
    def test_checks_nothing(self):
        pass
"""