# What and why

One paragraph: the change, the requirement or review row it serves, and what a reviewer
should read first.

# Scope

- [ ] Touches only the areas this change needs; no unrelated churn.
- [ ] Schemas, profiles, examples, catalog entries and the binding register were checked for
      dependent claims, not only the edited file.
- [ ] No approval, qualification, release or consumer-cutover claim is added or implied.

# Freeze record

Every tracked file except `governance/baseline-2.0.0.json` carries a
`(path, size, sha256)` row in that manifest, so the record is stale the moment any tracked
byte changes. Land the content first, then regenerate as the branch's last commit:

```
python -m oaif baseline-build --verdict-run <settled run id>   --verdict-tests <that run's test count> --verdict-revision <that run's head_sha>
```

The writer refuses uncommitted bytes in a tracked file, which is why the manifest is the
final commit. Cite a settled hosted run only; a queued or in-flight run is not evidence.
A run cited here must have its own row in the settled-run ledger in
`governance/verification.md`, added before the record is regenerated.

# Verification

- [ ] Consolidated hosted verdict for the head commit is `success`, read from that run's own log.
- [ ] Test-count figure in this description equals the number in that run's `Ran N tests` line.
- [ ] Docs-only? Then say so and state which carried verdict is being reused, and why the
      pinned tree is unchanged apart from prose.
- [ ] `git commit -s` on every commit (project requirement; see the measured platform state
      in `CONTRIBUTING.md`).
