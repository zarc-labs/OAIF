# OAIF production release checklist

This checklist is normative for the repository release process. The readiness audit is
fail-closed and reports blockers; it does not manufacture evidence.

## Candidate integrity

- [ ] VERSION, oaif.__version__, package metadata and release-gate candidate agree.
- [ ] The exact candidate commit is frozen and reproducible.
- [ ] All tracked files are inventoried and classified.
- [ ] No generated build output, secret, credential or unlicensed material is in the release tree.
- [ ] Current-edition distribution excludes superseded artifacts; historical evidence remains in Git history.

## Engineering

- [ ] Authoritative grammar and semantic model are complete and independently implementable.
- [ ] All mandatory requirements have a normative clause, implementation, positive test and negative test.
- [ ] Supported bindings and SDKs pass their declared conformance vectors.
- [ ] Compatibility and migration rules pass cross-version tests.
- [ ] CI is green on the exact candidate revision.
- [ ] Source and binary artifacts have checksums and an SBOM.

## Independent evidence

- [ ] Rights and provenance clearance is recorded by the authorized owner.
- [ ] Independent implementation evidence is attached.
- [ ] Independent interoperability evidence is attached for every claimed binding.
- [ ] Security, safety, supply-chain and runtime qualification evidence is attached where in scope.
- [ ] External reviewers have signed or otherwise authenticated their reports.

## Approval

- [ ] The owner reviews the complete evidence bundle.
- [ ] All release-gate states are updated from evidence, not from intention.
- [ ] The owner authorizes the exact commit and tag.
- [ ] The tag is created only after the readiness workflow and required repository checks pass.
