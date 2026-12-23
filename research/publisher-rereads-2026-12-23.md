# Publisher re-reads, 2026-12-23 — AUTOSAR edition and ITU-T Y.4225 identity

Two publisher reads taken to settle questions this repository had inherited rather than verified. Both are
read-only fetches of public index pages; no restricted standard body text is held or reproduced here, and
nothing in this record admits a document as a normative input, aligns OAIF to a body, or asserts liaison,
participation or endorsement.

## 1. AUTOSAR's current release is R26-11 and the cadence is annual

Fetched directly from the publisher on 2026-12-23 and independently indexed against the tree:

- `https://www.autosar.org/standards/classic-platform` renders a "Current Release" heading and the link
  immediately under it filters `category:R26-11` with the anchor text "AUTOSAR Classic Release R26-11".
- `https://www.autosar.org/standards/adaptive-platform` renders a "Current Release" heading whose first
  listed link is "AUTOSAR Adaptive Release R26-11"; the same page then lists R25-11, R24-11 and R23-11 in
  descending order.
- `https://www.autosar.org/news-events/release-event` — "At the Release Event 2026, AUTOSAR experts
  addressed selected technical topics from Release R26-11".
- A specification PDF is served from a versioned path, `https://www.autosar.org/fileadmin/standards/R26-11/AP/…`,
  which is the concrete form of the rule `specification/references.md:17` already states: pin a release path,
  not the rolling portal.

**Probe-shape note, for any gate that adopts this figure.** A bare token grep such as
`grep -o "AUTOSAR Adaptive Release R[0-9][0-9]-[0-9][0-9]"` returns **two** hits on the Adaptive page
(R26-11 and R25-11) and cannot distinguish current from recent. The disambiguation is the "Current Release"
heading and the list order. A check written on the token alone passes on a stale edition.

Consequences:

1. The 2026-12-23 amendment at `research/standards-body-alignment-2026-12-21.md` that supersedes "R25-11
   latest" is corroborated by a second, independent read taken two days after the first capture. The
   supersession no longer rests on one capture.
2. **The cadence sentence in that file was wrong on its own evidence.** It read "Cadence verified twice
   yearly: R23-11, R24-11, R25-11" — every token it lists is a November release, and four consecutive `-11`
   releases across four years is an **annual** cadence. The claim asserted twice-yearly publication and then
   named once-yearly evidence. Corrected in place, with the wrong figure kept as dated text.
3. `bindings/catalog.json:1954` (R26-11 among "Edition tokens read from a fetched document"),
   `research/reference-provenance-2026-12-21.md:90` row 17 (`VERIFIED-EDITION` / "R26-11 (Classic and
   Adaptive)"), and `governance/platforms/platform-capability-matrix.md:135` are consistent with today's read.
   That last line carried a stale line-number citation — it pointed at `bindings/catalog.json:1943`; the
   token list is at `:1954` — corrected length-preserving in the same pass.
4. `specification/references.md:17` stays `NOT_VERIFIED` under this repository's own rule that an edition
   becomes an admitted input only by owner act. What this capture changes is the *reason*: the publisher has
   now been read twice, so the residual gap is admission, not observation. That is an owner decision, not a
   finding, and it is not closed here.

## 2. ITU-T Y.4225 is a digital-twin recommendation, not an SDV reference framework

Read from the publisher: `https://www.itu.int/rec/T-REC-Y.4225` (page footer reads "Updated : 2024-11-11").

- **Number and edition:** Y.4225 (07/24).
- **Title, quoted exactly:** "Requirements and capability framework of digital twin for intelligent transport
  system".
- **Status:** "In force".
- The series label on the page is `dt-ITS` ("Determined new Recommendation ITU-T Y.4225 (ex Y.dt-ITS)").

What the tree said before this read:

- `governance/attributes/regulatory-register.md` carried the row as "ITU-T Y.4225 (SDV reference framework, as
  named by the directive)" described as "Publicly described as a reference framework for software-defined
  vehicles".
- `governance/attributes/out-of-scope.md` excluded "ITU-T Y.4225 conformance or alignment" on the ground that
  the recommendation text is not held.
- `governance/attributes/digital-twin-attributes.md` maps Y.4225 to virtual-verification / repeatability
  framing at `NOT_OBTAINED`, and `governance/attributes/digital-twin-attributes.schema.json` records
  `external_basis: NOT_OBTAINED` for the same row.

Adjudication:

1. **The identifier and its status are now verified at the index level.** The recommendation exists, is in
   force, and its edition is 07/2024. The `NOT_OBTAINED` markers that mean "we do not hold the text" stay
   correct: a title read from a publisher index is not the recommendation body.
2. **The gloss was false.** Y.4225 does not describe itself as a software-defined-vehicle reference framework;
   it is a requirements and capability framework for a digital twin for intelligent transport systems.
   "SDV reference framework" is the directive attachment's phrase, and the register carried it hedged rather
   than checked. The row now states the publisher's title, URL, edition and status, and keeps the mislabel as
   a dated sibling naming its origin — directive section 5 asked for exactly this class of inherited claim to
   be tested against the original publisher.
3. **The mapping survives, on a better footing.** `digital-twin-attributes.md` cites Y.4225 for
   virtual-verification and repeatability framing; on the publisher's title that citation is *nearer* the
   document's actual subject than the SDV gloss implied, because digital twin is the topic. The row's purpose
   there needs re-anchoring, not withdrawal. Whether OAIF's attribute model should track that framework's
   capability model remains an owner decision, not an implementation task.

## 3. AUTOSAR CAPI 1.0 is a code baseline, and the directive's token is real

`conformance/statement-map.md` recorded, from the 2026-12-21 survey: "No CAPI edition is recorded anywhere
in-tree, so 'CAPI 1.0' is SECONDARY_ONLY from the owner's directive." That was true of the tree and wrong about
the publisher. Read on 2026-12-23:

- `https://www.autosar.org/capi` — page title: **"Common Adaptive Platform Implementation (CAPI)"**; meta
  description: "AUTOSAR CAPI provides a collaborative code base for software-defined vehicles, supporting more
  efficient development and research activities."
- The same page's navigation names a **"CAPI 1.0 Release"** at `/capi/capi-release`, and its "GitHub
  Repository" link resolves to `https://github.com/AUTOSAR/capi/releases/tag/v1.0.0`, which returns **HTTP 200**.
- `https://www.autosar.org/capi/capi-release`: "AUTOSAR released the first version of the Common Adaptive
  Implementation (CAPI). It follows the widely-used AUTOSAR Adaptive Platform release **R20-11** and has
  already forward-looking compatibility with some **R23-11** interfaces. It implements all **15 core
  functional clusters** including Communication, Execution Management, Logging, and Diagnostics." The release
  event page carries "From Specification only to Execution - The Release of CAPI 1.0".
- Licensing, quoted from the same page: "the commercial exploitation of the contained material requires a
  license to such intellectual property rights… If you are interested in commercial exploitation of released
  AUTOSAR Work, please apply for a AUTOSAR partnership."

Three consequences:

1. **"CAPI 1.0" is not an unverified token.** The edition is named by the publisher, with a resolvable release
   tag. The survey's SECONDARY_ONLY marker is superseded in its own row, with the original sentence kept as
   dated text — and the row's *artifact* claim survives, because nothing was downloaded here: the CAPI code
   baseline is not held, so `governance/compatibility.json`'s `autosar-capi-1-0` lane correctly stays
   `NOT_OBTAINED` with empty evidence.
2. **CAPI is an implementation, not a specification family.** Its own page anchors it to Adaptive Platform
   R20-11 with partial R23-11 interface compatibility. So no OAIF clause or requirement can be mapped "to
   CAPI" — a binding row that wanted a normative anchor would pin AP R20-11, and CAPI would be evidence of
   one implementation's reading of it. That is the shape directive section 1 asks this repository to keep:
   provider realization stays outside the normative contract scope.
3. **A naming drift worth recording before someone "fixes" it.** The /capi page title and menu say "Common
   Adaptive **Platform** Implementation"; the /capi/capi-release body says "the Common Adaptive Implementation
   (CAPI)". Both are the publisher's words on 2026-12-23, and the probe above returns only the first form. A
   crosswalk that keys on the expansion rather than the token will miss one of them.

## Reproduction (all read-only)

```text
curl -s https://www.itu.int/rec/T-REC-Y.4225 | grep -o "Requirements and capability framework of digital twin[^<]*"
curl -s https://www.autosar.org/standards/classic-platform | tr '\n' ' ' \
  | grep -o -i ".\{0,60\}Current Release.\{0,110\}"
curl -s https://www.autosar.org/news-events/release-event | grep -o -i "Release R26-11"
curl -s https://www.autosar.org/capi | grep -o -i "Common Adaptive[^<]*"
curl -s https://www.autosar.org/capi/capi-release | grep -o -i "follows the widely-used AUTOSAR[^.]*\."
curl -sIL https://github.com/AUTOSAR/capi/releases/tag/v1.0.0 | grep -E "^HTTP"
```

Run 2026-12-23. The first returns the title twice (page title and heading); the second shows the R26-11
filter link under the "Current Release" heading; the third returns the release-token mention on the event page;
the CAPI trio returned the two expansions, the R20-11/R23-11 sentence, and `HTTP/1.1 200 OK` for the release
tag. Note that the last of those is a redirect-following HEAD against a third-party host and is a reachability
measurement, not a claim about the artifact's contents.

Sources: [AUTOSAR Classic Platform](https://www.autosar.org/standards/classic-platform),
[AUTOSAR Adaptive Platform](https://www.autosar.org/standards/adaptive-platform),
[AUTOSAR Release Event](https://www.autosar.org/news-events/release-event),
[ITU-T Y.4225](https://www.itu.int/rec/T-REC-Y.4225).
