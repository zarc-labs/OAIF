# Support

OAIF is a contract-only specification repository in candidate status. There is no production support
agreement, warranty, service level, qualification or historical interface compatibility commitment behind
it. See [README.md](README.md) and [docs/known-limitations.md](docs/known-limitations.md).

## Where to ask

- **Specification questions, authoring problems, ambiguities in normative text:** open an issue in this
  repository using [`.github/ISSUE_TEMPLATE/specification-question.yml`](.github/ISSUE_TEMPLATE/specification-question.yml).
- **Defects in the specification, schemas, vectors or documents:** use
  [`.github/ISSUE_TEMPLATE/bug-report.yml`](.github/ISSUE_TEMPLATE/bug-report.yml). A defect in a *realization*
  of OAIF belongs to that realization's repository, not here.
- **Suspected vulnerabilities:** use private security reporting per [SECURITY.md](SECURITY.md); do not open a
  public issue.
- **Changes to the contract:** [CONTRIBUTING.md](CONTRIBUTING.md) and the edition 6 proposal and evidence
  process in [edition6/GOVERNANCE.md](edition6/GOVERNANCE.md).

## What to include

To make a report actionable, give the exact subject you used:

1. The OAIF revision that supplied the files — a full commit SHA or tag, not a branch name — and, if you
   used a release asset, its archive digest (for example the `SHA256SUMS` entry or the published
   `OAIF-6.0.1.zip.sha256` value).
2. The contract format identity and schema identity you validated against (`format`, `$id`).
3. The verifier revision from `edition6/release.json` `dependencies.verifier`, plus the run and attempt if
   you have them.
4. The reproduction: the synthetic input document, the command, and the expected versus observed verdict
   token. If you ran the conformance corpus, name the case `id` from
   [edition6/cases.json](edition6/cases.json).
5. Anything you deliberately did not test.

## What this repository will not do for you

- It will not validate your deployment. Runtime, SDK, middleware, driver, hardware and product questions
  belong to the realizing project; ZARC and ZARC-Studio are independently scoped.
- It will not supply an approval, an independent review, a rights clearance or a compatibility certificate.
  `edition6/release.json` records publication as blocked with every decision pending, and an issue about
  your implementation is not an admission of it.
- It will not accept restricted supplier definitions, licensed third-party standard text you are not
  permitted to redistribute, real vehicle data, or secrets. Use synthetic inputs.
- It will not treat a skipped or unrun check as a pass. If a CI leg is host-conditional and you could not
  run it, say `NOT_RUN`.
