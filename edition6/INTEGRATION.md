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
