"""Industrial Ethernet slices: EtherCAT datagram, IEEE 1588 PTPv2, EtherNet/IP CIP, PROFINET DCP/RT, IEEE 802.1Q TSN frame.

This module owns 5 of the 50 native profiles: ethercat_dlpdu_u32, ptp_v2_timing_u32, enip_tcp_cip_u32, profinet_dcp_rtc_u32, tsn_8021q_frame_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from oaif.contract import fail
from tools.native_ceremony import _dissected_as_message, _exchange_slice, _quiet_model_log, _refused, _scapy_pinned
from tools.native_evidence import measured


def _ethercat_exchange(n):
    """Carry one observation through the pinned EtherCAT datagram model and dissect it again."""
    from scapy.contrib.ethercat import EtherCat,EtherCatLRD,EtherCatLWR,EtherCatLRW,EtherCatFPRD
    from scapy.layers.l2 import Ether
    _scapy_pinned("ethercat_dlpdu_u32")
    data=list(n.to_bytes(4,"big"))
    b=bytes(EtherCatLRD(adr=0x00010002,idx=2,data=data))
    if len(b)!=16:fail("native",f"the encoded datagram is {len(b)} bytes rather than a ten-byte header plus four data bytes plus a working counter")
    if (b[0],b[1])!=(0x0a,2):fail("native",f"the datagram opens with {b[:2].hex()} rather than the logical-read command and the reviewed index")
    if b[2:6]!=(0x00010002).to_bytes(4,"little"):fail("native",f"the logical address is encoded {b[2:6].hex()} rather than little-endian")
    if int.from_bytes(b[6:8],"little")&0x7FF!=4:fail("native","the datagram length field does not carry the four data bytes")
    if b[10:14]!=bytes(data):fail("native","the observation is not carried in the data region of the datagram")
    if b[14:16]!=bytes(2):fail("native","the working counter is not the zero written by the pinned model")
    if bytes(EtherCatLRD(adr=0x00010002,idx=2,data=data))!=b:fail("native","encoding the same datagram twice produced different bytes")
    q=EtherCatLRD(b)
    if bytes(q)!=b:fail("native","the dissected datagram does not re-serialise byte-for-byte")
    fields=tuple(q.getfieldval(f.name) for f in EtherCatLRD.fields_desc)
    if fields!=(0x0a,2,0x00010002,4,0,0,0,0,data,0):fail("native",f"the dissected datagram fields are {fields!r}")
    for cls,cmd in ((EtherCatLWR,0x0b),(EtherCatLRW,0x0c)):
        bb=bytes(cls(adr=0x00010002,idx=2,data=data))
        if bb[0]!=cmd:fail("native",f"{cls.__name__} serialises command {bb[0]:#06x} rather than {cmd:#06x}")
        if bb[10:14]!=bytes(data):fail("native",f"{cls.__name__} does not carry the observation")
        if bytes(cls(bb))!=bb:fail("native",f"{cls.__name__} does not re-serialise byte-for-byte")
    fp=bytes(EtherCatFPRD(adp=1,ado=0x0120,idx=2,data=data))
    if fp[:2]!=bytes.fromhex("0402"):fail("native",f"a physical-read datagram opens with {fp[:2].hex()} rather than command 0x04 and the reviewed index")
    if fp[2:6]!=bytes.fromhex("01002001"):fail("native",f"the physical address encodes as {fp[2:6].hex()} rather than the little-endian node and offset pair")
    if fp[10:14]!=bytes(data):fail("native","the physical-read datagram does not carry the observation")
    if bytes(EtherCatFPRD(fp))!=fp:fail("native","the dissected physical-read datagram does not re-serialise byte-for-byte")
    frame=bytes(Ether(dst="ff:ff:ff:ff:ff:ff",src="02:02:03:04:05:06",type=0x88A4)/EtherCat()/EtherCatLRD(adr=0x00010002,idx=2,data=data))
    if len(frame)!=60:fail("native",f"the Ethernet frame carrying the datagram is {len(frame)} bytes rather than 60")
    if frame[12:14]!=bytes.fromhex("88a4"):fail("native","the frame does not carry the EtherCAT ethertype")
    with _quiet_model_log():
        carried=Ether(frame)
        if carried[EtherCat].length!=16:fail("native",f"the datagram list header reports length {carried[EtherCat].length}")
        if bytes(carried)!=frame:fail("native","the dissected frame does not re-serialise byte-for-byte")
        if carried[EtherCatLRD].getfieldval("data")!=data:fail("native","the dissected frame does not carry the observation")
        chained=bytes(Ether(dst="ff:ff:ff:ff:ff:ff",src="02:02:03:04:05:06",type=0x88A4)/EtherCat()/
                      (EtherCatLRD(adr=1,idx=1,data=[1,2,3,4])/EtherCatLWR(adr=2,idx=2,data=[5,6,7,8])))
        if Ether(chained)[EtherCat].length!=32:fail("native","two chained datagrams are not covered by one thirty-two-byte datagram list header")
        if bytes(Ether(chained))!=chained:fail("native","the dissected chained frame does not re-serialise byte-for-byte")
    narrow=len(bytes(EtherCatLRD(adr=0,idx=0,data=[])))
    widest=len(bytes(EtherCatLRD(adr=0xFFFFFFFF,idx=255,data=[255]*16)))
    if (narrow,widest)!=(12,28):fail("native",f"an empty datagram is {narrow} bytes and a full one {widest} bytes")
    for label,build in (
        ("a 33-bit logical address",lambda:bytes(EtherCatLRD(adr=0x100000000,idx=1,data=[1]))),
        ("a data byte beyond 255",lambda:bytes(EtherCatLRD(adr=1,idx=1,data=[256]))),
        ("an interrupt request beyond 16 bits",lambda:bytes(EtherCatLRD(adr=1,idx=1,irq=65536,data=[1]))),
        ("a negative working counter",lambda:bytes(EtherCatLRD(adr=1,idx=1,wkc=-1,data=[1]))),
        ("a command byte beyond 255",lambda:bytes(EtherCatLRD(adr=1,idx=1,_cmd=256,data=[1]))),
        ("an index beyond 255",lambda:bytes(EtherCatLRD(adr=1,idx=256,data=[1])))):
        refused=False
        try:
            build()
        except ValueError:
            refused=True
        if not refused:
            fail("native",f"{label} was accepted by the pinned model rather than refused")
    if not _refused(lambda: bytes(EtherCat()),"scapy"):
        fail("native","a datagram list header with no Ethernet layer was encoded rather than refused")
    if _dissected_as_message(EtherCatLRD,b[:12],"data",data):fail("native","a datagram truncated inside its declared length was dissected with its data intact")
    measured("ethercat_dlpdu_u32","the dissected EtherCatLRD datagram and the Ethernet frame carrying it",n,
        datagram_octets=len(b),logical_address_octets=b[2:6].hex(),
        declared_data_length=int.from_bytes(b[6:8],"little")&0x7FF,working_counter_octets=b[14:16].hex(),
        frame_octets=len(frame),datagram_list_length=carried[EtherCat].length,
        chained_datagram_octets=len(chained),empty_datagram_octets=narrow,full_datagram_octets=widest,
        reserialises_byte_for_byte=bytes(q)==b)

def ethercat_dlpdu_u32(contract,p,value):
    """Encode and dissect one observation with the pinned EtherCAT datagram model."""
    return _exchange_slice(contract,p,value,"ethercat_dlpdu_u32")


def _ptp_exchange(n):
    """Carry one observation through the pinned IEEE 1588 PTPv2 message model and dissect it again."""
    from scapy.contrib.ptp_v2 import PTP
    from scapy.layers.inet import UDP
    _scapy_pinned("ptp_v2_timing_u32")
    b=bytes(PTP(messageType="Sync",domainNumber=0,clockIdentity=0x0011223344556677,portNumber=1,
                sequenceId=7,controlField="Sync",originTimestamp_seconds=0x010203040506,
                originTimestamp_nanoseconds=n))
    if len(b)!=44:fail("native",f"a Sync message is {len(b)} octets rather than 44")
    if b[:4].hex()!="0002002c":fail("native",f"the Sync header opens with {b[:4].hex()} rather than transportSpecific 0, type Sync, version 2 and an auto-filled forty-four-octet length")
    if b[28:32].hex()!="00010007":fail("native","the port and sequence identifiers are not the reviewed pair")
    if b[40:].hex()!=f"{n:08x}":fail("native","the Sync origin timestamp does not carry the observation as its nanoseconds")
    d=PTP(b)
    if d.messageLength!=44:fail("native",f"the dissected Sync declares messageLength {d.messageLength}")
    if d.messageType!=0:fail("native",f"the dissected Sync carries message type {d.messageType}")
    if d.originTimestamp_seconds!=0x010203040506 or d.originTimestamp_nanoseconds!=n:
        fail("native","the dissected Sync origin timestamp differs from the reviewed seconds and the observation nanoseconds")
    if (d.clockIdentity,d.portNumber,d.sequenceId,d.controlField,d.domainNumber)!=(0x0011223344556677,1,7,0,0):
        fail("native",f"the dissected Sync header is {(d.clockIdentity,d.portNumber,d.sequenceId,d.controlField,d.domainNumber)!r}")
    if bytes(d)!=b:fail("native","the dissected Sync does not re-serialise byte-for-byte")
    follow=bytes(PTP(messageType="Follow_Up",sequenceId=8,preciseOriginTimestamp_seconds=0x010203040506,
                     preciseOriginTimestamp_nanoseconds=n))
    if len(follow)!=44:fail("native",f"a Follow Up message is {len(follow)} octets rather than 44")
    if PTP(follow).messageType!=0x08 or PTP(follow).preciseOriginTimestamp_nanoseconds!=n:
        fail("native","the Follow Up precise origin timestamp does not carry the observation")
    announce=bytes(PTP(messageType="Announce",sequenceId=9,currentUtcOffset=37,grandmasterIdentity=0x1122))
    if len(announce)!=64:fail("native",f"an Announce message with its grandmaster block is {len(announce)} octets rather than 64")
    if PTP(announce).currentUtcOffset!=37 or PTP(announce).grandmasterIdentity!=0x1122:
        fail("native","the Announce grandmaster fields do not dissect back")
    carried=UDP(bytes(UDP(sport=319,dport=319)/PTP(messageType="Sync",sequenceId=7,
                originTimestamp_seconds=0x010203040506,originTimestamp_nanoseconds=n)))
    if not carried.haslayer(PTP):fail("native","the pinned model does not bind the message to the event port 319")
    if carried[PTP].originTimestamp_nanoseconds!=n:fail("native","the observation is lost when the message is carried over UDP")
    for label,kw in (("a 33-bit nanosecond field",{"originTimestamp_nanoseconds":2**32}),
                     ("a 65-bit clock identity",{"clockIdentity":2**64}),
                     ("a 17-bit sequence identifier",{"sequenceId":65536}),
                     ("a negative domain number",{"domainNumber":-1})):
        refused=False
        try:
            bytes(PTP(**kw))
        except ValueError:
            refused=True
        if not refused:
            fail("native",f"{label} was accepted by the pinned model rather than refused")
    for cut in (20,34,40):
        if _dissected_as_message(PTP,b[:cut],"originTimestamp_nanoseconds",n):
            fail("native",f"a Sync truncated to {cut} octets still reported the observation")
    if PTP(b).getfieldval("version")!=2:fail("native","the reviewed two-step version field does not survive dissection")
    masked=bytes(PTP(messageType=16))
    if masked[0]!=0:fail("native",f"an out-of-range message type encoded as {masked[0]:#04x}; the pinned four-bit field is documented to mask rather than refuse")
    measured("ptp_v2_timing_u32","the dissected PTPv2 Sync, Follow Up and Announce messages and their UDP carriage",n,
        sync_octets=len(b),header_opening=b[:4].hex(),port_and_sequence_octets=b[28:32].hex(),
        dissected_message_length=d.messageLength,dissected_clock_identity=d.clockIdentity,
        dissected_sequence_id=d.sequenceId,follow_up_octets=len(follow),announce_octets=len(announce),
        udp_carried_octets=len(carried),out_of_range_type_octet=masked[0],
        reserialises_byte_for_byte=bytes(d)==b)

def ptp_v2_timing_u32(contract,p,value):
    """Encode and dissect one observation with the pinned IEEE 1588 PTPv2 message model."""
    return _exchange_slice(contract,p,value,"ptp_v2_timing_u32")


def _enip_exchange(n):
    """Carry one observation through the pinned EtherNet/IP encapsulation and CIP item model."""
    from scapy.contrib.enipTCP import ENIPTCP,ENIPRegisterSession,ENIPSendUnitData,ItemData
    from scapy.layers.inet import IP,TCP
    _scapy_pinned("enip_tcp_cip_u32")
    item=n.to_bytes(4,"big")
    reg=bytes(ENIPTCP(commandId=0x65,length=None,session=0,status=0)/ENIPRegisterSession(protocolVersion=1,options=0))
    if len(reg)!=28:fail("native",f"a Register Session request is {len(reg)} octets rather than 28")
    if reg[:4].hex()!="65000400":fail("native",f"the Register Session header opens with {reg[:4].hex()} rather than command 0x0065 with a four-octet command payload")
    dr=ENIPTCP(reg)
    if dr.commandId!=0x65 or dr.length!=4:fail("native",f"the dissected header is command {dr.commandId:#06x} length {dr.length}")
    if dr.payload.name!="ENIPRegisterSession" or dr.payload.getfieldval("protocolVersion")!=1:
        fail("native",f"the command payload dissects as {dr.payload.name}")
    if bytes(dr)!=reg:fail("native","the dissected Register Session request does not re-serialise byte-for-byte")
    off=bytes(ENIPTCP(commandId=0x66,length=None,session=0x1234,status=0))
    if len(off)!=24 or ENIPTCP(off).length!=0:fail("native",f"an Unregister Session request is {len(off)} octets declaring length {ENIPTCP(off).length}")
    unit=ENIPTCP(commandId=0x70,length=None,session=0xABCD,status=0,senderContext=0x1122334455667788)/ \
         ENIPSendUnitData(interface=0,timeout=0,items=[ItemData(typeId=0x00a1,length=4,data=b"\x02\x00\x00\x00"),
                                                       ItemData(typeId=0x00b1,length=4,data=item)])
    bu=bytes(unit)
    if len(bu)!=48:fail("native",f"a two-item Send Unit Data frame is {len(bu)} octets rather than 48")
    du=ENIPTCP(bu)
    if du.length!=24:fail("native",f"the Send Unit Data header declares {du.length} command octets rather than 24")
    if du.session!=0xABCD or du.senderContext!=0x1122334455667788:
        fail("native","the session and sender context do not survive dissection")
    if [i.typeId for i in du.payload.items]!=[0x00a1,0x00b1]:
        fail("native",f"the item list dissects as {[i.typeId for i in du.payload.items]!r}")
    if du.payload.items[1].data!=item:fail("native","the connected data item does not carry the observation back")
    if bu[-4:]!=n.to_bytes(4,"little"):fail("native",f"the connected data item ends with {bu[-4:].hex()} rather than the little-endian observation octets; the pinned item field is expected to reverse the octets it is handed")
    if int.from_bytes(bu[-4:],"little")!=n:fail("native","the observation is not the little-endian value on the wire")
    if bytes(du)!=bu:fail("native","the dissected Send Unit Data frame does not re-serialise byte-for-byte")
    over=IP(bytes(IP(src="192.0.2.10",dst="192.0.2.20")/TCP(dport=44818)/unit))
    if not over.haslayer(ENIPTCP):fail("native","the pinned model does not bind the encapsulation to TCP port 44818")
    if over[ENIPTCP].commandId!=0x70:fail("native","the carried command is not Send Unit Data")
    loose=bytes(ItemData(typeId=0x00b1,length=40,data=item))
    if len(loose)!=8:fail("native",f"an item declaring forty octets serialised to {len(loose)}; the pinned model is documented not to reconcile the declared length")
    for label,kw in (("a 17-bit command identifier",{"commandId":65536}),
                     ("a 33-bit session handle",{"session":2**32}),
                     ("a 33-bit status",{"status":2**32})):
        refused=False
        try:
            bytes(ENIPTCP(length=0,**kw))
        except ValueError:
            refused=True
        if not refused:
            fail("native",f"{label} was accepted by the pinned model rather than refused")
    for cut in (4,20):
        if _dissected_as_message(ENIPTCP,bu[:cut],"length",24):
            fail("native",f"a frame truncated to {cut} octets still reported its command length")
    measured("enip_tcp_cip_u32","the dissected ENIPTCP Register Session, Unregister Session and two-item Send Unit Data frames",n,
        register_session_octets=len(reg),dissected_command_id=dr.commandId,dissected_command_length=dr.length,
        unregister_session_octets=len(off),send_unit_data_octets=len(bu),declared_command_octets=du.length,
        session_handle=du.session,sender_context=du.senderContext,
        item_type_ids=[i.typeId for i in du.payload.items],oversized_item_octets=len(loose),
        reserialises_byte_for_byte=bytes(du)==bu)

def enip_tcp_cip_u32(contract,p,value):
    """Encode and dissect one observation with the pinned EtherNet/IP and CIP item model."""
    return _exchange_slice(contract,p,value,"enip_tcp_cip_u32")


def _profinet_exchange(n):
    """Carry one observation through the pinned PROFINET IO real-time and DCP models."""
    from scapy.config import conf
    from scapy.contrib.pnio import ProfinetIO,PNIORealTimeCyclicPDU,i2s_frameid
    from scapy.contrib.pnio_dcp import ProfinetDCP,DCPNameOfStationBlock,MIN_PACKET_LENGTH
    from scapy.layers.l2 import Ether
    _scapy_pinned("profinet_dcp_rtc_u32")
    src,dst="02:00:00:00:00:01","ff:ff:ff:ff:ff:ff"
    data=f"{n:08x}"
    key=(src,dst,0x082E)
    raw_type=PNIORealTimeCyclicPDU.build_fixed_len_raw_type(4)
    frame=None
    try:
        conf.contribs["PNIO_RTC"][key]=[raw_type]
        frame=bytes(Ether(dst=dst,src=src)/ProfinetIO(frameID=0x082E)/PNIORealTimeCyclicPDU(
            data=[raw_type(data=bytes.fromhex(data))],cycleCounter=7,dataStatus=0x35,transferStatus=0))
    finally:
        conf.contribs["PNIO_RTC"].pop(key,None)
    if len(frame)!=24:fail("native",f"the cyclic real-time frame is {len(frame)} octets rather than 24")
    if frame[:14].hex()!="ffffffffffff0200000000018892":fail("native",f"the frame opens with {frame[:14].hex()} rather than the reviewed addresses and the PROFINET ethertype")
    if frame[14:16].hex()!="082e":fail("native","the frame does not carry the reviewed real-time frame identifier")
    if frame[16:20].hex()!=data:fail("native","the cyclic data does not carry the observation")
    if frame[20:].hex()!="00073500":fail("native",f"the trailing cycle, data and transfer status octets are {frame[20:].hex()}")
    back=Ether(frame)
    if not back.haslayer(PNIORealTimeCyclicPDU):fail("native","the pinned model does not bind a cyclic payload to a real-time class 3 frame identifier")
    pdu=back[PNIORealTimeCyclicPDU]
    if pdu.getfieldval("cycleCounter")!=7 or pdu.getfieldval("transferStatus")!=0:
        fail("native","the cycle counter and transfer status do not dissect back")
    if [bytes(x) for x in pdu.getfieldval("data")]!=[bytes.fromhex(data)]:
        fail("native","the registered data layout does not recover the observation")
    if str(pdu.getfieldval("dataStatus"))!="primary+validData+run+no_problem":
        fail("native",f"the data status flags dissect as {pdu.getfieldval('dataStatus')}")
    if bytes(back)!=frame:fail("native","the dissected real-time frame does not re-serialise byte-for-byte")
    outside=bytes(Ether(dst=dst,src=src)/ProfinetIO(frameID=0x1234)/raw_type(data=bytes.fromhex(data)))
    if Ether(outside).haslayer(PNIORealTimeCyclicPDU):
        fail("native","a frame identifier outside every real-time class range was given a cyclic payload")
    if i2s_frameid(0xFEFE)!="DCP-Identify-ReqPDU" or i2s_frameid(0xFEFF)!="DCP-Identify-ResPDU":
        fail("native","the discovery frame identifiers do not name themselves")
    if not str(i2s_frameid(0x082E)).startswith("RT_CLASS_3"):
        fail("native",f"frame identifier 0x082e names itself {i2s_frameid(0x082E)!r}")
    ident=bytes(Ether(dst=dst,src=src)/ProfinetIO(frameID=0xFEFE)/ProfinetDCP(
        service_id=0x05,service_type=0x00,xid=n,option=0xFF,sub_option=0xFF,dcp_data_length=4))
    if MIN_PACKET_LENGTH!=44:fail("native",f"the pinned minimum discovery protocol data unit is {MIN_PACKET_LENGTH} octets rather than 44")
    if len(ident)!=14+2+MIN_PACKET_LENGTH:fail("native",f"the identify request is {len(ident)} octets rather than the reviewed padded frame")
    din=Ether(ident)[ProfinetDCP]
    if din.service_id!=5 or din.service_type!=0 or din.xid!=n:
        fail("native","the discovery identify request does not carry the reviewed service and transaction identifier")
    if din.getfieldval("option")!=0xFF or din.getfieldval("sub_option")!=0xFF:
        fail("native","the identify request does not select all option entries")
    if bytes(Ether(ident))!=ident:fail("native","the dissected identify request does not re-serialise byte-for-byte")
    resp=bytes(Ether(dst=dst,src=src)/ProfinetIO(frameID=0xFEFF)/ProfinetDCP(
        service_id=0x05,service_type=0x01,xid=n)/DCPNameOfStationBlock(name_of_station="ioc-000001"))
    dresp=Ether(resp)[ProfinetDCP]
    blocks=dresp.getfieldval("dcp_blocks")
    if not blocks or type(blocks[0]).__name__!="DCPNameOfStationBlock":
        fail("native",f"the response blocks dissect as {[type(b).__name__ for b in blocks]}")
    if blocks[0].getfieldval("name_of_station")!=b"ioc-000001":
        fail("native","the response does not carry the station name")
    if len(blocks)!=2 or type(blocks[1]).__name__!="Raw":
        fail("native",f"the padded tail of the response dissects as {[type(b).__name__ for b in blocks]}")
    if dresp.getfieldval("dcp_data_length")!=17:fail("native",f"the response declares {dresp.getfieldval('dcp_data_length')} data octets rather than 17")
    if bytes(Ether(resp))!=resp:fail("native","the dissected response does not re-serialise byte-for-byte")
    named=bytes(ProfinetDCP(service_id=0x04,service_type=0x00,xid=n,option=0x02,sub_option=0x02,
                            dcp_block_length=12,block_qualifier=1,name_of_station="ioc-000002",reserved=0))
    dset=ProfinetDCP(named)
    if len(named)!=MIN_PACKET_LENGTH:fail("native",f"a bare Set request is {len(named)} octets rather than the padded minimum")
    if dset.getfieldval("name_of_station")!=b"ioc-000002" or dset.getfieldval("block_qualifier")!=1:
        fail("native","the Set request name and block qualifier do not dissect back")
    if dset.getfieldval("dcp_data_length")!=0:
        fail("native",f"the pinned request path now fills the data length, reporting {dset.getfieldval('dcp_data_length')} rather than the recorded zero")
    addressed=bytes(ProfinetDCP(service_id=0x04,service_type=0x00,xid=n,option=0x01,sub_option=0x02,
                                mac="02:00:00:00:00:01",ip="192.0.2.5",netmask="255.255.255.0",gateway="192.0.2.1"))
    dip=ProfinetDCP(addressed)
    if (dip.getfieldval("ip"),dip.getfieldval("netmask"),dip.getfieldval("gateway"))!=("192.0.2.5","255.255.255.0","192.0.2.1"):
        fail("native","the reviewed network parameter block does not dissect back")
    if dip.getfieldval("mac")!="00:00:00:00:00:00":
        fail("native",f"the pinned model now recovers the media access address, reporting {dip.getfieldval('mac')}; the recorded divergence needs re-measurement")
    suite=bytes(ProfinetDCP(service_id=0x04,service_type=0x00,xid=n,option=0x01,sub_option=0x03,
                            ip="192.0.2.6",netmask="255.255.255.0",gateway="192.0.2.1",
                            dnsaddr=["192.0.2.53","192.0.2.54","0.0.0.0","0.0.0.0"]))
    if ProfinetDCP(suite).getfieldval("dnsaddr")!=["192.0.2.53","192.0.2.54","0.0.0.0","0.0.0.0"]:
        fail("native","the full network suite block does not carry the name server list")
    if bytes(ProfinetDCP(suite))!=suite:fail("native","the full network suite block does not re-serialise byte-for-byte")
    for label,act in (("a 17-bit frame identifier",lambda:bytes(ProfinetIO(frameID=65536))),
                      ("a negative frame identifier",lambda:bytes(ProfinetIO(frameID=-1))),
                      ("a 9-bit service identifier",lambda:bytes(ProfinetDCP(service_id=256))),
                      ("a 33-bit transaction identifier",lambda:bytes(ProfinetDCP(xid=2**32))),
                      ("a 17-bit cycle counter",lambda:bytes(PNIORealTimeCyclicPDU(cycleCounter=65536)))):
        refused=False
        try:
            act()
        except ValueError:
            refused=True
        if not refused:
            fail("native",f"{label} was accepted by the pinned model rather than refused")
    long_name=bytes(DCPNameOfStationBlock(name_of_station="x"*40))
    if len(long_name)<=40:fail("native",f"the pinned name block trimmed a forty-octet station name to {len(long_name)} octets; the recorded divergence needs re-measurement")
    measured("profinet_dcp_rtc_u32","the dissected PROFINET real-time cyclic frame and the DCP identify, set and response blocks",n,
        cyclic_frame_octets=len(frame),ethertype_octets=frame[12:14].hex(),frame_identifier_octets=frame[14:16].hex(),
        status_octets=frame[20:].hex(),dissected_cycle_counter=pdu.getfieldval("cycleCounter"),
        pinned_minimum_pdu=MIN_PACKET_LENGTH,identify_frame_octets=len(ident),set_request_octets=len(named),
        response_block_count=len(blocks),response_data_length=dresp.getfieldval("dcp_data_length"),
        dissected_network_address=dip.getfieldval("ip"),name_block_octets=len(long_name),
        reserialises_byte_for_byte=bytes(back)==frame)

def profinet_dcp_rtc_u32(contract,p,value):
    """Encode and dissect one observation with the pinned PROFINET IO and DCP models."""
    return _exchange_slice(contract,p,value,"profinet_dcp_rtc_u32")

def _tsn_8021q_frame_exchange(n):
    """Carry one observation through the pinned IEEE 802.1Q priority-tagged frame model, its 802.1ad and 802.1ah tag variants and the IEEE 802.1AB LLDP bridge TLVs."""
    _scapy_pinned("tsn_8021q_frame_u32")
    from scapy.config import conf
    from scapy.layers.l2 import Ether,Dot1Q,Dot1AD,Dot1AH
    from scapy.contrib import lldp
    from scapy.contrib.lldp import LLDPDU,LLDPDUChassisID,LLDPDUPortID,LLDPDUTimeToLive,LLDPDUSystemName,LLDPDUEndOfLLDPDU
    NEAREST="01:80:c2:00:00:0e";CUSTOMER="01:80:c2:00:00:00";NON_TPMR="01:80:c2:00:00:03";SRC="aa:bb:cc:dd:ee:ff"
    tag=n&0xFFFF;prio=(n>>13)&7;dei=(n>>12)&1;vid=n&0xFFF
    isid=n&0xFFFFFF;bprio=(n>>27)&7;bdei=(n>>26)&1;bnca=(n>>25)&1;ttl=n&0xFFFF
    if (conf.ethertypes[0x8100],conf.ethertypes[0x88A8],conf.ethertypes[0x88E7],conf.ethertypes[0x88CC])!=("n_802_1Q","802_1AD","802_1AH","LLDP"):
        fail("native","the pinned ethertype table no longer names the three 802.1 tag ethertypes and the LLDP ethertype as measured, so the frames below are not the reviewed frames")
    if [getattr(f,"sz",None) for f in Dot1Q.fields_desc[:3]]!=[0.375,0.125,1.5]:
        fail("native",f"the priority-code-point, drop-preferred and identifier fields now report {[getattr(f,'sz',None) for f in Dot1Q.fields_desc[:3]]} octet widths rather than three, one and twelve bits")
    if len(bytes(Dot1Q()))!=4 or int(Dot1Q().type)!=0:
        fail("native",f"a bare tag is {len(bytes(Dot1Q()))} octets with its own ethertype field reading {int(Dot1Q().type):#06x}; the measured tag is four octets whose type field stays zero until Ethernet supplies it")
    if (Dot1Q().prio,Dot1Q().dei,Dot1Q().vlan)!=(0,0,1):
        fail("native",f"the tag defaults now report {(Dot1Q().prio,Dot1Q().dei,Dot1Q().vlan)} rather than priority zero, drop-preferred zero and identifier one")
    frame=Ether(dst=NEAREST,src=SRC)/Dot1Q(prio=prio,dei=dei,vlan=vid)
    blob=bytes(frame)
    if len(blob)!=18:
        fail("native",f"the priority-tagged frame is {len(blob)} octets rather than the eighteen octets the reviewed tag adds to an fourteen-octet Ethernet header")
    if blob[12:14]!=b"\x81\x00":
        fail("native",f"the tagged frame carries ethertype {blob[12:14].hex()} rather than the 802.1Q tag ethertype 8100")
    if blob[14:16]!=tag.to_bytes(2,"big"):
        fail("native",f"the tag control information encodes to {blob[14:16].hex()} rather than the observation reduced to sixteen big-endian bits")
    if int(frame.type)!=0x8100:
        fail("native",f"the Ethernet header under the tag reports {int(frame.type):#06x}; the measured binding sets it to the 802.1Q ethertype")
    cut=Ether(blob)
    if (cut[Dot1Q].prio,cut[Dot1Q].dei,cut[Dot1Q].vlan)!=(prio,dei,vid):
        fail("native",f"the dissected tag reports {(cut[Dot1Q].prio,cut[Dot1Q].dei,cut[Dot1Q].vlan)} rather than the reviewed split of the observation into three, one and twelve bits")
    if bytes(cut)!=blob:
        fail("native","the dissected priority-tagged frame does not re-serialise byte-for-byte")
    if (cut.dst,cut.src)!=(NEAREST,SRC):
        fail("native","the IEEE 802.1 bridge-group destination address does not survive dissection")
    for label,kw,shown in (("the reserved identifier zero",{"vlan":0},b"\x00\x00"),
                           ("the highest identifier",{"vlan":4095},b"\x0f\xff"),
                           ("one past the identifier field",{"vlan":4096},b"\x00\x00"),
                           ("twice past the identifier field",{"vlan":8192},b"\x00\x00")):
        wide=bytes(Ether(dst=NEAREST,src=SRC)/Dot1Q(**kw))
        if wide[14:16]!=shown:
            fail("native",f"{label} encodes to {wide[14:16].hex()} rather than {shown.hex()}; the measured twelve-bit field masks silently and offers no reservation check")
    if bytes(Ether(dst=NEAREST,src=SRC)/Dot1Q(prio=8))[14:16]!=b"\x00\x01":
        fail("native",f"priority eight encodes to {bytes(Ether(dst=NEAREST,src=SRC)/Dot1Q(prio=8))[14:16].hex()}; the measured three-bit field masks it to the lowest class rather than refusing it")
    if bytes(Ether(dst=NEAREST,src=SRC)/Dot1Q(prio=-1))[14:16]!=b"\xe0\x01":
        fail("native",f"a negative priority encodes to {bytes(Ether(dst=NEAREST,src=SRC)/Dot1Q(prio=-1))[14:16].hex()}; the measured three-bit field masks minus one to the highest class seven")
    if int(Ether(bytes(Ether(dst=NEAREST,src=SRC)/Dot1Q(dei=2)))[Dot1Q].dei)!=0:
        fail("native","the one-bit drop-preferred field no longer masks a value of two down to zero; the reviewed tagging offers no range refusal")
    service=Ether(dst=NEAREST,src=SRC)/Dot1AD(prio=prio,vlan=vid)
    sbin=bytes(service)
    if sbin[12:14]!=b"\x88\xa8" or len(sbin)!=18:
        fail("native",f"the service tag carries ethertype {sbin[12:14].hex()} in {len(sbin)} octets rather than 88a8 in eighteen")
    qin=Ether(dst=NEAREST,src=SRC)/Dot1AD(prio=1,vlan=7)/Dot1Q(prio=6,vlan=9)
    qbin=bytes(qin)
    if (len(qbin),qbin[12:20].hex())!=(22,"88a820078100c009"):
        fail("native",f"the stacked provider and customer tags encode to {qbin.hex()} in {len(qbin)} octets rather than the reviewed twenty-two octets opening 88a8 2007 8100 c009")
    if (qin[Dot1AD].type,qin[Dot1Q].type)!=(0x8100,0):
        fail("native",f"the stacked tags report inner ethertypes {(hex(qin[Dot1AD].type),hex(qin[Dot1Q].type))}; the measured binding points the service tag at the customer tag and leaves the innermost type zero")
    dq=Ether(qbin)
    if (dq[Dot1AD].vlan,dq[Dot1Q].vlan,dq[Dot1AD].prio,dq[Dot1Q].prio)!=(7,9,1,6) or bytes(dq)!=qbin:
        fail("native","the stacked tags do not dissect back to the reviewed identifiers and priorities")
    back=Ether(dst=NEAREST,src=SRC)/Dot1AH(prio=bprio,dei=bdei,nca=bnca,isid=isid)
    bbin=bytes(back)
    if bbin[12:14]!=b"\x88\xe7" or len(bbin)!=18:
        fail("native",f"the backbone tag carries ethertype {bbin[12:14].hex()} in {len(bbin)} octets rather than 88e7 in eighteen")
    if bbin[14:18]!=bytes([((bprio<<5)|(bdei<<4)|(bnca<<3))])+isid.to_bytes(3,"big"):
        fail("native",f"the backbone tag control information encodes to {bbin[14:18].hex()} rather than the reviewed priority, drop-preferred and not-capable bits followed by the twenty-four-bit service identifier")
    da=Ether(bbin)
    if (da[Dot1AH].prio,da[Dot1AH].dei,da[Dot1AH].nca,da[Dot1AH].isid)!=(bprio,bdei,bnca,isid) or bytes(da)!=bbin:
        fail("native","the dissected backbone tag does not report the reviewed bit split of the observation")
    if bytes(Dot1AH(isid=0x1000000))!=bytes(4):
        fail("native",f"a service identifier one bit too wide encodes to {bytes(Dot1AH(isid=0x1000000)).hex()}; the measured twenty-four-bit field masks it to zero rather than refusing it")
    if int(Ether(bytes(Ether(dst=NEAREST,src=SRC)/Dot1AH(nca=2)))[Dot1AH].nca)!=0:
        fail("native","the one-bit not-capable-of-being-forwarded field no longer masks a value of two to zero")
    if (lldp.LLDP_ETHER_TYPE,lldp.LLDP_NEAREST_BRIDGE_MAC,lldp.LLDP_NEAREST_CUSTOMER_BRIDGE_MAC,lldp.LLDP_NEAREST_NON_TPMR_BRIDGE_MAC)!=(0x88CC,NEAREST,CUSTOMER,NON_TPMR):
        fail("native",f"the pinned model no longer publishes the reviewed bridge-group addresses and LLDP ethertype, reporting {hex(lldp.LLDP_ETHER_TYPE)} with {lldp.LLDP_NEAREST_BRIDGE_MAC}, {lldp.LLDP_NEAREST_CUSTOMER_BRIDGE_MAC} and {lldp.LLDP_NEAREST_NON_TPMR_BRIDGE_MAC}")
    if len(LLDPDU.TYPES)!=10 or sorted(LLDPDU.TYPES)!=[0,1,2,3,4,5,6,7,8,127]:
        fail("native",f"the TLV type table now offers {sorted(LLDPDU.TYPES)} rather than the reviewed ten type numbers")
    if [LLDPDU.TYPES[k] for k in (0,1,2,3,5,127)]!=["end of LLDPDU","chassis id","port id",
                                                     "time to live","system name","organisation specific TLV"]:
        fail("native",f"the TLV type table now names the reviewed identifiers {[LLDPDU.TYPES[k] for k in (0,1,2,3,5,127)]}")
    if conf.contribs["LLDP"].strict_mode() is not True:
        fail("native","the pinned LLDP configuration no longer defaults to strict mode, so the reviewed refusals below would not fire")
    def _du(dst,ttl_value):
        pkt=Ether(dst=dst,src=SRC)/LLDPDUChassisID(subtype=4,id="00:11:22:33:44:55")
        pkt=pkt/LLDPDUPortID(subtype=6,id="eth0")
        pkt=pkt/LLDPDUTimeToLive(ttl=ttl_value)
        pkt=pkt/LLDPDUSystemName(system_name="tsn-bridge")
        return pkt/LLDPDUEndOfLLDPDU()
    pdu=_du(NEAREST,ttl)
    pbin=bytes(pdu)
    if len(pbin)!=60:
        fail("native",f"the discovery frame is {len(pbin)} octets rather than the sixty octets the pinned model pads it to")
    if pbin[14:16]!=b"\x02\x07" or pbin[23:26]!=b"\x04\x05\x06":
        fail("native",f"the chassis and port TLV headers encode to {pbin[14:16].hex()} and {pbin[23:26].hex()} rather than the reviewed type-one length-seven opening and type-two length-five port with subtype six")
    if pbin[30:34]!=b"\x06\x02"+ttl.to_bytes(2,"big"):
        fail("native",f"the time-to-live TLV encodes to {pbin[30:34].hex()} rather than type three, length two and the observation as sixteen big-endian bits")
    if pbin[34:36]!=b"\x0a\x0a" or pbin[46:48]!=b"\x00\x00":
        fail("native",f"the system-name and terminal TLV headers read {pbin[34:36].hex()} and {pbin[46:48].hex()} rather than type five with a ten-octet length and the two zero octets")
    dp=Ether(pbin)
    if dp[LLDPDUTimeToLive].ttl!=ttl or bytes(dp)!=pbin:
        fail("native","the dissected time-to-live does not report the observation or re-serialise byte-for-byte")
    if dp[LLDPDUChassisID].id!="00:11:22:33:44:55" or dp[LLDPDUPortID].id!=b"eth0":
        fail("native","the dissected chassis and port identifiers do not report the reviewed values")
    if dp[LLDPDUSystemName].system_name!=b"tsn-bridge":
        fail("native",f"the dissected system name reports {dp[LLDPDUSystemName].system_name!r} rather than the reviewed bridge name")
    if int(dp.type)!=0x88CC:
        fail("native",f"the Ethernet header under the TLV chain reports {int(dp.type):#06x}; the measured binding sets the LLDP ethertype")
    if len(bytes(_du(CUSTOMER,ttl)))!=60 or len(bytes(_du(NON_TPMR,ttl)))!=60:
        fail("native",f"the customer and non-TPMR bridge-group frames are {len(bytes(_du(CUSTOMER,ttl)))} and {len(bytes(_du(NON_TPMR,ttl)))} octets rather than both padded to sixty")
    if int(LLDPDUTimeToLive().ttl)!=20:
        fail("native",f"the time-to-live field now defaults to {int(LLDPDUTimeToLive().ttl)} rather than the reviewed twenty seconds")
    if bytes(Ether(dst=NEAREST,src=SRC)/LLDPDUEndOfLLDPDU())[14:16]!=b"\x00\x00":
        fail("native","the terminal TLV no longer encodes as two zero octets")
    swapped=bytes(Ether(dst=NEAREST,src=SRC)/LLDPDUChassisID(subtype=4,id="00:11:22:33:44:55")/LLDPDUPortID(subtype=6,id="eth0")/LLDPDUSystemName(system_name="tsn-bridge")/LLDPDUTimeToLive(ttl=ttl)/LLDPDUEndOfLLDPDU())
    ordered=None
    try:
        ordered=f"accepted as {Ether(swapped)[LLDPDUTimeToLive].ttl}"
    except lldp.LLDPInvalidFrameStructure as err:
        ordered=str(err)
    if ordered!="Invalid frame structure.\ngot: LLDPDUChassisID LLDPDUPortID LLDPDUSystemName LLDPDUTimeToLive LLDPDUEndOfLLDPDU\nexpected: LLDPDUChassisID LLDPDUPortID LLDPDUTimeToLive <...>":
        fail("native",f"a discovery frame with the system name before the time-to-live now reports {ordered!r}; the reviewed refusal names the received and expected sequences")
    missing=None
    try:
        missing=f"accepted as {Ether(bytes(Ether(dst=NEAREST,src=SRC)/LLDPDUChassisID(subtype=4,id='00:11:22:33:44:55')/LLDPDUPortID(subtype=6,id='eth0')/LLDPDUEndOfLLDPDU()))[LLDPDUChassisID].id}"
    except lldp.LLDPInvalidFrameStructure as err:
        missing=str(err)
    if "LLDPDUTimeToLive <...>" not in missing:
        fail("native",f"a frame with no time-to-live TLV now reports {missing!r} rather than the reviewed expectation")
    lonely=None
    try:
        lonely=f"accepted as {bytes(LLDPDUTimeToLive(ttl=7)).hex()}"
    except lldp.LLDPMissingLowerLayer as err:
        lonely=str(err)
    if lonely!="No lower layer (Ethernet or Dot1Q) provided.":
        fail("native",f"a TLV built outside a frame now reports {lonely!r}; the reviewed refusal names the two acceptable lower layers")
    def _three(ttl_value):
        return bytes(Ether(dst=NEAREST,src=SRC)/LLDPDUChassisID(subtype=4,id="00:11:22:33:44:55")
                     /LLDPDUPortID(subtype=6,id="eth0")/LLDPDUTimeToLive(ttl=ttl_value))
    clipped=_three(ttl)[:30]
    short=None
    try:
        short=f"accepted as {Ether(clipped)[LLDPDUTimeToLive].ttl}"
    except lldp.LLDPInvalidFrameStructure as err:
        short=str(err)
    if short!="Invalid frame structure.\ngot: LLDPDUChassisID LLDPDUPortID\nexpected: LLDPDUChassisID LLDPDUPortID LLDPDUTimeToLive <...>":
        fail("native",f"a discovery frame cut before the time-to-live header now reports {short!r}; the reviewed refusal names the received pair and the expected sequence")
    three=_three(ttl)
    if len(three)!=60:
        fail("native",f"a three-TLV discovery frame is {len(three)} octets rather than the sixty the pinned model pads it to")
    keeper=Ether(three)
    if keeper[LLDPDUTimeToLive].ttl!=ttl:
        fail("native","a discovery frame with no system-name or terminal TLV no longer carries the observation")
    if list(LLDPDU.LAYER_STACK)!=["LLDPDUChassisID","LLDPDUPortID","LLDPDUTimeToLive","LLDPDUEndOfLLDPDU"]:
        fail("native",f"the pinned model reports the accepted TLV sequence as {list(LLDPDU.LAYER_STACK)}; the measured class attribute is rewritten by every dissection to hold only the classes of the most recent frame, including the terminal TLV the zero padding supplies, rather than the five-step order its refusal message quotes")
    empty=bytes(Ether(dst=NEAREST,src=SRC))
    if len(empty)!=14 or Ether(empty).haslayer(LLDPDUTimeToLive):
        fail("native",f"a frame carrying no TLV is {len(empty)} octets and reports a time-to-live layer as {Ether(empty).haslayer(LLDPDUTimeToLive)}; the measured frame is fourteen octets with no TLV dissected")
    for label,bad in (("a negative time-to-live",-1),("a seventeen-bit time-to-live",0x10000)):
        refused=None
        try:
            refused=f"accepted as {bytes(_du(NEAREST,bad))[29:33].hex()}"
        except ValueError as err:
            refused=str(err)
        if "'H' format requires 0 <= number <= 65535" not in refused:
            fail("native",f"{label} now reports {refused!r}; the measured sixteen-bit field refuses with a struct range error rather than masking, unlike the three-bit priority field")

    if [f.name for f in Dot1Q.fields_desc]!=["prio","dei","vlan","type"] or len(Dot1AH.fields_desc)!=6:
        fail("native",f"the tag layers now expose {[f.name for f in Dot1Q.fields_desc]} and {len(Dot1AH.fields_desc)} fields; the measured model carries no queue, selection, gating or reservation field, which is what bounds this slice to the tagging layer")
    if not hasattr(lldp,"LLDPDUGenericOrganisationSpecific") or hasattr(lldp,"LLDPDU8021Qci"):
        fail("native","the pinned LLDP model no longer offers only the generic organisation-specific TLV container; a first-class per-stream-filtering TLV would change what this slice is able to exercise")
    if [f.name for f in LLDPDUTimeToLive.fields_desc]!=["_type","_length","ttl"]:
        fail("native",f"the time-to-live TLV now exposes {[f.name for f in LLDPDUTimeToLive.fields_desc]} rather than the reviewed packed type, length and seconds triple")
    header=bytes(Ether(dst=NEAREST,src=SRC))
    if header.hex()!="0180c200000eaabbccddeeff9000" or len(header)!=14:
        fail("native",f"the bare Ethernet header serialises to {len(header)} octets as {header.hex()}; the measured frame is fourteen octets whose unfilled type field keeps the default 9000, and only the TLV chain pads it out")
    if len(blob)!=18 or blob[:12].hex()!="0180c200000eaabbccddeeff":
        fail("native",f"the priority-tagged frame is {len(blob)} octets opening {blob[:12].hex()} rather than eighteen octets behind the reviewed twelve address octets")
    measured("tsn_8021q_frame_u32","the dissected 802.1Q, 802.1ad and 802.1ah tags and the LLDP bridge TLV chain",n,
        priority_tagged_frame_octets=len(blob),tag_address_octets=blob[:12].hex(),tag_ethertype=blob[12:14].hex(),
        service_tagged_frame_octets=len(sbin),stacked_tag_octets=len(qbin),stacked_tag_head=qbin[12:20].hex(),
        backbone_tag_octets=len(bbin),lldp_frame_octets=len(pbin),three_tlv_frame_octets=len(three),
        bare_ethernet_octets=len(header),tlv_type_entries=len(LLDPDU.TYPES),
        tag_field_names=",".join(f.name for f in Dot1Q.fields_desc),
        reserialises_byte_for_byte=bytes(dp)==pbin)

def tsn_8021q_frame_u32(contract,p,value):
    """Encode and dissect one observation as an IEEE 802.1Q priority tag, an 802.1ah backbone tag and an IEEE 802.1AB LLDP bridge TLV chain."""
    return _exchange_slice(contract,p,value,"tsn_8021q_frame_u32")
