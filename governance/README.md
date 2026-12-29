# OAIF governance

OAIF governance covers the contract specification, declarative mappings,
portable vectors, documentation, and the reproducible candidate baseline.

The release record is `release-gates.json`. It contains only OAIF-owned checks;
runtime qualification, external interoperability, legal clearance, independent
review, and production authorization belong to the realizing project or owner.

The artifact-status register classifies every tracked path, not only the edition 5
baseline. The pinned verifier's edition 5 inventory builds the tracked-tree list and
refuses any difference between that list and the register key set as
`classification drift`, so a path may not be omitted from the register while it is
tracked. The accepted vocabulary is `normative`, `informative`, `governance`,
`conformance` and `automation`.

Edition 6 records its own artifact classes in [release.json](../edition6/release.json)
and inventories the full tracked tree in the CI candidate report. The two edition 6
control records are `edition6/release.json` and `edition6/provenance.json`; the
`control` token they use is outside the register vocabulary, so both are registered
here as `governance`. Register and manifest are separate statements and neither one
substitutes for the other.

Dated 2026-12-30: the register carries 177 entries for 177 tracked paths. It
previously carried 145 and omitted all 27 `edition6/` paths, the two conformance
vectors `conformance/vectors/OAIF-CAN-023.json` and
`conformance/vectors/OAIF-REF-014.json` added on 2026-12-29, and the three
`candidates/observability/` paths. Re-derive both figures from the repository root
with `python -c "import json,subprocess;t=set(subprocess.run(['git','ls-files'],capture_output=True,text=True).stdout.split());r=set(json.load(open('governance/artifact-status.json')));print(len(r),len(t),sorted(t-r))"`,
which must print `177 177 []`.

Each obligation lists applicable test methods or the review route. Regression checks
are partial evidence. Manual and external reviews require separate decisions and are
never inferred from CI.

## Manual review criteria

| Obligation | Positive evidence | Refusal condition |
| --- | --- | --- |
| OAIF2-024 | A diagnostic session identifies correlated requests and the data redaction policy | Missing correlation or a diagnostic path bypassing trust |
| OAIF2-034 | A provider names its offered subset and operating bounds | An unavailable optional member advertised as available |
| OAIF2-069 | Each external target cites a matching binding or explicitly records an unmapped link | A target count includes an unmapped target as implemented |
| OAIF2-074 | Each undecidable property names the responsible external authority | A declarative field is presented as proof of external behavior |
| OAIF2-088 | The assessment names the ownership chain and connectivity assumption | An external component is required in a disconnected placement |
| OAIF2-090 | Every shared statement is referenced, expands unambiguously and fits the publication bound | Dangling, unused or truncated references |
| OAIF2-100 | Compare the reviewed artifact and generated record byte for byte | Refuse omitted, approximated or mismatched content |

Record the reviewer, exact commit and evidence for each applicable decision separately. A checklist entry is not a completed review.
