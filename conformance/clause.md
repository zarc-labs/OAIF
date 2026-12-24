# OAIF conformance clause

Status: PROPOSED / REVIEW ONLY / NON-NORMATIVE. Nothing here is approved, admitted, qualified or
certified, and this document records no reviewer, approver or sign-off. It is the statement of what an
implementation may say about conformance, written against the obligations that actually exist in
`specification/core.md` §7, not against an aspiration.

## 1. What this clause governs

A conformance claim in OAIF is a claim against the normative obligation register. That register is
`specification/core.md:110` ("## 7. Normative obligation register"), it runs from `OAIF2-001` at
`specification/core.md:114` to `OAIF2-106` at `specification/core.md:219`, and it holds 106 bullets. The clause is derived from the
register's own closing rule, which this document repeats rather than replaces:

> A conformance claim is a claim against this register. An implementation making one MUST name the
> identifiers it meets, the evidence for each, and the identifiers it does not; naming no exclusion is
> itself a claim that needs evidence. This register does not make any implementation conformant, and
> no tool in this repository evaluates a claim made against it. — `specification/core.md:221`

Three consequences follow mechanically.

1. **There is no conformance claim without an identifier list.** `OAIF2-067` states that an
   implementation MUST NOT claim conformance to an identifier the register does not state. A claim
   about "OAIF conformance" in the abstract is therefore not a weak claim, it is an unformable one.
2. **The obligation verbs are the ones the register uses.** `specification/core.md:5` reserves MUST,
   MUST NOT, SHOULD and MAY in the RFC 2119 / RFC 8174 sense and subjects them to normative approval,
   which has not happened. Measured census, reproducible with
   `sed -n '114,219p' specification/core.md | grep -o 'MUST NOT\|MUST\|SHOULD\|MAY' | sort | uniq -c`
   for the register and the same pipeline over `sed -n '1,113p'` for everything before it: inside §7
   (lines 114–219) 258 MUST, 84 MUST NOT, 5 MAY, 0 SHOULD; in §1–§6 outside it 8 MUST, 11 MUST NOT, 2
   SHOULD, 3 MAY. Those 24 verbs outside §7 are normative prose with no identifier and no case; they
   are tracked in `conformance/statement-map.md` and are not claimable today.
3. **No evaluator exists.** No tool in this repository scores a claim against the register. A claim is
   checked by a reader, which is why the evidence form in §4 is the whole of the discipline.

## 2. The two refusal facts a claim must survive

`specification/core.md:83` ("## 5. Conformance separation") decides two things this clause cannot
weaken.

- **The refusal is the normative result; the diagnostic is not.** The reference checker stops at the
  first rule it reaches, so two conformant implementations may name different rules for one invalid
  document. An implementation MUST NOT report success on a document that another conformant
  implementation refuses. A conformance claim therefore asserts *which documents it refused*, not
  *which rules it implements*.
- **Rule precedence is fixed** at six levels, structural schema first, voluntary composition profile
  last, and levels three to six only add obligations. A claim may not be narrowed by declaring a
  profile.

## 3. Levels, and the one this clause is honest about

`conformance/profiles.md` defines three profiles — `contract-only`, `executable-standard` and
`diagnostic` — and states each one's evidence situation. This clause binds a claim to a profile: a
claim MUST name exactly one profile, the grammar version it claims against, the conformance corpus
version, and the identifiers it does not meet. A claim that names no profile is not a `contract-only`
claim by default; it is refused under the fail-closed rule in `governance/compatibility.json`.

## 4. What an implementation may state today

Permitted, with evidence attached:

- that it admits or refuses a named document, citing the digest of that document and the reason string
  it produced;
- that it reproduces the canonical bytes of a vector in `conformance/manifest.json`, citing the
  vector id and its `sha256`;
- that it passes the kit cases in tck/cases/, citing case ids and the report `rungs_reached`, with
  `oaif/tck.py:115` understood as the rule that makes a near-miss refusal for another reason a
  `FORGED_PASS` rather than a result;
- which of the 106 identifiers it does not meet. `OAIF2-095` requires a report to state the external
  stage it defers together with what that stage requires, and to carry no approval.

Not permitted:

- "certified", "approved", "registered", "accredited", or unqualifiedly "OAIF-conformant";
- any rung above `REFERENCE_IMPLEMENTATION_EXECUTED` without naming who outside this repository
  reached it — `oaif/register.py:155` makes rungs four to seven external by definition and
  `oaif/register.py:148` fixes their order;
- a claim of compatibility with RFC 8785, ITU-T SDV, ASAM, ISO 26262, ISO 21448, UNECE R155/R156 or
  any national standard, because no such text is in this repository and none was read;
- a claim that a passing generated SDK tree proves target behaviour: every `sdk/*/manifest.json`
  records `toolchain.status` as `GENERATED_NOT_COMPILED`, and 0 of 120 binding-catalog rows are
  `DEVICE_EXERCISED`.

## 5. Self-certification

**Self-certification is not permitted as a status, and self-declaration with evidence is the only
act available.** The position is stated in `specification/references.md` and this clause adopts it
verbatim in force: the right to describe conformance is separate from the licence and is not granted
by it; the name OAIF, this specification and its schema identifiers carry no certification mark;
Apache-2.0 grants copyright and patent rights, not permission to represent a product as conformant;
no body has been designated to receive a claim and no tool in this repository evaluates one. A mark
policy would need a named authority, a defined process, an appeal path and a rights review, and none
of those exists here.

So the distinction this clause draws is:

| Act | Permitted? | Why |
| --- | --- | --- |
| Self-declaration naming identifiers, evidence and exclusions | YES | this is what `specification/core.md:221` describes |
| Self-certification ("we certify ourselves OAIF-conformant") | NO | no mark, no designated body, no evaluator, no approved normative status |
| Third-party attestation | NOT DEFINED | the role is designed at `research/independent-conformance-program-design-2026-12-21.md:67` §3 as witness / scorer, which records "none exists" for today; the programme document this row cited until 2026-12-24 (`interop-programme.md`, under this directory) is not a tracked path — WP-13 is PARTIAL, see `governance/relocation/wp-accounting-4.0.0.md:157` |
| An agent asserting conformance on an implementer's behalf | NO | agent-authored work is not an independent review |

The Implementation Conformance Statement in `conformance/ics-proforma.md` is the vehicle for the one
permitted act. Filling it in is a declaration. It is not, and cannot become, a certificate.

## 6. Relation to other conformance schemes

OAIF conformance and any external standard's conformance are **independent claim systems**. Neither
implies the other, and no combination of them is presently assertible from this repository:

- An OAIF declaration says nothing about ITU-T SDV conformance. The ITU-T SG21 SDV recommendation text
  is NOT_OBTAINED — source document not available in this environment; acquisition owner: ROLE
  `itu-t-sdv-text-acquirer` (VACANT). `SECONDARY_ONLY` for its existence: known from the owner's
  directive text, not from the primary source.
- The reverse also holds: an external conformance mark is not OAIF evidence. Nothing in the 106
  identifiers can be discharged by another body's certificate.
- Claiming both, in one sentence, requires a mapping between the two identifier systems. No such
  mapping exists here, and a row of `conformance/statement-map.md` whose external side has no OAIF
  statement is recorded out of scope with a reason rather than invented.
- `specification/architecture.md:216` is the existing precedent for the honest form of this sentence:
  the architecture description aligns published artifacts to ISO/IEC/IEEE 42010 element names, states
  the licensed text was not read, and declares it is not a conformance claim.

## 7. Clause-level citations

This repository already has a convention for an unverified clause claim, and this document adopts it:
`tests/test_architecture_inventory.py:45` defines the clause-claim pattern as the words "clause"
followed by a digit, and `tests/test_architecture_inventory.py:46` defines the token `NOT_VERIFIED`.
`tests/test_architecture_inventory.py:524` asserts that no clause-level citation appears in the
standards register at all, because no licensed clause text was read — "cite the edition and part, or
not at all".

Therefore, in every document under conformance/:

- a locator of the form *clause N* MAY appear only on the same row as `NOT_VERIFIED`, meaning "this
  locator was not checked against primary text in this environment";
- an edition, part or article locator MAY appear only with the source it came from, or with
  `SECONDARY_ONLY`;
- a row that cannot satisfy either form records `NOT_OBTAINED` and a named acquisition role. It is
  never left blank.

## 8. Errata, defects and what a claim does about them

A claim MUST state the erratum state of the identifiers it lists, using `conformance/errata.md`'s
identifiers. If an identifier the claim asserts has an open erratum that changes its observable
behaviour, the claim MUST be restated, not annotated. An implementation MUST NOT claim conformance to
a superseded revision of a contract, a grammar version or a corpus version; the lookup that decides
this is the fail-closed rule in `governance/compatibility.json`.

## 9. What this clause does not establish

It does not make any implementation conformant. It does not qualify the reference checker, which is
one implementation of the grammar and can never earn `INDEPENDENT_IMPLEMENTATION_VERIFIED` for itself.
It does not assert that the 106 identifiers are correct, complete or approved — `specification/core.md`
calls them *proposed* obligations, the register's status is candidate, and
`specification/architecture.md:241` refuses to reconstruct a decision log that would make them look
settled. It records no reviewer and no approval, and none can be recorded by an agent.

## 10. Intended check, not implemented in this wave

`CHECK_NOT_IMPLEMENTED`: a wave-3 test SHOULD assert that every document under conformance/ that
contains a locator matching the clause-claim pattern at `tests/test_architecture_inventory.py:45` also
contains `NOT_VERIFIED` on the same line, that no document under conformance/ contains the string
"certified" outside a sentence that forbids the claim, and that every `OAIF2-` identifier cited under
conformance/ resolves to a bullet of the §7 register. The assertion would join the existing
`OAIF2-067` obligation row; no new requirement row is proposed, and none is added here.
