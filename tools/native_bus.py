"""Vehicle bus slices: a CANopen SDO transfer, a J1939 multi-packet BAM transfer, a LIN J2602 signal frame.

This module owns 3 of the 50 native profiles: canopen_sdo_u32, j1939_tp_bam_u32, lin_ldf_signal_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from pathlib import Path
import tempfile
from oaif.contract import fail
from oaif.wire import checked_value
from tools.native_ceremony import _refused, _result, check_plan
from tools.native_evidence import blocked, measured


def canopen_sdo_u32(contract,p,value):
    """Upload and download one CiA 301 unsigned32 object through the pinned SDO stack."""
    p=check_plan(contract,p,"canopen_sdo_u32");n=checked_value(contract,p,value)
    import canopen
    from canopen import objectdictionary as od
    def dictionary():
        entries=od.ObjectDictionary()
        variable=od.Variable("ObservationCount",0x2000)
        variable.data_type=od.UNSIGNED32
        variable.access_type="rw"
        variable.default=0
        entries.add_object(variable)
        return entries
    channel="oaif-"+p["contract"]["sha256"][:12]
    server=canopen.Network()
    server.connect(channel=channel,interface="virtual",receive_own_messages=False)
    node=canopen.LocalNode(0x0A,dictionary())
    node.nmt.state="OPERATIONAL"
    server.add_node(node)
    client=canopen.Network()
    client.connect(channel=channel,interface="virtual",receive_own_messages=False)
    remote=canopen.RemoteNode(0x0A,dictionary())
    client.add_node(remote)
    try:
        node.set_data(0x2000,0,n.to_bytes(4,"little"))
        uploaded=int(remote.sdo[0x2000].raw)
        if uploaded!=n:fail("native","CANopen SDO upload differs from the observation")
        remote.sdo[0x2000].raw=(n^0x5A5A5A5A)
        stored=node.get_data(0x2000,0)
        if bytes(stored)!=(n^0x5A5A5A5A).to_bytes(4,"little"):
            fail("native","CANopen SDO download did not reach the object store")
        measured("canopen_sdo_u32","the CiA 301 object store behind the local node, read back over the virtual channel",uploaded,
            upload_matches_observation=uploaded==n,object_store_octets=len(bytes(stored)),
            object_store_octet_hex=bytes(stored).hex(),
            downloaded_object_value=int.from_bytes(bytes(stored),"little"),virtual_channel=channel)
        return _result(contract,p,uploaded)
    finally:
        client.disconnect()
        server.disconnect()

_LIN_LDF="""LIN_description_file;
LIN_protocol_version = "2.2";
LIN_language_version = "2.2";
LIN_speed = 19.2 kbps;
Nodes {
    Master: OAIFMaster, 50.0 ms, 10.0 ms;
    Slaves: OAIFSlave;
}
Signals {
    OAIFU32: 32, {0, 0, 0, 0}, OAIFSlave, OAIFMaster;
}
Frames {
    OAIFFrame: 0x30, OAIFSlave, 4 { OAIFU32, 0; }
}
Node_attributes {
    OAIFSlave {
        LIN_protocol = 2.2;
        configured_NAD = 0x01;
        initial_NAD = 0x01;
        product_id = 0x0102, 0x03;
        response_error = OAIFU32;
        P2_min = 50.0 ms;
        ST_min = 50.0 ms;
        N_As_timeout = 60.0 ms;
        N_Cr_timeout = 60.0 ms;
        configurable_frames {
            OAIFFrame;
        }
    }
}
Schedule_tables {
    OAIFTable {
        OAIFFrame delay 20.0 ms;
    }
}
"""

def lin_ldf_signal_u32(contract,p,value):
    """Encode and decode one unsigned32 as a LIN array signal with the pinned LDF toolchain."""
    p=check_plan(contract,p,"lin_ldf_signal_u32");n=checked_value(contract,p,value)
    import ldfparser
    with tempfile.TemporaryDirectory() as directory:
        source=Path(directory)/"oaif.ldf"
        source.write_text(_LIN_LDF,encoding="utf-8")
        network=ldfparser.parse_ldf(str(source))
        if str(network.get_protocol_version())!="2.2" or network.get_baudrate()!=19200:
            fail("native","review LDF did not describe the pinned LIN 2.2 network")
        frame=network.get_unconditional_frame("OAIFFrame")
        signal=network.get_signal("OAIFU32")
        if signal.width!=32 or signal.init_value!=[0,0,0,0]:
            fail("native","review LDF did not describe a 32-bit array signal")
        if frame.frame_id!=0x30 or frame.length!=4:
            fail("native","review LDF did not describe the pinned frame identity and length")
        published=[node.name for node in [signal.publisher]+signal.subscribers]
        if published!=["OAIFSlave","OAIFMaster"]:
            fail("native","review LDF did not bind the signal between the master and the slave")
        entry=network.get_schedule_table("OAIFTable").schedule[0]
        if entry.frame.name!="OAIFFrame" or abs(entry.delay-0.02)>1e-9:
            fail("native","review LDF schedule table does not dispatch the observation frame")
        payload=[(n>>24)&255,(n>>16)&255,(n>>8)&255,n&255]
        encoded=bytes(frame.encode({"OAIFU32":payload}))
        if encoded!=bytes(payload):
            fail("native","LIN signal bytes differ from the authored big-endian layout")
        if int.from_bytes(bytes(frame.decode(bytearray(encoded))["OAIFU32"]),"big")!=n:
            fail("native","LIN frame roundtrip differs from the observation")
        for outside in ([0,0,0,256],[0,0,0,-1],[1,2,3]):
            if not _refused(lambda outside=outside: frame.encode({"OAIFU32":outside}),"ldfparser"):
                fail("native","LIN codec accepted the out-of-domain signal value %r"%(outside,))
    measured("lin_ldf_signal_u32","the review LDF the pinned parser read back and the frame it coded from it",n,
        ldf_protocol_version=str(network.get_protocol_version()),ldf_baudrate=network.get_baudrate(),
        frame_identifier=frame.frame_id,frame_length_octets=frame.length,signal_width_bits=signal.width,
        signal_bound_nodes=",".join(published),schedule_frame_name=entry.frame.name,
        schedule_dispatch_milliseconds=int(entry.delay*1000),encoded_frame_octets=len(encoded),
        encode_matches_authored_layout=encoded==bytes(payload))
    return _result(contract,p,n)

_J1939_SINGLE=0x18FE0010
_J1939_TP_CM=0x18ECFF10
_J1939_TP_DT=0x1CEBFF10
_J1939_PGN=0xFE00

def _j1939_node(address):
    """Bring up one in-process ECU with a pinned-stack controller application."""
    import j1939
    ecu=j1939.ElectronicControlUnit()
    ecu.connect(interface="virtual",receive_own_messages=True)
    ca=j1939.ControllerApplication(j1939.Name(),device_address_preferred=address,
                                   bypass_address_claim=True)
    ecu.add_ca(controller_application=ca)
    ca.start()
    return (ecu,ca)

def _j1939_settle(predicate,deadline=6.0):
    import time
    end=time.time()+deadline
    while time.time()<end:
        if predicate():
            return True
        time.sleep(0.02)
    return False

def j1939_tp_bam_u32(contract,p,value):
    """Carry one observation between two in-process J1939 ECUs single-frame and multi-page."""
    p=check_plan(contract,p,"j1939_tp_bam_u32");n=checked_value(contract,p,value)
    import threading, time
    import can, j1939
    if j1939.__version__!="2.0.12":
        blocked("j1939_tp_bam_u32","the can-j1939 release this interpreter resolved",
                "can-j1939==2.0.12","the installed release is %s"%j1939.__version__)
        fail("native","the J1939 slice needs the pinned can-j1939 2.0.12, found %s"%j1939.__version__)
    head=[(n>>24)&255,(n>>16)&255,(n>>8)&255,n&255]
    short=bytearray(head)
    two=bytearray(head+[0xA5]*5)
    six=bytearray(head+[0xA5]*36)
    raw=[]
    stop=threading.Event()
    tap=can.Bus(interface="virtual",receive_own_messages=False)
    def poll():
        while not stop.is_set():
            frame=tap.recv(0.05)
            if frame is not None:
                raw.append((frame.arbitration_id,len(frame.data),frame.is_extended_id))
    thread=threading.Thread(target=poll,daemon=True)
    thread.start()
    nodes=[]
    try:
        for address in (0x10,0x11):
            nodes.append(_j1939_node(address))
        hits=[]
        nodes[1][0].subscribe(lambda priority,pgn,src,stamp,data:
                              hits.append((priority,pgn,src,bytes(data))))
        def exchange(payload,frames):
            hits.clear(); raw.clear()
            if nodes[0][1].send_pgn(0,0xFE,0x00,6,bytearray(payload))is not True:
                fail("native","the pinned stack refused to queue the review PDU")
            if not _j1939_settle(lambda: len(hits)>=1 and len(raw)>=frames):
                fail("native","the peer ECU and the passive tap never saw the whole review exchange")
            return (list(hits),list(raw))
        one=[(_J1939_SINGLE,4,True)]
        got,frames=exchange(short,1)
        if got!=[(6,_J1939_PGN,0x10,bytes(short))] or frames!=one:
            fail("native","the single-frame exchange differs from the measured J1939-21 result")
        cm_dt=[(_J1939_TP_CM,8,True)]
        got,frames=exchange(two,3)
        if got!=[(7,_J1939_PGN,0x10,bytes(two))] or frames!=cm_dt+[(_J1939_TP_DT,8,True)]*2:
            fail("native","the nine-byte PDU did not use one TP.CM and two TP.DT frames")
        got,frames=exchange(six,7)
        if got!=[(7,_J1939_PGN,0x10,bytes(six))] or frames!=cm_dt+[(_J1939_TP_DT,8,True)]*6:
            fail("native","the forty-byte PDU did not use one TP.CM and six TP.DT frames")
        census=cm_dt+[(_J1939_TP_DT,8,True)]*6
        for _ in range(3):
            got,frames=exchange(six,7)
            if got!=[(7,_J1939_PGN,0x10,bytes(six))] or frames!=census:
                fail("native","the multi-page exchange is not repeatable for one observation")
        filtered=[]
        nodes[1][0].subscribe(lambda priority,pgn,src,stamp,data: filtered.append(pgn),
                              device_address=0x99)
        exchange(six,7)
        if filtered!=[_J1939_PGN]:
            fail("native","a destination-filtered subscriber did not receive the broadcast PDU")
        raw.clear(); hits.clear()
        if not _refused(lambda: nodes[0][1].send_pgn(0,0xFE,0x00,6,bytearray(2000)),"can-j1939"):
            fail("native","the pinned stack accepted a payload beyond its transport capacity")
        time.sleep(0.4)
        if raw or hits:
            fail("native","the refused oversized payload still reached the review network")
    finally:
        stop.set()
        thread.join(timeout=2)
        tap.shutdown()
        for ecu,ca in nodes:
            ca.stop()
            ecu.disconnect()
    measured("j1939_tp_bam_u32","the PDU the peer ECU delivered and the frame census the passive tap took",n,
        pinned_release=j1939.__version__,peer_priority=got[0][0],peer_parameter_group=got[0][1],
        peer_source_address=got[0][2],peer_delivered_pdu_octets=len(got[0][3]),
        multipage_frame_census=len(census),destination_filtered_deliveries=len(filtered),
        frames_after_the_refused_oversize=len(raw))
    return _result(contract,p,n)
