# DRAFT slice design — SYCL row (`bindings/catalog.json`) — 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT slice design**, authored 2026-12-21 in branch `gap/issue-351-ai-hpc-compute`
at `9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main), filed as OAIF issue #351.
**This is a design, not an implementation and not an admission.** Admission is owner-gated.
The catalog row is untouched: it remains `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` /
`NOT_ASSESSED_BY_REFERENCE_TOOL`. Nothing here claims qualification, conformance or a pass.
Probe measurements backing the prerequisites are in
[ai-hpc-platform-probes-2026-12-21.md](ai-hpc-platform-probes-2026-12-21.md). SYCL is the
row with the hardest prerequisite: there is no C ABI to load, so the software-only tier is
contract/schema-level only.

## Row and its qualification prose

The catalog `SYCL` row's qualification text: "Device memory, kernels, synchronization and
heterogeneous targets", and its scope prose already states the blocker: "no SYCL compiler,
device or platform exists in the recorded environment, so the executable step needs a SYCL
implementation plus hardware or an authorised emulator." The 2026-12-21 probe re-measured
the host: no `dpcpp`/`icx`/`icpx`/`cl.exe` on PATH, no oneAPI installation under either
default Intel root, no `dpctl`/`sycl` Python module. One GPU (Intel Iris Xe) is present;
whether any SYCL implementation supports it is an unverified external vendor-support claim
asserted nowhere here. SYCL is already named in `specification/references.md` (measured:
line 36, "Heterogeneous compute", status NOT_VERIFIED).

## Candidate profile identity (implementation-time, owner-gated)

Candidate profile id: **`sycl_device_u32`** (proposal, not admitted). Landing it would
require the same owner-gated change set as any native profile: `profile` enum additions in
`schemas/binding-catalog.schema.json` and `schemas/native-plan.schema.json`, a
`oaif/profile_registry.py` entry, an `oaif/native.py` slice function, a
`tests/test_native_sycl_*.py` modeled on the CUDA test, and the catalog row update — with
the freeze-manifest republish riding as the LAST commit.

## Contract and value shape (software-only tier — concrete, designable now)

SYCL's binding surface is a **C++ implementation**, not a loadable C library, so unlike
OpenCL/Vulkan there is no host-API tier that ctypes can drive. The designable-now surface
is exactly the one every OAIF native slice shares:

- **Contract**: the shared pinned `examples/bindings/observation.yaml` (`oaif/4.0.0`),
  member `count` — one read-only `uint32` property; no new contract.
- **Plan document**: `oaif.native-plan/4.0.0` via `native.plan(DOC, "count",
  "sycl_device_u32")` with the standard `contract`/`member`/`technology`/`scope` fields.
- **Value document**: `oaif.value/4.0.0` selecting `count`; exact quoted decimal string
  in `0…4294967295`.
- **Schema-level assertions**: the plan/value shapes validate against the existing schemas
  once the profile enum member lands; this is testable on any host with no SYCL toolchain —
  it validates the *record*, not the technology.

That schema-level test is honest only if labelled for what it is: it exercises OAIF's own
contract plumbing, exactly as the repo's model-projection slices exercise projection, not
the target toolchain ("An exact model projection is not a native toolchain qualification").

## Device tier (HARDWARE-DEPENDENT — flagged, never simulated)

**HARDWARE-DEPENDENT.** Prerequisites, all measured on the executing host at run time:

1. A pinned SYCL implementation — e.g. Intel DPC++ (icpx) with its runtime, or triSYCL —
   with the exact distribution/version pinned in `requirements-verification.txt` style,
   per the estate's "absent / present but off the pinned version / present on the pinned
   version" three-way rule from `bindings/README.md`.
2. Either a supported device **or an authorised emulator** (the catalog's own wording); an
   emulator run must be labelled as emulator evidence, never as device evidence, and a
   CPU-device run must be labelled CPU-target, not "heterogeneous".
3. A checked-in kernel source (single work-item copy of one `uint32`), compiled at run
   time by the pinned compiler; source text and sha256 recorded with the evidence.

Exercise steps, each recorded:

1. Platform/device enumeration through the implementation's own selector API; record the
   selected target's device type, name and driver/runtime version.
2. One queue on the selected device; one USM allocation (or buffer) of 4 bytes; write one
   uint32; `queue.wait()`; read back; assert exact equality.
3. Submit the pinned kernel (`single_task` or `parallel_for_work_item`, global size 1);
   record compiler diagnostics on failure; barrier/wait semantics exercised via the
   submission-and-wait round trip; read back the kernel-written value; assert equality.
4. Heterogeneous-target claim only if a second, different target class is actually
   exercised (e.g. CPU + GPU in one run); otherwise the row's scope stays single-target
   and the prose must say so.

## Evidence-basis decision rule (draft, owner-ratified at admission)

- No SYCL implementation on the host → the slice records the refusal (pinned-compiler-not-
  found, in the `ABSENCE_REFUTED` style of the CUDA/ROCm rows: the slice turns red exactly
  where the implementation IS installed).
- Implementation + device present and the device tier executed → `DEVICE_EXERCISED`.
- Emulator or CPU-target run → the owner must decide at admission whether that is
  `DEVICE_EXERCISED` (it does exercise the implementation's own device abstraction) or a
  weaker basis; this design does not pre-decide it.
- Schema-level test alone → `HOST_BINDING_ONLY` is defensible only if the row's claim is
  scoped to OAIF plan/value plumbing; the owner decides whether that is a meaningful slice
  for this row at all. Recommended draft: keep the row `PLANNED_NOT_TESTED` until the
  toolchain prerequisite can be met and measured.

## What this design does not claim

- No SYCL code was compiled or run by this package; no compiler exists on the probe host.
- No claim that Intel Iris Xe (or any device) is supported by any SYCL implementation.
- No Khronos conformance-test-suite (SYCL-CTS) run or listing is claimed or implied.
- The row stays unqualified; `NOT_ASSESSED_BY_REFERENCE_TOOL` remains until an owner
  decision record exists.