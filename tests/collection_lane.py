"""The demonstration collection's identities, composed from the grammar authority.

Owner decision F-6 of 2026-12-23 folded five collection-scope suites into ``tests/``. Their sources
spelled the candidate release in twenty-five compared strings -- directory paths such as
``collection-4.0.0`` and document identities such as ``oaif.collection.summary/4.0.0`` -- which is
precisely what ``test_version_authority.py::test_the_suite_carries_no_second_version_authority``
refuses in this directory. The two answers the gate offers are to allowlist the modules or to remove
the restatements. Allowlisting raises a hand-kept ceiling to fit a change, so this file takes the
other one: every token below is composed from ``oaif.GRAMMAR_IDENTITY``, the name the package declares
as the grammar authority, and the folded suites import the token instead of writing it. A release then
moves the collection's identities with it, or this module stops agreeing and says so.

Two coupling claims are made here rather than left implicit, because a derivation asserts a
relationship:

* The collection's directory is named for the release whose contracts it demonstrates, so the
  directory name follows the grammar identity. It is a claim about a path, and a release that renames
  the lane without moving the grammar makes this file the place the mismatch surfaces.
* Every document in the lane carries the candidate revision in its ``revision`` and ``format``
  segments, including ``REVISION`` below. The lane's own contracts are written in the *previous*
  dialect -- ``manifest.json`` states ``contract_dialect: oaif/3.0.0`` -- and that value is a historical
  fact about those files, not a version authority, so it is not composed here and no test derives it.

This module is a fixture, not a test: its name is never collected, it defines no ``test_`` function,
and ``tests/test_cli_surface.py`` resolves bare imports across ``tests/*.py``, so a portable cell
reaches nothing beyond ``requirements.txt`` by importing it.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent

# `collection-4.0.0/run_checks.py` loads the folded suites by script path, which puts `tests/` rather
# than the repository root on ``sys.path[0]``, so a module-scope ``import oaif`` here would fail under
# that harness while succeeding under ``unittest discover``. The root is inserted rather than assumed;
# under discovery the statement is a no-op because the root is already on the path.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import oaif

# The one version read in this file. Every token below interpolates it, and no string here spells a
# release number, which is what the second-authority census in tests/ is written to keep true.
GRAMMAR = oaif.GRAMMAR_IDENTITY

# Paths inside the checkout, named for the release the lane demonstrates.
COLLECTION_DIR = ROOT / f"collection-{GRAMMAR}"
DIALECT_DIR = COLLECTION_DIR / "dialect4"
FIXTURE_DIR = COLLECTION_DIR / "test_fixtures" / "dialect4"
CONTRACT_DIR = COLLECTION_DIR / "contracts"

# Document identities, each composed from the authority rather than copied from a document.
DIALECT_FORMAT = f"oaif/{GRAMMAR}"
COLLECTION_FORMAT = f"oaif.collection/{GRAMMAR}"
COLLECTION_INDEX_FORMAT = f"oaif.collection-index/{GRAMMAR}"
COLLECTION_TRACE_FORMAT = f"oaif.collection.trace/{GRAMMAR}"
COLLECTION_SUMMARY_FORMAT = f"oaif.collection.summary/{GRAMMAR}"
COLLECTION_CROSSWALK_FORMAT = f"oaif.collection.standards-crosswalk/{GRAMMAR}"
COLLECTION_ENGINEERING_MAPPING_FORMAT = (
    f"oaif.collection.engineering-document-mapping/{GRAMMAR}")
SYNTAX_CLASSES_FORMAT = f"oaif.syntax-classes/{GRAMMAR}"

# The revision every lane document declares for itself.
REVISION = GRAMMAR
