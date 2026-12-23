"""Transport-security slices: a QUIC datagram over a self-signed review certificate, an OCPP-J WebSocket frame.

This module owns 2 of the 50 native profiles: quic_datagram_u32, ocpp_j_data_u32.

Both legs are only evidence if the peer answered, so each records what the running peer reported: the
ALPN the handshake negotiated, the datagram capacity the stack published and the octet counts it and the
server each saw, and the port, frame lengths and status the OCPP-J responder's CallResult carried. Where
the pinned stack cannot be imported at all, the leg records blocked beside the interpreter's own import
refusal and re-raises it unchanged.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from pathlib import Path
import tempfile
from oaif.contract import fail
from oaif.wire import checked_value
from tools.native_ceremony import _loopback_rebind, _result, check_plan
from tools.native_evidence import blocked, measured


def _review_certificate(directory):
    """Issue a single-use self-signed TLS pair so QUIC can run without shipped key material."""
    import datetime
    import ipaddress
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    subject=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,"oaif-review")])
    now=datetime.datetime.now(datetime.timezone.utc)
    certificate=(x509.CertificateBuilder().subject_name(subject).issuer_name(subject)
                 .public_key(key.public_key()).serial_number(x509.random_serial_number())
                 .not_valid_before(now-datetime.timedelta(days=1))
                 .not_valid_after(now+datetime.timedelta(days=1))
                 .add_extension(x509.SubjectAlternativeName(
                     [x509.DNSName("localhost"),
                      x509.IPAddress(ipaddress.IPv4Address("127.0.0.1"))]),False)
                 .sign(key,hashes.SHA256()))
    cert_path=directory/"review-cert.pem";key_path=directory/"review-key.pem"
    cert_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(key.private_bytes(
        serialization.Encoding.PEM,serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption()))
    return cert_path,key_path

def quic_datagram_u32(contract,p,value):
    """Exchange one authenticated QUIC connection's DATAGRAM frames over loopback."""
    p=check_plan(contract,p,"quic_datagram_u32");n=checked_value(contract,p,value)
    import asyncio
    import ssl
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        try:
            cert_path,key_path=_review_certificate(root)
        except ImportError as exc:
            blocked("quic_datagram_u32","a TLS pair for the QUIC handshake",
                    "the cryptography distribution that issues the single-use review certificate",
                    "%s: %s"%(type(exc).__name__,exc))
            raise
        async def exchange():
            try:
                from aioquic.asyncio import connect,serve
                from aioquic.asyncio.protocol import QuicConnectionProtocol
                from aioquic.quic.configuration import QuicConfiguration
                from aioquic.quic.events import (ConnectionTerminated,DatagramFrameReceived,
                                                 HandshakeCompleted)
                from aioquic.quic.exceptions import DatagramFrameCapacityError
            except ImportError as exc:
                blocked("quic_datagram_u32","the pinned aioquic QUIC stack",
                        "the aioquic distribution whose DATAGRAM frame this slice echoes over loopback",
                        "%s: %s"%(type(exc).__name__,exc))
                raise
            box={}
            server_config=QuicConfiguration(is_client=False)
            server_config.load_cert_chain(str(cert_path),str(key_path))
            server_config.alpn_protocols=["oaif-review"]
            server_config.max_datagram_frame_size=65536
            class Echo(QuicConnectionProtocol):
                def quic_event_received(self,event):
                    if isinstance(event,DatagramFrameReceived):
                        box["peer_received_octets"]=len(event.data)
                        self.quic_connection.send_datagram_frame(b"oaif:"+event.data)
                        self.transmit()
            done=asyncio.Event()
            class Probe(QuicConnectionProtocol):
                def quic_event_received(self,event):
                    if isinstance(event,HandshakeCompleted):
                        try:
                            box["negotiated_alpn"]=event.alpn_protocol
                            capacity=self.quic_connection.get_datagram_frame_capacity()
                            box["datagram_capacity"]=capacity
                            try:
                                self.quic_connection.send_datagram_frame(b"x"*(1+capacity))
                                box["error"]="the QUIC stack accepted an over-capacity datagram"
                            except DatagramFrameCapacityError:
                                box["over_capacity_refused_octets"]=1+capacity
                            payload=str(n).encode("ascii")
                            box["sent_octets"]=len(payload)
                            self.quic_connection.send_datagram_frame(payload)
                            self.transmit()
                        except Exception as exc:
                            box["error"]="QUIC send failed: %s: %s"%(type(exc).__name__,exc)
                            done.set()
                    elif isinstance(event,DatagramFrameReceived):
                        if event.data.startswith(b"oaif:"):
                            box["echo_octets"]=len(event.data)
                            box["value"]=event.data[5:].decode("ascii");done.set()
                    elif isinstance(event,ConnectionTerminated):
                        if "value" not in box and "error" not in box:
                            box["error"]="QUIC closed before the echo (code %s)"%event.error_code
                            done.set()
            client_config=QuicConfiguration(is_client=True)
            client_config.alpn_protocols=["oaif-review"]
            client_config.max_datagram_frame_size=65536
            client_config.cadata=cert_path.read_bytes()
            client_config.verify_mode=ssl.CERT_REQUIRED
            # The pinned aioquic opens the datagram socket inside ``serve`` and publishes no readback of
            # the number it took, so this leg cannot bind 0 and learn its own assignment the way the
            # gRPC, DoIP, OCPP and OPC UA legs do. It bounds the probe window instead: a bind refused
            # because another process claimed the probed number is retried on a fresh one, and the
            # client dials the number the successful attempt was given.
            port,server=await _loopback_rebind(
                "QUIC",
                lambda taken: serve("127.0.0.1",taken,configuration=server_config,
                                    create_protocol=Echo),
                datagram=True)
            box["loopback_port"]=port
            try:
                async with connect("127.0.0.1",port,configuration=client_config,
                                   create_protocol=Probe):
                    await asyncio.wait_for(done.wait(),timeout=20)
            finally:
                server.close()
            if "error" in box:fail("native",box["error"])
            return box
        peer=asyncio.run(asyncio.wait_for(exchange(),timeout=60))
        got=peer.get("value")
        if got!=str(n):fail("native","QUIC datagram echo differs from the observation")
        measured("quic_datagram_u32","the aioquic peer's echoed DATAGRAM frame over loopback",n,
                 negotiated_alpn=peer.get("negotiated_alpn") or "none",
                 datagram_capacity=peer["datagram_capacity"],
                 over_capacity_refused_octets=peer["over_capacity_refused_octets"],
                 sent_octets=peer["sent_octets"],peer_received_octets=peer["peer_received_octets"],
                 echo_octets=peer["echo_octets"],echoed_text=got,loopback_port=peer["loopback_port"])
        return _result(contract,p,n)

def ocpp_j_data_u32(contract,p,value):
    """Carry the observation in an OCPP 2.0.1 DataTransfer pair over a real WebSocket."""
    p=check_plan(contract,p,"ocpp_j_data_u32");n=checked_value(contract,p,value)
    import asyncio
    async def exchange():
        try:
            import websockets
            from ocpp.exceptions import OCPPError
            from ocpp.messages import Call,CallResult,unpack,validate_payload
        except ImportError as exc:
            blocked("ocpp_j_data_u32","the pinned OCPP-J stack and its WebSocket transport",
                    "the websockets transport and the ocpp messages module this slice frames its call with",
                    "%s: %s"%(type(exc).__name__,exc))
            raise
        async def responder(client):
            request=await client.recv()
            frame=unpack(request)
            await validate_payload(frame,"2.0.1")
            if frame.action!="DataTransfer":fail("native","OCPP peer saw an unexpected action")
            await client.send(CallResult(frame.unique_id,
                {"status":"Accepted","data":frame.payload["data"]}).to_json())
        # Ask the transport to reserve its own port and read the assignment back off the listening
        # socket, so the number the client connects to is the number actually listening.
        async with websockets.serve(responder,"127.0.0.1",0) as server:
            port=server.sockets[0].getsockname()[1]
            call=Call("oaif-"+p["contract"]["sha256"][:12],"DataTransfer",
                      {"vendorId":"org.oaif.review","messageId":"observation",
                       "data":str(n)})
            await validate_payload(call,"2.0.1")
            async with websockets.connect("ws://127.0.0.1:%d/oaif"%port) as client:
                sent=call.to_json()
                await client.send(sent)
                received=await client.recv()
                reply=unpack(received)
            if reply.unique_id!=call.unique_id:fail("native","OCPP response correlation differs")
            if int(reply.payload["data"])!=n:
                fail("native","OCPP response differs from the observation")
        wrong=Call("oaif-wrong","DataTransfer",{"data":str(n)})
        try:
            await validate_payload(wrong,"2.0.1")
            fail("native","OCPP schema validation admitted a missing vendorId")
        except OCPPError:
            pass
        return {"value":int(reply.payload["data"]),"port":port,"call_frame_octets":len(sent),"reply_frame_octets":len(received),
                "correlation_id":reply.unique_id,"transfer_status":reply.payload["status"],
                "returned_data":reply.payload["data"]}
    answer=asyncio.run(asyncio.wait_for(exchange(),timeout=60))
    measured("ocpp_j_data_u32","the OCPP 2.0.1 DataTransfer CallResult from the in-process peer",
             answer["value"],listening_port=answer["port"],
             call_frame_octets=answer["call_frame_octets"],
             reply_frame_octets=answer["reply_frame_octets"],
             correlation_id=answer["correlation_id"],transfer_status=answer["transfer_status"],
             returned_data=answer["returned_data"])
    if answer["value"]!=n:fail("native","OCPP DataTransfer result differs from the observation")
    return _result(contract,p,answer["value"])
