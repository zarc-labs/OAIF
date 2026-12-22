# Binding reference audit - measured 2026-12-20

Mission finding OAIF-014 (correct standards attribution and authoritative references), plus the
rights/access grounds precondition for the 30 `PLANNED_NOT_TESTED` targets. This file is a measurement
record, not a qualification: nothing here says a binding works, an implementation is conformant, or a
licence has been cleared. It says which URLs answered, which did not, why a row was changed, and which
questions this environment could not answer at all.

## How to re-run the census

The census of record below used exactly one command, once per URL, with no proxy and no retry:

```sh
curl -sS -o /dev/null -w '%{http_code}' -L --max-time 25 <url>
```

`http` is the status that command printed, and `exit` is its process exit status (`0` means the
transfer completed, so the status is meaningful; `56` means the connection was reset before any status
arrived, and `000` is what curl prints in that case). Three follow-up passes were needed to attribute
the failures rather than guess at them:

```sh
# pass 2 - what the response actually is: final URL plus the first <title> of the body,
#          run once with curl's own user agent and once with a browser user agent
curl -sS -o <body> -L --max-time 25 -w '%{http_code}\t%{url_effective}' <url>
curl -sS -o <body> -L --max-time 25 -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36' -w '%{http_code}\t%{url_effective}' <url>

# pass 3 - the control probes that turned several 200s into findings: does the host answer a path
#          that cannot exist the same way it answers the cited one?
curl -sS -o /dev/null -w '%{http_code}\t%{content_type}\t%{size_download}\n' -L --max-time 25 \
  'https://morth.gov.in/sites/default/files/ASI/definitely-not-a-real-file-9182734.pdf'
curl -sS -o /dev/null -w '%{http_code}\t%{content_type}\t%{size_download}\n' -L --max-time 25 \
  'https://www.asam.net/standards/detail/definitely-not-real-9182734/'
curl -sS -o /dev/null -w '%{http_code}\t%{content_type}\t%{size_download}\n' -L --max-time 25 \
  'https://www.w3.org/no-such-page-9182734'
```

Measured results of those three control probes, in full, because two of them are load-bearing:

* `https://morth.gov.in/sites/default/files/ASI/definitely-not-a-real-file-9182734.pdf` -> `200 text/html 40934`
* `https://morth.gov.in/AIS-140` -> `200 text/html 40934`
* `https://www.asam.net/standards/detail/definitely-not-real-9182734/` -> `404 text/html 32207`
* `https://www.w3.org/no-such-page-9182734` -> `404 text/html 21581`

MoRTH answers a path that cannot exist with the same 40934-byte HTML document it answers the AIS-140
citation with, which is why `INDIA-AIS140` is classified as a 200 that does not serve the document
rather than as a passing reference. ASAM, by contrast, gives a genuine 404 for a missing slug, which is
how the four `asam.net` 404s could be attributed as moves rather than as blocks.

Every replacement URL was measured with the same prescribed command before it was written into the
register, and its title was read from the body, so no citation in `bindings/catalog.json` came from
memory or from a search snippet. The scratch scripts and TSV files that produced this document
(`probe.sh`, `probe2.sh`, `probe3.sh`, `results*.tsv`, `titles_*.tsv`, `adopted.tsv`) live outside the
repository in a scratch directory named oaif-3000/census/ (host root removed 2026-12-23 under N1), deliberately, so that the frozen candidate tree
changes only in the files this finding owns.

**Correction on 2026-12-22:** that directory no longer exists on the machine where it was written (`test -e` returns
false), so the sentence above describes where the intermediate files were written, not where a reader can
still retrieve them. Nothing mirrors them and this record does not claim an archive. The measured
consequence: the per-URL probe scripts and TSV tables that produced this document are unrecoverable, the
classification vocabulary and the counts derived from them stand as recorded but cannot be replayed from
committed bytes, and re-verification means re-running the prescribed URL measurement against the live
catalogue rather than re-reading a retained census.

## Classification vocabulary

* `OK_DOCUMENT` - 200, and the measured `<title>` or page identity is the document or project page the entry names.
* `PUBLISHER_ENTRY_POINT` - 200, but the URL is the publisher's home or family index rather than the
  document that states the entry's claim. `bindings/README.md` defines this field as a publisher or
  evaluation entry point, so these are in-specification and are recorded as such rather than changed.
* `SOFT_200_NOT_THE_DOCUMENT` - 200 whose body is a catch-all or template page, proved by a control path.
* `MOVED` - the material is still published, at a different location that was measured 200 here.
* `WRONG_URL` - the path does not resolve on a host that answers, and no verified replacement was found.
* `BOT_BLOCKED_UA` - not 200 under the prescribed command, 200 under a browser user agent: a bot wall.
* `BOT_BLOCKED` - refused under both user agents and through the fetch tool available here.
* `UNREACHABLE_FROM_ENV` - the transfer itself failed, so no status code exists.

None of these is a statement that a document does not exist. A refusal says something about this host
and this user agent, and nothing about the publisher's archive.

## Reconciliation with the briefing

The mission brief said that roughly thirteen catalog references do not resolve. Measured with the prescribed
command against the register as it arrived (base commit cdef33b), the census was 86 rows at 200, 10 at
403, 6 at 404 and 1 with no response at all (curl exit 56), so seventeen rows failed rather than thirteen
and six of those were the 404s that this pass corrected. Ten rows still do not answer 200 to this
environment after the corrections; every one of them is attributed below, and four of them answer 200 to
a browser user agent, which is a bot wall rather than a dead reference.

## Census of record: every entry in `bindings/catalog.json`

103 rows, one per catalog entry, in catalog order, measured with the prescribed command after the
corrections below were applied. `final url` is `-w '%{url_effective}'` from pass 2; `same` means it
equals the catalogued reference. `title` is the first `<title>` of the fetched body.

| entry | state | reference | http | exit | title measured | classification | disposition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RFC-8259 | EXECUTABLE_SLICE | https://www.rfc-editor.org/rfc/rfc8259 | 200 | 0 | RFC 8259: The JavaScript Object Notation (JSON) Data Interchange Format \| RF… | OK_DOCUMENT | verified in place |
| XML-1-0 | EXECUTABLE_SLICE | https://www.w3.org/TR/xml/ | 200 | 0 | Extensible Markup Language (XML) 1.0 (Fifth Edition) | OK_DOCUMENT | verified in place |
| RFC-8949 | EXECUTABLE_SLICE | https://www.rfc-editor.org/rfc/rfc8949 | 200 | 0 | RFC 8949: Concise Binary Object Representation (CBOR) \| RFC Editor | OK_DOCUMENT | verified in place |
| PROTOBUF | EXECUTABLE_SLICE | https://protobuf.dev/programming-guides/encoding/ | 200 | 0 | Encoding \| Protocol Buffers Documentation | OK_DOCUMENT | verified in place |
| MSGPACK | EXECUTABLE_SLICE | https://github.com/msgpack/msgpack/blob/master/spec.md | 200 | 0 | msgpack/spec.md at master · msgpack/msgpack · GitHub | PUBLISHER_ENTRY_POINT | retained unchanged |
| CAN-CLASSIC | EXECUTABLE_SLICE | https://www.can-cia.org/can-knowledge/ | 200 | 0 | CAN knowledge: CAN in Automation (CiA) | OK_DOCUMENT | verified in place |
| MODBUS | EXECUTABLE_SLICE | https://modbus.org/ | 403 | 0 | Modbus Organization / browser 404 Page Not Found - Modbus Organization | BOT_BLOCKED_UA | corrected this pass (see the corrections table) |
| HTTP-OPENAPI | EXECUTABLE_SLICE | https://spec.openapis.org/oas/v3.1.1.html | 200 | 0 | OpenAPI Specification v3.1.1 | PUBLISHER_ENTRY_POINT | retained unchanged |
| CLOUDEVENTS | EXECUTABLE_SLICE | https://github.com/cloudevents/spec/tree/v1.0.2/cloudevents | 200 | 0 | spec/cloudevents at v1.0.2 · cloudevents/spec · GitHub | PUBLISHER_ENTRY_POINT | retained unchanged |
| AUTOSAR-CLASSIC | PLANNED_NOT_TESTED | https://www.autosar.org/standards/classic-platform/ | 200 | 0 | AUTOSAR Classic Platform | OK_DOCUMENT | verified in place |
| AUTOSAR-ADAPTIVE | PLANNED_NOT_TESTED | https://www.autosar.org/standards/adaptive-platform/ | 200 | 0 | AUTOSAR Adaptive Platform | OK_DOCUMENT | verified in place |
| AUTOSAR-FO | EXECUTABLE_SLICE | https://www.autosar.org/standards/foundation/ | 200 | 0 | AUTOSAR Foundation | OK_DOCUMENT | verified in place |
| IFEX | EXECUTABLE_SLICE | https://covesa.github.io/ifex/specification/ | 200 | 0 | IFEX CORE SPECIFICATION \| Documentation | OK_DOCUMENT | verified in place |
| VSS | EXECUTABLE_SLICE | https://covesa.github.io/vehicle_signal_specification/ | 200 | 0 | Vehicle Signal Specification | OK_DOCUMENT | verified in place |
| VISS | PLANNED_NOT_TESTED | https://github.com/COVESA/vehicle-information-service-specification | 200 | 0 | GitHub - COVESA/vehicle-information-service-specification - GitHub | OK_DOCUMENT | corrected this pass (see the corrections table) |
| USERVICES | PLANNED_NOT_TESTED | https://github.com/COVESA/uservices | 200 | 0 | GitHub - COVESA/uservices: uServices - Open Vehicle Interfaces · GitHub | PUBLISHER_ENTRY_POINT | retained unchanged |
| UPROTOCOL | PLANNED_NOT_TESTED | https://uprotocol.org/ | 200 | 0 | Eclipse uProtocol | PUBLISHER_ENTRY_POINT | retained unchanged |
| SCORE | PLANNED_NOT_TESTED | https://eclipse.dev/score/ | 200 | 0 | Eclipse S-CORE | PUBLISHER_ENTRY_POINT | retained unchanged |
| ECLIPSE-AAF | PLANNED_NOT_TESTED | https://projects.eclipse.org/projects/automotive.autoapiframework | 200 | 0 | Eclipse Automotive API Framework \| projects.eclipse.org | PUBLISHER_ENTRY_POINT | retained unchanged |
| FRANCA | EXECUTABLE_SLICE | https://github.com/franca/franca | 200 | 0 | GitHub - franca/franca: A framework for defining and transforming interfaces… | PUBLISHER_ENTRY_POINT | retained unchanged |
| YORIITO | PLANNED_NOT_TESTED | https://yoriito.dev/ | 200 | 0 | Home - Yoriito | PUBLISHER_ENTRY_POINT | retained unchanged |
| AGL | PLANNED_NOT_TESTED | https://www.automotivelinux.org/ | 200 | 0 | Automotive Grade Linux | PUBLISHER_ENTRY_POINT | retained - publisher home; no licence or participation page was read, so the row records no determination |
| ANDROID-VHAL | PLANNED_NOT_TESTED | https://source.android.com/docs/automotive/vhal | 200 | 0 | Vehicle HAL (VHAL) overview &nbsp;\|&nbsp; Android Automotive &nbsp;\|&nbsp; A… | OK_DOCUMENT | verified in place |
| AIDL | PLANNED_NOT_TESTED | https://source.android.com/docs/core/architecture/aidl | 200 | 0 | AIDL overview &nbsp;\|&nbsp; Android OS core topics &nbsp;\|&nbsp; Android Ope… | OK_DOCUMENT | verified in place |
| SOAFEE | PLANNED_NOT_TESTED | https://www.soafee.io/ | 403 | 0 | Just a moment... / browser 200 SOAFEE Homepage \| Soafee.io | BOT_BLOCKED_UA | retained - publisher home; the specification pages are a client-side application this environment could not read |
| CAN-FD | EXECUTABLE_SLICE | https://www.can-cia.org/can-knowledge/can-fd-the-basic-idea | 200 | 0 | CAN FD: CAN in Automation (CiA) | OK_DOCUMENT | corrected this pass (see the corrections table) |
| CAN-XL | EXECUTABLE_SLICE | https://www.can-cia.org/can-knowledge/can-xl | 200 | 0 | CAN XL: CAN in Automation (CiA) | OK_DOCUMENT | verified in place |
| DBC | EXECUTABLE_SLICE | https://www.vector.com/ | 200 | 0 | Heute entwickeln, was morgen zählt \| Vector | PUBLISHER_ENTRY_POINT | retained - publisher home; the four Vector product and knowledge-base paths probed for the DBC format document all measured 404 |
| LIN | EXECUTABLE_SLICE | https://www.lin-cia.org/standards | 200 | 0 | Standards | OK_DOCUMENT | corrected this pass (see the corrections table) |
| FLEXRAY | PLANNED_NOT_TESTED | https://www.asam.net/standards/detail/mcd-2-net/ | 200 | 0 | ASAM MCD-2 NET | OK_DOCUMENT | corrected this pass (see the corrections table) |
| CANOPEN | EXECUTABLE_SLICE | https://www.can-cia.org/can-knowledge/canopen | 200 | 0 | CANopen: CAN in Automation (CiA) | OK_DOCUMENT | verified in place |
| J1939 | EXECUTABLE_SLICE | https://www.sae.org/standards/ | 200 | 0 | SAE International \| Advancing mobility knowledge and solutions | PUBLISHER_ENTRY_POINT | retained unchanged |
| FMS | PLANNED_NOT_TESTED | https://www.fms-standard.com/ | 200 | 0 | NO_TITLE | PUBLISHER_ENTRY_POINT | retained - publisher home; the site conditions document access on a per-standard registration that was not performed |
| ISOBUS | PLANNED_NOT_TESTED | https://www.aef-online.org/ | 200 | 0 | &nbsp;Home&nbsp;- AEF Online | PUBLISHER_ENTRY_POINT | retained unchanged |
| AUTOMOTIVE-ETH | EXECUTABLE_SLICE | https://opensig.org/ | 200 | 0 | Home - Open Alliance | PUBLISHER_ENTRY_POINT | retained unchanged |
| TSN | EXECUTABLE_SLICE | https://1.ieee802.org/tsn/ | 200 | 0 | Time-Sensitive Networking (TSN) Task Group \| | OK_DOCUMENT | verified in place |
| PTP | EXECUTABLE_SLICE | https://standards.ieee.org/ | 200 | 0 | IEEE SA - The IEEE Standards Association - Home | PUBLISHER_ENTRY_POINT | retained unchanged |
| UDS | EXECUTABLE_SLICE | https://www.iso.org/ | 403 | 0 | Just a moment... / browser 403 Just a moment... | BOT_BLOCKED | unresolved - ISO 14229 edition and licence could not be read from this environment; fetch the ISO catalogue entry from a network the publisher answers |
| DOIP | EXECUTABLE_SLICE | https://www.iso.org/ | 403 | 0 | Just a moment... / browser 403 Just a moment... | BOT_BLOCKED | unresolved - as UDS for ISO 13400 |
| ODX | EXECUTABLE_SLICE | https://www.asam.net/standards/detail/mcd-2-d/ | 200 | 0 | ASAM MCD-2 D | OK_DOCUMENT | corrected this pass (see the corrections table) |
| OTX | PLANNED_NOT_TESTED | https://www.asam.net/standards/detail/otx-extensions/ | 200 | 0 | ASAM OTX Extensions | OK_DOCUMENT | corrected this pass (see the corrections table) |
| SOVD | PLANNED_NOT_TESTED | https://www.asam.net/standards/detail/sovd/ | 200 | 0 | ASAM SOVD | OK_DOCUMENT | verified in place |
| XCP | EXECUTABLE_SLICE | https://www.asam.net/standards/detail/mcd-1-xcp/ | 200 | 0 | ASAM MCD-1 XCP | OK_DOCUMENT | corrected this pass (see the corrections table) |
| A2L | EXECUTABLE_SLICE | https://www.asam.net/standards/detail/mcd-2-mc/ | 200 | 0 | ASAM MCD-2 MC | OK_DOCUMENT | verified in place |
| MDF | EXECUTABLE_SLICE | https://www.asam.net/standards/detail/mdf/ | 200 | 0 | ASAM MDF | OK_DOCUMENT | verified in place |
| DDS | EXECUTABLE_SLICE | https://www.omg.org/spec/DDS/ | 403 | 0 | Attention Required! \| Cloudflare / browser 200 About the Data Distribution S… | BOT_BLOCKED_UA | retained - attribution confirmed by the browser-user-agent fetch; the Cloudflare wall is not evidence about the document |
| OMG-IDL | EXECUTABLE_SLICE | https://www.omg.org/spec/IDL/ | 403 | 0 | Attention Required! \| Cloudflare / browser 200 About the Interface Definitio… | BOT_BLOCKED_UA | retained - attribution confirmed by the browser-user-agent fetch |
| ZENOH | EXECUTABLE_SLICE | https://zenoh.io/ | 200 | 0 | Zenoh - The Zero Overhead, Pub/Sub, Store, Query, and Compute Protocol. | PUBLISHER_ENTRY_POINT | retained unchanged |
| ROS2 | EXECUTABLE_SLICE | https://docs.ros.org/ | 200 | 0 | ROS | PUBLISHER_ENTRY_POINT | retained unchanged |
| OPCUA | EXECUTABLE_SLICE | https://opcfoundation.org/ | 200 | 0 | Home Page - OPC Foundation | PUBLISHER_ENTRY_POINT | retained unchanged |
| ETHERCAT | EXECUTABLE_SLICE | https://www.ethercat.org/ | 403 | 0 | ERROR: The request could not be satisfied / browser 200 EtherCAT Technology … | BOT_BLOCKED_UA | retained - publisher home; no document-level path could be verified from this host |
| PROFINET | EXECUTABLE_SLICE | https://www.profibus.com/ | 200 | 0 | PI - Industry Standards \| www.profibus.com | PUBLISHER_ENTRY_POINT | retained unchanged |
| ETHERNET-IP | EXECUTABLE_SLICE | https://www.odva.org/ | 200 | 0 | ODVA \| Industrial Automation \| Technologies and Standards | PUBLISHER_ENTRY_POINT | retained unchanged |
| MQTT | EXECUTABLE_SLICE | https://mqtt.org/ | 200 | 0 | MQTT - The Standard for IoT Messaging | PUBLISHER_ENTRY_POINT | retained unchanged |
| AMQP | EXECUTABLE_SLICE | https://www.amqp.org/ | 200 | 0 | Home \| AMQP | OK_DOCUMENT | verified in place |
| COAP | EXECUTABLE_SLICE | https://www.rfc-editor.org/rfc/rfc7252 | 200 | 0 | RFC 7252: The Constrained Application Protocol (CoAP) \| RFC Editor | OK_DOCUMENT | verified in place |
| ASYNCAPI | EXECUTABLE_SLICE | https://www.asyncapi.com/ | 200 | 0 | AsyncAPI Initiative for event-driven APIs \| AsyncAPI Initiative for event-dr… | PUBLISHER_ENTRY_POINT | retained unchanged |
| GRPC | EXECUTABLE_SLICE | https://grpc.io/ | 200 | 0 | gRPC | PUBLISHER_ENTRY_POINT | retained unchanged |
| GRAPHQL | EXECUTABLE_SLICE | https://spec.graphql.org/ | 200 | 0 | GraphQL Specification Versions | OK_DOCUMENT | verified in place |
| WOT | EXECUTABLE_SLICE | https://www.w3.org/TR/wot-thing-description11/ | 200 | 0 | Web of Things (WoT) Thing Description 1.1 | PUBLISHER_ENTRY_POINT | retained unchanged |
| WEBSOCKET | EXECUTABLE_SLICE | https://www.rfc-editor.org/rfc/rfc6455 | 200 | 0 | RFC 6455: The WebSocket Protocol \| RFC Editor | OK_DOCUMENT | verified in place |
| QUIC | EXECUTABLE_SLICE | https://www.rfc-editor.org/rfc/rfc9000 | 200 | 0 | RFC 9000: QUIC: A UDP-Based Multiplexed and Secure Transport \| RFC Editor | OK_DOCUMENT | verified in place |
| TCP | EXECUTABLE_SLICE | https://www.rfc-editor.org/rfc/rfc9293 | 200 | 0 | RFC 9293: Transmission Control Protocol (TCP) \| RFC Editor | OK_DOCUMENT | verified in place |
| UDP | EXECUTABLE_SLICE | https://www.rfc-editor.org/rfc/rfc768 | 200 | 0 | RFC 768: User Datagram Protocol \| RFC Editor | OK_DOCUMENT | verified in place |
| BLE | EXECUTABLE_SLICE | https://www.bluetooth.com/specifications/ | 200 | 0 | Specifications \| Bluetooth® Technology Website | PUBLISHER_ENTRY_POINT | retained unchanged |
| MATTER | EXECUTABLE_SLICE | https://csa-iot.org/all-solutions/matter/ | 200 | 0 | Build With Matter \| Smart Home Device Solution | PUBLISHER_ENTRY_POINT | retained unchanged |
| LWM2M | PLANNED_NOT_TESTED | https://openmobilealliance.org/specifications/lwm2m | 200 | 0 | OMA - LwM2M | OK_DOCUMENT | corrected this pass (see the corrections table) |
| LORAWAN | PLANNED_NOT_TESTED | https://lora-alliance.org/ | 200 | 0 | LoRa Alliance®: Driving the LoRaWAN® Open IoT Standard | PUBLISHER_ENTRY_POINT | retained unchanged |
| YANG | EXECUTABLE_SLICE | https://www.rfc-editor.org/rfc/rfc7950 | 200 | 0 | RFC 7950: The YANG 1.1 Data Modeling Language \| RFC Editor | OK_DOCUMENT | verified in place |
| AVRO | EXECUTABLE_SLICE | https://avro.apache.org/docs/ | 200 | 0 | Documentation \| Apache Avro | PUBLISHER_ENTRY_POINT | retained unchanged |
| FLATBUFFERS | EXECUTABLE_SLICE | https://flatbuffers.dev/ | 200 | 0 | FlatBuffers Docs | PUBLISHER_ENTRY_POINT | retained unchanged |
| CAPNP | EXECUTABLE_SLICE | https://capnproto.org/ | 200 | 0 | Cap'n Proto: Introduction | PUBLISHER_ENTRY_POINT | retained unchanged |
| ARROW | EXECUTABLE_SLICE | https://arrow.apache.org/docs/format/Columnar.html | 200 | 0 | Arrow Columnar Format &#8212; Apache Arrow v26.0.1 | OK_DOCUMENT | verified in place |
| PARQUET | EXECUTABLE_SLICE | https://parquet.apache.org/ | 200 | 0 | Parquet | PUBLISHER_ENTRY_POINT | retained unchanged |
| HDF5 | EXECUTABLE_SLICE | https://www.hdfgroup.org/solutions/hdf5/ | 200 | 0 | The HDF5® Library &amp; File Format - The HDF Group - ensuring long-term acc… | PUBLISHER_ENTRY_POINT | retained unchanged |
| ONNX | EXECUTABLE_SLICE | https://onnx.ai/ | 200 | 0 | ONNX \| Home | PUBLISHER_ENTRY_POINT | retained unchanged |
| DLPACK | EXECUTABLE_SLICE | https://dmlc.github.io/dlpack/latest/ | 200 | 0 | Welcome to DLPack’s documentation! &#8212; DLPack 0.6.0 documentation | PUBLISHER_ENTRY_POINT | retained unchanged |
| SYCL | PLANNED_NOT_TESTED | https://registry.khronos.org/SYCL/ | 200 | 0 | Khronos SYCL Registry - The Khronos Group Inc | OK_DOCUMENT | verified in place |
| OPENCL | PLANNED_NOT_TESTED | https://registry.khronos.org/OpenCL/ | 200 | 0 | Khronos OpenCL Registry - The Khronos Group Inc | OK_DOCUMENT | verified in place |
| VULKAN | PLANNED_NOT_TESTED | https://registry.khronos.org/vulkan/ | 200 | 0 | Khronos Vulkan Registry - The Khronos Group Inc | OK_DOCUMENT | verified in place |
| CUDA | EXECUTABLE_SLICE | https://docs.nvidia.com/cuda/ | 200 | 0 | CUDA Toolkit Documentation | PUBLISHER_ENTRY_POINT | retained unchanged |
| ROCM | EXECUTABLE_SLICE | https://rocm.docs.amd.com/ | 200 | 0 | AMD ROCm &#8212; AMD ROCm 10.2.0 | PUBLISHER_ENTRY_POINT | retained unchanged |
| MPI | EXECUTABLE_SLICE | https://www.mpi-forum.org/ | 200 | 0 | MPI Forum | PUBLISHER_ENTRY_POINT | retained unchanged |
| C-ABI | EXECUTABLE_SLICE | https://pubs.opengroup.org/onlinepubs/9799919799/ | 200 | 0 | The Open Group Base Specifications Issue 8 | OK_DOCUMENT | verified in place |
| RUST-FFI | PLANNED_NOT_TESTED | https://doc.rust-lang.org/nomicon/ffi.html | 200 | 0 | FFI - The Rustonomicon | PUBLISHER_ENTRY_POINT | retained unchanged |
| WIT-WASI | EXECUTABLE_SLICE | https://component-model.bytecodealliance.org/ | 200 | 0 | Introduction - The WebAssembly Component Model | PUBLISHER_ENTRY_POINT | retained unchanged |
| FMI | EXECUTABLE_SLICE | https://fmi-standard.org/ | 200 | 0 | Functional Mock-up Interface | PUBLISHER_ENTRY_POINT | retained unchanged |
| OSI | EXECUTABLE_SLICE | https://www.asam.net/standards/detail/osi/ | 200 | 0 | ASAM OSI® | OK_DOCUMENT | verified in place |
| OPENSCENARIO | EXECUTABLE_SLICE | https://www.asam.net/standards/detail/openscenario-xml/ | 200 | 0 | ASAM OpenSCENARIO XML | OK_DOCUMENT | corrected this pass (see the corrections table) |
| REQIF | EXECUTABLE_SLICE | https://www.omg.org/spec/ReqIF/ | 403 | 0 | Attention Required! \| Cloudflare / browser 200 About the Requirements Interc… | BOT_BLOCKED_UA | retained - attribution confirmed by the browser-user-agent fetch |
| MCP | EXECUTABLE_SLICE | https://modelcontextprotocol.io/ | 200 | 0 | What is the Model Context Protocol (MCP)? - Model Context Protocol | PUBLISHER_ENTRY_POINT | retained unchanged |
| A2A | EXECUTABLE_SLICE | https://a2a-protocol.org/ | 200 | 0 | A2A Protocol — Agent2Agent Protocol, an open standard for AI agent interoper… | PUBLISHER_ENTRY_POINT | retained unchanged |
| OCPP | EXECUTABLE_SLICE | https://openchargealliance.org/ | 200 | 0 | Open Charge Alliance - Connecting the EV charging industry | PUBLISHER_ENTRY_POINT | retained unchanged |
| ISO15118 | PLANNED_NOT_TESTED | https://www.iso.org/ | 403 | 0 | Just a moment... / browser 403 Just a moment... | BOT_BLOCKED | unresolved - as UDS for ISO 15118; the row now also records that the catalogue refused this host |
| CHADEMO | PLANNED_NOT_TESTED | https://www.chademo.com/ | 200 | 0 | CHAdeMO | PUBLISHER_ENTRY_POINT | retained unchanged |
| GBT-CHARGING | PLANNED_NOT_TESTED | https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=6ECF725CD2BCCA2819082279F6B2E243 | 200 | 0 | GB/T 27930-2023 record page | OK_DOCUMENT | corrected this pass (see the corrections table) |
| ETSI-ITS | EXECUTABLE_SLICE | https://www.etsi.org/technologies/automotive-intelligent-transport | 200 | 0 | Transport technologies - ETSI | PUBLISHER_ENTRY_POINT | retained unchanged |
| SAE-J2735 | EXECUTABLE_SLICE | https://www.sae.org/standards/ | 200 | 0 | SAE International \| Advancing mobility knowledge and solutions | PUBLISHER_ENTRY_POINT | retained unchanged |
| 3GPP-V2X | PLANNED_NOT_TESTED | https://www.3gpp.org/ftp/Specs/archive/23_series/23.285/ | 200 | 0 | Directory Listing /ftp/Specs/archive/23_series/23.285/ | OK_DOCUMENT | corrected this pass (see the corrections table) |
| CHINA-LTE-V2X | PLANNED_NOT_TESTED | https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=DA93D8B41BB17EC99CA5BEE63EBAC504 | 200 | 0 | 国家标准\|GB/T 45315-2025 | OK_DOCUMENT | verified in place |
| INDIA-AIS140 | EXECUTABLE_SLICE | https://morth.gov.in/sites/default/files/ASI/14201910518PMAIS-140_0.pdf | 200 | 0 | Ministry of Road Transport & Highways, Government Of India | SOFT_200_NOT_THE_DOCUMENT | unresolved - the host answers every path with the same 40934-byte home page, so the PDF is not being served; no alternative official host was verified |
| KOREA-TTA-ITS | PLANNED_NOT_TESTED | https://www.tta.or.kr/ | 000 | 56 | NO_TITLE / browser 200 TTA 대표홈페이지 | UNREACHABLE_FROM_ENV | unresolved - no TTA document, profile table or ASN.1 module was retrieved; the two English paths probed measured 404 |
| REGIONAL-OEM | PLANNED_NOT_TESTED | https://github.com/zarc-labs/OAIF/blob/main/bindings/README.md | 200 | 0 | OAIF/bindings/README.md at main - zarc-labs/OAIF - GitHub | OK_DOCUMENT | corrected this pass (see the corrections table) |

Counts over the census table, derived from the rows above: `BOT_BLOCKED` 3, `BOT_BLOCKED_UA` 6, `OK_DOCUMENT` 45, `PUBLISHER_ENTRY_POINT` 47, `SOFT_200_NOT_THE_DOCUMENT` 1, `UNREACHABLE_FROM_ENV` 1.

Status-code histogram of the same 103 rows: `000` 1, `200` 93, `403` 9.

## Corrections applied, with the measurement that justifies each one

Thirteen references were wrong enough to change: four returned 404 for live material that the publisher
still serves elsewhere, one 404 path had no surviving document page at all, four answered 200 with a
page that is not the thing the entry claims, and one attributed proprietary OEM interfaces to ISO. The
`before` column is the pre-edit measurement; the `after` columns are the replacement measured with the
prescribed command and then with a browser user agent.

| entry | superseded reference | before | how that failure was attributed | replacement now in the register | after (curl UA) | after (browser UA) | title of the replacement |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CAN-FD | https://www.can-cia.org/can-knowledge/can-fd | 404 MOVED | CiA moved the CAN FD article; the replacement slug measured 200 with the title "CAN FD: CAN in Automation (CiA)" | https://www.can-cia.org/can-knowledge/can-fd-the-basic-idea | 200 | 200 | CAN FD: CAN in Automation (CiA) |
| VISS | https://covesa.github.io/vehicle-information-service-specification/ | 404 MOVED | the GitHub Pages site is gone (body "Site not found · GitHub Pages"); the repository measured 200 and its resources panel declares MPL-2.0 | https://github.com/COVESA/vehicle-information-service-specification | 200 | 200 | GitHub - COVESA/vehicle-information-service-specification - GitHub |
| ODX | https://www.asam.net/standards/detail/odx/ | 404 MOVED | ASAM has no /detail/odx/ page; the standards index links ODX through /detail/mcd-2-d/, measured 200 and titled "ASAM MCD-2 D", page body mentions ODX twelve times | https://www.asam.net/standards/detail/mcd-2-d/ | 200 | 200 | ASAM MCD-2 D |
| XCP | https://www.asam.net/standards/detail/xcp/ | 404 MOVED | ASAM publishes XCP at /detail/mcd-1-xcp/, measured 200 and titled "ASAM MCD-1 XCP" | https://www.asam.net/standards/detail/mcd-1-xcp/ | 200 | 200 | ASAM MCD-1 XCP |
| FLEXRAY | https://www.asam.net/standards/detail/fibex/ | 404 MOVED | /detail/fibex/ returned ASAM's 32207-byte 404 body, the same body an invented slug returned; /detail/mcd-2-net/ measured 200 and its text names "technology-specific extensions for FlexRay, MOST, CAN, TTCAN, LIN and Ethernet" | https://www.asam.net/standards/detail/mcd-2-net/ | 200 | 200 | ASAM MCD-2 NET |
| OTX | https://www.asam.net/standards/detail/otx/ | 404 MOVED | ASAM lists no base OTX detail page (/detail/otx/, /detail/otx-2/ and /detail/otx-2-2/ all measured 404); the live OTX page is /detail/otx-extensions/ at 200, current project 3.4.0, and it states "ASAM OTX in conjunction with ISO 13209 (OTX)" | https://www.asam.net/standards/detail/otx-extensions/ | 200 | 200 | ASAM OTX Extensions |
| LWM2M | https://omaspecworks.org/ | 200 WRONG_URL | omaspecworks.org redirected to a generic OMA specifications index titled "OMA · OMA Specifications", which no longer names LwM2M; openmobilealliance.org/specifications/lwm2m measured 200 titled "OMA · LwM2M" | https://openmobilealliance.org/specifications/lwm2m | 200 | 200 | OMA - LwM2M |
| OPENSCENARIO | https://www.asam.net/standards/detail/openscenario/ | 200 SOFT_200_NOT_THE_DOCUMENT | the superseded page answered 200 with the single-word title "Detail", a template shell; /detail/openscenario-xml/ measured 200 titled "ASAM OpenSCENARIO XML" | https://www.asam.net/standards/detail/openscenario-xml/ | 200 | 200 | ASAM OpenSCENARIO XML |
| GBT-CHARGING | https://openstd.samr.gov.cn/ | 200 PUBLISHER_ENTRY_POINT | the reference was the openstd home page with no retrievable title; the row now cites the GB/T 27930-2023 record page, measured 200, which states the designation, status, issue date 2023-09-07 and implementation date 2024-04-01 | https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=6ECF725CD2BCCA2819082279F6B2E243 | 200 | 200 | GB/T 27930-2023 record page |
| 3GPP-V2X | https://www.3gpp.org/ | 200 PUBLISHER_ENTRY_POINT | the reference was the 3gpp.org home page; the row now cites the TS 23.285 archive folder its own grounds already name, measured 200 as a directory listing | https://www.3gpp.org/ftp/Specs/archive/23_series/23.285/ | 200 | 200 | Directory Listing /ftp/Specs/archive/23_series/23.285/ |
| REGIONAL-OEM | https://www.iso.org/ | 403 WRONG_URL | the row cited the ISO home for proprietary OEM and supplier interfaces, which ISO does not publish; it now cites this repository's own binding-programme document (measured 200; the raw twin measured 200 at 42285 bytes, equal to the committed bindings/README.md) because that is the only document that states what the placeholder covers | https://github.com/zarc-labs/OAIF/blob/main/bindings/README.md | 200 | 200 | OAIF/bindings/README.md at main - zarc-labs/OAIF - GitHub |
| LIN | https://www.lin-cia.org/ | 200 PUBLISHER_ENTRY_POINT | lin-cia.org redirected to /id, titled "Supplier ID"; /standards measured 200 titled "Standards" under both user agents | https://www.lin-cia.org/standards | 200 | 200 | Standards |
| MODBUS | https://www.modbus.org/docs/Modbus_Application_Protocol_V1_1b3.pdf | 403 WRONG_URL | the cited PDF path measured 403 under the prescribed command and 404 under a browser user agent, while the publisher home measured 200 under a browser user agent; the document edition itself remains unresolved | https://modbus.org/ | 403 | 200 | Modbus Organization |

## Corrections considered and declined

These are the places where a change looked attractive and was refused, with the measurement that
explains the refusal. A plausible-looking citation that was not fetched is worse than the entry point
already recorded.

* `UDS`, `DOIP`, `ISO15118` (and the `REGIONAL-OEM` row's former ISO citation) - ISO publishes a
  catalogue page per standard, and the document-level attribution is genuinely what these rows need.
  It could not be verified here: `https://www.iso.org/` measured 403 under the prescribed command and
  403 again under a browser user agent (`Just a moment...`), `https://www.iso.org/standard/72439.html`,
  `https://www.iso.org/standard/77520.html`, `https://www.iso.org/copyright.html` and
  `https://www.iso.org/standards-faqs.html` all measured 403, and this environment's page-fetch tool
  failed with 403 as well. No standard number, part, edition or price was therefore written into the
  register from memory. The rows keep the publisher home, are marked unresolved here, and now name in
  their own `scope` what is outstanding.
* `INDIA-AIS140` - the citation is a 200 that does not serve the PDF (control probes above), which makes
  it the worst kind of finding: it looks verified. No alternative official host was found by the probes
  that were run (`jcivehs.icat.org.in` failed at the connection level, curl exit 6;
  `sarathi.parivahan.gov.in` failed with exit 56), so the reference was left alone rather than replaced
  by a guess. The row's next action already requires the rights-cleared specification text.
* `RFC-8259`, `RFC-8949`, `COAP`, `TCP`, `UDP`, `QUIC`, `WEBSOCKET`, `YANG` - the RFC Editor 301-redirects
  `https://www.rfc-editor.org/rfc/rfcNNNN` to `https://www.rfc-editor.org/info/rfcNNNN`. Every one of them
  still lands on 2xx on the document that names itself, and pass 2 confirmed the titles. Rewriting eight
  live citations to their post-redirect form is churn, not a correction.
* `DDS`, `OMG-IDL`, `REQIF` - the prescribed command gets a Cloudflare wall, so a naive census would
  have called three correct citations dead. The browser-user-agent fetch returned each specification's
  own page with its edition in the title (1.4, 4.2 and 1.2 respectively). Nothing was changed; the
  attribution is now confirmed by measurement instead of by assertion.
* `DBC` - Vector's DBC format is proprietary and the product pages that would document it measured 404
  (`/int/en/products/products-a-z/software/candb/`, `/us/en/`, `/global/en/` and
  `/int/en/knowledge-base/dbc-format/`, all titled "Error - Vector Informatik"). The reference stays at
  the publisher home, which is what it is: an entry point, not the format document.
* `SOAFEE`, `ETHERCAT`, `MODBUS`, `FMS`, `KOREA-TTA-ITS` and roughly thirty rows classified
  `PUBLISHER_ENTRY_POINT` above - measured live, correctly attributed to the organization that owns the
  technology, and not the document that states the row's claim. The register's own README defines the
  field as an entry point, so they were left as they are and the gap is recorded here.

## `specification/references.md` - the same census over its 44 links

Measured with the same prescribed command. `line` is the line of the committed file that carries the
link (after the edits this finding made, so a reviewer can jump straight to it).

| url | http | exit | line | classification |
| --- | --- | --- | --- | --- |
| https://yaml.org/spec/1.2.2/ | 200 | 0 | 9 | OK |
| https://www.rfc-editor.org/rfc/rfc8259 | 200 | 0 | 10 | OK |
| https://json-schema.org/draft/2020-12 | 200 | 0 | 11 | OK |
| https://www.rfc-editor.org/rfc/rfc8785 | 200 | 0 | 12 | OK |
| https://www.rfc-editor.org/rfc/rfc2119 | 200 | 0 | 13 | OK |
| https://www.rfc-editor.org/rfc/rfc8174 | 200 | 0 | 13 | OK |
| https://covesa.github.io/ifex/specification/ | 200 | 0 | 14 | OK |
| https://covesa.github.io/vehicle_signal_specification/ | 200 | 0 | 15 | OK |
| https://github.com/COVESA/uservices | 200 | 0 | 16 | OK |
| https://www.autosar.org/standards/ | 200 | 0 | 17 | OK |
| https://projects.eclipse.org/projects/automotive.autoapiframework | 200 | 0 | 18 | OK |
| https://eclipse.dev/score/ | 200 | 0 | 19 | OK |
| https://uprotocol.org/ | 200 | 0 | 20 | OK |
| https://www.omg.org/spec/IDL/ | 403 | 0 | 21 | BOT_BLOCKED_UA (200 under a browser user agent) |
| https://www.omg.org/spec/DDS/ | 403 | 0 | 22 | BOT_BLOCKED_UA (200 under a browser user agent) |
| https://www.omg.org/spec/DDS-XTypes/ | 403 | 0 | 23 | BOT_BLOCKED_UA (200 under a browser user agent) |
| https://protobuf.dev/programming-guides/proto3/ | 200 | 0 | 24 | OK |
| https://design.ros2.org/articles/actions.html | 200 | 0 | 25 | OK |
| https://opcfoundation.org/about/opc-technologies/opc-ua/ua-companion-specifications/ | 200 | 0 | 26 | OK |
| https://www.asam.net/standards/ | 200 | 0 | 27 | OK |
| https://spec.openapis.org/oas/ | 200 | 0 | 28 | OK |
| https://www.asyncapi.com/docs/ | 200 | 0 | 28 | OK |
| https://protobuf.dev/ | 200 | 0 | 29 | OK |
| https://buf.build/docs/breaking/ | 200 | 0 | 29 | OK |
| https://smithy.io/2.0/spec/index.html | 200 | 0 | 30 | OK |
| https://typespec.io/docs/ | 200 | 0 | 30 | OK |
| https://www.w3.org/TR/wot-thing-description11/ | 200 | 0 | 31 | OK |
| https://yoriito.dev/ | 200 | 0 | 32 | OK |
| https://source.android.com/docs/automotive | 200 | 0 | 33 | OK |
| https://www.soafee.io/ | 403 | 0 | 34 | BOT_BLOCKED_UA (200 under a browser user agent) |
| https://onnx.ai/onnx/repo-docs/IR.html | 200 | 0 | 35 | OK |
| https://registry.khronos.org/SYCL/ | 200 | 0 | 36 | OK |
| https://arrow.apache.org/docs/format/Columnar.html | 200 | 0 | 37 | OK |
| https://dmlc.github.io/dlpack/latest/ | 200 | 0 | 37 | OK |
| https://cloudevents.io/ | 200 | 0 | 38 | OK |
| https://component-model.bytecodealliance.org/ | 200 | 0 | 39 | OK |
| https://fmi-standard.org/docs/3.0/ | 200 | 0 | 40 | OK |
| https://modelcontextprotocol.io/ | 200 | 0 | 41 | OK |
| https://csrc.nist.gov/pubs/sp/800/207/final | 200 | 0 | 42 | OK |
| https://www.nist.gov/itl/ai-risk-management-framework | 200 | 0 | 43 | OK |
| https://www.omg.org/reqif/ | 403 | 0 | 44 | BOT_BLOCKED_UA (200 under a browser user agent) |
| https://backstage.io/docs/features/software-catalog/ | 200 | 0 | 45 | OK |
| https://docs.pact.io/ | 200 | 0 | 45 | OK |
| https://www.iso.org/standard/77520.html | 403 | 0 | 46 | BOT_BLOCKED (iso.org refuses this host under both user agents) |

Counts: `BOT_BLOCKED (iso.org refuses this host under both user agents)` 1, `BOT_BLOCKED_UA (200 under a browser user agent)` 5, `OK` 38.

Two attribution problems in that file were corrected rather than merely measured:

* The row that read `OMG IDL / ISO/IEC 19516` asserted an ISO designation beside the OMG link. The OMG
  side is now confirmed by measurement (browser user agent: 200, "About the Interface Definition
  Language Specification Version 4.2"); the ISO/IEC 19516 designation was not verifiable from this
  environment because every iso.org path measured 403, so the register no longer states it as fact. It
  is the one place in the tree where a standards number was carried without a fetched source.
* The safety and trust rows (`ISO 26262`, `ISO 21448`, `ISO/SAE 21434`, `ISO 24089`, `ISO/PAS 8800`)
  carry numbers with no URLs at all. That is now said out loud in the document: those designations are
  named, not fetched, and no edition of any of them was read here.

## Rights, access and feasibility grounds for the 30 `PLANNED_NOT_TESTED` targets

Mission section 5 requires that an untested target say why it is untested, and the directive forbids
manufacturing completion where external rights, hardware, proprietary specifications or independent
approval are genuinely required. `schemas/binding-catalog.schema.json` sets `additionalProperties: false`
on a catalog entry, so there is no `grounds` field to add without a schema change: the grounds are
recorded in each entry's `scope`, which is where `tests/test_binding_catalog.py` already says a
rights or licence fact belongs. The integrator work this creates is listed at the end of this file.

`basis` below is where the grounds in the committed entry came from. `no determination recorded` means
the entry says so explicitly instead of asserting a position this environment could not read.

| entry | reference measured | basis for the grounds | rights or access statement in the entry |
| --- | --- | --- | --- |
| AUTOSAR-CLASSIC | https://www.autosar.org/standards/classic-platform/ | written this pass from documents fetched on 2026-12-20 | Measured grounds from the reference audit of 2026-12-20: the row's publisher page returned http 200 with the title "AUTOSAR Classic Platform" and carries the notice that all files "are made available for download on this website as released by AUTOSAR for the … |
| AUTOSAR-ADAPTIVE | https://www.autosar.org/standards/adaptive-platform/ | written this pass from documents fetched on 2026-12-20 | Measured grounds from the reference audit of 2026-12-20: the row's publisher page returned http 200 with the title "AUTOSAR Adaptive Platform" and carries the same notice as the Classic page, that files are released "for the purpose of INFORMATION ONLY", that … |
| VISS | https://github.com/COVESA/vehicle-information-service-specification | wave-4 probe grounds, with a rights and access clause added this pass | A row here would need a rights-cleared, installable VISS server or client that survives the pinned grpcio set. |
| USERVICES | https://github.com/COVESA/uservices | wave-4 probe grounds, with a rights and access clause added this pass | Rights and access recorded 2026-12-20: https://api.github.com/repos/COVESA/uservices returned license.spdx_id "Apache-2.0" and the repository README states that "The COVESA uServices project is released under the Apache 2.0 license and is open to contributions… |
| UPROTOCOL | https://uprotocol.org/ | already recorded by the wave-4 probe grounds (declared licence fields measured from the package index); audit adds no rights claim | The three live names are not a usable target either: upython is a two-release package at 0.2 declaring a BSD licence with zero classifiers and up is a three-release package at 0.2.1 whose licence field reads UNKNOWN, neither of which is the transport model, wh… |
| SCORE | https://eclipse.dev/score/ | already recorded by the wave-4 probe grounds (a package whose declared licence reads 'not open source'); audit adds no rights claim | eclipse-score and score-clang both returned a not-found response; the live name score is a single release at 0.0.1a0 whose declared licence field reads 'not open source', which the rights-clearance posture cannot admit; score-cli is a 40-release lineage at 0.4… |
| ECLIPSE-AAF | https://projects.eclipse.org/projects/automotive.autoapiframework | already recorded by the wave-4 probe grounds (empty licence fields on the probed names); audit adds no rights claim | The live lookalikes are not the framework: aaf is an unrelated eleven-release MIT package at 0.3.10 with zero classifiers, autoapi at 2.0.1 and commonapi at 0.0.1 both publish an empty licence field, and commonsapi 1.0.3 is a different project. |
| YORIITO | https://yoriito.dev/ | wave-4 probe grounds, with a rights and access clause added this pass | Rights and access recorded 2026-12-20: https://yoriito.dev/ returned http 200 and states that "Yoriito is an open-source project promoted by JASPAR (Japan Automotive Software Platform and Architecture)" and records "Published outputs as open source under the n… |
| AGL | https://www.automotivelinux.org/ | wave-4 probe grounds, with a rights and access clause added this pass | Rights and access: no determination recorded - only https://www.automotivelinux.org/ was fetched measured at http 200, and no documentation-licence or participation page on that site was read in this environment, so this row states no position on the terms for… |
| ANDROID-VHAL | https://source.android.com/docs/automotive/vhal | wave-4 probe grounds, with a rights and access clause added this pass | Rights and access recorded 2026-12-20: https://source.android.com/docs/automotive/vhal returned http 200 and carries the notice that "Content and code samples on this page are subject to the licenses described in the Content License", so the terms exist and ar… |
| AIDL | https://source.android.com/docs/core/architecture/aidl | wave-4 probe grounds, with a rights and access clause added this pass | Rights and access recorded 2026-12-20: https://source.android.com/docs/core/architecture/aidl returned http 200 with the same notice that "Content and code samples on this page are subject to the licenses described in the Content License", and the measured env… |
| SOAFEE | https://www.soafee.io/ | already recorded by the wave-4 probe grounds, which state the edition and rights as unassessed | Whether a bindable SOAFEE contract artifact exists in any edition, and under what rights terms, was not obtained or assessed in the recorded environment; this row asserts no worldwide absence of such an artifact and states its edition and rights as unassessed. |
| FLEXRAY | https://www.asam.net/standards/detail/mcd-2-net/ | written this pass from documents fetched on 2026-12-20 | Rights holder for the FIBEX half: ASAM e.V., whose license page (measured http 200, title "License Terms") states that ASAM products "constitute intellectual property belonging to ASAM e.V. |
| FMS | https://www.fms-standard.com/ | wave-4 probe grounds, with a rights and access clause added this pass | Rights and access recorded 2026-12-20: https://www.fms-standard.com/ returned http 200 at 5078 bytes whose visible text is a standard picker stating "Please select your Standard" and "Please note that you need for each standard a seperate registration to get i… |
| ISOBUS | https://www.aef-online.org/ | wave-4 probe grounds, with a rights and access clause added this pass | Rights and access recorded 2026-12-20: https://www.aef-online.org/ returned http 200 and redirected to its home page, whose navigation names "Core Members", "Membership / Become a Member", "AEF Certified Label", "Conformance Test", "AEF ISOBUS Database" and "P… |
| OTX | https://www.asam.net/standards/detail/otx-extensions/ | written this pass from documents fetched on 2026-12-20 | (its License Terms page, measured http 200, makes ASAM products the copyright IP of ASAM e.V., licensed to purchasers or members) and ISO for 13209. |
| SOVD | https://www.asam.net/standards/detail/sovd/ | written this pass from documents fetched on 2026-12-20 | Measured grounds from the reference audit of 2026-12-20: the row's reference returned http 200 with the title "ASAM SOVD", showing current project "P_2025_05 SOVD 1.2.0" and a downloadable "ASAM SOVD v 1.0.0 (Free of charge for members)" beside a "(Free of cha… |
| LWM2M | https://openmobilealliance.org/specifications/lwm2m | written this pass from documents fetched on 2026-12-20 | Measured grounds from the reference audit of 2026-12-20: the superseded reference only reached a generic OMA specifications index after redirect, while the corrected reference https://openmobilealliance.org/specifications/lwm2m returned http 200 with the title… |
| LORAWAN | https://lora-alliance.org/ | written this pass from documents fetched on 2026-12-20 | Measured grounds from the reference audit of 2026-12-20: https://lora-alliance.org/ returned http 200 titled "LoRa Alliance(R): Driving the LoRaWAN(R) Open IoT Standard", and https://lora-alliance.org/resource-hub/ returned http 200 at 266602 bytes whose visib… |
| SYCL | https://registry.khronos.org/SYCL/ | written this pass from documents fetched on 2026-12-20 | Measured grounds from the reference audit of 2026-12-20: https://registry.khronos.org/SYCL/ returned http 200 titled "Khronos SYCL Registry - The Khronos Group Inc" and directs issues for the specification and the conformance test suite to the SYCL-Docs and SY… |
| OPENCL | https://registry.khronos.org/OpenCL/ | written this pass from documents fetched on 2026-12-20 | Measured grounds from the reference audit of 2026-12-20: https://registry.khronos.org/OpenCL/ returned http 200 titled "Khronos OpenCL Registry - The Khronos Group Inc" and carries the notice that the OpenGL family marks are "used under license by Khronos", wh… |
| VULKAN | https://registry.khronos.org/vulkan/ | written this pass from documents fetched on 2026-12-20 | Measured grounds from the reference audit of 2026-12-20: https://registry.khronos.org/vulkan/ returned http 200 titled "Khronos Vulkan Registry - The Khronos Group Inc" and lists the Vulkan Specification Repository, the header files and valid usage database, t… |
| RUST-FFI | https://doc.rust-lang.org/nomicon/ffi.html | wave-4 probe grounds, with a rights and access clause added this pass | Rights and access: no determination recorded beyond what was measured - https://doc.rust-lang.org/nomicon/ffi.html returned http 200 at 62470 bytes and the extracted text of that page carries no licence or copyright notice, so this row states no position on th… |
| ISO15118 | https://www.iso.org/ | wave-4 probe grounds, with a rights and access clause added this pass | Rights and access: no determination recorded - the ISO catalogue is unreachable from this environment, measured http 403 for https://www.iso.org/ under both the prescribed and a browser user agent and http 403 again for https://www.iso.org/standard/72439.html … |
| CHADEMO | https://www.chademo.com/ | wave-4 probe grounds, with a rights and access clause added this pass | Rights and access recorded 2026-12-20: https://www.chademo.com/ returned http 200 whose navigation names "Organisation / Membership", "CHAdeMO Association is an ecosystem of companies offering CHAdeMO-related products", "Certification" and "Technology / Protoc… |
| GBT-CHARGING | https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=6ECF725CD2BCCA2819082279F6B2E243 | wave-4 probe grounds, with a rights and access clause added this pass | Rights and access recorded 2026-12-20: the row's reference is now the standard's own record page https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=6ECF725CD2BCCA2819082279F6B2E243, which returned http 200 and states the designation GB/T 27930-2023, the Engli… |
| 3GPP-V2X | https://www.3gpp.org/ftp/Specs/archive/23_series/23.285/ | already recorded by the wave-4 probe grounds, which require any future row to obtain the payload from the rights holder | the entry's grounds do not state a rights position; see scope |
| CHINA-LTE-V2X | https://openstd.samr.gov.cn/bzgk/std/newGbInfo?hcno=DA93D8B41BB17EC99CA5BEE63EBAC504 | already recorded by the wave-4 probe grounds, which record edition, price and rights as unassessed | The row's own reference URL was fetched and the publisher page is a bibliographic listing only (http 200, 24141 bytes, titled '国家标准\|GB/T 45315-2025') with zero hits for asn.1, .asn, unpacked, .pdf or .zip, so no downloadable structure artifact was obtained in … |
| KOREA-TTA-ITS | https://www.tta.or.kr/ | already recorded by the wave-4 probe grounds, which require a licensed, edition-identified TTA document | A future row must state that its structures were transcribed from a licensed, edition-identified TTA document held under an explicit redistribution right, that the grammar is repository-authored, and that no radio, WAVE or DSRC interface, LTE-V2X sidelink, Kor… |
| REGIONAL-OEM | https://github.com/zarc-labs/OAIF/blob/main/bindings/README.md | already recorded by the wave-4 probe grounds, which state that no evidence of publisher authorisation was obtained | Measured grounds from the wave-4 probe sweep: this row is a placeholder for proprietary OEM and supplier interfaces rather than a technology with a public grammar, and no rights-cleared artifact was obtained or assessed in the recorded environment; this row as… |

Derived from the table above: 10 entries had their grounds written from scratch in this pass, 12 kept their wave-4 probe grounds and gained a rights and access clause, and 8 already recorded rights or access in their wave-4 grounds and were left alone. 20 of the 30 entries use the words 'no determination recorded' for something this environment genuinely could not read, and each of those names the next action instead of a conclusion.
## Commands run, with the output tails that matter

```text
$ curl -sS -o /dev/null -w '%{http_code}' -L --max-time 25 https://www.iso.org/
403
$ curl -sS -o /dev/null -w '%{http_code}' -L --max-time 25 https://www.iso.org/standard/72439.html
403
$ curl -sS -o /dev/null -w '%{http_code}' -L --max-time 25 https://www.iso.org/standard/77520.html
403
$ curl -sS -o /dev/null -w '%{http_code}' -L --max-time 25 https://www.tta.or.kr/          # three runs
000 ... curl: (56) Recv failure: Connection was reset
$ curl -sS -o /dev/null -w '%{http_code}	%{content_type}	%{size_download}
' -L --max-time 25 \
    https://morth.gov.in/sites/default/files/ASI/14201910518PMAIS-140_0.pdf
200	text/html; charset=UTF-8	40934
$ curl -sS -o /dev/null -w '%{http_code}	%{content_type}	%{size_download}
' -L --max-time 25 \
    https://www.asam.net/standards/detail/odx/
404	text/html; charset=utf-8	32207
$ curl -sS -o /dev/null -w '%{http_code}	%{content_type}	%{size_download}
' -L --max-time 25 \
    https://www.asam.net/standards/detail/mcd-2-d/
200	text/html; charset=utf-8	61502
```

The `000` rows are transfers that never completed; they are recorded as measurement limits, not as
dead documents. The `40934` figure appears twice above on purpose: the cited AIS-140 PDF path and a
nonsense path return byte-identical HTML, which is what disqualifies that citation from reading as
verified.

## What this finding does not claim

* It does not claim that any of the 103 targets is complete, qualified, conformant, device-exercised or
  rights-cleared. No state, evidence basis or qualification value moved in `bindings/catalog.json`; the
  register still holds 73 executable slices, 30 planned targets, 0 device-exercised slices and exactly
  three absence-refuted rows.
* It does not claim access to any proprietary OEM interface. The `REGIONAL-OEM` row now points at this
  repository's own binding-programme document precisely because no external authority was obtained and
  none is implied; the row's own text still says publisher authorisation was not evidenced.
* It does not claim that a `BOT_BLOCKED` or `UNREACHABLE_FROM_ENV` row is unauthoritative, retired or
  nonexistent. It says this host could not read it, and names what access would settle it.
* It does not claim to have read a specification full text anywhere in this file. Titles, landing pages,
  navigation labels, download tables and licence-term pages were read; no ISO, ASAM, AUTOSAR, OMA,
  LoRa Alliance, TTA, MoRTH or SAE document body was obtained, transcribed or reproduced.
* It does not claim that the 13 corrected URLs are permanent. They were measured once, on 2026-12-20,
  from one host, and the gate added by this finding checks that this document records a measurement per
  entry - not that any URL still answers.
* It does not weaken or delete any existing gate. `tests/test_binding_catalog.py` was not modified, and
  the new `tests/test_reference_grounds.py` adds structural checks with no network access.

## What the integrator must regenerate or land after this change

Listed, not done. Those files are single-writer or derived, and this finding does not own them.

1. `governance/baseline-4.0.0.json` - the freeze manifest pins every tracked file, so `bindings/catalog.json`,
   `bindings/README.md`, `specification/references.md` and the two new files move its digests. Re-pin after
   the merge, in the same order the manifest was written before.
2. `governance/completion-register.json` and `governance/completion-dashboard.md` - derived from the
   catalog through `oaif/register.py`; re-run the generator. `tests/test_completion_register.py` and
   `tests/test_baseline.py` fail against the stale artefacts until that happens, and that failure is the
   gate working, not a regression introduced here.
3. `governance/register-overlay.json` - its 30 `technology_target` records each say this repository
   "records no rights, access or feasibility study that would explain the absence", and the binding
   exception for the one model projection says no committed test module names it. Both statements are now
   false for the grounds half: 30 entries carry grounds and 22 of them name rights or access. The overlay
   needs a per-row revision by whoever owns it. The `wit_property_u32` half of that exception is still
   true as written - see the README section below - and was deliberately left alone.
4. `specification/requirements.md` - `tests/test_traceability.py` requires every `test_*` function to be
   cited by a requirement row. The new module's tests are therefore uncited until the integrator lands
   them; the exact functions are `test_reference_field_is_shaped_and_recorded_for_every_entry`,
   `test_audit_document_measures_every_catalog_entry_exactly_once`, `test_audit_records_the_finding_for_every
   failure_class`, `test_every_planned_entry_carries_derived_grounds`,
   `test_evidence_basis_never_outruns_qualification_state`, plus the near-miss refusals
   `test_forged_device_exercise_is_refused`, `test_forged_qualification_is_refused`,
   `test_dropped_audit_row_is_refused` and `test_empty_measurement_column_is_refused`.
5. `schemas/binding-catalog.schema.json` and `oaif/catalog.py` - a dedicated grounds field (for example an
   optional `access_grounds` string required whenever `state` is `PLANNED_NOT_TESTED`) is the right home for
   what this pass had to write into `scope`. The schema's `additionalProperties: false` is why the text is
   in `scope` today; that is a placement compromise, not a design preference, and it should be recorded as
   owed work rather than quietly kept.

## The `bindings/README.md` claims that were re-checked against the test tree

`bindings/README.md` states eight model projections and lists `wit_property_u32` among the exercised
model profiles, while `governance/register-overlay.json` records that no committed test module names that
profile. Both are true, and the census says why: `tests/test_model_bindings.py` walks the whole profile
table in `oaif/models.py` through `test_all_restricted_model_projections` and
`test_checked_in_artifacts_match_exact_projection`, so the projection is exercised generically by the
loop rather than by a module that spells its name, and `examples/bindings/models/wit_property_u32.wit`
is the checked-in artifact that loop compares. The README line was rewritten to say exactly that, so a
reader cannot take the row as evidence of a dedicated test, and the README gained one sentence stating
that the reference links were measured on a date rather than trusted.

