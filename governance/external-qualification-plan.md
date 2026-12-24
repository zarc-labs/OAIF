# OAIF remaining external qualification plan

Derived from `governance/completion-register.json` by `python -m oaif register-build`.
This file has no authored counts: every row below is a register row whose section 21 gate
names the dependency, so the plan changes only when the repository changes.

## What this plan is not

It is not an approval, a certification, or authority to release. Mission section 24 refuses
production release, external qualification, normative adoption and consumer migration on
the strength of passing repository CI, and `governance/release-gates.json` holds admissions
that this register reads and cannot write.

## External blockers named by a row

- `EXTERNAL_SPECIFICATION_REQUIRED`: 34 row(s)
  34 rows -- see each row's own `acceptance_gate` field.
- `LICENSING_AUTHORIZATION_REQUIRED`: 13 row(s)
  13 rows -- see each row's own `acceptance_gate` field.
- `PHYSICAL_HARDWARE_REQUIRED`: 7 row(s)
  `GSDV-06`, `GSDV-19`, `GSDV-21`, `GSDV-24`, `GSDV-28`, `GSDV-57`, `GSDV-66`
- `INDEPENDENT_ASSESSMENT_REQUIRED`: 14 row(s)
  14 rows -- see each row's own `acceptance_gate` field.
- `OEM_OR_SUPPLIER_ACCESS_REQUIRED`: 3 row(s)
  `GSDV-32`, `GSDV-69`, `GSDV-71`

## Rows awaiting a rights, access or feasibility determination

Each row's qualification action is recorded beside the entry it comes from, and this
table points there instead of copying it, so rewording a catalog entry cannot leave a
stale paragraph behind.

| Row | Class | Undocumented limb | Action recorded in |
| --- | --- | --- | --- |
| `BINDING-a2a_jsonrpc_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#A2A` |
| `BINDING-a2l_description_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#A2L` |
| `BINDING-ais140_packet_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#INDIA-AIS140` |
| `BINDING-amqp1_message_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#AMQP` |
| `BINDING-arrow_c_data_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#ARROW` |
| `BINDING-asyncapi_event_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#ASYNCAPI` |
| `BINDING-avro_long_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#AVRO` |
| `BINDING-ble_att_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#BLE` |
| `BINDING-c_abi_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#C-ABI` |
| `BINDING-can_payload_u32_le` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#CAN-CLASSIC` |
| `BINDING-canfd_linux_abi_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#CAN-FD` |
| `BINDING-canopen_sdo_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#CANOPEN` |
| `BINDING-canxl_linux_abi_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#CAN-XL` |
| `BINDING-capnp_canonical_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#CAPNP` |
| `BINDING-cbor_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#RFC-8949` |
| `BINDING-cloudevents_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#CLOUDEVENTS` |
| `BINDING-coap_read_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#COAP` |
| `BINDING-cuda_host_bindings_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#CUDA` |
| `BINDING-dbc_signal_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#DBC` |
| `BINDING-dds_rtps_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#DDS` |
| `BINDING-dlpack_cpu_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#DLPACK` |
| `BINDING-doip_uds_tcp_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#DOIP` |
| `BINDING-enip_tcp_cip_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#ETHERNET-IP` |
| `BINDING-ethercat_dlpdu_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#ETHERCAT` |
| `BINDING-ethernet_local_abi_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#AUTOMOTIVE-ETH` |
| `BINDING-etsi_its_cam_uper_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#ETSI-ITS` |
| `BINDING-flatbuffers_table_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#FLATBUFFERS` |
| `BINDING-fmi3_cs_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#FMI` |
| `BINDING-franca_idl_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#FRANCA` |
| `BINDING-graphql_scalar_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#GRAPHQL` |
| `BINDING-grpc_unary_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#GRPC` |
| `BINDING-hdf5_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#HDF5` |
| `BINDING-http_openapi_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#HTTP-OPENAPI` |
| `BINDING-ifex_event_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#IFEX` |
| `BINDING-j1939_tp_bam_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#J1939` |
| `BINDING-json_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#RFC-8259` |
| `BINDING-lin_ldf_signal_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#LIN` |
| `BINDING-matter_tlv_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#MATTER` |
| `BINDING-mcp_resource_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#MCP` |
| `BINDING-mdf_channel_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#MDF` |
| `BINDING-modbus_read_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#MODBUS` |
| `BINDING-mpi_openmpi_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#MPI` |
| `BINDING-mqtt_publish_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#MQTT` |
| `BINDING-msgpack_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#MSGPACK` |
| `BINDING-ocpp_j_data_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#OCPP` |
| `BINDING-odx_dop_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#ODX` |
| `BINDING-omg_idl_property_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#OMG-IDL` |
| `BINDING-onnx_cpu_identity_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#ONNX` |
| `BINDING-opcua_variable_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#OPCUA` |
| `BINDING-openscenario_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#OPENSCENARIO` |
| `BINDING-osi_sensor_view_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#OSI` |
| `BINDING-parquet_column_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#PARQUET` |
| `BINDING-profinet_dcp_rtc_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#PROFINET` |
| `BINDING-protobuf_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#PROTOBUF` |
| `BINDING-ptp_v2_timing_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#PTP` |
| `BINDING-quic_datagram_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#QUIC` |
| `BINDING-reqif_attribute_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#REQIF` |
| `BINDING-rocm_host_bindings_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#ROCM` |
| `BINDING-ros2_cdr_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#ROS2` |
| `BINDING-sae_j2735_bsm_uper_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#SAE-J2735` |
| `BINDING-someip_message_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#AUTOSAR-FO` |
| `BINDING-tcp_u32_be` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#TCP` |
| `BINDING-tsn_8021q_frame_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#TSN` |
| `BINDING-udp_u32_be` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#UDP` |
| `BINDING-uds_isotp_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#UDS` |
| `BINDING-vss_sensor_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#VSS` |
| `BINDING-websocket_json_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#WEBSOCKET` |
| `BINDING-wit_property_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#WIT-WASI` |
| `BINDING-wot_property_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#WOT` |
| `BINDING-xcp_can_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#XCP` |
| `BINDING-xml_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#XML-1-0` |
| `BINDING-yang_leaf_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#YANG` |
| `BINDING-zenoh_keyexpr_u32` | binding | rights determination, access determination, feasibility determination | `bindings/catalog.json#ZENOH` |
| `TARGET-3GPP-V2X` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#3GPP-V2X` |
| `TARGET-A2A` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#A2A` |
| `TARGET-A2L` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#A2L` |
| `TARGET-AGL` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#AGL` |
| `TARGET-AIDL` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#AIDL` |
| `TARGET-AMQP` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#AMQP` |
| `TARGET-ANDROID-VHAL` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ANDROID-VHAL` |
| `TARGET-ARROW` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ARROW` |
| `TARGET-ASYNCAPI` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ASYNCAPI` |
| `TARGET-AUTOMOTIVE-ETH` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#AUTOMOTIVE-ETH` |
| `TARGET-AUTOSAR-ADAPTIVE` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#AUTOSAR-ADAPTIVE` |
| `TARGET-AUTOSAR-CLASSIC` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#AUTOSAR-CLASSIC` |
| `TARGET-AUTOSAR-FO` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#AUTOSAR-FO` |
| `TARGET-AVRO` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#AVRO` |
| `TARGET-BLE` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#BLE` |
| `TARGET-C-ABI` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#C-ABI` |
| `TARGET-CAN-CLASSIC` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#CAN-CLASSIC` |
| `TARGET-CAN-FD` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#CAN-FD` |
| `TARGET-CAN-XL` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#CAN-XL` |
| `TARGET-CANOPEN` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#CANOPEN` |
| `TARGET-CAPNP` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#CAPNP` |
| `TARGET-CHADEMO` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#CHADEMO` |
| `TARGET-CHINA-LTE-V2X` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#CHINA-LTE-V2X` |
| `TARGET-CLOUDEVENTS` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#CLOUDEVENTS` |
| `TARGET-COAP` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#COAP` |
| `TARGET-CUDA` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#CUDA` |
| `TARGET-DBC` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#DBC` |
| `TARGET-DDS` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#DDS` |
| `TARGET-DLPACK` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#DLPACK` |
| `TARGET-DOIP` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#DOIP` |
| `TARGET-ECLIPSE-AAF` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ECLIPSE-AAF` |
| `TARGET-ETHERCAT` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ETHERCAT` |
| `TARGET-ETHERNET-IP` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ETHERNET-IP` |
| `TARGET-ETSI-ITS` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ETSI-ITS` |
| `TARGET-FLATBUFFERS` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#FLATBUFFERS` |
| `TARGET-FLEXRAY` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#FLEXRAY` |
| `TARGET-FMI` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#FMI` |
| `TARGET-FMS` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#FMS` |
| `TARGET-FRANCA` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#FRANCA` |
| `TARGET-GBT-CHARGING` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#GBT-CHARGING` |
| `TARGET-GRAPHQL` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#GRAPHQL` |
| `TARGET-GRPC` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#GRPC` |
| `TARGET-HDF5` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#HDF5` |
| `TARGET-HTTP-OPENAPI` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#HTTP-OPENAPI` |
| `TARGET-IFEX` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#IFEX` |
| `TARGET-INDIA-AIS140` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#INDIA-AIS140` |
| `TARGET-ISO15118` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ISO15118` |
| `TARGET-ISOBUS` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ISOBUS` |
| `TARGET-J1939` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#J1939` |
| `TARGET-KOREA-TTA-ITS` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#KOREA-TTA-ITS` |
| `TARGET-LIN` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#LIN` |
| `TARGET-LORAWAN` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#LORAWAN` |
| `TARGET-LWM2M` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#LWM2M` |
| `TARGET-MATTER` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#MATTER` |
| `TARGET-MCP` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#MCP` |
| `TARGET-MDF` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#MDF` |
| `TARGET-MODBUS` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#MODBUS` |
| `TARGET-MPI` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#MPI` |
| `TARGET-MQTT` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#MQTT` |
| `TARGET-MSGPACK` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#MSGPACK` |
| `TARGET-OCPP` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OCPP` |
| `TARGET-ODX` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ODX` |
| `TARGET-OEMIF-AFRICA-ECOSYSTEM` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-AFRICA-ECOSYSTEM` |
| `TARGET-OEMIF-CN-PASSENGER-OEM` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-CN-PASSENGER-OEM` |
| `TARGET-OEMIF-COMMERCIAL-VEHICLE` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-COMMERCIAL-VEHICLE` |
| `TARGET-OEMIF-ENGINEERING-TOOLCHAIN` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-ENGINEERING-TOOLCHAIN` |
| `TARGET-OEMIF-EU-PASSENGER-OEM` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-EU-PASSENGER-OEM` |
| `TARGET-OEMIF-GLOBAL-EMERGING-ECOSYSTEM` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-GLOBAL-EMERGING-ECOSYSTEM` |
| `TARGET-OEMIF-IN-PASSENGER-OEM` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-IN-PASSENGER-OEM` |
| `TARGET-OEMIF-JP-PASSENGER-OEM` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-JP-PASSENGER-OEM` |
| `TARGET-OEMIF-KR-PASSENGER-OEM` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-KR-PASSENGER-OEM` |
| `TARGET-OEMIF-LATIN-AMERICA-ECOSYSTEM` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-LATIN-AMERICA-ECOSYSTEM` |
| `TARGET-OEMIF-MIDDLE-EAST-ECOSYSTEM` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-MIDDLE-EAST-ECOSYSTEM` |
| `TARGET-OEMIF-NA-PASSENGER-OEM` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-NA-PASSENGER-OEM` |
| `TARGET-OEMIF-OCEANIA-ECOSYSTEM` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-OCEANIA-ECOSYSTEM` |
| `TARGET-OEMIF-OS-MIDDLEWARE` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-OS-MIDDLEWARE` |
| `TARGET-OEMIF-PACKAGE-INDEX-EVIDENCE` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-PACKAGE-INDEX-EVIDENCE` |
| `TARGET-OEMIF-SILICON-COMPUTING` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-SILICON-COMPUTING` |
| `TARGET-OEMIF-SOUTHEAST-ASIA-ECOSYSTEM` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-SOUTHEAST-ASIA-ECOSYSTEM` |
| `TARGET-OEMIF-TIER1-SUPPLIER` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OEMIF-TIER1-SUPPLIER` |
| `TARGET-OMG-IDL` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OMG-IDL` |
| `TARGET-ONNX` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ONNX` |
| `TARGET-OPCUA` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OPCUA` |
| `TARGET-OPENCL` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OPENCL` |
| `TARGET-OPENSCENARIO` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OPENSCENARIO` |
| `TARGET-OSI` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OSI` |
| `TARGET-OTX` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#OTX` |
| `TARGET-PARQUET` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#PARQUET` |
| `TARGET-PROFINET` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#PROFINET` |
| `TARGET-PROTOBUF` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#PROTOBUF` |
| `TARGET-PTP` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#PTP` |
| `TARGET-QUIC` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#QUIC` |
| `TARGET-REQIF` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#REQIF` |
| `TARGET-RFC-8259` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#RFC-8259` |
| `TARGET-RFC-8949` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#RFC-8949` |
| `TARGET-ROCM` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ROCM` |
| `TARGET-ROS2` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ROS2` |
| `TARGET-RUST-FFI` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#RUST-FFI` |
| `TARGET-SAE-J2735` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#SAE-J2735` |
| `TARGET-SCORE` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#SCORE` |
| `TARGET-SOAFEE` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#SOAFEE` |
| `TARGET-SOVD` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#SOVD` |
| `TARGET-SYCL` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#SYCL` |
| `TARGET-TCP` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#TCP` |
| `TARGET-TSN` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#TSN` |
| `TARGET-UDP` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#UDP` |
| `TARGET-UDS` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#UDS` |
| `TARGET-UPROTOCOL` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#UPROTOCOL` |
| `TARGET-USERVICES` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#USERVICES` |
| `TARGET-VISS` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#VISS` |
| `TARGET-VSS` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#VSS` |
| `TARGET-VULKAN` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#VULKAN` |
| `TARGET-WEBSOCKET` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#WEBSOCKET` |
| `TARGET-WIT-WASI` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#WIT-WASI` |
| `TARGET-WOT` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#WOT` |
| `TARGET-XCP` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#XCP` |
| `TARGET-XML-1-0` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#XML-1-0` |
| `TARGET-YANG` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#YANG` |
| `TARGET-YORIITO` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#YORIITO` |
| `TARGET-ZENOH` | technology_target | rights determination, access determination, feasibility determination | `bindings/catalog.json#ZENOH` |

## Release gates awaiting an owner decision

| Gate | Recorded value | Qualification state |
| --- | --- | --- |
| `GATE-binding_reference_slice_campaign` | LOCAL_PASS | NOT_RUN |
| `GATE-consumer_cutover` | NOT_AUTHORIZED | NOT_RUN |
| `GATE-design_baseline_freeze` | OWNER_DIRECTED_CANDIDATE_FREEZE | NOT_RUN |
| `GATE-external_binding_qualification` | NOT_RUN | NOT_RUN |
| `GATE-global_binding_completion` | BLOCKED | BLOCKED_EXTERNAL |
| `GATE-hardware_and_runtime_qualification` | NOT_RUN | NOT_RUN |
| `GATE-independent_implementations` | NOT_RUN | NOT_RUN |
| `GATE-independent_review` | NOT_RUN | NOT_RUN |
| `GATE-normative_admission` | APPROVED (2026-12-24, `governance/adr/normative-admission-2026-12-24.md`) | NOT_RUN |
| `GATE-owner_design_direction` | RECORDED | NOT_RUN |
| `GATE-production_qualification` | NOT_RUN | NOT_RUN |
| `GATE-release_authorization` | NOT_GRANTED | NOT_RUN |
| `GATE-rights_clearance` | NOT_RECORDED | NOT_RUN |
| `GATE-security_and_trust_qualification` | NOT_RUN | NOT_RUN |
| `GATE-supply_chain_integrity` | NOT_RUN | NOT_RUN |

## Acceptance criteria still open

- `semantics_specified`: 179 not satisfied, 0 not assessed
  179 rows -- see each row's own `acceptance_gate` field.
- `implementation_exists`: 20 not satisfied, 0 not assessed
  20 rows -- see each row's own `acceptance_gate` field.
- `integration_established`: 35 not satisfied, 0 not assessed
  35 rows -- see each row's own `acceptance_gate` field.
- `normal_behavior_verified`: 33 not satisfied, 0 not assessed
  33 rows -- see each row's own `acceptance_gate` field.
- `refusal_behavior_verified`: 23 not satisfied, 0 not assessed
  23 rows -- see each row's own `acceptance_gate` field.
- `dependencies_and_rights_documented`: 193 not satisfied, 0 not assessed
  193 rows -- see each row's own `acceptance_gate` field.
- `documentation_matches_implementation`: 0 not satisfied, 477 not assessed
  477 rows -- see each row's own `acceptance_gate` field.

159 rows state no implementation yet, so the criteria about behaviour are not
applicable to them and their gate reads as a work item rather than a pass.

`documentation_matches_implementation` is the criterion no checker in this repository can
close: mission section 24's second line-by-line independent review is a person reading the
code against the prose. Until that review is recorded the register reports it as not
assessed for every row, and no row is reported ready.

## Evidence ladder position

| Rung | Rows |
| --- | --- |
| STRUCTURALLY_VALIDATED | 0 |
| SEMANTICALLY_VALIDATED | 73 |
| REFERENCE_IMPLEMENTATION_EXECUTED | 106 |
| INDEPENDENT_IMPLEMENTATION_VERIFIED | 0 |
| NATIVE_TARGET_INTEROPERABILITY_VERIFIED | 0 |
| PHYSICAL_HARDWARE_QUALIFIED | 0 |
| INDEPENDENTLY_APPROVED | 0 |
| UNDECLARED | 298 |

0 rows reach the rung an independent implementation provides and 0
reach a native-target interchange. Both rungs belong to parties outside this repository,
which is why they are listed here rather than counted as progress.
