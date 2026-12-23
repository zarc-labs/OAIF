"""Peripheral slices: a Bluetooth LE attribute exchange.

This module owns 1 of the 50 native profiles: ble_att_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from oaif.contract import fail
from tools.native_ceremony import BROKEN_PROBE, _exchange_slice, _quiet_model_log, _scapy_pinned
from tools.native_evidence import measured


def _ble_att_exchange(n):
    """Carry one observation through the pinned Bluetooth attribute protocol model and dissect it again."""
    from scapy.layers.bluetooth import (HCI_Hdr,HCI_ACL_Hdr,L2CAP_Hdr,ATT_Hdr,ATT_Read_Request,ATT_Read_Response,
                                        ATT_Write_Request,ATT_Handle_Value_Notification,ATT_Read_Blob_Request,
                                        ATT_Error_Response,ATT_Exchange_MTU_Request,ATT_Exchange_MTU_Response,
                                        SM_Hdr,SM_Pairing_Request)
    _scapy_pinned("ble_att_u32")
    le=n.to_bytes(4,"little")

    def carrier(opcode,payload):
        return HCI_Hdr()/HCI_ACL_Hdr(connection_handle=0x0040)/L2CAP_Hdr(cid=4)/ATT_Hdr(opcode=opcode)/payload

    if [f.name for f in ATT_Read_Request.fields_desc]!=["gatt_handle"]:
        fail("native","the pinned read request now carries fields other than the attribute handle, so the observation would travel in a request; the recorded layout needs re-measurement")
    rq=bytes(carrier(0x0A,ATT_Read_Request(gatt_handle=0x0012)))
    if rq!=bytes.fromhex("0240000700030004000a1200"):
        fail("native",f"a read request for the reviewed handle serialises to {rq.hex()} rather than the reviewed twelve-octet frame")
    drq=HCI_Hdr(rq)
    if bytes(drq)!=rq:fail("native","the dissected read request does not re-serialise byte-for-byte")
    if (drq[L2CAP_Hdr].len,drq[HCI_ACL_Hdr].len)!=(3,7):
        fail("native",f"the read request frame reports channel length {drq[L2CAP_Hdr].len} and acl length {drq[HCI_ACL_Hdr].len} rather than three and seven")
    if drq[ATT_Read_Request].getfieldval("gatt_handle")!=0x0012:
        fail("native","the dissected read request does not report the reviewed attribute handle")
    rs=bytes(carrier(0x0B,ATT_Read_Response(value=le)))
    if len(rs)!=14:fail("native",f"a read response carrying four octets is {len(rs)} bytes rather than fourteen")
    if rs[9]!=0x0B:fail("native",f"the response opcode byte is {rs[9]:#04x} rather than 0x0b")
    if rs[10:]!=le:fail("native",f"the observation is carried as {rs[10:].hex()} rather than the little-endian four octets {le.hex()}")
    with _quiet_model_log():
        drs=HCI_Hdr(rs)
    if bytes(drs)!=rs:fail("native","the dissected read response does not re-serialise byte-for-byte")
    if drs[L2CAP_Hdr].len!=5:fail("native",f"the read response reports channel length {drs[L2CAP_Hdr].len} rather than five")
    got=bytes(drs[ATT_Read_Response].getfieldval("value"))
    if got!=le or int.from_bytes(got,"little")!=n:
        fail("native",f"the dissected response reports {got.hex()} rather than the observation {le.hex()}")
    unusable=[]
    dissected=0
    for cut in (9,10,11,12,13):
        with _quiet_model_log():
            try:
                part=HCI_Hdr(rs[:cut])
            except BROKEN_PROBE as exc:
                fail("native",f"dissecting a {cut}-octet prefix raised {type(exc).__name__}: {exc} before the pinned model answered")
            except Exception as exc:
                unusable.append((cut,type(exc).__name__))
                continue
        dissected+=1
        if part.haslayer(ATT_Read_Response) and bytes(part[ATT_Read_Response].getfieldval("value"))==le:
            fail("native",f"a {cut}-octet prefix of the response already reports the whole observation")
    # The loop is evidence only if the pinned model built anything from a prefix at all: a cut that
    # never dissects turns every check inside it into a pass without the slice measuring anything.
    if not dissected:
        fail("native",f"no prefix of the response dissected, the refusals were {unusable}")
    wr=bytes(carrier(0x12,ATT_Write_Request(gatt_handle=0x0026,data=le)))
    if len(wr)!=16 or wr[9]!=0x12 or wr[10:12]!=bytes.fromhex("2600") or wr[12:]!=le:
        fail("native",f"a write request for the reviewed handle serialises to {wr.hex()} rather than a sixteen-octet frame with opcode 0x12, the handle little-endian at octets ten and eleven and the observation last")
    dwr=HCI_Hdr(wr)[ATT_Write_Request]
    if bytes(dwr.getfieldval("data"))!=le:
        fail("native","the dissected write request does not carry the observation")
    if dwr.getfieldval("gatt_handle")!=0x0026:
        fail("native","the dissected write request does not report the reviewed attribute handle")
    nt=bytes(carrier(0x1B,ATT_Handle_Value_Notification(gatt_handle=0x0018,value=le)))
    if len(nt)!=16 or nt[9]!=0x1B or nt[10:12]!=bytes.fromhex("1800") or nt[12:]!=le:
        fail("native",f"a handle-value notification serialises to {nt.hex()} rather than a sixteen-octet frame with opcode 0x1b, the notified handle little-endian at octets ten and eleven and the observation last")
    if int.from_bytes(bytes(HCI_Hdr(nt)[ATT_Handle_Value_Notification].getfieldval("value")),"little")!=n:
        fail("native","the dissected notification does not carry the observation")
    mr=bytes(carrier(0x02,ATT_Exchange_MTU_Request(mtu=247)))
    msr=bytes(carrier(0x03,ATT_Exchange_MTU_Response(mtu=247)))
    if mr!=bytes.fromhex("02400007000300040002f700") or msr!=bytes.fromhex("02400007000300040003f700"):
        fail("native",f"the mtu exchange serialises to {mr.hex()} and {msr.hex()} rather than the reviewed twelve-octet pair")
    if (HCI_Hdr(mr)[ATT_Exchange_MTU_Request].getfieldval("mtu"),HCI_Hdr(msr)[ATT_Exchange_MTU_Response].getfieldval("mtu"))!=(247,247):
        fail("native","the dissected mtu exchange does not report the reviewed maximum transport unit")
    bl=bytes(carrier(0x0C,ATT_Read_Blob_Request(gatt_handle=0x0012,offset=0x1234)))
    if bl!=bytes.fromhex("0240000900050004000c12003412"):
        fail("native",f"a blob read serialises to {bl.hex()} rather than the reviewed fourteen-octet frame")
    if HCI_Hdr(bl)[ATT_Read_Blob_Request].getfieldval("offset")!=0x1234:
        fail("native","the dissected blob read does not report the reviewed offset")
    er=bytes(carrier(0x01,ATT_Error_Response(request=0x0A,handle=0x0018,ecode=5)))
    if er!=bytes.fromhex("024000090005000400010a180005"):
        fail("native",f"an error response serialises to {er.hex()} rather than the reviewed fourteen-octet frame")
    der=HCI_Hdr(er)[ATT_Error_Response]
    if (der.getfieldval("request"),der.getfieldval("handle"),der.getfieldval("ecode"))!=(0x0A,0x0018,5):
        fail("native",f"the dissected error response reports the failed request {der.getfieldval('request')!r}, handle {der.getfieldval('handle')!r} and code {der.getfieldval('ecode')!r}")
    wide=bytes(carrier(0x0B,ATT_Read_Response(value=le+b"\x00")))
    if len(wide)!=15 or bytes(HCI_Hdr(wide)[ATT_Read_Response].getfieldval("value"))!=le+b"\x00":
        fail("native",f"the pinned model now constrains the attribute value width, reporting {len(wide)} octets; the recorded five-octet acceptance needs re-measurement")
    empty=bytes(carrier(0x0B,ATT_Read_Response(value=b"")))
    if empty.hex()!="0240000500010004000b":
        fail("native",f"an empty attribute value serialises to {empty.hex()} rather than the reviewed ten-octet frame")
    if HCI_Hdr(empty).haslayer(ATT_Read_Response):
        fail("native","the pinned model now dissects an empty attribute value into a read response; the recorded divergence needs re-measurement")
    for op in (0x00,0x1F,0x7F,0x80,0xFF):
        blob=bytes(carrier(op,ATT_Read_Response(value=le)))
        if len(blob)!=14:fail("native",f"opcode {op:#04x} serialises to {len(blob)} octets rather than fourteen")
        dd=HCI_Hdr(blob)
        if dd[ATT_Hdr].opcode!=op:fail("native",f"opcode {op:#04x} dissects back as {dd[ATT_Hdr].opcode:#04x}")
        if dd[ATT_Hdr].payload.name!="Raw" or dd.haslayer(ATT_Read_Response):
            fail("native",f"opcode {op:#04x} now binds to {dd[ATT_Hdr].payload.name}; the recorded unbound framing needs re-measurement")
    over=bytes(HCI_ACL_Hdr(connection_handle=4096))
    if over!=bytes(4):
        fail("native",f"a thirteen-bit connection handle now serialises to {over.hex()}; the recorded silent zeroing needs re-measurement")
    sm=SM_Hdr()/SM_Pairing_Request(iocap="KeyboardOnly",oob="Not Present",authentication=0x04,max_key_size=16,
                                   initiator_key_distribution=0x03,responder_key_distribution=0x01)
    bs=bytes(sm)
    if bs.hex()!="01020004100301":
        fail("native",f"a pairing request serialises to {bs.hex()} rather than the reviewed seven-octet frame")
    dsm=SM_Hdr(bs)
    if bytes(dsm)!=bs:fail("native","the dissected pairing request does not re-serialise byte-for-byte")
    if dsm.payload.name!="Pairing Request":fail("native",f"the dissected security-manager payload is named {dsm.payload.name}")
    if (dsm.payload.getfieldval("iocap"),dsm.payload.getfieldval("max_key_size"),
        dsm.payload.getfieldval("authentication"),dsm.payload.getfieldval("initiator_key_distribution"),
        dsm.payload.getfieldval("responder_key_distribution"))!=(2,16,4,3,1):
        fail("native",f"the dissected pairing request reports iocap {dsm.payload.getfieldval('iocap')!r} and key distribution {dsm.payload.getfieldval('initiator_key_distribution')!r}/{dsm.payload.getfieldval('responder_key_distribution')!r}")
    for label,act in (("a 9-bit attribute opcode",lambda:bytes(ATT_Hdr(opcode=256))),
                      ("a negative attribute opcode",lambda:bytes(ATT_Hdr(opcode=-1))),
                      ("a 17-bit attribute handle",lambda:bytes(ATT_Read_Request(gatt_handle=65536))),
                      ("a negative attribute handle",lambda:bytes(ATT_Read_Request(gatt_handle=-1))),
                      ("a 17-bit channel length",lambda:bytes(L2CAP_Hdr(cid=4,len=65536))),
                      ("a 17-bit maximum transport unit",lambda:bytes(ATT_Exchange_MTU_Request(mtu=65536))),
                      ("a 17-bit blob offset",lambda:bytes(ATT_Read_Blob_Request(offset=65536))),
                      ("a 9-bit key size",lambda:bytes(SM_Pairing_Request(max_key_size=256)))):
        refused=False
        try:
            act()
        except ValueError:
            refused=True
        if not refused:
            fail("native",f"{label} was accepted by the pinned model rather than refused")
    measured("ble_att_u32","the Bluetooth attribute frames the pinned model built from the observation and dissected again",n,
             observation_octets=len(le),read_request_octets=len(rq),read_response_octets=len(rs),
             response_opcode=rs[9],write_request_octets=len(wr),notification_octets=len(nt),
             mtu_exchange_octets=(len(mr),len(msr)),blob_read_octets=len(bl),error_response_octets=len(er),
             wide_value_octets=len(wide),empty_value_octets=len(empty),pairing_request_octets=len(bs),
             prefix_dissections=dissected,prefix_refusals=len(unusable))

def ble_att_u32(contract,p,value):
    """Encode and dissect one observation with the pinned Bluetooth attribute protocol model."""
    return _exchange_slice(contract,p,value,"ble_att_u32")
