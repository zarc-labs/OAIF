"""Cross-language interoperability campaign over rights-cleared synthetic observations."""
import copy
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import random
import socketserver
from websockets.sync.server import serve
import subprocess
import sys
import tempfile
import threading
import unittest
from jsonschema import Draft202012Validator
from oaif.contract import ROOT, InvalidContract, load
from oaif.wire import (PROFILES, EVENT_ID_MAX_LENGTH, MAX_WIDTH_OCTETS, cbor, declared_cap,
                       decode, encode, event_header, msgpack, openapi, parse_json, plan, varint)

EX = ROOT/"examples/bindings"
VALUES=[0,1,23,24,127,128,255,256,65535,65536,0x12345678,2147483648,4294967295]
VALUES+=random.Random(200).sample(range(2**32),12)

class WireInterop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.peer=ROOT/"tests/peers/observation.mjs"
        cls.doc=load(EX/"observation.yaml")
        try:
            subprocess.run(["node","--version"],check=True,capture_output=True,timeout=5)
        except Exception:
            cls.tmp.cleanup()
            raise
    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
    def peer_call(self,*args):
        return subprocess.run(["node",str(self.peer),*args],capture_output=True,check=True,text=True,timeout=5).stdout
    def p(self,profile):
        return plan(self.doc,"observed" if PROFILES[profile][0]=="event" else "count",profile)
    def ctx(self,p):
        c=p["contract"]
        return ("sample-1","urn:oaif:"+c["id"],c["id"]+"."+p["member"],"urn:oaif:sha256:"+c["sha256"])
    def test_all_profiles_bidirectional_independent_peer(self):
        for profile in PROFILES:
            p=self.p(profile)
            event=profile=="cloudevents_u32"
            ctx=self.ctx(p) if event else ((p["member"],) if profile=="mqtt_publish_u32" else ())
            for n in VALUES:
                with self.subTest(profile=profile,n=n):
                    py=encode(self.doc,p,str(n),**({"event_id":ctx[0]} if event else {}))
                    self.assertEqual(self.peer_call("decode",profile,py.hex(),*ctx),str(n))
                    peer=bytes.fromhex(self.peer_call("encode",profile,str(n),*ctx))
                    result=decode(self.doc,p,peer)
                    self.assertEqual(result["document"]["value"],str(n))
                    if event:
                        self.assertEqual(result["event_id"],ctx[0])
                        self.assertEqual(result["source"],ctx[1])
                    else:
                        self.assertEqual(py,peer)
    def test_pairwise_property_data_preservation(self):
        # Ordered cross-binding data projections, not transport/service equivalence.
        names=[name for name,(scope,_) in PROFILES.items() if scope!="event"]
        # A deliberate change detector, not a stale constant: this projection runs over every
        # ordered pair, so the cost is len(names)**2 * len(values) and a profile added to the
        # registry multiplies the subtests silently. A disagreement here means the cross-product
        # grew and the figure below must be raised on purpose, alongside the suite budget.
        self.assertEqual(len(names),13)
        plans={name:self.p(name) for name in names}
        for n in (0,127,256,0x12345678,4294967295):
            for source in names:
                incoming=decode(self.doc,plans[source],encode(self.doc,plans[source],str(n)))["document"]
                for target in names:
                    with self.subTest(source=source,target=target,n=n):
                        outgoing=encode(self.doc,plans[target],incoming["value"])
                        self.assertEqual(decode(self.doc,plans[target],outgoing)["document"],incoming)
    def test_published_format_known_vectors(self):
        cases=[
            ("json_u32",4294967295,"34323934393637323935"),
            ("xml_u32",1,"3c76616c75653e313c2f76616c75653e"),
            ("cbor_u32",23,"17"),("cbor_u32",24,"1818"),("cbor_u32",1000,"1903e8"),
            ("protobuf_u32",150,"089601"),("protobuf_u32",0,"0800"),
            ("avro_long_u32",64,"8001"),("coap_read_u32",1,"6145123401c132ff31"),
            ("msgpack_u32",128,"cc80"),("msgpack_u32",65536,"ce00010000"),
            ("can_payload_u32_le",0x12345678,"78563412"),
            ("modbus_read_u32",0x12345678,"030412345678"),
        ]
        for profile,n,expected in cases:
            with self.subTest(profile=profile,n=n):
                self.assertEqual(encode(self.doc,self.p(profile),str(n)).hex(),expected)
        # The canonical-encoding primitives the vectors above are built from are asserted in
        # their own right, not only through the profile that happens to call them. Each one is
        # checked against the exact bytes a published vector records, and then against the
        # encoder that consumes it over the whole sampled domain, so a primitive that drifted
        # from the encoder it backs cannot stay green behind a passing profile test.
        for n,expected in ((0,"00"),(127,"7f"),(128,"8001"),(4294967295,"ffffffff0f")):
            with self.subTest(primitive="varint",n=n):
                self.assertEqual(varint(n).hex(),expected)
        for n,expected in ((23,"17"),(24,"1818"),(1000,"1903e8"),(4294967295,"1affffffff")):
            with self.subTest(primitive="cbor",n=n):
                self.assertEqual(cbor(n).hex(),expected)
        for n,expected in ((127,"7f"),(128,"cc80"),(65536,"ce00010000"),(4294967295,"ceffffffff")):
            with self.subTest(primitive="msgpack",n=n):
                self.assertEqual(msgpack(n).hex(),expected)
        for profile,primitive in (("cbor_u32",cbor),("msgpack_u32",msgpack),
                                  ("protobuf_u32",lambda n: b"\x08"+varint(n)),
                                  ("avro_long_u32",lambda n: varint(n*2))):
            for n in VALUES:
                with self.subTest(primitive_profile=profile,n=n):
                    self.assertEqual(encode(self.doc,self.p(profile),str(n)),primitive(n))
        # A capped profile's declared width is the bound the encoder enforces, read from the
        # schema rather than restated here, so the primitive and the bound move together.
        self.assertEqual(sorted(MAX_WIDTH_OCTETS),
                         ["avro_long_u32","cbor_u32","mqtt_publish_u32","msgpack_u32","protobuf_u32"],
                         "the capped-width basis in wire-plan.schema.json changed")
    def test_refuse_malformed_and_noncanonical(self):
        cases={
            "json_u32":[b"01",b"-1",b"1.0",b"4294967296",b"true",b"0 "],
            "xml_u32":[b"<value>01</value>",b"<other>1</other>",b"<value>1</value> "],
            "cbor_u32":[b"\x18\x01",b"\x1a",b"\x20",b"\x00\x00"],
            "protobuf_u32":[b"\x08",b"\x08\x80\x00",b"\x10\x01",b"\x08\x01\x08\x01",b"\x08\x80\x80\x80\x80\x10"],
            "msgpack_u32":[b"\xcc\x01",b"\xcd",b"\xff",b"\x00\x00"],
            "can_payload_u32_le":[b"\x00"*3,b"\x00"*5],
            "modbus_read_u32":[b"\x83\x02",b"\x03\x02\x00\x01",b"\x03\x04"+b"\x00"*5],
            "http_openapi_u32":[b"null",b"1e1"],
            "websocket_json_u32":[b"null",b"1e1",b"4294967296"],
            "avro_long_u32":[b"\x01",b"\x80\x00",b"\x80"],
            "mqtt_publish_u32":[b"\x30\x00",b"\x32\x01\x00",b"\x30\x03\x00\x01x"],
            "coap_read_u32":[b"\x60\x45",bytes.fromhex("6145123401c132ff")+b"01"],
            "tcp_u32_be":[b"\x00"*3,b"\x00"*5],
            "udp_u32_be":[b"\x00"*3,b"\x00"*5],
            "cloudevents_u32":[b"{}",b'{"id":"a","id":"b"}'],
        }
        self.assertEqual(set(cases),set(PROFILES))
        for profile,blobs in cases.items():
            for b in blobs+[b"",b"x"*2049]:
                with self.subTest(profile=profile,blob=b[:20]),self.assertRaises(InvalidContract):
                    decode(self.doc,self.p(profile),b)
        # The two primitives the decode path reaches for are asserted directly, each with the
        # near-miss beside the acceptance case: the reader refuses what the schema forbids and
        # names the module that asked, and the width-cap reader refuses a profile whose declared
        # width basis is not a cap rather than returning a lookup failure.
        self.assertEqual(parse_json(b"4294967295"),4294967295)
        for blob,reason in ((b'{"a":1,"a":2}',"wire: duplicate key"),
                            (b"1.5","wire: non-integer JSON number"),
                            (b"NaN","wire: non-integer JSON number"),
                            (b"1e3","wire: non-integer JSON number"),
                            (b"\xff","wire: invalid JSON"),
                            (b"","wire: invalid JSON")):
            with self.subTest(blob=blob),self.assertRaises(InvalidContract) as caught:
                parse_json(blob)
            self.assertTrue(str(caught.exception).startswith(reason),str(caught.exception))
        # ``where`` names the reading module, so a refusal keeps the rule that fired and does
        # not collapse into the generic "invalid JSON" the caller would otherwise see.
        with self.assertRaises(InvalidContract) as caught:
            parse_json(b"\xff",where="coap_read_u32")
        self.assertEqual(str(caught.exception),"coap_read_u32: invalid JSON")
        self.assertEqual(declared_cap("mqtt_publish_u32"),MAX_WIDTH_OCTETS["mqtt_publish_u32"])
        for profile in sorted(set(PROFILES)-set(MAX_WIDTH_OCTETS)):
            with self.subTest(uncapped=profile),self.assertRaises(InvalidContract) as caught:
                declared_cap(profile)
            self.assertIn("no capped width basis",str(caught.exception))
    def test_exact_pin_range_unsupported(self):
        p=self.p("protobuf_u32")
        d=copy.deepcopy(self.doc);d["description"]="Changed"
        with self.assertRaises(InvalidContract): encode(d,p,"1")
        for val in ("-1","4294967296","01","1.5",True,1):
            with self.subTest(val=val),self.assertRaises(InvalidContract):encode(self.doc,p,val)
        with self.assertRaises(InvalidContract):plan(self.doc,"count","unknown")
        with self.assertRaises(InvalidContract):plan(self.doc,"count","cloudevents_u32")
        with self.assertRaises(InvalidContract):plan(self.doc,"observed","http_openapi_u32")
        d=copy.deepcopy(self.doc);d["members"]["count"]["range"]=["1","5"]
        p=plan(d,"count","json_u32")
        with self.assertRaises(InvalidContract):decode(d,p,b"6")
        self.assertEqual(decode(d,p,b"5")["document"]["value"],"5")
        d=load(ROOT/"examples/embedded_speed.yaml")
        with self.assertRaises(InvalidContract):plan(d,next(iter(d["members"])),"json_u32")
    def test_cloudevents_context_mismatch(self):
        p=self.p("cloudevents_u32")
        with self.assertRaises(InvalidContract):encode(self.doc,p,"0")
        good=encode(self.doc,p,"0",event_id="evt1")
        for key,bad in (("source","urn:wrong:source"),("dataschema","urn:wrong:schema"),("data",True),("specversion","0.3")):
            obj=json.loads(good);obj[key]=bad
            with self.subTest(key=key),self.assertRaises(InvalidContract):decode(self.doc,p,json.dumps(obj).encode())
        # The context builder is the one place the occurrence identity is assembled, so it is
        # asserted as the whole header the encoder embeds, and its refusals are asserted as
        # refusals rather than inferred from the encoder's.
        header=event_header(p,"evt1")
        self.assertEqual({k:v for k,v in json.loads(good).items() if k!="data"},header)
        self.assertEqual(header["source"],"urn:oaif:"+p["contract"]["id"])
        self.assertEqual(header["type"],p["contract"]["id"]+"."+p["member"])
        self.assertEqual(header["dataschema"],"urn:oaif:sha256:"+p["contract"]["sha256"])
        for bad in ("","bad id!","x"*(EVENT_ID_MAX_LENGTH+1),None,1,["evt1"]):
            with self.subTest(event_id=bad),self.assertRaises(InvalidContract) as caught:
                event_header(p,bad)
            self.assertTrue(str(caught.exception).startswith("event_id:"),str(caught.exception))
    def test_http_actual_loopback_openapi_peer(self):
        p=self.p("http_openapi_u32")
        api=openapi(self.doc,p)
        schema=api["paths"]["/count"]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(4294967295)
        self.assertFalse(Draft202012Validator(schema).is_valid(4294967296))
        body=encode(self.doc,p,"4294967295")
        class Handler(BaseHTTPRequestHandler):
            protocol_version="HTTP/1.1"
            def log_message(self,*args): pass
            def do_GET(self):
                if self.path!="/count":
                    self.send_error(404);return
                self.send_response(200)
                self.send_header("Connection","close")
                self.send_header("Content-Type","application/json")
                self.send_header("Content-Length",str(len(body)))
                self.end_headers();self.wfile.write(body)
        with HTTPServer(("127.0.0.1",0),Handler) as server:
            server.timeout=5
            t=threading.Thread(target=server.handle_request,daemon=True);t.start()
            self.assertEqual(self.peer_call("http","http_openapi_u32",f"http://127.0.0.1:{server.server_port}/count"),"4294967295")
            t.join(5);self.assertFalse(t.is_alive())
    def test_cloudevents_actual_loopback_http(self):
        p=self.p("cloudevents_u32"); received=[];doc=self.doc
        class Handler(BaseHTTPRequestHandler):
            protocol_version="HTTP/1.1"
            def log_message(self,*args): pass
            def do_POST(self):
                size=int(self.headers.get("Content-Length","0"))
                if self.path!="/events" or self.headers.get("Content-Type")!="application/cloudevents+json" or not 1<=size<=2048:
                    self.send_error(400);return
                received.append(decode(doc,p,self.rfile.read(size)))
                self.send_response(204);self.send_header("Connection","close");self.end_headers()
        with HTTPServer(("127.0.0.1",0),Handler) as server:
            server.timeout=5
            t=threading.Thread(target=server.handle_request,daemon=True);t.start()
            self.assertEqual(self.peer_call("post-event","cloudevents_u32",f"http://127.0.0.1:{server.server_port}/events",*self.ctx(p)),"accepted")
            t.join(5);self.assertFalse(t.is_alive())
        self.assertEqual(received[0]["document"]["value"],"4294967295")
        self.assertEqual(received[0]["event_id"],self.ctx(p)[0])
    def test_modbus_actual_loopback_read_response(self):
        p=self.p("modbus_read_u32"); received=[]
        body=encode(self.doc,p,"305419896")
        class Handler(socketserver.BaseRequestHandler):
            def handle(self):
                self.request.settimeout(3)
                incoming=b""
                while len(incoming)<12:
                    chunk=self.request.recv(12-len(incoming))
                    if not chunk:return
                    incoming+=chunk
                received.append(incoming.hex())
                if incoming.hex()!="000100000006010300000002":return
                self.request.sendall(bytes.fromhex("00010000000701")+body)
        with socketserver.TCPServer(("127.0.0.1",0),Handler) as server:
            server.timeout=5
            t=threading.Thread(target=server.handle_request,daemon=True);t.start()
            self.assertEqual(self.peer_call("modbus-loopback","modbus_read_u32",str(server.server_address[1])),"305419896")
            t.join(5);self.assertFalse(t.is_alive())
        self.assertEqual(received,["000100000006010300000002"])
    def test_tcp_actual_loopback_fragmented_frame(self):
        p=self.p("tcp_u32_be");doc=self.doc;received=[]
        class Handler(socketserver.BaseRequestHandler):
            def handle(self):
                self.request.settimeout(3)
                incoming=b""
                # Read exactly one fixed 4-byte frame and refuse trailing bytes.
                while len(incoming)<4:
                    chunk=self.request.recv(4-len(incoming))
                    if not chunk:return
                    incoming+=chunk
                if self.request.recv(1):return
                val=decode(doc,p,incoming)["document"]["value"]
                received.append(val);self.request.sendall(encode(doc,p,val))
        with socketserver.TCPServer(("127.0.0.1",0),Handler) as server:
            server.timeout=5
            t=threading.Thread(target=server.handle_request,daemon=True);t.start()
            self.assertEqual(self.peer_call("tcp-loopback","tcp_u32_be",str(server.server_address[1]),"4294967295"),"4294967295")
            t.join(5);self.assertFalse(t.is_alive())
        self.assertEqual(received,["4294967295"])
    def test_udp_actual_loopback_datagram(self):
        p=self.p("udp_u32_be");doc=self.doc;received=[]
        class Handler(socketserver.BaseRequestHandler):
            def handle(self):
                data,sock=self.request
                val=decode(doc,p,data)["document"]["value"]
                received.append(val);sock.sendto(encode(doc,p,val),self.client_address)
        with socketserver.UDPServer(("127.0.0.1",0),Handler) as server:
            server.timeout=5
            t=threading.Thread(target=server.handle_request,daemon=True);t.start()
            self.assertEqual(self.peer_call("udp-loopback","udp_u32_be",str(server.server_address[1]),"305419896"),"305419896")
            t.join(5);self.assertFalse(t.is_alive())
        self.assertEqual(received,["305419896"])
    def test_websocket_actual_native_stack_loopback(self):
        p=self.p("websocket_json_u32");doc=self.doc;received=[]
        def handler(ws):
            data=ws.recv(timeout=3)
            if not isinstance(data,str):return
            v=decode(doc,p,data.encode("utf-8"))["document"]["value"]
            received.append(v);ws.send(encode(doc,p,v).decode("utf-8"))
        with serve(handler,"127.0.0.1",0,open_timeout=3,close_timeout=3) as server:
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            try:
                self.assertEqual(self.peer_call("ws-loopback","websocket_json_u32",str(server.socket.getsockname()[1]),"4294967295"),"4294967295")
            finally:
                server.shutdown();t.join(5)
            self.assertFalse(t.is_alive())
        self.assertEqual(received,["4294967295"])
    def test_coap_actual_loopback_fixed_get(self):
        p=self.p("coap_read_u32");doc=self.doc;received=[]
        class Handler(socketserver.BaseRequestHandler):
            def handle(self):
                data,sock=self.request
                received.append(data.hex())
                if data!=bytes.fromhex("4101123401bb")+b"observation":return
                sock.sendto(encode(doc,p,"4294967295"),self.client_address)
        with socketserver.UDPServer(("127.0.0.1",0),Handler) as server:
            server.timeout=5
            t=threading.Thread(target=server.handle_request,daemon=True);t.start()
            self.assertEqual(self.peer_call("coap-loopback","coap_read_u32",str(server.server_address[1])),"4294967295")
            t.join(5);self.assertFalse(t.is_alive())
        self.assertEqual(received,[(bytes.fromhex("4101123401bb")+b"observation").hex()])
    def test_cli_wire_plan_encode_decode(self):
        def run(*a):
            r=subprocess.run([sys.executable,"-m","oaif",*map(str,a)],cwd=ROOT,capture_output=True,check=True,text=True,timeout=10)
            return r.stdout
        contract=EX/"observation.yaml"
        p=json.loads(run("wire-plan",contract,"count","protobuf_u32"))
        path=Path(self.tmp.name)/"plan.json";path.write_text(json.dumps(p))
        self.assertEqual(run("wire-encode",contract,path,"150").strip(),"089601")
        self.assertEqual(json.loads(run("wire-decode",contract,path,"089601"))["document"]["value"],"150")


if __name__ == "__main__":
    unittest.main()
