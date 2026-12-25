# OAIF executable-standards policy

Format: `oaif.platforms.executable-standards-policy/1.0.0`. Authored 2026-12-22 against baseline
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`, branch `recon/w2-f`, work package WP-24.

`status: PROPOSED_POLICY` · `approval: NOT_GRANTED` · `effective: false`

This policy is a proposal. It becomes effective only by an owner act recorded outside this file; nothing in
it is an approval, and no person is named as its author or approver. Person slots are `VACANT`.

## 1. Terms, fixed before they are used

- **Executable standard** — a specification whose conformance artifact is runnable code: a generated binding,
  a runtime library, an IPC contract module, a container or platform image.
- **Generated artifact** — a file this repository emits from a contract. Today that means the 20 source files
  in an external output directory produced by `python -m oaif.sdk build --out PATH`, and the projection documents from
  `oaif/models.py` (VSS, IDL, AsyncAPI, IFEX, WoT, DBC, YANG, WIT).
- **Normative** — a statement whose violation makes an implementation non-conformant to OAIF.
- **Informative** — a statement that aids implementation and carries no conformance consequence.

## 2. The four targets WP-24 names

| Target | Status | Repository evidence |
| --- | --- | --- |
| AUTOSAR CAPI 1.0 (CommonAPI) | `NOT_OBTAINED` for the specification; `SECONDARY_ONLY` for its existence from the owner's directive | `bindings/catalog.json:334` (`FRANCA`) is the only CAPI-adjacent row and it is a **parser** slice: its `scope` states "No CommonAPI runtime, no generated binding, no SOME/IP or D-Bus transport, no client or server lifecycle … and no conformance of the parsed source to the Franca specification is exercised". No row named CAPI exists |
| Eclipse S-CORE 1.x | `NOT_OBTAINED` | `bindings/catalog.json:298` is `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`: "eclipse-score and score-clang both returned a not-found response; the live name `score` is a single release at 0.0.1a0 whose declared licence field reads 'not open source', which the rights-clearance posture cannot admit". `specification/references.md:19` holds it at `NOT_VERIFIED` |
| SOAFEE | `NOT_OBTAINED` | `bindings/catalog.json:423` `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED`: the reachable material "describes architecture specifications and reference firmware rather than a machine-readable message contract"; `specification/references.md:34` `NOT_VERIFIED` |
| Autoware Open AD Kit as first SOAFEE blueprint | `NOT_OBTAINED` for the kit itself; `SECONDARY_ONLY` for the "first blueprint" claim, which comes from the owner's directive | Autoware occurs **once** in this repository, and as a third-party observation: `research/soafee-deployment-interface-scoping-2026-12-21.md:64` records a GitHub search hit `DensoSVIC/soafee-avp-blueprint`, described there as "A fully-executable SOAFEE Blueprint … runs the Autoware.Auto Autonomous Parking Vehicle", and notes the surviving public blueprint examples "are member-hosted under member repositories with their own rights terms". There is no Autoware catalog row and no Open AD Kit artifact |

research/eclipse-platform-mapping-2026-12-21.md sets the precedent this file follows: it is a
"draft tracking record" that "changes no catalog state, admits no row, and claims no qualification,
conformance, adoption, runtime integration or deployment", and it notes that S-CORE's own baseline rests on a
survey, not on a primary document read. research/soafee-deployment-interface-scoping-2026-12-21.md does the
same for SOAFEE and states the ceiling directly: per its survey anchor SOAFEE "standardises deployment/runtime
architecture, not interface semantics", so each of its three candidate slice surfaces "is where OAIF semantics
would have to be *authored*, not discovered".

## 3. Policy statements

**P-1 — OAIF ships no executable standard artifact.** No binding, runtime, image, platform SDK, driver,
middleware connector or generated stub from an external body (CAPI generator, S-CORE Baselib, SOAFEE reference
firmware) is distributed as normative content. Consistent with `governance/contract-only-scope.md`: normative
content "must be hardware-, operating-system-, middleware-, language- and vendor-neutral", and hardware,
drivers and execution engines carry "No implementation dependency".

**P-2 — Generated artifacts are informative by default, and their status is stated per file, not per tree.**
Every exported demonstration manifest records `toolchain.status = "GENERATED_NOT_COMPILED"` and
`toolchain.measured_on_this_host = false` — 13 of 13, re-derivable after exporting to a fresh external directory and setting OAIF_SDK_OUT to that directory:

```sh
python -c "import json,glob,os;print([(os.path.dirname(m).replace(os.sep,'/').split('/')[-1],json.load(open(m,encoding='utf-8'))['toolchain']['status'],json.load(open(m,encoding='utf-8'))['toolchain']['measured_on_this_host']) for m in sorted(glob.glob(os.path.join(os.environ['OAIF_SDK_OUT'],'*/manifest.json')))])"
```

A tree that has never been compiled by the repository that emitted it cannot be normative. The rule is not a
demotion; it is what the manifests already assert.

**P-3 — Disagreement between an external executable standard and an OAIF contract does not make OAIF's
content adjustable at the seam.** Resolution follows the authority ranking in §4, and the outcome is recorded
as a *declared loss* in the mapping, never as a silent edit to the contract to match an implementation.

**P-4 — Admission of an external executable baseline is owner-gated and requires three recorded facts
first:** the edition, the rights position, and the environment precondition the proof depends on. The
`bindings/catalog.json:1761` TTA row is the template and the repo states the principle itself: "authoring a
grammar on that assumption would present an unverified structural equivalence as a Korean profile this
repository has never opened."

**P-5 — Where OAIF lacks a carrier, the mapping says so instead of borrowing one from the standard.**
There is no priority field, no durability field and no endianness declaration in OAIF
(`middleware-capability-matrix.md` §4, `GSDV-16` "no durability, priority or bandwidth field"). A CAPI or
S-CORE artifact that requires one is met with `NOT_EXPRESSED`, not with a synthesized field.

## 4. Authority ranking

Highest authority first. A lower entry never overrides a higher one; a conflict is resolved **downward** and
recorded.

| Rank | Authority | Why it sits here |
| --- | --- | --- |
| **A1** | specification/ normative prose and schemas/ — the grammar and its value rules | the only content OAIF declares normative; `governance/completion-register.json` ties every obligation row to it |
| **A2** | The 25 contracts in collection/contracts/ (`format: oaif/3.0.0`, `version: 4.0.0`) | the normative declaration set; 410 members, 869 types, 410 interactions |
| **A3** | The binding register `bindings/catalog.json` + `oaif/catalog.py` evidence vocabulary | declarative mappings, each scoped by its own `scope` text; `qualification_state` `NOT_ASSESSED_BY_REFERENCE_TOOL` × 120 |
| **A4** | sdk/ generated trees and their manifests | informative; `GENERATED_NOT_COMPILED` × 13 |
| **A5** | An external executable standard's **published specification**, at a pinned edition with a recorded rights position | binds OAIF only once A5's edition is on file — which for CAPI, S-CORE and SOAFEE it is not |
| **A6** | An external standard's **reference implementation / generated code** | evidence of one implementation's choices, never authority over A1–A3 |
| **A7** | An OEM, supplier or lab observation not covered by A5 | input to a qualification row |

Two consequences that are load-bearing:

1. **A5 is currently empty.** No edition-identified, rights-cleared CAPI, S-CORE or SOAFEE specification is held
   in this repository (`standards-crosswalk.json` `edition_policy`: "Public catalogue/document descriptions
   only, rolling portals not pinned normative editions"; all 31 families at `conformance: NOT_ASSESSED`,
   `rights: NOT_RECORDED`). So an external standard cannot today override anything above A6.
2. **A6 outranks nothing.** If a CAPI generator emits a layout that contradicts an OAIF contract, the
   contradiction is a finding against the *mapping row*, not against the contract, and the contract edit is a
   change-controlled act under WP-03 — not this lane's authority.

## 5. Generated-artifact normative-status rule

Per tree, evaluated in order. The state is a single token in the manifest; the first unmet condition stops the
promotion and names what is missing.

```
G0  INFORMATIVE_UNBUILT      (default)          emitted; toolchain.status = GENERATED_NOT_COMPILED
G1  BUILD_VERIFIED          needs: the target toolchain actually ran; measured_on_this_host = true
G2  COLLECTION_SCOPED       needs: manifest.contract.source resolves under the normative collection,
                                               not examples/; every contract id has a tree
G3  SEMANTICS_PROVEN        needs: round_trip present AND refusals non-empty for the constructs the
                                               contract declares (record, union, enum, sequence, unit)
G4  INDEPENDENT_PEER_AGREED needs: an implementation written outside this repository agrees on the same
                                               bytes (CAP-ROUND_TRIP_VERIFICATION: the peers are in-repo)
G5  CANDIDATE_NORMATIVE     needs: an owner admission act; recorded, dated, role = RELEASE_OWNER
```

**Current measured state of every generated tree: G0.** All 13 sit at `GENERATED_NOT_COMPILED` with
`measured_on_this_host = false`, so none reaches G1.

**G2 is the substantive finding, and it is provable from three commands.**

```sh
grep -n "^SOURCE_CONTRACT" oaif/sdk.py
python -c "import json,glob,os;print(sum(1 for f in glob.glob(os.path.join(os.environ['OAIF_SDK_OUT'],'*/manifest.json')) if 'collection' in json.load(open(f,encoding='utf-8'))['contract']['source']),'of 13 reference the collection')"
grep -rl "zarc_labs.oaif.collection" sdk/ | wc -l
```

Measured: `oaif/sdk.py:54` `SOURCE_CONTRACT = "examples/structured_data.yaml"`; **0 of 13** manifests
reference the collection; **0** files under sdk/ name a collection contract id; all **32** tracked files
under sdk/ (19 language sources, 13 manifests) name the demo contract `structured_data` and none names the
collection. `specification/engineering-guide.md:111-112` states the same from the other direction —
`python -m oaif.sdk build` regenerates "every `sdk/<slug>/` tree **from the pinned example contract and review
value**". And the 25 collection contracts have **zero** language representations: none of their 410 members
appears in any generated tree.

Therefore, stated plainly: **today's sdk/ trees are a single-contract demonstration, not a projection of the
normative collection.** `sdk/PYTHON/manifest.json` and its 12 siblings carry `declared_constructs: 13` against
`examples/structured_data.yaml`, not against anything in collection/contracts/. This is fork **F-2** in
`architecture-02-target.md`, and option B ("honest relabel of `SOURCE_CONTRACT`") is what the evidence supports;
reaching G2 for the collection is option A — 205 interface identities × 13 targets of new specification work.

**The rule when that changes.** The moment a tree is generated from a collection contract, G2 flips per tree
and only that tree, and its manifest must additionally carry, in `sdk/*/manifest.json`'s existing shape: a
`contract.sha256` matching the pinned collection file; `losses[]` and `not_expressed[]` entries for every
construct the contract declares and the language cannot hold (`not_expressed` already carries `profiles`,
`facets`, `extensions`, `description` for all 13); and a `refusals[]` list that is non-empty wherever the
contract uses `record`, `union`, `enum` or `max_items`. A tree that compiles (G1) but declares no losses is
treated as **incomplete, not as conformant** — silence about a loss is the failure mode this policy exists to
prevent, and `governance/capability-matrix.json`'s `CAP-MODEL_OR_INTERFACE_GENERATION` already says general SDK
generation "is a language-track obligation with no SDK artifact committed, so no family reaches FAITHFUL".

## 6. Disagreement resolution, with the honest admission that no instance exists

The rule, applicable the first time both sides are present:

1. Establish whether the disagreement is **grammatical** (A1/A2 vs the artifact), **declarative** (the artifact
   states an obligation the contract has no carrier for), or **behavioural** (the artifact does something the
   contract forbids).
2. Grammatical → A1 wins; the artifact is recorded as non-conformant **to the mapping row**, never silently
   reshaped.
3. Declarative → record `NOT_EXPRESSED` in the row's `not_expressed[]` with the limb and reason, and open an
   obligation question. Do **not** add a field to make the artifact fit: that is a grammar change (373 sites in
   199 files per `architecture-02-target.md` §6) and belongs to W2-B and the change-control owner.
4. Behavioural → the contract's refusal wins as a specification statement; the artifact's behavior becomes a
   conformance vector in conformance/, authored as data and executed by wave 3's checks, not by this lane.
5. Every resolution is written into `bindings/catalog.json`'s `scope`/`qualification` text for that row and a
   dated record under governance/. `AWAITING_OWNER_APPOINTMENT` marks any step needing a human act.

**No instance exists.** CAPI and S-CORE artifacts were not obtained (§2) and no collection contract has a
generated representation (§5), so there is no pair to disagree. Fabricating a worked dispute — a plausible
`CommonAPI::` signature against an invented OAIF clause — is exactly what the external-source rule forbids, so
this file delivers the rule and the empty case instead. `conformance/errata.md` (W2-C) is where a real instance
gets recorded when one exists.

## 7. Non-claims

This policy claims no conformance to AUTOSAR, Eclipse or Arm member programs, and no membership in any of them.
It asserts no CAPI, S-CORE, SOAFEE or Autoware content, edition or behavior. It does not release, admit,
approve or qualify anything, and `status: PROPOSED_POLICY` with `effective: false` is the whole of its current
force. `governance/release-gates.json` and the completion register own admission; this file names the rule an
admission would apply.
