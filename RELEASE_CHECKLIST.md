# OAIF contract-specification release checklist

This checklist applies to the OAIF specification and its declarative contract artifacts.
It does not qualify runtimes, hardware, products, consumer cutover, SDKs or native
technology implementations. The readiness audit is fail-closed and never manufactures
evidence.

## Candidate integrity

- [ ] VERSION, grammar identity, package metadata and release-gate candidate agree.
- [ ] The exact candidate commit is frozen and reproducible.
- [ ] Every tracked artifact is inventoried and classified.
- [ ] No generated build output, secret, credential or unlicensed material is in the release tree.
- [ ] Historical and compatibility evidence is preserved but excluded from current-edition claims.
- [ ] The current-edition distribution contains only declared specification artifacts and declarative examples.

## Specification

- [ ] One authoritative semantic model and grammar identity are admitted.
- [ ] Every mandatory interface obligation has a normative clause and an objective conformance rule.
- [ ] Types, profiles, behavior, composition, compatibility and migration rules are complete for the admitted scope.
- [ ] All shared references resolve and no duplicate editable authority remains.
- [ ] Every advertised binding has a declarative mapping, fidelity classification and limitation record.
- [ ] Portable positive, negative, boundary and evolution vectors cover the admitted scope.
- [ ] Documentation, schemas, examples and generated declarative views agree.

## Independent and external evidence

- [ ] Rights and provenance clearance is recorded for promoted material.
- [ ] Independent specification review is attached.
- [ ] Independent semantic implementation evidence is attached where the release scope claims it.
- [ ] Native interoperability or product qualification is required only for an explicitly advertised claim and is separately evidenced.
- [ ] Security, safety, supply-chain and deployment assessments are clearly scoped; none is implied by OAIF CI.

## Approval

- [ ] All release-gate states are updated from evidence, not intention.
- [ ] The owner authorizes the exact final revision.
- [ ] The readiness workflow and required contract checks pass at that revision.
- [ ] A release tag is created only after the final review records a truthful GO.
