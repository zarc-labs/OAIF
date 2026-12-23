"""Diagnostic-chain slices: UDS over ISO-TP, UDS over DoIP/TCP, an ODX data object property, XCP over CAN, an A2L description.

This module owns 3 of the 50 native profiles: uds_isotp_u32, doip_uds_tcp_u32, odx_dop_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from oaif.contract import fail
from oaif.wire import checked_value
from tools.native_ceremony import _exchange_slice, _result, check_plan
from tools.native_evidence import measured


_UDS_DID=0x0F00

def _uds_codec():
    """ISO 14229 leaves data records opaque, so the four-byte big-endian codec is authored."""
    import struct
    from udsoncan.common.DidCodec import DidCodec
    class Codec(DidCodec):
        def encode(self,value):return struct.pack(">I",value)
        def decode(self,payload):return struct.unpack(">I",payload)[0]
        def __len__(self):return 4
    return Codec()

def _isotp_layer(bus,txid,rxid):
    """Bridge the pinned ISO-TP stack frame type to python-can frames."""
    import can,isotp
    def receive(timeout):
        frame=bus.recv(timeout)
        if frame is None:return None
        return isotp.CanMessage(arbitration_id=frame.arbitration_id,dlc=len(frame.data),
                                data=bytes(frame.data),extended_id=bool(frame.is_extended_id))
    def transmit(message):
        return bus.send(can.Message(arbitration_id=message.arbitration_id,
                                    data=bytearray(message.data),
                                    is_extended_id=bool(message.is_extended_id)))
    return isotp.TransportLayer(rxfn=receive,txfn=transmit,
                                address=isotp.Address(txid=txid,rxid=rxid))

def _uds_reply(payload,codec,state):
    """Answer one UDS request with the pinned library's own request and response framing."""
    from udsoncan import services
    from udsoncan.Request import Request
    from udsoncan.Response import Response
    from udsoncan.ResponseCode import ResponseCode
    request=Request.from_payload(bytes(payload))
    service=request.service
    if service is None:return None
    did=int.from_bytes((request.data or b"")[0:2],"big")
    if service is services.ReadDataByIdentifier:
        if did!=_UDS_DID:
            return Response(service=service,code=ResponseCode.RequestOutOfRange).get_payload()
        return Response(service=service,code=ResponseCode.PositiveResponse,
                        data=did.to_bytes(2,"big")+codec.encode(state["value"])).get_payload()
    if service is services.WriteDataByIdentifier:
        if did!=_UDS_DID:
            return Response(service=service,code=ResponseCode.RequestOutOfRange).get_payload()
        state["value"]=codec.decode(request.data[2:6])
        return Response(service=service,code=ResponseCode.PositiveResponse,
                        data=did.to_bytes(2,"big")).get_payload()
    return Response(service=service,code=ResponseCode.ServiceNotSupported).get_payload()

def uds_isotp_u32(contract,p,value):
    """Read and write one data identifier through ISO 14229 UDS over a real ISO-TP stack."""
    p=check_plan(contract,p,"uds_isotp_u32");n=checked_value(contract,p,value)
    import can
    import threading
    import time
    from udsoncan.client import Client
    from udsoncan.connections import PythonIsoTpConnection
    from udsoncan.exceptions import NegativeResponseException
    from udsoncan.ResponseCode import ResponseCode
    codec=_uds_codec()
    state={"value":0,"stop":False,"error":None}
    channel="oaif-uds-"+p["contract"]["sha256"][:12]
    server=can.Bus(interface="virtual",channel=channel,receive_own_messages=False)
    server_layer=_isotp_layer(server,0x7E8,0x7E0)
    server_layer.start()
    def serve():
        try:
            while not state["stop"]:
                if not server_layer.available():
                    time.sleep(0.002);continue
                reply=_uds_reply(server_layer.recv(),codec,state)
                if reply is not None:server_layer.send(reply)
        # Only an ordinary error is a recorded responder failure. A BaseException here would swallow
        # the interpreter's own shutdown signals and leave the wedge invisible.
        except Exception as exc:
            state["error"]="%s: %s"%(type(exc).__name__,exc)
    peer=threading.Thread(target=serve,daemon=True)
    peer.start()
    client_bus=can.Bus(interface="virtual",channel=channel,receive_own_messages=False)
    conn=PythonIsoTpConnection(_isotp_layer(client_bus,0x7E0,0x7E8))
    try:
        conn.open()
        client=Client(conn,config={"data_identifiers":{_UDS_DID:codec},
                                   "exception_on_negative_response":True,
                                   "p2_timeout":2,"request_timeout":5})
        state["value"]=n
        read=int(client.read_data_by_identifier(_UDS_DID).service_data.values[_UDS_DID])
        if read!=n:
            fail("native","UDS read differs from the observation")
        state["value"]=0
        echoed=int(client.write_data_by_identifier(_UDS_DID,n).service_data.did_echo)
        if echoed!=_UDS_DID:
            fail("native","UDS write did not echo the data identifier")
        if state["value"]!=n:
            fail("native","UDS write did not reach the review responder")
        try:
            client.ecu_reset(0x01)
            fail("native","UDS answered a service the review responder does not implement")
        except NegativeResponseException as exc:
            refused_code=str(exc.response.code)
            if exc.response.code!=ResponseCode.ServiceNotSupported:
                fail("native","UDS refused with an unexpected negative response code")
        refused=False
        try:
            client.read_data_by_identifier(0x10000)
        except ValueError:
            refused=True
        if not refused:
            fail("native","UDS admitted a data identifier beyond 16 bits")
        client.close()
        if state["error"]:fail("native","review UDS responder failed: "+state["error"])
    finally:
        state["stop"]=True
        peer.join(timeout=5)
        conn.close()
        client_bus.shutdown()
        server_layer.stop()
        server.shutdown()
    # After the guard so an in-flight refusal keeps its own reason, and matching the DoIP leg: a
    # responder thread that outlives its own shutdown flag means the review loop is wedged.
    if peer.is_alive():fail("native","the review UDS responder thread never exited")
    # The channel the two ends joined, the width the authored codec declared, the value the read
    # answer carried, the identifier the write echoed back and the value the responder thread was left
    # holding are what this exchange measured on its way to answering with the observation.
    measured("uds_isotp_u32","the review UDS responder's own ISO-TP session on the virtual bus",n,
        joined_channel=channel,declared_codec_octets=len(codec),dissected_read_value=read,
        echoed_data_identifier=echoed,responder_held_value=state["value"],
        unsupported_service_answered_with=refused_code,over_wide_identifier_refused=refused)
    return _result(contract,p,n)

_DOIP_VEHICLE=0x0F00
_DOIP_TESTER=0x0E80

def doip_uds_tcp_u32(contract,p,value):
    """Carry one UDS read and write inside ISO 13400 DoIP messages over loopback TCP."""
    p=check_plan(contract,p,"doip_uds_tcp_u32");n=checked_value(contract,p,value)
    import socket
    import struct
    import threading
    from doipclient import DoIPClient
    from doipclient import messages
    from doipclient.client import Parser
    from doipclient.connectors import DoIPClientUDSConnector
    from udsoncan.client import Client
    from udsoncan.exceptions import NegativeResponseException
    from udsoncan.ResponseCode import ResponseCode
    codec=_uds_codec()
    state={"value":0,"stop":False,"error":None,"seen":0,"activation":None}
    def frame(message):
        payload=bytes(message.pack())
        return struct.pack("!BBHI",2,0xFD,message.payload_type,len(payload))+payload
    # The listener reserves its own port and keeps it: probing a number on a socket that is then
    # closed releases it, so another process can claim that number before the real bind happens.
    listener=socket.socket()
    listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    listener.bind(("127.0.0.1",0))
    port=listener.getsockname()[1]
    listener.listen(1)
    # Bounded so a peer that never connects becomes the recorded refusal below rather than a thread
    # parked in accept() until the process exits.
    listener.settimeout(5)
    def answer(link,message):
        if isinstance(message,messages.RoutingActivationRequest):
            state["activation"]=int(message.activation_type)
            link.sendall(frame(messages.RoutingActivationResponse(
                client_logical_address=message.source_address,logical_address=_DOIP_VEHICLE,
                response_code=messages.RoutingActivationResponse.ResponseCode.Success)))
        elif isinstance(message,messages.DiagnosticMessage):
            state["seen"]+=1
            link.sendall(frame(messages.DiagnosticMessagePositiveAcknowledgement(
                source_address=_DOIP_VEHICLE,target_address=message.source_address,ack_code=0)))
            reply=_uds_reply(message.user_data,codec,state)
            if reply is not None:
                link.sendall(frame(messages.DiagnosticMessage(
                    source_address=_DOIP_VEHICLE,target_address=message.source_address,
                    user_data=bytearray(reply))))
    def serve():
        try:
            link,_=listener.accept()
        except OSError as exc:
            state["error"]="review DoIP peer never accepted: %s"%exc
            return
        parser=Parser()
        link.settimeout(0.5)
        try:
            while not state["stop"]:
                try:
                    data=link.recv(4096)
                except socket.timeout:
                    continue
                if not data:break
                parser.push_bytes(data)
                message=parser.read_message(b"")
                while message is not None:
                    answer(link,message)
                    message=parser.read_message(b"")
        except Exception as exc:
            state["error"]="%s: %s"%(type(exc).__name__,exc)
        finally:
            link.close()
    peer=threading.Thread(target=serve,daemon=True)
    peer.start()
    tester=conn=None
    try:
        # Inside the guard: a client that cannot be built or opened still has to release the
        # listener and the responder thread instead of leaving them for the process exit.
        tester=DoIPClient("127.0.0.1",_DOIP_VEHICLE,tcp_port=port,
                          client_logical_address=_DOIP_TESTER)
        conn=DoIPClientUDSConnector(tester)
        conn.open()
        client=Client(conn,config={"data_identifiers":{_UDS_DID:codec},
                                   "exception_on_negative_response":True,
                                   "p2_timeout":3,"request_timeout":5})
        state["value"]=n
        read=int(client.read_data_by_identifier(_UDS_DID).service_data.values[_UDS_DID])
        if read!=n:
            fail("native","DoIP-carried UDS read differs from the observation")
        state["value"]=0
        echoed=int(client.write_data_by_identifier(_UDS_DID,n).service_data.did_echo)
        if echoed!=_UDS_DID:
            fail("native","DoIP-carried UDS write did not echo the data identifier")
        if state["value"]!=n:
            fail("native","DoIP-carried UDS write did not reach the review responder")
        try:
            client.ecu_reset(0x01)
            fail("native","DoIP-carried UDS answered a service the responder does not implement")
        except NegativeResponseException as exc:
            if exc.response.code!=ResponseCode.ServiceNotSupported:
                fail("native","DoIP-carried UDS refused with an unexpected response code")
        client.close()
        if state["activation"] is None:fail("native","DoIP routing activation never reached the peer")
        if state["seen"]<3:fail("native","DoIP peer saw fewer diagnostic messages than were sent")
        if state["error"]:fail("native","review DoIP responder failed: "+state["error"])
    finally:
        state["stop"]=True
        if conn is not None:conn.close()
        if tester is not None:tester.close()
        listener.close()
        peer.join(timeout=5)
    # After the guard so an in-flight refusal keeps its own reason; a responder thread that still
    # has not exited means the review peer loop is wedged, which is a finding, not a detail.
    if peer.is_alive():fail("native","the review DoIP responder thread never exited")
    # The port the listener reserved for itself, the routing-activation type the peer read off the
    # wire, how many diagnostic messages it counted and the value it was left holding are the readings
    # that carried the observation; the echoed identifier is the tester's own answer.
    measured("doip_uds_tcp_u32","the review DoIP peer's own loopback session on the port it reserved",n,
        reserved_loopback_port=port,activation_type_read=state["activation"],
        diagnostic_messages_counted=state["seen"],dissected_read_value=read,
        echoed_data_identifier=echoed,responder_held_value=state["value"])
    return _result(contract,p,n)

_ODXTOOLS="11.8.0"

def _odxtools_pinned():
    """Refuse any odxtools other than the pinned diagnostic object model."""
    import importlib.metadata as metadata
    found=metadata.version("odxtools")
    if found!=_ODXTOOLS:
        fail("native",f"odxtools {_ODXTOOLS} is the pinned diagnostic object model, found {found}")

def _odx_document(params,bitlen=32,order=""):
    """A minimal ODX 2.2 document: one base variant, one request, one uint32 data object property."""
    return ('<ODX MODEL-VERSION="2.2.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            '<DIAG-LAYER-CONTAINER ID="/oaif/CONT"><SHORT-NAME>CONT</SHORT-NAME>'
            '<BASE-VARIANTS><BASE-VARIANT ID="/oaif/CONT/LAYER"><SHORT-NAME>LAYER</SHORT-NAME>'
            '<REQUESTS><REQUEST ID="/oaif/CONT/LAYER/REQ"><SHORT-NAME>REQ</SHORT-NAME>'
            '<PARAMS>'+params+'</PARAMS></REQUEST></REQUESTS>'
            '<DIAG-DATA-DICTIONARY-SPEC><DATA-OBJECT-PROPS>'
            '<DATA-OBJECT-PROP ID="/oaif/CONT/LAYER/PROP"><SHORT-NAME>PROP</SHORT-NAME>'
            '<DIAG-CODED-TYPE xsi:type="STANDARD-LENGTH-TYPE" BASE-DATA-TYPE="A_UINT32"'+order+'>'
            '<BIT-LENGTH>'+str(bitlen)+'</BIT-LENGTH></DIAG-CODED-TYPE>'
            '<PHYSICAL-TYPE BASE-DATA-TYPE="A_UINT32"><CODING>IDENTICAL</CODING></PHYSICAL-TYPE>'
            '<COMPU-METHOD><SHORT-NAME>CM</SHORT-NAME><CATEGORY>IDENTICAL</CATEGORY></COMPU-METHOD>'
            '</DATA-OBJECT-PROP></DATA-OBJECT-PROPS></DIAG-DATA-DICTIONARY-SPEC>'
            '</BASE-VARIANT></BASE-VARIANTS></DIAG-LAYER-CONTAINER></ODX>')

def _odx_param(name,position,ref="<DOP-SNREF SHORT-NAME=\"PROP\"/>"):
    """One request parameter bound to the reviewed data object property."""
    return ('<PARAM xsi:type="VALUE" ID="/oaif/CONT/LAYER/REQ/'+name+'"><SHORT-NAME>'+name+'</SHORT-NAME>'
            '<BYTE-POSITION>'+str(position)+'</BYTE-POSITION>'+ref+'</PARAM>')

def _odx_request(xml,held,weak=None):
    """Parse one ODX document into a live database and return its request.

    The database has to stay referenced: the pinned model binds a parameter to its
    data object property through a weak proxy, so a released database leaves the
    request unable to encode anything.
    """
    import xml.etree.ElementTree as ElementTree
    from odxtools.database import Database
    db=Database()
    db.add_odx_xml_tree(ElementTree.fromstring(xml))
    db.refresh(use_weakrefs=weak)
    held.append(db)
    return list(list(db.diag_layer_containers)[0].base_variants)[0].requests["REQ"]

def _odx_exchange(n):
    """Carry one observation through the pinned ODX diagnostic object model."""
    _odxtools_pinned()
    import gc
    from odxtools import exceptions as odxexceptions
    from odxtools.exceptions import DecodeError, EncodeError, OdxError
    held=[]
    big=n.to_bytes(4,"big")
    little=n.to_bytes(4,"little")
    sole=_odx_param("obs",0)
    req=_odx_request(_odx_document(sole),held)
    if req.get_static_bit_length()!=32:
        fail("native",f"the reviewed request reports a static width of {req.get_static_bit_length()} bits rather than 32")
    if len(req.parameters)!=1 or req.parameters[0].dop.short_name!="PROP":
        fail("native",f"the short-name reference binds to {req.parameters[0].dop.short_name!r} rather than the reviewed property")
    coded=req.parameters[0].dop.diag_coded_type
    if coded.bit_length!=32 or coded.base_data_type.name!="A_UINT32":
        fail("native",f"the bound property reports a coded type of {coded.bit_length} bits and {coded.base_data_type!r}")
    enc=bytes(req.encode(obs=n))
    if enc!=big:
        fail("native",f"the observation encodes to {enc.hex()} rather than the reviewed most-significant-byte-first {big.hex()}")
    back=req.decode(enc)
    if back!={"obs":n}:
        fail("native",f"the encoded request dissects back as {back!r}")
    padded=None
    try:
        padded=req.decode(enc+b"\x9a")
    except (DecodeError,OdxError) as exc:
        padded=f"refused as {type(exc).__name__}"
    if padded!={"obs":n}:
        fail("native",f"a request blob with one trailing octet now reports {padded!r}; the recorded silent discarding of the extra octet needs re-measurement")
    for cut in (0,1,2,3):
        short=None
        try:
            short=req.decode(big[:cut])
        except (DecodeError,OdxError) as exc:
            short=f"refused as {type(exc).__name__}"
        if short!="refused as DecodeError":
            fail("native",f"a {cut}-octet request blob now reports {short!r}; the recorded width refusal needs re-measurement")
    hi=bytes(_odx_request(_odx_document(sole,order=' IS-HIGHLOW-BYTE-ORDER="true"'),held).encode(obs=n))
    lo=bytes(_odx_request(_odx_document(sole,order=' IS-HIGHLOW-BYTE-ORDER="false"'),held).encode(obs=n))
    if hi!=big or lo!=little:
        fail("native",f"the byte-order attribute now yields {hi.hex()} for the high-byte-first setting and {lo.hex()} for the low-byte-first setting; the recorded default of most-significant-byte-first needs re-measurement")
    for bitlen in (8,16,24,40,48,64):
        wide=_odx_request(_odx_document(sole,bitlen=bitlen),held)
        octets=bitlen//8
        if n<2**bitlen:
            want=n.to_bytes(octets,"big")
            got=bytes(wide.encode(obs=n))
            if got!=want:
                fail("native",f"a {bitlen}-bit property encodes the observation as {got.hex()} rather than {want.hex()}")
            if wide.decode(got)!={"obs":n}:
                fail("native",f"a {bitlen}-bit property dissects back as {wide.decode(got)!r}")
        else:
            refused=None
            try:
                refused="accepted as "+bytes(wide.encode(obs=n)).hex()
            except (EncodeError,OdxError) as exc:
                refused=f"refused as {type(exc).__name__}"
            if refused!="refused as EncodeError":
                fail("native",f"a {bitlen}-bit property now reports {refused} for an observation that needs 32 bits")
    pair=_odx_request(_odx_document(_odx_param("pre",0)+_odx_param("obs",4)),held)
    pe=bytes(pair.encode(pre=0x11223344,obs=n))
    if pe!=b"\x11\x22\x33\x44"+big:
        fail("native",f"two properties at byte positions 0 and 4 now serialise to {pe.hex()} rather than the reviewed eight-octet layout")
    if pair.decode(pe)!={"pre":0x11223344,"obs":n}:
        fail("native",f"the two-property request dissects back as {pair.decode(pe)!r}")
    absolute=_odx_param("obs",0,'<DOP-REF ID-REF="/oaif/CONT/LAYER/PROP"/>')
    ref=_odx_request(_odx_document(absolute),held)
    if bytes(ref.encode(obs=n))!=big or ref.decode(big)!={"obs":n}:
        fail("native","an absolute data-object-property reference no longer binds and dissects like the short-name form")
    weak=_odx_request(_odx_document(sole),held,weak=True)
    if bytes(weak.encode(obs=n))!=big or weak.decode(big)!={"obs":n}:
        fail("native","the pinned model no longer encodes a weak-reference-resolved document identically")
    boolish=bytes(req.encode(obs=True))
    if boolish!=b"\x00\x00\x00\x01":
        fail("native",f"a boolean observation now encodes to {boolish.hex()}; the recorded acceptance of a boolean as the integer one needs re-measurement")
    for label,act,want in (
            ("an omitted observation",lambda:req.encode(),"EncodeError"),
            ("an unknown parameter name",lambda:req.encode(nonesuch=n),"OdxError"),
            ("a value one wider than the property",lambda:req.encode(obs=n+2**32),"EncodeError"),
            ("a negative value",lambda:req.encode(obs=-1),"OdxError"),
            ("a decimal string",lambda:req.encode(obs=str(n)),"EncodeError"),
            ("a floating point value",lambda:req.encode(obs=float(n)),"EncodeError"),
            ("an octet string",lambda:req.encode(obs=big),"EncodeError")):
        outcome=None
        try:
            act()
        except (EncodeError,OdxError) as exc:
            outcome=type(exc).__name__
        if outcome is None:
            fail("native",f"{label} was accepted by the pinned model rather than refused")
        if outcome!=want:
            fail("native",f"{label} raised {outcome} rather than the reviewed {want}")
    if odxexceptions.strict_mode is not True:
        fail("native","the pinned model no longer defaults to its strict diagnostic mode")
    if not issubclass(EncodeError,OdxError) or not issubclass(EncodeError,Warning):
        fail("native","the pinned model's encode failure no longer derives from both OdxError and Warning")
    lenient=None
    previous=odxexceptions.strict_mode
    quiet=odxexceptions.logger.disabled
    odxexceptions.strict_mode=False
    odxexceptions.logger.disabled=True
    try:
        try:
            bytes(req.encode(obs=-1))
            lenient="accepted"
        except (EncodeError,OdxError):
            lenient="refused"
    finally:
        odxexceptions.strict_mode=previous
        odxexceptions.logger.disabled=quiet
    if lenient!="accepted":
        fail("native",f"with the pinned model's strict flag cleared a negative observation is {lenient}; the recorded advisory-only refusal needs re-measurement")
    if odxexceptions.strict_mode is not True:
        fail("native","the pinned model's strict flag was not restored")
    orphan=_odx_request(_odx_document(sole),[])
    gc.collect()
    dangling=None
    try:
        dangling="accepted as "+bytes(orphan.encode(obs=n)).hex()
    except ReferenceError:
        dangling="refused as ReferenceError"
    if dangling!="refused as ReferenceError":
        fail("native",f"a request whose database was released now reports {dangling}; the recorded weak-proxy failure needs re-measurement")
    # What the parsed document itself reports is the observation here: the width and base type of the
    # bound property, how many parameters it carries, the octets each framing the model produced, both
    # byte-order answers and how many databases the slice had to keep referenced.
    measured("odx_dop_u32","the ODX request the pinned model parsed from the review document",n,
        static_bit_length=req.get_static_bit_length(),bound_parameters=len(req.parameters),
        bound_property=req.parameters[0].dop.short_name,coded_bit_length=coded.bit_length,
        coded_base_type=coded.base_data_type.name,encoded_request=enc.hex(),
        two_property_request=pe.hex(),byte_order_answers=hi.hex()+","+lo.hex(),
        databases_held=len(held))

def odx_dop_u32(contract,p,value):
    """Encode and dissect one observation with the pinned ODX diagnostic object model."""
    return _exchange_slice(contract,p,value,"odx_dop_u32")
