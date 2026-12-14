# Proposed specification governance (review input)

Status: draft, non-normative. This is not a license grant, approval, release or change to a product contract.

## Admission

Classify every candidate as portable public contract, product-specific/private, experimental, generated, third-party/restricted or unresolved. Record exact source revision and blob, actual consumers and build references, owner, maturity, applicable rights and license, semantic dependencies, and requirement traceability. Keep unresolved material out of normative releases. Generated and vendored copies are not independent authoring authorities.

## Changes and compatibility

Distinguish normative requirements from examples and implementation guidance. Specify types, units, validity, lifecycle, errors, timing assumptions and version negotiation independently of encoding. Propose a version increment and compatibility disposition with test vectors for every normative change. Breaking changes require an explicit migration path and approval. Preserve existing published identifiers unless a reviewed compatibility plan authorizes change.

## Releases and conformance

A candidate release must be independently consumable without a product checkout, include a complete manifest with artifact digests and provenance, and have executed positive, negative and boundary conformance tests. Neither a Git merge nor a test pass substitutes for the applicable approval. Consumer acceptance binds the exact OAIF release, product revision, build and test environment. Product or physical acceptance remains separate.

## Unresolved decisions

Name/trademark clearance, final public namespace, licensing and contributor terms, release approval, and individual rights and public/private classifications remain open under ZARC #1217, #1227 and #1231. This proposal assigns no new license and grants no approval on behalf of reviewers.

## Admission readiness and integration policy proposal

The [admission readiness record](admission-readiness.json) binds the current
experimental contract digest and existing authority to the eight unresolved
decisions. Do not populate decision evidence with test results alone. An
authorized decision must identify the accountable party, scope, exact
artifact identities, applicable rights and review evidence. Changing this
review-only record requires a separately reviewed admission transition.

For repository administrators: protect both `main` and `pre-main` by requiring
pull requests and the actual standalone review job (`verify` in
`Standalone review verification`), with current-base verification, resolved
review conversations, no force pushes and no branch deletion. Confirm the
reported check context in the repository settings before enforcing it. Use
`pre-main` for focused changes and reviewed promotion PRs for `main`. Do not
claim enforcement until the administrator has applied and independently
checked the settings. CI tests validate the record, not live permissions.
