# Edition 6 release review

1. Confirm VERSION and the candidate manifest agree. Check the exact specification and verifier revisions in the successful main push artifact. Pull request and development branch evidence supports engineering review only.
2. Compare candidate.json with the tracked tree. Confirm the schema, all profile dependencies, vector outcomes, trace links, external source pins and matrix limitations. Reject omitted, stale or substituted artifacts.
3. Review the [integration boundaries](edition6/INTEGRATION.md) and [remaining evidence](edition6/work.json). Scope any claim to identified versions and supported directions. A positive engineering run does not satisfy a human decision.
4. Obtain an independent review record and a rights review for the actual materials and external references. Retain reviewer authority, scope, decision, date, exact subject and evidence references outside that frozen tree.
5. Obtain explicit owner authorization for the exact revision and tag after the reviews. Reopen review for any changed bytes. The current workflow has read-only repository permissions and cannot publish.

## Review packet

Download OAIF-6.0.1-review from a successful push on main at the proposed revision. Verify its SHA256SUMS and the ZIP's inner checksums. Compare candidate.json with Git and confirm source and verifier revisions. Review vectors.json, matrix.json, result.json, integration transcripts, open limitations and the referenced licenses. Keep the downloaded packet immutable.

Copy review-request.json outside the evidence directory. Keep subject unchanged and record the real independentReview entries, rights record and finally owner record. Each record requires identity, organization, date, authority, evidence reference, decision and subjectDigest. Use the sha256: digest of RFC 8785 canonical JSON for the subject. Require two distinct non-author independent reviewers, each with conflictFree true. Record unresolved objections. An owner approval must bind reviewsDigest to the canonical array [independentReview, rights]. An approved decision uses the literal approved. Keep dissent and review history independently available.

With the matching verifier checkout, supply the evidence folder, external record, expected full commit ID and a JSON array of author identifiers.

```sh
python verifier/edition6/review.py evidence decisions.json "$EXPECTED_REVISION" authors.json
```

This checks record consistency only. Confirm identity, authority, successful main run and substantive evidence separately. The frozen manifest deliberately remains blocked. Never replace its pending fields with invented decisions. Publication requires a separate authorized operation.

## Archive inventory

The published ZIP carries every tracked `edition6/` path, the top-level notice documents, `examples/temperature.json` and a generated `SHA256SUMS`. `release.json:distribution` names only the core documents that accompany the bundle and is not an archive inventory: never derive the file set of an archive from it. Compare `candidate.json` artifacts for the exact revision instead, and treat a mismatch between the array and the archive as expected rather than as a defect.

## Evidence provenance

A packet is admissible only when it came from a successful `push` run on `main` at the subject revision. Download the artifact from that run identifier and record the run identifier, the attempt, the source revision, the verifier revision and the archive digest alongside the decision records. Do not build a packet locally, from a pull request run, from a development branch, or from an archive re-packed by any other route: identical bytes assembled elsewhere carry no evidence value. Record which download command was used so a later reviewer can reproduce the retrieval.

## Publication route

Only a separately authorized operation may create a tag or a release, and no workflow on `main` needs write content permissions. A workflow committed on a development branch that can tag or publish is not the sanctioned route: before any further publication, such a workflow must be removed or gated behind a recorded approval environment, and the creating run identifier and archive digest must be cited in the release body. The pinned verifier accepts only the subject declared in its own `SCOPE` test, so a version or tag change requires a verifier change in the same integration; a release that cannot be described by the pinned verifier cannot be reviewed.

## Agent records

An agent session may gather measurements, prepare skeletons and run consistency checks. An agent may not supply a reviewer identity, a rights decision, an approval or a review date, and may not submit the approving review on a release pull request. Records that a human did not supply are fabricated regardless of whether a consistency check accepts them.
