"""Portable wire-profile vocabulary used by the declarative binding catalog."""
from . import GRAMMAR_IDENTITY as PROFILE_VERSION

WIRE_PROFILES = {
    "json_u32": ("data", "RFC 8259"),
    "xml_u32": ("data", "XML 1.0"),
    "cbor_u32": ("data", "RFC 8949"),
    "protobuf_u32": ("data", "Protocol Buffers"),
    "msgpack_u32": ("data", "MessagePack"),
    "can_payload_u32_le": ("data", "Classical CAN payload mapping"),
    "modbus_read_u32": ("read", "Modbus Application Protocol"),
    "http_openapi_u32": ("read", "HTTP and OpenAPI"),
    "cloudevents_u32": ("event", "CloudEvents structured JSON"),
    "tcp_u32_be": ("data", "TCP fixed-octet framing"),
    "udp_u32_be": ("data", "UDP fixed-octet datagram"),
    "websocket_json_u32": ("data", "WebSocket text and JSON"),
    "avro_long_u32": ("data", "Apache Avro binary long"),
    "mqtt_publish_u32": ("event", "MQTT bounded publish mapping"),
    "coap_read_u32": ("read", "CoAP bounded response mapping"),
}

PROFILE_GROUPS = {"WIRE": WIRE_PROFILES}
ALL_PROFILES = {name: "WIRE" for name in WIRE_PROFILES}
GROUP_SIZES = {"WIRE": len(WIRE_PROFILES)}
