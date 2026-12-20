"""Rename detector over the identifiers the frozen baseline published.

``specification/core.md:20`` states "IDs are stable; a name or version is not proof of identity
without a trusted registry/manifest", and ``specification/core.md:67`` states "Member identifiers
are scoped to the interface and stable in its lifetime". Neither had a mechanism that could
detect a violation: the freeze manifest pins every tracked file's digest, so a renamed member
moves a digest, but a digest mismatch says only that *something* changed. A re-pin then launders
the rename, because the new digest becomes the record.

This module compares the identifier set the frozen baseline published against the identifier set
the working tree carries, and refuses when a published identifier is absent. It reads the
baseline record's own ``source_revision`` through git, so it detects a rename that happened in a
commit *before* the record was re-pinned, which is the case a digest pin cannot see.

Three families are compared, each named by the clause it answers:

* obligation identifiers (``OAIF2-nnn``) across ``specification/``, which
  ``tests/test_traceability.py`` already joins to the register but does not compare across time;
* contract ``id`` values of the published example contracts;
* member identifiers of those same contracts.

Nothing here is an admission or an approval. A green run means the published identifiers are
still published, not that any contract is qualified.
"""
import json
import re
import unittest
from pathlib import Path

import yaml

# Both spellings are tried: discovery puts tests/ on the path, `python -m unittest tests.<mod>`
# puts only the repository root there. Every child process this module starts is routed
# through this one bounded helper, so no probe can hang the campaign (OAIF-QA-020).
try:
    from probe_bounds import GIT_BOUND_SECONDS, run_bounded
except ImportError:
    from tests.probe_bounds import GIT_BOUND_SECONDS, run_bounded

ROOT = Path(__file__).resolve().parents[1]
GOVERNANCE = ROOT / "governance"
#: The freeze record is found by shape rather than spelled, because tests/test_version_authority.py
#: refuses a test module that writes the candidate version into a compared string: the record's own
#: file name carries the version, so naming it literally would make this module a second authority
#: on a value the package declares. A rename of the record is therefore a finding this reader
#: reports rather than a literal that has to be edited.
RECORD_GLOB = "baseline-*.json"
OBLIGATION = re.compile(r"OAIF2-\d{3}")
FAMILIES = ("obligation_identifiers", "contract_identifiers", "member_identifiers")


def record_path():
    """The one freeze record under ``governance/``, located by shape and refused if not unique."""
    found = sorted(GOVERNANCE.glob(RECORD_GLOB))
    if len(found) != 1:
        raise AssertionError(f"expected exactly one freeze record matching {RECORD_GLOB!r}, "
                             f"found {[p.name for p in found]}; the identifier comparison would "
                             "then read an arbitrary record rather than the frozen one")
    return found[0]


def frozen_record():
    """The committed freeze record, read rather than restated."""
    return json.loads(record_path().read_text(encoding="utf-8"))


def git(*args):
    """Read-only git plumbing; a missing object is a status the caller reports, never a crash."""
    return run_bounded(["git", *args], cwd=ROOT, capture_output=True,
                       bound=GIT_BOUND_SECONDS)


def readable_paths(record):
    """The subset of pinned paths that can carry a published identifier.

    Only ``specification/`` and ``examples/`` are read; the other pinned paths pin no identifier
    family. Reading one blob per pinned path instead would spend the whole test budget on files
    whose identifiers are empty by construction.
    """
    return [entry["path"] for entry in record["files"]
            if entry["path"].startswith(("specification/", "examples/"))]


def tracked_files(record):
    """Every path the frozen record pins, in the record's own order."""
    return [entry["path"] for entry in record["files"]]


def blob(revision, path):
    """The bytes of ``path`` at ``revision``, or ``None`` when git cannot read it."""
    result = git("show", f"{revision}:{path}")
    return result.stdout.decode("utf-8") if result.returncode == 0 else None


def identifier_families(texts):
    """``{family: set of identifiers}`` over a mapping of path to file text.

    The three families are read from the documents themselves. Obligation identifiers are a
    token pattern because the register states them inline; contract and member identifiers are
    read as YAML keys, because a regex over a contract's indentation is not a reading of its
    structure and would report a nested key as a member.
    """
    obligations, contracts, members = set(), set(), set()
    for path, text in texts.items():
        if path.startswith("specification/") and text is not None:
            obligations |= set(OBLIGATION.findall(text))
        if path.startswith("examples/") and path.endswith((".yaml", ".yml")) and text is not None:
            document = yaml.safe_load(text)
            if isinstance(document, dict):
                if isinstance(document.get("id"), str):
                    contracts.add(document["id"])
                for name in (document.get("members") or {}):
                    if isinstance(name, str):
                        members.add(name)
    return {"obligation_identifiers": obligations,
            "contract_identifiers": contracts,
            "member_identifiers": members}


def dropped(before, after):
    """``{family: sorted identifiers published at the baseline and absent at HEAD}``.

    Additions are not refusals: a candidate may publish a new obligation or a new contract. What
    is refused is an identifier that was published and is no longer, because that is a rename and
    every consumer that resolved the old name now resolves nothing.
    """
    return {family: sorted(before[family] - after[family]) for family in FAMILIES}


class IdentifierStability(unittest.TestCase):
    def test_is_no_published_identifier_is_renamed_or_dropped_at_head(self):
        record = frozen_record()
        revision = record["source_revision"]
        self.assertEqual(git("cat-file", "-e", revision + "^{commit}").returncode, 0,
                         f"git cannot read the frozen baseline revision {revision}; the "
                         "identifier comparison would be vacuous rather than passing")
        paths = readable_paths(record)
        self.assertTrue(paths, "the frozen record pins no file that can carry an identifier")
        before = identifier_families({p: blob(revision, p) for p in paths})
        for family in FAMILIES:
            self.assertIsNotNone(before[family], family)
            self.assertTrue(before[family],
                            f"the frozen baseline published no {family}; the reader found "
                            "nothing to compare, which is not a pass")
        after = identifier_families({p: (ROOT / p).read_text(encoding="utf-8")
                                     for p in paths if (ROOT / p).is_file()})
        self.assertEqual(dropped(before, after), {family: [] for family in FAMILIES},
                         "an identifier the frozen baseline published is no longer published; "
                         "a re-pin would launder the rename")
        # The comparator is shown to report a rename before the empty result is accepted: HEAD is
        # renamed in place (one member identifier replaced by a differently-spelled one) and the
        # reader must name both the vanished name and the surviving ones. The rename is derived
        # from HEAD rather than hard-coded, so the probe stays true as the inventory grows.
        renamed = {family: set(ids) for family, ids in after.items()}
        target = sorted(after["member_identifiers"])[0]
        renamed["member_identifiers"] -= {target}
        renamed["member_identifiers"] |= {target + "_renamed"}
        self.assertEqual(dropped(after, renamed),
                         {"obligation_identifiers": [],
                          "contract_identifiers": [],
                          "member_identifiers": [target]},
                         "the rename probe did not fire; the empty result above is then "
                         "vacuous rather than passing")
        # An addition is not a refusal.
        self.assertEqual(dropped(after, dict(after, **{"member_identifiers":
                                                       after["member_identifiers"] | {"brand_new"}})),
                         {family: [] for family in FAMILIES})

    def test_is_the_frozen_inventory_is_the_compared_inventory(self):
        """The comparison covers the record's own file set, so a new pinned file is not skipped.

        A rename inside a file the record does not pin would be invisible to this detector by
        construction, and that limit is stated here rather than left implied: the gate compares
        the frozen inventory, and the freeze manifest is what decides that inventory.
        """
        record = frozen_record()
        paths = tracked_files(record)
        self.assertEqual(len(paths), len(set(paths)), "the freeze record pins a path twice")
        pinned = {p for p in paths if p.startswith(("specification/", "examples/"))}
        self.assertTrue(pinned, "the frozen record pins no specification or example file")
        on_disk = {str(p.relative_to(ROOT)).replace("\\", "/")
                   for p in list((ROOT / "specification").glob("*.md"))
                   + list((ROOT / "examples").rglob("*.yaml"))}
        self.assertEqual(sorted(on_disk - pinned), [],
                         "a published identifier file the freeze record does not pin; the "
                         "rename detector does not cover it")


if __name__ == "__main__":
    unittest.main()