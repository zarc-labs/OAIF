# OAIF governance

OAIF governance covers the contract specification, declarative mappings,
portable vectors, documentation, and the reproducible candidate baseline.

The release record for the edition 5 baseline is `release-gates.json`
(`candidate_version` 5.0.0). The edition 6 candidate manifest is
`../edition6/release.json`. It contains only OAIF-owned checks;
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
which printed `177 177 []` at that date.

Dated 2026-12-31: the Genesis distribution lane added seven tracked paths, four under `docs/` and three
under `distribution/`, so the same command now prints `184 184 []`. The 177 figure above is retained as
the state it measured, not corrected in place. The follow-up local evaluation scope declaration adds one
tracked governance path; re-derive the exact inventory from the candidate revision rather than treating
184 as a permanent count.

Each obligation lists applicable test methods or the review route. Regression checks
are partial evidence. Manual and external reviews require separate decisions and are
never inferred from CI.

The edition 6 workflow also checks inline relative links across tracked Markdown files.
It skips fenced code and does not resolve reference-style links or validate anchors.
The archive builder independently resolves relative links within its distribution scope,
which walks the 34 paths listed in
`edition6/release.json` (`artifacts` plus `distribution`) and refuses an unresolved
target as `BROKEN_LINK_<target>`. Paths outside that set — including every file in this
directory and in `specification/` — are not read by it, so a relative link that breaks in
one of those trees is outside the archive check, although inline links are checked by the workflow. Reference-style links, angle-bracket targets and
non-`.md` carriers are outside the regular expression the gate uses and are likewise
outside the archive check. Do not cite the CI archive step as evidence of link integrity for a document
it does not open. Re-derive the gate scope and the current state from the repository root
with `python -c "import json,posixpath,re;r=json.load(open('edition6/release.json'));paths=set(r['artifacts'])|set(r['distribution']);md=[p for p in sorted(paths) if p.endswith('.md')];links=[(p,l) for p in md for l in re.findall(r'\]\(([^)]+)\)',open(p,encoding='utf-8').read()) if not l.startswith(('http','#'))];print(len(paths),len(md),len(links),[t for t in links if posixpath.normpath(posixpath.join(posixpath.dirname(t[0]),t[1].split('#')[0])) not in paths])"`,
which printed `34 8 49 []` when that sentence was written. The middle figure is a count of relative links inside the
bundled Markdown, so it moves whenever a bundled document gains or loses one; the load-bearing output is the empty
fourth field, which is what `BROKEN_LINK_<target>` refuses on. Dated 2026-12-31 re-measurements of the identical
command: `origin/main` at `1a04f4a1c650` prints `34 8 50 []`, the audit revision `9d48210b6fa6` prints `34 8 54 []`,
and the Genesis integration tip prints `34 8 63 []`, the increase being this integration's distribution documents
plus the rewrite of out-of-scope relative links into absolute URLs. The `49` figure is retained as the state it
measured, not corrected in place. Dated 2026-12-30, the 13 Markdown files under
`governance/` and `specification/` hold 8 relative links and all of them resolve against
the tracked tree; re-derive with
`python -c "import json,posixpath,re,subprocess;t=set(subprocess.run(['git','ls-files'],capture_output=True,text=True).stdout.split());g=[p for p in t if p.startswith(('governance/','specification/'))and p.endswith('.md')];l=[(p,x) for p in g for x in re.findall(r'\]\(([^)]+)\)',open(p,encoding='utf-8').read()) if not x.startswith(('http','#'))];print(len(g),len(l),[u[1] for u in [(p,x,posixpath.normpath(posixpath.join(posixpath.dirname(p),x.split('#')[0]))) for p,x in l] if u[2] not in t])"`,
which must print `13 8 []`. That second figure is a review finding, not a gate result.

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
