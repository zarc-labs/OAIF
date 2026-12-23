# Verification boundary

Nothing in this file is an independent review, an approval, an accreditation, a
certification, a compliance determination or a claim of verified platform support. The
checker is authored by the same project it exercises. Statements about local campaigns
below are historical author records; statements about CI are only true for the run IDs
recorded here.

The candidate reference checker was exercised locally on Python 3.12 with the versions specified in requirements.txt, including JSON Schema checks, every authored example, matching YAML/JSON digests, exact bounds, invalid sources, unresolved and cyclic types, profile conflicts, trust/effect rules, state and adaptation, buffer and frame constraints, binding record validation, comparison and CLI, exact semantic review-value representations and bounds across primitive, structured and tensor types. The previous expansion executed 34 test methods successfully, including external type identity and refusal of unassessed review values, unsupported required extensions, explicit member availability, mandatory state transition preservation and exact pinned composition graphs. The corresponding tests are kept in tests/test_contract.py, tests/test_value.py and tests/test_future_interoperability.py. This campaign is a self-review of a reference authoring checker, not independent review or validation of a runtime or external standard binding.

The GitHub workflow `.github/workflows/verify.yml` has the consolidated verification job
(named `Required consolidated verification verdict`) and a read-only token
(`permissions: contents: read`). Repository protection, DCO, external license clearance,
independent approval and exact release approval are separate and are not established by
this job. Direct Python dependency versions and the pinned action
commits are fixed for the candidate. Package hashes are not provided. Neither are the
transitive requirements that the ONNX Runtime wheel pulls in (measured as coloredlogs
15.0.1, humanfriendly 10.1, mpmath 1.3.0 and sympy 1.14.0 in run 50424937942, on top of the
packaging 26.4 and protobuf 7.37.1 the runner already had), nor the native libraries that
apt installs;
see the environment section below. Independent supply-chain qualification is not
provided. CI must report actual runs and failures. Hardware, external mappings, provider
behavior, safety certification, production readiness and consumer adoption are not
assessed by the checker.

A second workflow exists and gates nothing: `.github/workflows/shared-free-quality-review.yml`
is a `workflow_dispatch`-only caller of the organization's shared read-only advisory review,
pinned by commit to
`zarc-labs/.github/.github/workflows/shared-free-quality-review.yml@bdde780e70b84889f577b91e06fbb768715ab2cb`
with `permissions: contents: read`. It writes a job summary and counts findings without failing, so
it cannot influence the consolidated verdict above, and no release or protection requirement depends
on it. It carries no claim of independent review, admission, qualification or release authorization.

## Consolidated CI verification environment as provisioned

This section describes what `.github/workflows/verify.yml` actually installs, in the order
it installs it, and is the authority for reproducing the consolidated verdict.

- Runner: `ubuntu-24.04`, `timeout-minutes: 10`, checkout with
  `persist-credentials: false`.
- Python: `actions/setup-python` with `python-version: '3.12.16'`. Before this pin the
  selector floated on `'3.12'` and CI resolved CPython 3.12.16 (recorded in run
  50424937942); the pin fixes that measured identity rather than changing it. The local
  campaign container separately reported Python 3.12.3, which is a different interpreter
  build and is not what the CI verdict was produced on.
- Node.js test peer: `actions/setup-node` with `node-version: '22.23.5'`, which is the
  identity the unpinned runner image happened to provide in run 50424937942 (`v22.23.5`);
  pinning it keeps the peer from drifting on an image update. The peer
  `tests/peers/observation.mjs` uses the global `WebSocket`, so a Node 22-or-later runtime
  is a hard prerequisite; the workflow also refuses the run if it is absent.
- Native system tools: `apt-get install -y --no-install-recommends build-essential
  libhdf5-dev openmpi-bin libopenmpi-dev`. These are the **distribution defaults** of the
  Ubuntu 24.04 archive at install time. They are deliberately not `=`-pinned: Ubuntu
  publishes new upload revisions (for example `1.10.10+repack-3.1ubuntu4` →
  `…-3.1ubuntu5`) without changing the upstream version, so a hard apt pin rots and turns
  the required verdict red on an unrelated archive movement. Instead the run records the
  installed identities in the `Record native toolchain identities` step
  (`python -V`, `node --version`, `cc --version`, `mpirun --version` and
  `dpkg-query` versions for those four packages), so every verdict carries its own
  measured toolchain instead of an assumed one. The versions actually installed in run
  50424937942 were `build-essential 12.10ubuntu1`, `libhdf5-dev 1.10.10+repack-3.1ubuntu4`
  and `openmpi-bin 4.1.6-7ubuntu2`, with `mpirun (Open MPI) 4.1.6` reported by the peer
  requirement step. The `4.1.6` CI identity is therefore an Open MPI 4 series, not the
  Open MPI 5.0.7 of the local campaign record below.
- Python test SDKs: `pip install -r requirements-verification.txt` (pinned, no hashes).
  `onnxruntime==1.32.0` is part of that file, so the documented install path and the CI
  install path are the same path; the ONNX slice no longer depends on a step-only install.
- Header inputs, downloaded for the run and never committed: the ONNX Runtime `v1.32.0`
  public C API header, the Apache Arrow `apache-arrow-18.1.0` C Data Interface header and
  the FMI `v3.0.2` public headers, each checked against a SHA-256 pin by the workflow and
  re-checked by the tests through the `OAIF_ORT_INCLUDE`, `OAIF_ORT_LIB`,
  `OAIF_ARROW_INCLUDE` and `OAIF_FMI_INCLUDE` environment variables.
- Gates: `pip check`, then the independent-language peer requirements
  (`node --version`, a global `WebSocket`, `cc --version`, `mpirun --version`), then
  `python -m unittest discover -s tests -v`. The suite has no skips; a missing
  prerequisite fails the run rather than passing it.
- Freeze integrity: `governance/baseline-4.0.0.json` pins every tracked artifact except
  itself by path, byte size and SHA-256, and `tests/test_baseline.py` fails the run when any
  tracked file changes without its row being re-derived, or when the inventory stops matching
  `git ls-files`. Editing any file in this repository, including this one, therefore requires
  re-deriving its manifest row inside the same change; the suite reports the artifact count of
  the tree it runs on. The manifest's `source_revision`, `last_settled_verdict_run`,
  `last_settled_verdict_tests` and `last_settled_verdict_revision` fields, together with the
  derived `verdict_at_source_revision` and `verdict_revision_relation`, carry the evidence of an
  earlier settled run and are not a claim about the run that ships with them: the record excludes
  itself, so it is necessarily written after the last run that can settle it, and the derived
  relation states where that run's revision sits relative to the revision the record pins instead
  of leaving the reader to infer an attestation that no run made.

## Current derived snapshot

This section is the only present-tense coverage statement in this file. Every number in it is
the value `oaif.catalog.summary()` derives from `bindings/catalog.json` on the tree it runs on,
and `tests/test_spec_claims.py` fails when the prose and that derivation disagree; the section
carries its own measurement date, and every hosted figure in it names the revision and run it
measured, because a merged slice moves these numbers and requires this snapshot plus its freeze row
to be re-derived in the same change. Nothing here is an independent review, an admission, a
qualification or a release decision.

As derived on 2026-12-20 from the tree carrying this file, re-derived on 2026-12-21 when the
disposition and SOVD attribution tranches landed, and again on 2026-12-22 when the capability-matrix
gate landed: the candidate global catalog contains 120
representative technology targets: 73 executable reference slices (15 wire, 8 restricted model,
50 native API/ABI) and 47 planned/not-tested targets. 0 catalog entries are fully qualified and
the completion gate stays BLOCKED. The consolidated suite in this tree is 1056 test methods
(it stood at 1055 until the register's import graph was widened across the quarantine boundary, when
`tests/test_completion_register.py` gained the one method that refuses a graph able to see only the
package; the figure stood at 1050 until 2026-12-23, when owner decision G-3's native quarantine and the ONNX series
pin added five methods -- three in tests/test_layer_contract.py over the repointed readers, the recursive
reader and a planted-violation control, one in tests/test_release_gates.py refusing a hardware-dependent
import that reaches the contract-only lane, and one in tests/test_spec_claims.py agreeing the ONNX series
leaf with both remaining holders; it stood at 1048 until 2026-12-23, when `tests/test_version_authority.py` gained two methods
over the grammar-and-release identity split owner decision G-1 records -- one pinning the bare
compatibility token to a single declaration site, one refusing any qualified `oaif.<kind>/` token that
reads it; it stood at 1044 until 2026-12-23, when `tests/test_artifact_classes.py` gained four methods
over the identity-token census recorded in `governance/authority-model.md` section 5; it stood at 1021
until the same day, when `tests/test_contract_crosswalk.py` added twelve methods over the per-contract
dialect4 mapping and `tests/test_review_census.py` added eleven over the published line-level census;
it stood at 1017 before the four `tests/test_normative_status.py` methods landed, and the older history
of the figure is kept in the clauses below rather than rewritten)
(the figure stood at 955 until owner decision F-6 of 2026-12-23 folded the collection's five
unittest suites into the discovery root, which added 48 defs and left the 14 source-study reference
fixture methods in collection/test_fixtures/; owner decisions F-2 and F-5 landed on the same
day and added the two more, one per declared-surface gate, then one more on 2026-12-23 when `tests/test_layout.py` gained the by-path import leg that the collection harness's invocation needed), counted by the same rule `tests/test_spec_claims.py` gates this sentence with -- the pattern `\\s*def\\s+(test_[A-Za-z0-9_]+)\\s*()`
applied per line, so a method-level definition counts and a mention inside a comment or a sample string
does not. Stated because the two figures differ: summing `grep -c "def test_" tests/test_*.py` over the
same 80 modules returns 1062 -- six of those lines are the phrase inside a docstring, comment or
failure message, in `tests/test_capability_matrix.py`, `tests/test_evidence_classes.py`,
`tests/test_spec_claims.py` and `tests/test_traceability.py` -- and 1048 is what `python -m unittest discover -s tests` printed at the settled verdict this
record carries (run 51324842402 at revision 3ad02586), which is the figure a hosted run reports.
It is quoted dated, not as this tree's count: the runner census and the definition census above
count the same rule at two different revisions, and a figure that decays is published against the
revision that measured it. Re-running the suite is what the remote consolidated verdict does, so
the figure moves with the suite instead of drifting from it. One more landed on 2026-12-23 for review
finding RC-098: `test_fi_cited_verdict_records_a_green_conclusion_in_its_ledger_row` in
`tests/test_freeze_integrity.py` refuses a freeze record whose cited verdict settled `failure`,
because the field is named for what last *settled* and every other assertion in that module holds
of a red run. A second landed the same day for RC-097: `tests/test_baseline.py` refuses a tracked
blob whose index side is CRLF while `.gitattributes` declares `eol=lf` -- forty such blobs were in
the collection, and no assertion read the attribute file before. A third landed the same day for RC-035: `test_layer_table_defines_every_layer_the_inventory_uses` in `tests/test_architecture_inventory.py` refuses an inventory row at a layer no table row defines, after the layers table was found to define four of the nine layers the inventory uses and to caption its L4 row with the command line, which the inventory assigns to L9. A fourth and fifth landed for RC-033: `tests/test_completion_register.py` refuses a shared vocabulary restated in two modules -- `FAMILY_DISPOSITIONS` and the family tuple were both duplicated between `oaif/register.py` and `oaif/semantics.py`, and `oaif/catalog.py` bound the bare name `NOT_ASSESSED` to a token no other module means by it -- because a restatement diverges silently the first time one half is edited. Two more landed for RC-110:
`tests/test_temp_hygiene.py` refuses a scratch-directory site in the shipped package whose creating
call has no paired removal in the same scope, and names the mechanism each of the two sites uses -- function-return
`shutil.rmtree` for the OpenSCENARIO exchange, an `atexit` hook for the Cap'n Proto compile, because
that schema's file IDs are cached for the process and an earlier removal would break a later call.
Neither pairing existed before: both directories leaked on every run of the native campaign. The gate
was falsified before it was trusted, by deleting each pairing in turn and watching both arms refuse.
Four more landed the same day for RC-086 and RC-087, in `tests/test_extension_generator.py`, because
no drift gate re-runs the authoring generator: importing it must leave extensions/ unchanged, the
standalone entry point must be what defers every write, the derived-refusal repair must re-publish
the register rather than write the register document over the record it just patched, and the
criteria pin's version must be bound from the release authority. The first of those four reads
modification times as well as bytes, because the generator is deterministic: a rebuild at import time
leaves identical content, so a census of digests alone reports a clean tree over a module that
republished every artifact while only meaning to look.
 Four more landed on 2026-12-23 with `tests/test_normative_status.py`, the classification gate over
`governance/normative-status.json`: it refuses a tracked path carrying no status row, a row naming a path the tree no
longer tracks, a record that no longer rebuilds from the derivation together with
`governance/relocation/normative-status-ledger-seed.csv` (the ledger the derivation consumes was an untracked working
file before that date, so no reader could reproduce the `basis` text), a row that records a review, and a regeneration
that loses the `OWNER DECISION G-3` annotation from the native family's basis (retargeted 2026-12-23 from the pending F-1 wording once owner decision G-3 answered that fork).
The last settled hosted verdicts on the lineage this tree descends from are the pair measured on
2026-12-20 at the landing revision `c6965405a964c31c2531bd214cc4fa578bf07a1a` (the merge of #283, which is where both `main` and
`pre-main` stood when that pair was read): the
`main` push,
[run 50570168931](https://github.com/zarc-labs/OAIF/actions/runs/50570168931), reports
`Ran 571 tests in 125.554s` followed by `OK`; the same-revision `pre-main` push,
[run 50567506561](https://github.com/zarc-labs/OAIF/actions/runs/50567506561), reports
`Ran 571 tests in 115.438s` followed by `OK`. Both settled `completed` with conclusion `success`,
each on CPython 3.12.16 and Node `v22.23.5`, and each figure is read from that job's own log. They
measure their own revision, not this one, which is why the freeze record keeps pointing at a
settled run rather than at a dispatched one: a run that has not concluded cannot verify the bytes
being pinned, and the next settled verdict is what a later snapshot may cite. The record this
section sits in cited `50634870685` as `last_settled_verdict_run` -- the settled `3.0.0` verdict
at `0efd636efe4adaa2799dbc3036db0096b6576fdc` (the merge of #308), whose row is in the ledger
below -- until the 4.0.0 migration re-pin of 2026-12-22 and the engineering-identifier re-pin that
followed it moved that citation to `51084604495` at
`18b0aedf71011e3960977990b67c4b274e286060`, the run the record now names and whose row is in the
ledger below; the wave-3 integration re-pin of 2026-12-20 had moved it from the earlier settled
`pre-main` verdict `50559998390` at `86a90c4e23d0191a651a1726c0ecb0ff4f37f0a4`, whose rows are
both in the ledger below; the earlier
pair at `9fedd057edb2d2a7e799dfa4d34f5c1c2d926434` (runs 50486247927 and 50486234170, each reporting
426 methods) was the last settled pair when this section was first written and is kept as a dated
sibling in that ledger rather than as a current claim.
The remaining work splits in two: 47 targets in the implementation backlog (no executable slice
yet) and 120 targets in the qualification backlog, because all 73 executable slices are
themselves unqualified reference exercises.

Every section below this one is a **dated historical campaign ledger**. Its figures are the
measurements taken at the revision and run named in each paragraph or table row; they are kept
as dated siblings of the snapshot above rather than rewritten, and a superseded count in one of
them is not an error in that record.

## Binding reference exercise campaign (expanded)

This subsection is an **authoring-campaign record**. The timings, tool identities and
pass counts below are cited from settled hosted CI runs where a hosted run exists for the
revision described, and from the checker author's own container otherwise; neither is
re-measured by an edit to this file, and the consolidated CI results are recorded separately
in "Recorded consolidated verification runs". Where a local tool version differs from the
version the CI job installs, both are named.

**Historical campaign record, dated 2026-12-19 at revision
`ad1c341323eaf854df4a1cf79b1de8c37c2505f1`** (whose settled `pre-main` and `main` verdicts are
runs 50462631142 and 50462880575 below, and whose published `status.json` in run 50462880557
recorded the same slice counts): the catalog then contained 103 representative technology
targets: 62 executable reference slices (15 wire, 8 restricted model, 39 native API/ABI)
and 41 planned/not-tested targets. It was not complete worldwide qualification.
The then-latest recorded expanded campaign ran **212 test methods with all passing**
(hosted CI on the `ubuntu-24.04` runner image: Python 3.12.16 and Node.js 22.23.5,
pinned additional SDK inputs as described below; 71.472 seconds of measured test time,
[run 50445910085](https://github.com/zarc-labs/OAIF/actions/runs/50445910085) — the
consolidated verdict for the push to `main` at `f580bfe86c128a6ed32ff7e4b8882227c4ff3ca1`,
whose same-revision `pre-main` verdict [run 50445628816](https://github.com/zarc-labs/OAIF/actions/runs/50445628816)
and whose Pages republish [run 50445910139](https://github.com/zarc-labs/OAIF/actions/runs/50445910139)
also settled `success`). The campaign immediately before it ran **211 test methods with all
passing** (72.541 seconds,
[run 50443649360](https://github.com/zarc-labs/OAIF/actions/runs/50443649360) at
`9010e0daac51e5dde79b184f0f91e932f5c32476`, whose same-revision `pre-main` verdict
[run 50443346924](https://github.com/zarc-labs/OAIF/actions/runs/50443346924) and whose Pages
republish [run 50443649357](https://github.com/zarc-labs/OAIF/actions/runs/50443649357) also
settled `success`). An earlier campaign ran **211 test methods with all
passing** (88.801 seconds,
[run 50442324586](https://github.com/zarc-labs/OAIF/actions/runs/50442324586) on the
pull-request merge ref of the derived-version repair, whose merge result is
`604c79d0ffca368a842f62b24a5a1dd2f1d7d646`), and before that **210 test methods with all passing** (79.541 seconds,
[run 50439560122](https://github.com/zarc-labs/OAIF/actions/runs/50439560122)). That count is
a historical record of the campaign at its own revision; the suite grows as slices are added,
and each consolidated run reports its own `Ran N tests` line, which is the authority for that
run. The AMQP 1.0 message-codec slice described below is the second expansion on top of that
base: it adds one test method, and the consolidated `pull_request` verdict for the branch
revision `3fa70fac17f3445ad7f14cda05be66bdbbaa8cf5`, [run 50444940285](https://github.com/zarc-labs/OAIF/actions/runs/50444940285),
settled `success` with **212 test methods** (`Ran 212 tests in 81.137s`, CPython 3.12.16,
Node `v22.23.5`). The later commits on that branch change only this governance record and
the freeze inventory entry for it. The merged revision
`f580bfe86c128a6ed32ff7e4b8882227c4ff3ca1` then settled its own verdicts, each `completed` with
conclusion `success`: **212 test methods** on the `pre-main` push
([run 50445628816](https://github.com/zarc-labs/OAIF/actions/runs/50445628816),
`Ran 212 tests in 75.934s`) and the same **212 test methods** on the fast-forwarded `main` push
([run 50445910085](https://github.com/zarc-labs/OAIF/actions/runs/50445910085),
`Ran 212 tests in 71.472s`); its Pages republish
[run 50445910139](https://github.com/zarc-labs/OAIF/actions/runs/50445910139) settled `success`
and the published `status.json` was re-read there.

The SOME/IP and EtherCAT message-model slices described below are the next expansion: they add
two slice test methods and one source gate, and the consolidated `pull_request` verdict for the
branch revision `b90527ef6637d1c42f688a2820fa33f9afa3e22a`,
[run 50448573033](https://github.com/zarc-labs/OAIF/actions/runs/50448573033), settled `success`
with **215 test methods** (`Ran 215 tests in 83.083s`, CPython 3.12.16, Node `v22.23.5`). That
run also proves the new `scapy==2.8.0` pin installs from PyPI on the runner. The verdict for the
merged revision is dispatched by the push to `pre-main` and is recorded in the table below once
it settles; no run is cited here as attesting a revision it did not execute.

The PTPv2, EtherNet/IP and PROFINET message-model slices are the following expansion. They add
three slice test methods and no new dependency: all three run on the `scapy==2.8.0` pin that the
preceding expansion introduced and that its settled verdict proved installs from PyPI on the
runner. The `pre-main` and `main` verdicts for the merged revision `47850ddb6e3698d4814ccdb61668b5a4a591a558`
are recorded in the table below, each `completed` with conclusion `success` at **215 test methods**,
and its Pages republish settled `success` with the published `status.json` re-read there. The
consolidated verdicts for the merge of this expansion settled green: the pull request and the
`pre-main` push each completed with conclusion `success` at **218 test methods**, the fast-forward
promotion to `main` at the same revision reported the same method count, and its Pages republish
settled `success` with the published `status.json` re-read there as `executable_slices: 60`,
`planned_not_tested: 43` and group counts `WIRE 15 / MODEL 8 / NATIVE 37`. Like the slices before it,
these three execute a pinned library's own encoder and dissector against one review observation;
they record what the pinned implementation actually does, including the divergences this campaign
measured and named in the catalog scope,
and they demonstrate no interoperability with a real camera, controller, master, adapter, switch
or grandmaster clock. `production_qualification`, `external_binding_qualification` and
`global_binding_completion` are unchanged by this expansion and remain `NOT_RUN` or `BLOCKED`.

The Bluetooth low-energy attribute-protocol slice is the next expansion. It adds one slice test
method and no new dependency: it runs on the same `scapy==2.8.0` pin whose settled verdicts proved
it installs from PyPI on the runner. The slice carries one observation through the pinned
attribute-layer message classes inside a host-controller acl frame on channel identifier 4, and
records what that implementation actually does rather than what the Bluetooth Core Specification
requires: it names the exact serialised form of the read request, read response, write request,
handle value notification, MTU exchange pair, blob read and error response, and of the
security-manager pairing request, and it records the measured divergences that a five-octet
attribute value round-trips with no width check against the attribute, that an empty attribute
value serialises into a frame which no longer dissects into a response, and that a thirteen-bit
connection handle is silently zeroed instead of refused. The consolidated verdicts for the merge of
this expansion settled green: the pull request and the `pre-main` push each completed with
conclusion `success` at **219 test methods**, the fast-forward promotion to `main` at the same
revision reported the same method count, and its Pages republish settled `success` with the
published `status.json` re-read there as `executable_slices: 61`, `planned_not_tested: 42` and group
counts `WIRE 15 / MODEL 8 / NATIVE 38`; no run is cited here as attesting a revision it did not
execute. Like the slices before
it, this one exercises a pinned library's own encoder and dissector against one review
observation; it establishes no link-layer connection, runs no pairing or key distribution, and
demonstrates no interoperability with a Bluetooth Qualification Listed stack, a radio, controller
firmware or a real peripheral. `production_qualification`, `external_binding_qualification` and
`global_binding_completion` are unchanged by this expansion and remain `NOT_RUN` or `BLOCKED`.

The ASAM ODX data-object-property slice is the next expansion, and it is the first in this campaign
to add a pin rather than to reuse one: `odxtools==11.8.0`, an MIT-licensed pure-python distribution
publishing a single `py3-none-any` wheel. The slice parses a minimal ODX 2.2 document that this
repository authors, in memory, through `Database.add_odx_xml_tree` and `Database.refresh`, binds one
request parameter to a 32-bit `A_UINT32` data object property both by short-name reference and by
absolute reference, encodes the observation and dissects the result back, and records what the
pinned implementation actually does: the default serialisation is most-significant-byte-first and
the byte-order attribute is confirmed to be the cause, two parameters bound to the same property at
byte positions 0 and 4 produce the reviewed eight-octet positional layout, a property narrower than
32 bits refuses an observation that does not fit while a wider one carries it behind leading zero
octets, a request blob longer than the field width silently discards the extra octet whereas a
shorter one is refused by name, a boolean observation is accepted and encoded as the integer one,
the model's encode failure derives from both its base error and Python's `Warning`, clearing the
model's module-level strict flag demotes the negative-value refusal from an error to a logged
warning so that these checks bind only while that flag is left enabled, and a loaded request
encodes only while the database that produced it stays referenced because the pinned model binds a
parameter to its property through a weak proxy. The consolidated verdicts for this expansion settled: pull request #236 at
`f2fd7be7a51e84f1297b12673163a77da51929f6` ran [run 50462383830](https://github.com/zarc-labs/OAIF/actions/runs/50462383830) reporting
**220 tests in 72.645 seconds**, the merge commit `ad1c341323eaf854df4a1cf79b1de8c37c2505f1` ran
[run 50462631142](https://github.com/zarc-labs/OAIF/actions/runs/50462631142) on `pre-main` reporting **220 tests in 75.729 seconds** and
[run 50462880575](https://github.com/zarc-labs/OAIF/actions/runs/50462880575) on `main` reporting **220 tests in 74.465 seconds**, each
`completed` with conclusion `success`, and the Pages publication
[run 50462880557](https://github.com/zarc-labs/OAIF/actions/runs/50462880557) at that revision publishes `executable_slices: 62` while
keeping `completion: BLOCKED` and `fully_qualified: 0`; no run is cited here as attesting a revision
it did not execute. The slice exercises a pinned library's own
encoder and dissector against a repository-authored document; it parses no vendor diagnostic
database, runs no ASAM conformance evaluation of a published ODX file, and demonstrates no
interoperability with a conformant authoring tool, an electronic control unit, a diagnostic session
or a vehicle link. `production_qualification`, `external_binding_qualification` and
`global_binding_completion` are unchanged by this expansion and remain `NOT_RUN` or `BLOCKED`.

The ASAM XCP command and CAN transport slice is the next expansion, and it is the second in this
campaign to add a pin: `pyxcp==0.31.0`, the master-side XCP model. Its PyPI metadata declares
`License: LGPLv3` under the OSI classifier for the GNU Lesser General Public License v3 or later,
and its wheel for the pinned Linux runner is an ABI-tagged `cp312-manylinux_2_28_x86_64` archive
carrying five compiled extensions rather than a pure-python one. It is therefore held in
`requirements-verification.txt` on the same test-only ground as the GPL-2.0 `scapy` entry above and
ships in no distributed artifact. The slice exercises the pinned model over its own command and
response tables: the ten reviewed command octets and the anomaly that `GET_VERSION` dissects as a
two-octet entry, the download request framed with the observation in its payload octets, the
acquisition-element structure whose encoding follows the supplied byte order and whose size is
refused without one, the ten-entry checksum algorithm table with its three byte adders, three word
adders and two crc-16 tables that never agree on this frame, the alias the module's public
checksum entry point actually is, the error path where an algorithm name the table does not hold
raises a formatting error instead of its intended message, the user-defined algorithm's refusal
without a configured master, request zero-padding at four and eight octet word sizes, the
seven-octet checksum response whose validator accepts its own built value and rejects one altered
afterwards while a plain mapping is rejected with the upstream misspelling pinned here, the four
mapped status octets and the unlisted zero octet that dissects as an unnamed number, the debug
read-modify-write response widths one, two, four and eight and the unlisted width three that
silently encodes to nothing, the CAN frame padding and data-length code mapping including lengths
beyond eight, the eleven- and twenty-nine-bit identifier forms and the out-of-range refusal, the
extended-identifier predicate that reads the flag bit rather than the magnitude, the derived filter
pair and the anomaly that a twenty-nine-bit identifier still receives the eleven-bit mask, and the
software filter's state machine through accept-all, filtering, reject-all, a bare integer, a bare
integer filter entry and an empty filter list. The consolidated verdict for this expansion is
dispatched by the push to `pre-main` and is recorded in the table below once it settles; no run is
cited here as attesting a revision it did not execute. The slice contacts no slave and opens no
link, so it evidences no XCP slave or electronic control unit, no ASAM A2L description, no
measurement or calibration session, no acquisition or stimulation timing, no TCP, UDP or CAN link
and no interoperability. `production_qualification`, `external_binding_qualification` and
`global_binding_completion` are unchanged by this expansion and remain `NOT_RUN` or `BLOCKED`.
GitHub Actions [run 50423821539](https://github.com/zarc-labs/OAIF/actions/runs/50423821539) on exact input revision `8fa0ffbf70929516c92861266d5f5f60a8729dfd` independently recorded a successful hosted CI run of **83 tests in 60.053 seconds**. The later dependency-update input revision `0ba23e3cd3ebc0c19d977a0f68136360b3fefd78` passed [run 50424937942](https://github.com/zarc-labs/OAIF/actions/runs/50424937942), **83 tests in 52.292 seconds**. The freeze revision `932cdee7d47ff94adbf844ca27daca90bb932a30` then passed [run 50425732087](https://github.com/zarc-labs/OAIF/actions/runs/50425732087) on the default branch with **87 tests in 60.707 seconds** and [run 50426015758](https://github.com/zarc-labs/OAIF/actions/runs/50426015758) on `pre-main` with **87 tests in 59.124 seconds**. The merged base of this change, `6e72b8bace246a6a2699219bb60d5803a1641aa8`, passed [run 50439560122](https://github.com/zarc-labs/OAIF/actions/runs/50439560122) with **210 tests in 79.541 seconds**. This one-slice change is made under the freeze change-control route and re-pins `governance/baseline-2.0.0.json`; CI must rerun on this revision. The new method took the consolidated campaign to **211 test methods** at the revision then under
review (the suite directory contained 211 `def test_` methods there, and that revision's `pre-main` run
50441309045 recorded in the table below reports `Ran 211 tests in 81.232s`). The consolidated verdict for the merged revision `7f8a8f6c1c0f5b8771669bcde989529844f79cf4` settled as `failure`: the version-authority gate `test_slice_module_constants_are_derived_not_redeclared` rejected the literal `"2.0.0"` that the review agent card re-declared instead of binding from the package authority. This repair derives that advertised version from `PROFILE_VERSION` instead; the failing runs are recorded below as evidence of the defect, not of the slice, and the verdict for this repair supersedes them. The derived-version repair was authored independently in PR #230, whose consolidated `pull_request` verdict [run 50442324586](https://github.com/zarc-labs/OAIF/actions/runs/50442324586) settled `success`, and it merged as `pre-main` at `604c79d0ffca368a842f62b24a5a1dd2f1d7d646`; the byte-identical `oaif/native.py` change (that module is tools/native.py as of owner decision G-3 on 2026-12-23) prepared alongside this record was therefore dropped in favour of the landed one. The Pages `status.json` published from that revision records `verification_verdict: NOT_EVALUATED_BY_THIS_RECORD` and keeps `completion: BLOCKED` with `fully_qualified: 0`, so the merge did not advertise a passing verdict or any qualification.

The previous 81-method campaign predates the two diagnostic-stack native slices and is
superseded by this record, as the 77-method and 70-method campaigns (the latter on
Python 3.12.16 and Node.js 24.24.0 in 58.250 seconds) were by earlier ones. The 83- and
87-method campaigns above predate the LIN descriptor and ReqIF document native slices,
the 158-method campaign predates the assurance evidence package the 176-method campaign predates the derived spec-claims prose gate the 183-method campaign predates the traceability package, the 205-method campaign predates the ASN.1 V2X message native slices, the 207-method campaign predates the J1939-21 transport native slice and the 209-method campaign predates the Agent2Agent JSON-RPC native slice.

- 750 bidirectional Python/Node data exchanges, 845 ordered same-member
  cross-binding value projections, known byte vectors, malformed inputs,
  pin/range/context refusal.
- Seven actual synthetic loopback exchanges: HTTP GET, CloudEvents HTTP POST,
  Modbus TCP fixed read, TCP fragmented frame, UDP datagram, WebSocket native
  peer, fixed CoAP GET.
- Eight exact restricted model projections with original target documents and
  checked-in exact plans: VSS, IFEX, DBC, WoT, AsyncAPI, OMG IDL, YANG and WIT.
  No native model compiler qualification.
- Six actual native API reference exercises: compiled C fixture; HDF5 native
  write/reopen/read, which binds the serial `libhdf5_serial` C symbols that the Ubuntu 24.04
  `libhdf5-dev` package provides (HDF5 1.10.10 in that archive at the time of writing,
  recorded per run); NumPy DLPack CPU borrowed view; Open MPI local two-rank typed
  exchange; MCP SDK memory transport resource reads; ONNX Runtime 1.21.0 CPU C API
  running a fixed uint32 Identity graph. Tool identities differ between the local
  campaign and the CI job and both are stated: the local campaign container used
  Open MPI 5.0.7, whereas the CI job uses the Ubuntu 24.04 `openmpi-bin` /
  `libopenmpi-dev` distribution packages (the 4.1.6 series at the time of writing, with
  the exact version recorded per run) — the exercise depends only on the Open MPI C ABI
  symbols, not on a 5.x feature. Locally MCP 1.29.0 was exercised; the CI job installs the
  `mcp==2.3.0` pin from `requirements-verification.txt`, raised for published advisories.
  Locally ONNX Runtime was reached through an existing native 1.21 library; the CI job uses
  the pinned `onnxruntime==1.32.0` wheel, which supplies the native library, and downloads
  the public v1.32.0 header, which is SHA-256 verified before compilation and is not shipped
  with OAIF. The header release and its digest are written once, in tools/native_pins.py (moved out of the package
  on 2026-12-23 under owner decision G-3), and
  the workflow fetches them from that record rather than restating a tag.
- Six additional native API/ABI profiles: Linux CAN FD, CAN XL and Ethernet offline native structures; FlatBuffers 25.2.10 official Python SDK with independent table layout check; Arrow 18.1.0 C Data Interface compiled fixture and Python consumer with ownership release; FMI 3.0.2 compiled header ABI Co-Simulation lifecycle and invalid-state/reference refusal. These are four new test methods, each exercising boundary values; the FMI example is not a complete FMU or XSD-validated document and no external simulator was run. Arrow and FMI headers are downloaded for the run from their authoritative pinned upstream tags and are SHA-256 verified by the workflow and again by the tests. The FlatBuffers exercise does **not** use a locally sourced SDK tree: tools/native.py imports the installed `flatbuffers` distribution and refuses any version other than 25.2.10, so it requires the `flatbuffers==25.2.10` wheel that `requirements-verification.txt` pins and that the CI job installs. No FlatBuffers source download is recorded here; the earlier statement that the SDK was sourced in an isolated test path rather than installed from a wheel was inaccurate for this suite and is corrected by this revision. External artifact sources are not added to the repository.
- Seven further native profiles now run through each technology's own pinned SDK rather than an OAIF-authored codec: Apache Parquet (pyarrow 26.0.1) one-row uint32 column written, reopened and read with logical-type, row-count and null refusal; ASAM MDF 4.10 (asammdf 8.8.35 with NumPy) one-sample uint32 channel appended, saved, reopened and read; GraphQL (graphql-core 3.3.2) execution of a document against a schema carrying an OAIF canonical-decimal uint32 scalar, refusing an out-of-domain variable — the core `Int` scalar is signed 32-bit and cannot carry the OAIF domain, which is why the profile needs a custom scalar; gRPC (grpcio and grpcio-tools 1.86.1) unary request/response through a service compiled at exercise time over an insecure loopback channel; Eclipse Zenoh (1.10.2) a single published key-expression sample taken by a declared subscriber with multicast scouting disabled; OMG DDS (CycloneDDS 11.1.1) one typed writer/reader sample on domain 0; OPC UA (asyncua 2.2.0) an in-process server and client over `opc.tcp` loopback writing and reading one namespaced variable in both directions. These are seven new test methods in tests/test_native_stack_bindings.py with no skips: the four loopback middleware slices exchange the boundary values 0 and 4294967295, the three file/scalar slices additionally exchange 1 and 305419896 and refuse out-of-domain input. None of them exercises a broker cluster, router, discovery across hosts, TLS or a security policy, QoS variation, subscriptions, schema registries, evolution, real vehicle buses or supplier implementations, and every endpoint is bound to `127.0.0.1` on an ephemeral port.
- Four further native profiles now run through a second batch of pinned SDKs rather than an OAIF-authored codec: Cap'n Proto (pycapnp 2.3.0) compiling the review schema with the library's own bundled compiler and writing one uint32 field in both canonical and packed framing, read back through each path, with the library's own refusal of a value beyond uint32; QUIC (aioquic 1.9.3) one DATAGRAM frame each way over a real IPv4 loopback connection with ALPN `oaif-review`, the client validating the peer against a single-use self-signed review certificate issued for `127.0.0.1` at exercise time, plus the stack's own refusal of an over-capacity datagram; OCPP 2.0.1-J (ocpp 2.2.0) a `DataTransfer` call and result over a local WebSocket validated by the OCPP 2.0.1 JSON schemas shipped by that library, which refuses a call missing `vendorId`; CANopen (canopen 2.4.1 over a python-can 4.6.1 virtual bus) one unsigned32 object uploaded and downloaded between a master and a slave holding independent object dictionaries. These are four new test methods in tests/test_native_stack_bindings.py with no skips: the Cap'n Proto slice exchanges all four boundary values and refuses out-of-domain input, the three exchange slices use 0 and 4294967295. None of them exercises Cap'n Proto capabilities, services or schema evolution; QUIC streams, HTTP/3, connection migration or public certificate-chain trust; the OCPP charge-point state machine, transactions or transport security profiles; or CANopen PDO, EMCY, NMT heartbeats, electronic data store or physical bus timing. The review certificate and private key are generated for the exercise and discarded with it.
- Two further native profiles now run through the pinned automotive-diagnostic stacks rather than an OAIF-authored codec: ISO 14229 UDS (udsoncan 1.26.1) reads and writes one data identifier as a four-byte big-endian record over the pinned can-isotp 2.0.7 transport layer on a python-can 4.6.1 virtual bus, and the same UDS services then travel inside ISO 13400 DoIP (doipclient 1.3.0) messages over loopback TCP after routing activation and the diagnostic-message positive acknowledgement. The pinned library builds and parses the request and response framing on both sides of every exchange, refuses an unimplemented service with negative response code 0x11 and refuses a data identifier beyond 16 bits. These are two new test methods in tests/test_native_stack_bindings.py with no skips, each exchanging the boundary values 0 and 4294967295. The vehicle-side responder is authored for this review and implements only those two services on one identifier, so no session transition, security access, routine control, data transfer, timing-parameter access, vehicle announcement, TLS secure onboarding, multi-ECU addressing, real ECU or authorized diagnostic test bench is exercised.
- Two further native profiles now run through their own pinned document libraries rather than an OAIF-authored codec: ldfparser 0.26.0 parses a LIN 2.2 descriptor authored for this review and its bitstream frame codec encodes and decodes the observation as one 32-bit array signal, with the parsed protocol version, baud rate, frame identity, signal binding between the master and the slave and the 20 ms schedule entry all read back from the parsed network, and with the codec refusing a byte outside 0 to 255, a negative byte and a short signal list; pyreqif 0.9 serializes a ReqIF document that carries the canonical decimal text of the observation as an embedded attribute value, and the same bytes are re-parsed by the pinned reader, which the record confirms is byte-identical when written a second time. These are two new test methods in tests/test_native_stack_bindings.py with no skips, each exchanging 0, 1, 305419896 and 4294967295. Neither library is a conformant implementation of the whole technology: the LIN slice exercises no transceiver, bus timing, frame checksum, diagnostic service or master scheduler, and the ReqIF slice validates nothing against the OMG schema, exposes no integer datatype writer and exercises no hierarchy, relations or tool interchange.
- Two further native profiles now run through the pinned ASN.1 compiler rather than an OAIF-authored codec: an abbreviated ETSI ITS cooperative-awareness message carries the observation as its station identifier beside a cause code, an optional sub-cause code and a two-point path, and an abbreviated SAE J2735 basic safety message carries it as the station identifier of a message CHOICE alternative beside a 22-bit route identifier and a two-point path. Each is encoded and decoded under both unpacked and basic encoding rules, the UPER framing is pinned as a byte vector for 0, 1, 305419896 and 4294967295 (22 bytes for the CAM, 17 for the BSM), a BER decoder refuses UPER framing, a truncated buffer is refused and the ETSI ITS compiler refuses a negative station identifier. These are two new test methods in tests/test_native_stack_bindings.py with no skips, each exchanging 0, 1, 305419896 and 4294967295. Neither slice is V2X conformance: the grammars are authored for this review rather than the rights-held standard modules, no facility application, position or time container, security envelope, channel model, radio or peer stack is exercised, the compiler does not enforce the upper bound of a constrained integer, and a BER buffer decoded as UPER yields a different value rather than an error, so the framing must be agreed out of band.
- One further native profile now drives a real pinned protocol stack rather than an OAIF-authored codec: two in-process SAE J1939 controller applications, brought up through the pinned can-j1939 2.0.12 data-link layer over python-can's in-process virtual network, exchange one proprietary broadcast PGN whose payload begins with the four big-endian bytes of the observation. The four-byte payload occupies exactly one 29-bit extended CAN frame with identifier 0x18FE0010, while nine- and forty-byte payloads are segmented by the pinned stack into one TP.CM broadcast frame (0x18ECFF10) followed by two or six eight-byte TP.DT frames (0x1CEBFF10), which the peer stack reassembles byte-for-byte and reports once; the exchange repeats identically three times, a subscriber registered with an unrelated destination filter still receives the broadcast because the stack treats the PDU as global, the reassembled notification carries the transport priority 7 rather than the requested priority 6, and a two-thousand-byte payload is refused before any frame reaches the network. This is one new test method in tests/test_native_stack_bindings.py with no skips, exchanging 0 and 4294967295. It is not J1939 conformance: the peer pair runs inside one process on a virtual bus with no baud rate, cable length, transceiver, noise or hardware, the bypassed address claim means no J1939-81 name or address traffic is exchanged at all, no SPN layout, scaling or diagnostic message is decoded, destination filtering is not enforced for broadcast PDUs, and the point-to-point RTS/CTS transport path with its end-of-message acknowledgement is not exercised.
- One further native profile now drives a real pinned agent-protocol stack rather than an OAIF-authored codec: the pinned a2a-sdk 1.4.1 both serves and consumes one Agent2Agent exchange inside a single process, with the server route set built from the SDK's own JSON-RPC dispatcher and in-memory task store and the client built from the SDK's own client factory, connected by Starlette's in-process ASGI transport so no socket is ever opened. The observation travels as A2A text content; the recorded outbound frame is a JSON-RPC 2.0 `SendMessage` request addressed to the RPC path on the reserved `.invalid` host from the agent card, the agent publishes a submitted task, moves it through working to `completed`, and the returned artifact carries the observation byte-for-byte; `tasks/get` for the same identifier reports the same completed state and artifact, and a second exchange yields a distinct task identifier with the identical artifact. The pinned stack also refuses four things that a hand-written codec would not: an unknown JSON-RPC method returns error code -32601, a truncated JSON-RPC body returns -32700, a message carrying no parts is rejected as invalid parameters, and a client configured for a transport binding the agent card does not advertise fails before any request is sent. This is one new test method in tests/test_native_stack_bindings.py with no skips, exchanging 0 and 4294967295. It is not Agent2Agent conformance: both ends are the same pinned SDK in one process, so no independent implementation, HTTP socket, TLS, authentication, extended agent card, cryptographic card signature, streaming response or task subscription, push notification, gRPC transport, protocol extension, multi-turn history, interruption, concurrent modification or durable task store is exercised, and the observation travels as opaque text rather than typed structured data.
- One further native profile now runs through the pinned AMQP 1.0 message codec rather than an OAIF-authored codec: uamqp 1.6.11 encodes one observation into an AMQP 1.0 message whose body is a Data section holding the review member name beside the integer, with the profile identity carried in the message's own application-properties section, and the same library dissects those bytes again. The recorded facts are the section descriptor `0x00 0x53 0x74` opening the encoded buffer, the body and application-properties roundtrip, a second Data section travelling in the same message, an `AmqpValue` body under descriptor `0x00 0x53 0x77` returning the integer as a bare value, byte-identical output when the same message is encoded twice, an encoded length that grows with the width of the encoded integer, and the codec's own refusal of an empty buffer, a sixteen-byte garbage buffer and a plain dictionary header. This is one new test method in tests/test_native_stack_bindings.py with no skips, exchanging 0 and 4294967295 and refusing 4294967296. It is not AMQP 1.0 conformance: the slice never opens a TCP socket and exercises no connection open, attach, flow, transfer, disposition or settlement frame, no broker, node topology, TLS, SASL, session, link, queue, subscription, durability, message annotation, footer, delivery count or priority, so only the message-section layer of the OASIS Advanced Message Queuing Protocol (AMQP) Version 1.0 wire format is demonstrated. `amqp` 5.4.2 was screened as an alternative and rejected because that distribution implements AMQP 0-9-1, not the AMQP 1.0 the catalog row names.
- Two further native profiles now run through the pinned automotive message models in scapy 2.8.0 rather than an OAIF-authored codec: the SOME/IP slice builds a request whose four-byte payload carries the big-endian observation and dissects it again, checking the reviewed service and method identifier pair, the length field that covers the eight-byte tail plus the payload, the client and session identifiers, the protocol and interface versions, the message type and return code, byte-identical re-encoding, the sixteen-byte header-only vector `00000000000000080000000101010000`, the four-byte conditional offset block a non-zero message type adds, the sixteen-byte service-discovery entry vector `010000001234000101ffffff00000000`, and the refusal of an over-width service identifier, session identifier, protocol version, interface version, message type and return code together with a buffer shorter than the header; the EtherCAT slice encodes one logical-read datagram carrying the same four bytes and checks its command byte, index, little-endian 32-bit address, length field, working counter and full recovered field tuple, adds the logical-write, logical-read-write and physical-read encodings, wraps the datagram in the Ethernet II frame under ethertype 0x88A4 with the datagram list header covering sixteen bytes and two chained datagrams covering thirty-two, and checks the empty and full datagram sizes and the refusal of an over-width address, data byte, index, interrupt request and working counter, of a datagram list header with no Ethernet layer and of a datagram truncated inside its declared length. These are two new test methods in tests/test_native_stack_bindings.py with no skips, each exchanging 0 and 4294967295 and refusing 4294967296. Neither is protocol conformance: the SOME/IP slice opens no socket and exercises no service offer, find, subscribe or event notification, no interface serialization, no routing manager and no transport binding, and the EtherCAT slice opens no interface and exercises no master or slave, process-data mapping, distributed clock, FMMU or ESC configuration, cycle timing, frame circulation or hardware. Scapy is GPL-2.0 licensed; it is pinned only in requirements-verification.txt, is imported inside the two slice functions and never at module scope, and no OAIF artifact is distributed with or linked against it.
- Three evidence-intake tests generate and assess blocked templates for all 103 targets, verify actual local synthetic files by hash and size, refuse stale catalog and tampered files, and preserve the independent approval gate even for a fully populated report.
- Two portable review-payload tests verify structured values, small tensors and precision-sensitive numeric values via Python/Node JSON parsing, exact contract pin, canonical bytes and malformed input refusal. These do not imply native transport, device or application-level conformance.
- The previous local supplemental MessagePack 1.2.4 library check passed 50
  bidirectional sample exchanges using the same uint32 scope; this optional
  oracle is not a mandatory CI dependency and was not counted in any campaign.
- All entries' status, evidence category and executable registry match. The
  target-specific residual work is available in two explicit partitions from
  binding-catalog --remaining: `implementation_backlog` for the planned targets and
  `qualification_backlog` for every catalog entry still awaiting qualification, which includes
  each executable slice.

The separate-language peers are maintained in this same project. Native API
exercises use actual available libraries within narrow scopes; neither is an
independent organizational review or complete native protocol/vendor/hardware
qualification. Real vehicle buses and accelerators were not tested. No catalog
entry is fully qualified. The strict completion command
(`python -m oaif binding-catalog --require-complete`) exits 2 and reports
`completion: BLOCKED`, without claiming release readiness. Hosted CI on the recorded input
revisions successfully provisioned the configured native prerequisites and executed the
suite; the runs are listed below and that statement covers those runs only. It does not
satisfy target qualification for any catalog entry, and it is not a claim about a checkout
that does not provision the same prerequisites. Full native protocol, device, timing,
behavior, safety/security, rights and independent approvals remain NOT RUN.

## Recorded consolidated verification runs

Every row below is a GitHub Actions run of the job
`Required consolidated verification verdict`; nothing in this section was produced by a
local run. An in-flight run is recorded as dispatched and is not evidence of anything until
it settles.

| Run | Revision | Trigger | Outcome recorded here |
| --- | --- | --- | --- |
| [50423821539](https://github.com/zarc-labs/OAIF/actions/runs/50423821539) | `8fa0ffbf70929516c92861266d5f5f60a8729dfd` | push to `main` | completed, conclusion `success`; job log reports 83 tests |
| [50424937942](https://github.com/zarc-labs/OAIF/actions/runs/50424937942) | `0ba23e3cd3ebc0c19d977a0f68136360b3fefd78` | push to `main` | completed, conclusion `success`; job log reports `Ran 83 tests in 52.292s`, `OK`, CPython 3.12.16, Node `v22.23.5`, `mpirun (Open MPI) 4.1.6` |
| [50425732087](https://github.com/zarc-labs/OAIF/actions/runs/50425732087) | `932cdee7d47ff94adbf844ca27daca90bb932a30` | push to `main` | completed, conclusion `success`; job `Required consolidated verification verdict` (155586703334) log reports `Ran 87 tests in 60.707s` followed by `OK`. Recorded 2026-12-20; [design-freeze.md](design-freeze.md) named this run before this ledger did |
| [50426015758](https://github.com/zarc-labs/OAIF/actions/runs/50426015758) | `932cdee7d47ff94adbf844ca27daca90bb932a30` | push to `pre-main` | completed, conclusion `success`; job `Required consolidated verification verdict` (155587663650) log reports `Ran 87 tests in 59.124s` followed by `OK`. Recorded 2026-12-20; [design-freeze.md](design-freeze.md) named both runs of this revision before this ledger did |
| [50428520058](https://github.com/zarc-labs/OAIF/actions/runs/50428520058) | `50a202412b31791ecbf24b37971e425f9de465ce` | push to `pre-main` | completed, conclusion `success`; job `Required consolidated verification verdict` (155595935205) log reports `Ran 158 tests in 62.208s` followed by `OK`. Recorded 2026-12-20; [design-freeze.md](design-freeze.md) named this run before this ledger did, and no `main` push of this revision is recorded here |
| [50432398814](https://github.com/zarc-labs/OAIF/actions/runs/50432398814) | `a6baa63647535c7dfe6986216a8b746963253cad` | push to `pre-main` | completed, conclusion `success`; job log reports `Ran 176 tests in 69.030s`, `OK`, CPython 3.12.16, Node `v22.23.5` |
| [50433326353](https://github.com/zarc-labs/OAIF/actions/runs/50433326353) | `711aa5efeac5fb12594b1fc7866410d7ef9a03da` | push to `pre-main` | completed, conclusion `success`; job log reports `Ran 183 tests in 61.455s`, `OK`, CPython 3.12.16, Node `v22.23.5` |
| [50434999172](https://github.com/zarc-labs/OAIF/actions/runs/50434999172) | `19bc8a52847cee428c30a2029c249f405f07a810` | push to `pre-main` | completed, conclusion `success`; job log reports `Ran 205 tests in 71.486s`, `OK`, CPython 3.12.16, Node `v22.23.5` |
| [50437848213](https://github.com/zarc-labs/OAIF/actions/runs/50437848213) | `beff1eed362a4e069cb304caf077cb6dc6f8745f` | push to `pre-main` | completed, conclusion `success`; job log reports `Ran 207 tests in 65.208s`, `OK`, CPython 3.12.16, Node `v22.23.5` |
| [50438604183](https://github.com/zarc-labs/OAIF/actions/runs/50438604183) | `91ee66a34aff93a8c37b2c6ec41d7387bf01b736` | push to `pre-main` | completed, conclusion `success`; job log reports `Ran 209 tests in 62.445s`, `OK`, CPython 3.12.16, Node `v22.23.5` |
| [50439560122](https://github.com/zarc-labs/OAIF/actions/runs/50439560122) | `6e72b8bace246a6a2699219bb60d5803a1641aa8` | push to `pre-main` | completed, conclusion `success`; job log reports `Ran 210 tests in 79.541s`, `OK`, CPython 3.12.16, Node `v22.23.5` |
| [50441309045](https://github.com/zarc-labs/OAIF/actions/runs/50441309045) | `7f8a8f6c1c0f5b8771669bcde989529844f79cf4` | push to `pre-main` | completed, conclusion `failure`; job log reports `Ran 211 tests in 81.232s`, `FAILED (failures=1)` with the single red `test_version_authority.VersionAuthority.test_slice_module_constants_are_derived_not_redeclared` at `tests/test_version_authority.py:220`; CPython 3.12.16, Node `v22.23.5`. The `main` push of this same revision, [run 50441543464](https://github.com/zarc-labs/OAIF/actions/runs/50441543464), is likewise `completed` with conclusion `failure` |
| [50442324586](https://github.com/zarc-labs/OAIF/actions/runs/50442324586) | `f4a34d94a799dea20e4d61a3efeaa12932765b30` | pull request #230 (the derived-version repair) | completed, conclusion `success`; the job log reports `Ran 211 tests in 88.801s` followed by `OK`; CPython 3.12.16, Node `v22.23.5` |
| [50443346924](https://github.com/zarc-labs/OAIF/actions/runs/50443346924) | `9010e0daac51e5dde79b184f0f91e932f5c32476` | push to `pre-main` (merge of #231) | completed, conclusion `success`; job log reports `Ran 211 tests in 97.346s`, `OK`, CPython 3.12.16, Node `v22.23.5` |
| [50443649360](https://github.com/zarc-labs/OAIF/actions/runs/50443649360) | `9010e0daac51e5dde79b184f0f91e932f5c32476` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; job log reports `Ran 211 tests in 72.541s`, `OK`, CPython 3.12.16, Node `v22.23.5` |
| [50443649357](https://github.com/zarc-labs/OAIF/actions/runs/50443649357) | `9010e0daac51e5dde79b184f0f91e932f5c32476` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; the published `status.json` was re-read at this revision and reports `verification_verdict: NOT_EVALUATED_BY_THIS_RECORD`, `completion: BLOCKED` and `fully_qualified: 0` |
| [50444940285](https://github.com/zarc-labs/OAIF/actions/runs/50444940285) | `3fa70fac17f3445ad7f14cda05be66bdbbaa8cf5` | pull request #232 (the AMQP 1.0 native slice) | completed, conclusion `success`; the single gating job `Required consolidated verification verdict` reports `Ran 212 tests in 81.137s` followed by `OK`; CPython 3.12.16, Node `v22.23.5` |
| [50445628816](https://github.com/zarc-labs/OAIF/actions/runs/50445628816) | `f580bfe86c128a6ed32ff7e4b8882227c4ff3ca1` | push to `pre-main` (merge of #232) | completed, conclusion `success`; job log reports `Ran 212 tests in 75.934s`, `OK`, CPython 3.12.16, Node `v22.23.5` |
| [50445910085](https://github.com/zarc-labs/OAIF/actions/runs/50445910085) | `f580bfe86c128a6ed32ff7e4b8882227c4ff3ca1` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; job log reports `Ran 212 tests in 71.472s`, `OK`, CPython 3.12.16, Node `v22.23.5` |
| [50445910139](https://github.com/zarc-labs/OAIF/actions/runs/50445910139) | `f580bfe86c128a6ed32ff7e4b8882227c4ff3ca1` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; the published `status.json` was re-read at this revision and reports `executable_slices: 55`, `planned_not_tested: 48`, `verification_verdict: NOT_EVALUATED_BY_THIS_RECORD`, `completion: BLOCKED` and `fully_qualified: 0` |
| [50448573033](https://github.com/zarc-labs/OAIF/actions/runs/50448573033) | `b90527ef6637d1c42f688a2820fa33f9afa3e22a` | pull request #233 (the SOME/IP and EtherCAT message-model native slices) | completed, conclusion `success`; the single gating job `Required consolidated verification verdict` reports `Ran 215 tests in 83.083s` followed by `OK`; CPython 3.12.16, Node `v22.23.5` |
| [50449721530](https://github.com/zarc-labs/OAIF/actions/runs/50449721530) | `47850ddb6e3698d4814ccdb61668b5a4a591a558` | push to `pre-main` (merge of #233) | completed, conclusion `success`; job log reports `Ran 215 tests in 72.402s`, `OK`, CPython 3.12.16, Node `v22.23.5` |
| [50450015485](https://github.com/zarc-labs/OAIF/actions/runs/50450015485) | `47850ddb6e3698d4814ccdb61668b5a4a591a558` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; job log reports `Ran 215 tests in 70.450s`, `OK`, CPython 3.12.16, Node `v22.23.5` |
| [50450015556](https://github.com/zarc-labs/OAIF/actions/runs/50450015556) | `47850ddb6e3698d4814ccdb61668b5a4a591a558` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; the published `status.json` was re-read at this revision and reports `executable_slices: 57`, `planned_not_tested: 46`, group counts `WIRE 15 / MODEL 8 / NATIVE 34`, `completion: BLOCKED` and `fully_qualified: 0` |
| [50453912776](https://github.com/zarc-labs/OAIF/actions/runs/50453912776) | `a910f5a2cc9edff70f7942654d4b1d2307d6318b` | pull request #234 (the PTPv2, EtherNet/IP and PROFINET message-model native slices) | completed, conclusion `success`; the single gating job reports `Ran 218 tests in 72.145s`, `OK` |
| [50454285418](https://github.com/zarc-labs/OAIF/actions/runs/50454285418) | `33e3f914635b1c302857a8ac314dee01f78dc2b1` | push to `pre-main` (the merge commit of the same expansion) | completed, conclusion `success`; the single gating job reports `Ran 218 tests in 70.807s`, `OK` |
| [50454566015](https://github.com/zarc-labs/OAIF/actions/runs/50454566015) | `33e3f914635b1c302857a8ac314dee01f78dc2b1` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; job log reports `Ran 218 tests in 72.215s`, `OK`, CPython 3.12.16, Node `v22.23.5`, Open MPI 4.1.6-7ubuntu2, libhdf5-dev 1.10.10+repack-3.1ubuntu4 |
| [50454566026](https://github.com/zarc-labs/OAIF/actions/runs/50454566026) | `33e3f914635b1c302857a8ac314dee01f78dc2b1` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; the published `status.json` was re-read at this revision and reports `executable_slices: 60`, `planned_not_tested: 43`, group counts `WIRE 15 / MODEL 8 / NATIVE 37`, `completion: BLOCKED` and `fully_qualified: 0` |
| [50458002423](https://github.com/zarc-labs/OAIF/actions/runs/50458002423) | `43847c463190e7ca82161b8c1addb7ccf0d35f28` | pull request #235 (the Bluetooth low-energy attribute-protocol and security-manager slice) | completed, conclusion `success`; the single gating job reports `Ran 219 tests in 64.623s`, `OK` |
| [50458386159](https://github.com/zarc-labs/OAIF/actions/runs/50458386159) | `3b8133000420bf3665e4ba626040215cfb13c7b9` | push to `pre-main` (the merge commit of the same expansion) | completed, conclusion `success`; the single gating job reports `Ran 219 tests in 80.787s`, `OK` |
| [50461615569](https://github.com/zarc-labs/OAIF/actions/runs/50461615569) | `3b8133000420bf3665e4ba626040215cfb13c7b9` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the job log reports `Ran 219 tests in 88.782s`, `OK`, CPython 3.12.16, Node `v22.23.5`, Open MPI 4.1.6-7ubuntu2, libhdf5-dev 1.10.10+repack-3.1ubuntu4 |
| [50461615444](https://github.com/zarc-labs/OAIF/actions/runs/50461615444) | `3b8133000420bf3665e4ba626040215cfb13c7b9` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; the published `status.json` was re-read at this revision and reports `executable_slices: 61`, `planned_not_tested: 42`, group counts `WIRE 15 / MODEL 8 / NATIVE 38`, `completion: BLOCKED` and `fully_qualified: 0` |
| [50462383830](https://github.com/zarc-labs/OAIF/actions/runs/50462383830) | `f2fd7be7a51e84f1297b12673163a77da51929f6` | pull request #236 (`feat/oaif-2-0-0-wave3h`, the ASAM ODX native slice) | completed, conclusion `success`; the single gating job reports `Ran 220 tests in 72.645s` followed by `OK`; the toolchain identity step reports Python `3.12.16`, Node.js `v22.23.5`, the C compiler `13.3.0-6ubuntu2~24.04.1`, Open MPI `4.1.6`, `build-essential` `12.10ubuntu1`, `libhdf5-dev` `1.10.10+repack-3.1ubuntu4`, `libopenmpi-dev` `4.1.6-7ubuntu2` and `openmpi-bin` `4.1.6-7ubuntu2` |
| [50462631142](https://github.com/zarc-labs/OAIF/actions/runs/50462631142) | `ad1c341323eaf854df4a1cf79b1de8c37c2505f1` | push to `pre-main` (the merge commit of #236) | completed, conclusion `success`; the single gating job reports `Ran 220 tests in 75.729s` followed by `OK`; the toolchain identity step reports the same eight values as the preceding row |
| [50462880575](https://github.com/zarc-labs/OAIF/actions/runs/50462880575) | `ad1c341323eaf854df4a1cf79b1de8c37c2505f1` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job reports `Ran 220 tests in 74.465s` followed by `OK`; the toolchain identity step reports the same eight values as the preceding row |
| [50462880557](https://github.com/zarc-labs/OAIF/actions/runs/50462880557) | `ad1c341323eaf854df4a1cf79b1de8c37c2505f1` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; the published `status.json` was re-read at this revision and reports `executable_slices: 62`, `planned_not_tested: 41` and `catalog_entries: 103` in its bindings section, a published surface of `file_count: 42` over 401241 bytes, the profile group counts `WIRE 15 / MODEL 8 / NATIVE 39` with `odx_dop_u32` present in the native group, `completion: BLOCKED`, `fully_qualified: 0` and `release_authorization: NOT_GRANTED`; this record publishes no approval of any kind |
| [50469899095](https://github.com/zarc-labs/OAIF/actions/runs/50469899095) | `e75da773d34d5202db4287450a7535d0ed1d04c2` | pull request #248 (`feat/oaif-200-central-repairs`: the `interop` pin deduplication, the README CLI-inventory pointer and the `requirements.md` end-of-line normalization) | completed, conclusion `success`; the single gating job reports `Ran 386 tests in 78.078s` followed by `OK`, CPython 3.12.16 |
| [50469910805](https://github.com/zarc-labs/OAIF/actions/runs/50469910805) | `3638f2521bcd6cca6064359138c20a99efd5fb7e` | pull request #247 (`feat/oaif-2-0-0-wave3i`, the ASAM XCP measurement and calibration slice) | completed, conclusion `success`; the single gating job reports `Ran 387 tests in 80.819s` followed by `OK`, CPython 3.12.16 |
| [50470221713](https://github.com/zarc-labs/OAIF/actions/runs/50470221713) | `56b6e8618005fdf382a11776f64a28d3faa6b291` | push to `pre-main` (the merge commit of #248) | completed, conclusion `success`; the single gating job reports `Ran 386 tests in 106.037s` followed by `OK`, CPython 3.12.16 |
| [50470699282](https://github.com/zarc-labs/OAIF/actions/runs/50470699282) | `e817861d088fba23cd3d225ad5cf9618acb44913` | push to `pre-main` (the merge commit of #247) | completed, conclusion `success`; the single gating job reports `Ran 387 tests in 80.700s` followed by `OK`, CPython 3.12.16. This is the settled run the preceding freeze record cites as `last_settled_verdict_run`. The fast-forward promotion of the same revision to `main` is a separate run, [50470963357](https://github.com/zarc-labs/OAIF/actions/runs/50470963357), recorded in the next row; one run carries one trigger. |
| [50470963357](https://github.com/zarc-labs/OAIF/actions/runs/50470963357) | `e817861d088fba23cd3d225ad5cf9618acb44913` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job reports `Ran 387 tests in 90.259s` followed by `OK`, measured from that run's own job log on 2026-12-19. |
| [50471240697](https://github.com/zarc-labs/OAIF/actions/runs/50471240697) | `64e9b7819b2a2cf7cf626b20494d5f441a687d76` | pull request #249 (`feat/oaif-200-wire-final`, the exact single-member wire plan slice) | completed, conclusion `success`; the single gating job reports `Ran 408 tests in 101.927s` followed by `OK`, CPython 3.12.16 |
| [50471597974](https://github.com/zarc-labs/OAIF/actions/runs/50471597974) | `da2ad0d93604974a5d5b91ff4778c59c48a008c7` | push to `pre-main` (the merge commit of #249) | completed, conclusion `success`; the single gating job reports `Ran 408 tests in 75.828s` followed by `OK`, CPython 3.12.16 |
| [50479716678](https://github.com/zarc-labs/OAIF/actions/runs/50479716678) | `eb13d1b58255692efd59f9bc05216fd3713722ec` | push to `pre-main` (the merge commit of #253) | completed, conclusion `success`; the single gating job reports `Ran 426 tests in 88.033s` followed by `OK`, measured from that run's own job log on 2026-12-19. |
| [50479745799](https://github.com/zarc-labs/OAIF/actions/runs/50479745799) | `eb13d1b58255692efd59f9bc05216fd3713722ec` | push to `main` (the merge commit of #253) | completed, conclusion `success`; job `155758999904` reports `Ran 426 tests in 87.451s` followed by `OK`. This is the settled run the freeze record cites as `last_settled_verdict_run` after the Dependabot restoration, measured from that job's own log. The `pre-main` push of the same revision is the separate run in the row above; one run carries one trigger. |
| [50486234170](https://github.com/zarc-labs/OAIF/actions/runs/50486234170) | `9fedd057edb2d2a7e799dfa4d34f5c1c2d926434` | push to `pre-main` (the merge commit of #261, the freeze re-pin for the CONTRIBUTING procedure row) | completed, conclusion `success`; the single gating job reports `Ran 426 tests in 88.206s` followed by `OK`, measured from that run's own job log on 2026-12-19. |
| [50486247927](https://github.com/zarc-labs/OAIF/actions/runs/50486247927) | `9fedd057edb2d2a7e799dfa4d34f5c1c2d926434` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job reports `Ran 426 tests in 84.253s` followed by `OK`, CPython 3.12.16, measured from that job's own log. This was the pinned `main` verdict the "Current derived snapshot" section cited at the revision it named when that section was written on 2026-12-19; the snapshot now names the settled pair at `c6965405a964c31c2531bd214cc4fa578bf07a1a` and keeps this pair as a dated sibling. |
| [50519126537](https://github.com/zarc-labs/OAIF/actions/runs/50519126537) | `ea7f1123dbc5cd55e59a1c56c21a2c737c4767a2` | pull request #263 (`fix/oaif-200-review-remediation-2026-12-19`, the review-remediation head) | completed, conclusion `success`; the single gating job `155880285971` reports `Ran 501 tests in 93.895s` followed by `OK` on CPython 3.12.16 with Node v22.23.5, measured from that job's own log. |
| [50521179948](https://github.com/zarc-labs/OAIF/actions/runs/50521179948) | `b1d721e348dc8dc9dfbd6c7882aa7d2bedc3ef2e` | push to `pre-main` (the merge commit of #263, the review remediation landing) | completed, conclusion `success`; the single gating job `155886678053` reports `Ran 503 tests in 107.350s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. |
| [50521253871](https://github.com/zarc-labs/OAIF/actions/runs/50521253871) | `b1d721e348dc8dc9dfbd6c7882aa7d2bedc3ef2e` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job `155886900190` reports `Ran 503 tests in 138.348s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. The freeze record on the freeze-hardening branch cites this run as `last_settled_verdict_run`; the present-tense attributions in the rows above were true of the record at their own revisions. The `pre-main` push of the same revision is the separate run in the row above; one run carries one trigger. |
| [50521253778](https://github.com/zarc-labs/OAIF/actions/runs/50521253778) | `b1d721e348dc8dc9dfbd6c7882aa7d2bedc3ef2e` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; the published `status.json` was re-read from the live site on 2026-12-19 and reports a published surface of `file_count: 114` over 1495988 bytes with `catalog_entries: 103`, `executable_slices: 73`, `planned_not_tested: 30` and `fully_qualified: 0`; this record publishes no approval of any kind |
| [50523490798](https://github.com/zarc-labs/OAIF/actions/runs/50523490798) | `7bbb1e49154ac7ad8de3b6b069b14d4da4d27aca` | push to `pre-main` (the merge commit of #264, the freeze-hardening wave) | completed, conclusion `success`; the single gating job `155893813050` reports `Ran 508 tests in 140.992s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. |
| [50523527879](https://github.com/zarc-labs/OAIF/actions/runs/50523527879) | `7bbb1e49154ac7ad8de3b6b069b14d4da4d27aca` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job `155893932872` reports `Ran 508 tests in 96.882s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. This is the settled verdict the freeze record on this branch cites as `last_settled_verdict_run`; the `pre-main` push of the same revision is the separate run in the row above; one run carries one trigger. |
| [50523527891](https://github.com/zarc-labs/OAIF/actions/runs/50523527891) | `7bbb1e49154ac7ad8de3b6b069b14d4da4d27aca` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; the published `status.json` was re-read from the live site on 2026-12-19 and reports `commit: 7bbb1e49154ac7ad8de3b6b069b14d4da4d27aca`, `candidate_state: FROZEN_REVIEW_CANDIDATE`, a published surface of `file_count: 114` over 1517672 bytes with `catalog_entries: 103`, `executable_slices: 73`, `planned_not_tested: 30` and `fully_qualified: 0`; this record publishes no approval of any kind |
| [50524505704](https://github.com/zarc-labs/OAIF/actions/runs/50524505704) | `8fcb287e21dae3fbe30e9f6a0f45bc653fc6441c` | push to `pre-main` (the merge commit of #265, the freeze re-pin) | completed, conclusion `success`; the single gating job `155896957134` reports `Ran 508 tests in 87.671s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. |
| [50524537100](https://github.com/zarc-labs/OAIF/actions/runs/50524537100) | `8fcb287e21dae3fbe30e9f6a0f45bc653fc6441c` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job `155897053465` reports `Ran 508 tests in 102.401s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. This is the settled verdict the freeze record on the workflow-hygiene branch cites as `last_settled_verdict_run`; the `pre-main` push of the same revision is the separate run in the row above; one run carries one trigger. |
| [50524537117](https://github.com/zarc-labs/OAIF/actions/runs/50524537117) | `8fcb287e21dae3fbe30e9f6a0f45bc653fc6441c` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; the published `status.json` was re-read from the live site on 2026-12-19 and reports `commit: 8fcb287e21dae3fbe30e9f6a0f45bc653fc6441c`, `candidate_state: FROZEN_REVIEW_CANDIDATE`, a published surface of `file_count: 114` over 1520310 bytes with `catalog_entries: 103`, `executable_slices: 73`, `planned_not_tested: 30` and `fully_qualified: 0`; this record publishes no approval of any kind |
| [50530619798](https://github.com/zarc-labs/OAIF/actions/runs/50530619798) | `73f293296198088fc2fa6034ed0243cfb2b29f54` | push to `pre-main` (the merge commit of #266, the workflow-hygiene tip) | completed, conclusion `success`; the single gating job `155916056241` reports `Ran 508 tests in 125.742s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. |
| [50530665227](https://github.com/zarc-labs/OAIF/actions/runs/50530665227) | `73f293296198088fc2fa6034ed0243cfb2b29f54` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job `155916201101` reports `Ran 508 tests in 139.221s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. This is the settled verdict the freeze record on the native-interchange branch cites as `last_settled_verdict_run`; the `pre-main` push of the same revision is the separate run in the row above; one run carries one trigger. |
| [50530665414](https://github.com/zarc-labs/OAIF/actions/runs/50530665414) | `73f293296198088fc2fa6034ed0243cfb2b29f54` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; the published `status.json` was re-read from the live site on 2026-12-19 and reports `commit: 73f293296198088fc2fa6034ed0243cfb2b29f54`, `candidate_state: FROZEN_REVIEW_CANDIDATE`, a published surface of `file_count: 114` over 1523376 bytes with `catalog_entries: 103`, `executable_slices: 73`, `planned_not_tested: 30`, `document_citations.published: 105`, `document_citations.not_published: 0` and `fully_qualified: 0`; this record publishes no approval of any kind |
| [50533687397](https://github.com/zarc-labs/OAIF/actions/runs/50533687397) | `4ed1ef930a335d58cc54138ddb0fc0205252e1a9` | push to `pre-main` (the merge commit of #267, the native-interchange residuals) | completed, conclusion `success`; the single gating job `155925666743` reports `Ran 508 tests in 108.237s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. |
| [50533725583](https://github.com/zarc-labs/OAIF/actions/runs/50533725583) | `4ed1ef930a335d58cc54138ddb0fc0205252e1a9` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job `155925789963` reports `Ran 508 tests in 110.038s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. This is the settled verdict this branch's record cites as `last_settled_verdict_run`; the `pre-main` push of the same revision is the separate run in the row above; one run carries one trigger. |
| [50533725567](https://github.com/zarc-labs/OAIF/actions/runs/50533725567) | `4ed1ef930a335d58cc54138ddb0fc0205252e1a9` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; both its jobs (`155925789945` derive, `155925894562` deploy) settled `success`, and the published `status.json` was re-read from the live site on 2026-12-19 reporting `commit: 4ed1ef930a335d58cc54138ddb0fc0205252e1a9`, `candidate_state: FROZEN_REVIEW_CANDIDATE`, a published surface of `file_count: 114` over 1527579 bytes with `catalog_entries: 103`, `executable_slices: 73`, `planned_not_tested: 30`, `document_citations.published: 105`, `document_citations.not_published: 0` and `fully_qualified: 0`; this record publishes no approval of any kind |
| [50534265292](https://github.com/zarc-labs/OAIF/actions/runs/50534265292) | `a09fe9ba376b57b2313222155b1f0226d590c833` | pull request #269 (the attested-landing record on `4ed1ef930a335d58cc54138ddb0fc0205252e1a9`) | completed, conclusion `success`; the single gating job `155927462806` reports `Ran 508 tests in 96.849s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. One run carries one trigger, and the branch head has since absorbed the #268 landing, the #257 landing and two corrections stated in the paragraph below, so this run attests the revision it settled on rather than the whole of the record's own bytes. |
| [50534684327](https://github.com/zarc-labs/OAIF/actions/runs/50534684327) | `c071ddf18bcafaa94663b8ec06dd10e113f70736` | push to `pre-main` (the merge commit of #268, the dependabot license declaration) | completed, conclusion `success`; the single gating job `155928782263` reports `Ran 508 tests in 96.440s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. `main` was never promoted to this revision: the next landing carried it into `main` as an ancestor, so this row records the settled verdict that covered the license declaration on its own, not a shipped tip. |
| [50535563026](https://github.com/zarc-labs/OAIF/actions/runs/50535563026) | `1635aede103b2c77c02c3c53629b531d5c26f610` | push to `pre-main` (the merge commit of #257, the PyYAML pin) | completed, conclusion `success`; the single gating job `155931576487` reports `Ran 508 tests in 114.357s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. |
| [50535818018](https://github.com/zarc-labs/OAIF/actions/runs/50535818018) | `1635aede103b2c77c02c3c53629b531d5c26f610` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job `155932400570` reports `Ran 508 tests in 98.021s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. That run was the settled verdict the #269 record cited; the citation has since moved to the `main` landing of `40492e75846ef4f650565cff8275cbdeac9a1fd8`, stated in the row below and in the paragraph that follows; one run carries one trigger. |
| [50535818029](https://github.com/zarc-labs/OAIF/actions/runs/50535818029) | `1635aede103b2c77c02c3c53629b531d5c26f610` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; both its jobs (`155932400736` derive, `155932485873` deploy) settled `success`, and the published `status.json` was re-read from the live site on 2026-12-19 reporting `commit: 1635aede103b2c77c02c3c53629b531d5c26f610`, `candidate_state: FROZEN_REVIEW_CANDIDATE`, a published surface of `file_count: 114` over 1527579 bytes with `catalog_entries: 103`, `executable_slices: 73`, `planned_not_tested: 30`, `document_citations.published: 105`, `document_citations.not_published: 0` and `fully_qualified: 0`; this record publishes no approval of any kind |
| [50536929780](https://github.com/zarc-labs/OAIF/actions/runs/50536929780) | `40492e75846ef4f650565cff8275cbdeac9a1fd8` | push to `pre-main` (the merge commit of #269, the attested-landing record) | completed, conclusion `success`; the single gating job `155935822242` reports `Ran 508 tests in 131.129s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. |
| [50536967491](https://github.com/zarc-labs/OAIF/actions/runs/50536967491) | `40492e75846ef4f650565cff8275cbdeac9a1fd8` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job `155935939007` reports `Ran 508 tests in 98.397s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. This is the settled verdict this branch's record cites as `last_settled_verdict_run`; the `pre-main` push of the same revision is the separate run in the row above; one run carries one trigger. |
| [50536967705](https://github.com/zarc-labs/OAIF/actions/runs/50536967705) | `40492e75846ef4f650565cff8275cbdeac9a1fd8` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; both its jobs (`155935939827` derive, `155936003350` deploy) settled `success`, and the published `status.json` was re-read from the live site on 2026-12-19 reporting `commit: 40492e75846ef4f650565cff8275cbdeac9a1fd8`, `candidate_state: FROZEN_REVIEW_CANDIDATE`, a published surface of `file_count: 115` over 1557406 bytes with `catalog_entries: 103`, `executable_slices: 73`, `planned_not_tested: 30`, `document_citations.published: 107`, `document_citations.not_published: 0` and `fully_qualified: 0`; this record publishes no approval of any kind |
| [50538127478](https://github.com/zarc-labs/OAIF/actions/runs/50538127478) | `b3c08d5bb539807e5af48d8fc1fd7854a5eab4ee` | push to `pre-main` (the merge commit of #270, the dependency landing) | completed, conclusion `success`; the single gating job `155939566032` reports `Ran 508 tests in 138.804s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. |
| [50538154206](https://github.com/zarc-labs/OAIF/actions/runs/50538154206) | `b3c08d5bb539807e5af48d8fc1fd7854a5eab4ee` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job `155939647000` reports `Ran 508 tests in 137.670s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. This is the settled verdict this branch's record cites as `last_settled_verdict_run`; the `pre-main` push of the same revision is the separate run in the row above; one run carries one trigger. |
| [50538154250](https://github.com/zarc-labs/OAIF/actions/runs/50538154250) | `b3c08d5bb539807e5af48d8fc1fd7854a5eab4ee` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; both its jobs (`155939647051` derive, `155939785175` deploy) settled `success`, and the published `status.json` was re-read from the live site on 2026-12-19 reporting `commit: b3c08d5bb539807e5af48d8fc1fd7854a5eab4ee`, `candidate_state: FROZEN_REVIEW_CANDIDATE`, a published surface of `published.file_count: 115` over `published.total_bytes: 1560859` with `bindings.catalog_entries: 103`, `bindings.executable_slices: 73`, `bindings.planned_not_tested: 30`, `bindings.fully_qualified: 0`, `document_citations.published: 107` and `document_citations.not_published: 0`; this record publishes no approval of any kind |
| [50539407721](https://github.com/zarc-labs/OAIF/actions/runs/50539407721) | `f7cda354e099d6aff147eda0c09ce04316bf0b87` | push to `pre-main` (the merge commit of #272, the record landing) | completed, conclusion `success`; the single gating job `155943580242` reports `Ran 508 tests in 93.950s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. |
| [50539425776](https://github.com/zarc-labs/OAIF/actions/runs/50539425776) | `f7cda354e099d6aff147eda0c09ce04316bf0b87` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job `155943639421` reports `Ran 508 tests in 95.060s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. |
| [50539425881](https://github.com/zarc-labs/OAIF/actions/runs/50539425881) | `f7cda354e099d6aff147eda0c09ce04316bf0b87` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; both its jobs (`155943639892` derive, `155943713677` deploy) settled `success`, and the published `status.json` was re-read from the live site on 2026-12-19 reporting `commit: f7cda354e099d6aff147eda0c09ce04316bf0b87`, `candidate_state: FROZEN_REVIEW_CANDIDATE`, `published.file_count: 116` over `published.total_bytes: 1579426` with `bindings.catalog_entries: 103`, `bindings.executable_slices: 73`, `bindings.planned_not_tested: 30` and `bindings.fully_qualified: 0`; this record publishes no approval of any kind |
| [50540374378](https://github.com/zarc-labs/OAIF/actions/runs/50540374378) | `f4a3571cc2cf59c9d276fcbfabd27fae8b021646` | push to `pre-main` (the merge commit of #273, the role-view landing) | completed, conclusion `success`; the single gating job `155946627303` reports `Ran 514 tests in 87.496s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. |
| [50540407374](https://github.com/zarc-labs/OAIF/actions/runs/50540407374) | `f4a3571cc2cf59c9d276fcbfabd27fae8b021646` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job `155946734931` reports `Ran 514 tests in 96.729s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-19. This is the settled verdict this branch's record cites as `last_settled_verdict_run`; the `pre-main` push of the same revision is the separate run in the row above; one run carries one trigger. |
| [50540407366](https://github.com/zarc-labs/OAIF/actions/runs/50540407366) | `f4a3571cc2cf59c9d276fcbfabd27fae8b021646` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; both its jobs (`155946734858` derive, `155946821696` deploy) settled `success`, and the published `status.json` was re-read from the live site on 2026-12-19 reporting `commit: f4a3571cc2cf59c9d276fcbfabd27fae8b021646`, `candidate_state: FROZEN_REVIEW_CANDIDATE`, `published.file_count: 122` over `published.total_bytes: 1781844` with `bindings.catalog_entries: 103`, `bindings.executable_slices: 73`, `bindings.planned_not_tested: 30`, `bindings.fully_qualified: 0`, `document_citations.published: 109` and `document_citations.not_published: 0`; every internal link on each of the seven published pages resolves to a path the surface serves, measured over the live site on the same date; this record publishes no approval of any kind |
| [50551865548](https://github.com/zarc-labs/OAIF/actions/runs/50551865548) | `b4fb8d9440deac82afd9fe97eddfcd5581a1009b` | push to `pre-main` (the merge commit of #275, the wave-1 remaining-work landing) | completed, conclusion `success`; the single gating job `155982539850` reports `Ran 551 tests in 93.885s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-20. |
| [50551933233](https://github.com/zarc-labs/OAIF/actions/runs/50551933233) | `b4fb8d9440deac82afd9fe97eddfcd5581a1009b` | push to `main` (fast-forward promotion of the same revision) | completed, conclusion `success`; the single gating job `155982753847` reports `Ran 551 tests in 130.576s` followed by `OK`, CPython 3.12.16 and Node `v22.23.5`, measured from that job's own log on 2026-12-20. This is the settled verdict this branch's record cites as `last_settled_verdict_run`; the `pre-main` push of the same revision is the separate run in the row above; one run carries one trigger. |
| [50551933189](https://github.com/zarc-labs/OAIF/actions/runs/50551933189) | `b4fb8d9440deac82afd9fe97eddfcd5581a1009b` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; both its jobs (`155982753655` derive, `155982847094` deploy) settled `success`, and the published `status.json` was re-read from the live site on 2026-12-20 reporting `commit: b4fb8d9440deac82afd9fe97eddfcd5581a1009b`, `candidate_state: FROZEN_REVIEW_CANDIDATE`, `published.file_count: 125` over `published.total_bytes: 1841939` with `bindings.catalog_entries: 103`, `bindings.executable_slices: 73`, `bindings.planned_not_tested: 30`, `bindings.fully_qualified: 0`, `document_citations.published: 109` and `document_citations.not_published: 0`; this record publishes no approval of any kind |
| [50553561866](https://github.com/zarc-labs/OAIF/actions/runs/50553561866) | `02753d8d63fcf219393ca31e1faf582eb343d764` | push to `pre-main` (the merge of #277), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `155987820021` reports `Ran 551 tests in 115.467s` then `OK`, read from that job's own log on 2026-12-20. One run carries one trigger; this row was missing from the ledger until that date. |
| [50553924545](https://github.com/zarc-labs/OAIF/actions/runs/50553924545) | `02753d8d63fcf219393ca31e1faf582eb343d764` | push to `main` (fast-forward promotion of #277), workflow `OAIF candidate verification` | completed, conclusion `success`; the single gating job `155988996277` reports `Ran 551 tests in 144.645s` followed by `OK`, read from that job's own log. This is the settled verdict the wave-2 freeze record cites as `last_settled_verdict_run`. One run carries one trigger. |
| [50553923889](https://github.com/zarc-labs/OAIF/actions/runs/50553923889) | `02753d8d63fcf219393ca31e1faf582eb343d764` | push to `main`, workflow `Push on main` | completed, conclusion `success` across its four CodeQL analyze jobs (`javascript-typescript`, `python`, `actions`, `c-cpp`); it is the analysis surface for the same revision, not a second verdict. |
| [50553924554](https://github.com/zarc-labs/OAIF/actions/runs/50553924554) | `02753d8d63fcf219393ca31e1faf582eb343d764` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success`; the publication of the schema set and status surface for the same revision. |
| [50557695989](https://github.com/zarc-labs/OAIF/actions/runs/50557695989) | `4697215d3563bb6f7829532f3f82d4bba1701cc7` | pull request #279, workflow `OAIF candidate verification` | completed, conclusion `failure`; its one job `156000778151` reports `Ran 567 tests in 106.806s` then `FAILED (failures=3, errors=1)`, read from that job's own log. The merge was withheld on this verdict; the four assertions it reported are described in the dated record below. |
| [50558869830](https://github.com/zarc-labs/OAIF/actions/runs/50558869830) | `5b56a24e1007997dc82ae0c59c01601197ffe908` | pull request #279 after the repair, workflow `OAIF candidate verification` | completed, conclusion `success`; job `156004551219` reports `Ran 567 tests in 143.536s` then `OK`. This is the verdict the merge relied on. |
| [50559281000](https://github.com/zarc-labs/OAIF/actions/runs/50559281000) | `c9b66177312b0ad3120b80486e63ab7a8066b8c9` | push to `pre-main` (the merge commit), workflow `OAIF candidate verification` | completed, conclusion `success`; job `156005883902` reports `Ran 567 tests in 106.523s` then `OK`. One run carries one trigger. |
| [50559288286](https://github.com/zarc-labs/OAIF/actions/runs/50559288286) | `c9b66177312b0ad3120b80486e63ab7a8066b8c9` | push to `main` (fast-forward promotion of #279), workflow `OAIF candidate verification` | completed, conclusion `success`; job `156005907092` reports `Ran 567 tests in 108.063s` then `OK`, read from that job's own log. The freeze record on the wave-2 landing branch cited this run as the last settled verdict when this row was written; the record that ships here cites `50559998390` instead, stated in its own row below, and this row's citation claim was corrected to that effect on 2026-12-20. |
| [50559287790](https://github.com/zarc-labs/OAIF/actions/runs/50559287790) | `c9b66177312b0ad3120b80486e63ab7a8066b8c9` | push to `main`, workflow `Push on main` | completed, conclusion `success` across its four CodeQL analyze jobs (`javascript-typescript`, `python`, `actions`, `c-cpp`); it is the analysis surface for the same revision, not a second verdict. |
| [50559288258](https://github.com/zarc-labs/OAIF/actions/runs/50559288258) | `c9b66177312b0ad3120b80486e63ab7a8066b8c9` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success` for both jobs; deployment `8696281582` published this revision. |
| [50559987267](https://github.com/zarc-labs/OAIF/actions/runs/50559987267) | `86a90c4e23d0191a651a1726c0ecb0ff4f37f0a4` | pull request #280, workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `156008112931` reports `Ran 567 tests in 155.744s` then `OK`, read from that job's own log. This run concluded after the merge it accompanied, so it is a confirmation of the same revision rather than the premise of that merge. |
| [50559985624](https://github.com/zarc-labs/OAIF/actions/runs/50559985624) | `86a90c4e23d0191a651a1726c0ecb0ff4f37f0a4` | push to `main`, workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `156008107440` reports `Ran 567 tests in 109.020s` then `OK`, read from that job's own log. One run carries one trigger; the branch each row names is that run's own `head_branch`, re-read from the hosted run fields on 2026-12-20. |
| [50559998390](https://github.com/zarc-labs/OAIF/actions/runs/50559998390) | `86a90c4e23d0191a651a1726c0ecb0ff4f37f0a4` | push to `pre-main` (the merge target of #280), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `156008148049` reports `Ran 567 tests in 103.476s` then `OK`, read from that job's own log. The freeze record cited this run as `last_settled_verdict_run` until the wave-3 integration re-pin of 2026-12-20, which moved that citation to run [50634870685](https://github.com/zarc-labs/OAIF/actions/runs/50634870685) recorded in the row below; it is the `pre-main` landing verdict at that revision, not a `main` one, and this row said so wrongly until 2026-12-20, when the run fields were re-read. |
| [50559985634](https://github.com/zarc-labs/OAIF/actions/runs/50559985634) | `86a90c4e23d0191a651a1726c0ecb0ff4f37f0a4` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success` for both jobs (`156008107828` derive, `156008228681` deploy); the published `status.json` was re-read from the live site on 2026-12-20 reporting `commit: 86a90c4e23d0191a651a1726c0ecb0ff4f37f0a4`. |
| [50563964991](https://github.com/zarc-labs/OAIF/actions/runs/50563964991) | `cf5d0b3eff45b561a86120d235439ef40c1d3cb3` | push to `pre-main` (the merge of #281, the dependency migration landing), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `156020620529` reports `Ran 571 tests in 122.665s` then `OK`, read from that job's own log on 2026-12-20. The suite census derived from that tree's `tests/test_*.py` is 571 and agrees. One run carries one trigger. |
| [50563987866](https://github.com/zarc-labs/OAIF/actions/runs/50563987866) | `cf5d0b3eff45b561a86120d235439ef40c1d3cb3` | push to `main` (the same revision reached it), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `156020696263` reports `Ran 571 tests in 99.329s` then `OK`, read from that job's own log on 2026-12-20. This is the landing that moved `mcp` 1.30.0 to 2.3.0 and `onnxruntime` 1.21.0 to 1.32.0 in `requirements-verification.txt`, which is the revision at which the environment section above became stale. |
| [50567506561](https://github.com/zarc-labs/OAIF/actions/runs/50567506561) | `c6965405a964c31c2531bd214cc4fa578bf07a1a` | push to `pre-main` (the merge of #283, the metadata-drift repair), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `156031603386` reports `Ran 571 tests in 115.438s` then `OK`, read from that job's own log on 2026-12-20. One run carries one trigger. |
| [50570168931](https://github.com/zarc-labs/OAIF/actions/runs/50570168931) | `c6965405a964c31c2531bd214cc4fa578bf07a1a` | push to `main` (the same revision reached it), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `156040026707` reports `Ran 571 tests in 125.554s` then `OK` on CPython 3.12.16 and Node `v22.23.5`, read from that job's own log on 2026-12-20. This is the settled verdict at the revision both `main` and `pre-main` stood at when this row was added, and the row was absent from the ledger until that date. |
| [50634870685](https://github.com/zarc-labs/OAIF/actions/runs/50634870685) | `0efd636efe4adaa2799dbc3036db0096b6576fdc` | push to the `3.0.0` integration branch (the merge of #308), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `156241711867` (`Required consolidated verification verdict`) reports `Ran 578 tests in 138.060s` then `OK`, read from that job's own log on 2026-12-20. The freeze record cited this run as `last_settled_verdict_run` from the wave-3 integration re-pin until 2026-12-21, when the re-pin that landed the typed-boundary tranche moved the citation to [50694391665](https://github.com/zarc-labs/OAIF/actions/runs/50694391665) in the rows below; it is a strict ancestor of the frozen revision, so it attests the lineage it settled on rather than the bytes this record freezes. |
| [50694394714](https://github.com/zarc-labs/OAIF/actions/runs/50694394714) | `833f7f10480d9732f0c1c2c2d37532d46a919ddc` | push to `pre-main` (the merge of #339, the release-artifact gate repair), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `156428747040` (`Required consolidated verification verdict`) reports `Ran 925 tests in 254.225s` then `OK` on CPython 3.12.16 and Node `v22.23.5`, read from that job's own log on 2026-12-21. One run carries one trigger; the same revision reached the other branch as the separate run in the row below. |
| [50694391665](https://github.com/zarc-labs/OAIF/actions/runs/50694391665) | `833f7f10480d9732f0c1c2c2d37532d46a919ddc` | push to `main` (the fast-forward promotion of #339), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `156428736725` (`Required consolidated verification verdict`) reports `Ran 925 tests in 183.192s` then `OK` on CPython 3.12.16 and Node `v22.23.5`, read from that job's own log on 2026-12-21. The freeze record cited this run as `last_settled_verdict_run` from the typed-boundary landing re-pin of the same date until the re-pin that landed the `main` promotion of #340 moved the citation to [50700709095](https://github.com/zarc-labs/OAIF/actions/runs/50700709095) in the rows below; it is a strict ancestor of the frozen revision, so it attests the lineage it settled on rather than the bytes this record freezes. |
| [50700116212](https://github.com/zarc-labs/OAIF/actions/runs/50700116212) | `1d35c55d7d7e8ced61033ea1fce37e3ffc903cad` | pull request #340, workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `156446797324` (`Required consolidated verification verdict`) reports `Ran 925 tests in 186.201s` then `OK` on CPython 3.12.16 and Node `v22.23.5`, read from that job's own log on 2026-12-21. GitHub created no run for the push that produced this head while the pull request's mergeability was unresolved, and the `reopened` event did, so this row is recorded rather than inferred from the two push rows below. |
| [50700709095](https://github.com/zarc-labs/OAIF/actions/runs/50700709095) | `1d35c55d7d7e8ced61033ea1fce37e3ffc903cad` | push to `main` (the fast-forward promotion of #340), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `156448668047` (`Required consolidated verification verdict`) reports `Ran 925 tests in 215.861s` then `OK` on CPython 3.12.16 and Node `v22.23.5`, read from that job's own log on 2026-12-21. The freeze record cited this run as `last_settled_verdict_run` from the re-pin that landed the promotion until 2026-12-22, when the 4.0.0 migration re-pin moved the citation to [50914001603](https://github.com/zarc-labs/OAIF/actions/runs/50914001603) in the row below; it is a strict ancestor of the frozen revision, so it attests the lineage it settled on rather than the bytes this record freezes. |
| [50700720878](https://github.com/zarc-labs/OAIF/actions/runs/50700720878) | `1d35c55d7d7e8ced61033ea1fce37e3ffc903cad` | push to `pre-main` (the same revision aligned to it after the promotion), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `156448709798` (`Required consolidated verification verdict`) reports `Ran 925 tests in 182.738s` then `OK` on CPython 3.12.16 and Node `v22.23.5`, read from that job's own log on 2026-12-21. One run carries one trigger; the `main` landing of the identical revision is the separate run in the row above. |
| [50700709107](https://github.com/zarc-labs/OAIF/actions/runs/50700709107) | `1d35c55d7d7e8ced61033ea1fce37e3ffc903cad` | push to `main`, workflow `Publish OAIF candidate Pages surface` | completed, conclusion `success` for both jobs (`156448668305` derive, `156448821217` deploy), read from the hosted job rows on 2026-12-21. This is the published-surface landing at the revision the verification rows above name; the deployment it produced is a hosted fact this record reads from the run and does not re-derive. |
| [50914001603](https://github.com/zarc-labs/OAIF/actions/runs/50914001603) | `ecc5732910b31f8d948769e92dbae208250ad9d4` | push to `main` (the freeze-inventory re-pin, a direct commit rather than a merge), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `157166660348` (`Required consolidated verification verdict`) reports `Ran 929 tests in 238.218s` then `OK` on CPython 3.12.16 and Node `v22.23.5`, read from that job's own log on 2026-12-22. The freeze record cited this run as `last_settled_verdict_run` after the 4.0.0 migration re-pin, until the engineering-identifier re-pin of 2026-12-22 moved that citation to [51084604495](https://github.com/zarc-labs/OAIF/actions/runs/51084604495) in the row below; it was then a strict ancestor of the frozen revision, so it attested the lineage it settled on rather than the bytes that record froze. |
| [51084604495](https://github.com/zarc-labs/OAIF/actions/runs/51084604495) | `18b0aedf71011e3960977990b67c4b274e286060` | push to `4.0.0` (the engineering-identifier implementation branch, the freeze-inventory re-pin, a direct commit rather than a merge), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `157738345974` (`Required consolidated verification verdict`) reports `Ran 929 tests in 186.688s` then `OK`, read from that job's own log on 2026-12-22. The freeze record cited this run as `last_settled_verdict_run` from the engineering-identifier re-pin of 2026-12-22 until the re-pin over the capability-matrix gate of the same date moved the citation to [51123251324](https://github.com/zarc-labs/OAIF/actions/runs/51123251324) in the rows below; it settled before the documentation correction the record froze, so it was a strict ancestor of the revision that record froze and attests the lineage it settled on rather than those bytes. |
| [51084620221](https://github.com/zarc-labs/OAIF/actions/runs/51084620221) | `18b0aedf71011e3960977990b67c4b274e286060` | pull request #485, workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `157738401600` (`Required consolidated verification verdict`) reports `Ran 929 tests in 166.505s` then `OK`, read from that job's own log on 2026-12-22. One run carries one trigger; the push landing of the identical revision is the row above. |
| [51123251356](https://github.com/zarc-labs/OAIF/actions/runs/51123251356) | `39b6931298fab1b97776254d23f3fc291a7804f3` | push to `pre-main` (the manifest-citation and clause-correction re-pin), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `157874214076` (`Required consolidated verification verdict`) reports `Ran 929 tests in 193.194s` then `OK`, read from that job's own log on 2026-12-22. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`. |
| [51123251324](https://github.com/zarc-labs/OAIF/actions/runs/51123251324) | `39b6931298fab1b97776254d23f3fc291a7804f3` | push to `main`, attempt 2, workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `157883447546` (`Required consolidated verification verdict`) reports `Ran 929 tests in 160.650s` then `OK`, read from that job's own log on 2026-12-22. Attempt 1 of this run terminated `cancelled` when the job reached its `timeout-minutes: 10` ceiling during a stalled dependency-install step, so the attested attempt is named rather than left to be inferred. These are the `main` landing of the revision the row above settled on `pre-main`, and the freeze record's candidate row cites both. The freeze record cited this run as `last_settled_verdict_run` from the capability-matrix re-pin of 2026-12-22 until the re-pin that transcribes the two rows below moved the citation to [51150357615](https://github.com/zarc-labs/OAIF/actions/runs/51150357615); it settled below the revision that earlier re-pin froze and was a strict ancestor of it, so `verdict_at_source_revision` stayed `false` and the row attested the lineage it settled on rather than those bytes. |
| [51148981359](https://github.com/zarc-labs/OAIF/actions/runs/51148981359) | `81dcfe4cd57a99a23e3a548b4f051dbd324d9d36` | push to `pre-main` (the capability-matrix gate and its refreshed derived records), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `157964126702` (`Required consolidated verification verdict`) reports `Ran 949 tests in 250.581s` then `OK`, read from that job's own log on 2026-12-22. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`. This run is what the `main` promotion was gated on: the fast-forward was withheld until it settled. |
| [51150357615](https://github.com/zarc-labs/OAIF/actions/runs/51150357615) | `81dcfe4cd57a99a23e3a548b4f051dbd324d9d36` | push to `main` (the fast-forward promotion of the same revision), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `157968937263` (`Required consolidated verification verdict`) reports `Ran 949 tests in 251.604s` then `OK`, read from that job's own log on 2026-12-22. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`, attempt 1. One run carries one trigger; the `pre-main` landing of the identical revision is the row above. The freeze record cited this run as `last_settled_verdict_run` from the re-pin that transcribes this row until the reconstruction wave's re-pin of 2026-12-22 moved that citation to [51154574127](https://github.com/zarc-labs/OAIF/actions/runs/51154574127); it settled below the revision that re-pin freezes and is a strict ancestor of it, so `verdict_at_source_revision` stays `false` and the row attests the lineage it settled on rather than the frozen bytes. The Pages workflow at the same revision, run [51150357776](https://github.com/zarc-labs/OAIF/actions/runs/51150357776), and the `Push on main` workflow, run [51150354455](https://github.com/zarc-labs/OAIF/actions/runs/51150354455), both concluded `success`; the measured-coverage run 51150357697 was still in flight when this row was written and is recorded as dispatched, not as evidence. |

| [51154574127](https://github.com/zarc-labs/OAIF/actions/runs/51154574127) | `b2e702d79866ad94709fb7c55e52c2c57d22b25c` | push to `main`, workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `157983654994` (`Required consolidated verification verdict`) reports `Ran 949 tests in 168.250s` then `OK`, read from that job's own log on 2026-12-22. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`, attempt 1. This is the revision the reconstruction wave branched from: `main`, `pre-main` and `4.0.0` each pointed at it when the wave began, re-measured on 2026-12-22 with `git ls-remote --heads origin main pre-main 4.0.0`. The freeze record cited this run as `last_settled_verdict_run` from the reconstruction wave's re-pin of 2026-12-22 until the re-pin of 2026-12-23 over run [51198992159](https://github.com/zarc-labs/OAIF/actions/runs/51198992159) in the row below moved that citation; it settled below the revision that earlier record froze and is a strict ancestor of it, so `verdict_at_source_revision` stayed `false` and this row attests the lineage the wave builds on, not the files the wave added. Nothing measured here about that run changes. |
| [51198992159](https://github.com/zarc-labs/OAIF/actions/runs/51198992159) | `ddfb7463f51912d7c7a0d927a78bc13331218594` | push to `pre-main`, workflow `OAIF candidate verification` | completed, conclusion `failure`; its one job `158136924724` (`Required consolidated verification verdict`) reports `Ran 955 tests in 158.708s` then `FAILED (failures=1)`, read from that job's own log on 2026-12-23. One `FAIL:` line, so one defect rather than a cluster: `test_validate_body_shrank_to_measured_shape` in `tests/test_contract_facets.py` refuses `validate()` at 135 body lines against the pinned ceiling of 133, which the F-7 access narrowing grew. `0ea77fd` brings it back inside the pin without touching the ceiling, and that commit is in the range this re-pin freezes; the module measures 17 tests OK locally at `e9a8007`. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`, attempt 1. The same commit was pushed to `main` and `4.0.0` in the same act, which dispatched runs 51198992008 and 51198991899 and concluded identically; they are named without links because one ledger row carries one run. This was the newest settled verdict on the branch when this row was written, and the freeze record cited it anyway: the field records what last settled, not what succeeded, and a green figure copied from the older 51154574127 row would describe a revision three content commits back. `verdict_at_source_revision` is `false` and `verdict_revision_relation` reads `STRICT_ANCESTOR_OF_FROZEN_REVISION`, because this run settled at an ancestor of the frozen revision. Superseded as the cited run on 2026-12-23 by the green verdict in the row below. |
| [51217313661](https://github.com/zarc-labs/OAIF/actions/runs/51217313661) | `21cb36cc5651308f007e91871e87e22e7076d6ec` | push to `main`, workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `158198400235` (`Required consolidated verification verdict`) reports `Ran 1005 tests in 236.874s` then `OK`, read from that job's own log on 2026-12-23. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`, attempt 1; created 2026-12-23T01:20:07Z, updated 2026-12-23T01:25:40Z. The re-pin over the collection-harness import repair cited this run as `last_settled_verdict_run` with `last_settled_verdict_tests` 1005: until it, that re-pin named the red `pre-main` verdict in the row above because nothing had settled since, and this was the first verdict to settle afterwards -- at a strict ancestor of the revision that record froze, so `verdict_at_source_revision` stayed `false`. Superseded as the cited run on 2026-12-23 by the verdict in the row below, which settled at bytes that contain the by-path leg this run could not have executed. One run carries one trigger; the `pre-main` and `4.0.0` landings of the identical revision are separate runs, 51217313407 and 51217313647, which concluded `success`, and the measured-coverage, Pages publication and `Push on main` runs 51217313743, 51217313660 and 51217311807 also concluded `success`. |
| [51217313781](https://github.com/zarc-labs/OAIF/actions/runs/51217313781) | `21cb36cc5651308f007e91871e87e22e7076d6ec` | push to `4.0.0`, workflow `OAIF 4.0 collection draft verification` | completed, conclusion `failure`; its one job `158198400128` (`collection`) failed at step 6, `Verify the OAIF 4.0.0 collection`, with `ModuleNotFoundError: No module named 'oaif'` raised from `tests/collection_lane.py` while loading `tests/test_layout.py`, read from that job's own log on 2026-12-23. Not a conformance failure: the collection harness spawns each leg as `python <path>`, which puts tests/ rather than the repository root on `sys.path[0]`, and owner decision F-6's fold introduced the first package-scope import those files make. The required consolidated job was unaffected because discovery runs from the root, which is precisely why this row is recorded rather than waved away -- see the by-path leg added to `tests/test_layout.py`. Runs 51217313407 and 51217313647 for the same bytes concluded `success` and are named without links because one ledger row carries one run. Repaired by `1cf3d5e` on `pre-main`, whose verdict is the row below; `4.0.0` still points at `21cb36cc5651308f007e91871e87e22e7076d6ec`, so that branch still reports this failure until it is moved. |
| [51222840846](https://github.com/zarc-labs/OAIF/actions/runs/51222840846) | `4b58b4f3b3e3d15344bf7ed6414892875f75f5fc` | push to `pre-main` (the collection-harness import repair and its derived records), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `158216851933` (`Required consolidated verification verdict`) reports `Ran 1006 tests in 206.598s` then `OK`, and the retained log for that job contains no `##[error]` line, read from that job's own log on 2026-12-23. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`, attempt 1; created 2026-12-23T01:54:21Z, updated 2026-12-23T01:59:27Z. This was the newest settled verdict on the branch until the row below, and the re-pin committed as `b496f09` cited it as `last_settled_verdict_run` with `last_settled_verdict_tests` 1006; it is the first verdict to settle at a revision that contains `test_harness_selected_suites_run_by_path`: the same log names that method under `test_layout.LayoutTests` and reports it `ok`, which is why the citation moved off the 1005-test ancestor above rather than merely aging. `verdict_at_source_revision` stays `false` and `verdict_revision_relation` reads `STRICT_ANCESTOR_OF_FROZEN_REVISION`, because this manifest is itself a pinned artifact and can name no verdict at its own tip; what changed is that the cited ancestor now executes every leg the frozen tree defines. The collection-scoped workflow is triggered on branch `4.0.0` only, which does not point here, so no `OAIF 4.0 collection draft verification` run exists at this revision and the by-path leg in this job is what measures the harness invocation that failed in the row above. One run carries one trigger. |
| [51225650472](https://github.com/zarc-labs/OAIF/actions/runs/51225650472) | `67fba9e53082bccaa01e8d68486744896b5e2874` | push to `pre-main` (the citation rewrite alone), workflow `OAIF candidate verification` | completed, conclusion `failure`; its one job `158226229613` (`Required consolidated verification verdict`) reports step 13 `Verify the frozen inventory through the CLI` `failure` and step 18 `Assemble the durable verification evidence` `failure`, read from that job's own log on 2026-12-23. Step 14 `Run the consolidated campaign and retain its record` is recorded `skipped`, so this run is **not** evidence about any test: the suite never executed there. The cause was ordering, not content -- that push moved prose citing a newer verdict while the committed manifest still pinned the superseded triple, so the tree disagreed with its own freeze record. `b496f09` in the row below re-publishes the manifest over those bytes and the same inventory check then passes (step 13 `success` there). One run carries one trigger. |
| [51226593095](https://github.com/zarc-labs/OAIF/actions/runs/51226593095) | `b496f09eb4511fa3e67432fe92934a207b9e8d7d` | push to `pre-main` (the manifest re-pin over the frozen inventory onto the green verdict above), workflow `OAIF candidate verification` | completed, conclusion `failure`; its one job `158229405416` (`Required consolidated verification verdict`) reports `Ran 1006 tests in 190.890s` then `FAILED (failures=1)`, with exactly one `FAIL:` line and one `##[error]`, read from that job's own log on 2026-12-23. Step 13 `Verify the frozen inventory through the CLI` is recorded `success` there, so the inventory disagreement the row above reported is closed and this is the first hosted execution of the consolidated campaign at those bytes. One defect, not a cluster: `test_verification_record_figures_are_derived_from_the_tree` in `tests/test_spec_claims.py` refuses at its own `:867` with `AssertionError: 0 not greater than or equal to 1 : no present-tense citation of the freeze record remains in the ledger, so this check has nothing to hold the record to` -- the rewrite that dated the superseded sentences left no unit matching the pattern the gate reads, and the replacement wording in the row above did not match it either. Nothing under tests/ differs between `4b58b4f3b3e3d15344bf7ed6414892875f75f5fc` and this revision, which is why both runs report the same 1006-method population; the repair is a citation sentence, not a test change. The freeze record cited `51226593095` as `last_settled_verdict_run` with `last_settled_verdict_tests` 1006 at `last_settled_verdict_revision` `b496f09eb4511fa3e67432fe92934a207b9e8d7d` for the one re-pin written at that row, because the field is named for what last settled rather than for what succeeded, and the green ancestor above remained the attestation that this same population passes. Superseded as the cited verdict on 2026-12-23 by the green verdict in the row below, which settled at the very bytes this row's commit produced. `verdict_at_source_revision` is `false` and `verdict_revision_relation` reads `STRICT_ANCESTOR_OF_FROZEN_REVISION`: the manifest cannot cite a verdict at its own tip, and the sentence this run refused is repaired in the commit that re-pins over it, whose own verdict is the next row's business. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`, attempt 1; created 2026-12-23T02:17:36Z, updated 2026-12-23T02:21:54Z. One run carries one trigger. |
| [51228195168](https://github.com/zarc-labs/OAIF/actions/runs/51228195168) | `e88f63dd1af287a06e45e809964a95d07c48fe60` | push to `pre-main` (the citation sentence this ledger needed, plus the re-pin over it), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `158234765664` (`Required consolidated verification verdict`) reports `Ran 1006 tests in 180.758s` then `OK`, with **no** `FAIL:` line, **no** `ERROR:` line and **no** `##[error]` line in that job's retained log, read from that log on 2026-12-23; 24 steps `success` and no step in any other state, so the frozen-inventory check, the consolidated campaign, the wheel/sdist build, the byte-reproducibility measurement and the evidence assembly all executed rather than being skipped. The leg that refused the previous run is named in that log and passes: `test_verification_record_figures_are_derived_from_the_tree (test_spec_claims.DocumentationTrace…) -- OAIF-QA-023/024: the figures the record asserts about this tree are measured, not kept.` followed by `ok` on the next line, which is how a docstring-named test prints. From this row's re-pin until the re-pin over run 51235381820 in the row below moved the citation, the freeze record cited `51228195168` as `last_settled_verdict_run` with `last_settled_verdict_tests` 1006 at `last_settled_verdict_revision` `e88f63dd1af287a06e45e809964a95d07c48fe60`; it settled `success`, which is why RC-098 could be closed as a blindness rather than as a live red citation. This is the strongest citation the record can carry: the run settled at a revision that contains the by-path harness leg, the repaired collection lane and the citation sentence itself, so every leg the frozen tree defines is inside the attested lineage and the newest failure is a dated row above rather than the cited verdict. `verdict_at_source_revision` stays `false` and `verdict_revision_relation` reads `STRICT_ANCESTOR_OF_FROZEN_REVISION`, because this manifest pins itself and can name no verdict at its own tip. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`, attempt 1; created 2026-12-23T02:27:21Z, updated 2026-12-23T02:31:54Z. The sibling runs of the same push -- measured coverage 51228195143 and `Push on pre-main` 51228193729 -- are named without links because one ledger row carries one run; the `4.0.0`-scoped collection workflow does not fire on this branch. One run carries one trigger. |
| [51235381820](https://github.com/zarc-labs/OAIF/actions/runs/51235381820) | `5d003f6258cebd6694c7467496e52210965c7e99` | push to `main` (the promotion of the reviewed tip), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `158258571789` (`Required consolidated verification verdict`) reports `Ran 1006 tests in 218.659s` then `OK`, and the retained log for that job contains no `##[error]` line, read from that job's own log on 2026-12-23. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`, attempt 1; created 2026-12-23T03:12:27Z, updated 2026-12-23T03:18:05Z. The freeze record cited this run until the re-pin over the review's second fix wave moved it to 51241348220 in the row below; at the revision that citation was written it was the newest settled verdict on the lineage the record pins and the first to settle on the branch the review was asked to promote. One run carries one trigger; the same revision's push to `4.0.0` dispatched run 51235482545, which concluded `success` and is named without a link because one ledger row carries one run, and the measured-coverage run 51235381846 and the Pages publication run 51235381763 for the same bytes both concluded `success`.
| [51235482477](https://github.com/zarc-labs/OAIF/actions/runs/51235482477) | `5d003f6258cebd6694c7467496e52210965c7e99` | push to `4.0.0` (the branch moved to the reviewed tip so the mandatory collection lane would execute at it), workflow `OAIF 4.0 collection draft verification` | completed, conclusion `success`; its one job `158258902019` (`collection`) passes all ten of its steps and prints `OAIF 4.0.0: all 10 checks passed; no release qualification implied.`, with the collection-scoped suite reporting `Ran 21 tests in 0.604s` then `OK`, read from that job's own log on 2026-12-23. created 2026-12-23T03:13:05Z, updated 2026-12-23T03:15:04Z, attempt 1. This is the lane that settled `failure` at the review's candidate revision (row 51217313781 above) on `ModuleNotFoundError: No module named 'oaif'`; it now executes at bytes that contain the harness repair and the by-path leg, which is the difference this row measures. The lane is triggered on that branch only, so a tag push would never have generated it -- review finding RC-023's evidence limb, measured rather than argued.
| [51235660641](https://github.com/zarc-labs/OAIF/actions/runs/51235660641) | `5d003f6258cebd6694c7467496e52210965c7e99` | workflow_dispatch (the typed-boundary lane has no push trigger), workflow `OAIF typed-boundary check` | completed, conclusion `failure`; its one job `158259502824` reports `oaif/__main__.py:368: error: Function is missing a type annotation for one or more parameters [no-untyped-def]` and `Found 1 error in 1 file (checked 10 source files)`, read from that job's own log on 2026-12-23. One error, so one defect rather than a cluster: `_scope_epilog` declares no parameter type while the file's ten-module scope demands it. The step's own vacuity guard passed -- it counted 10 checked files against a declared scope of 10 -- so the refusal is about content, not about a dropped scope entry. Repaired in the commit that re-pins over this row by annotating the parameter, which changes no line number in that file: six records cite `oaif/__main__.py` by line. Recorded here as dispatched-and-red on 2026-12-23; this lane had never run at the reviewed revision before, which is the reach gap RC-023 describes.
| [51235656666](https://github.com/zarc-labs/OAIF/actions/runs/51235656666) | `5d003f6258cebd6694c7467496e52210965c7e99` | workflow_dispatch (the portability lane has no push trigger), workflow `OAIF portable authoring matrix` | completed, conclusion `failure`; twelve jobs, of which **nine** concluded `success` -- every `ubuntu-24.04` and every `windows-2022` leg across Python 3.12, 3.13, 3.14 and 3.15, plus `macos-15` on 3.13 in 2m40s. The three red jobs (`macos-15` on 3.12, 3.14 and 3.15) each report `cancelled` with `steps: 0` and `runner: null` after exactly fifteen minutes, and the run's own annotation reads `The job was not acquired by Runner of type hosted even after multiple attempts` beside the platform note that macOS arm64 capacity constraints lengthen queue times. **No test executed in those three jobs, so this row is not evidence about any test** -- it is evidence that three of twelve host legs never started. The nine jobs that did run are what the row attests; the matrix is re-dispatched rather than re-declared, and this record states the platform limit rather than counting the lane green. created 2026-12-23T03:14:10Z, updated 2026-12-23T03:29:14Z.
| [51235674200](https://github.com/zarc-labs/OAIF/actions/runs/51235674200) | `5d003f6258cebd6694c7467496e52210965c7e99` | workflow_dispatch (its only trigger), workflow `Shared free quality review` | completed, conclusion `success` in 27s; created 2026-12-23T03:14:17Z, updated 2026-12-23T03:14:44Z, attempt 1. This workflow had **zero runs in its lifetime** before this dispatch -- review finding RC-023 measured that, and the review's own register recorded it -- so this row is the first hosted execution of that lane on this repository at all, and it is recorded as one execution rather than as coverage. The same dispatch round put the SDK round-trip compile run 51235665062, the measured-coverage run 51235482444 and the candidate-coverage run 51235669176 through, all of which concluded `success` at the same revision; they are named without links because one ledger row carries one run. |
| [51238985325](https://github.com/zarc-labs/OAIF/actions/runs/51238985325) | `8e5c4870b3ba2114d49e6d42942829443227c980` | push to `pre-main` (the review's first fix wave: the typed-boundary annotation, the RC-098 gate, five corrected censuses and the re-pin over them), workflow `OAIF candidate verification` | completed, conclusion `failure`; its one job `158270514307` reports `Ran 1007 tests in 260.112s` then `FAILED (failures=1)` with exactly one `FAIL: ` line, no `ERROR: ` line, no `skipped=` clause in the summary and one `##[error]`, read from that job's own log on 2026-12-23. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`, attempt 1; created 2026-12-23T03:35:07Z, updated 2026-12-23T03:40:41Z. Step 13 `Verify the frozen inventory through the CLI` is recorded `success` there, so the manifest this push carries agrees with the bytes it freezes, and step 14 `Run the consolidated campaign and retain its record` is the single `failure` with steps 15-17 `skipped` behind it. One defect, not a cluster: `test_all_defined_test_functions_are_cited` in `tests/test_traceability.py` refuses at its own `:189` naming exactly one function, `test_fi_cited_verdict_records_a_green_conclusion_in_its_ledger_row` -- the gate this wave adds to `tests/test_freeze_integrity.py` had no obligation row citing it, which is that anti-drift gate doing its job rather than obstructing it: a test added to the tree is a claim the specification has to make. Repaired in the commit that re-pins over this row by citing it under OAIF2-003 beside the two freeze-ledger gates it extends, and by citing `test_tracked_index_bytes_agree_with_the_declared_eol_policy` under OAIF2-052 beside the manifest-LF gate it widens, so the next push does not refuse on the second name alone; the obligation count and every row's clause are untouched. No conclusion about the suite is drawn from this row beyond the one failure it records: the record continues to name 51235381820 above as its settled verdict, a strict ancestor of these bytes, so `verdict_at_source_revision` stays `false` and `verdict_revision_relation` reads `STRICT_ANCESTOR_OF_FROZEN_REVISION`. Measured coverage for the same push (51238985079) concluded `success` and is named without a link because one ledger row carries one run. One run carries one trigger.
| [51241348220](https://github.com/zarc-labs/OAIF/actions/runs/51241348220) | `7f3c9ff6eaf08198f46935c2b05c7613f5269b58` | push to `pre-main` (the review's second fix wave: the forty collection bytes returned to LF, the RC-037 edition reconciliation and the RC-018/RC-082 censuses dated), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `158278301045` (`Required consolidated verification verdict`) reports `Ran 1008 tests in 271.404s` then `OK`, and that job's retained log contains no `FAIL: ` line, no `ERROR: ` line and no `##[error]` line, read from the log on 2026-12-23. Steps 13-20 are all recorded `success` there -- the frozen-inventory check through the CLI, the consolidated campaign, the wheel and sdist build at the checked-out revision, the byte-reproducibility measurement, the installed-scope smoke in a throwaway environment, and the assembly, retention, archiving and publication of the evidence -- so the verdict executed the suite rather than skipping to a green. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`, attempt 1; created 2026-12-23T03:50:29Z, updated 2026-12-23T03:56:40Z. Until the 2026-12-23 re-pin over the RC-033 vocabulary gates the freeze record cited this run as `last_settled_verdict_run`, with `last_settled_verdict_tests` 1008 at the revision above; that sentence was present-tense here and is dated, not deleted. `verdict_at_source_revision` stays `false` and `verdict_revision_relation` reads `STRICT_ANCESTOR_OF_FROZEN_REVISION`, and one gap is stated rather than smoothed: the tree this re-pin freezes defines 1,009 methods, so the RC-035 layer-table gate is attested by its own local run and its tampered-witness refusal only, not yet by a hosted verdict; the next settlement at this tip is what puts every method behind a hosted `OK`. The sibling runs of the same push -- measured coverage 51241348168 and CodeQL 51241347400 -- both concluded `success` and are named without links because one ledger row carries one run. One run carries one trigger. |
| [51244115016](https://github.com/zarc-labs/OAIF/actions/runs/51244115016) | `446e1dd1541f86f52615ccba7907419bc2a8f288` | push to `pre-main` (the RC-035 layer-table completion, the RC-018/RC-082/RC-037 record repairs and the re-pin over them), workflow `OAIF candidate verification` | completed, conclusion `failure`; its one job `158287389298` reports `Ran 1009 tests in 212.456s` then `FAILED (failures=1)` with exactly one `FAIL: ` line, no `ERROR: ` line, no `skipped=` clause in the summary and one `##[error]`, read from that job's own log on 2026-12-23. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`, attempt 1; created 2026-12-23T04:08:28Z, updated 2026-12-23T04:13:15Z. The count is the point of this row as much as the colour: 1,009 methods ran, one more than the previous settlement, so the RC-035 layer gate and the by-path harness leg both executed in the hosted suite rather than sitting unrun in the tree. Step 13 `Verify the frozen inventory through the CLI` is recorded `success`, so the manifest this push carries agrees with the bytes it freezes, and step 14 `Run the consolidated campaign and retain its record` is the single `failure` with steps 15 onward `skipped` behind it -- 18 steps succeeded in all. One defect, not a cluster: `test_verification_record_figures_are_derived_from_the_tree` refuses, under the OAIF-QA-023/024 obligation, a present-tense sentence in this file that no longer matches the freeze record, and its subtest names the site: the row for run 51235381820 above still claimed, in the present tense, that the citation named its own run, after this push moved it to 51241348220. Nothing about that older verdict was wrong and nothing is deleted: the sentence is dated to the revision at which it was true, which is the repair this gate asks for in its own message. The citation itself stays on 51241348220, a settled green verdict, so `test_fi_cited_verdict_records_a_green_conclusion_in_its_ledger_row` holds. Sibling runs of the same push -- measured coverage 51244114784 and CodeQL 51244113658 -- are named without links because one ledger row carries one run. One run carries one trigger. |
| [51248400925](https://github.com/zarc-labs/OAIF/actions/runs/51248400925) | `715fecd7b91b66d9e73139e5bd62141bd384f53c` | push to `pre-main` (the bound-correction wave: the RC-033 vocabulary gates, the publication-bound corrections after owner decision F-8, and the retirement of the "949 of 1,011" present tense), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `158301501568` (`Required consolidated verification verdict`) reports `Ran 1011 tests in 175.579s` then `OK`, and that job's retained log contains no `FAIL: ` line, no `ERROR: ` line and no `##[error]` line, read from the log on 2026-12-23. All 24 steps of that job are recorded `success` -- the frozen-inventory check through the CLI, the consolidated campaign, the wheel and sdist build at the checked-out revision, the byte-reproducibility measurement, the installed-scope smoke in a throwaway environment, and the assembly, retention, archiving and publication of the evidence. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`, attempt 1; created 2026-12-23T04:36:01Z, updated 2026-12-23T04:40:21Z. Until the 2026-12-23 re-pin over the record-truth wave the freeze record cited this run as `last_settled_verdict_run`, with `last_settled_verdict_tests` 1011 at the revision above, which was the first citation in this lineage that covered every method the frozen tree defines: the census at that revision is 1,011 `def test_` across 75 `tests/test_*.py` modules, so no gate added by RC-035 or RC-033 sits outside the attested set. `verdict_at_source_revision` stays `false` and `verdict_revision_relation` reads `STRICT_ANCESTOR_OF_FROZEN_REVISION`, because a manifest cannot cite a verdict at its own tip. The sibling runs of the same push -- measured coverage 51248400964 and the `Push on pre-main` lane 51248399395 -- both concluded `success` and are named without links because one ledger row carries one run. One run carries one trigger. |
| [51250672324](https://github.com/zarc-labs/OAIF/actions/runs/51250672324) | `76afb036529540efb9333866452a061f21946865` | push to `pre-main` (the ledger row for 51248400925, the retention citation and the manifest re-pin over `688bdc6`, which the `715fecd` re-pin had left unpinned), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `158309020124` (`Required consolidated verification verdict`) reports `Ran 1011 tests in 186.381s` then `OK`, and `gh run view 51250672324 --log` contains no `##[error]` line, read on 2026-12-23. CPython 3.12.16 on `ubuntu-24.04`, Node `v22.23.5`, attempt 1; created 2026-12-23T04:51:07Z, updated 2026-12-23T04:55:55Z. Until the 2026-12-23 re-pin over the temp-hygiene wave the freeze record cited this run as `last_settled_verdict_run`, with `last_settled_verdict_tests` 1011 at the revision above. This row exists because `688bdc6` landed after the previous re-pin and the manifest it left behind did not digest it: `python -m oaif baseline-verify` refused on `conformance/statement-map.md` before this wave, which is the freeze gate reporting a stale attestation rather than a changed contract. `verdict_at_source_revision` stays `false` and `verdict_revision_relation` reads `STRICT_ANCESTOR_OF_FROZEN_REVISION`. Sibling runs of the same push -- measured coverage 51250672285 and the `Push on pre-main` lane 51250671240 -- both concluded `success` and are named without links because one ledger row carries one run. One run carries one trigger. |
| [51252273527](https://github.com/zarc-labs/OAIF/actions/runs/51252273527) | `5a19804c0a21ad330c5efc946483e2e3e772bb08` | push to `pre-main` (the record-truth wave: five repaired census claims, the grammar's own stale self-census and the re-pin over them), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job reports `Ran 1011 tests in 184.976s` then `OK`, read from `gh run view 51252273527 --log` on 2026-12-23, with no `##[error]` line. CPython 3.12.16 on `ubuntu-24.04`, attempt 1; the run opened 2026-12-23T05:01:37Z and settled 05:06:06Z. This is the settlement `main` was fast-forwarded to on 2026-12-23: `git ls-remote origin refs/heads/main` and `refs/heads/pre-main` both answer `5a19804c0a21ad330c5efc946483e2e3e772bb08`, so the default branch now carries a manifest that digests every committed byte at its own revision and a suite that ran whole. The freeze record cited this run as `last_settled_verdict_run`, with `last_settled_verdict_tests` 1011 at the revision above, until the re-pin recorded two rows below moved the citation. `verdict_at_source_revision` stays `false` and `verdict_revision_relation` reads `STRICT_ANCESTOR_OF_FROZEN_REVISION`. Sibling runs of the same push -- measured coverage 51252273635 and the `Push on pre-main` lane 51252272840 -- concluded `success` and are named without links because one ledger row carries one run. One run carries one trigger. |
| [51255544957](https://github.com/zarc-labs/OAIF/actions/runs/51255544957) | `fd97303053ee0f0421083d5ba4f987e7fa3143a2` | push to `pre-main` (the temp-hygiene and TCK wave: the RC-110 pairing gate, the TCK entry-point cases and the manifest re-pin over them) | completed, conclusion `failure`; its one job reports `Ran 1013 tests in 184.957s` then `FAILED (failures=3)`, read from `gh run view 51255544957 --log` on 2026-12-23. All three were derived censuses over prose this wave added, not checker defects: `tests/test_status.py` refused the surface a directory citation in this file published (citing `` `oaif/` `` publishes every member, 53 artifacts), `tests/test_cli_surface.py` refused the new module that was in neither the portable loop nor the declared exclusions, and `tests/test_evidence_classes.py` refused the static-tree module left unrecorded. Repaired at the next revision, whose row follows |
| [51259521928](https://github.com/zarc-labs/OAIF/actions/runs/51259521928) | `03ff38262cffa96ef96c16754d59ea0b8f62a4d3` | push to `pre-main` (the extension-generator wave: the RC-086 and RC-087 repairs, the four generator gates and the register and manifest re-pin over them) | completed, conclusion `success`; its one job reports `Ran 1017 tests in 242.504s` then `OK`, read from `gh run view 51259521928 --log` on 2026-12-23, on CPython 3.12.16 on `ubuntu-24.04`; that log contains no `FAIL: ` line, no `ERROR: ` line, no `FAILED (` line and no `##[error]` line. The 1017 equals the `def test_` census this file publishes, so the two counting forms agree at this revision. This is the settlement `main` was fast-forwarded to on 2026-12-23: `git ls-remote origin` returned the same 40-hex for `refs/heads/main`, `refs/heads/pre-main` and `refs/heads/4.0.0`. Until the re-pin at `3b94f04` the freeze record cited `51259521928` from this revision onward, superseding `51252273527` |
| [51314115498](https://github.com/zarc-labs/OAIF/actions/runs/51314115498) | `d71e20453e1c5d3819fa8f6a04a34c50b540269c` | push to `pre-main` (the published-surface narrowing, the census re-pin, the normative-status re-derivation and the manifest re-pin over them), workflow `OAIF candidate verification` | completed, conclusion `failure`; its one job `158520574247` (`Required consolidated verification verdict`) reports `Ran 1048 tests in 192.868s` then `FAILED (failures=1, errors=2)`, read from that job's own log on 2026-12-23 over the 2,652,303-byte download, where exactly one `##[error]` line appears -- the process exit, not a cluster. CPython 3.12.16 on `ubuntu-24.04`, attempt 1; created 2026-12-23T10:52:29Z, updated 2026-12-23T10:57:07Z. One defect, arriving through two gates and one generator: the estate-wide trailing-slash sweep did not stop at the governance corpus, so twelve directory spans inside normative prose were flattened -- 8 in `specification/extensions.md`, 3 in `specification/requirements.md`, 1 in `specification/architecture.md` -- and that first document is the criteria pin `extensions/register.json` carries outside its own tree. `oaif/extensions.py:554` therefore refused `DIGEST_DISAGREES` in both extension tests, and `tests/test_extension_generator.py` measured a different pin than the committed register. The repair is the generator rather than an edit: `python build_records.py` re-pinned the criteria digest to the new bytes and re-resolved four stale clause pointers in the records it writes. No normative word changed -- all eleven affected lines differ by backtick characters alone, measured over the diff with the citations re-extracted -- which is exactly why this coupling is dangerous and why `governance/relocation/published-surface-budget-2026-12-23.md` records it as a class of its own. Repaired at the next revision, whose row follows. One run carries one trigger. |
| [51317565190](https://github.com/zarc-labs/OAIF/actions/runs/51317565190) | `0f60223ce71c5a3dca3039200e04a4caef23f413` | push to `pre-main` (the extension-register re-pin the narrowing required, plus the census and manifest re-pins over it), workflow `OAIF candidate verification` | completed, conclusion `success`; its one job `158532203556` (`Required consolidated verification verdict`) reports `Ran 1048 tests in 179.999s` then `OK`, read from that job's own log on 2026-12-23 over the 2,723,416-byte download, where no `FAIL: ` line, no `ERROR: ` line, no `FAILED (` line and no `##[error]` line appears -- each pattern counted separately, with `Ran 1048 tests in` as the same-block positive control at 1 hit. All 24 steps of that job are recorded `success`, so the verdict executed the suite, the wheel and sdist build, the byte-reproducibility measurement and the evidence assembly rather than skipping to a green. CPython 3.12.16 on `ubuntu-24.04`, attempt 1; created 2026-12-23T11:10:23Z, updated 2026-12-23T11:14:58Z. From the re-pin in that wave onward, superseding `51276185495`, the freeze record cited this run with `last_settled_verdict_tests` 1048 at the revision above; `verdict_at_source_revision` stays `false` and `verdict_revision_relation` reads `STRICT_ANCESTOR_OF_FROZEN_REVISION`, because a manifest cannot digest its own bytes. Of the sibling runs this push dispatched, CodeQL 51317561384 concluded `success`; the measured-coverage run 51317565284 was still in flight when this row was written and is named as dispatched, not as evidence. One run carries one trigger. |
| [51321299159](https://github.com/zarc-labs/OAIF/actions/runs/51321299159) | `505e1a5d3d924b64796e0f58f1d8c9e8a638da26` | push to `pre-main` (the two ledger rows above and the two surface-record rows they required, with the census re-pin and the manifest re-pin over them), workflow `OAIF candidate verification` | completed, conclusion `failure`; its one job `158544952476` (`Required consolidated verification verdict`) reports `Ran 1048 tests in 274.476s` then `FAILED (failures=3)`, read from that job's own log on 2026-12-23 over the 2,653,486-byte download, where exactly one `##[error]` line appears -- the process exit, not a cluster. CPython 3.12.16 on `ubuntu-24.04`, attempt 1; created 2026-12-23T11:30:08Z, settled 11:35:57Z. One coupling, three subTests, and no defect in the narrowing: the re-pin in the row above moved the freeze record's citation to run `51317565190`, and the three provenance cells of `governance/evidence-retention.md`, which restate `last_settled_verdict_run`, `last_settled_verdict_tests` and `last_settled_verdict_revision` so that a reader after the artifact window expires can still see what the record claimed, still read `51276185495` / 1017 / `b3ee4be6`. `test_evidence_retention.test_record_provenance_rows_equal_the_freeze_record` therefore refused each field once -- `'51276185495' != '51317565190'`, `'1017' != '1048'` and the revision pair -- while the other 1,045 methods passed, so the increment itself was sound and the derived-record chain had one link missing. That link is now part of the standing order, which reads content, census, normative-status, retention provenance, manifest. Repaired by the re-pin whose row follows. One run carries one trigger. |
| [51276185495](https://github.com/zarc-labs/OAIF/actions/runs/51276185495) | `b3ee4be66669e742033a3a48876c42e82519b568` | push, workflow `OAIF candidate verification`, the ref moving being `refs/heads/4.0.0` | completed, conclusion `success`; its one job `158392509740` (`Required consolidated verification verdict`) reports `Ran 1017 tests in 196.821s` then `OK`, read from the job log on 2026-12-23; that log contains no `FAIL: ` line, no `ERROR: ` line, no `FAILED (` line and no `##[error]` line -- counted over the 2,723,368-byte download, each pattern separately. `Python 3.12.16` on `ubuntu-24.04`, attempt 1; the run opened 2026-12-23T07:28:08Z and its job settled 07:33:24Z. Two sibling runs of the same workflow at the same revision concluded `success` and are named without links because one ledger row carries one run: 51276185163 is the same workflow on the push that moved the default branch, and 51272696499 is the earlier push of the same commit to the integration branch. `main`, `pre-main` and `4.0.0` all answered `b3ee4be66669e742033a3a48876c42e82519b568` on the remote when this row was measured on 2026-12-23, so it was then the settlement the default branch carried; the narrowing wave has since moved `pre-main` alone to `0f60223ce71c5a3dca3039200e04a4caef23f413`, the revision of the row above, while `main` and `4.0.0` stayed at this one until the promotion recorded two rows below rejoined all three refs on 2026-12-23. From the re-pin at `3b94f04` onward, superseding `51259521928`, the freeze record cited this run with `last_settled_verdict_tests` 1017 at the revision above; `verdict_at_source_revision` stayed `false` and `verdict_revision_relation` read `STRICT_ANCESTOR_OF_FROZEN_REVISION`, because the commits between `b3ee4be` and that manifest were content the record digested but no hosted run had yet executed. One run carries one trigger. |
| [51324842402](https://github.com/zarc-labs/OAIF/actions/runs/51324842402) | `3ad02586d0d127b2b7e91409037bda42ce0dcc2e` | push to `main` (the promotion of the reviewed tip, workflow `OAIF candidate verification`) | completed, conclusion `success`; its one job `158556975871` (`Required consolidated verification verdict`) reports `Ran 1048 tests in 192.451s` then `OK`, read from that job's own log on 2026-12-23 over the 2,731,511-byte download, where no `FAIL: ` line, no `ERROR: ` line, no `FAILED (` line and no `##[error]` line appears -- each pattern counted separately, with `Ran 1048 tests in` as the same-block positive control at 1 hit, and the same four patterns re-counted on the failed run in the row above as 1/1/1/1 to prove the patterns are load-bearing rather than vacuous. All 24 steps of that job are recorded `success`, so the verdict executed the suite, the wheel and sdist build, the byte-reproducibility measurement and the evidence assembly. `Python 3.12.16` on `ubuntu-24.04`, attempt 1; created 2026-12-23T11:49:06Z, updated 11:54:11Z. As of the re-pin in this same wave the freeze record cited `51324842402`, superseding `51317565190`, with `last_settled_verdict_tests` 1048 at the revision above; `verdict_at_source_revision` stays `false` and `verdict_revision_relation` reads `STRICT_ANCESTOR_OF_FROZEN_REVISION`, because the two documentation commits this wave adds after this revision are records the manifest digests and no hosted run had executed when the record was written. As of 2026-12-23 that citation is itself superseded by the CI-repair re-pin recorded in the rows below, which reads run `51399055929` at `c2bd654a87ec7819e726f3ec07298935c7eec62a`; the observation above is kept as the record of what was measured on 2026-12-23 morning rather than rewritten. Of the sibling runs this push dispatched, the measured-coverage run and the Pages publication run concluded `success`; Pages publication is recorded as an event, not as verification of the tree. One run carries one trigger. |
| [51324847512](https://github.com/zarc-labs/OAIF/actions/runs/51324847512) | `3ad02586d0d127b2b7e91409037bda42ce0dcc2e` | push to `4.0.0` (the same tree on the release-lane ref, workflow `OAIF candidate verification`) | completed on attempt 2, conclusion `success`; its one job `158564515884` reports `Ran 1048 tests in 191.928s` then `OK`, read from that job's own log on 2026-12-23 over the 2,731,283-byte download, where no `FAIL: ` line, no `ERROR: ` line, no `FAILED (` line and no `##[error]` line appears, each counted separately against the same-block positive control, and 24 steps recorded `success` with steps 15 to 17 `skipped` by the workflow's own event gate rather than by cancellation. `Python 3.12.16` on `ubuntu-24.04`; created 2026-12-23T11:49:07Z, updated 12:05:56Z. Attempt 1 of this same run concluded `cancelled`, and that is recorded here because a cancelled row is evidence about neither the suite nor the tree: its step 14 had already printed `Ran 1048 tests in 162.752s` then `OK` at 11:59:23.552Z, and the `##[error]The operation was canceled.` annotation follows 368 ms later at 11:59:23.920Z. The eviction theory was tested and rejected -- `.github/workflows/verify.yml` sets `cancel-in-progress: false` on a group keyed per `github.ref`, precisely so that a required context is never left without a success to merge on, and only two runs of that workflow exist in the window, so no newer run can have taken the group; the acting session's command history contains no cancel request. The cancellation therefore came from an actor outside it, and the row was redirected by rerun rather than by relaxing anything. One run carries one trigger. |
| [51335583974](https://github.com/zarc-labs/OAIF/actions/runs/51335583974) | `8428d5e9128232d615bc0a6741455181471a0a22` | push to `main` (workflow `OAIF candidate verification`) | completed, conclusion `success`; its one job `158593521815` (`Required consolidated verification verdict`) reports `Ran 1048 tests in 187.307s` then `OK`, read from that job's own log on 2026-12-23 over the 2,731,275-byte download. No `FAIL: ` line, no `ERROR: ` line and no `FAILED (` line appears, each pattern counted separately, with `Ran 1048 tests in` as the same-block positive control at 1 hit. All 24 steps of that job are recorded `success`. `Python 3.12.16` on `ubuntu-24.04`, attempt 1, started 2026-12-23T12:45:42Z, completed 12:50:19Z. The `def test_` census derived from this revision's `tests/test_*.py` is 1048, so the reported figure is the collected suite rather than a slice of it. Two sibling runs settled at the same revision from the same pushes: `51333927009` on `pre-main` (job `158587883683`) and `51335588978` on `4.0.0` (job `158593539858`), both conclusion `success`; one run carries one trigger, so this row is the `main` one. Back-filled 2026-12-23 in the CI-repair fold, whose predecessor ledgered up to `3ad0258` and no further. A green hosted verdict records that the suite ran at this revision and is not an approval, an independent review, a qualification or a release decision. |
| [51341460217](https://github.com/zarc-labs/OAIF/actions/runs/51341460217) | `af9336d51a8099b9d1e7917895aee33b5acb6589` | push to `main` (workflow `OAIF candidate verification`) | completed, conclusion `success`; its one job `158613512169` (`Required consolidated verification verdict`) reports `Ran 1048 tests in 193.592s` then `OK`, read from that job's own log on 2026-12-23 over the 2,731,511-byte download. No `FAIL: ` line, no `ERROR: ` line and no `FAILED (` line appears, each pattern counted separately, with `Ran 1048 tests in` as the same-block positive control at 1 hit. All 24 steps of that job are recorded `success`. `Python 3.12.16` on `ubuntu-24.04`, attempt 1, started 2026-12-23T13:15:57Z, completed 13:20:57Z. The `def test_` census derived from this revision's `tests/test_*.py` is 1048, so the reported figure is the collected suite rather than a slice of it. The `pre-main` landing at this revision settled earlier as `51339934240` (job `158608311543`) and the `4.0.0` copy as `51341466355` (job `158613533536`), both conclusion `success`; neither is a second verdict about one push, each is its own trigger. Back-filled 2026-12-23; the non-claim in the row above applies here unchanged. |
| [51343245591](https://github.com/zarc-labs/OAIF/actions/runs/51343245591) | `21c8cbdac2589d02bfb44b3e4ee86474d8d8b535` | push to `main` (workflow `OAIF candidate verification`) | completed, conclusion `success`; its one job `158619647127` (`Required consolidated verification verdict`) reports `Ran 1048 tests in 220.470s` then `OK`, read from that job's own log on 2026-12-23 over the 2,731,377-byte download. No `FAIL: ` line, no `ERROR: ` line and no `FAILED (` line appears, each pattern counted separately, with `Ran 1048 tests in` as the same-block positive control at 1 hit. All 24 steps of that job are recorded `success`. `Python 3.12.16` on `ubuntu-24.04`, attempt 1, started 2026-12-23T13:24:59Z, completed 13:30:31Z. The `def test_` census derived from this revision's `tests/test_*.py` is 1048, so the reported figure is the collected suite rather than a slice of it. Siblings at the same revision: `51341845406` on `pre-main` (job `158614840806`) and `51343245618` on `4.0.0` (job `158619646907`), both conclusion `success`. Back-filled 2026-12-23; this row records the hosted verdict and nothing beyond it. |
| [51345697022](https://github.com/zarc-labs/OAIF/actions/runs/51345697022) | `06a2948302943e924b780a64076124cd7983a967` | push to `main` (workflow `OAIF candidate verification`) | completed, conclusion `success`; its one job `158628033303` (`Required consolidated verification verdict`) reports `Ran 1048 tests in 177.529s` then `OK`, read from that job's own log on 2026-12-23 over the 2,731,230-byte download. No `FAIL: ` line, no `ERROR: ` line and no `FAILED (` line appears, each pattern counted separately, with `Ran 1048 tests in` as the same-block positive control at 1 hit. All 24 steps of that job are recorded `success`. `Python 3.12.16` on `ubuntu-24.04`, attempt 1, started 2026-12-23T13:37:10Z, completed 13:41:24Z. The `def test_` census derived from this revision's `tests/test_*.py` is 1048, so the reported figure is the collected suite rather than a slice of it. This revision is the tip `refs/heads/4.0.0` still carries as of 2026-12-23, and its two other runs settled the same way: `51344371493` on `pre-main` (job `158623542456`) and `51345696412` on `4.0.0` (job `158628030261`), both conclusion `success`. Back-filled 2026-12-23; a branch that has taken no further commit is not thereby verified at any later revision. |
| [51399055929](https://github.com/zarc-labs/OAIF/actions/runs/51399055929) | `c2bd654a87ec7819e726f3ec07298935c7eec62a` | push to `main` (workflow `OAIF candidate verification`) | completed, conclusion `success`; its one job `158813281128` (`Required consolidated verification verdict`) reports `Ran 1048 tests in 216.404s` then `OK`, read from that job's own log on 2026-12-23 over the 2,732,091-byte download. No `FAIL: ` line, no `ERROR: ` line and no `FAILED (` line appears, each pattern counted separately, with `Ran 1048 tests in` as the same-block positive control at 1 hit. All 24 steps of that job are recorded `success`. `Python 3.12.16` on `ubuntu-24.04`, attempt 1, started 2026-12-23T17:50:10Z, completed 17:55:13Z. The `def test_` census derived from this revision's `tests/test_*.py` is 1048, so the reported figure is the collected suite rather than a slice of it. Its `pre-main` sibling `51399056167` (job `158813282653`) settled `success` at the same revision. This is the last settled `success` verdict on the chain this fold builds on, and the freeze record cites `51399055929` from the re-pin in this fold onward, with `last_settled_verdict_tests` 1048 at the revision above; `verdict_at_source_revision` stays `false` and `verdict_revision_relation` reads `STRICT_ANCESTOR_OF_FROZEN_REVISION`, because the records this fold lands after this revision are digested by the manifest and no hosted run had executed when it was written. Back-filled 2026-12-23; this row records the hosted verdict and nothing beyond it. |
| [51420982135](https://github.com/zarc-labs/OAIF/actions/runs/51420982135) | `521eff86a55301d4349b7ec34e5dddcaa1472520` | push to `main` (workflow `OAIF candidate verification`) | completed, conclusion `failure`; its one job `158889220332` (`Required consolidated verification verdict`) reports `Ran 1056 tests in 194.316s` then `FAILED (failures=15)`, read from that job's own log on 2026-12-23 over the 2,719,301-byte download. `Python 3.12.16` on `ubuntu-24.04`, attempt 1, started 2026-12-23T19:38:07Z, completed 19:42:58Z. The `def test_` census derived from this revision's `tests/test_*.py` is 1056, so the reported figure is the collected suite rather than a slice of it. Here `FAIL: ` counts 15, `ERROR: ` counts 0 and `FAILED (` counts 1, each pattern counted separately, with `Ran 1056 tests in` as the same-block positive control at 1 hit. The single `##[error]` line is `Process completed with exit code 1.` from the campaign step itself, so the job has one failing step and five `skipped` downstream steps (the wheel and sdist build, the byte-reproducibility measurement, the installed-scope smoke and two post steps), which makes the build and reproducibility limbs of this run untested rather than passing. The `def test_` census derived from this revision's `tests/test_*.py` is 1056, eight methods above the 1048 the row above reports -- the layer-reader controls and their neighbours that owner decision G-3 arrived with -- so the run collected the whole suite. The 15 failures name five families: readers that scanned one root after G-3 moved the native lane into `tools/` (`test_cli_portable_matrix_accounts_for_every_test_module` for `test_binding_catalog`, `test_native_slice_ceremony`, `test_spec_claims` and `test_version_authority`, plus `test_resource_non_claim_is_stated_and_supported`, `test_spec_named_dialects_have_a_schema_and_a_validator`, `test_native_import_state_is_restored_in_the_same_slice` and `test_native_mpi_session_is_one_finalize_guarded_process`); two crosswalk limbs whose anchors still named `collection-4.0.0/`; two record-key claims on the native quarantine record; one completion-register reach limb and one traceability citation census; and `test_published_surface_stays_inside_its_early_warning_margin`, the owner-decision limb this fold does not repair. Each of the fourteen non-surface failures is repaired in the commits this fold lands and was re-verified against the shipped reads statically, not by a local run; the surface limb stays red by design pending owner decision F-11, and no cap, ceiling or assertion was weakened to move it. This row is the measured reason the fold exists: the promotion of `521eff8` to `main` carries a red consolidated verdict. |
| [51421059057](https://github.com/zarc-labs/OAIF/actions/runs/51421059057) | `521eff86a55301d4349b7ec34e5dddcaa1472520` | push to `pre-main` (workflow `OAIF candidate verification`) | completed, conclusion `failure`; its one job `158889486583` (`Required consolidated verification verdict`) reports `Ran 1056 tests in 217.400s` then `FAILED (failures=15)`, read from that job's own log on 2026-12-23 over the 2,719,040-byte download. `Python 3.12.16` on `ubuntu-24.04`, attempt 1, started 2026-12-23T19:38:30Z, completed 19:43:28Z. The `def test_` census derived from this revision's `tests/test_*.py` is 1056, so the reported figure is the collected suite rather than a slice of it. Here `FAIL: ` counts 15, `ERROR: ` counts 0 and `FAILED (` counts 1, with `Ran 1056 tests in` as the same-block positive control, and the job has the same one failing step plus five skipped downstream steps as its `main` sibling. Stripping each log's timestamp prefix and sorting the `FAIL: ` lines, `diff` between the two files returns no output: the runs report the identical 15-name set, so the `pre-main` push attests nothing its `main` sibling did not already attest. Ledgered rather than dropped because a record that keeps only the greens is not a record of what the hosted pipeline did. |

Recorded 2026-12-22, because three runs dispatched at `ba001f4e1bd1524ddfc68f42eb0a5d1c5bc9d67e` all failed and the cause was this ledger's own omission rather than a defect in the increment: the engineering-identifier re-pin moved the citation named above without adding its row, so `tests/test_freeze_integrity.py::test_fi_cited_verdict_is_one_ledger_row_in_the_pinned_lineage` and `tests/test_spec_claims.py` both refused the record. Run 51086019672 (push) and run 51086041161 (pull request) each failed in their single job at that assertion, and the portable matrix run 51086041074 failed on its eight non-macOS legs with the same three messages. The 929 tests ran and passed in all three; nothing in the increment was implicated. The rows above now record the cited run, and the re-pin following this paragraph carries the corrected documentation.

Recorded 2026-12-21, because the rows above do not measure the gate this landing was for:
`.github/workflows/verify-typing.yml` declares `pull_request` and `workflow_dispatch` and no
`push` trigger, so no run in this ledger -- including both rows immediately above -- says anything
about the typed-boundary check. That check runs separately, and it had never passed. At
`0d869fc17cbb0fdb4aede50f784072309e3a2edb`, run 50690535306 job `156416544836` reports `Found 45
errors in 3 files (checked 10 source files)`; at `833f7f10480d9732f0c1c2c2d37532d46a919ddc`, run
50693508246 job `156425942974` reports the same figure for the same scope, both read from their own
job logs on 2026-12-21. The equality of the two is the reason for recording both: the #339 landing
changed packaging, gate and governance files and no signature, so the later red is the residue that
workflow's header already declares rather than a regression its merge introduced. Measured at the
second revision, all 45 findings carry `[no-untyped-def]` and fall 12 in `oaif/value.py`, 28 in
`oaif/qualification.py` and 5 in `oaif/__main__.py`. A green there claims that the ten modules in
that job's declared scope carry complete signatures under its own flags; it claims nothing about the
remaining modules of the package that header enumerates as unannotated, and nothing about qualification,
review or release.

Recorded 2026-12-21, as a dated sibling of the block above rather than a rewrite of it: the typed-boundary
check has since passed. At `1d35c55d7d7e8ced61033ea1fce37e3ffc903cad`, pull request #340's run 50700116231
job `156446797407` reports `Success: no issues found in 10 source files` and `mypy reported 10 checked files
against a declared scope of 10` under `mypy 2.5.0`, read from that job's own log; the 45 `[no-untyped-def]`
findings the block above measures are closed by the annotations this tree now carries, and the workflow's own
header still declares the modules out of its scope untyped. The portable authoring matrix for the same head,
run 50700115976, settled with all 12 legs `success`. Neither figure qualifies a release: the check is a scope
statement about signatures, not a verdict on qualification, review or release.

The `main` and `pre-main` tips at the time these rows were written are `e817861d088f`
(the merge of #247, promoted by fast-forward) and `da2ad0d93604974a5d5b` (the merge of
#249) respectively; `da2ad0d93604974a5d5b` is the settled premise the freeze record below
cites (`last_settled_verdict_run` 50471597974, `last_settled_verdict_tests` 408), measured from that run's own job
log. The 408 methods are 387 plus the 21 `test_we_*` wire checks, and the suite has no
skips, so all 21 execute.

Recorded 2026-12-19, as a dated sibling of the paragraph above rather than a correction of
it: both `main` and `pre-main` stood at `eb13d1b58255692efd59f9bc05216fd3713722ec`, and the
freeze record then cited `last_settled_verdict_run` 50479745799 with `last_settled_verdict_tests` 426 after the
restored `.github/dependabot.yml` forced a re-pin (`test_exact_frozen_inventory` requires
one row per tracked file except the record itself). That citation is a measurement of run
`50479745799`, which settled `success` on `eb13d1b58255692efd59f9bc05216fd3713722ec`; it is
not a verdict on the Dependabot restoration itself, whose settled verdict is the
`pull_request` run on its own head. A Dependabot configuration authorises pull requests
only: it grants no review, approval, certification or release authority, and it does not
change the `release_authorization: NOT_GRANTED` state of the release gates.

Recorded 2026-12-19, as a further dated sibling rather than a correction of either paragraph
above: on the audited revision `9fedd057edb2d2a7e799dfa4d34f5c1c2d926434` the consolidated
verification workflow ran once per branch push, `pre-main` as run 50486234170 and `main` as run
50486247927, each `completed` with conclusion `success` and each reporting 426 methods from its
own job log. Those two run IDs are the only runs this file attributes to that revision, and the
rows above keep the run IDs measured for their own revisions. Nothing here infers that a run on
another branch or workflow was absent, and no run is cited as attesting a revision it did not
execute.

Recorded 2026-12-19, as another dated sibling: the freeze record then cited `last_settled_verdict_run`
50519126537, `last_settled_verdict_tests` 501 on `ea7f1123dbc5cd55e59a1c56c21a2c737c4767a2`, which was
the review-remediation head a settled `success` verdict had actually executed, and the relation to the
frozen revision was recorded as `STRICT_ANCESTOR_OF_FROZEN_REVISION` rather than as a verdict on the
commits that followed it. That citation is superseded rather than corrected: the record regenerated on
this branch cites the settled run 50524537100 with 508 test methods on
`8fcb287e21dae3fbe30e9f6a0f45bc653fc6441c`, whose own row is above, and keeps the same relation. Six
Code Scanning alerts stood open on `main` when this was written. Re-measured with
`gh api repos/zarc-labs/OAIF/code-scanning/alerts?state=open` on 2026-12-19 there are still six, all
reported by CodeQL 2.27.7: five `py/polynomial-redos` against `oaif/value.py` and `oaif/contract.py`,
and one `py/overly-large-range` against `oaif/contract.py` created after this paragraph was first
written, so the count alone does not describe the rule mix; measured on this tree the flagged patterns are
near-linear (about 9ms for a 128k-character token, not the hundreds of milliseconds a quadratic
match costs), and every documented intake path already capped an endpoint at 80 characters, so the
defect was that two callers reached `exact()` without passing through that cap and the bound was a
convention among callers instead of a rule of the checker. The cap now belongs to `exact()`. The
alerts themselves are not closed by this file: dismissing a security alert is an owner disposition,
and no penetration test, denial-of-service measurement or independent security audit is claimed or
run here. Nothing in this paragraph is an approval, a qualification or a release decision.

Recorded 2026-12-19, as another dated sibling: both `main` and `pre-main` stood at `b1d721e348dc8dc9dfbd6c7882aa7d2bedc3ef2e`, the merge commit of #263, which the promotion reached by fast-forward from `9fedd057edb2d2a7e799dfa4d34f5c1c2d926434` (measured as `behind: 0` and `ahead: 10` between those revisions, so no commit was rewritten). The two verification run IDs above are the only runs this file attributes to that revision, each read from its own job log, and the 503 methods agree with the suite census derived from this tree's `tests/test_*.py` at that revision. The freeze-hardening branch descends from that revision with its own commits on top, so the record it regenerates cites the ancestor verdict and records `STRICT_ANCESTOR_OF_FROZEN_REVISION`: the green run attests the revision it executed and nothing after it. No claim is made that these bytes were verified until the landing verdict settles on them.

Recorded 2026-12-19, as another dated sibling: the freeze-hardening wave merged as `7bbb1e49154ac7ad8de3b6b069b14d4da4d27aca`, whose tree is byte-identical to the reviewed head `122cf1fc42e55d2e89fd08148eba3fd7be6ad641` (the merge adds no content, measured as an empty `git diff --stat` between them), and both `main` and `pre-main` stand at it. Run 50523527879 settled `success` there with 508 methods, which agrees with the suite census derived from that tree's `tests/test_*.py`; the freeze record regenerated on this branch cites that run as `last_settled_verdict_run`, so the attested verdict now covers the reviewed code rather than only its parent. The record still cannot cite a verdict on its own bytes: the manifest is itself a pinned file, so it is written after the run it may cite and the relation is recorded as `STRICT_ANCESTOR_OF_FROZEN_REVISION`. That self-reference is a property of the design, not a gap this paragraph closes, and no release, approval or qualification authority is claimed.

Recorded 2026-12-19, as another dated sibling: #265 merged as `8fcb287e21dae3fbe30e9f6a0f45bc653fc6441c` and both `main` and `pre-main` stand there, so runs 50524505704 and 50524537100 are the settled verdicts on the tree that carries this ledger's rows up to and including them. The workflow-hygiene branch cites 50524537100: the strongest citation available is one revision behind its own record, because the manifest is itself a pinned path. The frozen tree and the attested commit now differ by governance prose and the three workflow header lines only, and no dependency, schema, catalog entry or test changed. Nothing here is an approval, a qualification or a release decision.

Recorded 2026-12-19, as another dated sibling: #266 merged as 73f293296198088fc2fa6034ed0243cfb2b29f54, and both `main` and `pre-main` stand there; the merge adds no content, measured as the two revisions sharing the tree `e5ab96845e336dfffad86c69f10dbd1db396a370` and an empty `git diff --stat` between them. Runs 50530619798 (`pre-main`) and 50530665227 (`main`) settled `success` there, each reporting 508 methods from its own job log, and the Pages publication 50530665414 leaves the live `status.json` at that revision. The native-interchange branch cites 50530665227: the strongest citation available is still one revision behind its own record, because the manifest is itself a pinned path, so the relation stands as `STRICT_ANCESTOR_OF_FROZEN_REVISION` and no claim is made that these bytes were verified until the landing verdict settles on them. Nothing here is an approval, a qualification or a release decision.

Recorded 2026-12-19, as another dated sibling: #267 merged as 4ed1ef930a335d58cc54138ddb0fc0205252e1a9 and both `main` and `pre-main` stand there; the merge adds no content, measured as the merge commit and the reviewed head sharing the tree `99c42cc2482c6410122ab02718489ca612973cd3` with an empty `git diff --stat` between them, and the promotion is a fast-forward (`main` was an ancestor). Runs 50533687397 (`pre-main`) and 50533725583 (`main`) each settled `success` with 508 methods read from their own job logs, the Pages publication 50533725567 deployed and the live `status.json` was re-read at this revision, and the `pull_request` run on the reviewed head 50533349505 had already settled `success` with the same 508 methods. This branch's record cites 50533725583, so the attested verdict covers the exact code shipped; the record's own bytes still cannot be attested by a run that predates them, which stays `STRICT_ANCESTOR_OF_FROZEN_REVISION` by design rather than a gap this paragraph closes. Nothing here is an approval, a qualification or a release decision.

Recorded 2026-12-19, as another dated sibling: while that record was in flight, #268 merged as c071ddf18bcafaa94663b8ec06dd10e113f70736, the merge commit of the head 928874b97ddf7880f716ca869ba564623f84de40 that declared the license on `.github/dependabot.yml` and re-pinned the inventory for it. This branch absorbed that landing by merge so that one branch, rather than two, carries the regenerated record. Two places where the repository restated a bound it already declared were corrected on the same branch: an explanatory paragraph in `.gitignore` had lost its comment markers on its continuation lines, so those sentences were live ignore patterns that `git check-ignore` resolved candidate paths against, and the hexadecimal argument limit in the `wire-decode` branch of the CLI was a literal rather than twice the payload bound that `oaif/wire.py` reads from `schemas/wire-plan.schema.json`, so the accepted length no longer drifts from the document it enforces. The cited ancestor run did not execute those two corrections; the settled verdict on this branch's own head does, and the landing rows that follow record it. Nothing here is an approval, a qualification or a release decision.

Recorded 2026-12-19, as another dated sibling: while that branch was in flight, #257 merged as `1635aede103b2c77c02c3c53629b531d5c26f610` and `main` was promoted to the same revision by fast-forward, so this Dependabot PyYAML pin carries no content the branch had not already proposed. Runs 50535563026 (`pre-main`) and 50535818018 (`main`) each settled `success` with 508 methods read from their own job logs, and the Pages publication 50535818029 deployed with both of its jobs `success` and the live `status.json` re-read at that revision. The record regenerated on this branch cites 50535818018, the strongest citation available: it is one revision behind the record's own bytes because the manifest is itself a pinned path, so the relation stands as `STRICT_ANCESTOR_OF_FROZEN_REVISION`. The row for 50534265292 above keeps its measurement and loses only the claim that this record cites it. Nothing here is an approval, a qualification or a release decision.

Recorded 2026-12-19, as another dated sibling: #269 merged as `40492e75846ef4f650565cff8275cbdeac9a1fd8` and `main` was promoted to it by fast-forward; the merge adds no content, measured as the merge commit and the reviewed head `d325ae1b655946592f8a5f3dce7be3cba2cd3202` sharing the tree `bd7ffb7c115d09a77f1c706974b506c5ff50f3b9` with an empty `git diff --stat` between them. Runs 50536929780 (`pre-main`) and 50536967491 (`main`) each settled `success`, 508 methods read from their own job logs, and the Pages publication 50536967705 deployed with both of its jobs `success`, so the live `status.json` now names that revision. This branch's record cites 50536967491, the settled verdict on the shipped tip, and keeps the same relation: the manifest is itself a pinned path, so it is written after the last run that can settle it and records `STRICT_ANCESTOR_OF_FROZEN_REVISION` rather than a verdict on its own bytes. Nothing here is an approval, a qualification or a release decision.

The `test_we_*` checks are offline reference-side checks of this checker's own producer and
consumer against one read-only `uint32` member per plan. They start no peer process, so
they do not establish cross-peer interchange, full type or interaction coverage, native SDK
qualification, runtime conformance, deployment eligibility, security, real-time behaviour
or any product acceptance; `specification/requirements.md` rows OAIF2-037, OAIF2-038 and
OAIF2-044 state the remaining scope as pending. Nothing here is an approval, an
independent review, a certification or a release decision.

The toolchain identities that the `Record native toolchain identities` step prints are
transcribed into this table from the run log when a run settles; they are the only
authority for the exact apt-provided Open MPI, HDF5 and compiler versions in effect.

### NOT RUN by the consolidated job

These are not covered by any run above and must not be inferred from a green verdict:

- Hardware-in-the-loop, real vehicle buses (CAN FD/CAN XL/LIN/FlexRay/Ethernet), ECU
  addressing and authorized diagnostic test benches: NOT RUN, no hardware is provisioned.
- Accelerators (CUDA, ROCm, OpenCL, NPU) and ONNX GPU inference: NOT RUN.
- Multi-host clusters, brokers, routers, discovery, registries, TLS and security policies:
  NOT RUN; every CI exchange is loopback, in-process or an offline fixture.
- Reproducibility of the apt-provided native libraries across runner image updates:
  NOT ESTABLISHED; those packages are distribution defaults, recorded per run, not pinned.
- Release readiness, publication, external license clearance, independent review, product
  acceptance, safety certification and adoption: NOT ESTABLISHED; see the release gates.

### Observed local blockers for the remaining campaign

Every bullet in this list is a **2026-12-18 pre-provisioning observation** taken on the local
campaign container while the expanded campaign was still being provisioned. It entered this record at
`2f67c4fbd6ff88eb0be2b911dbdf4593ed2f99de` and was not re-measured there, so it states what one host
did not have on 2026-12-18 and nothing about any later host. The re-measurement of every tool and
module named below, each row bound to the version authority that governs it, is in
[Environment record for the restricted model projections](#environment-record-for-the-restricted-model-projections-oaif-qa-017)
at the end of this file; `tests/test_environment_record.py` refuses this list if it loses that
provenance again.

- No CAN interface was returned by the local CAN link query; no actual vehicle,
  DBC vendor tool, automotive bus or OEM SDK was available.
- Tool discovery did not find rustc, cargo, protoc, flatc, capnp, mosquitto,
  vulkaninfo, nvcc, hipcc or clinfo. Python discovery did not find cantools,
  python-can, paho-mqtt, Cyclone DDS, ROS 2 rclpy, asyncua, a CoAP SDK, PyArrow,
  Avro, or asammdf before provisioning the official FlatBuffers SDK for the expanded campaign. The
  earlier discovery did not find FlatBuffers either. This is one host's 2026-12-18 environment
  inventory, not a conclusion that those technologies are unavailable worldwide, not a statement that
  every name in it is still absent, and not a present-tense claim about any other machine: measured on
  2026-12-20 at `7fe9021618068b03a61988fc03f25fdb0d47d453`, `rustc`, `cargo` and `vulkaninfo` are on
  `PATH` after all, and `flatbuffers` and `onnxruntime` import at versions the pin file does not
  state. The dated record named above gives the per-row condition.
- The installed OpenCL loader returned CL_PLATFORM_NOT_FOUND_KHR (-1001) and
  zero platforms; no actual accelerator qualification can be inferred.
- Open MPI emitted a local hwloc topology warning; the tested two-rank messages
  nevertheless completed. MCP emitted a Pydantic settings annotation warning;
  resource list/read and tool-list tests completed. These do not establish
  performance, safety, security or distributed-cluster guarantees.
- Rights-cleared target artifacts, authorized native test endpoints and
  physical hardware, where applicable, must be supplied or obtained before
  completing those campaigns. Proprietary and regional OEM requirements
  cannot be fabricated from the catalog.

The [binding program](../bindings/README.md) states the specific scope,
tooling and acceptance requirements for future admission.
Recorded 2026-12-19, as another dated sibling: #270 merged as
`b3c08d5bb539807e5af48d8fc1fd7854a5eab4ee`, which carries all six open dependency
updates (`numpy` 2.5.5, `pydantic` 2.14.4 with its `pydantic-core` 2.50.5 pair,
`cryptography` 51.0.1, `uvicorn` 0.58.0, `PyYAML` 6.0.5 and `actions/setup-node` 7.2.0)
plus the coupled `typing-inspection` move to 0.4.5, the two review residuals
(the derived published identity base in `tests/test_artifact_classes.py` and the
`artifactRef` line citation in `specification/engineering-guide.md`) and this record.
The merge is content-neutral: the merge commit's tree and the PR head's tree are both
`beb65a2271d9a0102a2b0be1f19481d30c2676d7`, so `git diff` between them is empty, and
`main` was promoted to the same revision by fast-forward rather than by a second merge.
The five Dependabot pull requests this landing supersedes (#255, #256, #258, #259, #260)
were closed rather than merged because their pin values were already present at the landed
tip, and `git rev-parse main^{tree}` equals `git rev-parse a565325^{tree}`, the tree of the
head of #270 that carries them. Closing a Dependabot pull request deletes its head branch on
the remote; the closed heads were re-read through the hosted `refs/pull/<n>/head` references
afterwards and remain reachable there, and this repository has no open pull request and no
remote branch other than `main` and `pre-main` at the time of writing. Two local branches are
deliberately kept unmerged: `chore/oaif-200-deps-integration-2026-12-19`, whose pull request
#271 was closed because every change it carries is superseded by this landing in an earlier
form, and `feat/oaif-role-views-2026-12-19`, which carries unverified work with no hosted
branch and is therefore preserved rather than merged. The superseded local rebase branches
were archived as tags under `archive/2026-12-19/` before deletion, so no revision named here
becomes unreachable through this record.

Recorded 2026-12-19, as another dated sibling: #272 merged as
`f7cda354e099d6aff147eda0c09ce04316bf0b87` and #273 merged as
`f4a3571cc2cf59c9d276fcbfabd27fae8b021646`, and `main` was promoted to each by fast-forward rather
than by a second merge. Both merges add no content, measured as the merge commit and the reviewed
head sharing a tree with an empty `git diff --stat` between the pair: `1345f5e10b9b2fdac4727cedcecd750405204113`
for #272 against its head `e1442a423368f1dbb372589d8d3e80446df480d7`, and
`08bba78e3d9dac6e7cfa33f512e1077841be9325` for #273 against its head
`bb08008f446119187e44a5d8b20109c77ca70da3`. #273 lands the role-shaped Pages views: oaif/status.py grows from 32,995 to 60,075 bytes and renders six derived audience pages under `views/` — the
obligation register, the gate-value distribution, the obligation-to-clause join, the derivation
corpus, the binding catalog as delivered and one suggestion lane — from the same derived state as
`index.html`, refusing the build if any internal link names a path the surface does not serve. Six new methods in tests/test_status.py carry the derived suite from 508 to 514, and each is cited in
the OAIF2-027 evidence column of `specification/requirements.md`, which is the mechanism that
traceability gate requires rather than a convention this record assumes.

The paragraph above that keeps `feat/oaif-role-views-2026-12-19` unmerged because it carried
unverified work is superseded by this landing and stands corrected: the work was rebased onto
`f7cda354e099d6aff147eda0c09ce04316bf0b87`, verified by the two runs tabled above, and merged as
#273. Its pre-rebase tip `b2d30153cc8ec34bb7ab785172bec62766fd16aa` left the local namespace only
after measuring that the tag `archive/2026-12-19/oaif-role-views-local` at
`d9efcd7f0c9a859d9662187a9433d048e74c7a8b` has an empty `git diff --stat` against it and carries
the oaif/status.py, tests/test_status.py and `specification/requirements.md` blobs byte-identical to
the landed tip. A scratch merge `1708db1c7b9056e3313354d14189d3d85294cb62`, which differed from the
landed head only in the generated manifest, was archived as
`archive/2026-12-19/oaif-role-views-my-resolved-merge` before its branch was deleted, and the head
of #273 is an ancestor of the merge commit that landed it, so that hosted branch's absence loses no
revision. At the time of writing this repository has no open pull request and no remote branch other
than `main` and `pre-main`, both at the revision whose settled verdict this record cites, and every
worktree in this clone is clean at it. This record cites 50540407374, the settled `main` verdict on
the shipped tip, and keeps the relation the manifest already states: the manifest is itself a pinned
path, so it is written after the last run that can settle it and records
`STRICT_ANCESTOR_OF_FROZEN_REVISION` rather than a verdict on its own bytes. Nothing here is an
approval, a qualification or a release decision.

Recorded 2026-12-20, as another dated sibling: #275 merged as `b4fb8d9440deac82afd9fe97eddfcd5581a1009b` and `main` was promoted to it
by fast-forward; the merge adds no content, measured as the merge commit and the reviewed head
`9edac4935ef8655cfb8910bd98ef1ad53e8bff35` sharing the tree `6475da2a0240a792a3e156bb14cd10facc0dfb9e`
with an empty `git diff --stat` between them. That landing is the wave-1 remaining work: the
repository-wide resource resolver and its distribution metadata, the declared profile vocabulary
with its derived schema restatements, the verdict-evidence artifact set and the grouped Dependabot
configuration, and the native refusal probes rewritten as the calls they measure. The tree it
pins is 202 tracked files over 201 manifest rows and the suite census derives 551 methods, which
is what both landing runs executed. Runs 50551865548 (`pre-main`) and 50551933233 (`main`) each
settled `success` with 551 methods read from their own job logs, and the Pages publication
50551933189 deployed with both of its jobs `success`, so the live `status.json` names that
revision. This branch regenerates the record on a dependency landing and cites 50551933233, the
settled verdict on the shipped tip; the manifest is itself a pinned path, so it is written after
the last run that can settle it and records `STRICT_ANCESTOR_OF_FROZEN_REVISION` rather than a
verdict on its own bytes. Fourteen of the seventeen grouped dependency rows are admitted; the
three that this tree's own pins refuse (mcp, flatbuffers and onnxruntime) are declined with the
measured reason in `requirements-verification.txt`, and each is a migration rather than a bump.
Nothing here is an approval, a qualification or a release decision.
Recorded 2026-12-20, as another dated sibling: the wave-2 structural lane lands on this branch. It
carries the native slice ceremony dispatcher folded into the wave-2 base, the schema sibling
resolver, and the test fragility lane. `oaif/contract.py` no longer restates a schema body it could
reference: one `referencing` registry is built per resolved tree, keyed on each committed file's own
`$id`, and `structural()` validates through it, so a document that names a sibling is decided by the
file that owns that body rather than by a copy that had widened `document.value` to any JSON value.
The four schemas that repeated owned bodies now reference them, the internal `$defs` dedup is kept,
and a missing sibling stays a refusal that names the file instead of a document validated against
nothing. The gate admission is the narrower form: `referencing` is allowed for `oaif/contract.py`
alone, not added to the global set. The test lane removes assertions that only held with `__debug__`
on, binds the numeric domain gates to the schema that declares the domain, reads record identity
from the surface that owns it, and gives every test module a standalone entry point.

The suite census derives 567 methods for the tree carrying this file, sixteen more than the 551 that
settled at `02753d8d63fcf219393ca31e1faf582eb343d764`, and the citation table now covers all 567.
The freeze record cited that settled run because it was the last verdict that had concluded when this
paragraph was written; the runs this revision dispatches are described here as dispatched and are not
cited as verification of these bytes. One part of the inherited work is deliberately absent: the
native dependency-pin helpers were left uncommitted in the test lane's worktree and belong to the
dependency migration lane, which is a
migration and not a bump. `mcp`, `flatbuffers` and `onnxruntime` stay pinned for the reasons written
in `requirements-verification.txt`. Nothing here is an approval, an admission, a qualification or a
release decision; the gates in `governance/release-gates.json` are unchanged by this landing.

Correction, recorded 2026-12-23. The paragraph above said the uncommitted helpers "are archived as
`rescue-F-uncommitted-2026-12-20.patch`". That is false, and not merely mis-pathed: no file of that
name exists, and no `.patch` file has existed in any revision of this repository. Measured at the
baseline this file's counts are taken against,
`git log --all --diff-filter=A --name-only -- '*.patch'` returns nothing, against the same form
returning one added path for the control `'*review-register*'`; the worktree carries no untracked file
of that name either. The bytes the sentence claimed were preserved were never committed, so the archive
it names cannot be reconstructed from this tree, and the dependency lane still has to author that pin
work rather than recover it. What the recovery actually produced is refs, not files: `git tag -l`
counts 41 tags -- 36 under `archive/`, plus `oaif-3000-merged-46d523c`, `rescue/native-pre-provenance-fix`,
`rescue/premerge-422ed0f`, `v1.0.0` and `v3.0.0` -- and `git for-each-ref refs/rescue` counts 30.
Re-measured 2026-12-23 as another dated sibling, and what moved is the qualifier, not the recovery. The
41 above was a census of one clone: `git tag -l` does not read the checked-out revision, so it cannot
report publication state, and publication state here is the remote's. Measured 2026-12-23, the clone
holds **48** tags (`git tag -l | wc -l`; 43 of them under `archive/`) while
`git ls-remote --tags origin | grep -v '\^{}' | wc -l` reports **43 published** -- 41 under `archive/`,
of which 7 are `archive/2026-12-23/*` minted after the sentence above, plus `v1.0.0` and `v3.0.0`. Five
local refs have never been pushed, and three of them are precisely the recovery markers this paragraph
names: `oaif-3000-merged-46d523c`, `rescue/native-pre-provenance-fix` and `rescue/premerge-422ed0f`,
alongside `archive/2026-12-19/oaif-role-views-my-resolved-merge` and
`archive/superseded-2026-12-19/oaif-pr208-onnx-soname`. So the recovery did produce refs -- in this
clone, and `git for-each-ref refs/rescue` still counts 30 -- but it did not publish them, and this
record's earlier standard says so: the same file re-measures a HEAD with
`git ls-remote origin refs/heads/main` rather than trusting a local ref. Nothing on the remote is absent
locally. No `v4.0.0` tag exists on either side: the ls-remote grep above returns 0 for
`refs/tags/v4\.0\.0` and 1 for the `refs/tags/v3\.0\.0` control. Pushing any of the five, or minting a
`4.0.0` tag, is an owner act and is not proposed here.
Recorded 2026-12-20, as another dated sibling: the verdict this branch dispatched at
`4697215d3563bb6f7829532f3f82d4bba1701cc7` was run `50557695989`, and it concluded `failure`. Its one
job, `156000778151`, reports `Ran 567 tests in 106.806s` then `FAILED (failures=3, errors=1)`, read
from that job's own log. Four assertions broke, and every one of them was the gate working, not the
gate being wrong, so this record describes the defects instead of the branch being merged over them.

The reference dedup removed the copy of the review value that the envelope restated, so
`tests/test_artifact_classes.py` could no longer read `properties` off `document` and errored; the
assertion is rewritten against the declaration that exists now, pinning that the document node owns
no constraints beyond prose and the pointer and that every document `value.schema.json` refuses is
refused through the envelope. The same removal exposed a second thing the old copy had hidden: three
of that module's checks validate the envelope with a plain `Draft202012Validator`, and once the
sibling became a `$ref` jsonschema resolved it by fetching the published identity from the site. The
verdict therefore judged deployed bytes for those assertions, not the bytes under test; the helper now
passes the committed registry, and running that module with `DeprecationWarning` as an error is silent,
which is how the retrieval was found. The native ceremony fold moved each slice's refusal behind the
`EXCHANGE_SLICES` table, so the by-name caller walk in `tests/test_binding_catalog.py` no longer saw
that `_matter_exchange` is reached from `matter_tlv_u32`, and `MATTER` dropped out of the pinned set
while `CUDA` and `ROCM` stayed through their by-name helper chains; the scan now reads a string-keyed
table as a dispatch edge, and only for a literal some function body spells, so an orphan entry credits
nothing and the row set it produces stays exactly the three the register declares. The new schema
module spelled two full identities in its fixtures, which is the second authority
`tests/test_version_authority.py` exists to refuse, and now reads them from `oaif.artifacts`.

The repair lands on this branch. Nothing in this paragraph is a verdict: the run the repaired revision
dispatches is described when it has concluded, and the freeze record continues to cite
`50553924545` at `02753d8d63fcf219393ca31e1faf582eb343d764` as the last settled verdict, which is an
ancestor of this revision. The suite census is unchanged at 567 methods; no test was added, removed or
renamed to make these four pass. The five assertions that compared the envelope's copy of the review
value field by field are gone, because the copy they read has been removed and they would now compare a
file with itself; what replaces them is stronger in one direction and equal in the other, since a
document the referenced schema must refuse is refused through the envelope and accepted only when the
same registry admits it. No refusal case was dropped to obtain a green result, and no gate's threshold
was moved.
Recorded 2026-12-20, as another dated sibling: the wave-2 lane is integrated. Pull request #279 merged
as `c9b66177312b0ad3120b80486e63ab7a8066b8c9` at 00:26:34Z and `main` was fast-forwarded to that same commit, so `main == pre-main`. The
merge was withheld from the first head `4697215d3563bb6f7829532f3f82d4bba1701cc7`, whose verdict `50557695989` concluded `failure`; the
repaired head `5b56a24e1007997dc82ae0c59c01601197ffe908` settled green on `50558869830` and is what merged. The ledger above carries all
six runs at their own revisions, each figure read from the job's own log rather than from a run-level
conclusion.

Recorded as a dated correction on 2026-12-20: the freeze record on the wave-2 landing cited
`50559288286` at `c9b66177312b0ad3120b80486e63ab7a8066b8c9` as the last settled verdict, which was
then a main-line verdict at the landing revision instead of an earlier ancestor. That citation made
`verdict_at_source_revision` false for the revision being pinned by construction: that file and the
re-pinned manifest were the only bytes the citation commit changed, and no verdict can cover a
revision that does not yet exist when the run starts. The suite census stayed 567 methods at
`c9b66177312b0ad3120b80486e63ab7a8066b8c9`, derived from that tree's own `tests/test_*.py`. The
record that ships here cites `50559998390` instead, whose row is above; the sentence that asserted
the wave-2 citation in the present tense was true of the record at that revision, so it is rewritten
as a dated statement rather than deleted, because the citation itself is history. Three branches and
six worktrees from the wave-2 lanes were deleted after
each tip was proven an ancestor of `main` with zero unique commits, and after the uncommitted half of the
test lane was proven byte-identical to the blobs on `archive/oaif-remF-native-pins-2026-12-20`; that
archive branch is kept deliberately, and the native dependency-pin tests it carries are the starting
point of the dependency-migration lane rather than dead work. Nothing here is an approval, an admission, a
qualification or a release decision; the gates in `governance/release-gates.json` are unchanged.

Recorded 2026-12-20, as another dated sibling: this change corrects figures in this file that drifted
out of agreement with the tree they describe, and adds a gate so they cannot drift silently again.
Four measurements, each re-derived rather than transcribed. First, the suite census: the same rule
`.github/workflows/verify.yml` applies (`^\s*def\s+(test_[A-Za-z0-9_]+)\s*\(` over `tests/test_*.py`)
derived 572 methods over 48 files at `41c7443`, the revision this correction started from, so that
snapshot sentence was current where it was measured; this change then adds one gate method,
`test_verification_record_figures_are_derived_from_the_tree`, to `tests/test_spec_claims.py`, and the
snapshot sentence ships re-derived as 573 methods over the same 48 files so the figure and the tree
move together. The 426-method pair the snapshot also names is a correctly dated record of runs
50486234170 and 50486247927 at their own revision, not a present-tense claim. Second, the dependency pins:
`requirements-verification.txt` at this tree declares `mcp==2.3.0` and `onnxruntime==1.32.0`, and
tools/native_pins.py names the `v1.32.0` header tag; the environment section and the campaign record
still said 1.21.0 and 1.30.0 because pull request #281 moved those rows at
`cf5d0b3eff45b561a86120d235439ef40c1d3cb3` and this prose did not follow. Both replacements were
confirmed present on PyPI before being written here, and the local campaign's own 1.29.0 and 1.21
observations are kept as the dated local records they are. Third, the ledger tail: the settled
consolidated verdicts at `02753d8d63fcf219393ca31e1faf582eb343d764` (`pre-main`),
`cf5d0b3eff45b561a86120d235439ef40c1d3cb3` (both branches) and
`c6965405a964c31c2531bd214cc4fa578bf07a1a` (both branches) had no rows although later runs did, so
five rows were added, each read from that job's own log, and each reported count agrees with the
census derived from that revision's `tests/test_*.py`. Fourth, the run fields of
`50559985624` and `50559998390` were re-read from the host and their branch attributions in the rows
above were swapped; both settled `success` at the same revision, which is why the swap changes no
count. The present-tense sentences that said the freeze record cites a run were rewritten as dated
statements rather than removed, and the snapshot's "last settled hosted verdicts" claim now names the
pair at `c6965405a964c31c2531bd214cc4fa578bf07a1a` instead of the pair at
`9fedd057edb2d2a7e799dfa4d34f5c1c2d926434`, which nineteen further landings on the first-parent
chain between the two had superseded by the measurement date.
`governance/design-freeze.md` carries a correction of its own: its table does not hold one row per
settled run, and the sentence that said it did is now scoped and points at this ledger. Three runs
that summary named and this ledger did not — 50425732087, 50426015758 and 50428520058 — are rows
here now, each read from its own job log. Thirty-five further settled `success` in-lineage push
runs, and one in-lineage push run that settled `failure` (run 50408664094), measured on 2026-12-20
still have no row in this ledger; they are interim and superseded landings, and this
change records that gap rather than inventing rows for it.
Nothing here is an approval, an admission, a qualification or a release decision, and no gate
changes state. The `BLOCKED` disposition is the `release_eligibility` field that `verify()` in
`oaif/baseline.py` puts in the in-memory report it returns; the freeze manifest
`governance/baseline-4.0.0.json` carries no such key -- a sentence this campaign wrote named it
there, and this correction records that the named artifact does not hold it -- and the disposition
field that record does carry is `status`, whose value read from the frozen bytes is
`FROZEN_REVIEW_CANDIDATE`.

### Environment record for the restricted model projections (OAIF-QA-017)

Recorded 2026-12-20 against revision `7fe9021618068b03a61988fc03f25fdb0d47d453`, on one Windows 11
x64 developer host reached through Git Bash, where `python` resolved CPython 3.14.10. This section
replaces no earlier paragraph: the undated tool-discovery bullet above is the record of the local
container on 2026-12-18 at `2f67c4fbd6ff88eb0be2b911dbdf4593ed2f99de`, and records in this repository
append. What changed is the tense. An inventory that says only "not found" conflates three different
conditions, and only one of them is an absence:

- `ABSENT` — the command is not on that host's `PATH`, or the distribution carries no installed
  metadata there. Nothing follows about whether the technology exists or is permitted.
- `PRESENT_OFF_PIN` — the input resolves and reports a version, and that version is not the one its
  version authority states. This is a divergence, not an absence, and it is the condition a runner
  built from `.github/workflows/verify.yml` will not reproduce.
- `PRESENT_ON_PIN` — the input resolves at exactly the version its authority states.
- `PRESENT` — used only where the repository declares no version authority at all, so presence is the
  whole of what can be observed. It never means a version was checked.

The authority for a Python distribution is its `name==version` row in `requirements-verification.txt`
(70 such rows at this revision, and `requirements.txt` is pulled in by the `-r` include on its line 41); the authority for the interpreter is the consolidated job's `python-version` input. A tool with
no row in either file has no version authority, which is an owner decision still to be taken and not
a measurement gap this lane closes.

| Declared input | Version authority | Condition measured on the host named above | How that condition was derived |
| --- | --- | --- | --- |
| `protoc` | no requirement row; a protoc reaches this tree only inside `grpcio-tools==1.86.1` | ABSENT | PATH lookup for the standalone command |
| `flatc` | no requirement row | ABSENT | PATH lookup for the standalone command |
| `capnp` | no requirement row; the library reaches this tree through `pycapnp==2.3.0` | ABSENT | PATH lookup for the standalone command |
| `nvcc` | no requirement row | ABSENT | PATH lookup for the standalone command |
| `mosquitto` | no requirement row | ABSENT | PATH lookup for the standalone command |
| `hipcc` | no requirement row | ABSENT | PATH lookup for the standalone command |
| `clinfo` | no requirement row | ABSENT | PATH lookup for the standalone command |
| `mpicc` | no requirement row; the consolidated job installs the Open MPI packages, not a pin | ABSENT | PATH lookup for the standalone command |
| `rustc` | no requirement row | PRESENT | PATH lookup; this name was reported not found on 2026-12-18 and is not absent here |
| `cargo` | no requirement row | PRESENT | PATH lookup; as above |
| `vulkaninfo` | no requirement row | PRESENT | PATH lookup; as above |
| `cantools` | no requirement row | ABSENT | installed distribution metadata |
| `paho-mqtt` | no requirement row | ABSENT | installed distribution metadata |
| `rclpy` | no requirement row | ABSENT | installed distribution metadata |
| `aiocoap` | no requirement row; the 2026-12-18 bullet names only "a CoAP SDK" | ABSENT | installed distribution metadata |
| `avro` | no requirement row | ABSENT | installed distribution metadata |
| `python-can` | `python-can==4.6.1` | ABSENT | installed distribution metadata against the requirement row |
| `cyclonedds` | `cyclonedds==11.1.1` | ABSENT | installed distribution metadata against the requirement row |
| `asyncua` | `asyncua==2.2.0` | ABSENT | installed distribution metadata against the requirement row |
| `pyarrow` | `pyarrow==26.0.1` | ABSENT | installed distribution metadata against the requirement row |
| `asammdf` | `asammdf==8.8.35` | ABSENT | installed distribution metadata against the requirement row |
| `grpcio` | `grpcio==1.86.1` | ABSENT | installed distribution metadata against the requirement row |
| `grpcio-tools` | `grpcio-tools==1.86.1` | ABSENT | installed distribution metadata against the requirement row |
| `flatbuffers` | `flatbuffers==25.2.10` | PRESENT_OFF_PIN (25.12.19) | installed distribution metadata against the requirement row |
| `onnxruntime` | `onnxruntime==1.32.0` | PRESENT_OFF_PIN (1.31.1) | installed distribution metadata against the requirement row |
| `protobuf` | `protobuf==7.37.1` | PRESENT_OFF_PIN (7.36.2) | installed distribution metadata against the requirement row |
| `CPython` | workflow python-version 3.12.16 (`.github/workflows/verify.yml`) | PRESENT_OFF_PIN (3.14.10) | the interpreter that ran the suite reports its own version |

Reading the two off-pin Python rows together with the three `PRESENT` PATH rows is the correction this
record exists to make: on 2026-12-20 this host is not missing fourteen toolchain modules, it is
missing some and holding others at versions the pin file does not state, and the 2026-12-18 bullet
listed `rustc`, `cargo` and `vulkaninfo` as not found although two of the three are ordinary Rust
toolchain installs and the third ships with the graphics driver. Over the whole file the same
measurement classified 59 of the 70 requirement rows `ABSENT`, 8 `PRESENT_OFF_PIN` (the three
`PRESENT_OFF_PIN` requirement rows named above plus `numpy`, `cryptography`, `typing-extensions`,
`click` and `scipy`) and 3 `PRESENT_ON_PIN`.

None of the figures in this table, and no condition cell in it, is asserted by the suite. A hosted
runner and a developer laptop have different environments, so a test that re-derives "protoc is
absent" would simply be wrong somewhere, and a green run would prove nothing about the candidate. What
`tests/test_environment_record.py` re-derives instead is every part of this section that a file in
this tree can decide: that each `name==version` authority cell still equals the row in
`requirements-verification.txt`, that each measured version agrees with the condition label written
beside it, that a row claiming `no requirement row` genuinely has none, that the interpreter authority
cell equals the consolidated job's own `python-version` input, that the table below names exactly the
profiles the registry declares and no others, and that the projection and restriction tokens the record
describes are the ones the code and the fixtures actually carry. The census of PATH presence and of
installed versions is re-derivable on any host by `command -v` for each name and
`python -c "from importlib.metadata import version"` for each distribution; it is reported, not
required.

| Model profile | Declared technology, read from `oaif.profile_registry.MODEL_SLICES` | Catalog entry | Checked-in fixture pair | Native tool conformance |
| --- | --- | --- | --- | --- |
| `vss_sensor_u32` | COVESA VSS synthetic scalar sensor vspec | `VSS` | `vss_sensor_u32.vspec` | NOT_ASSESSED |
| `ifex_event_u32` | COVESA IFEX core event IDL documented field subset | `IFEX` | `ifex_event_u32.yaml` | NOT_ASSESSED |
| `wot_property_u32` | W3C WoT Thing Description 1.1 | `WOT` | `wot_property_u32.json` | NOT_ASSESSED |
| `asyncapi_event_u32` | AsyncAPI 3.0.0 | `ASYNCAPI` | `asyncapi_event_u32.json` | NOT_ASSESSED |
| `dbc_signal_u32` | DBC synthetic unsigned little-endian signal subset | `DBC` | `dbc_signal_u32.dbc` | NOT_ASSESSED |
| `omg_idl_property_u32` | OMG IDL readonly unsigned long attribute | `OMG-IDL` | `omg_idl_property_u32.idl` | NOT_ASSESSED |
| `yang_leaf_u32` | RFC 7950 YANG 1.1 config false unsigned leaf | `YANG` | `yang_leaf_u32.yang` | NOT_ASSESSED |
| `wit_property_u32` | WIT component-model uint32 read function signature | `WIT-WASI` | `wit_property_u32.wit` | NOT_ASSESSED |

The eight rows above are the whole restricted set and each stays restricted: `oaif/models.py` still
emits `EXACT_RESTRICTED_PROJECTION` with `native_tool_conformance` `NOT_ASSESSED`, every plan still
carries `ONE_MEMBER_MODEL_REVIEW_ONLY`, the catalog still derives 8 model slices at
`NOT_ASSESSED_BY_REFERENCE_TOOL` with 0 fully qualified entries and the completion gate `BLOCKED`, and
this section claims no external validator run, no admitted version and no native conformance result
for any of them. The key is written in exactly two places in the assessor: the model projection at
`oaif/models.py:274-276` and the DDS native slice at `oaif/dds_types.py:41`, both `NOT_ASSESSED`, and
neither is a conformance verdict.

The audit register located this claim at `bindings/README.md:65-68`. Measured at this revision those
lines are rows of the **native** profile table (`mpi_openmpi_u32`, `mcp_resource_u32`,
`onnx_cpu_identity_u32`, `canfd_linux_abi_u32`) and say nothing about model projections. The
projection claim is the paragraph at `bindings/README.md:58`, which is the sentence that places the
files under examples/bindings/models and states that the published native schema and compiler tools
are not run for these targets; its profile table is `bindings/README.md:47-56`, the classification
sentence that an exact model projection is not a native toolchain qualification is
`bindings/README.md:45`, the emission is `oaif/models.py:274-276`, and the scope token is written at
`oaif/models.py:143`. `tests/test_environment_record.py` resolves the cited location and refuses a
citation that lands on a native-profile table row or on a line that states neither, so a pointer of
that kind cannot recur unnoticed.

What remains open, and the external artifact each leg needs:

- Pinning the native tool versions is an owner decision recorded in
  `requirements-verification.txt`. This lane changed no pin row, installed nothing, and did not choose
  a toolchain set; the four PATH tools above that carry no requirement row have no authority for a
  test to compare against until that decision exists.
- Independent positive, negative and boundary fixture corpora need the external validators themselves:
  an independent implementation of each family in the table above, at a version the owner pins, run
  against the checked-in artifact and refusing the perturbed ones. No such run is recorded here, and
  repository-authored readers are not that evidence: `oaif/models.py` checks its own projection, which
  is exactly why the register asks for an external one.
- The acceptance clause "each admitted model has external tool and fixture evidence; otherwise remains
  restricted" is therefore unmet for all eight, and they stay restricted. `release_eligibility` stays
  `BLOCKED` in the freeze verifier's own outcome (`oaif/baseline.py:218`), the release gates
  `external_binding_qualification` and `release_authorization` in `governance/release-gates.json` stay
  `NOT_RUN` and `NOT_GRANTED`, and nothing in this section is an approval, an admission, a
  qualification, an independent review or a release decision.

