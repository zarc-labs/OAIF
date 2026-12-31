# Release checklist

The OAIF distribution is an interface specification, schemas and portable conformance corpus, not a shipping runtime or a consumer product. Release readiness is evaluated against the scope and claims of the OAIF distribution itself.

Required before publishing:

- All defined normative rules are traceable to passing and refusing portable cases; the declared corpus, observed counts and exact artifact inventory agree.
- The complete admitted source revision passes reproducible structural, semantic, exact-value and encoding corpus checks using the pinned companion verifier. Hosted results must be associated with that exact revision.
- Full normative structural and semantic conformance is measured by a separately implemented verifier unless a narrow, explicit owner exception is recorded for the specific contract-only release. Same-author checks and a green hosted run are not independent review.
- Release claims identify their supported domain and refusal boundaries. Consumer implementation, hardware calibration, runtime behavior and interoperability are not preconditions for a contract-only publication **unless claimed** by that publication. Any such claim requires actual evidence from exact corresponding implementations.
- Rights decision and independent review are recorded by the responsible people. If the owner explicitly accepts a scoped exception to independent review, record that it did not occur, never that it passed.
- Publication owner authorizes the exact revision and distribution.

The product's sole version source is VERSION. Neither a green CI result nor a version declaration alone constitutes publication permission. Unimplemented future extensions are not a claim of the current specification. Unsupported documents are refused rather than interpreted using undocumented behavior.

## Candidate promotion

1. Reconcile all tracked paths against the artifact inventory, validate the
   local schema references and run the pinned companion verifier against the
   exact proposed source. Do not treat an earlier revision's results as evidence
   of this candidate.
2. Submit the proposed revision for the required repository review and CI
   checks. Integrate it into main and confirm the hosted checks on the final
   revision. If pre-main is retained, synchronize it to that same commit.
3. Record the separate independent implementation and review, rights decision
   and exact-subject owner authorization required above, including any explicit scoped exception. Do not convert an
   absent or deferred decision into approval.
4. Only after every required gate is satisfied, create the release tag for the
   identity in VERSION on that exact approved main revision. Verify the tag
   and the distributed files against the approved inventory. Preserve historical
   tags and publication evidence; do not silently replace an older release.

A candidate with pending decisions remains a candidate, even when its portable
corpus passes. A repository cleanup or closed issue is not release authorization.

## Freeze and scope record

Before freezing the main source revision, check the following:

- The tracked tree is exactly the manifest inventory. Normative contract texts and schemas, informative fixtures, portable conformance cases and the trace index remain under contract/. Root files document usage, governance, licensing and release control. No consumer implementation or executable verifier is shipped by this repository.
- VERSION contains the sole product identity as a canonical three-component release string. Documentation and automation read this source rather than copying the version. Local format tokens and independent declaration versions retain their distinct meanings.
- The integrated module profiles, exact value domains, finite interaction histories, normalized canonical units, explicitly composed libraries, coordinate and lossless record exchange witnesses all pass the portable corpus.
- Confirm the exact approved scope before making a publication claim: the portable declarations and their admission rules, not independent language implementation, deployed consumer interoperability or vendor conformance. Record external mappings as unverified design claims unless corresponding external evidence has actually been obtained.
- A frozen source revision is not a publication decision. Keep publication blocked until independent verifier and review evidence (or the explicitly recorded narrow owner exception), rights and exact-revision owner authorization have been recorded. Do not tag an unapproved revision as an official release.

## Authorized contract-only publication exception

The owner has approved the technical subject identified in release.json and its distribution rights, and explicitly authorized publication without independent verification evidence. Independent review and independent implementation conformance are not asserted; the owner's own review is not independent. This exception covers only the specific technical subject plus the administrative changes to these two publication-control files, and does not change any normative contract or apply automatically to a subsequent release. The final administrative source revision must still pass the pinned hosted contract checks before tagging.
