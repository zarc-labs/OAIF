# Edition 6 release review

1. Confirm VERSION and the candidate manifest agree. Check the exact specification and verifier revisions in the successful main push artifact. Pull request and development branch evidence supports engineering review only.
2. Compare candidate.json with the tracked tree. Confirm the schema, all profile dependencies, vector outcomes, trace links, external source pins and matrix limitations. Reject omitted, stale or substituted artifacts.
3. Review the [integration boundaries](edition6/INTEGRATION.md) and [remaining evidence](edition6/work.json). Scope any claim to identified versions and supported directions. A positive engineering run does not satisfy a human decision.
4. Obtain an independent review record and a rights review for the actual materials and external references. Retain reviewer authority, scope, decision, date, exact subject and evidence references outside that frozen tree.
5. Obtain explicit owner authorization for the exact revision and tag after the reviews. Reopen review for any changed bytes. The current workflow has read-only repository permissions and cannot publish.

## Review packet

Download OAIF-6.0.0-review from a successful push on main at the proposed revision. Verify its SHA256SUMS and the ZIP's inner checksums. Compare candidate.json with Git and confirm source and verifier revisions. Review vectors.json, matrix.json, result.json, integration transcripts, open limitations and the referenced licenses. Keep the downloaded packet immutable.

Copy review-request.json outside the evidence directory. Keep subject unchanged and record the real independentReview entries, rights record and finally owner record. Each record requires identity, organization, date, authority, evidence reference, decision and subjectDigest. Use the sha256: digest of RFC 8785 canonical JSON for the subject. Require two distinct non-author independent reviewers, each with conflictFree true. Record unresolved objections. An owner approval must bind reviewsDigest to the canonical array [independentReview, rights]. An approved decision uses the literal approved. Keep dissent and review history independently available.

With the matching verifier checkout, supply the evidence folder, external record, expected full commit ID and a JSON array of author identifiers.

```sh
python verifier/edition6/review.py evidence decisions.json "$EXPECTED_REVISION" authors.json
```

This checks record consistency only. Confirm identity, authority, successful main run and substantive evidence separately. The frozen manifest deliberately remains blocked. Never replace its pending fields with invented decisions. Publication requires a separate authorized operation.
