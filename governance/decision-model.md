# Governance decision model and contributor ladder

> **Informative as to people, normative as to process.** This document states no obligation on an
> implementer of OAIF; it binds contributors to this repository. No person is named in it and none
> can be: every slot is `VACANT`, no appointment has been made, and nothing here has been ratified.

**Recorded:** 2026-12-22, actor `DELEGATED_AGENT`, baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c`.
**Review status:** `NOT_RECORDED`. **Effective status:** `AWAITING_OWNER_APPOINTMENT` — a decision
model with no occupants decides nothing until roles are filled.

## 1. What is measured today

The repository has review routing and no decision model. Both statements are checkable:

| Fact | Evidence |
| --- | --- |
| One team owns 100 % of paths | `CODEOWNERS:2` — the single rule is `* @zarc-labs/maintainers` |
| Contribution flows to `pre-main`, then promotion to `main` | `CONTRIBUTING.md` ("Submit to pre-main … Use focused pull requests to pre-main and reviewed promotion to main") |
| DCO sign-off is enforced by the host, not only by convention | `CONTRIBUTING.md` records `gh api repos/zarc-labs/OAIF --jq .web_commit_signoff_required` → `true`, measured 2026-12-20 |
| Admins can still land an unsigned commit | same section: `enforce_admins.enabled` is `false` on both protected branches, and `.../rulesets` returns `[]` |
| Independent review is not claimed | `governance/release-gates.json` records `independent_review: NOT_RUN` |
| No standards-body relationship exists to govern | `research/standards-body-alignment-2026-12-21.md:9` — "no membership, affiliation, endorsement or conformance claim is made or implied for any body", repeated at `:206` |
| Freeze changes are owner acts | `governance/README.md` ("Do not self-authorize normative admission or production qualification"); `CONTRIBUTING.md` ("accepting an update is an owner decision under freeze change control") |

The concentration in row 1 is a finding, not a baseline to preserve: a single team as the approver of
every path means no change can be approved by a party independent of its author once the team is
smaller than three people. The ladder below exists to break that up.

## 2. Roles

Person slots are `VACANT`. A team handle is not a person and is recorded only where the repository
already routes to it.

| Role | Holds | Limits | Current occupancy |
| --- | --- | --- | --- |
| Owner | the repository; appoints and removes maintainers; sole authority for external engagement, release authorization, rights clearance, and closing forks F-1…F-7 | acts recorded as dated decisions, never as silent merges | not recorded |
| Maintainer (≥3 target) | merge rights on `pre-main`; lazy-consensus authority for editorial and non-normative change; chairs the CCB by rotation | MUST NOT approve their own change; MUST NOT merge a normative change alone | `@zarc-labs/maintainers` is the routing target; `VACANT` as an appointed set |
| Domain lead (one per domain in `governance/capability-matrix.json`) | first-review authority inside their domain; owns its standards-tracking CRs; escalates on stale CRs | no merge right outside their domain; cannot close a cross-domain conflict | `VACANT` × 8 |
| Approver | records technical acceptance of one change | acceptance is not a merge and not an admission | `VACANT` |
| Reviewer | comments and objects; an objection from a reviewer is a blocking event under §4 | cannot approve | `VACANT` |
| Contributor | authors changes; sign-off per `CONTRIBUTING.md` | no self-authorization | — |
| Release manager | executes a release gate the owner authorized | MUST NOT authorize what they execute | `VACANT` |
| Security contact | owns `SECURITY.md` intake and embargo | cannot approve disclosure | `VACANT` |
| IPR contact | owns the register in `governance/ipr-policy.md` | cannot decide a licence | `VACANT` |
| Regional liaison (§6) | agenda access and drafting for one region | holds no external-engagement authority | `VACANT` × 5 |
| CCB chair | sets the board agenda; casts no tie-breaking vote on normative change | rotates per release cycle | `VACANT` |

Intermediate roles exist on purpose. Reviewer and approver are separate because the repository's own
evidence model separates "someone looked" from "someone accepted"; `specification/assurance.md`
insists on the same split for evidence records ("Separate signer trust, independent review and
release authorization").

## 3. Decision classes

| Class | Covers | Method (§4) | Merge authority |
| --- | --- | --- | --- |
| D1 editorial | typography, links, wording with no change of meaning | lazy consensus | any maintainer |
| D2 non-normative content | research notes, examples, registers, generated records | lazy consensus | any maintainer |
| D3 normative change | `specification/*.md`, `schemas/*.schema.json`, `schemas/profiles.json`, terms used normatively | consensus, else vote | owner + 2 maintainers, none of whom authored |
| D4 interface-breaking change | a `required` set, an identity token, a vocabulary member | supermajority vote after a review window | owner decision, recorded in a CR |
| D5 release | a tag, a collection, a publication | gate check (§5) | owner authorization only |
| D6 rights, IPR, security | any claim about licence, patent, or a vulnerability | closed deliberation | owner + IPR or security contact |
| D7 external engagement | membership, observer status, alignment statements, joint documents | owner decision | owner; a liaison may draft, never sign |

## 4. Decision methods and thresholds

Named thresholds, because "we reached consensus" is unfalsifiable.

**Lazy consensus.** No recorded objection within the window ⇒ accepted.
* Window: 72 hours for D1/D2; 7 calendar days for any change touching a frozen path
  (`governance/design-freeze.md`).
* Silence from a role that has never reviewed the area is not consensus. The window starts only when
  the notice reaches the roles that hold, which for D2 registers means the relevant domain lead.
* A valid objection states a technical ground and cites an artifact. "I disagree" does not stop a
  lazy-consensus window; an objection citing a conflicting schema line does.

**Consensus.** Every required participant records acceptance and nobody records an open objection.
Absenteeism is not acceptance: a required reviewer who does not respond within the window escalates
(§7) rather than being counted as agreeing. Consensus is required for D3.

**Vote.** Called when consensus fails or when the window closes with an unresolved objection.
* Quorum: two-thirds of the appointed maintainers, and at least one domain lead for the affected domain.
* Simple majority closes D2 disputes.
* Two-thirds of votes cast closes a D4 question about a non-identity technical detail.
* **Veto:** any single maintainer or the owner may block a D3 or D4 change. The veto is recorded with
  its ground and is not overridable by a vote; it is overridable only by the owner in writing.
* An agent may never vote, object on a human's behalf, or record an approval as a human one; where an
  action genuinely happened in this reconstruction its actor is `DELEGATED_AGENT`.

**What is not a method.** "The tool passes" is not a decision. `python -m oaif` exits zero on a tree
that has no reviewer, and the gates stay `NOT_RUN`; treating a green run as acceptance is the failure
mode this section exists to prevent.

## 5. Merge authority for normative changes

A D3 change reaches `pre-main` only when all of the following hold. Wave 2 implements none of them as
a check — the assertion is listed in §9 for wave 3.

1. A CR exists under `governance/change-control.md` with its change class recorded.
2. Two maintainers other than the author have accepted, and the acceptance is dated.
3. Where the change touches a term, the term's row in `governance/terminology.md` moved first.
4. Where the change touches a schema, the prose that the schema restates moved in the same CR, or the
   CR states why it cannot.
5. The consolidated verification verdict for the head commit is settled and named; a queued or
   in-flight run is not one (`CONTRIBUTING.md` says so of `--verdict-*` arguments).
6. `release_authorization`, `normative_admission` and `rights_clearance` are untouched by the merge:
   a D3 merge does not admit anything.
7. Sign-off trailers are present on every commit; that much the platform already enforces.

Promotion from `pre-main` to `main` remains a maintainer act with owner visibility, and no D3 merge
implies it.

## 6. Appointment and removal

**Appointment.** Any two incumbents (owner + one maintainer, or two maintainers) nominate. The
nomination is recorded as a dated entry naming the role, the domain and the evidence of the nominee's
work. The window for objection is 7 days; an objection is recorded with its ground. Appointment takes
effect on the recorded date, not on the nomination date.

**Qualification for each rung** is evidence-shaped, not sentiment-shaped:

| Rung | Requires (countable) |
| --- | --- |
| Contributor | one merged change with a sign-off trailer |
| Reviewer | five reviewed changes accepted by an author; no veto recorded against them |
| Approver | ten reviews, plus one accepted D3 change |
| Domain lead | three accepted changes in one capability domain, named by that domain's lead or the owner |
| Maintainer | was a domain lead or approver; two nominations; owner assent |

**Removal.** Three routes, all recorded:
* Voluntary, effective on the recorded date.
* Inactivity: 90 consecutive days with no review, comment or CR disposition by a domain lead demotes
  them to reviewer automatically, and the demotion is recorded rather than silent. 180 days for a
  maintainer. This exists because a stale owner list is worse than a vacant one.
* Cause: a recorded breach of `CODE_OF_CONDUCT.md`, an approval of one's own change against §5, or an
  unauthorised external engagement statement (a D7 act, §3), where the liaison or maintainer stated a
  relationship the owner had not decided. Removal needs two-thirds of the maintainers, the owner inclining,
  and the affected person's account in the record.

Vacancies are published, not papered over: an unfilled domain lead means that domain's CRs queue and
its standards-tracking rows stay open.

## 7. Escalation path

```
author → reviewer disagreement → domain lead (3 days) → CCB (7 days) → owner (14 days) → deadlock
```

* At each hop the clock starts when the previous decider records that they cannot decide, not when
  the issue is opened.
* A CR that has no eligible decider because a role is vacant escalates immediately, and the
  escalation states which vacancy caused it.
* Deadlock is not resolved by majority at the top: it is recorded as an owner fork with the options
  priced, in the form `architecture-02-target.md` §7 already uses for F-1…F-7. Unresolved deadlock on
  a D3/D4 item suspends the affected claim under `governance/authority-model.md` §5.3 rather than
  letting one side win by attrition.

## 8. Regional liaison roles

Every posture below is `NOT_DECLARED`, because the repository says so of itself
(`research/standards-body-alignment-2026-12-21.md:9`). A proposed posture is written next to it and is
**agent-proposed, owner-gated**: only the owner may state a relationship, and any such statement is a
D7 decision. Bodies named CAAM, SAC/TC114, ERTICO, ITU-T, an AUTOSAR North America hub and the EU AI
Act working groups have zero word-boundary occurrences in this tree (check:
`grep -rlnw "CAAM" . --include=*.md --include=*.json --include=*.py` returns nothing), so their
identification is `SECONDARY_ONLY — known from the owner's directive text, not from the primary
source`. Where a body does appear, the line is given.

| Region | Bodies | OAIF posture today | Agent-proposed posture | External-engagement authority |
| --- | --- | --- | --- | --- |
| China | CAAM; SAC; SAC/TC114 | `NOT_DECLARED`; no in-tree occurrence of CAAM or TC114 | observer-to-be: watch GB 44495/44496 derived work; make no alignment claim until CAAM terminology is obtained from the primary source | owner; liaison `VACANT` |
| Japan | JASPAR; OSDVI; Yoriito | `NOT_DECLARED`; JASPAR/Yoriito exist as a catalog row and the `specification/references.md:32` entry, `NOT_VERIFIED` | contributor by reference: read the published Yoriito surface before any mapping claim | owner; liaison `VACANT` |
| Korea | ETRI; ITU-T SG21 | `NOT_DECLARED`; the Korean TTA row in `bindings/catalog.json` records that no document was retrieved and declines to author a grammar on it | observer; treat the TTA refusal as the standing example, not an obstacle to route around | owner; liaison `VACANT` |
| Europe | Eclipse SDV WG; ERTICO; EU AI Act working groups | `NOT_DECLARED` for all three; Eclipse rows exist in the catalog and at `specification/references.md:18-20`, all `NOT_VERIFIED` | contributor: Eclipse is the only one of the three whose surfaces this tree already tracks | owner; liaison `VACANT` |
| North America | AUTOSAR (incl. a NA hub); AIAG; Catena-X NA | `NOT_DECLARED`; AUTOSAR has five catalog rows and `specification/references.md:17`; AIAG appears once in `research/global-sdv-coverage-2026-12-18/README.md`; Catena-X only inside contract prose | alignment target for AUTOSAR surfaces, contributor elsewhere; no AUTOSAR document has been opened here | owner; liaison `VACANT` |

A liaison's mandate is agenda access, drafting and reporting. Signing a joint statement, accepting
membership, agreeing to a licence or fielding an "OAIF supports X" claim are D7 acts reserved to the
owner, and a liaison may not infer authority from attendance. Every row above is `AWAITING_OWNER_
APPOINTMENT`: with no liaison appointed, no region has an owner for the acquisitions listed in
`governance/terminology.md` and `governance/ipr-policy.md`, which is why those registers name a role
rather than a person.

## 9. Intended checks (not implemented in wave 2)

`CHECK_NOT_IMPLEMENTED` for wave 3, joining existing `OAIF2-*` rows rather than adding an obligation:

* that no governance document naming a role also names a natural person (assert: no line matching the
  approver pattern in `governance/decision-model.md` is outside a `VACANT`/`NOT_RECORDED` cell);
* that every role in the §2 table has a defined appointment route;
* that every region row's posture is one of `NOT_DECLARED`, `observer`, `contributor`,
  `alignment target`, and that any posture other than `NOT_DECLARED` carries a dated owner decision.
