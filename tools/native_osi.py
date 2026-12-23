"""ASAM OSI slice: a minimum sensor-view protobuf message round-tripped through the pinned compiler.

This module owns 1 of the 50 native profiles: osi_sensor_view_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from oaif.contract import fail
from tools.native_ceremony import _exchange_slice
from tools.native_evidence import measured


_OSI_TOOLS = "1.86.1"
_OSI_PROTOBUF = "7.37.1"

OSI_MINIMUM_PROTO = (
    'syntax = "proto2";\n'
    "package oaif.osi.minimum;\n"
    "\n"
    "message Timestamp { optional int64 sec = 1; optional uint32 nanosec = 2; }\n"
    "\n"
    "message Header {\n"
    "  optional Timestamp timestamp = 1;\n"
    '  optional string version = 2;\n'
    "  optional int32 revision = 3;\n"
    "}\n"
    "\n"
    "message Identifier { optional string name = 1; optional uint32 value = 2; }\n"
    "\n"
    "message Vector3d { optional double x = 1; optional double y = 2; optional double z = 3; }\n"
    "\n"
    "message MountingPosition { optional Vector3d position = 1; optional Vector3d orientation = 2; }\n"
    "\n"
    "message TrafficParticipantVirtual {\n"
    "  optional Identifier id = 1;\n"
    "  optional Vector3d position = 2;\n"
    "  optional double linear_velocity = 3;\n"
    "  extensions 1000 to 1999;\n"
    "}\n"
    "\n"
    "message LaneBoundary { repeated Vector3d position = 1; }\n"
    "\n"
    "message StationaryObject { optional Identifier id = 1; optional Vector3d position = 2; }\n"
    "\n"
    "message GroundTruth {\n"
    "  optional Header header = 1;\n"
    "  repeated TrafficParticipantVirtual traffic_participant = 2;\n"
    "  extensions 1000 to 1999;\n"
    "}\n"
    "\n"
    "extend GroundTruth { repeated LaneBoundary lane_boundary = 1001; }\n"
    "\n"
    "extend TrafficParticipantVirtual { optional StationaryObject host_reference = 1002; }\n"
    "\n"
    "message Detection {\n"
    "  optional Identifier id = 1;\n"
    "  optional Vector3d position = 2;\n"
    "  optional double range = 3;\n"
    "  oneof classification { uint32 moving_object = 4; string generic_object = 5; }\n"
    "}\n"
    "\n"
    "message SensorView {\n"
    "  optional Header header = 1;\n"
    "  optional Identifier id = 2;\n"
    "  optional MountingPosition mounting_position = 3;\n"
    "  repeated TrafficParticipantVirtual traffic_participant = 4;\n"
    "  optional uint64 cycle_count = 5;\n"
    "  extensions 1000 to 1999;\n"
    "}\n"
    "\n"
    "message SensorData {\n"
    "  optional Header header = 1;\n"
    "  optional uint64 cycle_count = 2;\n"
    "  optional Identifier sensor_id = 3;\n"
    "  repeated Detection detection = 4;\n"
    "  required string sensor_type = 5;\n"
    "  extensions 1000 to 1999;\n"
    "}\n"
)


def _osi_models_pinned():
    """Refuse any compiler or runtime other than the pinned protobuf pair."""
    import importlib.metadata as metadata
    tools = metadata.version("grpcio-tools")
    if tools != _OSI_TOOLS:
        fail("native", f"grpcio-tools {_OSI_TOOLS} is the pinned schema compiler, found {tools}")
    runtime = metadata.version("protobuf")
    if runtime != _OSI_PROTOBUF:
        fail("native", f"protobuf {_OSI_PROTOBUF} is the pinned message runtime, found {runtime}")
    from google.protobuf.internal import api_implementation
    if api_implementation.Type() != "upb":
        fail("native", f"the pinned runtime reports the {api_implementation.Type()} implementation rather than the measured upb one")


def _osi_sensor_view_exchange(n):
    """Carry one observation through the pinned protobuf compiler, message model and JSON and text renderers."""
    import sys
    import tempfile
    from pathlib import Path
    _osi_models_pinned()
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "osi_minimum.proto").write_text(OSI_MINIMUM_PROTO, encoding="utf-8")
        from grpc_tools import protoc
        if protoc.main(["oaif", "-I", str(root), "--python_out=" + str(root),
                        str(root / "osi_minimum.proto")]) != 0:
            fail("native", "the pinned compiler refused the repository-authored simulation-interface description")
        if sorted(p.name for p in root.iterdir()) != ["osi_minimum.proto", "osi_minimum_pb2.py"]:
            fail("native", f"the compiler left {sorted(p.name for p in root.iterdir())} in the working directory rather than the description and one generated module")
        sys.path.insert(0, str(root))
        try:
            import osi_minimum_pb2 as osi
            file = osi.DESCRIPTOR
            if file.package != "oaif.osi.minimum" or file.name != "osi_minimum.proto":
                fail("native", f"the compiled description reports package {file.package!r} and file name {file.name!r} rather than the reviewed ones")
            if sorted(file.message_types_by_name) != ["Detection", "GroundTruth", "Header", "Identifier",
                                                     "LaneBoundary", "MountingPosition", "SensorData",
                                                     "SensorView", "StationaryObject",
                                                     "Timestamp", "TrafficParticipantVirtual", "Vector3d"]:
                fail("native", f"the description compiles to {sorted(file.message_types_by_name)} rather than the twelve reviewed messages")
            if sorted(file.extensions_by_name) != ["host_reference", "lane_boundary"]:
                fail("native", f"the description publishes {sorted(file.extensions_by_name)} rather than the two reviewed extensions")
            if len(file.services_by_name) != 0 or len(file.dependencies) != 0 or len(file.serialized_pb) != 1685:
                fail("native", f"the compiled description carries {len(file.services_by_name)} services, {len(file.dependencies)} imports and {len(file.serialized_pb)} descriptor bytes rather than none, none and sixteen hundred eighty-five")
            if [x.name for x in osi.SensorData.DESCRIPTOR.fields] != ["header", "cycle_count", "sensor_id", "detection", "sensor_type"]:
                fail("native", f"the sensor-data message exposes {[x.name for x in osi.SensorData.DESCRIPTOR.fields]} rather than the reviewed five fields in declaration order")
            if [(x.name, x.number) for x in osi.SensorView.DESCRIPTOR.fields] != [("header", 1), ("id", 2), ("mounting_position", 3), ("traffic_participant", 4), ("cycle_count", 5)]:
                fail("native", f"the sensor view exposes {[(x.name, x.number) for x in osi.SensorView.DESCRIPTOR.fields]} rather than the reviewed numbers")
            cycle = osi.SensorData.DESCRIPTOR.fields_by_name["cycle_count"]
            if (cycle.full_name, cycle.json_name, cycle.number, cycle.type, cycle.cpp_type) != ("oaif.osi.minimum.SensorData.cycle_count", "cycleCount", 2, cycle.TYPE_UINT64, cycle.CPPTYPE_UINT64):
                fail("native", f"the cycle field descriptor reads {(cycle.full_name, cycle.json_name, cycle.number, cycle.type, cycle.cpp_type)} rather than the reviewed sixty-four-bit unsigned number rendered in camel case")
            if (cycle.has_default_value, cycle.default_value, cycle.is_repeated, cycle.is_required, cycle.message_type, cycle.enum_type) != (False, 0, False, False, None, None):
                fail("native", f"the cycle field reports default {(cycle.has_default_value, cycle.default_value)} and repetition {cycle.is_repeated}; a proto2 optional scalar carries no declared default yet answers zero")
            required = osi.SensorData.DESCRIPTOR.fields_by_name["sensor_type"]
            if (required.type, required.is_required, required.has_presence) != (required.TYPE_STRING, True, True):
                fail("native", f"the sensor-type field reads {(required.type, required.is_required, required.has_presence)} rather than a required string with presence")
            if hasattr(required, "label"):
                fail("native", "the pinned descriptor regained a label attribute; the measured runtime dropped it and keeps is_required and is_repeated instead")
            if osi.SensorData.DESCRIPTOR.fields_by_name["detection"].message_type.name != "Detection":
                fail("native", "the detection field no longer names its message type")
            if hasattr(file, "extension_ranges"):
                fail("native", "the pinned file descriptor regained an extension_ranges attribute; the measured runtime publishes the open number blocks only on the message descriptors")
            if [tuple(r) for r in osi.SensorData.DESCRIPTOR.extension_ranges] != [(1000, 2000)]:
                fail("native", f"the sensor-data extension range reads {[tuple(r) for r in osi.SensorData.DESCRIPTOR.extension_ranges]} rather than the reviewed open number block reported with an exclusive upper bound")
            if hasattr(osi.SensorData.DESCRIPTOR.extension_ranges[0], "start"):
                fail("native", "the extension range regained named bounds; the measured runtime yields plain integer pairs")
            if [tuple(r) for r in osi.GroundTruth.DESCRIPTOR.extension_ranges] != [(1000, 2000)]:
                fail("native", f"the ground-truth extension range reads {[tuple(r) for r in osi.GroundTruth.DESCRIPTOR.extension_ranges]}")
            if hasattr(osi.SensorData, "ByteSizeLong") or not hasattr(osi.SensorData(), "ByteSize"):
                fail("native", "the pinned message class no longer offers only the ByteSize helper; the measured runtime removed ByteSizeLong")
            payload = osi.SensorData()
            payload.sensor_type = "oaif.minimum.radar"
            payload.cycle_count = n
            if payload.ByteSize() != len(payload.SerializeToString()):
                fail("native", f"the size helper says {payload.ByteSize()} while the encoding is {len(payload.SerializeToString())} octets long")
            if payload.IsInitialized() is not True or payload.FindInitializationErrors() != []:
                fail("native", "a sensor record with its required field set is not reported as initialised")
            blob = payload.SerializeToString()
            width = 1 + (1 if n >= 128 else 0) + (1 if n >= 16384 else 0) + (1 if n >= 2097152 else 0) + (1 if n >= 268435456 else 0)
            if len(blob) != 1 + width + 2 + 18:
                fail("native", f"the record encodes to {len(blob)} octets rather than one tag, {width} continuation octets, a two-octet string header and eighteen name octets")
            if blob[0] != 16 or blob[1 + width] != 42 or blob[2 + width] != 18 or blob[3 + width:] != b"oaif.minimum.radar":
                fail("native", f"the record is {blob.hex()}; the reviewed layout is tag sixteen for field two, the observation as a base-one-twenty-eight varint, tag forty-two and length eighteen for the sensor type")
            if osi.SensorData.FromString(blob).cycle_count != n:
                fail("native", "the observation does not come back from the encoding the model produced")
            if osi.SensorData.FromString(blob) != payload:
                fail("native", "the dissected record does not compare equal to the record that was encoded")
            bare = osi.SensorData()
            refused = "accepted"
            try:
                refused = f"accepted as {bare.SerializeToString().hex()}"
            except Exception as err:
                refused = f"{type(err).__name__}: {err}"
            if refused != "EncodeError: Message oaif.osi.minimum.SensorData is missing required fields: sensor_type":
                fail("native", f"a record without its required field now reports {refused!r}; the reviewed runtime raises its own error naming the message and the field")
            if bare.FindInitializationErrors() != ["sensor_type"] or bare.IsInitialized() is not False:
                fail("native", f"an empty record reports {(bare.FindInitializationErrors(), bare.IsInitialized())} rather than the missing field and an uninitialised state")
            zeroed = osi.SensorData(sensor_type="x", cycle_count=0)
            if zeroed.SerializeToString() != b"\x10\x00\x2a\x01x":
                fail("native", f"a cycle count set to zero encodes to {zeroed.SerializeToString().hex()}; the reviewed description keeps an explicitly present zero rather than eliding it")
            if not zeroed.HasField("cycle_count"):
                fail("native", "an explicitly zero cycle count lost its presence")
            absent = osi.SensorData()
            if absent.HasField("cycle_count") or absent.cycle_count != 0 or absent.sensor_type != "":
                fail("native", f"an unset field answers {(absent.HasField('cycle_count'), absent.cycle_count, absent.sensor_type)} rather than absence, zero and an empty string")
            if osi.Detection().range != 0.0 or osi.Timestamp().nanosec != 0:
                fail("native", "an unset double or unsigned scalar no longer answers zero")
            wide = osi.SensorData(sensor_type="x", cycle_count=2 ** 64 - 1)
            if len(wide.SerializeToString()) != 1 + 10 + 2 + 1:
                fail("native", f"a full-width unsigned value encodes to {len(wide.SerializeToString())} octets rather than the reviewed eleven plus three")
            over = "accepted"
            try:
                over = f"accepted as {osi.SensorData(sensor_type='x', cycle_count=2 ** 64).cycle_count}"
            except ValueError as err:
                over = f"refused as {err}"
            if over != "refused as Value out of range: 18446744073709551616":
                fail("native", f"a value one past the unsigned ceiling now reports {over!r}")
            negative = "accepted"
            try:
                negative = f"accepted as {osi.Identifier(value=-1).value}"
            except ValueError as err:
                negative = f"refused as {err}"
            if negative != "refused as Value out of range: -1":
                fail("native", f"a negative unsigned value now reports {negative!r}")
            textual = "accepted"
            try:
                textual = f"accepted as {osi.Timestamp(sec='abc').sec!r}"
            except TypeError as err:
                textual = f"refused as {err}"
            if textual != "refused as 'str' object cannot be interpreted as an integer":
                fail("native", f"a string in an integer field now reports {textual!r}")
            unknown_kw = "accepted"
            try:
                unknown_kw = f"accepted as {osi.SensorData(sensor_type='x', nope=1)!r}"
            except ValueError as err:
                unknown_kw = f"refused as {err}"
            if unknown_kw != 'refused as Protocol message SensorData has no "nope" field.':
                fail("native", f"an unknown constructor keyword now reports {unknown_kw!r}")
            ragged = b"\x10" + b"\xff\xff"
            corrupt = "accepted"
            try:
                corrupt = f"accepted as {osi.SensorData.FromString(ragged).cycle_count}"
            except Exception as err:
                corrupt = f"refused as {type(err).__name__}: {err}"
            if corrupt != "refused as DecodeError: Error parsing message with type 'oaif.osi.minimum.SensorData': Wire format was corrupt":
                fail("native", f"a truncated varint now reports {corrupt!r}")
            truncated = osi.SensorData()
            truncated.ParseFromString(b"\x08" + b"\xff\xff\xff\xff\x0f")
            if (truncated.cycle_count, truncated.IsInitialized()) != (0, False):
                fail("native", f"field one, which the record does not declare, parsed to {(truncated.cycle_count, truncated.IsInitialized())}; the reviewed model ignores the stray tag and stays uninitialised")
            host = osi.SensorData(sensor_type="x", cycle_count=n)
            host.MergeFromString(b"\xf0\x07\x2a")
            kept = host.SerializeToString()
            plain = osi.SensorData(sensor_type="x", cycle_count=n).SerializeToString()
            if kept == plain or not kept.endswith(b"\xf0\x07\x2a"):
                fail("native", f"the record with the stray tag pair is {kept.hex()} rather than the reviewed encoding {plain.hex()} carrying the undeclared octets through")
            if host.cycle_count != n:
                fail("native", "carrying an undeclared tag discarded the observation")
            accessor = "accepted"
            try:
                accessor = f"accepted as {bytes(host.UnknownFields()).hex()}"
            except NotImplementedError as err:
                accessor = f"refused as {err}"
            if accessor != "refused as unknown field accessor":
                fail("native", f"the unknown-field accessor now reports {accessor!r}; the measured runtime keeps the octets but refuses to show them")
            if host.DiscardUnknownFields() is not None:
                fail("native", f"discarding the undeclared octets now returns {host.DiscardUnknownFields()!r}")
            if host.SerializeToString() != plain:
                fail("native", f"after the discard the record is {host.SerializeToString().hex()} rather than {plain.hex()}")
            view = osi.SensorView()
            view.id.name = "oaif-sensor"
            view.id.value = 7
            view.cycle_count = n
            view.mounting_position.position.x = 1.5
            view.mounting_position.position.y = float(n)
            first = view.traffic_participant.add()
            first.id.value = 1
            first.position.z = 2.25
            second = view.traffic_participant.add()
            second.id.value = 2
            if len(view.traffic_participant) != 2 or [p.id.value for p in view.traffic_participant] != [1, 2]:
                fail("native", f"the participant list holds {[p.id.value for p in view.traffic_participant]} rather than the two reviewed entries in order")
            if not view.mounting_position.HasField("position") or not view.HasField("mounting_position"):
                fail("native", "a nested position set through a dotted path did not mark its parents present")
            if view.mounting_position.position.y != float(n) or int(view.mounting_position.position.y) != n:
                fail("native", f"the observation did not survive the sixty-four-bit float path ({view.mounting_position.position.y!r})")
            copy = osi.SensorView()
            copy.CopyFrom(view)
            if copy != view or copy.SerializeToString() != view.SerializeToString():
                fail("native", "the copied view neither compares equal nor re-encodes to the same octets")
            copy.ClearField("mounting_position")
            if copy.HasField("mounting_position") or not copy.HasField("id") or copy.cycle_count != n:
                fail("native", f"clearing the mounting position left {copy.HasField('mounting_position')}, {copy.HasField('id')} and {copy.cycle_count}")
            view.traffic_participant.remove(second)
            if len(view.traffic_participant) != 1:
                fail("native", f"removing the last participant left {len(view.traffic_participant)}")
            view.traffic_participant[0].SetInParent()
            assignment = "accepted"
            try:
                view.traffic_participant = [osi.TrafficParticipantVirtual()]
            except AttributeError as err:
                assignment = f"refused as {err}"
            if assignment != 'refused as Assignment not allowed to map, or repeated field "traffic_participant" in protocol message object.':
                fail("native", f"assigning a list to a repeated field now reports {assignment!r}")
            duplicating = osi.SensorData(sensor_type="x", cycle_count=n)
            if duplicating.SerializeToString(deterministic=True) != duplicating.SerializeToString():
                fail("native", "the deterministic flag changed the encoding of a single-scalar record")
            merged = osi.SensorData.FromString(blob)
            merged.MergeFrom(osi.SensorData(sensor_type="y", cycle_count=127))
            if (merged.cycle_count, merged.sensor_type) != (127, "y"):
                fail("native", f"merging a second record produced {(merged.cycle_count, merged.sensor_type)} rather than overwriting both scalars")
            if merged.MergeFromString(b"") != 0 or merged.cycle_count != 127:
                fail("native", "an empty merge no longer reports zero octets consumed and leaves the record alone")
            one = osi.Detection()
            one.range = 12.5
            one.moving_object = 3
            if one.WhichOneof("classification") != "moving_object":
                fail("native", f"the choice reports {one.WhichOneof('classification')}")
            one.generic_object = "g"
            if one.WhichOneof("classification") != "generic_object" or one.HasField("moving_object"):
                fail("native", f"setting the alternative member left {(one.WhichOneof('classification'), one.HasField('moving_object'))} rather than clearing the first")
            if osi.Detection().WhichOneof("classification") is not None:
                fail("native", "an untouched choice reports a member")
            if hasattr(one, "ClearOneof"):
                fail("native", "the message regained a ClearOneof helper that the measured runtime does not publish")
            if [o.name for o in osi.Detection.DESCRIPTOR.oneofs] != ["classification"] or [x.name for x in osi.Detection.DESCRIPTOR.oneofs[0].fields] != ["moving_object", "generic_object"]:
                fail("native", f"the choice group reports {[o.name for o in osi.Detection.DESCRIPTOR.oneofs]} with {[x.name for x in osi.Detection.DESCRIPTOR.oneofs[0].fields]}")
            truth = osi.GroundTruth()
            truth.header.timestamp.sec = 1700000000
            truth.header.timestamp.nanosec = 500
            lane = truth.Extensions[osi.lane_boundary].add()
            lane.position.add().x = 4.5
            if len(truth.Extensions[osi.lane_boundary]) != 1 or truth.Extensions[osi.lane_boundary][0].position[0].x != 4.5:
                fail("native", "the reviewed repeated extension did not accept and hold a boundary")
            read_back = osi.GroundTruth.FromString(truth.SerializeToString())
            if len(read_back.Extensions[osi.lane_boundary]) != 1 or read_back.Extensions[osi.lane_boundary][0].position[0].x != 4.5:
                fail("native", "the extension vanished on the wire; the measured runtime carries it through the declared open number block")
            if (osi.lane_boundary.number, osi.lane_boundary.containing_type.name, osi.lane_boundary.full_name, osi.lane_boundary.is_extension) != (1001, "GroundTruth", "oaif.osi.minimum.lane_boundary", True):
                fail("native", f"the extension handle reads {(osi.lane_boundary.number, osi.lane_boundary.containing_type.name, osi.lane_boundary.full_name, osi.lane_boundary.is_extension)}")
            inner = truth.traffic_participant.add()
            inner.Extensions[osi.host_reference].id.name = "host"
            if osi.GroundTruth.FromString(truth.SerializeToString()).traffic_participant[0].Extensions[osi.host_reference].id.name != "host":
                fail("native", "an extension nested inside a repeated participant did not survive the encoding")
            mismatch = "accepted"
            try:
                osi.SensorData().Extensions[osi.lane_boundary].add()
            except KeyError as err:
                mismatch = f"refused as {err}"
            if mismatch != 'refused as "Extension doesn\'t match (oaif.osi.minimum.SensorData vs oaif.osi.minimum.lane_boundary)"':
                fail("native", f"an extension applied to the wrong message now reports {mismatch!r}")
            from google.protobuf import json_format, text_format
            if json_format.MessageToJson(osi.SensorView()) != "{}":
                fail("native", f"an empty view renders as {json_format.MessageToJson(osi.SensorView())!r}")
            rendered = json_format.MessageToDict(view, preserving_proto_field_name=True)
            if rendered.get("cycle_count") != str(n) or rendered.get("id") != {"name": "oaif-sensor", "value": 7}:
                fail("native", f"the snake-case rendering reports {rendered.get('cycle_count')!r} and {rendered.get('id')!r}; the reviewed renderer writes a sixty-four-bit number as text")
            if json_format.MessageToDict(osi.Timestamp(sec=5, nanosec=7)) != {"sec": "5", "nanosec": 7}:
                fail("native", f"a signed and an unsigned counter render as {json_format.MessageToDict(osi.Timestamp(sec=5, nanosec=7))!r}; the reviewed renderer writes the signed sixty-four-bit value as text and the unsigned thirty-two-bit one as a number")
            canonical = json_format.MessageToJson(payload)
            if canonical != '{\n  "cycleCount": "' + str(n) + '",\n  "sensorType": "oaif.minimum.radar"\n}':
                fail("native", f"the canonical rendering is {canonical!r} rather than the reviewed camel-case names with the sixty-four-bit observation as text")
            if json_format.Parse(canonical, osi.SensorData()) != payload:
                fail("native", "the canonical rendering does not parse back into an equal record")
            ignoring = json_format.Parse('{"nope":1}', osi.SensorView(), ignore_unknown_fields=True)
            if ignoring.SerializeToString() != b"":
                fail("native", "ignoring an unknown member produced content")
            if json_format.Parse('{"cycle_count": 5}', osi.SensorView()).cycle_count != 5:
                fail("native", "the parser no longer accepts the snake-case spelling as well as the camel-case one")
            rejected = "accepted"
            try:
                json_format.Parse('{"nope":1}', osi.SensorView())
            except Exception as err:
                rejected = f"refused as {type(err).__name__}: {err}"
            wanted = ('refused as ParseError: Message type "oaif.osi.minimum.SensorView" has no field named '
                      '"nope" at "SensorView".\n Available Fields(except extensions): '
                      '"[\'header\', \'id\', \'mountingPosition\', \'trafficParticipant\', \'cycleCount\']"')
            if rejected != wanted:
                fail("native", f"an unknown JSON member now reports {rejected!r} rather than {wanted!r}; the reviewed refusal quotes the message and lists the camel-case names")
            as_text = text_format.MessageToString(truth)
            if as_text.splitlines()[:4] != ["header {", "  timestamp {", "    sec: 1700000000", "    nanosec: 500"]:
                fail("native", f"the text rendering opens with {as_text.splitlines()[:4]}")
            if text_format.Parse(as_text, osi.GroundTruth()) != truth:
                fail("native", "the text rendering does not parse back into an equal description")
            if text_format.MessageToString(payload, as_one_line=True) != 'cycle_count: ' + str(n) + ' sensor_type: "oaif.minimum.radar"':
                fail("native", f"the single-line rendering is {text_format.MessageToString(payload, as_one_line=True)!r}")
            refused_text = "accepted"
            try:
                text_format.Parse("not a field: 1\n", osi.SensorView())
            except Exception as err:
                refused_text = f"refused as {type(err).__name__}: {str(err).splitlines()[0]}"
            if refused_text != 'refused as ParseError: 1:1 : Message type "oaif.osi.minimum.SensorView" has no field named "not".':
                fail("native", f"an unknown text member now reports {refused_text!r}; the reviewed refusal quotes the position and the first token")
            signed = osi.Timestamp(sec=-1)
            if len(signed.SerializeToString()) != 11 or osi.Timestamp.FromString(signed.SerializeToString()).sec != -1:
                fail("native", f"a negative second count encodes to {len(signed.SerializeToString())} octets rather than the reviewed eleven")
            ceiling = osi.Timestamp(sec=2 ** 63 - 1)
            if len(ceiling.SerializeToString()) != 10:
                fail("native", f"the signed ceiling encodes to {len(ceiling.SerializeToString())} octets")
            pool = file.pool
            if pool.FindFileByName("osi_minimum.proto").name != "osi_minimum.proto":
                fail("native", "the default pool no longer resolves the compiled description by name")
            lookup = "accepted"
            try:
                pool.FindFileByName("nope.proto")
            except KeyError as err:
                lookup = f"refused as {err}"
            if lookup != "refused as \"Couldn't find file nope.proto\"":
                fail("native", f"an unknown description file now reports {lookup!r}")
            fraction = osi.Vector3d(x=0.1 + 0.2)
            if osi.Vector3d.FromString(fraction.SerializeToString()).x != 0.30000000000000004:
                fail("native", f"a double round trip reports {osi.Vector3d.FromString(fraction.SerializeToString()).x!r}")
            if osi.Vector3d.FromString(osi.Vector3d(x=1.0).SerializeToString()).SerializeToString()[0] != 9:
                fail("native", "a double is no longer written as field one with the sixty-four-bit wire type")
            # What the compiled description and the encoded records report is the observation here: the
            # message and extension counts, the descriptor's own width, the octets the record occupies,
            # how many participants the view carried and the identity that came back from them.
            measured("osi_sensor_view_u32",
                "the sensor view and record the compiled description encoded",n,
                descriptor_messages=len(file.message_types_by_name),
                descriptor_octets=len(file.serialized_pb),
                published_extensions=len(file.extensions_by_name),
                sensor_record_fields=len(osi.SensorData.DESCRIPTOR.fields),
                sensor_view_fields=len(osi.SensorView.DESCRIPTOR.fields),
                cycle_field_number=cycle.number,encoded_record_octets=len(blob),
                varint_continuations=width,encoded_record=blob.hex(),
                view_octets=len(view.SerializeToString()),
                view_participants=len(view.traffic_participant),
                round_tripped_identifier=view.id.name,
                copied_view_kept_cycle=copy.cycle_count==n,
                text_rendering_lines=len(as_text.splitlines()))
        finally:
            sys.path.remove(str(root))
            sys.modules.pop("osi_minimum_pb2", None)


def osi_sensor_view_u32(contract,p,value):
    """Encode, dissect and re-render one observation through the pinned simulation-interface message model."""
    return _exchange_slice(contract,p,value,"osi_sensor_view_u32")
