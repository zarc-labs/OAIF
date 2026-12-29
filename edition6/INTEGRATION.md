# Reproducible integration boundaries

All results below apply to the pinned bench only. The workflow records exact Git revisions alongside transcripts. Test data are synthetic. Publish only successful run artifacts with their run ID and attempt.

| Boundary | Supported subset | Exclusions |
| --- | --- | --- |
| Vehicle.Speed | COVESA VSS 4.0 leaf, KUKSA CLI and separately generated Python VAL v1 gRPC, 42.25 km/h | Other signals, credentials and production deployment |
| SOME/IP | Single notification, service 0x1234, event 0x8001, session 1, big-endian float | Discovery, network delivery, E2E and vendor stack certification |
| DDS / ROS 2 | Serialized little-endian CDR scalar with 00010000 prefix | Two local ROS 2 Jazzy processes with sensor QoS only. No timing guarantees |
| uProtocol | Pinned up-spec UMessage publish schema, four opaque big-endian bytes | No transport, routing or 1.0 release equivalence |
| Migration | Read-only float32 property with explicit meaning, decimal range and description | Reject extra metadata and unsupported kinds |
| OTA | In-memory rename and replacement with health failure at each cohort | No package execution or physical installation |
| Twin | Timestamp-aligned scalar samples supplied in order, same unit | No physics or validation of a real vehicle |

The stream-to-property boundary requires an explicit producer. For this bench the producer samples one vehicle property and emits a notification. Authorization, delivery and sample time are not carried in the four bytes. Refuse use when any of these is mandatory. The independent Node reader rejects truncation, inconsistent length, invalid message kind and nonfinite values. Both codecs belong to the same project. A Python VAL client reads the CLI publication on runner loopback. A separate ROS 2 reader compares three samples to the Node encoding in an isolated container.

## Operator commands

Run the following from the OAIF checkout with the workflow verifier checkout and dependencies. A meaning map is a JSON object keyed by legacy member name. Numeric range bounds are ordered decimal strings on float32 members. Never infer physical meaning from a name alone.

```sh
python verifier/edition6/lifecycle.py edition6 migrate examples/temperature.json edition6/meanings.json > migrated.json
python verifier/edition6/lifecycle.py edition6 restore migrated.json edition6/meanings.json
python verifier/edition6/lifecycle.py edition6 diff edition6/speed.json edition6/vehicle.json
```

The report compares old consumers to new declarations. Review changed optional sections separately. The integrated vehicle benchmark is optional. Only claims for that benchmark require its full record set. Each workflow run starts from clean fixtures. A failed gate invalidates that run's benchmark claim.

## Genesis reference exchange (informative)

[genesis-zonal.json](genesis-zonal.json) is a reusable six-node example for the virtual lab: one central provider and five physical zones. It declares typed signals, a diagnostic operation, a health stream, scoped mappings, a shared virtual clock, resource budgets and a reconnect sequence. The contract identity pins all declared placements. The platform labels are abstract and do not identify tested hardware. The service rows describe intended provider/member pairs; they do not prove authentication or prescribe deployment at member granularity. Consumer bindings, actual node allocation, physical links, firmware, timing, actuation and fault handling belong to external realization repositories.

The brake and warning members are simulation-only declarations, not real vehicle control requirements. Mapping rows preserve unit and meaning and explicitly declare their lost obligation. They describe only the normative catalogue subset; the CAN selectors are illustrative unsigned signals, not an allocated vehicle bus schedule. No mapping here proves delivery, authorization, deadline enforcement or interoperability. If those obligations are mandatory, the relevant projection must refuse or be replaced by an independently admitted realization. The sample time budget and stream/session state are illustrative declarations, not measurements.

[migrated-temperature.json](migrated-temperature.json) is the corresponding edition 6 candidate for the historical temperature declaration in [examples/temperature.json](../examples/temperature.json). It retains contract identity, version, description, member type, unit, access and bounds; its explicit meaning comes from [meanings.json](meanings.json). This does not migrate arbitrary edition 5 semantics. Keep the original bytes for rollback; the pinned reversible subset restores the semantic object, not its original JSON formatting.

The existing pinned verifier can be used to admit both declarations and restore the legacy object. These commands are operator instructions, not new verification evidence:

```sh
python verifier/edition6/check.py validate edition6 edition6/genesis-zonal.json
python verifier/edition6/check.py validate edition6 edition6/migrated-temperature.json
python verifier/edition6/lifecycle.py edition6 restore edition6/migrated-temperature.json edition6/meanings.json
```

Three obligations stay open beyond the admission of these two declarations: native consumer
implementations, broader migration and independently realized producer/consumer exchange. They are
tracked in the edition 6 work register [work.json](work.json) as `OA-35` (remaining: native
transport guarantee evidence), `OA-72` (remaining: downstream consumer review), `OA-10` (remaining:
additional legacy formats and reviewed meanings) and `OA-73` (remaining: external witness of wire
exchange). Do not equate admission of an example with closure of those work items.

Dated 2026-12-30: this paragraph previously opened with the label `GEN-WP-04/05/08`, introduced by
commit `eb09cf1`. That label is named here as a superseded reference, not as a live identifier. No
`GEN-WP-*` register exists in this repository: every occurrence of the token in the tree is this
file's own discussion of it. The work-package register that does exist for edition 5 is
`work_packages` in `../governance/edition5-scope.json` (`WP01`–`WP12`); edition 6 uses `work.json`
(`OA-01`–`OA-75`). Re-derive the dangling-identifier result from the repository root with
`git grep -l "GEN-WP" -- . ':(exclude)edition6/INTEGRATION.md'` → no output, while the same probe
shape for a live identifier, `git grep -l "WP01" -- . ':(exclude)governance/edition5-scope.json'` →
`edition6/INTEGRATION.md`, confirms the predicate is not silently empty.
Re-derive the register mapping with
`node -e "const w=require('./edition6/work.json');['OA-10','OA-35','OA-72','OA-73'].forEach(i=>console.log(i,w.find(e=>e.id===i).remaining))"`.
Note that `../governance/edition5-scope.json` is named as inline code rather than as a link on
purpose: it is outside the review-archive path set defined by `release.json`, and a relative link
from this file to it would fail the archive link check in the verifier's `distribute.py`.
