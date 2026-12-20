# Wave 2b ledger handoff — industrial Ethernet and vehicle bus

Branch `3.0.0-ledger-industrial`, base `3603a55`. Files owned and changed:
`oaif/native_industrial.py`, `oaif/native_bus.py`. No other file was edited; nothing owed from a
forbidden file.

Commits:

- `fa3c1dd` native: record what the five industrial Ethernet exchanges dissected
- `a4990bc` native: record what the three vehicle bus slices read back off their harnesses

Both modules gained the import they lacked, in the form `oaif/native_ceremony.py` uses
(`from .native_evidence import observation`):

- `oaif/native_industrial.py:12` `from .native_evidence import measured`
- `oaif/native_bus.py:15` `from .native_evidence import measured, blocked`

## What each profile now records

Each folded industrial slice is one `EXCHANGE_SLICES` row whose body ends in `_exchange_slice`, so
the recording lives in the exchange, which is the function that actually reaches the pinned library
(`native_ceremony._exchange_slice` calls `exchange(n)` and then `_result(contract,p,n)`). The three
bus slices build their own document, so the recording sits beside their own `_result` call. The
`value` argument is the checked observation `n` (the CANopen one is `uploaded`, which is the integer
that slice hands `_result`), so `observation(p["profile"],v)` inside `_result` matches.

### `ethercat_dlpdu_u32` — `oaif/native_industrial.py:75` (`_ethercat_exchange`)

Artifact: `the dissected EtherCatLRD datagram and the Ethernet frame carrying it`.

| observation | measured at |
| --- | --- |
| `datagram_octets` | `:22` `if len(b)!=16` |
| `logical_address_octets` | `:24` `if b[2:6]!=(0x00010002).to_bytes(4,"little")` |
| `declared_data_length` | `:25` `if int.from_bytes(b[6:8],"little")&0x7FF!=4` |
| `working_counter_octets` | `:27` `if b[14:16]!=bytes(2)` |
| `reserialises_byte_for_byte` | `:30` `if bytes(q)!=b` |
| `frame_octets` | `:44` `if len(frame)!=60` |
| `datagram_list_length` | `:48` `if carried[EtherCat].length!=16` |
| `chained_datagram_octets` | `:53-54` the two chained-datagram guards |
| `empty_datagram_octets`, `full_datagram_octets` | `:55-57` `narrow`/`widest` and their pair check |

### `ptp_v2_timing_u32` — `oaif/native_industrial.py:137` (`_ptp_exchange`)

Artifact: `the dissected PTPv2 Sync, Follow Up and Announce messages and their UDP carriage`.

| observation | measured at |
| --- | --- |
| `sync_octets` | `:95` |
| `header_opening` | `:96` `b[:4].hex()!="0002002c"` |
| `port_and_sequence_octets` | `:97` `b[28:32].hex()!="00010007"` |
| `dissected_message_length` | `:100` `d.messageLength!=44` |
| `dissected_clock_identity`, `dissected_sequence_id` | `:104-105` the dissected header tuple |
| `reserialises_byte_for_byte` | `:106` |
| `follow_up_octets` | `:109`, and the Follow Up dissection at `:110` |
| `announce_octets` | `:113` |
| `udp_carried_octets` | `:118-120` the event-port carriage checks |
| `out_of_range_type_octet` | `:136` `masked[0]!=0` |

### `enip_tcp_cip_u32` — `oaif/native_industrial.py:198` (`_enip_exchange`)

Artifact: `the dissected ENIPTCP Register Session, Unregister Session and two-item Send Unit Data
frames`. These are the readings the brief names, each already inside a `fail()` guard:

| observation | measured at |
| --- | --- |
| `register_session_octets` | `:156` `len(reg)!=28` |
| `dissected_command_id`, `dissected_command_length` | `:159` `dr.commandId`/`dr.length` |
| `unregister_session_octets` | `:164` `len(off)!=24` |
| `send_unit_data_octets` | `:169` `len(bu)!=48` |
| `declared_command_octets` | `:171` `du.length!=24` |
| `session_handle`, `sender_context` | `:172` |
| `item_type_ids` | `:174-175` `[i.typeId for i in du.payload.items]` |
| `oversized_item_octets` | `:184` `len(loose)!=8` |
| `reserialises_byte_for_byte` | `:179` `bytes(du)!=bu` |

### `profinet_dcp_rtc_u32` — `oaif/native_industrial.py:307` (`_profinet_exchange`)

Artifact: `the dissected PROFINET real-time cyclic frame and the DCP identify, set and response
blocks`.

| observation | measured at |
| --- | --- |
| `cyclic_frame_octets` | `:228` |
| `ethertype_octets` | `:229` `if frame[:14].hex()!="ffffffffffff0200000000018892"` |
| `frame_identifier_octets` | `:230` |
| `status_octets` | `:232` `frame[20:].hex()!="00073500"` |
| `dissected_cycle_counter` | `:236` `pdu.getfieldval("cycleCounter")!=7` |
| `reserialises_byte_for_byte` | `:242` `bytes(back)!=frame` |
| `pinned_minimum_pdu` | `:252` `MIN_PACKET_LENGTH!=44` |
| `identify_frame_octets` | `:253` |
| `response_block_count` | `:268` `len(blocks)!=2` |
| `response_data_length` | `:270` `dresp.getfieldval("dcp_data_length")!=17` |
| `dissected_network_address` | `:283` the reviewed network parameter triple |
| `set_request_octets` | `:275` `len(named)!=MIN_PACKET_LENGTH` |
| `name_block_octets` | `:306` the forty-octet station-name divergence |

### `tsn_8021q_frame_u32` — `oaif/native_industrial.py:497` (`_tsn_8021q_frame_exchange`)

Artifact: `the dissected 802.1Q, 802.1ad and 802.1ah tags and the LLDP bridge TLV chain`.

| observation | measured at |
| --- | --- |
| `priority_tagged_frame_octets` | `:339` and `:495` |
| `tag_ethertype` | `:341-342` `if blob[12:14]!=b"\x81\x00"` |
| `tag_address_octets` | `:495` `blob[:12].hex()!="0180c200000eaabbccddeeff"` |
| `service_tagged_frame_octets` | `:369-370` |
| `stacked_tag_octets`, `stacked_tag_head` | `:373` `(len(qbin),qbin[12:20].hex())` |
| `backbone_tag_octets` | `:382-383` |
| `lldp_frame_octets` | `:410` |
| `three_tlv_frame_octets` | `:467` |
| `bare_ethernet_octets` | `:493` |
| `tlv_type_entries` | `:395` `len(LLDPDU.TYPES)!=10` |
| `tag_field_names` | `:486` the `Dot1Q.fields_desc` name table |
| `reserialises_byte_for_byte` | `:419` `bytes(dp)!=pbin` |

### `canopen_sdo_u32` — `oaif/native_bus.py:48`

Artifact: `the CiA 301 object store behind the local node, read back over the virtual channel`.

| observation | measured at |
| --- | --- |
| `upload_matches_observation` | `:43` `if uploaded!=n` |
| `object_store_octets`, `object_store_octet_hex`, `downloaded_object_value` | `:45-47` the `node.get_data` read-back and its byte check |
| `virtual_channel` | `:30` the channel both networks connected on |

### `lin_ldf_signal_u32` — `oaif/native_bus.py:125`

Artifact: `the review LDF the pinned parser read back and the frame it coded from it`.

| observation | measured at |
| --- | --- |
| `ldf_protocol_version`, `ldf_baudrate` | `:102` |
| `signal_width_bits` | `:106` |
| `frame_identifier`, `frame_length_octets` | `:108` |
| `signal_bound_nodes` | `:111-112` `published` |
| `schedule_frame_name`, `schedule_dispatch_milliseconds` | `:114-115` (the float delay is recorded as whole milliseconds) |
| `encoded_frame_octets`, `encode_matches_authored_layout` | `:117-119` |

### `j1939_tp_bam_u32` — `oaif/native_bus.py:230` and `:164`

Artifact (measured): `the PDU the peer ECU delivered and the frame census the passive tap took`.

| observation | measured at |
| --- | --- |
| `pinned_release` | `:163` the version the interpreter resolved |
| `peer_priority`, `peer_parameter_group`, `peer_source_address`, `peer_delivered_pdu_octets` | `:204`/`:209` the delivered `hits` tuple the exchange compares |
| `multipage_frame_census` | `:205`/`:210` the built `census` matched against the tap |
| `destination_filtered_deliveries` | `:215` `if filtered!=[_J1939_PGN]` |
| `frames_after_the_refused_oversize` | `:219-222` the tap and subscriber lists after the refused send |

Artifact (blocked, `oaif/native_bus.py:164`): `the can-j1939 release this interpreter resolved`,
missing `can-j1939==2.0.12`, detail `the installed release is <resolved>`. It is written immediately
before the only absence-path refusal these two modules own (`:165`), whose text is byte-identical to
what it was at the base revision. No profile of mine is in the `ABSENCE_REFUTED` census (the three
rows there are `cuda_host_bindings_u32`, `matter_tlv_u32`, `rocm_host_bindings_u32`), so the wording
was free to keep either way.

`native_industrial.py` owns no absence path: the pinned scapy is reached by a bare
`from scapy.contrib... import ...` inside each exchange, and `_scapy_pinned()`'s version refusal lives
in `native_ceremony.py`, which this lane may not edit. Those profiles therefore stay `unevaluated`
rather than acquiring a fabricated `blocked` row, which is the honest state on a host with no scapy.
A `scapy` release other than 2.8.0 would be a genuine blocked case; it needs one line inside
`native_ceremony._scapy_pinned` and is listed under "owed" below.

## Verification

```
python -c "import ast,pathlib; [ast.parse(p.read_text(encoding='utf-8')) for p in pathlib.Path('oaif').glob('native*.py')]; print('parses')"   -> parses
python -c "from oaif import native; print(len(native.NATIVE_SLICES))"                                                                          -> 50
python -m unittest tests.test_native_slice_ceremony                                                                                           -> OK (5 tests)
```

The structural census reports one recording for every function on a path that reaches `_result`, and
zero for the nested helpers (`dictionary`, `poll`, `exchange`, `_du`, `_three`, `_j1939_node`,
`_j1939_settle`), which never reach it, and for the five folded entry points, whose recording is made
by the exchange their row names:

```
native_industrial:_ethercat_exchange 1  native_industrial:_ptp_exchange 1  native_industrial:_enip_exchange 1
native_industrial:_profinet_exchange 1  native_industrial:_tsn_8021q_frame_exchange 1
native_bus:canopen_sdo_u32 1  native_bus:lin_ldf_signal_u32 1  native_bus:j1939_tp_bam_u32 2 (measured + blocked)
```

`tests.test_native_bindings` and `tests.test_binding_catalog` fail identically before and after this
lane (6 entries, same set): an ONNX include-root environment export and absent SDKs. Proof: the
`(FAIL|ERROR):` line sets of both runs were diffed and are empty of differences.

## Not exercisable on this host

All five pinned libraries these modules need are absent here — `scapy`, `canopen`, `can`, `j1939` and
`ldfparser` each raise `ModuleNotFoundError` on import — so none of the 8 profiles could be run for
real, and no recorded octet value below is a fresh measurement off a live library. Instead of leaving
the recordings decorative, each `measured`/`blocked` call was **evaluated as written** against
`oaif.native_evidence` with the dissected packets replaced by stand-ins holding the values this lane's
own `fail()` guards already pin (16, 44, 60, 28, 48, 24, 22, 60 …). All 9 sites:

- pass `_scalar`'s admitted types — every reading is an `int`, a `str` (octets via `.hex()`, node
  lists via `",".join`), a `bool`, or a sequence of ints; no bytes, float or list of strings survives
  that coercion, which is why `signal.init_value`, `published`, `entry.delay` and the `sz` widths are
  recorded as a join, a millisecond integer and a count instead of verbatim;
- satisfy the restatement guard: dropping the readings that equal the input leaves non-equal values,
  and a control call recording only the input is refused with "measured nothing that is not the value
  it was given";
- clear `observation(profile,value)` — the exact call `_result` makes before it returns;
- and the `blocked` row is confirmed to keep the profile out of `measured`, refused by the same gate.

What this does **not** prove is the byte content of each reading on a host that holds the real
libraries; that needs a `requirements-verification.txt` runner. The names, shapes and the ledger
contract they have to satisfy are proven here.

## What the ledger design gets wrong

1. **A boolean defeats the restatement guard on its own.** `measured` refuses a row when
   `all(str(got)==given)`, so `reserialises_byte_for_byte=True` — a verdict, not a reading — passes
   for any integer input. A slice could record that single flag and satisfy `_result` having measured
   nothing. The guard is a necessary check, not a sufficient one: it compares stringified values and
   cannot see that a bool is not a measurement. If the intent is "at least one reading is a quantity
   read off the artifact", the ledger should demand a numeric or hex-shaped value, or carry an explicit
   unit per observation, rather than trusting inequality.
2. **Nothing ties a recording to the profile that made it.** `observation(p["profile"],v)` reads the
   ledger by the plan's profile; `measured` accepts any profile string. An exchange that records
   against a neighbour profile (or a helper that records the wrong one) is accepted, and the row is
   overwritten silently because `RECORDS` is keyed by profile alone with no claim of ownership. A
   folded exchange has no way to know its own profile — `_exchange_slice` hands it only `n` — so I had
   to hardcode the literal in each of the five bodies. Passing the profile to the exchange, or having
   `_result` reject a row recorded outside the running slice, would make the link structural instead of
   review-only.
3. **One row per profile cannot express a slice that touches several artifacts.** The EtherCAT exchange
   measures a datagram, its Ethernet frame, a chained frame and the model's width table. Those are
   different artifacts and only one noun phrase survives, so my `artifact` strings degenerate into
   enumerations ("the X and the Y and the Z"). A list of artifact rows per profile would describe what
   actually ran.
4. **`RECORDS[profile]` is last-write-wins, so a report cannot say the observation held.** The
   ceremony test drives four values per profile; the ledger shows only the last. A `measured` row is
   read as "this profile measured", which is weaker than what a reviewer wants to know — that it
   measured the same thing at 0 and at UINT32_MAX. This is stated in the module docstring, so it is a
   choice, but it makes the ledger a presence check rather than evidence.
5. **`_scalar` rejects bytes and floats, which forces lossy renderings.** Reasonable for printability,
   but there is no documented convention, so a reader cannot tell `object_store_octet_hex` from a
   joined name list without reading the call site. Worth one sentence in `native_evidence.py`'s
   docstring: octet strings go in as `.hex()`.
6. **The absence census cannot see the split.** `tests/test_binding_catalog.py:47` scans
   `SLICE_MODULES=("native","wire","models")`, so no `native_<family>.py` module is read at all after
   the split. The gate's own comment says reading only the facade "would shrink this gate to the four
   slices that stay there while still reporting itself as covering fifty" — that repair reached
   `test_native_bindings` and `test_native_slice_ceremony` but not this scan. Consequence for this lane:
   my `blocked` beside the can-j1939 pin is invisible to the census that is supposed to credit absence
   paths, and moving a pin out of `native.py` would quietly drop a row out of the cross-check. Fixing
   that is a `tests/**` edit, which this lane may not make.

## Owed to a file this lane may not edit

`oaif/native_ceremony.py` owns the only pinned-release refusal the five industrial Ethernet profiles
share — `_scapy_pinned`, called as the first statement of each exchange. On a host holding a different
scapy release, or none, the profile raises and records nothing, so it lands in `unevaluated` rather
than `blocked`. That is the one place this lane could not close the ledger honestly: `blocked` needs a
profile, and `_scapy_pinned()` is given none. The minimal repair is to let the callee name what it
blocked, and it needs a signature this lane's own modules are already free to call:

```python
def _scapy_pinned(profile=None):
    """Refuse any scapy other than the pinned automotive message model."""
    import importlib.metadata as metadata
    try:
        found=metadata.version("scapy")
    except metadata.PackageNotFoundError as exc:
        if profile:blocked(profile,"the scapy distribution this interpreter resolves",
                           "scapy=="+_SCAPY,"importlib.metadata: %s"%exc)
        fail("native",f"scapy {_SCAPY} is the pinned SOME/IP and EtherCAT message model, none is installed")
    if found!=_SCAPY:
        if profile:blocked(profile,"the scapy distribution this interpreter resolves",
                           "scapy=="+_SCAPY,f"found {found}")
        fail("native",f"scapy {_SCAPY} is the pinned SOME/IP and EtherCAT message model, found {found}")
```

The two existing `fail` texts stay as they are for the version case; the absent-distribution case is
new wording (`metadata.PackageNotFoundError` is not caught today — the exception escapes as
`importlib.metadata.PackageNotFoundError`), so it should be reviewed rather than adopted blind, which
is why this lane records it here instead of shipping it. With that change, each exchange in
`native_industrial.py` would pass its own profile literal, and the other seven call sites —
`native_device.py:20` and `native_middleware.py:145` — keep working unchanged through the default.

`tests/test_binding_catalog.py:47` separately needs `SLICE_MODULES` widened to
`tuple(p.stem for p in (ROOT/"oaif").glob("native*.py"))`, or the ABSENCE_REFUTED census keeps
reporting a whole-lane claim while reading three of the twenty-two native modules.
