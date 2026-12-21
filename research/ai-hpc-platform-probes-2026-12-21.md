# ai_hpc platform probes — OpenCL, SYCL-capable devices, Vulkan compute — recorded 2026-12-21

Provenance: DELEGATED_AGENT_DECISIONS_2026-12-21

Status: **measurement record**, authored 2026-12-21 in branch `gap/issue-351-ai-hpc-compute` at
`9540a15524f90bdb5ca38d59b2279185bed06eec` (origin/pre-main). Filed as OAIF issue #351
("ai_hpc planned rows: OpenCL, SYCL, Vulkan compute"). This record changes no catalog state,
flips no row, admits nothing, and claims no qualification, conformance, adoption or runtime
integration. It records what the probe host answered; it is not a slice run.

## Why these probes exist

The issue permits agents to "run and record device/platform probes … now", with the result
filed as a research record, while real slice execution stays owner-gated. The established
in-repo pattern for absent accelerators is honest environment recording (the CUDA/ROCm
`ABSENCE_REFUTED` rows), never a simulated pass. This record follows that pattern: every
number below is command output, and the commands are quoted so any host can re-measure.

## Host measured

- `platform.platform()` → `Windows-11-10.0.26300-SP0 | 11 10.0.26300 | AMD64`
- System family / CPU (PowerShell `Get-CimInstance Win32_ComputerSystem` / `Win32_Processor`):
  `103C_5335KV HP Pavilion`, `13th Gen Intel(R) Core(TM) i7-1355U`
- GPU (`Get-CimInstance Win32_VideoController | Select Name,DriverVersion`):
  `Intel(R) Iris(R) Xe Graphics`, driver `32.0.101.6790` — exactly one video controller.

This is the development host of the delegated agent, **not** a CI runner. Results are
host-specific and do not transfer to any other environment.

## Probe 1 — OpenCL loader and platform enumeration

Loader presence (`ls -la /c/Windows/System32/OpenCL.dll`): present, 98304 bytes, dated
2024-04-01.

ICD registration registry key (`reg query "HKLM\SOFTWARE\Khronos\OpenCL\Vendors"`):
`ERROR: The system was unable to find the specified registry key or value.` — the key is
absent, yet the loader below still answers with a platform; both facts are recorded as
measured, without reconciling them by guesswork.

Enumeration and detail (Python `ctypes.WinDLL('OpenCL.dll')`, one script; the exact calls
were `clGetPlatformIDs`, `clGetPlatformInfo` with parameter ids 0x0900–0x0906,
`clGetDeviceIDs` with `CL_DEVICE_TYPE_ALL`, `clGetDeviceInfo` with 0x1000/0x102B/0x102F/
0x102D/0x1002/0x1004/0x101F). Measured output:

```
platform[0] PROFILE = FULL_PROFILE
platform[0] VERSION = OpenCL 3.0
platform[0] NAME    = Intel(R) OpenCL Graphics
platform[0] VENDOR  = Intel(R) Corporation
platform[0] NUMERIC_VERSION = 0x0000000000C00000
platform[0] EXTENSIONS count = 65
device[0.0] TYPE    = 4 (CL_DEVICE_TYPE_GPU; clGetDeviceInfo returns CL_INVALID_VALUE at
               size 4 and CL_SUCCESS with size 8 — cl_device_type is an 8-byte bitfield here)
device[0.0] NAME    = Intel(R) Iris(R) Xe Graphics
device[0.0] VERSION = OpenCL 3.0 NEO
device[0.0] DRIVER  = 32.0.101.6790
device[0.0] MAX_COMPUTE_UNITS = 96
device[0.0] LOCAL_MEM_BYTES   = 512        (CL_DEVICE_LOCAL_MEM_SIZE)
device[0.0] GLOBAL_MEM_BYTES  = 7460274176 (CL_DEVICE_GLOBAL_MEM_SIZE, ~6.95 GiB)
```

**Result: an OpenCL platform and one GPU device are PRESENT on this host.** No context,
queue, program, buffer or kernel was created — enumeration only.

## Probe 2 — Vulkan loader, instance and physical devices

Loader presence (`ls -la /c/Windows/System32/vulkan-1.dll`): present, 1586632 bytes, dated
2025-05-06.

ICD registry key (`reg query "HKLM\SOFTWARE\Khronos\Vulkan\Drivers"`): absent (same error
text as above).

Instance and device enumeration (Python `ctypes.WinDLL('vulkan-1.dll')`; calls:
`vkCreateInstance` with a zero-layer/zero-extension `VkInstanceCreateInfo`,
`vkEnumeratePhysicalDevices`, `vkGetPhysicalDeviceProperties`,
`vkEnumerateInstanceExtensionProperties`, `vkEnumerateInstanceLayerProperties`). Measured
output:

```
vkCreateInstance -> result=0 (VK_SUCCESS), instance handle obtained
device[0] name          = Intel(R) Iris(R) Xe Graphics
device[0] type          = 1 (VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU)
device[0] vendorID      = 32902 (0x8086; Intel)
device[0] deviceID      = 42913 (0xA7A1)
device[0] apiVersion    = 1.4.311 (encoded 0x00404137)
device[0] driverVersion = encoded 0x00195A86 (driver-specific encoding; the Win32 driver
                    version measured above is 32.0.101.6790)
instance extensions available = 13
instance layers (validation etc.) = 0
```

**Result: a Vulkan loader, one instance-creatable environment and one integrated GPU device
are PRESENT on this host. No validation layer is present (0 instance layers).** No device,
queue, buffer, shader module or dispatch was created — enumeration only.

## Probe 3 — SYCL-capable devices and implementations

- `where dpcpp icx icpx cl.exe` → `INFO: Could not find files for the given pattern(s).`
  (exit 1; no DPC++/Intel oneAPI compiler and no MSVC `cl.exe` on PATH)
- `ls "/c/Program Files (x86)/Intel" "/c/Program Files/Intel"` → both
  `No such file or directory` (no oneAPI installation in the default roots)
- Python module probes (`importlib.util.find_spec`): `dpctl` absent, `sycl` absent.
  (`pyopencl` and `opencl` absent, `vulkan` absent; `glcontext`/`moderngl` PRESENT but
  ambient — not pinned in `requirements-verification.txt` or `requirements.txt`, measured
  by `grep -in moderngl requirements-verification.txt requirements.txt` → no match — and
  out of scope for these rows.)

**Result: no SYCL implementation, compiler, runtime or Python binding is present on this
host.** One GPU (Iris Xe) is present and could in principle be a SYCL target, but whether
any specific SYCL implementation supports that device is an external vendor-support claim
that was NOT verified here and is asserted nowhere in this record.

## Relation to the catalog prose (a correction of context, not of the issue premise)

The `OPENCL` catalog row's qualification prose (at `9540a155`) says "the recorded
environment discovered no platform". That sentence describes the environment recorded at
the 2026-12-20 reference audit. The probe host measured here **did** discover an OpenCL
platform and a Vulkan device (Probes 1–2). Both statements are true of their own measured
environments and neither is overwritten by the other: the catalog prose still describes the
recorded audit environment, and this record describes the 2026-12-21 probe host. Nothing
here changes the catalog, and discovery of a platform is not evidence that any slice ran —
no slice ran.

## Non-claims

- No OpenCL, SYCL or Vulkan kernel, queue, buffer, shader or dispatch was executed; the
  probes are loader-level enumeration only.
- No conformance, qualification, certification or acceptance is claimed for any technology,
  driver or device. Driver version strings are recorded as reported by the loaders.
- No row's `state` was flipped; all three rows remain `PLANNED_NOT_TESTED` /
  `NO_SLICE_RECORDED`, and all 120 rows remain `NOT_ASSESSED_BY_REFERENCE_TOOL`.
- Results are pinned to host and revision above; re-measure on any other host before
  reusing any number.