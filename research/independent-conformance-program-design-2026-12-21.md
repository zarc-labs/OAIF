# Independent conformance program — DRAFT design

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT design record**, authored 2026-12-21 in branch
`gap/issue-371-conformance-program-design` from `origin/pre-main` at
`9540a15524f90bdb5ca38d59b2279185bed06eec`. Filed against OAIF issue #371 ("Story: independent
conformance program design"; GSDV-67, `RECORDED_REFINE_EXISTING[INDEPENDENT_ASSESSMENT_REQUIRED]`).

This document is a design, not a program that exists. It creates no conformance program,
commissions no implementation, scores no run, admits no status, and changes no vector, manifest,
gate or register state. Every act that would make any of those real is an owner act or an
external act; this record names them and stops at naming. **Admission of any part of this design
is owner-gated.** No conformance, qualification, certification or acceptance claim is made or
implied anywhere in it.

## 1. Measured baseline (revision-pinned)

All figures below were measured at `9540a15524f90bdb5ca38d59b2279185bed06eec` (the branch base)
with the commands shown. The issue's premises were re-measured, not quoted; each held.

| Fact | Value | Re-measurement command (at the pinned revision) |
| --- | --- | --- |
| Conformance corpus status | `PROPOSED / REVIEW ONLY / NON-NORMATIVE` | `python -c "import json;print(json.load(open('conformance/manifest.json',encoding='utf-8'))['status'])"` |
| Vector count | 35 total: 22 `ACCEPT` + 13 `REFUSE` | `python -c "import json;print(json.load(open('conformance/manifest.json',encoding='utf-8'))['counts'])"` → `{'accept': 22, 'refuse': 13, 'total': 35}` |
| Vector files on disk | 35 (`conformance/vectors/OAIF-CAN-0nn.json` ×22, `OAIF-REF-0nn.json` ×13) | `ls conformance/vectors | wc -l` |
| Declared profile | `oaif-canonical-json/1`, profile_version `3.0.0`, six normalization rules | same command as above; `normalization_rules` key |
| TCK activities | 20; 9 cases defer nothing (`external: null`), **11 name an external need** | `python -c "import json,glob;c=[json.load(open(p,encoding='utf-8')) for p in glob.glob('tck/cases/*.json')];print(sum(1 for x in c if x['external']))"` → `11` |
| Seven-rung ladder | `STRUCTURALLY_VALIDATED`, `SEMANTICALLY_VALIDATED`, `REFERENCE_IMPLEMENTATION_EXECUTED`, `INDEPENDENT_IMPLEMENTATION_VERIFIED`, `NATIVE_TARGET_INTEROPERABILITY_VERIFIED`, `PHYSICAL_HARDWARE_QUALIFIED`, `INDEPENDENTLY_APPROVED` | `python -c "import json;print(json.load(open('tck/kit.json',encoding='utf-8'))['ladder'])"` |
| Completion register | 476 rows; 20 `verification_activity` rows; `verification_status: INDEPENDENTLY_VERIFIED` = **0**; evidence-ladder rungs above `SEMANTICALLY_VALIDATED` all **0** (`INDEPENDENTLY_APPROVED` 0, `INDEPENDENT_IMPLEMENTATION_VERIFIED` 0, `NATIVE_TARGET_INTEROPERABILITY_VERIFIED` 0, `PHYSICAL_HARDWARE_QUALIFIED` 0) | `python -c "import json;r=json.load(open('governance/completion-register.json',encoding='utf-8'));print(r['counts']['evidence_levels'],r['counts']['verification_status'])"` |
| Release gate | `independent_implementations: NOT_RUN` (`governance/release-gates.json:16`) | `grep -n independent_implementations governance/release-gates.json` |
| GSDV-67 | `P0/EXTEND`, evidence wanted: "Two organizationally independent implementations pass applicable vectors and disclose exceptions", disposition `RECORDED_REFINE_EXISTING[INDEPENDENT_ASSESSMENT_REQUIRED]` | `grep -n GSDV-67 research/global-sdv-coverage-2026-12-18/coverage-obligations.csv` (row at line 68) |
| Binding catalog | 120 entries: 73 `EXECUTABLE_SLICE`, 47 `PLANNED_NOT_TESTED`; `exercise_kind` NATIVE 50, WIRE 15, MODEL 8, undeclared 47; 20 layers | `python -c "import json,collections;e=json.load(open('bindings/catalog.json',encoding='utf-8'))['entries'];print(collections.Counter(x['state'] for x in e),collections.Counter(x['exercise_kind'] for x in e),len(set(x['layer'] for x in e)))"` |

The issue's "35 non-normative vectors" premise is **confirmed** at this revision (measured above;
the issue measured the same figure at `6724cbac`). The differential arm caveat is verbatim in
OAIF2-068 (`specification/requirements.md:74`): a second canonicalisation route "written in this
repository by the same author as the reference tool" "agrees on every byte… and establishes no
independence, no external verifier and no gate movement".

## 2. What exists today, and what it is not

- conformance/ — 35 derivation vectors for the canonical JSON representation declared in
  `specification/core.md` §2. Status `PROPOSED / REVIEW ONLY / NON-NORMATIVE`. Authored by the
  repository's author; the in-tree differential check proves byte-agreement of two routes inside
  one authorship, which OAIF2-068 itself states establishes **no independence**.
- tck/ — 20 mission activities, one executable case each. Nine cases close their activity at
  rungs 1–3 against fixtures this repository authored; eleven defer to an external rung and
  external need (OAIF2-095: "only a case deferring nothing closes its activity"). The TCK's own
  independence property (OAIF2-094) is measured: no import, record, resolvable path or opened
  file of a verify/run reaches tests/, and two hash seeds emit byte-identical records — the kit
  *runs outside this repository*, but every pass it can produce is still this repository's
  checker over this repository's fixtures.
- `governance/release-gates.json` — `independent_review`, `independent_implementations`,
  `external_binding_qualification`, `hardware_and_runtime_qualification`, `production_qualification`
  all `NOT_RUN`; `normative_admission` `NOT_APPROVED`; `release_authorization` `NOT_GRANTED`.
- `specification/references.md` — "Until a conformance program exists with published rules, an
  implementation MAY state only what it can evidence… and MUST NOT state or imply that it is
  certified, approved, registered or unqualifiedly 'OAIF-conformant'. No body has been designated
  to receive such a claim… A mark policy is an owner decision needing a named authority, a defined
  process, an appeal path and a rights review, and none of those exists here."

So the design problem GSDV-67 poses is exactly: how would a program that this repository cannot
run for itself be structured, so that when an owner commissions it, the runs it produces are
scorable, independent, and evidence-bearing — without this record pretending any of that exists.

## 3. Vector governance design (roles)

Three roles must be structurally separated. Today all three collapse onto one authorship, which
is the independence deficit OAIF2-068 records.

| Role | Who authors / runs / witnesses | Today | Target (design only) |
| --- | --- | --- | --- |
| **Author** — writes vectors, the corpus manifest, the profile text and the TCK cases | the specification owner (repository authorship) | the repository author | unchanged: vector authorship stays with the specification owner, because a vector asserts what the spec says and only the spec owner may say that; corpus edits remain owner-gated |
| **Runner** — executes vectors/cases and produces reports | anyone; the protocol must not require trust in the runner | this repository's test suite | any implementation team runs the published corpus against its own implementation and publishes a report per §5; the runner is never the scorer of record |
| **Witness / scorer** — checks a report against the pinned corpus and records the outcome | an owner-designated, organizationally independent assessor (external body, customer, standards consortium) | none exists | an external witness; admission of any result, and any normative status, is an owner act that consumes the witness record — the witness never admits, the owner never self-witnesses |

Witness-independence test (design rule): the witness must share no authorship, no commit
history, no funding line and no release schedule with the runner and the author. A witness that
is the author of the corpus cannot witness; a runner that is the author of the reference tool
cannot witness. This is the operational form of "organizationally independent" in GSDV-67.

## 4. Independence structure required by GSDV-67

GSDV-67's wanted evidence: "Two organizationally independent implementations pass applicable
vectors and disclose exceptions" (`research/global-sdv-coverage-2026-12-18/coverage-obligations.csv:68`). Design consequences:

1. **Two, not one.** One independent implementation proves cross-language reproducibility, not
   independence of agreement; two independently organized implementations that agree on the same
   pinned bytes is the minimum shape the obligation names.
2. **Applicable vectors.** The canonical-JSON corpus (35 vectors) is the vector set both
   implementations can run today without this repository. Binding-slice vectors do not exist yet
   (§7); until they do, "applicable" means the representation profile only, and any conformance
   statement built on it says exactly that and nothing about bindings, validation semantics or
   runtime capability (the corpus disclaimer already states this).
3. **Disclose exceptions.** A report that shows only passes is not the evidence shape GSDV-67
   wants; exceptions (refusals, skips, environmental limits) are part of the evidence. The
   report format (§5) therefore requires the full outcome per vector, including every REFUSE.
4. **No in-tree shortcut.** The OAIF2-068 differential arm and the TCK's in-repo checker are
   evidence of rungs 1–3 only. Nothing inside this tree may contribute to a rung-4 claim. The
   TCK already refuses reports claiming a rung above the third (OAIF2-095); the program design
   keeps that refusal as the boundary.

## 5. Scoring contract (how a third party reports; limb b)

The corpus is already consumable with "a JSON reader and SHA-256" (`conformance/README.md`);
the missing half is a **published report shape** that a plain-JSON scorer can verify. Design
(one report per implementation per corpus revision):

```json
{
  "format": "oaif-conformance-report/1",
  "implementation": {
    "name": "<string>", "version": "<string>",
    "language": "<string>", "organization": "<string>",
    "artifact_sha256": "<sha256 of the published build or source bundle>"
  },
  "corpus": {
    "manifest_sha256": "<sha256 of conformance/manifest.json bytes as shipped>",
    "profile": "oaif-canonical-json/1",
    "profile_version": "4.0.0",
    "revision": "<repository revision the corpus was read at>"
  },
  "results": [
    { "vector": "OAIF-CAN-001",
      "outcome": "ACCEPT",
      "observed_sha256": "<sha256 of the produced canonical bytes>" },
    { "vector": "OAIF-REF-001",
      "outcome": "REFUSE",
      "refusal_stage": "read-or-canonicalise",
      "refusal_message": "<the implementation's own message; informational>" }
  ],
  "exceptions": [ "<any vector knowingly not run, and why>" ],
  "environment": "<build/test description>",
  "date": "<ISO-8601>"
}
```

Scoring rules, all checkable with SHA-256 and a plain JSON reader:

- The scorer re-hashes `manifest.json` and refuses the report unless `corpus.manifest_sha256`
  matches; it refuses any report whose `results` do not cover all 35 vectors named in that
  manifest (unrun vectors belong in `exceptions`, never silent).
- ACCEPT: `observed_sha256` must equal the vector's `expected.sha256`; a byte-level mismatch with
  a matching digest is scored as failure (bytes first, per `conformance/README.md` step 4).
- REFUSE: the requirement is refusal, not an identical error string; `reference_message` is
  informational only (README step 5).
- `restricted-yaml` reader vectors may be excepted knowingly; the exception must be disclosed.
- The report itself is stored as canonical JSON plus one LF (the same convention the corpus ships
  under), so a report is re-identifiable by digest the way the corpus is.
- A report asserts nothing about rungs above `REFERENCE_IMPLEMENTATION_EXECUTED`; a scorer refuses
  any report claiming more, mirroring the TCK's own refusal rule.

This contract is a design. Creating it as a published artifact (schema file, scorer, published
URL) is a follow-up act; nothing here changes the frozen corpus, and no corpus file was edited.

## 6. Corpus consumability audit (limb a)

Confirmed from the tree at the pinned revision:

- An outside implementer needs nothing from this repository: the vectors are plain JSON; the
  manifest pins every vector's path, byte length and SHA-256; the reading pipeline is described
  in `conformance/README.md` and `specification/core.md` §2; `tests/test_conformance_vectors.py`
  proves consumability by reading the whole corpus in an interpreter with the `oaif` package
  blocked (the test is the gate OAIF2-068 names).
- The TCK kit has the same measured property (OAIF2-094): no verify/run path reaches tests/,
  and the kit's records are byte-reproducible across hash seeds and checkouts.
- Residual consumability gaps the program must close before commissioning (design findings, not
  defects to fix here): (i) no published report shape (§5 is a draft of one); (ii) no versioned
  corpus-identity URI — today identity is "the manifest digest at a revision", which works but is
  informal; (iii) the escape-stance vectors (`OAIF-CAN-005`…`009`, `013`) were recorded here as
  compensating for `core.md` not naming U+003C/U+003E/U+0026/U+007F/U+2028/U+2029 in text. That
  premise is superseded: `core.md` §2 has stated the stance normatively since the 2026-12-19
  amendment (949d0c5) — those code points are emitted raw and an implementation MUST NOT apply
  HTML-safe escaping or escape the two line separators — so a reader of the normative text alone
  finds it. Corrected 2026-12-21; the vectors remain the executable record, and commissioning any
  part of this program remains an owner act.

## 7. Candidate independent-implementer classes per binding family (limb c)

Measured catalog census at the pinned revision: 120 entries, layers — automotive_model 27, data
13, vehicle_network 11, ai_hpc 8, industrial 6, vehicle_data 6, application 5, component 5,
diagnostic 5, distributed 5, iot 5, v2x 5, event 4, charging 4, measurement 3, simulation 3,
agent 2, timing 1, robotics 1, engineering 1; states — 73 `EXECUTABLE_SLICE`, 47
`PLANNED_NOT_TESTED`; exercise kinds — NATIVE 50, WIRE 15, MODEL 8, undeclared 47.

Candidate classes (design; commissioning any of them is an owner act):

| Class | What it implements | Catalog families it touches | Rung it can reach |
| --- | --- | --- | --- |
| **R — Representation** | a canonical reader/canonicaliser in a language other than Python, scored against the 35 vectors | all 73 `EXECUTABLE_SLICE` entries transitively (every contract serialises through the profile); closes TCK-CROSS_LANGUAGE_INTERCHANGE | rung 3 in-run; contributes to rung 4 when two R-class implementations agree |
| **X — Exchange/runtime** | a wire-protocol or exchange runtime consuming OAIF-described interfaces | WIRE-kind entries (15): vehicle_network (11), v2x (5), distributed (5) overlap; closes TCK-CROSS_IMPLEMENTATION_INTEROPERABILITY, CONCURRENCY | rung 4 |
| **N — Native integrator** | a native (C/C++/Rust) integration through the technology owner's binding record and a real toolchain | NATIVE-kind entries (50): automotive_model (27), ai_hpc (8), industrial (6), diagnostic (5)…; closes TCK-BINDING_CONFORMANCE, NATIVE_TECHNOLOGY_INTEGRATION | rung 4–5 |
| **H — Hardware target operator** | a build on named embedded/timing hardware | timing (1), robotics (1), charging (4), measurement (3), iot (5); closes TCK-RESOURCE_CONSTRAINTS, TIME_DOMAINS, PERFORMANCE_MEASUREMENT | rung 6 (PHQ) |
| **P — Policy-integrated deployer** | a deployment consulting an external policy decision point | cross-cutting; closes TCK-DEFENSIVE_AUTHORIZATION_BEHAVIOR | rung 4 |

Class R is the only one runnable today against published, frozen bytes; classes N, X, H and P
require owner-commissioned artifacts (binding records against named releases, target hardware,
network testbeds) that do not exist. A binding family with `PLANNED_NOT_TESTED` state (47 entries)
has no slice to implement against at all and is out of scope for any class until its slice lands.

## 8. The 11 external-needs TCK activities → closing acts (DoD limb)

Measured from `tck/cases/*.json` at the pinned revision (11 cases with `external != null`; the
other 9 close in-tree at rungs 1–3 and are not listed). "Closing act" names the act that could
produce the evidence; every one of them is external to this tree, and admitting any result is an
owner act regardless.

| TCK activity | Deferred rung | What the case names as its need (verbatim, `requires`) | Act that could close it |
| --- | --- | --- | --- |
| TCK-BINDING_CONFORMANCE | INDEPENDENT_IMPLEMENTATION_VERIFIED | "a binding record maintained by the technology owner against a named release, and an implementation not written here mapping through it" | technology owner maintains/pins the binding record; an external team implements against it; owner admits the mapping result |
| TCK-CONCURRENCY | INDEPENDENT_IMPLEMENTATION_VERIFIED | "an implementation not written here, driven by two or more concurrent callers, with the interleaving it produced recorded" | external implementer's own concurrency harness; witness verifies the recorded interleaving |
| TCK-CROSS_IMPLEMENTATION_INTEROPERABILITY | INDEPENDENT_IMPLEMENTATION_VERIFIED | "a second, independently written OAIF implementation publishing the same canonical digest for these bytes from its own encoder" | a second commissioned implementation (GSDV-67's core act); witness scores both reports against the pinned manifest |
| TCK-CROSS_LANGUAGE_INTERCHANGE | INDEPENDENT_IMPLEMENTATION_VERIFIED | "a reader written in a language other than this one, executing the published bytes and answering with the same document or the same refusal" | class-R implementation in a non-Python language, run against the 35-vector corpus |
| TCK-DEFENSIVE_AUTHORIZATION_BEHAVIOR | INDEPENDENT_IMPLEMENTATION_VERIFIED | "a policy decision point outside this repository and an implementation that consults it on every exposed member" | deploying operator stands up an external PDP; witness observes per-member consultation |
| TCK-INTERRUPTED_INTERACTIONS | NATIVE_TARGET_INTEROPERABILITY_VERIFIED | "two executing implementations on a network that can be partitioned and healed, with the outage trace preserved" | two-party interoperability testbed (DDS-TSN-event style); hardware-dependent — never a simulated pass |
| TCK-NATIVE_TECHNOLOGY_INTEGRATION | NATIVE_TARGET_INTEROPERABILITY_VERIFIED | "a real IDL compiler and a DDS target with a publisher and a subscriber built from the projected interface" | technology-owner toolchain (real IDL compiler) + a DDS target; hardware-dependent |
| TCK-PERFORMANCE_MEASUREMENT | PHYSICAL_HARDWARE_QUALIFIED | "a named target, a published measurement method and repeated measured runs on that target, with the raw observations retained" | independent measurement lab on named hardware; hardware-dependent |
| TCK-RECOVERY_BEHAVIOR | NATIVE_TARGET_INTEROPERABILITY_VERIFIED | "an executing implementation with durable storage that can be terminated and restarted, with the restored state captured" | executing deployment operator on durable storage; hardware-dependent |
| TCK-RESOURCE_CONSTRAINTS | PHYSICAL_HARDWARE_QUALIFIED | "a named embedded target on which the declared allocation policy and the heap ceiling can be measured against the declared bound" | embedded-target lab on a named board; hardware-dependent |
| TCK-TIME_DOMAINS | PHYSICAL_HARDWARE_QUALIFIED | "an executing implementation on a target with both a real clock source and a driven simulation clock, with their readings recorded" | timing lab with real + driven clocks; hardware-dependent |

Hardware/HIL-bearing rows are flagged hardware-dependent: they are never satisfiable by
simulation inside or outside this repository, and no design here may present one as passable
without the named physical target.

## 9. Evidence-rung mapping (limb d)

The seven-rung ladder (`tck/kit.json` `ladder`, from `oaif/register.py`):

| Rung | Reachable by | What moves it | Current register state (measured §1) |
| --- | --- | --- | --- |
| 1 STRUCTURALLY_VALIDATED | in-tree | schema/structure checks | register-wide `evidence_levels.STRUCTURALLY_VALIDATED` = 0 (all activity evidence is carried at higher rungs or undeclared) |
| 2 SEMANTICALLY_VALIDATED | in-tree | semantic checks | 73 rows |
| 3 REFERENCE_IMPLEMENTATION_EXECUTED | in-tree | reference execution over authored fixtures | 105 rows; this is the ceiling of everything inside this tree |
| 4 INDEPENDENT_IMPLEMENTATION_VERIFIED | **external** | class-R/X/P runs scored per §5, witnessed | 0 rows |
| 5 NATIVE_TARGET_INTEROPERABILITY_VERIFIED | **external, hardware** | class-N/X runs on real targets and testbeds | 0 rows |
| 6 PHYSICAL_HARDWARE_QUALIFIED | **external, hardware** | class-H measured runs on named targets | 0 rows; `hardware_qualified: 0` |
| 7 INDEPENDENTLY_APPROVED | **owner + external body** | a designated authority's approval record; none is designated (references.md) | 0 rows; `independently_verified: 0` |

The path from non-normative vectors to normatively referenced conformance, as a staged sequence
of acts (each stage owner-gated; this record performs none):

1. **Corpus stabilises** (owner): the 35 vectors stay as shipped; any corpus change is a new
   corpus identity (new manifest digest), never an edit under a published digest.
2. **Scoring contract publishes** (owner): §5 becomes a published, versioned artifact.
3. **First independent run** (external, owner-commissioned): class-R implementations score
   against the pinned manifest; witnesses record outcomes. Register rows may move to rung 4 only
   by owner act consuming those records — never by this repository.
4. **Second implementation** (external): GSDV-67's "two organizationally independent
   implementations" shape is met; exceptions disclosed.
5. **Binding/native/hardware stages** (external): classes N/X/H per §8; rungs 5–6.
6. **Normative reference** (owner-only): a conformance program with published rules, a named
   authority, a defined process, an appeal path and a rights review (the four prerequisites
   `references.md` names), plus `normative_admission` moving from `NOT_APPROVED` and
   `release_authorization` from `NOT_GRANTED`. Only then may an implementation state conformance
   against a named corpus digest. Until then, an implementation may state only what it can
   evidence: which vectors of which manifest digest it passes, at which revision.

## 10. Evidence chain design

Every claim a future program run can make chains as:

**corpus bytes** (manifest SHA-256 at a pinned revision) → **vector files** (per-vector SHA-256
in the manifest) → **implementation report** (canonical JSON + LF, §5, naming the manifest digest
and its own artifact digest) → **witness record** (external scorer re-hashes and re-scores; names
the report digest) → **owner admission** (decision record naming the witness record; the only
act that can move a register row or a gate).

Properties this chain must keep, all already enforced in-tree for the corpus itself:
byte-identity (canonical JSON + LF), digest pinning at every hop, refusal of self-promotion (a
report may not claim a rung its evidence does not show), and disclosure of exceptions. The chain
breaks — by design, until the acts above happen — at the witness hop: no witness exists, so no
link past "reference execution" can be minted today.

## 11. Structural ceiling (stated, never weakened)

- **No conformance or qualification claim is made in this campaign.** This document, the PR and
  every commit carrying it assert design intent only.
- **Independent assessment is an external blocker class.** GSDV-67 carries
  `INDEPENDENT_ASSESSMENT_REQUIRED`; `independent_implementations: NOT_RUN`; no agent and no
  in-tree act can close it, and the release-gate test that refuses actor strings containing
  "agent" (`tests/test_release_gates.py`) is a structural ceiling this design does not touch.
- **Any normative conformance act is owner-only**: commissioning implementations, accepting any
  conformance result, admitting a normative conformance status, designating a conformance
  authority. No vector, manifest, gate, register or baseline state was changed by this record;
  the only file changes are this design document and the mandatory freeze-manifest republish.
- Hardware/HIL obligations (§8 rows flagged hardware-dependent) are never simulated passes.

## 12. Non-claims

- Not a conformance program: none is commissioned, running, or published.
- Not a verification: no implementation was run, scored or witnessed for this record.
- Not an admission: the corpus remains `PROPOSED / REVIEW ONLY / NON-NORMATIVE`; OAIF vectors
  remain non-normative until an owner admits otherwise.
- No reviewer, approver, signer or review-date identity is recorded anywhere in this tranche.