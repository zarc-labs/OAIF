# Candidate verification

The workflow checks out the exact GitHub event SHA and the pinned external verifier separately. A disposable copy hosts validation. The verifier compares every tracked byte against the Git tree and runs the semantic cases and regression suite. A successful job uploads candidate.json containing the revision, verifier, run, attempt, file inventory and executed test count.

For publication use only a successful main push run at the proposed release commit. Compare every listed path, mode, size and digest to that tree. Pull request merge revisions are review evidence only. Independent review, rights clearance and an owner decision identifying that exact revision are still required before tagging.

Paths under `oaif/` and `tests/` in descriptive text, extension pointers and trace rows resolve relative to the pinned verifier’s `edition5/` directory. They are external references. The normative contract and schema paths resolve in OAIF.
