# DRAFT slice design — VULKAN compute row (`bindings/catalog.json`) — 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT slice design**, authored 2026-12-21 in branch `gap/issue-351-ai-hpc-compute`
at `9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main), filed as OAIF issue #351.
**This is a design, not an implementation and not an admission.** Admission is owner-gated.
The catalog row is untouched: it remains `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` /
`NOT_ASSESSED_BY_REFERENCE_TOOL`. Nothing here claims qualification, conformance or a pass.
Probe measurements backing the prerequisites are in
[ai-hpc-platform-probes-2026-12-21.md](ai-hpc-platform-probes-2026-12-21.md).

## Row and its qualification prose

The catalog `VULKAN` row's qualification text: "Resource ownership, memory domains,
synchronization and device tests", and its scope prose names the missing material: "this
host has no Vulkan driver, no GPU device and no validation layer build". The 2026-12-21
probe re-measured the probe host and found the opposite for driver and device: loader
present, instance creatable, one integrated GPU (Iris Xe, Vulkan 1.4.311) — but **zero
instance layers**, so the validation-layer prerequisite is still unmet there. As with the
OpenCL design, the catalog prose describes the recorded audit environment and the probe
record describes the probe host; neither overwrites the other, and no slice ran.

## Candidate profile identity (implementation-time, owner-gated)

Candidate profile id: **`vulkan_compute_u32`** (proposal, not admitted). Landing it would
require the standard owner-gated change set: `profile` enum additions in
`schemas/binding-catalog.schema.json` and `schemas/native-plan.schema.json`, a
`oaif/profile_registry.py` entry, an `oaif/native.py` slice function, a
`tests/test_native_vulkan_*.py` modeled on `tests/test_native_cuda_host_bindings.py`, and
the catalog row update — freeze-manifest republish as the LAST commit.

## Contract and value shape (software-only tier — concrete)

- **Contract**: the shared pinned `examples/bindings/observation.yaml` (`oaif/4.0.0`),
  member `count` — one read-only `uint32` property; no new contract.
- **Plan document**: `oaif.native-plan/4.0.0` via `native.plan(DOC, "count",
  "vulkan_compute_u32")` with the standard `contract`/`member`/`technology`/`scope` fields.
- **Value document**: `oaif.value/4.0.0` selecting `count`; exact quoted decimal string
  in `0…4294967295`.
- **Tier A exercise (loader-level, software-only surface)**: drive `vulkan-1.dll` /
  `libvulkan.so` exactly as the probe did — `vkCreateInstance` (zero layers, zero
  extensions), `vkEnumeratePhysicalDevices`, `vkGetPhysicalDeviceProperties` (prefix
  fields at measured offsets: apiVersion/driverVersion/vendorID/deviceID/deviceType at 0/4/
  8/12/16, `deviceName` char[256] at offset 20), queue-family and feature-structure
  queries. The probe recorded the exact struct prefix, so this tier is designable and
  runnable without any GPU work. Like OpenCL Tier A, its outcome depends on driver
  presence, which the `HOST_BINDING_ONLY` definition excludes — see the evidence-basis
  rule below.

## Device tier (HARDWARE-DEPENDENT — flagged, never simulated)

**HARDWARE-DEPENDENT.** Prerequisites, all measured on the executing host at run time:

1. Vulkan loader + at least one physical device with a compute-capable queue family
   (measured PRESENT on the 2026-12-21 probe host: Iris Xe, 13 instance extensions;
   must be re-measured on any CI runner, never assumed).
2. A pinned SPIR-V compute module: a checked-in `.comp` GLSL source plus the pinned
   compiler (glslc/shaderc) that builds it, or a checked-in SPIR-V binary with recorded
   sha256. The catalog's own scope prose lists "the header files and valid usage database,
   the API registry, the conformance test suite repository, and the loader and validation
   layers repositories" as the material a target needs; the design pins the loader, headers
   and one shader, not the CTS.
3. Validation layers: the probe host has **0 instance layers**, so a validation-layer run
   is currently unmeetable there; the design records layer presence as a measured
   prerequisite, and a no-layer run must say so in its evidence.

Exercise steps, each recorded:

1. Instance + physical device selection; record vendorID/deviceID/apiVersion/driverVersion/
   deviceType (the probe's exact fields).
2. Find a compute queue family; `vkCreateDevice` with that family; `vkGetDeviceQueue`.
3. Memory domains: allocate one 4-byte `VkBuffer` with `DEVICE_LOCAL`, query its memory
   type's heap and property flags (read/write/host-visible) through
   `vkGetBufferMemoryRequirements` + `vkGetPhysicalDeviceMemoryProperties`; allocate one
   `HOST_VISIBLE|HOST_COHERENT` staging buffer — this is the row's "memory domains" claim,
   exercised as measured flag/heap facts, not as a performance claim.
4. Resource ownership: copy uint32 host→staging→device via one command buffer with
   `vkCmdCopyBuffer` + `vkCmdPipelineBarrier` (transfer→compute), record the barrier
   stages/masks used.
5. Synchronization: `vkCmdPipelineBarrier` compute→transfer plus queue-submit wait
   (`vkQueueSubmit` + `vkWaitForFences` with a real fence, timeout recorded).
6. Dispatch: `vkCreateShaderModule` from the pinned SPIR-V, one compute pipeline,
   `vkCmdDispatch` 1×1×1, read back, assert the exact uint32 equality; record
   `vkGetBufferMemoryRequirements` alignment conformance of the allocation.
7. Ownership teardown: destroy in reverse order; any validation-layer error output is
   recorded verbatim when layers exist (never silently dropped).

## Evidence-basis decision rule (draft, owner-ratified at admission)

- No loader, or zero devices → `ABSENCE_REFUTED`, the CUDA/ROCm precedent: the slice's
  runtime-facing claim is the recorded refusal and it turns red where the runtime IS
  installed.
- Device tier executed on a real device → `DEVICE_EXERCISED`.
- Tier A alone (enumeration/property queries on a driver-present host) fits neither
  existing enum value cleanly (`HOST_BINDING_ONLY` is defined driver-independent);
  recommended draft: do not land Tier A alone as a catalog slice — land the device tier or
  record refusal. An enumeration-only `evidence_basis` value would be a schema change,
  owner-gated, not decided here.

## What this design does not claim

- No Vulkan device, queue, buffer, shader module or dispatch was executed by this package;
  the probe was enumeration-only.
- No Khronos conformance-test-suite run, no conformance listing, no trademark position.
- No validation-layer results exist (0 layers measured on the probe host).
- The row stays unqualified; `NOT_ASSESSED_BY_REFERENCE_TOOL` remains until an owner
  decision record exists.