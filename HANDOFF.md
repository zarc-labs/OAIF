# Wave 2b ledger lane: column, serialization, transport, v2x

Branch `3.0.0-ledger-column`, base `3603a55`, worktree `wt-ledger-column`.
Files owned and edited: `oaif/native_column.py`, `oaif/native_serialization.py`,
`oaif/native_transport.py`, `oaif/native_v2x.py`. No file outside these four was written.

All four modules gained `from .native_evidence import blocked, measured`, which is the import
`oaif/native_ceremony.py` spells for `observation`.

## Commits

| commit | what it carries |
| --- | --- |
| `8574a63` | column: four `measured` recordings plus the HDF5 loader `blocked` |
| `e1dee01` | serialization: FlatBuffers table layout and Cap'n Proto framing, plus the kept-release `blocked` |
| `5e264b5` | transport: QUIC and OCPP-J peer readings, plus two import `blocked` rows |
| `adcce07` | v2x: two UPER/BER framings, the AIS-140 dissection, four `blocked` rows |
| `a4792ce` | column: `import ctypes.util`, which made the HDF5 refusal reachable at all |
| `02f050a` | transport: the certificate issuer's absence recorded as blocked too |

## What each slice records, and the line that measured it

`measured()` is always the statement immediately before that slice's `_result(contract,` call, so a
recording only exists when the whole exchange passed.

### `oaif/native_column.py`

| profile | artifact (line) | observations | measured off |
| --- | --- | --- | --- |
| `hdf5_u32` | "the private HDF5 dataset this slice wrote and read back" (93) | `stored_type_equals_std_u32le`, `extent_rank`, `extent_length`, `file_octets` | 85 (the `H5Tequal`/`H5Sget_simple_extent_ndims` pair hoisted out of the type-and-rank guard), 88 (`dims`), 69 (`stored` = the file the slice created and reopened) |
| `arrow_c_data_u32` | "the Arrow C data schema and array the local C producer filled" (128) | `schema_format`, `schema_name`, `array_length`, `null_count`, `buffer_count` | 119 (`provider(n,byref(s),byref(a))` fills the caller's structs), 121-125 (the schema, array and buffer fields the untouched guards read back), 127 (`read` = the cast data buffer) |
| `parquet_column_u32` | "the one-row uint32 Parquet column file written and read back" (151) | `physical_type`, `row_count`, `null_count`, `file_octets` | 145 (`schema.field(...).type`), 148 (`num_rows`, `null_count`) -- the same reads the row-count guard makes -- and the file `pq.write_table` produced at 143 |
| `mdf_channel_u32` | "the ASAM MDF 4.10 measurement channel written and read back" (174) | `stored_datatype`, `channel_name`, `sample_count`, `file_octets` | 167-169 (the file saved, reopened and fetched by label), 170-172 (the dtype and sample-count guards), 173 (`read`) |

`blocked` at 35, immediately before the unchanged `RuntimeError("native HDF5 serial library unavailable
under hdf5_serial or hdf5")`: artifact "the native HDF5 serial library", missing "a library the platform
loader resolves under hdf5_serial or hdf5", detail naming the two sonames the probe tried.

### `oaif/native_serialization.py`

| profile | artifact (line) | observations | measured off |
| --- | --- | --- | --- |
| `flatbuffers_table_u32` | "the OAIF-identified FlatBuffers buffer this slice built" (57) | `encoded_octets`, `root_offset`, `vtable_offset`, `vtable_size`, `object_size`, `field_offset`, `independently_read_field` | 41 (`data=bytes(b.Output())`), 45-47 and 49-51: the root, vtable and field offsets this slice unpacks independently of the SDK, and the uint32 at `root+field` the independent check reads at 52 |
| `capnp_canonical_u32` | "the canonical and packed frames of the compiled review schema" (100) | `canonical_frame_octets`, `canonical_framing`, `packed_frame_octets`, `packed_projection` | 86 (`frame=message.to_bytes()`), 88 (`packed=message.to_bytes_packed()`), 91 (the packed decode) |

`blocked` at 33, before the byte-identical pin refusal (36-37) that
`tests/test_native_bindings.py::test_native_flatbuffers_refusal_names_both_releases` matches: artifact
"the pinned FlatBuffers Python SDK", missing "flatbuffers 25.2.10, the release this slice's encoded
buffer was measured against", detail "this interpreter resolves \<found\>".

### `oaif/native_transport.py`

| profile | artifact (line) | observations | measured off |
| --- | --- | --- | --- |
| `quic_datagram_u32` | "the aioquic peer's echoed DATAGRAM frame over loopback" (135) | `negotiated_alpn`, `datagram_capacity`, `over_capacity_refused_octets`, `sent_octets`, `peer_received_octets`, `echo_octets`, `echoed_text`, `loopback_port` | 94 (`event.alpn_protocol` on the `HandshakeCompleted` the probe already handles), 96 (`get_datagram_frame_capacity`), 101 and 103 (the refused over-capacity frame and the payload actually sent), 86 (`len(event.data)` on the echo server's own inbound datagram), 111 (`len(event.data)` of the frame the client received), 77 (the loopback port handed to `serve`) |
| `ocpp_j_data_u32` | "the OCPP 2.0.1 DataTransfer CallResult from the in-process peer" (190) | `listening_port`, `call_frame_octets`, `reply_frame_octets`, `correlation_id`, `transfer_status`, `returned_data` | 167 (`server.sockets[0].getsockname()[1]`, the assignment read back off the listener), 173 and 175 (the `Call` JSON sent and the frame received before `unpack`), 187-188 (the reply's correlation id, status and data) |

`blocked` at 73 and 153, each naming the interpreter's own refusal in its detail and following it with a
bare `raise`, plus one at 60 for the certificate issuer: artifacts "the pinned aioquic QUIC stack", "the
pinned OCPP-J stack and its WebSocket transport" and "a TLS pair for the QUIC handshake".

### `oaif/native_v2x.py`

| profile | artifact (line) | observations | measured off |
| --- | --- | --- | --- |
| `etsi_its_cam_uper_u32` | "the UPER and BER framings asn1tools built for this station identifier" (102) | `uper_octets`, `ber_octets`, `optional_sub_cause_octets`, `uper_framing`, `ber_framing`, `decoded_station_id` | 83 (`frames=uper.encode`), 90 (`explicit_frames`, the sub-cause variant), 93 (`ber_frames`), 86 -- the decode the roundtrip guard at 87 already ran, hoisted so it is not run twice |
| `sae_j2735_bsm_uper_u32` | same wording (134) | `uper_octets`, `ber_octets`, `uper_framing`, `ber_framing`, `decoded_choice`, `decoded_station_id`, `decoded_point_count` | 117, 120 (`read_back` hoisted from the guard at 121), 125 |
| `ais140_packet_u32` | "the AIS-140 tracking sentence this slice dissected with the pinned parser" (482) | `sentence_octets`, `parser_checksum`, `dissected_field_count`, `dissected_cell_id`, `distinct_packet_types`, `kpi_device_count`, `location_frame_shape`, `derived_tracking_columns` | 201 and 209 (`body`, and `cs` from `parser.calculate_checksum`), 220-231 (`seen`, the four packet types the parser categorised; `observation` from `parse_packet`), 414 (`devices=kpi.total_devices()`, hoisted out of the guard at 415), 432-434 (`places=kpi.current_locations()`) and the derived frame `kpi.tracking_df` |

`blocked` at 62 and 66 (`_asn_compile`, artifact "the pinned ASN.1 compiler" -- unimportable and a
divergent release respectively) and at 148 and 152 (`_ais140_pinned`, artifact "the pinned AIS-140
sentence parser"). `_asn_compile(text,variant,profile)` gained the profile because one compiler helper
serves two profiles; both call sites are in this file, and `oaif/native.py` re-exports the name only.
All four refusals re-raise or fail with their text unchanged.

## Structural census

The shared brief's script, over the four modules: every module-level function on a path that reaches
`_result(contract,` records at least once. `hdf5_roundtrip`, `arrow_c_data`, `parquet_column_u32`,
`mdf_channel_u32`, `flatbuffers_u32` (2), `capnp_canonical_u32`, `quic_datagram_u32` (3),
`ocpp_j_data_u32` (2), `etsi_its_cam_uper_u32`, `sae_j2735_bsm_uper_u32`, `_ais140_exchange`, plus the
helpers `_hdf5`, `_asn_compile` (2) and `_ais140_pinned` (2).

Two functions show `records 0` correctly: `ais140_packet_u32` is the folded dispatcher, so its recording
is in `_ais140_exchange` (this is how `_exchange_slice` was designed), and `_review_certificate` /
`_ok` / `_capnp_observations` / `_ais140_sentence` never reach a result document themselves. The same
script also skips every `async def` -- `AsyncFunctionDef` is not matched -- so the QUIC and OCPP
`exchange` bodies are not counted even though they carry most of the readings.

## Verified on this host

```
python -c "...ast.parse over oaif/native*.py..."                    parses
python -c "from oaif import native; print(len(native.NATIVE_SLICES))"  50
python -m unittest tests.test_native_slice_ceremony                  5 tests OK
python -m unittest tests.test_native_bindings                        unchanged: 1 fail + 5 errors
python -m unittest tests.test_cli_surface                            2 ledger failures gone
```

The failure sets of `test_native_slice_ceremony`, `test_native_bindings`, `test_native_stack_bindings`,
`test_native_additional`, `test_native_ais140_packet`, `test_binding_catalog`, `test_release_gates`,
`test_freeze_integrity`, `test_spec_claims` and `test_traceability` were diffed against the same tree
with only these four files reverted to `3603a55`: identical. No test or gate was weakened.

`tests/test_cli_surface.py::test_cli_public_entry_points_are_dispatched` no longer reports
`oaif.native_evidence.measured` and `oaif.native_evidence.blocked` as defined-but-unresolved; the two
remaining failures there (`test_cli_baseline_verify_runs_through_the_cli`,
`test_cli_digest_index_build_verify_and_pins_execute`) pre-exist this lane.

Live proof, not only structural:

- `flatbuffers_table_u32` is the one profile in this lane whose SDK is present here. With the pin
  satisfied it returns a value document carrying six recorded readings; with the installed divergent
  release it refuses with the original text and the ledger shows BLOCKED. Both were run.
- `quic_datagram_u32`, `ocpp_j_data_u32`, `ais140_packet_u32`, `etsi_its_cam_uper_u32`,
  `sae_j2735_bsm_uper_u32` and `hdf5_u32` were each run and now produce a BLOCKED row naming the absent
  artifact, where at the base revision they left the profile indistinguishable from one that never ran.
- The `measured` payloads of all ten profiles were replayed against the real `native_evidence.measured`
  with the shapes each slice produces, for n in {0, 1, 24, 305419896, 4294967295}: every one accepted,
  none refused as a restatement of its input.

## Profiles this lane could NOT exercise, and why

| profile | reason on this host |
| --- | --- |
| `hdf5_u32` | no `libhdf5_serial`/`libhdf5` resolves through the platform loader (the BLOCKED row is the exercise) |
| `arrow_c_data_u32` | `pyarrow` absent and `OAIF_ARROW_INCLUDE` unset, so no header root to compile the fixture against |
| `parquet_column_u32`, `mdf_channel_u32` | `pyarrow` / `asammdf` absent |
| `capnp_canonical_u32` | `pycapnp` absent, so no compiler to build `observation.capnp` |
| `flatbuffers_table_u32` (pinned release) | the interpreter resolves a release other than the one this slice's evidence was measured against |
| `quic_datagram_u32` | `aioquic` absent |
| `ocpp_j_data_u32` | `websockets` and `ocpp` absent |
| `etsi_its_cam_uper_u32`, `sae_j2735_bsm_uper_u32` | `asn1tools` absent |
| `ais140_packet_u32` | no `ais140-parser` distribution metadata |

## For files this lane may not edit

`oaif/native_column.py:35`'s `blocked` was unreachable until this lane found that `_hdf5` reads
`C.util` while nothing in the package imports `ctypes.util`; `import ctypes` alone leaves no `util`
attribute, so the probe raised `AttributeError: module 'ctypes' has no attribute 'util'` before it could
report an absent library. The tests hide it because `tests/test_native_bindings.py` imports
`ctypes.util` at its top. Two more sites read `C.util` the same way and are not this lane's to change:

- `oaif/native_ceremony.py`, after `import ctypes as C` (line 15): add `import ctypes.util`
- `oaif/native_accelerator.py`, after `import ctypes as C` (line 11): add `import ctypes.util`

`oaif/native_column.py` now imports it, which repairs both transitively for any importer of the native
facade -- but each file should state its own dependency rather than rely on import order.

## Where this lane thinks the ledger design is wrong

1. `_scalar` falls off the end for anything it cannot print -- bytes, float, dict, a tuple of tuples --
   and returns `None`, which `measured` then stores as a perfectly good observation. A slice that records
   `average_speed=48.5` (a float, which is exactly what this lane's AIS-140 KPI leg measures) stores
   `{"average_speed": None}`, and because `str(None) != "4294967295"` the "measured nothing" guard passes.
   The one rule the ledger exists to enforce is silently defeated by an unprintable value. `_scalar`
   should `fail` instead of returning nothing, as its own docstring promises.
2. There is one row per profile and last-write-wins. The campaign runs each slice over four values, so the
   ledger reports only the last run, and a slice that passes after an earlier blocked attempt in the same
   process erases the block. That is defensible for a three-state report but it is not the record a reader
   assumes when the row is captioned "the artifact ... measured against".
3. `blocked` conflates "the harness is absent" with "the harness is a different release", which is the
   exact distinction the FlatBuffers refusal exists to state ("the pin moved" versus "this environment
   never carried the pin"). A fourth state, or a `divergent` flag on the row, would let `measured_report`
   say which of the two the host is missing.
4. `observation()` requires the recorded value to equal the integer `_result` returns, so a slice cannot
   record "what the artifact said" and then let `_result` refuse a read-back that came home out of range.
   Four slices here had to hoist their return expression into a variable to record the same object they
   hand on. Honest, but it means the ledger's value column is the answer, not the measurement.
5. `measured()`'s restatement guard is string equality per value, so a recording made entirely of flags
   (`roundtripped=True`, `refused=True`) satisfies it while reading nothing off the artifact. Every
   recording in this lane carries at least one count or decoded field alongside its booleans for that
   reason; the guard itself cannot tell a measurement from a checkbox.
