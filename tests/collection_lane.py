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

* The collection's directory was named for the release whose contracts it demonstrated, so the
  directory name followed the grammar identity. That coupling was cut on 2026-12-23 by owner decision
  G-2 (``governance/owner-decisions-2026-12-23.md``), which removes the version-bearing segment from
  every active path: ``GRAMMAR_IDENTITY`` had by then become the *normative grammar* token under owner
  decision G-1 rather than a release number, so the interpolation asserted a relationship that no
  longer held even where it still resolved. The destination root below is a literal path and no
  grammar or release token is re-tasked as a path segment; the claim a release moves the lane with the
  grammar is withdrawn, not inherited.
* Every document in the lane carries the candidate revision in its ``revision`` and ``format``
  segments, including ``REVISION`` below. The lane's own contracts are written in the *interface*
  dialect, and ``manifest.json`` names that dialect as its ``contract_dialect``. Until 2026-12-23 the
  value there was only a historical fact about those files. Owner decision G-1
  (``governance/owner-decisions-2026-12-23.md``) made it an identity: the interface grammar is a
  compatibility grammar carrying ``oaif/3.0.0``, and the dialect record language is the sole claimant to
  ``oaif/4.0.0``. ``COMPAT_FORMAT`` below is therefore composed from the third declared authority, and
  the ``3.0.0`` figure that used to be written out in ``tests/test_layout.py`` reads it from here.

This module is a fixture, not a test: its name is never collected, it defines no ``test_`` function,
and ``tests/test_cli_surface.py`` resolves bare imports across ``tests/*.py``, so a portable cell
reaches nothing beyond ``requirements.txt`` by importing it.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent

# `collection/run_checks.py` loads the folded suites by script path, which puts `tests/` rather
# than the repository root on ``sys.path[0]``, so a module-scope ``import oaif`` here would fail under
# that harness while succeeding under ``unittest discover``. The root is inserted rather than assumed;
# under discovery the statement is a no-op because the root is already on the path.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import oaif

# The version authorities read in this file. Every token below interpolates one of them, and no string
# here spells a release number, which is what the second-authority census in tests/ is written to keep
# true. ``INTERFACE`` is the compatibility identity owner decision G-1 gave the interface grammar; it
# reaches ``COMPAT_FORMAT`` and nothing else, because no qualified ``oaif.<kind>/`` token in this lane
# speaks the compatibility grammar.
GRAMMAR = oaif.GRAMMAR_IDENTITY
INTERFACE = oaif.INTERFACE_GRAMMAR_IDENTITY

# Paths inside the checkout. Owner decision G-2 made the first a literal: the directory is an active
# path, so it carries no version segment and no identity token is interpolated into it.
COLLECTION_DIR = ROOT / "collection"
DIALECT_DIR = COLLECTION_DIR / "dialect4"
FIXTURE_DIR = COLLECTION_DIR / "test_fixtures" / "dialect4"
CONTRACT_DIR = COLLECTION_DIR / "contracts"

# Document identities, each composed from the authority rather than copied from a document.
DIALECT_FORMAT = f"oaif/{GRAMMAR}"
# The bare identity of the compatibility grammar, after owner decision G-1 split it off DIALECT_FORMAT.
COMPAT_FORMAT = f"oaif/{INTERFACE}"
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
