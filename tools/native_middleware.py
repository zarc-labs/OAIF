"""Middleware slices: a Zenoh key expression, an OPC UA variable, an AMQP 1.0 message, a SOME/IP message.

This module owns 4 of the 50 native profiles: zenoh_keyexpr_u32, opcua_variable_u32, amqp1_message_u32, someip_message_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from oaif.contract import fail
from oaif.wire import checked_value
from tools.native_ceremony import _dissected_as_message, _exchange_slice, _loopback_port, _result, _scapy_pinned, check_plan
from tools.native_evidence import blocked, measured


def zenoh_keyexpr_u32(contract,p,value):
    """One put through a real Zenoh session on the local host, taken by a subscriber."""
    import time
    p=check_plan(contract,p,"zenoh_keyexpr_u32");n=checked_value(contract,p,value)
    import struct
    import zenoh
    # One port for both directions, still probed. The pinned eclipse-zenoh 1.10.2 opens the listener
    # inside ``zenoh.open`` and reports no bound endpoint anywhere -- ``Session.info`` answers with the
    # session and router identifiers, the peers, the links and the transports, never with an address --
    # and it takes no socket, so neither of the shapes the other loopback legs use is available here.
    # What a stolen number costs was measured rather than assumed: with a foreign listener on it the
    # open is refused outright, and with a listener that set SO_REUSEADDR the session opens, the sample
    # is still delivered, and the session reports no link and no transport, so no exchange crosses the
    # endpoint the probe named. Either way the leg fails closed or is unaffected; it cannot pass on a
    # port it lost, and it cannot confirm the port it holds.
    port=_loopback_port()
    config=zenoh.Config()
    config.insert_json5("connect/endpoints",'["tcp/127.0.0.1:%d"]'%port)
    config.insert_json5("listen/endpoints",'["tcp/127.0.0.1:%d"]'%port)
    config.insert_json5("scouting/multicast/enabled","false")
    session=zenoh.open(config)
    received=[]
    octets=[]
    key="oaif/review/"+p["contract"]["sha256"]+"/"+p["member"]
    # The callback keeps the octet count the sample carried as well as the decoded integer: the
    # subscriber's own reading of how many bytes arrived is the delivery evidence, and the integer
    # alone is what the slice was handed.
    def take(sample):
        body=bytes(sample.payload)
        octets.append(len(body))
        received.append(int.from_bytes(body,"little"))
    try:
        subscriber=session.declare_subscriber(key,take)
        publisher=session.declare_publisher(key)
        try:
            carried=struct.pack("<I",n)
            publisher.put(carried)
            deadline=time.time()+10
            while not received and time.time()<deadline:time.sleep(0.02)
        finally:
            publisher.undeclare();subscriber.undeclare()
    finally:
        session.close()
    if len(received)!=1:
        blocked("zenoh_keyexpr_u32","the publication this session's own subscriber was to take",
            "one sample delivered on the key expression",
            "the subscriber took %d samples before the deadline"%len(received))
        fail("native","Zenoh delivery did not complete exactly once")
    measured("zenoh_keyexpr_u32","the payload octets a local Zenoh subscriber took from its own publisher",
        received[0],samples_delivered=len(received),delivered_octets=octets[0],
        published_octets=len(carried),probed_endpoint_port=port)
    if received[0]!=n:fail("native","Zenoh sample differs from the observation")
    return _result(contract,p,received[0])

def opcua_variable_u32(contract,p,value):
    """Read and write one UA variable through a real opc.tcp stack on loopback."""
    p=check_plan(contract,p,"opcua_variable_u32");n=checked_value(contract,p,value)
    import asyncio
    from asyncua import Client,Server
    async def exchange():
        server=Server();await server.init()
        # Ask the pinned stack for the port instead of probing one: asyncua's started server keeps the
        # binary transport it opened as the public ``bserver`` attribute, and that transport replaces
        # the zero with the number its own sockets carry, so the URL the client dials is read from the
        # listener rather than from a probe this leg released before the bind.
        server.set_endpoint("opc.tcp://127.0.0.1:0");server.set_server_name("OAIF synthetic review")
        index=await server.register_namespace("urn:oaif:review")
        object_node=await server.nodes.objects.add_object(index,"Observation")
        local=await object_node.add_variable(index,"count",0)
        await local.set_writable()
        async with server:
            listener=getattr(server,"bserver",None)
            host=getattr(listener,"hostname","");bound=getattr(listener,"port",0)
            if not bound or not host:
                fail("native","OPC UA started without reporting the loopback endpoint it bound")
            await asyncio.sleep(0.2)
            async with Client("opc.tcp://%s:%d"%(host,bound)) as client:
                remote=await client.nodes.objects.get_child(
                    ["%d:Observation"%index,"%d:count"%index])
                await remote.write_value(n)
                forward=int(await local.read_value())
                await local.write_value(n)
                backward=int(await remote.read_value())
        # The endpoint the listener bound and the namespace index leave the exchange with the two read
        # values: the index is the one the running server assigned to the review namespace, which
        # nothing in the plan knows.
        return forward,backward,bound,index
    forward,backward,bound,namespace=asyncio.run(asyncio.wait_for(exchange(),timeout=60))
    if (forward,backward)!=(n,n):
        fail("native","OPC UA client/server exchange differs from the observation")
    measured("opcua_variable_u32","the opc.tcp server's variable node read back across the loopback session",
        forward,server_read_back=backward,namespace_index=namespace,listener_endpoint_port=bound)
    return _result(contract,p,forward)

_UAMQP="1.6.11"

def _amqp_bytes(message):
    """Flatten the pinned codec's encoded output, which is returned in chunks."""
    raw=message.encode_message()
    if isinstance(raw,(bytes,bytearray)):return bytes(raw)
    return b"".join(bytes(part) for part in raw)

def _amqp_exchange(n):
    """Encode one observation as an AMQP 1.0 message and dissect it again."""
    import importlib.metadata as metadata
    from uamqp import Message,MessageBodyType
    if metadata.version("uamqp")!=_UAMQP:
        blocked("amqp1_message_u32","the pinned uamqp AMQP 1.0 message codec","uamqp=="+_UAMQP,
            "this host carries uamqp "+metadata.version("uamqp"))
        fail("native",f"uamqp {_UAMQP} is the pinned AMQP 1.0 implementation, found {metadata.version('uamqp')}")
    props={"oaif":"observation","profile":"amqp1_message_u32"}
    data=_amqp_bytes(Message(body=[[b"observation",n]],application_properties=props))
    if not data.startswith(b"\x00\x53\x74"):
        fail("native","the encoded message does not open with the AMQP 1.0 Data section descriptor")
    if _amqp_bytes(Message(body=[[b"observation",n]],application_properties=props))!=data:
        fail("native","encoding the same message twice produced different bytes")
    back=Message.decode_from_bytes(data)
    if back.get_data()!=[[b"observation",n]]:
        fail("native",f"the dissected message body is {back.get_data()!r}")
    seen={k.decode("ascii"):v.decode("ascii") for k,v in back.application_properties.items()}
    if seen!=props:
        fail("native",f"the dissected application properties are {seen!r}")
    value=_amqp_bytes(Message(body=n,body_type=MessageBodyType.Value))
    if not value.startswith(b"\x00\x53\x77"):
        fail("native","the value body did not produce an AMQP 1.0 AmqpValue section")
    if Message.decode_from_bytes(value).get_data()!=n:
        fail("native","the AmqpValue section did not carry the observation back")
    sections=_amqp_bytes(Message(body=[[b"observation",n],[b"echo",n]]))
    if Message.decode_from_bytes(sections).get_data()!=[[b"observation",n],[b"echo",n]]:
        fail("native","a second data section was not carried through the codec")
    widest=_amqp_bytes(Message(body=[[b"observation",4294967295]]))
    narrowest=_amqp_bytes(Message(body=[[b"observation",0]]))
    if len(widest)<=len(narrowest):
        fail("native","the encoded size did not depend on the encoded integer")
    for blob in (b"",b"\xff"*16):
        refused=False
        try:
            Message.decode_from_bytes(blob)
        except ValueError:
            refused=True
        if not refused:
            fail("native","an undecodable buffer was dissected without refusal")
    try:
        _amqp_bytes(Message(body=[[b"observation",n]],header={"ttl":60000}))
        fail("native","the pinned codec accepted a plain dictionary header")
    except AttributeError:
        pass
    # What the codec answered is the octet framing of each section it built: the same observation
    # encoded as a data section, as an AmqpValue and as two sections, plus the two sizes whose
    # ordering the guard above proved depends on the integer rather than on the framing.
    measured("amqp1_message_u32","the uamqp codec's own encoded and re-dissected message sections",n,
        data_section_octets=len(data),data_section_descriptor=data[:3].hex(),
        amqp_value_octets=len(value),second_data_section_octets=len(sections),
        widest_observation_octets=len(widest),zero_valued_observation_octets=len(narrowest),
        application_properties_dissected=len(seen))

def amqp1_message_u32(contract,p,value):
    """Encode and dissect one observation with the pinned AMQP 1.0 message codec."""
    return _exchange_slice(contract,p,value,"amqp1_message_u32")

def _someip_message(**over):
    """The reviewed SOME/IP request header with one field replaced."""
    from scapy.contrib.automotive.someip import SOMEIP
    fields=dict(srv_id=0x1234,sub_id=0x5678,client_id=0x0003,session_id=0x0004,
                proto_ver=1,iface_ver=1,msg_type=0,retcode=0)
    fields.update(over)
    return SOMEIP(**fields)

def _someip_exchange(n):
    """Carry one observation through the pinned SOME/IP model and dissect it again."""
    from scapy.contrib.automotive.someip import SOMEIP,SDEntry_Service
    _scapy_pinned()
    payload=n.to_bytes(4,"big")
    b=bytes(_someip_message()/payload)
    if len(b)!=20:fail("native",f"the encoded message is {len(b)} bytes rather than a sixteen-byte header plus four payload bytes")
    if b[:4]!=bytes.fromhex("12345678"):fail("native",f"the message opens with {b[:4].hex()} rather than the reviewed service and method identifiers")
    if int.from_bytes(b[4:8],"big")!=12:fail("native",f"the length field reads {int.from_bytes(b[4:8],'big')} rather than the eight-byte tail plus four payload bytes")
    if b[16:]!=payload:fail("native","the observation is not carried in the last four bytes of the message")
    if bytes(_someip_message()/payload)!=b:fail("native","encoding the same message twice produced different bytes")
    back=SOMEIP(b)
    if back.name!="SOME/IP":fail("native",f"the dissected layer is {back.name!r} rather than a SOME/IP message")
    if bytes(back)!=b:fail("native","the dissected message does not re-serialise byte-for-byte")
    head=(back.getfieldval("srv_id"),back.getfieldval("sub_id"),back.getfieldval("client_id"),
          back.getfieldval("session_id"),back.getfieldval("proto_ver"),back.getfieldval("iface_ver"),
          back.getfieldval("msg_type"),back.getfieldval("retcode"))
    if head!=(0x1234,0x5678,0x0003,0x0004,1,1,0,0):fail("native",f"the dissected header is {head!r}")
    carried=back.getfieldval("data")
    if len(carried)!=1 or bytes(carried[0])!=payload:fail("native",f"the dissected message carries {carried!r}")
    empty=bytes(_someip_message(srv_id=0,sub_id=0,client_id=0,session_id=1))
    if empty!=bytes.fromhex("00000000000000080000000101010000"):fail("native",f"a header-only message encodes to {empty.hex()} rather than the pinned sixteen-byte vector")
    if SOMEIP(empty).getfieldval("data")!=[]:fail("native","a header-only message was dissected with a payload")
    wide=bytes(_someip_message(msg_type=255)/payload)
    if len(wide)!=24 or int.from_bytes(wide[4:8],"big")!=16:fail("native",f"the message with the conditional block is {len(wide)} bytes with length field {int.from_bytes(wide[4:8],'big')}")
    w=SOMEIP(wide)
    if (w.getfieldval("offset"),w.getfieldval("res"),w.getfieldval("more_seg"))!=(0,0,0):fail("native","the conditional offset, result and segment fields are not recovered")
    entry=bytes(SDEntry_Service(type=1,srv_id=0x1234,inst_id=1,major_ver=1,minor_ver=0,ttl=0xFFFFFF))
    if entry!=bytes.fromhex("010000001234000101ffffff00000000"):fail("native",f"a service-discovery entry encodes to {entry.hex()} rather than the pinned sixteen-byte vector")
    if bytes(SDEntry_Service(entry))!=entry:fail("native","the dissected service-discovery entry does not re-serialise byte-for-byte")
    for key,value in (("srv_id",0x10000),("sub_id",4294967295),("session_id",0x10000),
                      ("proto_ver",256),("iface_ver",256),("msg_type",256),("retcode",256)):
        refused=False
        try:
            bytes(_someip_message(**{key:value})/payload)
        except ValueError:
            refused=True
        if not refused:
            fail("native",f"a {key} of {value} was accepted by the pinned model rather than refused")
    for cut in (6,12):
        if _dissected_as_message(SOMEIP,b[:cut],"srv_id",0x1234):fail("native",f"a {cut}-byte buffer was dissected as a SOME/IP message with its service identifier intact")
    # The readings are the framing the model produced and the header it dissected back out of it: the
    # length field the encoder wrote, the identifier octets it placed first, and the dissected header.
    measured("someip_message_u32","the scapy SOME/IP model's own encoded and re-dissected message",n,
        message_octets=len(b),declared_length_field=int.from_bytes(b[4:8],"big"),
        identifier_octets=b[:4].hex(),dissected_header=list(head),
        dissected_payload_sections=len(carried),conditional_block_octets=len(wide),
        service_discovery_entry_octets=len(entry))

def someip_message_u32(contract,p,value):
    """Encode and dissect one observation with the pinned AUTOSAR SOME/IP message model."""
    return _exchange_slice(contract,p,value,"someip_message_u32")
