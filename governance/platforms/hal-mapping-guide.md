# OAIF hardware/platform mapping guide (HAL boundary statement)

Format: `oaif.platforms.hal-mapping/1.0.0`. Authored 2026-12-22 against baseline
`b2e702d79866ad94709fb7c55e52c2c57d22b25c`, branch `recon/w2-f`, work package WP-29 (companion to
`governance/platforms/platform-capability-matrix.md`).

`status: DESIGN_ONLY` · `approval: NOT_GRANTED` · `implements_hal: false`

## 1. The boundary this guide sits on

**OAIF does not implement a hardware abstraction layer, does not implement an operating system and does not
implement a runtime.** This file is a mapping of contract semantics onto platform-facing declarations. It is
not, and must never be extended into, an adaptation layer.

The three sentences above are this document's own claim, and they are backed rather than invented:

| Assertion | Committed evidence |
| --- | --- |
| No HAL | `governance/contract-only-scope.md` ownership table: "Hardware, drivers and execution engines — **No implementation dependency** — ZARC or other providers". The word `HAL` does not occur in `specification/` at all, nor in `governance/` outside this directory (`grep -rniE "\bHAL\b" specification governance --exclude-dir=platforms` → 0 lines), so there is no abstraction in the normative text to point at. Two occurrences exist elsewhere, both about Android: `bindings/catalog.json:400` and `research/reference-audit-2026-12-20.md:112` |
| No OS | `governance/contract-only-scope.md` disposition line for `oaif/native*.py`, `tests/peers/`, `requirements-verification.txt`: "Inherited technology-specific verification implementation; **outside the contract-only lane**, retained pending separate relocation and dependency review" |
| No runtime | `specification/architecture.md:210`: "**Bounded execution: no claim is made.** … No resource consumption is estimated anywhere in this repository, and no reader may infer one." |
| Obligation split | `governance/contract-only-scope.md`: "Interaction, lifecycle and quality-of-service semantics — **Specify observable obligations** — **Execute and measure** (external)" |
| Neutrality | `governance/contract-only-scope.md`: normative content "must be hardware-, operating-system-, middleware-, language- and vendor-neutral" |

The asymmetry a reader must know about: `oaif/extensions.py:194` and `:209` denylist `socket`, `subprocess`
and `ctypes` for extension authors, while the native verification campaign imports those at 11 sites across
6 of its 21 modules. That is the §5 fork (`architecture-02-target.md` F-1) and it is the owner's decision, not
this document's. Until it is decided, a HAL mapping guide can only describe the *declaration* side.

## 2. What a platform-facing mapping is allowed to reference

Exactly one thing: the substrate vocabulary at `oaif/architecture.py:52`, and the class declarations that
select it at `:78`. Those ten tokens — `bare_metal`, `rtos`, `posix`, `microkernel`, `container`,
`virtual_machine`, `hypervisor_partition`, `accelerator_offload`, `external_service`, `unspecified` — are the
closest OAIF comes to naming a platform, and they name a **capability shape**, never a product.

The permitted mapping relation, in order:

1. A contract member states obligations **only through fields that exist**. Measured used keyspace of the 25
   normative contracts: root `description, format, id, members, types, version`; member `access,
   availability, description, kind, type`; type `base, fields, items, kind, max_bytes, max_items, range,
   unit, values, variants`. Anything else — priority, deadline, reliability, durability, endianness,
   alignment, error code — is **not in the contract** and cannot be mapped from it.
2. A deployment component states `architecture` + `substrate`, optionally `inside`, `contract` (a digest pin)
   and `reservation`. `add_component` (`oaif/architecture.py:752`) refuses a substrate outside `SUBSTRATES`;
   `review()` (`:537`) refuses a substrate the class does not declare, a nesting the class declares no
   admission for, a host substrate that cannot carry the nested one, and a cycle.
3. `review()` additionally refuses a pinned contract whose declared `timing.class` is **stricter than the
   class ceiling**, unless the component states a `reservation` (`oaif/architecture.py:596-601`), and refuses
   a `stateful` member placed where obligations sit outside the operator's persistence.

That is the whole mechanism. It is a **refusal engine over declarations**, and it is the honest answer to
"how does OAIF relate to a HAL": it detects when a deployment's platform assumptions contradict its contract
assumptions. It does not implement either side.

## 3. The one worked mapping that is available

`examples/architectures/zonal_vehicle.yaml` (illustrative, `owner: Example Fleet Engineering`) is mapped
against the rule set above. It shows a zone controller carrying a real-time ECU and a bare-metal camera node
on hypervisor partitions, a container on the HPC, an edge twin carrying an explicit `reservation`, and a
charger reaching off-board.

| Component | Class | Substrate | Ceiling | What the checker can say |
| --- | --- | --- | --- | --- |
| `zone_front` | `zonal_controller` | `hypervisor_partition` | `hard` | admissible; a container placed here would be refused by `HOSTABLE` |
| `brake_ecu` | `distributed_ecu` | `rtos`, inside `zone_front` | `hard` | nesting allowed; its pinned contract `914de337…` (`examples/embedded_speed.yaml`) is read for a timing class |
| `camera_node` | `distributed_ecu` | `bare_metal`, inside `zone_front` | `hard` | allowed; `HOSTABLE["hypervisor_partition"]` includes `bare_metal` |
| `perception` | `container` | `container`, inside `hpc` | `soft` | allowed; the soft ceiling means a `hard` obligation here needs a `reservation` |
| `twin` | `digital_twin` | `container`, inside `edge`, contract `593bdcea…` | — | carries a `reservation` text explaining that its soft obligation is met by a recording, not a live path |
| `cloud_link` | `cloud_connected_vehicle` | `external_service` | `best_effort` | reported as external reach; "no in-vehicle timing obligation may be discharged here" |
| `charger` | `charging_interface` | `external_service`, inside `vehicle` | — | reported in `external_paths` with its ancestors |

The mapping fact that matters: **the timing stage of this review reports `NOT_SUPPLIED` unless the caller
also supplies the pinned contracts** (`oaif/architecture.py:586`,
`stages.timing = "NOT_SUPPLIED"` when
`contracts` is empty), and no normative collection contract declares `facets.timing` at all (0 of 25). So the
ceiling mechanism is real code over real class data with **no input from the normative collection**. That, not
a QNX or AAOS table, is the honest state of the HAL boundary.

## 4. Rules that keep this a mapping and not an adaptation layer

- **R-1.** A mapping row may cite only a contract field that exists, or a deployment field that
  `architecture-deployment` admits. If a platform needs a priority, a deadline or a durability setting and the
  contract names none, the row is `NOT_EXPRESSED`, not inferred.
- **R-2.** No row may state that OAIF calls an OS API, owns a driver, allocates memory for a target, schedules
  a thread, opens a socket or holds a device handle. Where such knowledge is required to complete a row, the
  row reads `NOT_OBTAINED` with the blocker class and the acquiring role, per
  `platform-capability-matrix.md` §5.
- **R-3.** Vendor names enter only as catalog row references (`bindings/catalog.json`), never as claims of
  support. `governance/architecture-coverage.json`'s own `note` is the template: "A row records what the
  reference tool can do with the class today, never what a product does with it."
- **R-4.** The `unspecified` substrate exists so a contract author need not guess a platform. Choosing it is
  legitimate; inventing a platform-specific field to work around it is not.
- **R-5.** Real runtime behavior belongs to ZARC under §5. `governance/contract-only-scope.md` assigns
  simulation and physical behavior to "ZARC-Studio or another external laboratory" and hardware, drivers and
  execution engines to "ZARC or other providers". A generated or hand-written shim that makes an OAIF contract
  "work" on a target is an implementation of that boundary, and this repository must not contain one.
- **R-6.** `tests/peers/automotive_abi.c` `_Static_assert`es layout from `<linux/can.h>` — an OS-specific
  header. It is the single existing point where the repository touches an ABI, it is called out as the genuine
  §5 conflict in `architecture-02-target.md` §5, and it is *not* precedent for adding another.

## 5. Non-claims

This guide maps nothing onto hardware. It records what the declarations permit, which refusals are checkable,
and which questions cannot be answered from this repository at all. `review()` ends with
`deployment_conformance: NOT_ASSESSED`, `runtime_behaviour: NOT_ASSESSED`, `approval: NOT_GRANTED`
(`oaif/architecture.py:654-656`), and every claim in this file inherits those three values.
