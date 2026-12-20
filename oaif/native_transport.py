"""Transport-security slices: a QUIC datagram over a self-signed review certificate, an OCPP-J WebSocket frame.

This module owns 2 of the 50 native profiles: quic_datagram_u32, ocpp_j_data_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from pathlib import Path
import tempfile
from .contract import fail
from .wire import checked_value
from .native_ceremony import _loopback_port, _result, check_plan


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
        cert_path,key_path=_review_certificate(root)
        async def exchange():
            from aioquic.asyncio import connect,serve
            from aioquic.asyncio.protocol import QuicConnectionProtocol
            from aioquic.quic.configuration import QuicConfiguration
            from aioquic.quic.events import (ConnectionTerminated,DatagramFrameReceived,
                                             HandshakeCompleted)
            from aioquic.quic.exceptions import DatagramFrameCapacityError
            port=_loopback_port()
            server_config=QuicConfiguration(is_client=False)
            server_config.load_cert_chain(str(cert_path),str(key_path))
            server_config.alpn_protocols=["oaif-review"]
            server_config.max_datagram_frame_size=65536
            class Echo(QuicConnectionProtocol):
                def quic_event_received(self,event):
                    if isinstance(event,DatagramFrameReceived):
                        self.quic_connection.send_datagram_frame(b"oaif:"+event.data)
                        self.transmit()
            box={}
            done=asyncio.Event()
            class Probe(QuicConnectionProtocol):
                def quic_event_received(self,event):
                    if isinstance(event,HandshakeCompleted):
                        try:
                            capacity=self.quic_connection.get_datagram_frame_capacity()
                            try:
                                self.quic_connection.send_datagram_frame(b"x"*(1+capacity))
                                box["error"]="the QUIC stack accepted an over-capacity datagram"
                            except DatagramFrameCapacityError:
                                pass
                            self.quic_connection.send_datagram_frame(str(n).encode("ascii"))
                            self.transmit()
                        except Exception as exc:
                            box["error"]="QUIC send failed: %s: %s"%(type(exc).__name__,exc)
                            done.set()
                    elif isinstance(event,DatagramFrameReceived):
                        if event.data.startswith(b"oaif:"):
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
            server=await serve("127.0.0.1",port,configuration=server_config,
                              create_protocol=Echo)
            try:
                async with connect("127.0.0.1",port,configuration=client_config,
                                   create_protocol=Probe):
                    await asyncio.wait_for(done.wait(),timeout=20)
            finally:
                server.close()
            if "error" in box:fail("native",box["error"])
            return box.get("value")
        got=asyncio.run(asyncio.wait_for(exchange(),timeout=60))
        if got!=str(n):fail("native","QUIC datagram echo differs from the observation")
        return _result(contract,p,n)

def ocpp_j_data_u32(contract,p,value):
    """Carry the observation in an OCPP 2.0.1 DataTransfer pair over a real WebSocket."""
    p=check_plan(contract,p,"ocpp_j_data_u32");n=checked_value(contract,p,value)
    import asyncio
    async def exchange():
        import websockets
        from ocpp.exceptions import OCPPError
        from ocpp.messages import Call,CallResult,unpack,validate_payload
        async def responder(client):
            frame=unpack(await client.recv())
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
                await client.send(call.to_json())
                reply=unpack(await client.recv())
            if reply.unique_id!=call.unique_id:fail("native","OCPP response correlation differs")
            if int(reply.payload["data"])!=n:
                fail("native","OCPP response differs from the observation")
        wrong=Call("oaif-wrong","DataTransfer",{"data":str(n)})
        try:
            await validate_payload(wrong,"2.0.1")
            fail("native","OCPP schema validation admitted a missing vendorId")
        except OCPPError:
            pass
        return n
    return _result(contract,p,asyncio.run(asyncio.wait_for(exchange(),timeout=60)))
