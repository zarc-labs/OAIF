# Wave 2b handoff — ledger-rpc lane (`3.0.0-ledger-rpc`)

Branch base `3603a55`. Files owned and changed: `oaif/native_middleware.py`, `oaif/native_rpc.py`.
Nothing else was touched: `oaif/native.py`, `oaif/native_ceremony.py`, `oaif/native_evidence.py`,
`oaif/__main__.py`, `oaif/register.py`, every `tests/**`, `schemas/**`, `specification/**` and
`bindings/**` file is byte-identical to the base (`git diff --name-only 3603a55..HEAD` lists only the
two modules above).

Commits, in order:

| commit | subject |
| --- | --- |
| `22eab57` | native: record what the middleware legs read back off their harnesses |
| `8e0a7fc` | native: record what the request/response legs read back off their stacks |

## What is recorded, per profile

`line` is the `measured(`/`blocked(` call. Every observation is a value the leg already computes to
decide it may answer — an octet count off a buffer the codec built, a dissected header field, the port
the kernel assigned a listener, a status code — and none is a literal or the input restated.

| profile | function | line | artifact (as recorded) | observations |
| --- | --- | --- | --- | --- |
| `zenoh_keyexpr_u32` | `native_middleware.zenoh_keyexpr_u32` | 59 | the payload octets a local Zenoh subscriber took from its own publisher | `samples_delivered` (len of the subscriber's queue), `delivered_octets` (`len(bytes(sample.payload))`), `published_octets` (`len` of the packed put), `probed_endpoint_port` |
| `opcua_variable_u32` | `native_middleware.opcua_variable_u32` | 93 | the opc.tcp server's variable node read back across the loopback session | `server_read_back` (`backward`, the client-side read of a server write), `namespace_index` (the index the running server assigned `urn:oaif:review`), `probed_endpoint_port` |
| `amqp1_message_u32` | `native_middleware._amqp_exchange` | 153 | the uamqp codec's own encoded and re-dissected message sections | `data_section_octets`, `data_section_descriptor` (`data[:3].hex()`), `amqp_value_octets`, `second_data_section_octets`, `widest_observation_octets`, `zero_valued_observation_octets`, `application_properties_dissected` |
| `someip_message_u32` | `native_middleware._someip_exchange` | 214 | the scapy SOME/IP model's own encoded and re-dissected message | `message_octets`, `declared_length_field` (`int.from_bytes(b[4:8],"big")`), `identifier_octets` (`b[:4].hex()`), `dissected_header` (the eight `getfieldval` reads), `dissected_payload_sections`, `conditional_block_octets`, `service_discovery_entry_octets` |
| `mcp_resource_u32` | `native_rpc.mcp_resource` | 56 | the read-only resource the installed MCP SDK registered on its server | `server_class`, `server_module` (`type(server).__name__`/`__module__` — which of `MCPServer`/`FastMCP` this major builds), `resource_uri`, `resource_uri_octets` |
| `grpc_unary_u32` | `native_rpc.grpc_unary_u32` | 114 | the unary reply the loopback service sent back on the port it was assigned | `bound_port` (the kernel's assignment from `add_insecure_port("127.0.0.1:0")`, not a released probe), `reply_type` (the generated stub's class), `proto_source_octets` |
| `graphql_scalar_u32` | `native_rpc.graphql_scalar_u32` | 160 | the execution result the schema's uint32 scalar serialized | `serialized_form` (the canonical decimal the serialize hook returned), `serialized_octets`, `scalar_type`, `execution_errors` (`len(result.errors)`), `out_of_domain_refusal` (`invalid.errors[0].message`) |
| `a2a_jsonrpc_u32` | `native_rpc._a2a_observation_exchange` | 351 | the JSON-RPC frames the pinned A2A client and server exchanged in-process | `sdk_version`, `frames_tapped` (the ASGI tap's own count), `refused_frames` (`len(calls)-before`), `send_frame_octets` (`len(body)`), `rpc_envelope` (`envelope["jsonrpc"]`), `agent_prompts_seen`, `card_http_status`, `published_card_name`, `distinct_task_ids` |

### `blocked` rows, and the refusal each one sits beside

| profile | line | artifact | `missing` | refusal it precedes (unchanged text) |
| --- | --- | --- | --- | --- |
| `zenoh_keyexpr_u32` | 55 | the publication this session's own subscriber was to take | one sample delivered on the key expression | `Zenoh delivery did not complete exactly once` |
| `amqp1_message_u32` | 110 | the pinned uamqp AMQP 1.0 message codec | `uamqp==1.6.11` | `uamqp 1.6.11 is the pinned AMQP 1.0 implementation, found …` |
| `mcp_resource_u32` | 36 | the MCP SDK's high-level server object | the mcp distribution | bare `raise` of the original `ModuleNotFoundError` |
| `grpc_unary_u32` | 83 | the protoc front-end the pinned grpcio-tools ships | a generated `observation_pb2`/`observation_pb2_grpc` pair | `gRPC service code generation failed` |
| `grpc_unary_u32` | 100 | the gRPC server's loopback listener | a port the kernel assigns to 127.0.0.1:0 | `gRPC refused a loopback bind` |
| `a2a_jsonrpc_u32` | 246 | the pinned a2a-sdk JSON-RPC client and server | `a2a-sdk==1.4.1` | `the A2A slice needs the pinned a2a-sdk 1.4.1, found …` |

No profile in this lane is credited in `tests/test_binding_catalog.py`'s `ABSENCE_REFUTED` census (that
scan reads only `oaif/native.py`, `wire.py`, `models.py`, and the pinned set is `CUDA`, `MATTER`, `ROCM`),
so none of these refusal texts were fixed in place by a test — and none was changed anyway. Verified by
AST: the multiset of `fail(...)`/`raise` expressions is 30 + 29 sites and **byte-identical** to `3603a55`.

## Shape changes made to get an honest reading

Four sites discarded or dropped what they measured, so the value could not be named. Each keeps its
guard, its order and its refusal text:

- `zenoh_keyexpr_u32`: the subscriber's `lambda` became a named `take(sample)` that appends the payload's
  octet count alongside the decoded integer, and `carried=struct.pack("<I",n)` is bound before the put so
  the length the publisher sent is nameable. `int.from_bytes` of the same bytes is unchanged.
- `opcua_variable_u32`: the inner `exchange()` returns `(forward,backward,port,index)` instead of
  `(forward,backward)` — the namespace index is assigned by the live server and was discarded.
- `grpc_unary_u32`: `protoc.main([...])` is bound to `generated` so the blocked detail can name the exit
  code the compiler answered with.
- `_a2a_exchange`: returns a readings dict (line 339) and the synchronous row `_a2a_observation_exchange`
  records it. The recording lives in the row rather than the coroutine because `native_ceremony`'s
  dispatcher contract is that the exchange the table names records before `_result` is reached, and
  because the brief's census walk (below) skips `async def`.

## Verified

- `python -c "import ast,… ast.parse …"` for `oaif/native*.py` — parses.
- `python -c "from oaif import native; print(len(native.NATIVE_SLICES))"` — 50.
- `python -m unittest tests.test_native_slice_ceremony` — OK, 5 tests (unchanged from base).
- `python -m unittest tests.test_binding_catalog` — OK, 14 tests.
- Whole `tests/` run (49 modules, 554 tests): 159 failing ids, against **164 for the same run with my two
  files reverted to `3603a55`**. `comm -13` of the sorted id lists is empty — **no new failure**. The five
  ids that left the list are the two `test_cli_public_entry_points_are_dispatched` subtests for
  `native_evidence.measured` / `native_evidence.blocked` (this lane supplies production callers of both)
  and three `tests.test_baseline` ids that still fail when that module runs alone, i.e. run-order noise.
- `tests.test_native_bindings` failing-id list identical to its own baseline (six environment-caused
  problems, incl. `test_native_mcp_read_only_resource`, which errors on absent `mcp` exactly as before).
- Structural census of the brief, per module, over `(FunctionDef, AsyncFunctionDef)`: every function that
  contains a `_result(contract,` call records at least one, and every folded profile's exchange records
  one. `zenoh_keyexpr_u32` 2, `opcua_variable_u32` 1, `_amqp_exchange` 2, `_someip_exchange` 1,
  `_mcp_server` 1, `mcp_resource` 1, `grpc_unary_u32` 3, `graphql_scalar_u32` 1, `_a2a_exchange` 1,
  `_a2a_observation_exchange` 1. The three folded entry points (`amqp1_message_u32`, `someip_message_u32`,
  `a2a_jsonrpc_u32`) record nothing themselves and must not: `test_native_ceremony_dispatcher_decides_nothing`
  requires their body to stay the single `_exchange_slice` return, so their recordings are in the rows.
- The recordings were replayed against the real `native_evidence`, not eyeballed: each `measured(` call was
  extracted by AST and evaluated with representative harness values, then `observation(profile, value)` was
  called as `_result` calls it. All eight profiles return a `MEASURED` row whose `value` matches what the
  slice answers with. This proves the ledger accepts and links the recordings; it does **not** prove the
  readings, because no harness here is present.

## Not exercisable on this host

All eight profiles, without exception — none of the distributions is installed. Probed with
`importlib.import_module`: `zenoh`, `asyncua`, `uamqp`, `scapy`, `mcp`, `grpc`, `grpc_tools`, `graphql`,
`a2a`, `httpx`, `starlette` are all absent. Each leg therefore refuses at its first import, before it
reaches a recording or a blocked call, so every observation name above is proven structurally and by
replay only. There is no live `MEASURED` row for this lane on this machine, and no `BLOCKED` row either,
for the reason in the next section.

## Could not close

1. **The SOME/IP leg has no recordable absence path.** Its only absent-harness refusal is
   `_scapy_pinned()` — called at `oaif/native_middleware.py:174`, raised at
   `oaif/native_ceremony.py:213` (`fail("native",f"scapy {_SCAPY} is the pinned SOME/IP and EtherCAT
   message model, found {found}")`). A `blocked` can only be written where the code knows the harness is
   wrong, so recording it here would mean re-reading `importlib.metadata.version("scapy")` in this module
   — a second copy of a decision the shared guard already made, which is exactly the invention rule 4
   forbids. The honest fix belongs to the guard: `native_ceremony._scapy_pinned` records it itself before
   it fails (`_dissected_as_message`, `_loader_observation` and `_result` are already in that module's
   ledger-facing role). That file is closed to this lane, so `someip_message_u32` will report
   `unevaluated` rather than `blocked` on a host carrying another scapy. The same applies to
   `amqp1_message_u32`'s and `a2a_jsonrpc_u32`'s *package-absent* paths, which I did record for the
   version-mismatch case only.
2. **Bare-import absences are unowned raises.** Six of the eight legs die inside an `import` statement
   rather than a `fail`/`raise` this lane controls: `native_middleware.py:21` (`zenoh`), `:68`
   (`asyncua`), `:108` (`uamqp`), `:165`/`:173` (`scapy`), and `native_rpc.py:79` (`grpc_tools`), `:87`
   (`grpc`), `:126`/`:146` (`graphql`), `:174`/`:196`/`:237` (`a2a`), `:218`/`:236` (`httpx`), `:243`
   (`starlette`). Rule 5 asks for `blocked` immediately before the raise; there is no raise there, only an
   import, and wrapping each one adds control flow these slices never had. `mcp_resource_u32` is the
   single leg in this lane that already owned a raise, so it is the single leg with an honest `blocked`.
3. **No gate can show a `MEASURED` row for this lane on this host** — see "Not exercisable". A host that
   carries the SDKs is needed to turn the eight profiles from `unevaluated` into `measured`; the
   recordings are positioned to fire on the first such run.

## Where I believe the ledger design is wrong

The `abi` lane's handoff makes five points I agree with and will not restate (the `_scalar` sequence
restriction, the difference-versus-relevance test, one row per profile, absence paths that are not owned,
and the string-tie to the dispatcher's argument). Four that this lane's shape exposed:

1. **The census the brief hands you is blind to `async def`.** It walks `ast.FunctionDef`, so an
   `AsyncFunctionDef` body — here the whole A2A exchange, `native_rpc.py:232` — is never listed, and a
   reviewer running the snippet can be told "0 gaps" while an entire leg is invisible to it. It should be
   `isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))`. I moved the recording into the synchronous row
   so my lane reads correctly under the shipped snippet, but that is a workaround for the gate, not a
   fix to it.
2. **`_result`'s tie proves the row matched the argument, not that the measurement produced the answer.**
   In a folded slice, `_exchange_slice` hands the exchange `n` and then hands `_result` the *same* `n`; the
   gRPC and Zenoh legs are the clearest case, because both compute a value that genuinely came back off a
   socket (`reply.value`, `received[0]`) and then answer with `n`. The real round-trip check lives in each
   leg's own guard (`if reply.value!=n`, `if len(received)!=1`), which the ledger never sees. Forcing a
   folded exchange to record the value it *read back* — and having `observation` compare that against the
   dispatcher's argument — would make the tie meaningful; today an exchange can record `n` without ever
   having looked at what the library returned and pass.
3. **There is no state for "the harness answered and contradicted me".** `measured`/`blocked`/nothing
   covers an absent artifact, but most of what these slices do is refuse a *present* harness that
   disagreed (`OPC UA client/server exchange differs from the observation`, `GraphQL scalar admitted an
   out-of-domain value`, `gRPC reply differs`, `the pinned codec accepted a plain dictionary header`). A
   report can therefore never distinguish a profile whose library answered correctly from one whose
   library answered wrongly, because the second produces no row at all — it reads as "the slice has not
   run in this process". I put the recordings at the very end of each exchange on purpose, so a refusal
   leaves nothing recorded rather than a stale `MEASURED`; that is the honest choice available, but it is
   the reason the third state keeps swallowing the most interesting finding a native leg produces.
4. **Confidence is carried only in the key name.** Two legs in this lane learn a port from
   `_loopback_port()` — which the dispatcher's own docstring says releases the number before the listener
   binds — and one learns it from `add_insecure_port("127.0.0.1:0")`, which is a held assignment. I named
   them `probed_endpoint_port` and `bound_port` so a reader can tell them apart, but the ledger stores
   every observation at equal weight and no gate reads the distinction. Either an observation deserves a
   confidence field, or `_loopback_port` should stop being offered to slices that can bind 0 — the gRPC
   leg proves the better shape is available to the others.
