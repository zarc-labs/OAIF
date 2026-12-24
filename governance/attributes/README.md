# Domain attribute registers — proposed, not normative

Lane W2-E, authored 2026-12-22 against baseline `b2e702d79866ad94709fb7c55e52c2c57d22b25c`. This
directory holds registers and **draft** schema extensions for five cross-cutting concerns:
cybersecurity (WP-14), regulatory mapping (WP-15), digital-twin verifiability (WP-25), EU AI Act
(WP-27) and safety (WP-31).

Nothing in this directory is normative, admitted, reviewed or approved. No gate reads these files and
no file in this directory is cited by `governance/completion-register.json`. `normative_admission` is
`APPROVED` at the gate register (`governance/release-gates.json:13`, vocabulary declared at `:34`),
moved by the owner decision of 2026-12-24 recorded at `governance/adr/normative-admission-2026-12-24.md`. That decision admits the specification set
the derivation register classifies as normative and reaches nothing in this directory, so RFC 2119
obligation language still appears nowhere here. The actor
for every drafting decision recorded in these registers is `DELEGATED_AGENT`; person slots are
`VACANT` or `NOT_RECORDED`, and no reviewer, approver or sign-off is implied.

## Why the draft schemas live here and not in schemas/

Each `*.schema.json` in this directory is a **proposal awaiting relocation**. It is not a normative
surface and must not be treated as one. Three committed facts force the location, not preference:

1. `oaif/contract.py:36` `DATA_DIRS` is a three-way lock — read by `.github/workflows/verify.yml`
   through `ast.literal_eval`, and pinned equal to the directories the shipped code actually opens by
   `@identity tests/test_packaging.py`. No wave-2 lane may make package code open a new location.
2. schemas/ is owned by lane W2-B this wave. `schemas/interface.schema.json` is additionally
   byte-locked by the freeze manifest's digest pins -- 559 rows at the `b2e702d` baseline, **629** rows
   over 630 tracked files at `446e1dd` (2026-12-23) -- so any edit there requires the register and the
   manifest to be regenerated in the same wave.
3. No new artifact may claim a register row this wave — but the reason is the write-set map, not the
   ceiling. measured 2026-12-23 at `446e1dd`: the register is 789,049 B, **210,951 B inside** `oaif/register.py:1637 PUBLICATION_LIMIT = 1_000_000`; the 267-byte figure this item carried was measured against the cap that owner decision F-8 (`e3b7d5e`, 2026-12-22) decoupled the bound from `MAX_BYTES`, replacing the derived `MAX_BYTES * 3 // 4` = 786,432 replaced, and the register is 2,617 B over that retired cap today.

A proposal in this directory can therefore be read, argued with and rejected without touching a single
digest. Relocation into schemas/ is a later, owner-authorized act with its own digest cascade; until
it happens, the reference checker does not read these files and a contract that carried their
attributes would be refused as an undeclared key.

## The recurring finding across all five registers

The dialect-3 grammar already declares far more than the normative corpus uses, and the reference
checker already enforces part of it. Every re-measurement below was taken at the baseline; the commands
are printed in each register.

| Measured | Value | Command shape |
| --- | --- | --- |
| Normative contracts / members / types | 25 / 410 / 869 | walk `collection/contracts/*.json` |
| Used keyspace: root / member / type keys | 6 / 5 / 10 | key union over the same 25 files |
| Facet families declared at `schemas/interface.schema.json:698` | **14** | `len($defs.facets.properties)` |
| Profiles declared at `schemas/profiles.json` | 19 | `len(profiles)` |
| Facet families instantiated by the 25 normative contracts | **0** | key-membership test, not substring |
| Contract-shaped documents **outside** the collection that instantiate facets | **53** | walk `tck/fixtures/**/*.json`, `examples/**` |
| TCK cases whose claim defers to an external evidence level | 11 of 20 | `tck/cases/*.json` `.external.level` |

The 53 files matter more than they look. `facets.trust` is instantiated by 16 of them, `facets.timing`
by 6, `facets.simulation` by 3, `facets.ai`, `facets.safety`, `facets.diagnostics`, `facets.compute`
and `facets.robotics` by 1 each (`examples/safety_observation.yaml`,
`examples/simulator.yaml`, `examples/ai_perception.yaml`, tck/fixtures/TCK-TIME_DOMAINS/pass/). So
for most of the attributes the work packages asked for, **the design question is already answered**: a
carrier exists, has a worked example, and in several cases has a checker refusal behind it. The open
work is instantiation plus a dialect-4 projection, not vocabulary invention. Each register says which
concerns fall into that category and which genuinely have no carrier.

## Dialect 4 blocks every one of these attributes

collection/dialect4/ is a second complete grammar, not a notation variant. It has no field —
under any name — for `facets`, `$defs/outcome` or `profiles`, and no field for anything proposed in
this directory. Every attribute in these registers is therefore flagged
`DIALECT4_PROJECTION: NONE_UNPROJECTABLE_TODAY`. A contract that instantiated one would lose it in the
projection silently, because `generate_collection.py --check` compares against whatever the emitter
already produces. This is the same accident-of-data mechanism that `access` demonstrates at smaller
scale, recorded in the wave-1 preservation matrix.

## Provenance discipline used in these registers

Per the wave-2 external-source rule, every external assertion carries exactly one of:
`OBTAINED_AT=<revision>` (artifact actually fetched and read this session, URL quoted),
`SECONDARY_ONLY` (known from the owner's directive text or from a non-primary web source, not from the
standard), `NOT_OBTAINED — source document not available in this environment; acquisition owner: <role>`.
Clause-level claims about a standard nobody opened are additionally marked `NOT_VERIFIED`, following
the repository's own convention: `tests/test_architecture_inventory.py:45-46` declares `CLAUSE_CLAIM`
and `NOT_VERIFIED`, and `:526` forbids any clause citation in `specification/references.md` at all.

Network state on 2026-12-22 from this host, so the absence is recorded rather than hidden:
`https://unece.org/...` returned HTTP 403 and the EUR-Lex HTML retrieval returned HTTP 202 with a
zero-byte body. No primary regulatory text was readable from this environment, so no
`OBTAINED_AT` token appears anywhere in these five registers.

## Registers

| File | Work package | Headline decision |
| --- | --- | --- |
| `cyber-attributes.md` + `cyber-attributes.schema.json` | WP-14 | Reuse `facets.trust`; exclude CIA modelling to ZARC §5; draft locators only for sensitivity class and Cybersecurity Interface Agreement state |
| `regulatory-register.md` | WP-15 | Map by evidence structure, never by discharge; every obligation lands on a role, not on OAIF |
| `out-of-scope.md` | WP-15 constraint 7 | Operational cybersecurity assessment, physical qualification and regulatory certification are stated out of scope |
| `digital-twin-attributes.md` + `digital-twin-attributes.schema.json` | WP-25 | Instantiate `facets.simulation`; draft fidelity/coverage/ODD/provenance as new, because those four have no carrier |
| `ai-act-attributes.md` + `ai-act-attributes.schema.json` | WP-27 | Scope exclusion with rationale as the honest answer for Articles 9-15; model metadata reuses `facets.ai`; new fields are locators only |
| `safety-attributes.md` | WP-31 | No ASIL attribute at all — explicit exclusion; `facets.safety` is a documentation record and a safety-timing attribute is unfalsifiable today |
| `sotif-mapping.md` | WP-31 | SOTIF constructs have no carrier in either dialect; mapping recorded as a gap register |
