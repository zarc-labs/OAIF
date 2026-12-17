# Review-only consumer handoff and migration sequence

Both downstream repositories currently pin the same original synthetic
candidate. The recorded consumer adoption review checks remote source
equality at the pinned revisions. Reproduce existing parity locally:

    python -m governance.build_consumer_handoff --commit <OAIF-commit> --zarc ../ZARC --studio ../ZARC-Studio

A consolidated successful OAIF review run now produces a proposed draft
handoff JSON binding the exact OAIF commit, registry, contracts and draft
archive digest. It does not update either product or supersede the
original candidate pins. Use it as review input for adapters and offline
compatibility experiments. The artifact status is
PROPOSED_REVIEW_HANDOFF_NOT_CONSUMED.

1. Independently review semantics, representation and rights for each selected contract.
2. Develop product-specific read-only adapters against the proposed handoff.
3. Exercise matching, incompatible and rollback cases in each product using the same pinned bytes.
4. Retain product authority until an explicitly authorized immutable OAIF release and verified consumer cutover.
5. Record exact three-repository revisions and actual execution evidence.

No product runtime compatibility, normative contract admission or
publication is established by this metadata.

## Current consumer reference state (observed 2026-12-17)

`governance/consumption-pin-manifest.json` (schema
`oaif.consumption-pin-manifest/1`, status `REVIEW_ONLY`) records immutable
digest identities of the published synthetic review candidate at OAIF main
revision `d5e841f82bcedac9b63a7b71b7390f444e53927f`, plus the read-only
observation of both consumer checkouts at their current `origin/main`:

- `zarc-labs/ZARC` at `343a7e5bcbc489439e0f1c5c41f58ca0fd64a774`:
  `docs/oaif-review-pin.json` still pins the original review candidate commit
  `9040bd3f0000dbefe908f42ac562205a54b2f9c0` (version 0.1.0-candidate.1,
  REVIEW_ONLY). No OAIF main consumption is recorded in ZARC.
- `zarc-labs/ZARC-Studio` at `e5e2561497fa984fcc99c2ba8a0cae49c4d6fcad`:
  the same review pin, plus `evidence/xrepo-sdk-bindings-20261217.json`,
  which verifies read-only draft contract consumption against OAIF main
  `d5e841f82bcedac9b63a7b71b7390f444e53927f` (scope
  READ_ONLY_DRAFT_CONTRACT_VERIFICATION, contract approval PENDING,
  acceptance NOT RUN).

Reproduce the observation with:

    python -m governance.build_consumption_pins --zarc ../ZARC --studio ../ZARC-Studio

This observation changes no authority. Release qualification and admission
decisions remain owner-gated (issues #25 and #16); dual-product verification
against the same artifact, rollback evidence and duplicate-authority retirement
are NOT RUN.

## Reproducing the record-type caller evidence (observed 2026-12-17)

`governance/record-type-caller-evidence-2026-12-17.json` (schema
`oaif.record-type-caller-evidence/1`, status `REVIEW_INPUT_ONLY`) is the literal
caller evidence for issue #56. It is produced by the sibling tool
`governance/caller_evidence_census.py`, which for every record type in
`governance/shared-record-review-index.json` runs `git grep -F` for the exact
record-type identity at one commit of each downstream checkout and records the
matching paths, blob identities and line numbers.

Reproduce it with local clones:

    python -m governance.caller_evidence_census --zarc ../ZARC --studio ../ZARC-Studio --output governance/record-type-caller-evidence-2026-12-17.json

Omit `--output` to print canonical JSON to stdout instead of refreshing the
recorded artifact. `--ref` defaults to `origin/main`; the committed artifact
bound itself to `zarc-labs/ZARC@343a7e5bcbc489439e0f1c5c41f58ca0fd64a774` and
`zarc-labs/ZARC-Studio@e5e2561497fa984fcc99c2ba8a0cae49c4d6fcad`, so a later
checkout tip yields a *current* census, not a byte reproduction of that snapshot.
Because `--ref` is one value applied to both repositories and the two recorded
commits differ, the recorded snapshot is not re-derivable from a single
invocation and cannot be regenerated hermetically in CI, where neither sibling
checkout exists. `tests/test_record_type_caller_evidence.py` therefore asserts
the artifact's internal identity and provenance consistency, plus the existence
of this reproduce command, rather than byte equality; it additionally
re-verifies recorded commit/tree/blob identities against the sibling trees when
those checkouts are present.

Literal matches are path/line evidence only. No semantic caller role, producer
or consumer behaviour, vendor-copy disposition, rights clearance or normative
admission is inferred, and historical snapshots are never rewritten.
