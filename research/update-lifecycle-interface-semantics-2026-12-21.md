# Update-lifecycle interface semantics — Uptane / UNECE R156 SUMS / ISO 24089 mapped to Specify·Validate·Bind·Freeze·Evolve — DRAFT 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT interface-semantics record**, authored 2026-12-21 in branch
`gap/issue-354-update-lifecycle` at base revision `6724cbacfdce9e04fba6f257abe58d9b85117a29`
(origin/pre-main), filed as OAIF issue #354 ("Update-lifecycle interface semantics: Uptane, UNECE
R156 SUMS, ISO 24089"). Every obligation text and mapping below is a draft pending owner admission
(`specification/core.md:5` reserves RFC 2119 terms to normative approval;
`governance/release-gates.json` `release_authorization: NOT_GRANTED`). No catalog row was added or
changed; no normative admission is made or implied; no freeze-manifest content was hand-edited.

## What this record is not

- No UNECE, ISO or Uptane affiliation, endorsement or conformance claim; no R156 compliance or
  type-approval language anywhere in this record or its drafts.
- No regulation or standard text was read for this record. The Uptane / R156 / ISO 24089 scope
  summaries in section 3 come from the verified industry survey
  (`inputs/industry-sdv-stack-survey-2026-12-21.md`, Layer 3 and Layer 4, of the 2026-12-21 gap
  study) and from the issue body only. The GSDV-45 blocker `EXTERNAL_SPECIFICATION_REQUIRED`
  stands: the Uptane/TUF edition for any claimed mapping is not held.
- No runtime update mechanism, wire protocol or OTA implementation is proposed. OAIF stays
  review-only: its verbs are review-time verbs, and every mapping below is an offline analogue,
  not an equivalence and not a runtime claim.
- No qualification, certification, conformance or acceptance statement of any kind.

## 1. AB-05 probes at the base revision, with positive controls

Probes ran 2026-12-21 in this branch's worktree against `bindings/catalog.json` at `6724cbac`,
using the issue's recorded method (term count in `json.dumps(catalog)`). Commands and outputs,
verbatim:

```sh
git show 6724cbac:bindings/catalog.json > catalog-base-probe.json
python -c "import json; catalog=json.load(open('catalog-base-probe.json',encoding='utf-8')); s=json.dumps(catalog); [print(t,'->',s.count(t)) for t in ['Uptane','OTA','156','24089','SOME/IP','ISO 15118','zzznotatechnology']]"
```

```
Uptane -> 0
OTA -> 0
156 -> 0
24089 -> 0
SOME/IP -> 6
ISO 15118 -> 5
zzznotatechnology -> 0
```

All four issue-recorded zeros reproduce exactly; both positive controls (`SOME/IP` -> 6,
`ISO 15118` -> 5) reproduce exactly, and the synthetic token `zzznotatechnology` returns 0, so the
probe is not vacuous. The zeros are a measurement, not a broken probe.

Catalog census at `6724cbac` (same read): 120 entries; `state` distribution
`EXECUTABLE_SLICE` 73 / `PLANNED_NOT_TESTED` 47 — matching the issue body and the
`specification/future-interoperability.md` prose counts.

Crosswalk census at `6724cbac`:

```sh
git show 6724cbac:specification/references.md | grep -c 24089   -> 1
git show 6724cbac:specification/references.md | grep -c 21434   -> 1
git show 6724cbac:specification/references.md | grep -c 26262   -> 2
git show 6724cbac:specification/references.md | grep -c 21448   -> 1
```

The 5-hit probe quoted in gap-report AB-05 across 24089/21434/26262/21448 reproduces as 5 line
hits in `specification/references.md`, of which `24089` appears exactly once — the series-level row
at `specification/references.md:51`: `| ISO 24089 | NOT_VERIFIED | Road vehicles, software update engineering.
Not verified |`. The catalog probes are zero for all four tokens.

Drift check at the branch head when this record was written (`9540a15524f90bdb5ca38d59b2279185bed06eec`):

```sh
git diff --stat 6724cbac HEAD -- bindings/catalog.json specification/references.md research/global-sdv-coverage-2026-12-18/
```

Empty: no drift in any probed surface between the issue's base revision and this branch's head, so
every measurement above holds at both revisions.

Re-measurement command (from any checkout of either revision): the two `git show ... | python/grep`
blocks above; the catalog counts derive from `bindings/catalog.json` and the entry census from its
`state` fields.

## 2. GSDV-45 cross-reference — refinement of an existing recorded obligation, NOT a new one

GSDV-45 is recorded in
`research/global-sdv-coverage-2026-12-18/coverage-obligations.csv` (line 46) as:

```
"GSDV-45","update","P0","MAP","OTA and software maintenance","Define update metadata, compatibility, staged state, rollback/forward recovery, evidence and software inventory; map Uptane/TUF where appropriate.","Exercise interrupted update and safe recovery on isolated virtual targets.","OAIF2-030","RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED]"
```

and elaborated in research/global-sdv-coverage-2026-12-18/dispositions.md (line 560): current
carrier is **OAIF2-030** ("No silent release admission, certification or cutover",
`specification/requirements.md:36`, exercised by `test_release_gates_non_approval_preserved` and
the release-gate test family), with `governance/release-gates.json` `release_authorization:
NOT_GRANTED`; measured absent today: update staging, rollback/forward, compatibility and inventory
semantics, and any held Uptane/TUF edition. External blockers: the Uptane/TUF edition for any
claimed mapping; interrupted-update behaviour evidence is local (isolated virtual targets).

**Correction of the gap-report premise, per the repo.** Gap-report §3 (AB-05) calls GSDV-45 "a NEW
obligation with no catalog anchor". The coverage CSV records it as
`RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED]`, and issue #354 itself carries this
correction note ("trust the repo"). This record treats GSDV-45 as a refinement of the existing
recorded obligation anchored at candidate OAIF2-030 — never as a new obligation. It is not
restated as new anywhere below. The "no catalog anchor" part of AB-05 remains true and is measured
in section 1 (zero probes).

## 3. Scope summaries (survey-sourced only)

From the survey's Layer 3 ("Flash/update & OTA") and Layer 4 (regulatory) anchors, and the issue
body:

- **Uptane** — the open-source secure firmware-update distribution model, with director/repository
  roles (survey Layer 3; issue body). Distribution-time trust delegation over update artifacts.
- **UNECE R156 SUMS** — type-approval regulation for software update management systems, mandatory
  for new UNECE vehicle types since 2022 with phasing (survey Layer 3; issue body). Layer 4 adds:
  R155 (CSMS) / R156 (SUMS) are type-approval obligations for cyber- and software-update
  management that indirectly force traceability requirement → interface → implementation.
- **ISO 24089:2023** — software update engineering lifecycle (survey Layer 3).
- **Relevance (survey, MEDIUM)** — OTA architectures consume interface metadata: update manifests
  reference software versions/components — a real integration point for a contract framework — but
  the standards do not define service semantics.

Nothing beyond these survey anchors is asserted. Any statement about what any of these standards
requires in detail is UNVERIFIED here and is deliberately not made; the regulation texts were not
read (GSDV-45 blocker `EXTERNAL_SPECIFICATION_REQUIRED`).

## 4. Verb mapping — Specify · Validate · Bind · Freeze · Evolve

The five verbs are OAIF's review-time verbs (`README.md:14`); each maps to a command or record in
the tree (`validate`/`normalize`, `binding-catalog`/`wire-plan`/`model-plan`/`native-plan`,
`baseline-verify`, `compare`/`offer`/`requirement`/`match`), and the evolve step is
`specification/future-interoperability.md:48` ("publish new immutable contracts/extensions or
format dialects; repeat mapping and qualification for affected pairs"). The mapping below is an
offline analogue mapping for drafting purposes: it says where each standard's lifecycle concern
*lands* in OAIF's review vocabulary. It does not say OAIF implements, replaces or conforms to any
of them.

| OAIF verb | In-tree anchor | Update-lifecycle analogue (draft) | What OAIF does NOT claim |
| --- | --- | --- | --- |
| **Specify** | authoring grammar, `validate`/`normalize` | The interface metadata an update manifest consumes (software identity, version, component declarations) is authored as explicit contract semantics rather than free-text version strings; the R156 traceability chain requirement → interface → implementation (survey Layer 4) corresponds to identity/version being explicit, reviewable contract fields. | OAIF does not specify update packages or mandate any manifest format. |
| **Validate** | semantic authoring checks | Validated interface metadata is the *input* an update-manifest consumer would draw on. | OAIF does not validate update packages, signatures or installations; validation here is review-time semantics only. |
| **Bind** | `binding-catalog`, `wire-plan`, `model-plan`, `native-plan`; pin exact schema/selector/format/version/bounds (`future-interoperability.md` step 2) | Uptane's director/repository/targets delegation is a distribution-time trust chain; OAIF's Bind is a review-time record that pins exact artifacts so nothing unnamed passes silently. Both refuse unnamed artifacts — Uptane via signed delegation, OAIF via pinned review records. | Not an equivalence: Uptane operates at runtime distribution, OAIF offline at review. No Uptane edition is held (blocker). |
| **Freeze** | `baseline-verify`, `governance/baseline-4.0.0.json` (immutable pinned revision) | The issue guidance's offline analogue of update staging: a frozen baseline is a known-good immutable state, comparable in *role* to a staged, verified update state — but it freezes a design baseline, not a rollout. | OAIF's freeze is not a deployment staging mechanism; no rollout, activation or cutover semantics are proposed. |
| **Evolve** | `specification/future-interoperability.md:48`; `compare`/`offer`/`requirement`/`match` | Where the update-lifecycle evidence obligations land (section 4.1). Every Evolve of an update-relevant contract repeats mapping and qualification for affected pairs, and its evidence packet carries the GSDV-45 obligations. | Evolve publishes reviewable contract change; it never authorizes deployment, release admission, certification or cutover (OAIF2-030; `release_authorization: NOT_GRANTED`). |

### 4.1 The Evolve verb's evidence obligations (focus of this record)

Per the GSDV-45 refinement (section 5) and the issue contract, an Evolve of any contract that an
update manifest would consume must carry, as review-time evidence:

1. **Update metadata** — software identity and version expressed as pinned contract identity
   (contract id, version, digest), not free-text strings.
2. **Compatibility classification** — the declared compatibility class of the change against its
   predecessor, exercised against a mixed-version expectation (cross-reference: GSDV-10
   "Compatibility and evolution", `RECORDED_REFINE_EXISTING`, candidates OAIF2-026/OAIF2-005 —
   also a recorded refinement, not a new obligation).
3. **Staged state** — the state-facet transition the update implies, recorded as an offline
   transition description; the Freeze verb's baseline is the offline analogue of the pre-update
   known-good state.
4. **Rollback / forward recovery evidence** — the recorded recovery path for the change, including
   the interrupted-update expectation. The CSV acceptance evidence ("exercise interrupted update
   and safe recovery on isolated virtual targets") is **local isolated-virtual-target evidence**;
   it is not, and must never be recorded as, hardware, HIL or type-approval evidence. Any real
   R156 type-approval evidence is out of OAIF's scope and hardware/regulatory-dependent.
5. **Software inventory** — the inventory references the change touches, anchored per section 6.

Every Evolve record states its own revision pin and re-measurement command, as this record does.
No Evolve record in OAIF authorizes a release; admission of any such evidence is owner-gated and
the release gates refuse self- or agent-recorded approval by construction.

## 5. GSDV-45 obligation-text refinement — DRAFT, pending owner admission

Refinement of the CSV row quoted in section 2. Status is **preserved unchanged**:
`RECORDED_REFINE_EXISTING[EXTERNAL_SPECIFICATION_REQUIRED]`, P0, candidate **OAIF2-030**. This is
a refinement of the recorded obligation; it does not create one.

Draft refined obligation text:

> Define update metadata (software identity, version, component inventory), compatibility
> classification, staged-state transitions, and rollback/forward-recovery evidence for interface
> contracts that update-manifest consumers reference; anchor inventory references to pinned
> contract identity (id + version + digest) rather than free-text version strings; map Uptane/TUF
> delegation and the R156 SUMS / ISO 24089 lifecycle stages onto the OAIF verbs as offline
> analogues only — Freeze as the known-good staged-baseline analogue, Evolve as the
> evidence-bearing contract-change verb — with the Uptane/TUF mapping asserted only when the exact
> edition is held and independently admitted.

Draft acceptance evidence (refining the CSV's, unchanged in scope):

> Exercise interrupted update and safe recovery on isolated virtual targets (local evidence);
> publish the Evolve evidence packet of section 4.1 for at least one update-relevant contract at a
> pinned revision, with re-measurement commands. Isolated-virtual-target evidence is not hardware
> or type-approval evidence; no simulated pass stands for any hardware-dependent obligation.

Draft external-blocker list (unchanged, restated for completeness): the Uptane/TUF edition for any
claimed mapping; the R156/ISO 24089 texts themselves (not read here; `EXTERNAL_SPECIFICATION_REQUIRED`).

## 6. Update-manifest mapping note — DRAFT

How an OAIF contract pin could anchor update-manifest software inventory references (issue
guidance item (b)):

- An update manifest references software versions/components (survey Layer 3 relevance note). In
  OAIF's review vocabulary, the anchor form for such a reference is the contract pin: contract id +
  version + digest of the normalized model, at a pinned repository revision — the same immutability
  property the freeze manifest gives `governance/baseline-4.0.0.json`.
- Consequence for drafting: an inventory entry that cites an OAIF contract pin is reviewable — the
  cited bytes are fixed, the revision is fixed, and a mismatch is a refusal, not a silent pass.
  An inventory entry that cites a free-text version string is not reviewable in this sense.
- Boundary: OAIF proposes no manifest schema, no wire format and no distribution mechanism.
  Uptane's targets metadata is an external artifact OAIF does not hold (no edition; blocker stands).
  The mapping note says only what an OAIF-side anchor *would look like* if an update-manifest
  consumer ever cited one; admitting such a citation form is an owner act.

## 7. Admission status — explicitly separated from drafting

- Drafting: complete in this record (sections 4–6), provenance recorded above.
- Owner review of the draft obligation text: **not done**; owner act.
- Admission decision (normative admission, catalog anchoring, obligation-status change): **not
  done**; owner act. `bindings/catalog.json` remains unanchored for all three standards (measured,
  section 1); the freeze manifest was republished only to track this record's file, per the
  campaign's republish rule, and carries no admission.
- Issue #354's DoD limb "If catalog anchored: freeze-manifest republish as LAST commit" is not
  triggered by catalog anchoring (no catalog edit); the campaign-wide republish rule applies to
  the added research file and is executed as the branch's last commit.