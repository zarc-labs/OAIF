# OAIF platform capability matrix

Format: `oaif.platforms.platform-capability-matrix/1.0.0`. Authored 2026-12-22 against baseline
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`, branch `recon/w2-f`, work package WP-29.

`status: DESIGN_ONLY` · `approval: NOT_GRANTED` · `platforms_booted: 0` · `devices_qualified: 0`

## 1. The boundary, in this repository's own words

This document maps **contract semantics across candidate platforms**. It is not an adaptation layer, not a
porting guide and not a hardware abstraction. Three committed statements decide that, and they are quoted
rather than paraphrased:

- `governance/contract-only-scope.md`: "OAIF is an interface and contract specification, not an
  implementation platform. Its normative content must be hardware-, operating-system-, middleware-,
  language- and vendor-neutral." Its ownership table then assigns the row
  "Hardware, drivers and execution engines | **No implementation dependency** | ZARC or other providers",
  and "Interaction, lifecycle and quality-of-service semantics | **Specify observable obligations** |
  **Execute and measure**".
- `oaif/architecture.py:16-19`: "Every class here is an author declaration: no row is a measurement of a
  real ECU, hypervisor, scheduler or cloud service … A class is admitted as a *describable* architecture,
  never as a supported or certified platform."
- `specification/architecture.md:210`: "**Bounded execution: no claim is made.** … No resource consumption
  is estimated anywhere in this repository, and no reader may infer one."

A fact that changes what can be cited: the word **`HAL` appears nowhere in the normative text** —
`grep -rniE "\bHAL\b" specification/ governance/ --exclude-dir=platforms` returns 0 lines, and the only two
occurrences in the repository are `bindings/catalog.json:400` and
`research/reference-audit-2026-12-20.md:112`, both about the *Android* vehicle interface. OAIF's
non-implementation of a hardware abstraction is therefore expressed as a **responsibility split**, not as a
denied component. Say the split, not the denial: there is no `HAL` row to map a platform onto.

Consequence for this matrix: no cell may assert that a platform *runs* OAIF. A cell asserts only whether a
contract construct has a carrier that survives a change of platform **in the declarations this repository
holds** — which for most constructs is decided before any platform is chosen.

## 2. What OAIF actually offers as a portability axis

The portability vocabulary in the repository is **substrates**, not products.
`oaif/architecture.py:52` `SUBSTRATES` = `bare_metal`, `rtos`, `posix`, `microkernel`, `container`,
`virtual_machine`, `hypervisor_partition`, `accelerator_offload`, `external_service`, `unspecified` — ten
tokens. Each architecture class declares which substrates a component in it may run on
(`oaif/architecture.py:78`), `HOSTABLE` (`:59`) says which substrate can host which, and
`review()` (`:537`) refuses a component placed on a substrate its class does not declare, or nested in a
host that cannot carry it. Each class also declares a `ceiling` — the strictest timing obligation admissible
there without a stated `reservation`.

Substrate-level facts, all from `oaif/architecture.py` and mirrored in
`governance/architecture-coverage.json` (29 rows, all `state: MODELLED`, `devices_cited: 0`,
`interfaces_exercised: 0`):

| Substrate class | `ceiling` | In-repo assumption (quoted) |
| --- | --- | --- |
| `rtos` | `hard` | "A bounded scheduler with declared priorities; a timing obligation is met by configuration the operator controls." |
| `posix` | `firm` | "General-purpose scheduling, so a hard obligation placed here needs a stated reservation or is refused." |
| `microkernel` | `hard` | "Drivers and services run as separate address spaces, so an interface's failure domain stops at the server that answers it." |
| `container` | `soft` | "A shared kernel with a namespace boundary; the class carries no isolation claim beyond that boundary and inherits the host's update model." |
| `virtual_machine` | `firm` | "A complete guest OS, so a component here may carry its own update and restart cycle independent of a neighbour." |
| `hypervisor` | `hard` | "The isolation boundary a mixed-criticality mix relies on; partitions are peers, so no partition may be described as hosting the one that isolates it." |

Note what `rtos`'s assumption contains and what the grammar does not: it says "declared priorities", but
OAIF has **no priority field** — see `middleware-capability-matrix.md` §4. The assumption is prose about a
substrate class, not a checkable contract clause.

## 3. Platform rows

Status vocabulary is borrowed unchanged from the catalog so nothing new is invented:
`PLANNED_NOT_TESTED` / `EXECUTABLE_SLICE`, `NO_SLICE_RECORDED` / `HOST_BINDING_ONLY` /
`ABSENCE_REFUTED` / `DEVICE_EXERCISED` (`schemas/binding-catalog.schema.json:63-68`). Evidence levels E0–E3
are as defined in `middleware-capability-matrix.md` §2. `SECONDARY_ONLY` means the platform is known from
the owner's directive text, not from a primary source; no platform specification, release note, SDK or
installed system was opened for this document.

| Platform | Catalog anchor | Row state / evidence | OAIF construct coverage | What blocks a stronger row |
| --- | --- | --- | --- | --- |
| **Linux** | `bindings/catalog.json:1943` (`OEMIF-OS-MIDDLEWARE` names Linux and Ubuntu among its members) | `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` | substrate `posix` and `container` are declared classes with ceilings `firm` and `soft`; four slices (`canfd_linux_abi_u32`, `canxl_linux_abi_u32`, `ethernet_local_abi_u32`, `tsn_8021q_frame_u32`) read **Linux UAPI headers** | the CAN FD/XL and Ethernet legs compile against pinned Linux headers and check `_Static_assert` layout without opening a socket; `architecture-02-target.md` §5 names `tests/peers/automotive_abi.c` the one genuine §5 conflict. `NOT_OBTAINED` — no Linux target was booted; acquirer: `HARDWARE_LAB_OWNER`, blocker `PHYSICAL_HARDWARE_REQUIRED` |
| **QNX** | `bindings/catalog.json:1943` (QNX named as a member of the OS/middleware evaluation family) | `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` | maps to no OAIF token: `qnx` appears nowhere in `oaif/`, `schemas/` or `bindings/catalog.json` outside that family list | the family row's own scope records "10 of 12 member records yielded a document this session could read, and **none of them names an interface definition**, so no OAIF core member has an admitted mapping here and none is drafted from an organization's name". `NOT_OBTAINED` — QNX Neutrino release, MAN/POSIX surface and licence; acquirer: `RIGHTS_AND_LIAISON_OFFICER`, blocker `EXTERNAL_SPECIFICATION_REQUIRED` + `LICENSING_AUTHORIZATION_REQUIRED` |
| **Android Automotive (AAOS) / SDV** | `bindings/catalog.json:388` (`ANDROID-VHAL`), `:406` (`AIDL`) | `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` (both) | closest real carrier is `sdk/WIT_WASI` and the `component` layer, neither of which is AIDL | `ANDROID-VHAL` scope: no bindable VHAL artifact; "the container has no Android SDK or NDK: command -v for the aidl tool exited 1"; AIDL row: "Without the compiler no .aidl description can be turned into stubs". `specification/references.md:33` holds Android Automotive at `NOT_VERIFIED`. `NOT_OBTAINED` — VHAL AIDL definitions with a release tag plus an emulator or device; acquirer: `BINDING_QUALIFICATION_OWNER` |
| **AUTOSAR Adaptive** | `bindings/catalog.json:177` (`AUTOSAR-ADAPTIVE`) | `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` | `AUTOSAR-FO` (`:195`) carries the SOME/IP message slice at E2 — a **protocol** slice, not the Adaptive platform | row's own text: publisher page says files are for "INFORMATION ONLY" and "the commercial exploitation of the contained material requires a license"; "the Adaptive Foundation release whose machine-readable ARA APIs and method/field binding tables a mapping would follow was not downloaded or read here, the recorded environment has no ARA/POSIX runtime, no adaptive platform build and no target to run one on". `NOT_OBTAINED` — ARA API set + licence position; acquirer: `RIGHTS_AND_LIAISON_OFFICER` |
| **AUTOSAR Classic** | `bindings/catalog.json:159` | `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` | none | same rights notice; `qualification` = "Rights-cleared ARXML import/export; signal/service types, SWC ports, deployment, timing and E2E" |
| **Eclipse S-CORE** | `bindings/catalog.json:298` | `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` | none | see `executable-standards-policy.md` §3; `research/eclipse-platform-mapping-2026-12-21.md` keeps the whole Eclipse family at draft |
| **Bare metal / RTOS class** | `oaif/architecture.py:138`, `governance/architecture-coverage.json` | declared class, `MODELLED` | `ceiling: hard`, `HOSTABLE` refuses nesting a container inside it | no product is named by the class, deliberately |

`governance/contract-only-scope.md` puts `oaif/native*.py`, `tests/peers/` and
`requirements-verification.txt` **outside the contract-only lane, "retained pending separate relocation"**,
and states the strict whole-repository boundary is "**not yet satisfied**". Everything in the Linux column
therefore sits in quarantined code, not in the contract surface.

## 4. Portability of contract semantics, per construct

The question WP-29 asks is: does a construct survive moving from AAOS to QNX to Linux to AUTOSAR Adaptive?
Answered from the declarations, because a platform was never consulted.

| Construct (occurrences in the 25 normative contracts) | Platform-dependent? | Disposition | Why |
| --- | --- | --- | --- |
| `uint32` (scalar domain of every exercised slice) | no | EXACT everywhere | the domain is decimal-bounded and endian-stated; E2 only |
| `text` + `max_bytes` (`Label` 160, `Id` 240; **50** text types, all bounded) | **yes — by encoding, not by contract** | LOSSY | a byte bound is portable; a *representation* of a text value is not. Nothing in the collection names an encoding, so a platform's default becomes the rule — `sdk/*` `carrier_class` already restricts to "escape-free strings … plain-ascii keys" |
| `rational` + `range` + `unit` (66 scalar types, all with `base` and `range`, 62 with `unit`) | no, by design | LOSSY | exact rationals have no platform analogue; `CAP-EXACT_DECIMAL_AND_RATIONAL_VALUES` "no executable binding family encodes them today". Unit codes stay lexical: `GSDV-04` is `RECORDED_DEFERRED_NEEDS_EVIDENCE[EXTERNAL_SPECIFICATION_REQUIRED;LICENSING_AUTHORIZATION_REQUIRED]` |
| `record` + `field.required` (435 records, 2925 fields, 2695 required / 230 optional) | **yes** | LOSSY | field ordering is deliberately unspecified — `CAP-RECORDS_AND_STRUCTURES`: "field ordering semantics stay undefined here on purpose (a binding must state them)". Every target platform will state it differently |
| `union` + `variants` (205 union types) | **yes** | LOSSY | no discriminant code exists (`CAP-UNIONS`); AAOS, QNX, Adaptive and DDS each assign one |
| `sequence` + `max_items` (13 of 869 types) | no | LOSSY | the bound is portable, the encoding of a length prefix is not; no slice carries a sequence at all |
| `bytes` + `max_bytes` (**25** bytes types) | **yes** | LOSSY | alignment and padding are platform facts; OAIF declares neither |
| member `availability` (410/410 = `optional`) | **no — and that is the finding** | NOT_EXPRESSED | it is the collection's only optionality carrier and every executable slice refuses it (`CAP-NULLABLE_AND_OPTIONAL_VALUES`), so it is lost identically on all four platforms |
| member `kind` `property`/`event` (205/205) | **yes** | LOSSY | the pair is expressible as AAOS property+subscription, an Adaptive event, a DDS topic and a SOME/IP notification — none of which share a liveness, ordering or duplicate rule |
| `access: read` (205 of 410, constant-valued) | no | LOSSY | a field whose only legal value is `read`; `architecture-02-target.md` F-7 proposes deleting it rather than mapping it |
| `facets.*` (**0 of 25 contracts**) | yes, in principle | NOT_EXPRESSED | the QoS, distribution, trust, safety and compute limbs are where a platform *would* disagree, and the collection never uses them |
| `outcome` enum (12 values, `$defs/outcome`) | **yes** | NOT_EXPRESSED | 0 structural uses; `CAP-ERRORS_AND_OUTCOMES` "no wire profile encodes an outcome code today, so error transport stays a binding obligation" |

The general shape: **the constructs OAIF actually declares are platform-stable; the constructs that would
make a platform choice meaningful are the ones the collection does not use.** Portability is therefore not
blocked by QNX or AAOS — it is blocked upstream, by an unused grammar.

## 5. Rows that require runtime knowledge this repository does not have

Every entry below is `NOT_OBTAINED`, with the blocker class from
`governance/external-qualification-plan.md:19-30` and an acquisition role. Roles are lane-local labels; the
authoritative role definitions are W2-A's and W2-D's registers. Every person slot is `VACANT`; no name,
handle or reviewer is recorded here, and an agent-authored entry is not an approval.

| Row needed by WP-29 | Why it cannot be authored here | Blocker | Acquiring role |
| --- | --- | --- | --- |
| AAOS VHAL property → OAIF member table, per release tag | no AIDL compiler, no SDK/NDK, no device or emulator | `OEM_OR_SUPPLIER_ACCESS_REQUIRED` | `BINDING_QUALIFICATION_OWNER` |
| QNX Neutrino POSIX-surface portability statement | no QNX documentation or licence position obtained | `EXTERNAL_SPECIFICATION_REQUIRED` + `LICENSING_AUTHORIZATION_REQUIRED` | `RIGHTS_AND_LIAISON_OFFICER` |
| AUTOSAR Adaptive ARA API → contract member mapping | licensed release not downloaded; no ARA/POSIX runtime | both of the above | `RIGHTS_AND_LIAISON_OFFICER` |
| Linux `posix`-class deadline behaviour under load | needs a booted target with a measured clock domain | `PHYSICAL_HARDWARE_REQUIRED` | `HARDWARE_LAB_OWNER` |
| Any `DEVICE_EXERCISED` row for any platform | 0 exist today | `PHYSICAL_HARDWARE_REQUIRED` + `INDEPENDENT_ASSESSMENT_REQUIRED` | `HARDWARE_LAB_OWNER` |
| Container/VM isolation claim on a real hypervisor | `governance/architecture-coverage.json` `hypervisor` row is `MODELLED`, `devices_cited: 0` | `PHYSICAL_HARDWARE_REQUIRED` | `HARDWARE_LAB_OWNER` |

## 6. Non-claims

Nothing here says OAIF runs on, is portable to, or is qualified for any operating system. It says which
declarations exist, which have a carrier, and which have none. `governance/capability-matrix.json` carries
`status: null` on all 35 capabilities — that matrix describes coverage without claiming any, and this one
preserves that behaviour deliberately. No platform version is asserted beyond the edition tokens the catalog
itself records as read (`1.4`, `653`, `R26-11`, `v4.4.0`, per `bindings/catalog.json:1943`), and none is
attached to a product.
