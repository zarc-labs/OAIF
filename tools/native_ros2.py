"""ROS 2 slice: one rosbags-defined interface message encoded and dissected as CDR.

This module owns 1 of the 50 native profiles: ros2_cdr_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from oaif.contract import fail
from tools.native_ceremony import _exchange_slice
from tools.native_evidence import measured


_ROS2 = "0.11.11"

_ROS2_OBSERVATION = "oaif/msg/Observation"

_ROS2_DEFINITIONS = {
    "oaif/msg/Leaf": "uint32 data\n",
    "oaif/msg/Nested": "oaif/msg/Leaf leaf\nuint32 data\n",
    "oaif/msg/Padded": "uint8 head\nuint32 data\n",
    "oaif/msg/Tail": "uint32 data\nuint8 tail\n",
    "oaif/msg/Mixed": "uint32 data\nuint8 gap\nuint16 after\n",
    "oaif/msg/Labeled": "uint32 data\nstring label\n",
    "oaif/msg/Vectored": "uint32[] values\nuint32 data\n",
    "oaif/msg/Fixed": "uint32[3] triple\nuint32 data\n",
    "oaif/msg/Bounded": "uint32[<=3] few\nuint32 data\n",
    "oaif/msg/Nothing": "",
    "oaif/msg/Flagged": "uint32 FIXED=7\nuint32 data\n",
    "oaif/msg/Chartered": "char ch\nuint32 data\n",
    "oaif/msg/Octet": "byte bp\nuint32 data\n",
    "oaif/msg/Wide": "wchar ch\nuint32 data\n",
}

_ROS2_WIDTHS = (("int8", -129, 128, 127, "7f000000"), ("uint8", -1, 256, 255, "ff000000"),
                ("int16", -32769, 32768, 32767, "ff7f0000"), ("uint16", -1, 65536, 65535, "ffff0000"),
                ("int32", -2147483649, 2147483648, 2147483647, "ffffff7f"),
                ("uint32", -1, 4294967296, 4294967295, "ffffffff"),
                ("uint64", -1, 18446744073709551616, 18446744073709551615, "ffffffffffffffff"))

_ROS2_LIMITS = {
    "int8": "error: 'b' format requires -128 <= number <= 127",
    "uint8": "error: 'B' format requires 0 <= number <= 255",
    "int16": "error: 'h' format requires -32768 <= number <= 32767",
    "uint16": "error: 'H' format requires 0 <= number <= 65535",
    "int32": "error: 'i' format requires -2147483648 <= number <= 2147483647",
    "uint32": "error: 'I' format requires 0 <= number <= 4294967295",
    "uint64": "error: 'Q' format requires 0 <= number <= 18446744073709551615",
}

_ROS2_STORE_COUNTS = (("EMPTY", 2), ("LATEST", 163), ("ROS1_NOETIC", 164), ("ROS2_DASHING", 141),
                      ("ROS2_ELOQUENT", 141), ("ROS2_FOXY", 147), ("ROS2_GALACTIC", 147),
                      ("ROS2_HUMBLE", 150), ("ROS2_IRON", 159), ("ROS2_JAZZY", 162),
                      ("ROS2_KILTED", 163), ("ROS2_LYRICAL", 171))

_ROS2_TIME_HASH = "RIHS01_b106235e25a4c5ed35098aa0a61a3ee9c9b18d197f398b0e4206cea9acf9c197"

_ROS2_MARKER = bytes([0, 1, 0, 0])
_ROS2_MARKER_BE = bytes([0, 0, 0, 0])


def _rosbags_pinned():
    """Refuse any rosbags other than the pinned ROS 2 interface model."""
    import importlib.metadata as metadata
    found = metadata.version("rosbags")
    if found != _ROS2:
        fail("native", f"rosbags {_ROS2} is the pinned ROS 2 interface model, found {found}")


def _ros2_outcome(action):
    """Record how the pinned model answered: the value it accepted or the refusal it reported."""
    try:
        return f"accepted as {action()!r}"
    except Exception as err:  # noqa: BLE001 - the reported type and text are the observation here
        return f"{type(err).__name__}: {err}"


def _ros2_cdr_exchange(n):
    """Carry one observation through the pinned ROS 2 typestore: definitions, CDR framing, dissection."""
    _rosbags_pinned()
    import numpy as np
    from rosbags.typesys import Stores, get_typestore, get_types_from_msg, get_types_from_idl
    le = n.to_bytes(4, "little")
    big = n.to_bytes(4, "big")
    flipped = int.from_bytes(le, "big")
    store = get_typestore(Stores.LATEST)
    if len(store.types) != 163 or "std_msgs/msg/UInt32" not in store.types:
        fail("native", f"the pinned ROS 2 type store now holds {len(store.types)} interfaces without std_msgs/msg/UInt32, so the reviewed interface set is not the one measured")
    for name in ("builtin_interfaces/msg/Time", "std_msgs/msg/Header", "action_msgs/msg/GoalStatus", "geometry_msgs/msg/Accel"):
        if name not in store.types:
            fail("native", f"the pinned ROS 2 type store no longer holds {name}, so the reviewed time, header, action-status and geometry interfaces are not all present")
    if len(get_typestore(Stores.EMPTY).types) != 2:
        fail("native", f"the pinned empty type store now holds {len(get_typestore(Stores.EMPTY).types)} interfaces rather than the reviewed two")
    counts = tuple((entry.name, len(get_typestore(entry).types)) for entry in Stores)
    if counts != _ROS2_STORE_COUNTS:
        fail("native", f"the pinned per-distribution interface counts now report {counts} rather than the reviewed {_ROS2_STORE_COUNTS}; the reviewed store contents need re-measurement")
    store.register(get_types_from_msg("uint32 data\n", _ROS2_OBSERVATION))
    for name in _ROS2_DEFINITIONS:
        store.register(get_types_from_msg(_ROS2_DEFINITIONS[name], name))
    if len(store.types) != 178:
        fail("native", f"registering the reviewed definitions now yields {len(store.types)} interfaces rather than the reviewed one hundred seventy-eight")
    if store.register(get_types_from_msg("uint32 data\n", _ROS2_OBSERVATION)) is not None:
        fail("native", "re-registering an identical definition no longer returns nothing; the measured store treats it as a silent no-op")
    if len(store.types) != 178:
        fail("native", f"an identical re-registration changed the interface count to {len(store.types)}")
    again = _ros2_outcome(lambda: store.register(get_types_from_msg("uint8 data\n", _ROS2_OBSERVATION)))
    if again != f"TypesysError: Type '{_ROS2_OBSERVATION}' is already present with different definition.":
        fail("native", f"a second definition of one interface name now reports {again} rather than the reviewed refusal, so a stale review could be accepted silently")
    if len(get_typestore(Stores.LATEST).types) != 163 or _ROS2_OBSERVATION in get_typestore(Stores.LATEST).types:
        fail("native", "registering a reviewed interface leaked into a freshly requested type store; the measured stores are independent")
    if _ROS2_OBSERVATION in get_typestore(Stores.ROS2_LYRICAL).types:
        fail("native", "a reviewed interface reached another distribution store; the measured stores are separate")
    bare = get_typestore(Stores.EMPTY)
    bare.register(get_types_from_msg("uint32 data\n", _ROS2_OBSERVATION))
    if bytes(bare.serialize_cdr(bare.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION)) != _ROS2_MARKER + le:
        fail("native", "the empty store no longer encodes the reviewed definition identically to the full one, so the interface set is not what frames the observation")
    names = [list(get_types_from_msg("uint32 data\n", given)) for given in ("std_msgs/UInt32", "x", "oaif/msg")]
    if names != [["std_msgs/msg/UInt32"], ["msg/x"], ["oaif/msg/msg"]]:
        fail("native", f"the pinned parser now normalises interface names to {names} rather than the reviewed ROS 2 three-part form")
    plain = get_types_from_msg("uint32 data\n", "oaif/msg/Plain")["oaif/msg/Plain"]
    commented = get_types_from_msg("# lead\nuint32 data # trail\n", "oaif/msg/Commented")["oaif/msg/Commented"]
    if commented != plain:
        fail("native", f"a commented definition parses to {commented} rather than the reviewed single unsigned thirty-two-bit field {plain}")
    bogus = get_types_from_msg("notatype x\n", "oaif/msg/Bogus")
    if list(bogus) != ["oaif/msg/Bogus"] or "oaif/msg/notatype" not in str(bogus):
        fail("native", f"an unlisted field type now reports {bogus}; the measured parser defers it as a scoped interface name and only the later lookup can fail")
    optional = _ros2_outcome(lambda: get_types_from_msg("uint32? none\nuint32 data\n", "oaif/msg/Optional"))
    if not optional.startswith("TypesysError: Could not parse:"):
        fail("native", f"an optional field now reports {optional}; the measured parser refuses it before any type exists")
    spaced = _ros2_outcome(lambda: get_types_from_msg("uint32 data\n", "bad name"))
    if not spaced.startswith("TypesysError: Could not parse:"):
        fail("native", f"an interface name holding a space is no longer refused by the parser; it reports {spaced}")
    blob = bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION))
    if len(blob) != 8 or blob[:4] != _ROS2_MARKER or blob[4:] != le:
        fail("native", f"the observation encodes to {blob.hex()} rather than eight octets with the little-endian encapsulation marker 0x00010000 first and the observation last")
    wide = bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION, little_endian=False))
    if len(wide) != 8 or wide[:4] != _ROS2_MARKER_BE or wide[4:] != big:
        fail("native", f"the big-endian encoding reports {wide.hex()} rather than the marker 0x00000000 followed by the observation in reverse octet order; the measured model marks the byte order in the second encapsulation octet")
    if int(store.deserialize_cdr(blob, _ROS2_OBSERVATION).data) != n:
        fail("native", "the dissected little-endian buffer does not report the observation")
    if int(store.deserialize_cdr(wide, _ROS2_OBSERVATION).data) != n:
        fail("native", "the dissected big-endian buffer does not report the observation")
    if store.deserialize_cdr(blob, _ROS2_OBSERVATION).__msgtype__ != _ROS2_OBSERVATION:
        fail("native", "the dissected value no longer names the interface it was defined in")
    if type(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION)).__name__ != "memoryview":
        fail("native", f"the encoder now returns a {type(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION)).__name__} rather than the reviewed buffer view")
    if len(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION)) != 8:
        fail("native", "the buffer view no longer spans the whole frame; the measured payload width is that span minus the marker")
    if bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION)) != blob:
        fail("native", "two encodings of one value no longer agree octet for octet")
    if store.get_msgdef(_ROS2_OBSERVATION).size_cdr != 4 or store.get_msgdef(_ROS2_OBSERVATION).size_ros1 != 4:
        fail("native", "the reviewed interface no longer reports a four-octet payload in both encodings; the measured marker is separate from that size")
    if store.deserialize_cdr(blob + b"\x00", _ROS2_OBSERVATION).data != n:
        fail("native", "a buffer with one spare trailing octet no longer dissects to the observation; the measured decoder ignores octets past the definition")
    if store.deserialize_cdr(b"\x00" * 8, _ROS2_OBSERVATION).data != 0:
        fail("native", "an all-zero buffer no longer dissects to zero; the measured model reads the marker 0x00000000 as big-endian and finds nothing")
    reversed_le = store.deserialize_cdr(_ROS2_MARKER_BE + le, _ROS2_OBSERVATION).data
    fourth = store.deserialize_cdr(bytes([0, 1, 0, 1]) + big, _ROS2_OBSERVATION).data
    if reversed_le != flipped or fourth != flipped:
        fail("native", f"the encoder and decoder no longer disagree in the reviewed way: a big-endian marker carrying a little-endian payload reports {reversed_le} and a marker whose fourth octet is one reports {fourth}, both measured as the observation read in the opposite order, so the fourth encapsulation octet is ignored")
    if store.deserialize_cdr(bytes([0, 1, 0, 1]) + le, _ROS2_OBSERVATION).data != n:
        fail("native", "a marker whose fourth octet is one no longer reads a little-endian payload as little-endian")
    for short in (b"", b"\x00", b"\x00\x01\x00"):
        brief = _ros2_outcome(lambda s=short: store.deserialize_cdr(s, _ROS2_OBSERVATION))
        if brief != "SerdeError: Invalid or unsupported CDR encapsulation.":
            fail("native", f"a buffer of {len(short)} octets reports {brief} rather than the reviewed refusal of the encapsulation marker")
    for forged in (_ROS2_MARKER[:1] + b"\x02\x00\x00" + le, b"\x09\x01\x00\x00" + le,
                   b"\x01\x00\x00\x00" + le, b"\xff\xff\x00\x00" + le, b"\x12\x34\x56\x78" + le):
        lying = _ros2_outcome(lambda f=forged: store.deserialize_cdr(f, _ROS2_OBSERVATION))
        if lying != "SerdeError: Invalid or unsupported CDR encapsulation.":
            fail("native", f"the forged encapsulation {forged[:4].hex()} reports {lying} rather than the reviewed refusal")
    for cut, size in ((4, 0), (5, 1), (7, 3)):
        text = (f"SerdeError: Could not deserialize '{_ROS2_OBSERVATION}': unpack_from requires a buffer of at least "
                f"4 bytes for unpacking 4 bytes at offset 0 (actual buffer size is {size})")
        truncated = _ros2_outcome(lambda c=cut: store.deserialize_cdr(blob[:c], _ROS2_OBSERVATION))
        if truncated != text:
            fail("native", f"a payload truncated to {cut} octets reports {truncated} rather than the reviewed buffer-size refusal")
    mapping = _ros2_outcome(lambda: store.serialize_cdr({"data": n}, _ROS2_OBSERVATION))
    if mapping != "AttributeError: 'dict' object has no attribute 'data'":
        fail("native", f"a plain mapping in place of the generated class reports {mapping}; the measured encoder only touches the field name, so it never validates the object type")
    stranger = _ros2_outcome(lambda: store.serialize_cdr(object(), _ROS2_OBSERVATION))
    if stranger != "AttributeError: 'object' object has no attribute 'data'":
        fail("native", f"an unrelated object reports {stranger} rather than the reviewed attribute error on the field")
    for label, action in (("serialising", lambda: store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), "oaif/msg/Nope")),
                          ("dissecting", lambda: store.deserialize_cdr(blob, "oaif/msg/Nope")),
                          ("hashing", lambda: store.hash_rihs01("oaif/msg/Nope"))):
        absent = _ros2_outcome(action)
        if absent != "KeyError: 'oaif/msg/Nope'":
            fail("native", f"{label} an interface the store does not hold now reports {absent} rather than the reviewed lookup failure")
    extra = _ros2_outcome(lambda: store.types[_ROS2_OBSERVATION](data=n, extra=1))
    if extra != f"TypeError: oaif__msg__Observation.__init__() got an unexpected keyword argument 'extra'":
        fail("native", f"a field the definition does not declare now reports {extra}; the generated class no longer refuses it")
    text_value = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data="x"), _ROS2_OBSERVATION)))
    if text_value != "error: required argument is not an integer":
        fail("native", f"a text value in the observation field reports {text_value} rather than the reviewed format refusal")
    real = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=1.5), _ROS2_OBSERVATION)))
    if real != "error: required argument is not an integer":
        fail("native", f"a real value in the observation field reports {real} rather than the reviewed format refusal")
    for bad in (-1, 4294967296):
        outside = _ros2_outcome(lambda v=bad: bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=v), _ROS2_OBSERVATION)))
        if outside != "error: 'I' format requires 0 <= number <= 4294967295":
            fail("native", f"the observation field no longer bounds {bad} to the unsigned thirty-two-bit range; it reports {outside}")
    if bytes(store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=np.uint32(n)), _ROS2_OBSERVATION)) != blob:
        fail("native", "an unsigned thirty-two-bit array scalar no longer encodes as the same buffer; the measured model accepts it in place of a plain integer")
    if store.types[_ROS2_OBSERVATION](data=n) != store.types[_ROS2_OBSERVATION](data=n):
        fail("native", "two generated values carrying the same observation are no longer equal; the reviewed round trips compare them")
    positional = _ros2_outcome(lambda: store.serialize_cdr(store.types[_ROS2_OBSERVATION](data=n), _ROS2_OBSERVATION, True))
    if positional != "TypeError: Typestore.serialize_cdr() takes 3 positional arguments but 4 were given":
        fail("native", f"the encoder now accepts a positional byte order and reports {positional}; the measured signature keeps it keyword-only")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Padded"](head=1, data=n), "oaif/msg/Padded")) != _ROS2_MARKER + b"\x01\x00\x00\x00" + le:
        fail("native", f"an eight-bit field ahead of the observation no longer forces three reserved octets of alignment; the buffer is {bytes(store.serialize_cdr(store.types['oaif/msg/Padded'](head=1, data=n), 'oaif/msg/Padded')).hex()}")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Tail"](data=n, tail=1), "oaif/msg/Tail")) != _ROS2_MARKER + le + b"\x01":
        fail("native", "an observation ahead of an eight-bit field is no longer nine octets; the measured model adds no trailing alignment octet")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Mixed"](data=n, gap=1, after=2), "oaif/msg/Mixed")) != _ROS2_MARKER + le + b"\x01\x00\x02\x00":
        fail("native", f"the sixteen-bit field behind an eight-bit gap no longer sits after one reserved octet; the buffer is {bytes(store.serialize_cdr(store.types['oaif/msg/Mixed'](data=n, gap=1, after=2), 'oaif/msg/Mixed')).hex()}")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Mixed"](data=n, gap=1, after=2), "oaif/msg/Mixed", little_endian=False)) != _ROS2_MARKER_BE + big + b"\x01\x00\x00\x02":
        fail("native", "the big-endian layout no longer reverses only the multi-octet fields; the measured model leaves the reserved octet in place")
    if [store.get_msgdef(x).size_cdr for x in ("oaif/msg/Tail", "oaif/msg/Padded", "oaif/msg/Mixed")] != [5, 0, 0]:
        fail("native", "the reviewed fixed-size reports changed: the measured model gives five octets to the trailing eight-bit case and zero, meaning no fixed size, to the two aligned cases")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Labeled"](data=n, label="count"), "oaif/msg/Labeled")) != _ROS2_MARKER + le + (6).to_bytes(4, "little") + b"count\x00":
        fail("native", f"a five-character label no longer encodes as six octets including the terminator; the buffer is {bytes(store.serialize_cdr(store.types['oaif/msg/Labeled'](data=n, label='count'), 'oaif/msg/Labeled')).hex()}")
    if len(bytes(store.serialize_cdr(store.types["oaif/msg/Labeled"](data=n, label=""), "oaif/msg/Labeled"))) != 13:
        fail("native", "an empty label no longer costs a four-octet length and the terminator octet alone; the measured model adds no trailing alignment")
    accent = bytes(store.serialize_cdr(store.types["oaif/msg/Labeled"](data=n, label="é"), "oaif/msg/Labeled"))
    if accent != _ROS2_MARKER + le + (3).to_bytes(4, "little") + b"\xc3\xa9\x00" or len(accent) != 15:
        fail("native", f"a two-octet non-ascii character no longer encodes in utf-8 with its terminator and no trailing pad; the buffer is {accent.hex()} of {len(accent)} octets")
    nul = bytes(store.serialize_cdr(store.types["oaif/msg/Labeled"](data=n, label="a\x00b"), "oaif/msg/Labeled"))
    if store.deserialize_cdr(nul, "oaif/msg/Labeled").label != "a\x00b":
        fail("native", f"an embedded terminator no longer survives the round trip; the dissected label is {store.deserialize_cdr(nul, 'oaif/msg/Labeled').label!r}")
    if store.get_msgdef("oaif/msg/Labeled").size_cdr != 0:
        fail("native", "a string-bearing interface is now reported as fixed-size; the measured model gives it no fixed size")
    seq = bytes(store.serialize_cdr(store.types["oaif/msg/Vectored"](values=np.array([n, 1, 2], dtype=np.uint32), data=n), "oaif/msg/Vectored"))
    if seq != _ROS2_MARKER + (3).to_bytes(4, "little") + le + (1).to_bytes(4, "little") + (2).to_bytes(4, "little") + le:
        fail("native", f"a three-element sequence no longer prefixes its element count; the buffer is {seq.hex()}")
    if len(bytes(store.serialize_cdr(store.types["oaif/msg/Vectored"](values=np.array([], dtype=np.uint32), data=n), "oaif/msg/Vectored"))) != 12:
        fail("native", "an empty sequence no longer costs its four-octet count before the observation")
    dissected = store.deserialize_cdr(seq, "oaif/msg/Vectored")
    if list(dissected.values) != [n, 1, 2] or int(dissected.data) != n:
        fail("native", "the dissected sequence does not report the observation in its first element and in its field")
    if type(dissected.values).__name__ != "ndarray":
        fail("native", f"the dissected sequence is now a {type(dissected.values).__name__}; the measured decoder hands back an array of the declared width")
    wide_element = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types["oaif/msg/Vectored"](values=np.array([n], dtype=np.int64), data=n), "oaif/msg/Vectored")))
    if wide_element != "ValueError: memoryview assignment: lvalue and rvalue have different structures":
        fail("native", f"a sixty-four-bit sequence element now reports {wide_element} rather than the reviewed structure mismatch")
    wrong_width = bytes(store.serialize_cdr(store.types["oaif/msg/Vectored"](values=np.array([1.5], dtype=np.float32), data=n), "oaif/msg/Vectored"))
    if wrong_width != _ROS2_MARKER + (1).to_bytes(4, "little") + b"\x00\x00\xc0\x3f" + le:
        fail("native", f"a thirty-two-bit float in an unsigned thirty-two-bit sequence is no longer copied bit for bit; the buffer is {wrong_width.hex()} and the measured model neither converts the value nor refuses it")
    for shape in ([n, 1], (n,)):
        refused = _ros2_outcome(lambda g=shape: bytes(store.serialize_cdr(store.types["oaif/msg/Vectored"](values=g, data=n), "oaif/msg/Vectored")))
        if refused != f"AttributeError: '{type(shape).__name__}' object has no attribute 'view'":
            fail("native", f"a plain {type(shape).__name__} in a sequence field now reports {refused}; the measured encoder only accepts an object that can expose a buffer view")
    arr = bytes(store.serialize_cdr(store.types["oaif/msg/Fixed"](triple=np.array([1, 2, 3], dtype=np.uint32), data=n), "oaif/msg/Fixed"))
    if arr != _ROS2_MARKER + (1).to_bytes(4, "little") + (2).to_bytes(4, "little") + (3).to_bytes(4, "little") + le or len(arr) != 20:
        fail("native", f"a three-element fixed array no longer encodes without a length prefix; the buffer is {arr.hex()} of {len(arr)} octets")
    if store.get_msgdef("oaif/msg/Fixed").size_cdr != 16:
        fail("native", f"the fixed-array interface no longer reports a sixteen-octet payload; it reports {store.get_msgdef('oaif/msg/Fixed').size_cdr}")
    for wrong, count in ((np.array([1], dtype=np.uint32), "one"), (np.array([1, 2, 3, 4], dtype=np.uint32), "four")):
        misaligned = _ros2_outcome(lambda w=wrong: bytes(store.serialize_cdr(store.types["oaif/msg/Fixed"](triple=w, data=n), "oaif/msg/Fixed")))
        if misaligned != "SerdeError: Unexpected array length":
            fail("native", f"a fixed array given {count} elements reports {misaligned} rather than the reviewed refusal")
    bounded = bytes(store.serialize_cdr(store.types["oaif/msg/Bounded"](few=np.array([1, 2, 3, 4], dtype=np.uint32), data=n), "oaif/msg/Bounded"))
    if len(bounded) != 28 or bounded[4:8] != (4).to_bytes(4, "little"):
        fail("native", f"a sequence declared with an upper bound of three now encodes {bounded.hex()}; the measured model keeps accepting four elements, so the bound is documentary only")
    if store.get_msgdef("oaif/msg/Bounded").size_cdr != 0:
        fail("native", "a bounded sequence is now reported as fixed-size; the measured model gives it no fixed size")
    if store.fielddefs["oaif/msg/Bounded"][1][0][1][1][1] != 3:
        fail("native", f"the declared bound is no longer kept in the field description; it reports {store.fielddefs['oaif/msg/Bounded'][1][0][1][1][1]}")
    empty_blob = bytes(store.serialize_cdr(store.types["oaif/msg/Nothing"](), "oaif/msg/Nothing"))
    if empty_blob != _ROS2_MARKER + b"\x00" or store.get_msgdef("oaif/msg/Nothing").size_cdr != 1:
        fail("native", f"an interface with no declared field no longer encodes to five octets with one filler payload octet; it reports {empty_blob.hex()} with size {store.get_msgdef('oaif/msg/Nothing').size_cdr}")
    if "structure_needs_at_least_one_member" not in repr(store.deserialize_cdr(empty_blob, "oaif/msg/Nothing")):
        fail("native", "the generated class for a fieldless interface no longer carries the reviewed filler member that keeps the encoding non-empty")
    alone = _ros2_outcome(lambda: store.deserialize_cdr(_ROS2_MARKER, "oaif/msg/Nothing"))
    if alone != ("SerdeError: Could not deserialize 'oaif/msg/Nothing': unpack_from requires a buffer of at least 1 bytes "
                 "for unpacking 1 bytes at offset 0 (actual buffer size is 0)"):
        fail("native", f"the marker alone for a fieldless interface now reports {alone} rather than the reviewed refusal of the missing filler octet")
    const = bytes(store.serialize_cdr(store.types["oaif/msg/Flagged"](data=n), "oaif/msg/Flagged"))
    if const != blob or getattr(store.types["oaif/msg/Flagged"], "FIXED", None) != 7:
        fail("native", f"a declared constant is no longer kept off the wire; the buffer is {const.hex()} and the attribute reports {getattr(store.types['oaif/msg/Flagged'], 'FIXED', None)!r}")
    if "FIXED" not in list(store.types["oaif/msg/Flagged"].__dataclass_fields__):
        fail("native", "the generated class no longer exposes the constant as a class member")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Chartered"](ch=65, data=n), "oaif/msg/Chartered")) != _ROS2_MARKER + b"A\x00\x00\x00" + le:
        fail("native", "a character given as a code point no longer occupies one payload octet followed by three reserved ones")
    chared = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types["oaif/msg/Chartered"](ch="A", data=n), "oaif/msg/Chartered")))
    if chared != "error: required argument is not an integer":
        fail("native", f"a one-character text in a character field now reports {chared}; the measured encoder wants a code point, not a string")
    if bytes(store.serialize_cdr(store.types["oaif/msg/Octet"](bp=-1, data=n), "oaif/msg/Octet")) != _ROS2_MARKER + b"\xff\x00\x00\x00" + le:
        fail("native", "an eight-bit field given minus one no longer encodes as the single octet 0xff")
    top = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types["oaif/msg/Octet"](bp=255, data=n), "oaif/msg/Octet")))
    if top != "error: 'b' format requires -128 <= number <= 127":
        fail("native", f"the unsigned eight-bit maximum now reports {top}; the measured model encodes the ROS 2 byte type with a signed format code, so the top half of its range is unreachable")
    wid = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types["oaif/msg/Wide"](ch="A", data=n), "oaif/msg/Wide")))
    if wid != "KeyError: 'oaif/msg/wchar'":
        fail("native", f"a wide character now reports {wid}; the measured parser scopes it as an interface type name the store does not hold, so it cannot be encoded at all")
    if store.fielddefs["oaif/msg/Wide"][1][0][1][1] != "oaif/msg/wchar":
        fail("native", f"the wide character no longer becomes the scoped name oaif/msg/wchar in the field description; it reports {store.fielddefs['oaif/msg/Wide'][1][0][1][1]}")
    for width, low, high, top_value, top_hex in _ROS2_WIDTHS:
        name = f"oaif/msg/Width_{width}"
        store.register(get_types_from_msg(f"{width} x\nuint32 data\n", name))
        for bad in (low, high):
            outside = _ros2_outcome(lambda k=name, v=bad: bytes(store.serialize_cdr(store.types[k](x=v, data=n), k)))
            if outside != _ROS2_LIMITS[width]:
                fail("native", f"{width} no longer bounds {bad} with the reviewed format refusal; it reports {outside}")
        if bytes(store.serialize_cdr(store.types[name](x=top_value, data=n), name)) != _ROS2_MARKER + bytes.fromhex(top_hex) + le:
            fail("native", f"{width} at its maximum no longer occupies its reviewed payload width inside the aligned buffer")
    nested = bytes(store.serialize_cdr(store.types["oaif/msg/Nested"](leaf=store.types["oaif/msg/Leaf"](data=n), data=n), "oaif/msg/Nested"))
    if nested != _ROS2_MARKER + le + le:
        fail("native", f"a nested interface no longer carries the observation twice inline without a length or a second marker; the buffer is {nested.hex()}")
    if store.deserialize_cdr(nested, "oaif/msg/Nested").leaf.data != n:
        fail("native", "the dissected nested value does not report the observation in its member")
    member = _ros2_outcome(lambda: bytes(store.serialize_cdr(store.types["oaif/msg/Nested"](leaf=n, data=n), "oaif/msg/Nested")))
    if member != "AttributeError: 'int' object has no attribute 'data'":
        fail("native", f"an integer in place of the member interface now reports {member}; the measured encoder only touches the member's field")
    if store.hash_rihs01(_ROS2_OBSERVATION) != "RIHS01_39b8ec9afa19b57de7098da6aa827ff83bef31fc86f24fa81e966ba0b27dcfce":
        fail("native", f"the reviewed type hash for the observation interface is now {store.hash_rihs01(_ROS2_OBSERVATION)}, so the definition text or the hashing rule changed and every recorded hash needs re-measurement")
    if store.hash_rihs01("oaif/msg/Leaf") == store.hash_rihs01(_ROS2_OBSERVATION):
        fail("native", "two identically defined interfaces with different names now share one hash; the measured hash covers the interface name")
    time_hash = store.hash_rihs01("builtin_interfaces/msg/Time")
    if time_hash[:7] != "RIHS01_" or len(time_hash) != 71:
        fail("native", f"the reviewed hash is no longer the RIHS01 prefix with sixty-four hexadecimal characters; it reports {time_hash!r} of {len(time_hash)}")
    if [get_typestore(getattr(Stores, s)).hash_rihs01("builtin_interfaces/msg/Time") for s in ("ROS2_DASHING", "ROS2_HUMBLE", "ROS2_LYRICAL")] != [_ROS2_TIME_HASH] * 3:
        fail("native", "the time interface no longer hashes identically across the reviewed distributions, so its definition text changed in one of them")
    goal = store.hash_rihs01("action_msgs/msg/GoalStatus")
    if goal != "RIHS01_32f4cfd717735d17657e1178f24431c1ce996c878c515230f6c5b3476819dbb9" or [f[0] for f in store.fielddefs["action_msgs/msg/GoalStatus"][1]] != ["goal_info", "status"]:
        fail("native", f"the reviewed action-status interface now reports {goal} and {[f[0] for f in store.fielddefs['action_msgs/msg/GoalStatus'][1]]}, so the action type the observation was compared against is not the measured one")
    if store.get_msgdef("action_msgs/msg/GoalStatus").size_cdr != 0:
        fail("native", "the action-status interface is now reported as fixed-size; the measured model gives it no fixed size")
    if [f[0] for f in store.fielddefs["builtin_interfaces/msg/Time"][1]] != ["sec", "nanosec"] or store.get_msgdef("builtin_interfaces/msg/Time").size_cdr != 8:
        fail("native", "the reviewed time interface no longer holds seconds and nanoseconds in eight payload octets")
    if [f[0] for f in store.fielddefs["std_msgs/msg/Header"][1]] != ["stamp", "frame_id"]:
        fail("native", f"the reviewed header now declares {[f[0] for f in store.fielddefs['std_msgs/msg/Header'][1]]}; the measured ROS 2 header has no sequence member")
    seq_member = _ros2_outcome(lambda: store.types["std_msgs/msg/Header"](seq=1))
    if seq_member != "TypeError: std_msgs__msg__Header.__init__() got an unexpected keyword argument 'seq'":
        fail("native", f"a sequence member in the header now reports {seq_member}; the measured class refuses the ROS 1 shape")
    stamped = store.types["builtin_interfaces/msg/Time"](sec=0, nanosec=n)
    header = bytes(store.serialize_cdr(store.types["std_msgs/msg/Header"](stamp=stamped, frame_id="count"), "std_msgs/msg/Header"))
    if len(header) != 22 or header[8:12] != le:
        fail("native", f"the observation in a real ROS 2 header timestamp no longer sits at payload octets eight to twelve of a twenty-two octet buffer; it is {header.hex()} of {len(header)}")
    if store.deserialize_cdr(header, "std_msgs/msg/Header").stamp.nanosec != n:
        fail("native", "the dissected header timestamp does not report the observation")
    over = _ros2_outcome(lambda: bytes(store.serialize_cdr(
        store.types["builtin_interfaces/msg/Time"](sec=2147483648, nanosec=0), "builtin_interfaces/msg/Time")))
    if over != "error: 'i' format requires -2147483648 <= number <= 2147483647":
        fail("native", f"a stamp beyond the signed thirty-two-bit second range now reports {over}; the measured ROS 2 timestamp keeps signed seconds, so an unsigned observation belongs in its nanosecond member")
    if bytes(store.cdr_to_ros1(blob, _ROS2_OBSERVATION)) != le:
        fail("native", "the encapsulation-stripping conversion no longer returns the payload alone")
    if bytes(store.ros1_to_cdr(le, _ROS2_OBSERVATION)) != blob:
        fail("native", "the conversion back no longer restores the reviewed encapsulation marker")
    direct = _ros2_outcome(lambda: bytes(store.cdr_to_ros1(wide, _ROS2_OBSERVATION)))
    if direct != "SerdeError: Direct CDR conversion requires little-endian CDR encapsulation.":
        fail("native", f"a big-endian buffer now reports {direct} rather than the reviewed refusal of the direct conversion")
    brief_conversion = _ros2_outcome(lambda: bytes(store.cdr_to_ros1(b"\x00\x00", _ROS2_OBSERVATION)))
    if brief_conversion != "SerdeError: Direct CDR conversion requires little-endian CDR encapsulation.":
        fail("native", f"a two-octet buffer now reports {brief_conversion}; the measured converter inspects the marker before the length, so a short buffer is described by its byte order")
    label = bytes(store.serialize_cdr(store.types["oaif/msg/Labeled"](data=n, label="count"), "oaif/msg/Labeled"))
    if bytes(store.cdr_to_ros1(label, "oaif/msg/Labeled")) != le + (5).to_bytes(4, "little") + b"count":
        fail("native", f"the converted string no longer drops the terminator from its length; it reports {bytes(store.cdr_to_ros1(label, 'oaif/msg/Labeled')).hex()}")
    if store.max_sequence_length != 4294967295 or store.max_ros1_zero_size_elements != 65536:
        fail("native", f"the reviewed element limits are now {store.max_sequence_length} and {store.max_ros1_zero_size_elements}; the sequence prefix is unsigned thirty-two-bit and the fieldless-message limit is a separate constant")
    defined = store.gendefhash(_ROS2_OBSERVATION, 2)
    if defined != ("uint32 data\n", "304a39449588c7f8ce2df6e8001c5fce"):
        fail("native", f"the regenerated definition and its digest now report {defined}; the measured round trip yields the reviewed text and the classic digest")
    if [store.gendefhash(_ROS2_OBSERVATION, v) for v in (1, 2, 3)] != [defined] * 3:
        fail("native", "the regenerated definition now depends on the requested ROS version; the measured model ignores the argument for this interface")
    if store.generate_msgdef("oaif/msg/Padded", 2) != ("uint8 head\nuint32 data\n", "080a98905f1f779913a2cc5743be81ad"):
        fail("native", f"the padded interface regenerates to {store.generate_msgdef('oaif/msg/Padded', 2)} rather than the reviewed text and digest")
    idl = get_types_from_idl("module oaif {\n struct Observation {\n unsigned long data;\n };\n};\n")
    if list(idl) != ["oaif/Observation"] or "unsigned long" in str(idl):
        fail("native", f"the pinned IDL reader now reports {idl}; the measured model maps unsigned long onto the thirty-two-bit unsigned base type")
    if idl["oaif/Observation"][1][0][1][1][0] != "uint32":
        fail("native", f"the IDL field no longer resolves to uint32; it reports {idl['oaif/Observation'][1][0][1]}")
    store.register(idl)
    if bytes(store.serialize_cdr(store.types["oaif/Observation"](data=n), "oaif/Observation")) != blob:
        fail("native", f"the interface parsed from IDL now encodes to {bytes(store.serialize_cdr(store.types['oaif/Observation'](data=n), 'oaif/Observation')).hex()} rather than the same buffer as the interface parsed from the message definition; the measured models agree")
    if store.hash_rihs01("oaif/Observation") != "RIHS01_3a27516a7fd62ab03af1af033f92f221fb64a183125c4f78f422c9355ae9d857":
        fail("native", f"the IDL-defined interface now hashes to {store.hash_rihs01('oaif/Observation')}; the reviewed value differs from the message-definition form of the same structure, so the name is part of the hash")
    if list(get_types_from_idl("struct T {\n unsigned long data;\n};\n")) != ["T"]:
        fail("native", "an IDL struct with no enclosing module no longer resolves to the bare name the measured parser reports")
    lonely = _ros2_outcome(lambda: get_types_from_idl("module oaif;\n"))
    if not lonely.startswith("TypesysError: Could not parse:"):
        fail("native", f"a module declaration with no body now reports {lonely}; the measured parser refuses it")
    # The store's own interface counts, the encapsulation marker it wrote, the frames it produced under
    # each byte order, the definition text and digest it regenerates and the names it normalised are the
    # readings that carried the observation; the payload is only the last four octets of one frame.
    measured("ros2_cdr_u32","the CDR frame the pinned typestore encoded for the review interface",n,
        interfaces_after_registration=len(store.types),empty_store_interfaces=len(bare.types),
        distribution_counts=len(counts),encapsulation_marker=_ROS2_MARKER.hex(),
        encapsulated_frame=blob.hex(),big_endian_frame=wide.hex(),frame_octets=len(blob),
        labelled_frame=label.hex(),normalised_names=",".join("/".join(x) for x in names),
        regenerated_definition=defined[0],regenerated_digest=defined[1],
        idl_interfaces=",".join(idl),maximum_sequence_length=store.max_sequence_length)


def ros2_cdr_u32(contract,p,value):
    """Encode and dissect one observation with the pinned ROS 2 typestore and its CDR framing."""
    return _exchange_slice(contract,p,value,"ros2_cdr_u32")
