# Verification boundary

The candidate reference checker was exercised locally on Python 3.12 with the versions specified in requirements.txt, including JSON Schema checks, every authored example, matching YAML/JSON digests, exact bounds, invalid sources, unresolved and cyclic types, profile conflicts, trust/effect rules, state and adaptation, buffer and frame constraints, binding record validation, comparison and CLI, exact semantic review-value representations and bounds across primitive, structured and tensor types. The previous expansion executed 34 test methods successfully, including external type identity and refusal of unassessed review values, unsupported required extensions, explicit member availability, mandatory state transition preservation and exact pinned composition graphs. The corresponding tests are kept in tests/test_contract.py, tests/test_value.py and tests/test_future_interoperability.py. This campaign is a self-review of a reference authoring checker, not independent review or validation of a runtime or external standard binding.

The GitHub workflow has the consolidated verification job and a read-only token; repository protection, DCO, external license clearance, independent approval and exact release approval remain separate. Dependency versions and action commits are fixed for the candidate, but package hashes and independent supply-chain qualification are not provided. CI must report actual runs and failures. Hardware, external mappings, provider behavior, safety certification, production readiness and consumer adoption are not assessed by the checker.

## Binding reference exercise campaign (expanded)

The candidate global catalog contains 103 representative technology targets:
29 executable reference slices (15 wire, 8 restricted model, 6 native API)
and 74 planned/not-tested targets. It is not complete worldwide qualification.
The latest local expanded campaign ran **61 test methods with all passing**
(Python 3.12.16 and Node.js 24.24.0, installed dependencies checked).

- 750 bidirectional Python/Node data exchanges, 845 ordered same-member
  cross-binding value projections, known byte vectors, malformed inputs,
  pin/range/context refusal.
- Seven actual synthetic loopback exchanges: HTTP GET, CloudEvents HTTP POST,
  Modbus TCP fixed read, TCP fragmented frame, UDP datagram, WebSocket native
  peer, fixed CoAP GET.
- Eight exact restricted model projections with original target documents and
  checked-in exact plans: VSS, IFEX, DBC, WoT, AsyncAPI, OMG IDL, YANG and WIT.
  No native model compiler qualification.
- Six actual native API reference exercises: compiled C fixture; HDF5 native
  write/reopen/read; NumPy DLPack CPU borrowed view; Open MPI 5.0.7 local
  two-rank typed exchange; MCP 1.29.0 SDK memory transport resource reads;
  ONNX Runtime 1.21 CPU C API running a fixed uint32 Identity graph.
  The public v1.21.0 header was retrieved from the authoritative repository and
  SHA-256 verified before compilation. It is not shipped with OAIF.
- The previous local supplemental MessagePack 1.2.4 library check passed 50
  bidirectional sample exchanges using the same uint32 scope; this optional
  oracle is not a mandatory CI dependency and was not counted in the 61-test campaign.
- All entries' status, evidence category and executable registry match. The
  remaining target-specific actions are available with binding-catalog --remaining.

The separate-language peers are maintained in this same project. Native API
exercises use actual available libraries within narrow scopes; neither is an
independent organizational review or complete native protocol/vendor/hardware
qualification. Real vehicle buses and accelerators were not tested. No catalog
entry is fully qualified. The strict completion command exits 2 and reports
BLOCKED, without claiming release readiness. The candidate CI configuration
provisions native prereqs; actual CI execution and installation remain to be
verified. Full native protocol, device, timing, behavior, safety/security,
rights and independent approvals remain NOT RUN.

### Observed local blockers for the remaining campaign

- No CAN interface was returned by the local CAN link query; no actual vehicle,
  DBC vendor tool, automotive bus or OEM SDK was available.
- Tool discovery did not find rustc, cargo, protoc, flatc, capnp, mosquitto,
  vulkaninfo, nvcc, hipcc or clinfo. Python discovery did not find cantools,
  python-can, paho-mqtt, Cyclone DDS, ROS 2 rclpy, asyncua, a CoAP SDK, PyArrow,
  Avro, FlatBuffers or asammdf. This is only an environment inventory, not a
  conclusion that those technologies are unavailable worldwide.
- The installed OpenCL loader returned CL_PLATFORM_NOT_FOUND_KHR (-1001) and
  zero platforms; no actual accelerator qualification can be inferred.
- Open MPI emitted a local hwloc topology warning; the tested two-rank messages
  nevertheless completed. MCP emitted a Pydantic settings annotation warning;
  resource list/read and tool-list tests completed. These do not establish
  performance, safety, security or distributed-cluster guarantees.
- Rights-cleared target artifacts, authorized native test endpoints and
  physical hardware, where applicable, must be supplied or obtained before
  completing those campaigns. Proprietary and regional OEM requirements
  cannot be fabricated from the catalog.

The [binding program](../bindings/README.md) states the specific scope,
tooling and acceptance requirements for future admission.
