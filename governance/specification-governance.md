# Specification governance and admission process

Status: project governance direction approved in [project-policy-decision.json](project-policy-decision.json). Contract admission remains non-normative review work. This document does not itself grant a license, admit a contract or authorize a release.

## Admission

Classify every candidate as portable public contract, product-specific/private, experimental, generated, third-party/restricted or unresolved. Record exact source revision and blob, actual consumers and build references, owner, maturity, applicable rights and license, semantic dependencies, and requirement traceability. Keep unresolved material out of normative releases. Generated and vendored copies are not independent authoring authorities.

## Changes and compatibility

Distinguish normative requirements from examples and implementation guidance. Specify types, units, validity, lifecycle, errors, timing assumptions and version negotiation independently of encoding. Propose a version increment and compatibility disposition with test vectors for every normative change. Breaking changes require an explicit migration path and approval. Preserve existing published identifiers unless a reviewed compatibility plan authorizes change.

## Releases and conformance

A candidate release must be independently consumable without a product checkout, include a complete manifest with artifact digests and provenance, and have executed positive, negative and boundary conformance tests. Neither a Git merge nor a test pass substitutes for the applicable approval. Consumer acceptance binds the exact OAIF release, product revision, build and test environment. Product or physical acceptance remains separate.

## Unresolved decisions

The approved project direction selects prospective namespaces, DCO and a 1.0.0 target. Under the [licensing amendment](licensing-policy-amendment.json), Apache-2.0 is the default for eligible new code and specifications after artifact-specific rights and provenance review. Name/trademark clearance, application of licensing to individual artifacts, rights and public/private classifications, compatibility review and exact-revision release approval remain open under ZARC #1217, #1227 and #1231. Preserve existing identifiers and licenses until a reviewed transition; the policy grants no rights on behalf of other rights holders.

## Admission readiness and integration policy

The [admission readiness record](admission-readiness.json) binds the current
experimental contract digest and existing authority to the eight unresolved
decisions. Do not populate decision evidence with test results alone. An
authorized decision must identify the accountable party, scope, exact
artifact identities, applicable rights and review evidence. Changing this
review-only record requires a separately reviewed admission transition.

For repository administrators: protect both `main` and `pre-main` by requiring
pull requests with one independent approval and the actual standalone review job (`verify` in
`Standalone review verification`), with current-base verification, resolved
review conversations, no force pushes, no branch deletion and no administrator bypass. Confirm the
reported check context in the repository settings before enforcing it. Use
`pre-main` for focused changes and reviewed promotion PRs for `main`. Do not
claim enforcement until the administrator has applied and independently
checked the settings. CI tests validate the record, not live permissions.
