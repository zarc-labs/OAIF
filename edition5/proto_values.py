"""Same-schema proto2 payload round trips for the hosted reference corpus."""
from pathlib import Path
from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
from google.protobuf.json_format import MessageToDict, ParseDict
from google.protobuf.message import EncodeError

from model import decode, replay, require

FIELD = descriptor_pb2.FieldDescriptorProto


def codec(spec):
    file = descriptor_pb2.FileDescriptorProto(name="payload.proto", syntax="proto2")
    names, wrappers = {}, set()

    def record(fields):
        name = "Record" + str(len(file.message_type))
        message = file.message_type.add(name=name)
        aliases = names[name] = {}
        for index, key in enumerate(sorted(fields), 1):
            item = fields[key]
            alias = "v" + str(index)
            aliases[key] = alias
            repeated = isinstance(item, dict) and "item" in item
            field = message.field.add(name=alias, number=index,
                                      label=FIELD.LABEL_REPEATED if repeated else FIELD.LABEL_REQUIRED)
            if repeated:
                item = item["item"]
            if isinstance(item, dict) and "enum" not in item:
                field.type = FIELD.TYPE_MESSAGE
                field.type_name = "." + record(item["fields"] if "fields" in item else {"array": item})
                if "fields" not in item:
                    wrappers.add(field.type_name[1:])
            else:
                field.type = (FIELD.TYPE_BOOL if item == "flag" else
                              FIELD.TYPE_UINT32 if item == "uint32" else FIELD.TYPE_STRING)
        return name

    root = record({"value": spec})
    pool = descriptor_pool.DescriptorPool()
    pool.Add(file)
    cls = message_factory.GetMessageClass(pool.FindMessageTypeByName(root))

    def convert(data, descriptor, reverse):
        result = {}
        for key, alias in names[descriptor.name].items():
            src, dst = (alias, key) if reverse else (key, alias)
            field = descriptor.fields_by_name[alias]
            repeated = field.is_repeated
            value = data.get(src, []) if repeated and reverse else data[src]

            def child(v):
                if not field.message_type:
                    return v
                nested = names[field.message_type.name]
                if list(nested) == ["array"] and field.message_type.name in wrappers:
                    if reverse:
                        return convert(v, field.message_type, True)["array"]
                    return convert({"array": v}, field.message_type, False)
                return convert(v, field.message_type, reverse)

            result[dst] = [child(v) for v in value] if repeated else child(value)
        return result

    return cls, lambda value: convert({"value": value}, cls.DESCRIPTOR, False), (
        lambda data: convert(data, cls.DESCRIPTOR, True)["value"])


if __name__ == "__main__":
    base = Path(__file__).parent
    bundle = decode((base / "exchange.json").read_text())
    traces = decode((base / "traces.json").read_text())
    module = "org.example.exchange@1.0.0"
    count = 0
    for name, trace in traces.items():
        replay(bundle, module, name, trace)
        for row in trace:
            spec = bundle["modules"][module]["interactions"][name]["transitions"][row["event"]]["payload"]
            cls, encode, restore = codec(spec)
            packed = ParseDict(encode(row["value"]), cls()).SerializeToString(deterministic=True)
            decoded = cls.FromString(packed)
            require(decoded.IsInitialized(), "missing required proto field")
            value = restore(MessageToDict(decoded, preserving_proto_field_name=True))
            require(value == row["value"], "protobuf value mismatch")
            row["value"] = value
            count += 1
        replay(bundle, module, name, trace)
    cls, _, _ = codec("uint32")
    try:
        cls().SerializeToString()
    except EncodeError:
        pass
    else:
        raise ValueError("missing scalar accepted")
    print("Verified protobuf payloads", count)
