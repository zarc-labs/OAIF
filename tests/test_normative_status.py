"""Normative classification coverage: every tracked artifact carries exactly one status.

``governance/authority-model.md`` section 6.1 recorded, 2026-12-22, that the files a wave adds were
classified in prose rather than in ``governance/normative-status.json``, and that section 6.3 noted
again on 2026-12-23 with a measured count. Both statements were true of their revisions. Measured at
the 4.0.0 review candidate, sixty-two tracked paths carried a status in no document at all, which is
the condition ``specification/core.md`` section 7's classification obligation and the owner's
WP-01 exit evidence ("a CI check that rejects an unstatused artifact") both exist to prevent.

This module is that check. It asserts three things and nothing more:

* **coverage** -- the register's key set equals the tracked set, in both directions;
* **reproducibility** -- the register's rows rebuild from tracked inputs alone, which they did not
  before 2026-12-23 because the derivation consumed an untracked working file;
* **no manufactured consent** -- no row records a review, and the record's actor stays the delegate.

It does not assert that any status is *correct*. That is a reading task the repository has no
machine for, and ``review_status`` is ``NOT_RECORDED`` for every row precisely because no human has
performed it. A green run here means the classification is complete, re-derivable and unapproved.

Nothing in this module writes: the derivation is rebuilt in memory through
``derive_normative_status.derive_rows``, which was extracted from the script's ``main`` on
2026-12-23 so that a reader would not have to call a function that rewrites the register to check it.
"""
import importlib.util
import json
import sys
import unittest
from pathlib import Path

from probe_bounds import run_bounded

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "governance" / "normative-status.json"
SEED = ROOT / "governance" / "relocation" / "normative-status-ledger-seed.csv"
DERIVATION = ROOT / "governance" / "adr" / "derive-normative-status.py"


def load_derivation():
    """Import the derivation script by path; its file name is not an importable module name."""
    spec = importlib.util.spec_from_file_location("derive_normative_status", DERIVATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def tracked_paths():
    result = run_bounded(["git", "ls-files"], capture_output=True, text=True, cwd=ROOT)
    assert result.returncode == 0, "git ls-files refused to run, so no census below is real"
    return sorted(line for line in result.stdout.splitlines() if line.strip())


class NormativeStatusRegister(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.derivation = load_derivation()
        cls.document = json.loads(REGISTER.read_text(encoding="utf-8"))
        cls.rows = cls.document["rows"]
        cls.tracked = tracked_paths()

    def test_ns_the_register_covers_every_tracked_path(self):
        """No tracked artifact is unclassified, and no row names an artifact that is not tracked."""
        missing = sorted(set(self.tracked) - set(self.rows))
        self.assertEqual(missing, [],
                         f"{len(missing)} tracked paths carry no status row: "
                         + ", ".join(missing[:8])
                         + " -- regenerate the record; a classification that lags the tree is the "
                         "silent gap this gate exists to refuse")
        stale = sorted(set(self.rows) - set(self.tracked))
        self.assertEqual(stale, [],
                         "the register keys rows on paths the tree no longer tracks; a row whose "
                         "path is gone reads as a surviving claim: " + ", ".join(stale[:8]))
        self.assertEqual(len(self.rows), len(self.tracked),
                         "the row count and the tracked count disagree, so one of the two sets "
                         "above is being compared against a different census")
        control = set(self.rows) - {self.tracked[0]}
        self.assertTrue(control < set(self.rows),
                        "the comparison above would pass vacuously on an empty census")

    def test_ns_the_register_rebuilds_from_tracked_inputs(self):
        """The committed rows are what the rule table produces from the tracked seed, exactly.

        Before 2026-12-23 this was false in kind, not in degree: the derivation read
        ``migration-ledger-03.csv``, a working file that was never tracked and exists in no
        revision, so the record's ``basis`` text could not be reproduced by any reader. The
        statuses reproduced then and reproduce now; what the seed restores is the annotation.
        """
        rebuilt = self.derivation.derive_rows(
            self.derivation.load_ledger(SEED), self.tracked)
        self.assertEqual(len(rebuilt), len(self.rows),
                         "the rebuild and the record hold different numbers of rows")
        differing = sorted(p for p in self.rows if rebuilt.get(p) != self.rows[p])
        self.assertEqual(differing, [],
                         f"{len(differing)} rows do not rebuild from the rule table and the seed; "
                         "either the rules moved without the record or the record was hand-edited: "
                         + ", ".join(differing[:6]))
        tampered = self.derivation.load_ledger(SEED)
        victim = next(p for p, r in self.rows.items() if r["basis"].startswith("R7;"))
        tampered[victim] = {"disposition": "PRESERVE", "artifact_class": "markdown-document"}
        moved = self.derivation.derive_rows(tampered, self.tracked)
        self.assertNotEqual(moved[victim], self.rows[victim],
                            "the rebuild ignores the ledger it is given, so the comparison above "
                            "proves nothing")

    def test_ns_no_row_records_a_review(self):
        """Every row is unreviewed, and the record says so as its own actor.

        An agent-authored classification is not an independent review, and the repository's rule is
        that no machine may write a reviewer, an approver or a review date. This assertion is the
        cheap version of that rule: it refuses a future regeneration that starts recording consent.
        """
        self.assertEqual(self.document["actor"], "DELEGATED_AGENT",
                         "the register no longer attributes itself to the acting delegate")
        reviewed = sorted(p for p, r in self.rows.items() if r["review_status"] != "NOT_RECORDED")
        self.assertEqual(reviewed, [],
                         "rows that claim a review this tree cannot show: "
                         + ", ".join(reviewed[:6]))
        vocabulary = sorted(self.document["status_vocabulary"])
        self.assertEqual(
            vocabulary,
            ["compatibility", "historical", "informative", "normative", "rationale"],
            "the status vocabulary moved; governance/authority-model.md section 2 defines it and "
            "must be read before a row is added to or removed from it")
        # `compatibility` joined on 2026-12-23 under owner decision G-1, which re-labelled the interface
        # document grammar rather than deleting it. A status a document defines but no row uses is a
        # claim without a referent, and a row that uses a status no section defines is the same defect
        # mirrored, so both halves are checked here instead of trusting the list above to stay honest.
        model = (ROOT / "governance" / "authority-model.md").read_text(encoding="utf-8")
        section = model.split("## 2. The five statuses")[-1].split("## 3.")[0]
        self.assertTrue(section and "compatibility" in section,
                        "governance/authority-model.md section 2 no longer carries a compatibility "
                        "definition, so the fifth vocabulary term is undefined prose")
        for term in vocabulary:
            with self.subTest(status=term):
                self.assertIn(f"`{term}`", section,
                              f"section 2 of governance/authority-model.md never names {term}, so the "
                              f"register uses a status its own defining document does not define")
                self.assertTrue(any(r["status"] == term for r in self.rows.values()),
                                f"{term} is in the vocabulary but no row carries it")
        self.assertEqual(sorted(p for p, r in self.rows.items() if r["status"] == "compatibility"),
                         ["schemas/interface.schema.json"],
                         "the compatibility status exists to carry owner decision G-1's single "
                         "re-labelled grammar; a second row would mean the split was not confined "
                         "to the interface schema, and none would mean G-1 was not recorded")
        for path, row in self.rows.items():
            self.assertIn(row["status"], self.document["status_vocabulary"],
                          f"{path} carries a status outside the declared vocabulary")

    def test_ns_the_owner_annotation_survives(self):
        """Rows that carry a settled owner decision still name the decision they carry.

        Twenty-two rows record a G-3 disposition: twenty-one
        ``EXTERNALIZE (OWNER DECISION G-3 QUARANTINE ACCEPTED 2026-12-23)`` for the native family
        quarantined into tools/, and one ``PRESERVE (OWNER DECISION G-3 SURVIVOR)`` for
        ``oaif/dds_types.py``, which stayed in the package. Until owner decision G-3 of 2026-12-23 these
        same twenty-two rows read ``EXTERNALIZE (PENDING OWNER DECISION F-1)``. A regeneration that
        silently rewrites them to a bare ``EXTERNALIZE``, or drops the annotation because the seed lost
        it, would hide an owner decision inside a derived artifact -- the one class of drift this record
        can suffer without any other gate noticing. The guard's purpose is unchanged and its subject is
        narrowed: it refused a regeneration that lost an open decision, and now refuses one that lost a
        decision's resolution, which is the statement the tree actually supports.
        """
        tagged = sorted(p for p, r in self.rows.items() if "OWNER DECISION G-3" in r["basis"])
        self.assertEqual(len(tagged), 22,
                         "the native family's twenty-one quarantined modules plus the one package "
                         "survivor are fork F-1's whole scope as answered by owner decision G-3; a "
                         "count that moves means the seed lost or invented a disposition")
        self.assertEqual(sum(1 for p in tagged if p.startswith("tools/native")), 21,
                         "the quarantine's destination is tools/, so a tagged row outside that prefix "
                         "means the register re-keyed a path the move did not touch")
        self.assertEqual([p for p in tagged if not p.startswith("tools/native")], ["oaif/dds_types.py"],
                         "oaif/dds_types.py is the derivation's only PACKAGE_SURVIVORS member and must "
                         "read PRESERVE, not an externalisation waiting on a decision")
        rebuilt = self.derivation.derive_rows(self.derivation.load_ledger(SEED), self.tracked)
        self.assertEqual(sorted(p for p, r in rebuilt.items()
                                 if "OWNER DECISION G-3" in r["basis"]), tagged,
                         "the rebuild loses or gains the G-3 annotation on some path")
        # G-3b (2026-12-23): the fork's subject is the native family's facade, and owner decision G-3
        # moved that file from oaif/ to tools/. The record's path keys follow the ledger seed, which
        # the orchestrator regenerates, so the tag is matched on the file name rather than on the
        # root that carried it on 2026-12-22: the guard still refuses a regeneration that loses the
        # annotation on the facade, in whichever root the register names it.
        self.assertTrue([p for p in tagged if p.rsplit("/", 1)[-1] == "native.py"],
                        "the native family is the subject of fork F-1; a record that no longer tags "
                        "its facade module has reclassified the fork's scope by accident")


if __name__ == "__main__":
    unittest.main(verbosity=2)
