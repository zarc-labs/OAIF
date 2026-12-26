# Contributing to OAIF

Follow the usability-first design principle in README and the governance guide.
Use clear English, meaningful names, an example and a traceable acceptance test for every new rule. Keep changes focused, preserve license notices and comply with the Developer Certificate of Origin and repository review policy. Submit a focused pull request to protected main from a temporary change branch, verify with the documented commands and request review; delete that branch after integration. No bypass of branch protections or unapproved production claims. Do not include real vehicle data, secrets, restricted OEM interfaces or unsupported certification claims.

## Commit sign-off

Sign-off is a project requirement on every commit: each one in a pull request carries a `Signed-off-by:` trailer naming its author, and review treats a branch without one as incomplete. As recorded on 2026-12-20 the trailer is additionally a platform gate, and the reversal is measured rather than assumed: `gh api repos/zarc-labs/OAIF --jq .web_commit_signoff_required` returns `true`.

### Where the setting is read, and the trap

That repository field is where the setting lives and it is the endpoint that reports it, not the branch-protection sub-resource this section pointed at until now: `gh api repos/zarc-labs/OAIF/branches/<branch>/protection/required_signoffs` still answers `404 Not Found` (`{"message":"Branch not found"}`) on `main` and on `pre-main`, even though both branches exist and the aggregate `.../branches/<branch>/protection` endpoint returns `200` for them. The same shape of failure is visible on `protection/required_linear_history`, which also `404`s on both branches while the aggregate endpoint reports that field as `false`. So a `404` from a sub-resource records that the sub-resource declined to answer, not that the repository has no requirement, and inferring a repository-level setting from a branch-protection sub-resource is the trap that made the previous version of this text conclude the opposite of what the platform enforces.

### Why no check run appears

The trap is worth naming because the surviving evidence still reads the wrong way: no DCO or pathtag check-run appears on a pull request head — the only check-runs on `122ee14ddacf5fc845af044050d0ac5cc3721512`, the head of an open pull request, are `Greptile Security` and `Kilo Code Review`, over zero status contexts — because GitHub applies this setting when a merge is attempted rather than publishing a check run for it. An absent check-run is consistent with an enabled gate and is not evidence against one.

### Two bounds on the gate

Two bounds on that gate are measured rather than rounded off: the enforcement is legacy branch protection plus the repository setting rather than a ruleset, since `gh api repos/zarc-labs/OAIF/rulesets` returns `[]`, and `enforce_admins.enabled` is `false` on both branches, so an administrator can still land an unsigned commit and the trailer remains a review requirement the platform only partly guarantees. Re-measure before repeating any of it, because this layer moves: `gh api repos/zarc-labs/OAIF --jq .web_commit_signoff_required`, then `gh api repos/zarc-labs/OAIF/branches/<branch>/protection --jq "{contexts: .required_status_checks.contexts, signatures: .required_signatures.enabled, linear: .required_linear_history.enabled, admins: .enforce_admins.enabled}"` for each of `main` and `pre-main`. None of this repairs the older history, and repairing it is not the recommendation.

### The trailer census does not date the gate

The trailer census is also not a way to date the gate, and it is worth saying so because the census looks like a boundary and is not: measured the same day, 203 of the 673 non-merge commits reachable from this branch carry a `Signed-off-by:` trailer and the earliest is dated 2026-12-17, so the practice predates the 2026-12-19 record this section replaces instead of following it. All eight `dependabot[bot]` commits carry the trailer and `.github/dependabot.yml` sets no `sign-off` key, which is consistent with the repository setting having been enabled that same week, but no endpoint reachable from here reports when it was switched on, so the age of the gate is unmeasured and only its present state is claimed here. The unsigned remainder stays unsigned and published history is not rewritten to add trailers after the fact.

### Creating and repairing the trailer

Create the trailer with `git commit -s`. To repair a branch that already landed without one, use `git rebase --signoff <base>`, which only adds trailers, and prove that by an empty `git diff --stat` against the pre-rebase tip before pushing.

### Commit signing is a separate question

Commit signing is a different question and stays NOT RUN here, re-verified on 2026-12-20: `required_signatures` is `false` on both protected branches, so a `Signing: NOT RUN.` trailer in a commit body is an accurate record, not an omission to be papered over.

## Dependency updates

`.github/dependabot.yml` retains the `pip` and `github-actions` configuration but sets the scheduled version-update pull-request limit to zero during the freeze. Security fixes and explicitly approved dependency changes target `main`. Such a pull request cannot land as-authored, and this is the gate working as
designed rather than a defect in it: `governance/baseline-4.0.0.json` carries one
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
The tree is still a frozen review candidate (`status: FROZEN_REVIEW_CANDIDATE`); `release_authorization`
reads `GRANTED` by the owner decision of 2026-12-26 at `governance/owner-decisions-2026-12-26.md`, which
authorises a tag and leaves the freeze standing, so accepting an update remains an owner decision under freeze
change control; opening the pull request is not acceptance of it.

## Public and private surface

The public surface of OAIF is what this repository gates and documents: the `python -m oaif`
subcommands (`tests/test_cli_surface.py` fails when the parser and the engineering-guide inventory
disagree), the published schema documents, the specification documents and the example set.

The `oaif` Python package is **private to the CLI**. It is an authoring and reference checker —
`oaif/__init__.py` describes it as "OAIF candidate reference authoring checker, not a runtime" —
and it is not a supported import API. No module declares `__all__`, there is no `py.typed` marker
and no published API reference exists, so the Python-level public surface is undefined by
declaration, not by accident. Tests and sibling modules import the package heavily (an AST census
on 2026-12-20 at revision `41c7443` counted 66 import statements referencing `oaif.contract`
across the test suite and the package itself, absolute and relative forms); that
is internal coupling between the checker and its own tests, and any name in it may change between
revisions without notice. The modules that encode normative semantics — `oaif/contract.py`,
`oaif/vocabulary.py`, `oaif/wire.py`, `oaif/interop.py` and `oaif/qualification.py` — are internal
by declaration; no normative module is public-by-accident, and none should be imported by a
consumer on the strength of this section's silence about it.

Because the package is internal, there is no Sphinx API reference to maintain, and the
documentation convention is instead: every module carries a module docstring, and a module that
encodes normative semantics cites the specification lines it implements in that docstring — the
module docstring of `oaif/interop.py` is the model. Function-level docstring coverage is uneven and
no automated coverage gate exists; the measured residual (public-function docstrings, same AST
census, same revision) is `contract.py` 7 of 32, `wire.py` 7 of 19, `native.py` 49 of 94 and
`__main__.py` 0 of 5. Closing that gap is a recorded residual for the module owners, not an
accomplished convention, and declaring `__all__` per module is a separate hardening step that has
not been taken: zero of the package's modules declare one.
