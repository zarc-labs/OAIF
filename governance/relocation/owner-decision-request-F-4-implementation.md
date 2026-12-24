# Owner decision request — what fork F-4 leaves undetermined

**Filed:** 2026-12-23, actor `DELEGATED_AGENT`, against the candidate carried on `4.0.0` / `pre-main` /
`main` at `b3ee4be` plus this wave. **Status:** `ANSWERED 2026-12-23` by rows G-1 and G-2 of
`governance/owner-decisions-2026-12-23.md`, which split the bare tokens instead of authoring a union
grammar; the questions below are kept as they were filed, with the answer recorded against each. **Review status:**
`NOT_RECORDED` — this file names no reviewer, no approver and no date on which anyone reviewed anything,
and an agent-authored request is not a decision (`governance/decision-model.md` §4).

## 1. Why this exists instead of a union grammar

`governance/owner-decisions-2026-12-22.md` row F-4 answers the fork §6 of `grammar/DECISION.md` asked:
define a union grammar, demote neither existing artifact, and give the 5-state action lifecycle, the
primitive vocabulary, the lexical regexes and the syntax classes each a declared carrier. That answer is
direction, and the same file says so: "The union grammar (F-4) is a design and conformance programme, not
an edit; it has no acceptance evidence at this revision and none is claimed."

The engineering that does not depend on further instruction has been done, on the same day: the
duplicate-claimant detector `grammar/DECISION.md` §7 listed as `CHECK_NOT_IMPLEMENTED` is now four gates
in `tests/test_artifact_classes.py` (`test_identity_token_has_exactly_the_declared_claimants`,
`test_identity_claimants_are_the_rows_the_register_labels`,
renamed from `..._register_suspends` when G-1 closed the fork,
`test_the_two_identity_claimants_admit_no_common_record`). A second claimant to `oaif/4.0.0` cannot arrive
silently. The rest of F-4 cannot be written without the four answers below, and inventing them would be
authoring the standard rather than implementing a decision — which the directive forbids and which a
reader of a released grammar would have no way to detect.

## 2. The four questions

Each is stated with what the tree shows today, the options a reader can see, and what choosing each moves.
Nothing here recommends an answer; the options are named so that a decision can be recorded against
something specific.

### Q1 — What is a carrier?

Row F-4 requires each of four classes to have a "declared carrier" and does not say what kind of thing a
carrier is. The four classes do not share a home today, which is why one word is not enough:

| Class | Where it lives now | Measured by |
| --- | --- | --- |
| 5-state action lifecycle | `collection-4.0.0/dialect4/model.py:18` as `ACTION_TRANSITIONS` — code | `grep -n ACTION_TRANSITIONS collection-4.0.0/dialect4/model.py` |
| primitive vocabulary | `oaif/contract.py:70` as a Python set literal — in **neither** schema | `grep -n "^PRIMITIVES" oaif/contract.py` |
| the lexical regexes | 62 EBNF productions in `grammar/ebnf.txt`, and 8 compiled regexes in `oaif/contract.py` — the notation and the enforcement are separate artifacts that can disagree | `grep -c "::=" grammar/ebnf.txt`, `grep -c "re.compile" oaif/contract.py` |
| syntax classes | dialect 4 root (`types`, `interactions`, `identity`, `revision`, `purpose`) versus interface `$defs` (`namedType`, `unit`, `member`, `exactEndpoint`) | `python -c "import json;print(sorted(json.load(open('collection-4.0.0/dialect4/schema.json'))['properties']))"` |

Visible options: a production of the union grammar; a node (`$defs` entry, `enum`, `const`) inside it; or a
pointer from it to an implementation symbol. The third keeps the checker authoritative over its own
vocabulary, which `specification/core.md:5` ("the reference checker is not a substitute for the
specification") argues against; the first two move facts that today live in code into normative prose,
which makes them subject to the admission gate in `governance/release-gates.json` -- `APPROVED` for the
frozen candidate's existing text since 2026-12-24, and an un-admitted change for prose this request would add.

**Recorded against, 2026-12-23 (G-1).** There is no union grammar for a carrier to live in, so the
question is dissolved rather than answered — but the obligation behind it survives in a different shape:
with dialect 4 normative, the four classes above are carried by dialect 4's own artifacts (its schema, its
checker, `grammar/ebnf.txt`'s D4-tagged productions), and what is still owed is the *residual* — the 7
capabilities the interface grammar expresses and dialect 4 does not, each of which must get a declared
carrier or a documented successor in `grammar/capability-matrix.md`. That is where the work now stands.

**Recorded against, 2026-12-24 (owner direction "carry what exists", on the residual above).** The owner
directed that each residual row get a dialect 4 carrier where a dialect 4 construct actually exists, and that
where none exists the row be documented explicitly as a non-goal of the grammar or as a capability owned by a
named artifact — no silent gap and no invented carrier. Measuring the residual before writing anything changed
its size: the figure the paragraph above records, 7, is the number of *capability groups* §7 of
`grammar/capability-matrix.md` draws, and those seven groups span **13 rows** of §1 — D3-11, D3-14, D3-16,
D3-18, D3-19 to D3-23, D3-24, D3-25, D3-28, D3-29 — while the `not-yet-migrated` plus `externally-owned`
population that the obligation actually describes is a different 13, which drops D3-19 (already
`superseded-with-successor`) and adds D3-39, the read-path census that §7 explicitly excludes from its own
count. The residual worked against was therefore 13 rows, not 7, and the correction is recorded in
`grammar/capability-matrix.md` §8 rather than by rewriting the 2026-12-23 text above or the dated owner-decision
row it answers. Outcome of the adjudication, against the key enumeration of `collection/dialect4/schema.json`
(53 key names, none of them `stream`, `outcome`, `effect`, `timing`, `distribution`, `adaptation`, `compute`,
`state`, `profile`, `extension`, `external`, `tensor`, `shape`, `layout` or a digest): **0 of the 13 rows gained
a dialect 4 carrier**, because none exists; **5 rows are recorded as intentional non-goals of the grammar** with
the disclaiming clause cited (D3-11, D3-14, D3-18, D3-20, D3-29); **4 rows are recorded as owned outside the
grammar by an artifact verified to hold them** (D3-22, D3-23, D3-24, D3-25); **4 rows stay
`not-yet-migrated` and are not closed** (D3-16, D3-21, D3-28, D3-39), which are the only capability gaps left
open by this direction. The §1 class census moves from 19 preserved / 6 narrowed / 6 superseded / 10 unmigrated /
3 externally-owned to 19 / 11 / 6 / 4 / 4, summing to 44 either way. Q1's own question remains dissolved as the
paragraph above records — this discharges the residual obligation behind it, not the union grammar. Nothing here
admits, approves or reviews anything: `governance/release-gates.json:13` held `normative_admission` at
`NOT_APPROVED` when this request was written -- it reads `APPROVED` now, moved by the owner's separate decision of 2026-12-24 recorded at `governance/adr/normative-admission-2026-12-24.md`, not by anything this file did -- and a row recorded as `externally-owned` states where a capability lives, not that anyone
accepted it. One path note, since the table in Q1 above is quoted unchanged: `collection-4.0.0/dialect4/` is not
a path in this tree at this revision — owner decision G-2 of 2026-12-23 relocated the dialect to
`collection/dialect4/`, which is the path every 2026-12-24 citation here and in `grammar/capability-matrix.md`
§8 uses.

### Q2 — What shape is the union?

Three shapes are consistent with "union grammar" and they are not interchangeable:

* **one schema accepting either record language** (`oneOf` over the two current roots) — keeps both
  artifacts byte-identical, but the union then validates a document by which dialect it happens to look
  like, and a document that fits neither shape is refused with an error about the union;
* **one superset schema with optional members** — a single record shape, which means the interface's
  `members` and dialect 4's `interactions` become concurrently expressible, and every field that is
  required in one today is optional in the union or the union refuses records that are valid now;
* **two schemas behind one token with a discriminator** — least change to either artifact, and the option
  the checker already implements in effect, since `oaif/contract.py:560` takes a schema *file name* from
  its caller and no file under oaif/ names `collection-4.0.0/dialect4/schema.json` at all.

Q2 decides whether "no record conforms to both" (proved by
`test_the_two_identity_claimants_admit_no_common_record`) stops being true, which is the whole content of
criterion D1.

**Recorded against, 2026-12-23 (G-1).** Not built. G-1 split the bare tokens instead of authoring a union
schema, so none of the three shapes is adopted, and the property this question turned on — that no record
conforms to both grammars — is now the intended consequence of a compatibility split rather than the
failure that criterion D1 measured.

### Q3 — Does the union own `oaif/4.0.0`, and does that demote anything?

"Demotes neither existing artifact" and "one authoritative normative grammar" collide unless one of three
things is decided:

* the union is authoritative **under the same token** — then the two current schemas become sub-grammars
  of a third authority. Their bytes are untouched, their standing is not, and a reader who cites
  `schemas/interface.schema.json` as authoritative is citing a delegate;
* the union takes a **new token** (`oaif/4.1.0` or similar) — then `oaif/4.0.0` still names two
  incompatible grammars, D1 keeps failing, and the fork is answered by addition rather than resolution;
* the two tokens are **retired** toward the union's — which is a version change to a shipped identity and
  contradicts "demotes neither" in the plainest reading.

The decision text does not choose among these, and the choice is visible downstream: 30 files under
collection-4.0.0/dialect4 carry the quoted identity string and 25 of them are contract documents
(`git ls-files 'collection-4.0.0/dialect4/contracts/*' | wc -l`), so a re-tokening is a content migration
of those rows, not an edit to a grammar file.

**Recorded against, 2026-12-23 (G-1).** Both of the first two options were refused and the third was
taken in reverse: the interface grammar does not retire toward the union, it returns to the token its own
25-record corpus already declared. `oaif/4.0.0` names one grammar now, `oaif/3.0.0` names the other, and
"demote neither" is withdrawn by the owner's own words — a demotion of standing, never of bytes: no 3.0
record was rewritten to 4.0.0 and no file was deleted. The migration cost this paragraph prices is real and
was paid: retokening touched the schema const, the prose that cites the token, and the emitted SDK, and is
length-preserving, so octets hold and only digests move.

### Q4 — Where does the union live?

No text in this repository places the union grammar. Placement is not cosmetic here: the freeze manifest
pins paths, `governance/normative-status.json` classifies paths, `governance/relocation/review-census-*.csv`
enumerates them, and `tests/test_layout.py` gates where a module may be imported from. A union under
grammar/ lands in the lane that authored `ebnf.txt`; under schemas/ it lands among the published
structural schemas with a `$id` and a site path; under collection-4.0.0/ it inherits the collection's
separate discovery route. Each answer implies a different set of re-pins, and one of them implies the
interface schema's published `$id` stops being the identity a normative grammar is read from.

**Recorded against, 2026-12-23 (G-1, with G-2).** No new artifact is placed. The existing normative schema
moves from `collection-4.0.0/dialect4/schema.json` to a version-independent active path under G-2, which is
the re-pin this paragraph prices, and the interface schema's published `schemas/…` URI is retained and
re-labelled rather than moved, because a moved published path is a silent break for a consumer this
repository does not own.

## 3. What is owed besides the answers

Answering Q1–Q4 does not by itself discharge F-4. Still outstanding after the union exists:

* a per-type classification for the shared record types the owner's §4 records as "22 undeclared". That
  figure is routed to `governance/ownership/acquisition-register.md` OQ-3, **which does not exist** —
  `grep -c OQ governance/ownership/acquisition-register.md` returns `0`, and the file's rows carry no
  identifiers at all. No file in the tree defines "shared record type" either, so the count cannot be
  re-derived or checked. The routing needs re-filing before the work can be assigned;
* the acceptance evidence F-4's own consequence paragraph says does not exist, and which this request
  does not manufacture;
* re-admission of any capability that moves from `oaif/contract.py` into normative prose, which is an
  owner act under `governance/release-gates.json` (`normative_admission`, `NOT_APPROVED` when this text
  was written and `APPROVED` by the owner decision of 2026-12-24).

## 4. What this file does not do

**Dated, 2026-12-23:** this file decided nothing when it was filed, and it still decides nothing — the
decisions are row G-1 and row G-2 of `governance/owner-decisions-2026-12-23.md`, and the implementing
gates are in `tests/test_artifact_classes.py` and `tests/test_version_authority.py`. What follows is kept as
the request half of that record.

It decides nothing. It records no reviewer, approver, review date, admission or authorization. It does not
weaken `governance/maturity-model.md` criterion D1 or move any gate: D1 remains **not met** at the
revision this file lands on, and the four new gates in `tests/test_artifact_classes.py` are what keep
that reading measured rather than asserted. Answering Q1–Q4 is the owner's act; implementing the answer is
engineering that this lane can then finish.

## Addendum, 2026-12-24

The owner answered the admission question this request raised on a different track, on 2026-12-24: the
decision is recorded at `governance/adr/normative-admission-2026-12-24.md` and carried in
`governance/release-gates.json` as `normative_admission: APPROVED` with its `decisions` entry. That closes
the gate limb above and leaves this file's own subject untouched: the F-4 implementation questions Q1-Q4 are
still unanswered, `governance/maturity-model.md` criterion D1 is still **not met** at the revision this file
lands on, and no part of the admission discharges, approves or reviews the relocation work described above.
