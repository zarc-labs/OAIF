# Work-package accounting for the owner's 31 identifiers

Measured 2026-12-23 at `b3ee4be66669e742033a3a48876c42e82519b568` (short form `b3ee4be`), on branch
`opt/wp-accounting`. Every path, line number and count below was read from that revision with the commands
in the last section.

**What this document is.** It answers the remaining action on criterion A13 of
[`release-acceptance-matrix-4.0.0.md`](release-acceptance-matrix-4.0.0.md): the eight work-package
identifiers of the owner's section 7 that appeared nowhere in tracked markdown at the cited verdict revision.
It accounts for all 31 identifiers, not only the eight. Each row states the owner's title and DoD in the
owner's own words, copied out of the directive text rather than restated, so no DoD has been paraphrased
into something easier to satisfy.

**What this document is not.** It is not an approval, a review, a sign-off, a qualification, a conformance
result, a certification or a release decision, and it records none of those. It names no reviewer and no
review date. It asserts no liaison, endorsement, patent commitment, participation or affiliation with any
standards body, region or organisation. It states no percentage. It changes no gate value, no register
disposition and no criterion status, and it adds no row to `governance/relocation/relocation-register.csv`,
which is not this lane's to write.

## 1. The counting question

At `b3ee4be` the distinct work-package identifiers appearing in tracked markdown number 23, and the
numbers 04, 07, 11, 12, 13, 17, 18 and 23 of the owner's 31 are absent. That is the A13 finding, confirmed
rather than assumed:

```bash
git grep -o -E "WP-[0-9]{2}" b3ee4be -- '*.md' | sed 's/.*://' | sort -u | wc -l    # 23
git ls-files '*.md' | wc -l                                                        # 137 markdown files
```

The gap was an identifier gap, not a work gap. Every one of the eight has at least one tracked artifact in
this tree that addresses its subject, and two of the eight are named only in prose, in the spelling
"Work package nn" rather than `WP-nn`:

```bash
git grep -n -E "[Ww]ork package [0-9]{2}" b3ee4be -- '*.md'    # 4 hits
```

Those four hits are `governance/ownership/classification.md:4` (package 17),
`governance/ownership/regional-harmonization.md:4` (package 23),
`governance/ownership/itu-t-alignment.md:4` (package 28) and `governance/ownership/sbom-decision.md:13`
(package 16); two of the four name identifiers that the census had already counted under `WP-nn`. The other
six absent identifiers are addressed by artifacts that name no package at all. The file you are reading
closes the identifier gap by naming all 31.

## 2. The vocabulary used in the status column

The words are the ones `governance/relocation/release-readiness-scaffold.md` and
`governance/relocation/release-acceptance-matrix-4.0.0.md` already use, with the same meanings:

| Word | Meaning here |
| --- | --- |
| EVIDENCED | The exit evidence the DoD names is present and reachable from this tree at `b3ee4be` |
| PARTIAL | In-scope work exists and is verifiable, and a named limb of the DoD does not hold |
| BLOCKED | An owner act, not engineering, is the only thing that moves the row |
| NO_IN_TREE_WORK | No tracked artifact in this repository addresses the package's subject |

**No row is marked BLOCKED and no row is marked NO_IN_TREE_WORK, and both choices are findings.** Under that
definition a BLOCKED row needs an owner decision that is the only mover, and
`governance/owner-decisions-2026-12-22.md` was read whole to supply the names:

```bash
grep -icE "ipr|patent|rights|legal" governance/owner-decisions-2026-12-22.md   # 0
```

That record carries forks F-1 through F-10, D1, AR-01, N1 and N2, and it carries nothing about rights
clearance, IPR, appointment of a reviewing role, or the acquisition of an external standard. Where a limb
awaits an owner it is therefore named as a missing limb in a PARTIAL row rather than called BLOCKED on an
appointment no decision record makes. The one row where an owner act was recorded and engineering is what
remains is WP-06: fork F-4 was answered, `governance/owner-decisions-2026-12-22.md:60` states it is
implemented by nothing, and `grammar/DECISION.md:187` still reads `AWAITING_OWNER_DECISION`. That is also
why A04 of the acceptance matrix reads BLOCKED on a citation this accounting reads differently; the
disagreement is recorded here rather than resolved, because the matrix is not this lane's file to edit.

## 3. The 31 identifiers

Titles and DoDs are the owner's section 7 text, verbatim. Paths were checked with `git ls-files` and the
line numbers with `git grep` at `b3ee4be`.

| ID | Owner's title | Owner's DoD, verbatim | Where the work lives in this tree | Status | Specific missing limb | What a reader may not conclude |
| --- | --- | --- | --- | --- | --- | --- |
| **01** | WP-01 Normative/informative classification and authority | complete classification inventory, written precedence rule and a documented example of resolving an inconsistency without treating an implementation as normative by default. | `governance/adr/0001-normative-status-taxonomy.md:4` carries the id; `governance/adr/0002-authority-resolution-order.md:49` is the precedence rule; `governance/adr/0005-register-derivation.md:1` is the derivation; `governance/normative-status.json` is the inventory; `governance/authority-model.md:288` states the external-document rule | PARTIAL | ratification. `governance/adr/0001-normative-status-taxonomy.md:3` reads "Proposed (agent-authored), not ratified", and ADR-0002, 0004 and 0005 carry the same line | a classification says how a path is read today; it admits nothing and makes nothing normative |
| **02** | WP-02 Governance and contributor ladder | public governance proposal and recorded example decision. | `governance/adr/0003-approver-names.md:4` carries the id; `governance/decision-model.md:1` is the ladder; `GOVERNANCE.md:1` is the public proposal | PARTIAL | appointment. `governance/decision-model.md:31` states person slots are `VACANT`, and `governance/adr/0003-approver-names.md:52` lists the five regional liaison seats among the artifacts marked `AWAITING_OWNER_APPOINTMENT` | a proposed role is not an appointment, an endorsement, or a relationship with any body named in it |
| **03** | WP-03 Change control | one ordinary normative CR documented end to end; complete unresolved CR register and explicit approvals/limitations. | `governance/adr/0003-approver-names.md:4` and `:12` carry the id; `governance/change-control.md:1` is the process, with six change requests recorded at `:194`, `:214`, `:231`, `:242`, `:255` and `:266` | PARTIAL | disposition. `governance/change-control.md:190` states approver and approval date are `NOT_RECORDED` for every one of the six, so the end-to-end limb stops at opened | an agent-raised change request is a request, not a decision on it |
| **04** | WP-04 IPR/patent policy | reviewed licensing inventory and legal specialist disposition; no unauthorized patent commitments or assumed reliance on external policies. | `governance/ipr-policy.md:1` is the draft policy and the decision questions; `LICENSE:1` is the Apache-2.0 text; `NOTICE:1` is the notice record; research/third-party-inventory-2026-12-20/third-party-inventory.cdx.json is the machine-readable inventory; `governance/release-gates.json:14` holds `rights_clearance` at NOT_RECORDED | PARTIAL | the specialist disposition the DoD names. `governance/ipr-policy.md:9` records review status NOT_RECORDED and the IPR-contact role `VACANT`, and `governance/owner-decisions-2026-12-22.md` carries no fork on this subject (measured below) | this row lists instruments the repository tracks. It states no patent position, makes no commitment about any claim, and an inventory is not a clearance |
| **05** | WP-05 Terminology authority | glossary with term lifecycle, example approved term and ordinary documentation consistency evidence. | `governance/adr/0003-approver-names.md:4` carries the id; `governance/terminology.md:1` is the authority and lifecycle; `docs/glossary.md:1` is the existing word list | PARTIAL | the approved instance. `governance/terminology.md:8` reads `AWAITING_OWNER_APPOINTMENT` and states no term can reach `Approved` while the approver role is unfilled | a register of Draft entries is not an approved vocabulary |
| **06** | WP-06 Single normative grammar | one unambiguous normative authority, complete capability matrix, evidence for retained ordinary semantics, documented successor/limitation for every excluded capability. | `grammar/DECISION.md:1` carries the id; `grammar/capability-matrix.md:1`, `grammar/identity-token-model.md:1` and `grammar/representation-limits.md:1` are the mapping and the limit register | PARTIAL | the union grammar itself. `grammar/DECISION.md:187` reads `AWAITING_OWNER_DECISION` on section 2, while row F-4 of `governance/owner-decisions-2026-12-22.md:22` records the owner's answer and `:60` states F-4 is decided and unimplemented, so the open limb is engineering rather than an owner act | no document in this tree claims one authoritative grammar: `governance/contract-only-scope.md:41` states at `b3ee4be` that the two dialects are "not yet a unified normative grammar" |
| **07** | WP-07 Compatibility authority | complete compatibility records for claimed scope, synthetic supported/unsupported data-version examples and explicit limitations. | `governance/compatibility.json:2` is the authority block, `:8` the fail-closed rule and `:26` the record format; `conformance/clause.md:56` reads that file as its refusal source | PARTIAL | three of the nine lanes are acquisition-blocked (`autosar-capi-1-0`, `eclipse-score-1-x`, `aaos-sdv`), and `governance/compatibility.json:52` records that no licensed text for those families is held here, so the records are complete only for the six lanes with in-tree evidence | a declared compatibility row is not an interoperability result |
| **08** | WP-08 Contract manifests | schema/examples with identical canonical ordinary representations for equivalent declared input, and explicit unresolved-reference treatment. | `grammar/contract-manifest.schema.json:5` is the manifest schema and states the unresolved-reference rule; `grammar/representation-limits.md:39` and `grammar/identity-token-model.md:208` carry the id | PARTIAL | the examples half of the DoD. The schema declares no `examples` member, and no gate demonstrates two equivalent declared inputs producing identical canonical forms (measured below) | the schema's own wording at `grammar/contract-manifest.schema.json:5` is "Structural gate only" |
| **09** | WP-09 Lifecycle/deprecation | sample lifecycle record, migration guidance, and decision evidence; no mandatory removal without semantic and compatibility review. | `grammar/lifecycle.md:1` carries the id; `:33` is the twelve-month window, `:48` the migration rule and `:80` the registry | PARTIAL | the sample record. `grammar/lifecycle.md:149` states the window has never been honoured or broken because no deprecation has occurred, and `grammar/DECISION.md:150` records zero contract-class register rows behind it | an unexercised rule is arithmetic nobody has yet run |
| **10** | WP-10 Conformance clause, profiles and ICS | mapped normative statements, completed synthetic illustrative ICS and scoped evidence. | `conformance/clause.md:1` is the clause, `conformance/profiles.md:1` the profiles, `conformance/statement-map.md:1` the statement mapping, and `conformance/ics-proforma.md:156` is a completed all-NOT_OBTAINED filing | EVIDENCED | none for the evidence the DoD names; `conformance/ics-proforma.md:203` and `:221` record what remains owner-gated | the worked filing is an instrument with a deliberately empty external section, not a received declaration from any implementation |
| **11** | WP-11 Normative traceability | no unaccounted scoped normative statements; every claimed portable coverage link resolves and limitations are explicit. | `conformance/statement-map.md:1` is the trace document; `specification/core.md:110` is the statement register; `tests/test_traceability.py:184` is the gate that forces every defined test method into a row | PARTIAL | `conformance/statement-map.md:17` measures three disconnects, among them that no file under tck/ names a statement identifier and the canonicalisation vectors trace to no statement, so "every claimed portable coverage link resolves" is unmet | a contiguous identifier series is a sequence check, not coverage of the semantics behind each identifier |
| **12** | WP-12 Reconstruction ledger | every original artifact and contract dispositioned, every preserved capability linked, every known difference recorded; zero unexplained losses. | `governance/relocation/relocation-register.csv:1` is the artifact ledger; collection/review-census-2f2a57f.csv is the source census; `governance/completion-register.json` is the contract ledger; `research/global-sdv-coverage-2026-12-18/dispositions.md:1` is the mission disposition record | PARTIAL | the review. All 99 ledger rows read `review_status` NOT_RECORDED (measured below), which is why A02 of the acceptance matrix asks for the same record | a disposition column proposes a destination for a path; it is not a reviewed account of what was lost |
| **13** | WP-13 Errata and interoperability programme | example erratum record and realistic programme, with execution ownership and status. | `conformance/clause.md:143` defines erratum identity and disposition, and `conformance/statement-map.md:55` defines the `OAIF-E-N` identifier form; `research/independent-conformance-program-design-2026-12-21.md:1` is the programme design | PARTIAL | the errata register itself. `conformance/clause.md:145`, `conformance/statement-map.md:55`, `conformance/ics-proforma.md:79` and `governance/platforms/executable-standards-policy.md:169` all point at `conformance/errata.md`, and `conformance/clause.md:101` and `conformance/profiles.md:96` point at `conformance/interop-programme.md`; neither path is tracked, so no example erratum record exists | `research/independent-conformance-program-design-2026-12-21.md:10` states the file creates no programme, commissions no implementation and scores no run |
| **14** | WP-14 Cybersecurity scope and responsibility governance | documented applicability questions, responsible external/qualified owner, evidence status and explicit limitations or authorized exclusion; no claim of technical closure by OAIF reconstruction. | `governance/attributes/cyber-attributes.md:1` carries the id, `:58` is the concern-by-concern disposition, `:149` is the exclusion decision, and `governance/attributes/out-of-scope.md:1` is the boundary register; `governance/attributes/cyber-attributes.schema.json` is the drafted carrier | EVIDENCED | none for the evidence the DoD names; `governance/attributes/cyber-attributes.md:218` states what the register does not claim | every owner named is a role and the roles are unfilled; `security_and_trust_qualification` stays NOT_RUN in `governance/release-gates.json` and no technical closure is claimed |
| **15** | WP-15 Regulatory cross-reference register | every scoped contract has a relevant reference or justified N/A; applicable obligations and uncertainty are clearly separated from regulatory compliance claims. | `governance/attributes/regulatory-register.md:1` carries the id and `:79` states that every one of the 25 declared-scope contracts appears in the table | EVIDENCED | none for the evidence the DoD names | a posture value such as SCOPE REVIEW REQUIRED is an assignment of who must look, not an assessment, and nothing here is a regulatory compliance claim |
| **16** | WP-16 Software-component metadata ownership | ownership decision, stable identity for any ordinary data contract adopted, illustrative exchange metadata or justified external reference; operational supply-chain security remains separate. | `governance/ownership/sbom-decision.md:1` carries the id and records the reference-dont-redefine decision; `:95` states the closure condition; `NOTICE` and the CycloneDX inventory under research/third-party-inventory-2026-12-20/ are the metadata actually held | EVIDENCED | none for the evidence the DoD names; the adopted branch of the DoD is the external reference, and no competing contract was invented | an ownership decision about metadata is not a supply-chain result; `supply_chain_integrity` is NOT_RUN in `governance/release-gates.json` |
| **17** | WP-17 Cross-repository contract ownership | unique authoritative identity per in-scope shared contract, consumer/mapping references, revisions and migration status; all uncertain entries assigned and not claimed complete. | `governance/ownership/classification.md:4` names this package in words rather than as an id; `governance/ownership/register.json` is the revision-pinned ownership register; `governance/ownership/acquisition-register.md:1` is the open-question list; `specification/architecture.md:26` is the ownership paragraph owner decision AR-01 landed | PARTIAL | `governance/ownership/register.json` carries 16 entries against the 25 migrated contracts and states its own status as RESEARCH_ONLY_NOT_AUTHORITY_TRANSFER, and the 22 shared record types with no OAIF carrier stay open at `governance/owner-decisions-2026-12-22.md:46` | OAIF owns a description, not a deployment; no sibling repository's acceptance or agreement is claimed |
| **18** | WP-18 Tool qualification policy | explicit policy and evidence-use restrictions; independent specialist assessment if any qualification claim is intended. | `governance/tool-qualification.md:1` is the policy, `:30` states why tool results cannot be acceptance evidence, `:89` states the permitted uses and `:106` states the safety-relevant hypothetical | EVIDENCED | none for the evidence the DoD names; the DoD's specialist limb is conditional and no qualification claim is made, so it does not fire | `governance/tool-qualification.md:8` records review status NOT_RECORDED and `:4` says the file qualifies nothing; an informative policy is not an adoption |
| **19** | WP-19 Release artifacts and reproducibility | demonstrate two reproducible ordinary artifact builds, catalog scope/limitations, complete output provenance and single release VERSION authority. Document independent version categories. | `governance/relocation/release-artifacts.md:1` carries the id; `:22` is the three-layer reproducibility rule; `:115` requires the shipped generator version rather than a second authority; `:121` records that a root `VERSION` and `CHANGELOG.md` fall outside the identity gate; `:140` is the section that states what was not verified | PARTIAL | the demonstration. `governance/relocation/release-artifacts.md:142` states no hosted build was executed by that lane, and `:144` states no release-bundle schema exists, so the DoD's two reproducible builds are a rule with no two runs recorded against it | a passing `tools/version_sync.py --check` is a consistency check, not a release and not a reproducibility result |
| **20** | WP-20 Maturity model | actual stage assessment of exact candidate; no automatic promotion because CI passes. | `governance/adr/0004-maturity-ladder-thresholds.md:4` carries the id; `governance/maturity-model.md:1` is the ladder and `:74-88` is the row-by-row stage assessment of the exact candidate | PARTIAL | currency. `governance/maturity-model.md:86` records that no clause, proforma or errata route is tracked, yet `conformance/clause.md` and `conformance/ics-proforma.md` are tracked at this revision, so one row of the assessment describes a baseline that has moved | a stage assessment table is a measurement against a named revision; it promotes nothing, and `governance/maturity-model.md:82` refuses wide review on this evidence |
| **21** | WP-21 Contract-only boundary | ordinary active specification inventory with justified architecture, dependency separation and no production realization; all unresolved external relocations reported and final release held if applicable. | `governance/relocation/relocation-plan.md:1` and `governance/relocation/destination-decision.md:1` carry the id; `governance/relocation/relocation-register.csv:1` is the inventory; `governance/contract-only-scope.md:41` is the boundary statement | PARTIAL | `governance/contract-only-scope.md:41` states the whole-repository boundary is not yet satisfied; the F-1 boundary check that `governance/relocation/relocation-plan.md` section 5 proposes has never landed (`governance/owner-decisions-2026-12-22.md:27`), and the campaign modules remain inside the importable package | 99 proposed destinations are a plan; nothing in this wave moved a file |
| **22** | WP-22 Final release readiness | truthful release/hold recommendation and evidence index. A candidate is not a final release merely because a subset of checks passed. | `governance/relocation/release-acceptance-matrix-4.0.0.md:9` carries the id and answers directive section 12; `governance/relocation/release-readiness-scaffold.md:1` is the earlier measurement; this file is the A13 residue | PARTIAL | all 15 criteria in the matrix read PARTIAL -- one of them read BLOCKED when this row was written on 2026-12-23, and the matrix corrected that premise as a false one the same day -- and `governance/baseline-4.0.0.json` records `verdict_at_source_revision` false, so the hold recommendation is stated while the release half of the DoD cannot be produced at this revision | an acceptance register is a description of a revision; `governance/relocation/release-acceptance-matrix-4.0.0.md:509` states why sequencing cannot close it, the section below the A14 row at `:56` of the same file -- pointer re-derived 2026-12-24 for the seventh time the same day, where it read `:58`, then `:267`, then `:319`, then `:363`, then `:409`, then `:463`, then `:467` -- and `:409` had itself decayed to 421 before the fold that first cited it landed, because the block that names the freeze record's own fields was written into the eighth measurement section rather than appended after it, and this fold's own correction of the commit-distance prose then pushed the heading four more lines; the matrix has gained blocks above that heading since each earlier reading, which is why the pointer is re-derived rather than carried. `grep -n '^## Why A14' governance/relocation/release-acceptance-matrix-4.0.0.md` returns `509:` at the tip this lands on |
| **23** | WP-23 Regional API harmonization | regional mapping and representative contract comparisons; no invented formal liaison or unverified market counts. | `governance/ownership/regional-harmonization.md:4` names this package in words rather than as an id; `:60` is the three-leg comparison and `:105` is the per-contract disposition over the 25 collection contracts | PARTIAL | the external side of the mapping. `governance/ownership/regional-harmonization.md:67` through `:98` record NOT_OBTAINED for the VISS family, the COVESA-JASPAR memorandum, JASPAR Yoriito and every CAAM text, so the disposition column has no verified counterpart to sit against | no liaison, participation or market figure is asserted; `governance/ownership/regional-harmonization.md:5` states that no row is a conformance, adoption, endorsement or divergence claim |
| **24** | WP-24 Executable standards policy | authority ranking and documented ordinary representation discrepancy resolution; external executable product qualification remains external. | `governance/platforms/executable-standards-policy.md:4` carries the id, `:21` names the four targets, `:166` is the discrepancy section; `governance/authority-model.md:192` counts zero admitted external executable standards and `governance/platforms/source-acquisition-list.md:4` covers this package | PARTIAL | `governance/platforms/executable-standards-policy.md:166` states plainly that no instance exists, so the discrepancy-resolution limb is delivered as a rule plus an empty case rather than as a resolved discrepancy | an authority ranking over documents this repository does not hold is a policy about absence, not an assessment of any external product |
| **25** | WP-25 Digital twins and virtual verification | synthetic abstract scenario and evidence record, documented limitations and ZARC Studio ownership; no simulator implementation in OAIF. | `governance/attributes/digital-twin-attributes.md:1` carries the id and `:26` is the worked instantiation against `examples/simulator.yaml`; `governance/attributes/digital-twin-attributes.schema.json` is the drafted carrier; `specification/architecture.md:26` states the Studio-side ownership split | EVIDENCED | none for the evidence the DoD names | `examples/simulator.yaml` is an example contract, not a simulator, and the Y.4225 and OpenX columns are descriptive pointers rather than a verified reading of either publication |
| **26** | WP-26 Zonal and middleware representation | descriptive preservation/loss comparison for at least two external representations and explicit external implementation ownership; no transport/gateway implementation or operational network activity. | `governance/platforms/middleware-capability-matrix.md:4` carries the id and `:122` is the per-construct mapping of one contract across three middlewares; `governance/platforms/zonal-mapping-guide.md:1` is the topology companion | EVIDENCED | none for the evidence the DoD names; the matrix states its own bar at `:124` and meets it at `:122` | `governance/platforms/middleware-capability-matrix.md:118` records that no retained slice varies QoS, so this is a declarative comparison and not an interchange result |
| **27** | WP-27 AI-defined vehicle metadata | informative synthetic model metadata example and applicability register or justified scope exclusion; no claim of AI regulatory or safety qualification. | `governance/attributes/ai-act-attributes.md:1` carries the id, `:35` is the illustrative model-metadata example drawn from `examples/ai_perception.yaml`, `:53` is the justified scope exclusion and `:91` is the reuse decision; `governance/attributes/ai-act-attributes.schema.json` is the drafted carrier | EVIDENCED | none for the evidence the DoD names, and the DoD's alternative branch (justified scope exclusion) is also met at `:53` | `governance/attributes/ai-act-attributes.md:23` measures zero normative contracts instantiating the AI facet, and `:107` records an unresolved contradiction in the directive's own dates, so nothing here is an AI regulatory or safety determination |
| **28** | WP-28 ITU-T SDV international alignment | scoped concept-by-concept disposition, documented limitations and authorized contribution strategy, if any. | `governance/ownership/itu-t-alignment.md:4` names this package in words rather than as an id; `governance/ownership/acquisition-register.md:34` is row AR-07, which measures that the recommendation itself is absent from the tree | PARTIAL | `governance/ownership/itu-t-alignment.md:4` states the document contains no gap analysis, and AR-07 records zero in-tree occurrences of the source, so the concept-by-concept disposition has nothing to dispose against and no contribution strategy is recorded | no participation, membership or contribution is claimed; `governance/ownership/acquisition-register.md:34` states that participation would require a status this repository does not claim |
| **29** | WP-29 OS platform mapping | ordinary contract representation comparison for AAOS/Adaptive and other applicable platforms, with preservation/loss statements and no platform qualification claim. | `governance/platforms/platform-capability-matrix.md:4` carries the id and `:91` states the question; `:120` is the table of rows that cannot be authored here; `governance/platforms/hal-mapping-guide.md:4` is the companion | PARTIAL | `governance/platforms/platform-capability-matrix.md:120` records the missing rows with their blockers and acquiring roles, so the preservation and loss statements exist as a scaffold rather than as a completed comparison | no platform is qualified here, and a HAL or OS difference described from public names is not a reading of that platform's contract text |
| **30** | WP-30 Fleet and cloud-edge information models | synthetic offline exchange records and documented mapping limitations; no live operational vehicle/cloud integration or assumptions about reporting duties. | `governance/platforms/fleet-clouddata-mapping.md:4` carries the id, `:23` names the external targets and `:91` is the offline exchange record drawn from `examples/fleet_events.yaml`; `governance/platforms/source-acquisition-list.md:4` covers this package | EVIDENCED | none for the evidence the DoD names | `governance/platforms/fleet-clouddata-mapping.md:10` states the demonstrated end-to-end flow is not achievable in this tree, and `:20` records the external targets as NOT_OBTAINED or SECONDARY_ONLY, so one synthetic contract is not a fleet information model |
| **31** | WP-31 Safety and SOTIF interface terminology | illustrative abstract declaration with clear non-certification statement; actual hazard analysis, physical limits and production control qualification remain outside OAIF. | `governance/attributes/safety-attributes.md:1` carries the id and `:6` is the required non-claim statement; `governance/attributes/sotif-mapping.md:1` is the SOTIF gap register; `governance/attributes/out-of-scope.md:72` is the safety boundary | PARTIAL | the illustrative declaration. `governance/attributes/safety-attributes.md:33` measures zero contracts selecting the safety profile, so the abstract declaration exists as a facet design and an exclusion decision rather than as an instantiated example | `governance/attributes/safety-attributes.md:50` records the ASIL exclusion as an explicit non-goal; nothing here is a hazard analysis, a physical limit or a certification |

Tally across the 31 rows, and the command that produces it from this file:

```bash
git grep -o -E "WP-[0-9]{2}" -- 'governance/relocation/wp-accounting-4.0.0.md' | sed 's/.*://' | sort -u | wc -l   # 31
```

EVIDENCED: 9 rows (10, 14, 15, 16, 18, 25, 26, 27, 30). PARTIAL: 22 rows (01, 02, 03, 04, 05, 06, 07, 08,
09, 11, 12, 13, 17, 19, 20, 21, 22, 23, 24, 28, 29, 31). BLOCKED: none. NO_IN_TREE_WORK: none.

## 4. The eight identifiers, one decision each

The A13 action offered three explanations for an absent identifier: the subject exists under a different
name, the work was never done, or the directive places the item outside engineering. Each of the eight is
decided below, and the split is not uniform.

**WP-04 IPR/patent policy (a).** The subject matter exists as a tracked record under a different name:
`governance/ipr-policy.md:1`, plus `LICENSE`, `NOTICE` and the CycloneDX inventory. What the record holds is
licence and notice facts and a set of questions for a legal reviewer. The row states no patent position and
implies none; `governance/release-gates.json:14` keeps `rights_clearance` at NOT_RECORDED and this document
does not move it.

**WP-07 Compatibility authority (a).** The subject matter exists as `governance/compatibility.json`, whose
own record line describes it as the compatibility authority for the contract/grammar/mapping/corpus tuple.
The CAPI and S-CORE applicability limbs the DoD names are present as acquisition-blocked lanes rather than
as records, which is stated in the row instead of being rounded up.

**WP-11 Normative traceability (a).** The subject matter exists as `conformance/statement-map.md` and the
`OAIF2-` register it bridges, gated by `tests/test_traceability.py`. The DoD's own wording anticipated the
gap: the map's section 1 measures three disconnects, and the row reports them rather than reporting the
trace as closed.

**WP-12 Reconstruction ledger (a).** The subject matter exists as `governance/relocation/relocation-register.csv`,
collection/review-census-2f2a57f.csv, `governance/completion-register.json` and
research/global-sdv-coverage-2026-12-18/dispositions.md. The ledger is complete as a census and unreviewed
as an account, which is the same gap A02 records.

**WP-13 Errata and interoperability programme (a for the identity rule, b for the record and the programme).**
This is the only split answer among the eight, so it is stated as a split. The erratum *identity and
disposition rule* exists in `conformance/clause.md:143` and the `OAIF-E-N` identifier form exists in
`conformance/statement-map.md:55`. The erratum *record* does not: four tracked documents point at
`conformance/errata.md` — `conformance/clause.md:145`, `conformance/statement-map.md:55`,
`conformance/ics-proforma.md:79` and `governance/platforms/executable-standards-policy.md:169` — and two
point at `conformance/interop-programme.md`, and neither path is tracked (measured below), so no example
erratum record exists anywhere in this tree. That is case (b) for that limb,
stated plainly rather than papered over. The programme half is a design record that says of itself that it
creates no programme (`research/independent-conformance-program-design-2026-12-21.md:10`), which is the
directive's own requirement and not a substitute for one. No stub file was created here to make either path
look tracked; creating one would be the failure mode A13 exists to catch.

**WP-17 Cross-repository contract ownership (a).** The subject matter exists under a different name and in
prose rather than in the id spelling: `governance/ownership/classification.md:4` says "Work package 17
support", and `governance/ownership/register.json` is the revision-pinned register the DoD asks for. The
mirror-versus-generated-versus-private distinction the DoD names is that classification file's whole subject.

**WP-18 Tool qualification policy (a).** The subject matter exists as `governance/tool-qualification.md`,
which distinguishes authoring and conformance tools from safety qualification at `:89` and `:106`. The
number is simply absent from it.

**WP-23 Regional API harmonization (a).** The subject matter exists as
`governance/ownership/regional-harmonization.md:4`, which says "Work package 23" in prose. Case (c) was
considered and rejected: the directive assigns this package to engineering comparison work, and the file
does that work; it is the external column, not the package, that awaits an acquisition role.

## 5. Reproducing every figure on this page

Each command was run at `b3ee4be` in this worktree and printed the number stated next to it.

```bash
git rev-parse HEAD                                                          # b3ee4be66669e742033a3a48876c42e82519b568
git ls-files | wc -l                                                        # 634 tracked paths
git ls-files '*.md' | wc -l                                                 # 137 markdown files
git grep -o -E "WP-[0-9]{2}" b3ee4be -- '*.md' | sed 's/.*://' | sort -u | wc -l   # 23 distinct ids
git ls-files | grep -ci errata                                              # 0 tracked errata paths
git grep -l "conformance/errata.md" b3ee4be | wc -l                          # 4 documents point at it
git grep -l "conformance/interop-programme.md" b3ee4be | wc -l               # 2 documents point at it
git grep -n -E "[Ww]ork package [0-9]{2}" b3ee4be -- '*.md' | wc -l           # 4 prose mentions
grep -icE "ipr|patent|rights|legal" governance/owner-decisions-2026-12-22.md  # 0 lines
grep -nE "^### CR-" governance/change-control.md | wc -l                     # 6 change requests
python -c "import csv,collections;r=list(csv.DictReader(open('governance/relocation/relocation-register.csv',encoding='utf-8')));print(len(r), collections.Counter(x['review_status'] for x in r))"   # 99, NOT_RECORDED x99
python -c "import json;print(len(json.load(open('governance/completion-register.json',encoding='utf-8'))['rows']))"                    # 476 at b3ee4be, 477 at this tip
python -c "import json;print(len(json.load(open('governance/normative-status.json',encoding='utf-8'))['rows']))"                      # 560
python -c "import json;print(len(json.load(open('governance/ownership/register.json',encoding='utf-8'))['entries']))"                 # 16
python -c "import json;d=json.load(open('governance/compatibility.json',encoding='utf-8'));print(len(d['lanes']),len(d['matrix']))"    # 9 lanes, 3 rows
python -c "import json;print('examples' in json.load(open('grammar/contract-manifest.schema.json',encoding='utf-8')))"                 # False
grep -rn "oaif.contract-manifest" --include=*.py . | wc -l                   # 0 python sites
git ls-files conformance | wc -l                                             # 41 conformance paths
```

One self-referential figure, stated as both values: the tracked-file census returns 634 at `b3ee4be` and one
more on the commit that lands this file, because this file is that addition. The identifier census returns 23
at `b3ee4be` and 31 at the revision that carries this file, measured with
`git grep -o -E "WP-[0-9]{2}" -- '*.md' | sed 's/.*://' | sort -u | wc -l` after the commit. This document was
deliberately not fed to `oaif register-build` or `oaif baseline-build`; the freeze manifest is re-published
centrally, so its inventory does not yet pin this path, and that gap is expected rather than hidden.
