# DRAFT slice design — OPENCL row (`bindings/catalog.json`) — 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **DRAFT slice design**, authored 2026-12-21 in branch `gap/issue-351-ai-hpc-compute`
at `9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main), filed as OAIF issue #351.
**This is a design, not an implementation and not an admission.** Admission is owner-gated.
The catalog row is untouched: it remains `PLANNED_NOT_TESTED` / `NO_SLICE_RECORDED` /
`NOT_ASSESSED_BY_REFERENCE_TOOL`. Nothing here claims qualification, conformance or a
pass. Probe measurements backing the prerequisites are in
[ai-hpc-platform-probes-2026-12-21.md](ai-hpc-platform-probes-2026-12-21.md).

## Row and its qualification prose

The catalog `OPENCL` row's qualification text: "Exercise buffers, events, command queues,
program build and device selection against a real OpenCL platform, then record vendor,
profile, device and floating-point behaviour; the recorded environment discovered no
platform." The design below honors that prose as the exercise contract and splits it into a
software-only tier (designable now) and a hardware-dependent tier (flagged, never
simulated).

## Candidate profile identity (implementation-time, owner-gated)

Candidate profile id: **`opencl_device_u32`** (naming follows the `cuda_host_bindings_u32` /
`dlpack_cpu_u32` convention; the id is a proposal, not admitted). Landing it would require,
in one owner-admitted change set:

1. `schemas/binding-catalog.schema.json` — add `opencl_device_u32` to the `profile` enum
   (and its `allOf/then` mirror).
2. `schemas/native-plan.schema.json` — add the same member to the `profile` enum.
3. `oaif/profile_registry.py` — registry entry with a one-line description.
4. `oaif/native.py` — slice function beside `cuda_host_bindings_u32`.
5. `tests/test_native_opencl_*.py` — modeled on `tests/test_native_cuda_host_bindings.py`.
6. Catalog row update: `state` → `EXECUTABLE_SLICE`, `profile`/`profile_version`/
   `exercise_kind: NATIVE` filled, `evidence_basis` set by the decision rule below, scope
   prose rewritten from measured results. Any of these is a real slice event: freeze-manifest
   republish (`python -m oaif baseline-build …`) rides as the LAST commit.

## Contract and value shape (software-only, concrete)

Modeled exactly on the executable ai_hpc native slices (ONNX/DLPack/CUDA/ROCm):

- **Contract**: the shared pinned `examples/bindings/observation.yaml` (`oaif/3.0.0`),
  member `count` — one read-only `uint32` property. No new contract is needed; every
  existing native slice already rides this shape.
- **Plan document**: `oaif.native-plan/3.0.0` via `native.plan(DOC, "count",
  "opencl_device_u32")`, carrying `contract` pin (id/version/sha256), `member`,
  `technology` and `scope: ONE_MEMBER_NATIVE_REVIEW_ONLY`.
- **Value document**: `oaif.value/3.0.0` selecting `count`; the value is the exact quoted
  decimal string in `0…4294967295` (the campaign's deliberate common semantic domain).
- **Assertions**: the slice function returns the plan; the test asserts
  `fn(DOC, p, v)["value"] == v` over `("0", "1", "305419896", "4294967295")` (the CUDA
  test's value set) and asserts refusal (`InvalidContract`/bounds) for out-of-domain values.

## Tier A — loader-level exercise (software-only surface)

What can be designed and run without executing anything on a device: drive the OpenCL ICD
loader exactly as the probe did — `clGetPlatformIDs` count probe, `clGetPlatformInfo`
(0x0900–0x0904) pins, `clGetDeviceIDs`, `clGetDeviceInfo` (type/name/version/driver) — and
record the enumerated facts as the row's evidence. Note the measured portability trap from
the probe record: `cl_device_type` is an 8-byte bitfield on this platform (size-4 read
returns `CL_INVALID_VALUE`), so the slice must request the size the loader reports, not a
guessed width.

This tier's outcome **depends on a driver being installed** (enumeration can be empty or
full), so it does not fit `HOST_BINDING_ONLY` ("its outcome does not depend on any target
runtime being present or absent"). See the evidence-basis rule below.

## Tier B — device exercise (HARDWARE-DEPENDENT — flagged, never simulated)

**HARDWARE-DEPENDENT.** This tier requires a real OpenCL platform with at least one device.
It must never be recorded as a pass without a real device; where no platform exists, the
correct record is the refusal, in the `ABSENCE_REFUTED` style of the CUDA/ROCm rows.

Prerequisites (all must hold, measured on the executing host at run time):

1. An OpenCL ICD loader (`OpenCL.dll` / `libOpenCL.so`) reachable by the process.
2. At least one enumerated platform and device. On the 2026-12-21 probe host this was
   measured PRESENT (Intel OpenCL Graphics 3.0, FULL_PROFILE, one Iris Xe GPU, driver
   32.0.101.6790); on any CI runner it must be re-measured, not assumed.
3. A pinned program source for `clBuildProgram`: one minimal kernel of checked-in source
   (e.g. a single-work-item copy of one `uint32`), compiled from source at run time; the
   kernel text and its sha256 are recorded with the evidence.

Exercise steps (each recorded, each a possible honest failure point):

1. Device selection: enumerate, select device 0, record vendor/name/version/driver.
2. `clCreateContext` with the selected device; record the context result.
3. `clCreateCommandQueue` (or `clCreateCommandQueueWithProperties`); record.
4. `clCreateBuffer` (CL_MEM_READ_WRITE, 4 bytes); `clEnqueueWriteBuffer` one uint32;
   `clEnqueueReadBuffer` it back; assert exact equality with the contract value.
5. `clCreateProgramWithSource` + `clBuildProgram` the pinned kernel; record build log on
   failure (never discard it); `clCreateKernel`, set args, `clEnqueueNDRangeKernel`
   (global/local work size 1), `clFinish` or event wait (`clWaitForEvents`).
6. Read back the kernel-written buffer; assert exact equality.
7. Record floating-point behaviour only as measured: which of `cl_khr_fp16`,
   `cl_khr_fp64` the device's extension list reports (measured on the probe host: fp16
   present, fp64 absent in the 65 platform extensions); no numeric FP conformance claim.

## Evidence-basis decision rule (draft, owner-ratified at admission)

- No loader, or loader answers with zero platforms → `ABSENCE_REFUTED`, exactly the CUDA
  precedent: the slice's runtime-facing claim is the recorded refusal, and it turns red
  where the runtime IS installed.
- Loader + device present and Tier B executed → `DEVICE_EXERCISED`.
- Tier A alone (enumeration on a host with a driver) fits neither existing enum value
  cleanly: it reaches no device capability but its outcome depends on driver presence.
  `HOST_BINDING_ONLY` is defined as driver-independent, so stretching it would be false.
  Recommended draft: do NOT run Tier A alone as a catalog slice; either land Tier B (full)
  or record refusal (absent). If the owner wants an enumeration-only state, that is a new
  `evidence_basis` enum value — a schema change, owner-gated, not decided here.

## What this design does not claim

- No OpenCL kernel, queue or buffer was executed by this package; the probe was
  enumeration-only.
- No conformance-test-suite run, no Khronos conformance listing, no trademark position.
- No claim that the probe host's Intel stack validates any implementation.
- The row stays unqualified; `NOT_ASSESSED_BY_REFERENCE_TOOL` remains until an owner
  decision record exists.