# Contributing to OAIF

Follow the usability-first design principle in README and the governance guide.
Use clear English, meaningful names, an example and a traceable acceptance test for every new rule. Keep changes focused, preserve license notices and comply with the Developer Certificate of Origin and repository review policy. Submit to pre-main, verify with the documented commands and request review. No bypass of branch protections or unapproved production claims. Do not include real vehicle data, secrets, restricted OEM interfaces or unsupported certification claims.

Sign-off is a project requirement on every commit: each one in a pull request carries a `Signed-off-by:` trailer naming its author, and review treats a branch without one as incomplete. It is not yet a platform gate, and the difference is measured rather than assumed. Re-measure with `gh api repos/zarc-labs/OAIF/branches/<branch>/protection/required_signoffs` on `main` and `pre-main`: as recorded on 2026-12-19 both return `404 Not Found`, no DCO check-run appears on a pull request head, and `required_signatures` and `required_linear_history` are both `false` on both branches. So `web_commit_signoff_required` is not enabled, an unsigned commit merges on a green verdict, and enabling the organization setting stays an open owner decision rather than an accomplished fact. Create the trailer with `git commit -s`. To repair a branch that already landed without one, use `git rebase --signoff <base>`, which only adds trailers, and prove that by an empty `git diff --stat` against the pre-rebase tip before pushing. Commit signing is a different question and stays NOT RUN here: `required_signatures` is disabled on both protected branches, so a `Signing: NOT RUN.` trailer in a commit body is an accurate record, not an omission to be papered over.

## Dependency updates

`.github/dependabot.yml` opens weekly `pip` and `github-actions` pull requests against
`pre-main`. Such a pull request cannot land as-authored, and this is the gate working as
designed rather than a defect in it: `governance/baseline-2.0.0.json` carries one
`(path, size, sha256)` row per tracked file except itself, and `test_exact_frozen_inventory`
requires those rows to equal the tracked inventory with matching bytes. A requirements bump
or an action-SHA bump changes a pinned row, so the record is stale the moment the
dependency changes.

Land the updater change together with a regenerated record: commit the dependency change,
then run `python -m oaif baseline-build --verdict-run <run id> --verdict-tests <test count>
--verdict-revision <that run's head_sha>` and commit the record. The writer refuses uncommitted
tracked bytes, so the dependency change must be committed first. All three arguments describe an
earlier settled run and must be read from that run's own log and metadata —
`last_settled_verdict_run`, `last_settled_verdict_tests` and `last_settled_verdict_revision` are
measurements, and a queued or in-flight run is not one. This sequence was reproduced on the head of PR #258 on
2026-12-19: the unmodified head failed `tests.test_baseline` and `tests.test_freeze_integrity`
(3 failures, 1 error, including "rows disagree with the blob bytes at the commit that carries
them"), and the same head with a regenerated record passed all 22 tests.

Whether a dependency may move at all is a separate question from how the record is repaired.
The tree is a frozen review candidate (`release_authorization: NOT_GRANTED`,
`status: FROZEN_REVIEW_CANDIDATE`), so accepting an update is an owner decision under freeze
change control; opening the pull request is not acceptance of it.
