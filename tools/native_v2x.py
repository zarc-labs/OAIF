"""V2X slices: an ETSI ITS CAM and an SAE J2735 BSM encoded as UPER, an AIS-140 packet.

This module owns 3 of the 50 native profiles: etsi_its_cam_uper_u32, sae_j2735_bsm_uper_u32, ais140_packet_u32.

Each of the three holds a codec's own output in hand, so each records that output rather than the
observation it encoded: the UPER and BER octet counts and the framing the pinned compiler produced, and
for the AIS-140 leg the dissected field count, the checksum the parser derived and the shapes its own
data frames and figures reported. A pinned release the interpreter does not resolve is recorded as
blocked beside the unchanged refusal.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from oaif.contract import fail
from oaif.wire import checked_value
from tools.native_ceremony import _exchange_slice, _refused, _result, check_plan
from tools.native_evidence import blocked, measured


_ETSITS_ASN="""ItsPduHeader DEFINITIONS AUTOMATIC TAGS ::= BEGIN
StationID ::= INTEGER (0..4294967295)
CauseCode ::= INTEGER { unknown(0) } (0..255)
SubCauseCode ::= INTEGER (0..255)
Longitude ::= INTEGER (-1800000000..1800000001)
Latitude ::= INTEGER (-900000000..900000000)
PathPoint ::= SEQUENCE { lon Longitude, lat Latitude }
Traces ::= SEQUENCE (SIZE (1..2)) OF PathPoint
HighWayVehicleCollision ::= SEQUENCE { cause CauseCode, sub SubCauseCode OPTIONAL, path Traces }
Cam ::= SEQUENCE { stationID StationID, collision HighWayVehicleCollision }
ItsPdu ::= SEQUENCE { messageId INTEGER (0..255), cam Cam }
END
"""

_ETSITS_VECTORS={0:"020000000003dad26ef49ad276e935a4e902b5a4e906",
                 1:"020000000103dad26ef49ad276e935a4e902b5a4e906",
                 305419896:"021234567803dad26ef49ad276e935a4e902b5a4e906",
                 4294967295:"02ffffffff03dad26ef49ad276e935a4e902b5a4e906"}

_J2735_ASN="""DsrcMsg DEFINITIONS AUTOMATIC TAGS ::= BEGIN
MsgCount ::= INTEGER (0..127)
RouteId ::= INTEGER (0..4194303)
StationID ::= INTEGER (0..4294967295)
PathPoint ::= SEQUENCE { lon INTEGER (-131072..131071), lat INTEGER (-131072..131071) }
Inputs ::= SEQUENCE (SIZE (1..3)) OF PathPoint
Bsm ::= SEQUENCE { cnt MsgCount, id StationID, route RouteId, pts Inputs }
DsrcMsg ::= CHOICE { bsm Bsm, unknown NULL }
END
"""

_J2735_VECTORS={0:"6000000000fffffd00003ffff800020001",
                1:"6000000001fffffd00003ffff800020001",
                305419896:"6012345678fffffd00003ffff800020001",
                4294967295:"60fffffffffffffd00003ffff800020001"}

def _asn_compile(text,variant,profile):
    """Use only the pinned compiler release the byte vectors were measured against."""
    try:
        import asn1tools
    except ImportError as exc:
        blocked(profile,"the pinned ASN.1 compiler","the asn1tools distribution this slice encodes with",
                "%s: %s"%(type(exc).__name__,exc))
        raise
    if getattr(asn1tools,"__version__",None)!="0.169.0":
        blocked(profile,"the pinned ASN.1 compiler",
                "asn1tools 0.169.0, the release every UPER and BER byte vector here was measured against",
                "this interpreter resolves %s"%getattr(asn1tools,"__version__","no version attribute"))
        fail("native","the pinned ASN.1 compiler release is not 0.169.0")
    return asn1tools.compile_string(text,variant)

def etsi_its_cam_uper_u32(contract,p,value):
    """Carry one observation as an ETSI ITS CAM station identifier in UPER and BER framing."""
    p=check_plan(contract,p,"etsi_its_cam_uper_u32");n=checked_value(contract,p,value)
    uper=_asn_compile(_ETSITS_ASN,"uper","etsi_its_cam_uper_u32")
    ber=_asn_compile(_ETSITS_ASN,"ber","etsi_its_cam_uper_u32")
    def message(station,sub=None):
        collision={"cause":7,"path":[{"lon":-5678,"lat":1234},{"lon":5,"lat":6}]}
        if sub is not None:
            collision["sub"]=sub
        return {"messageId":2,"cam":{"stationID":station,"collision":collision}}
    observation=message(n)
    frames=uper.encode("ItsPdu",observation)
    if n in _ETSITS_VECTORS and frames.hex()!=_ETSITS_VECTORS[n]:
        fail("native","ETSI ITS UPER framing differs from the pinned byte vector")
    read_back=uper.decode("ItsPdu",frames)
    if read_back!=observation:
        fail("native","ETSI ITS UPER roundtrip differs from the observation")
    explicit=message(n,3)
    explicit_frames=uper.encode("ItsPdu",explicit)
    if explicit_frames==frames or uper.decode("ItsPdu",explicit_frames)!=explicit:
        fail("native","ETSI ITS optional sub-cause member is not carried distinctly")
    ber_frames=ber.encode("ItsPdu",observation)
    if ber.decode("ItsPdu",ber_frames)!=observation or ber_frames==frames:
        fail("native","ETSI ITS BER roundtrip differs from the observation or from UPER framing")
    if not _refused(lambda: ber.decode("ItsPdu",frames),"asn1tools"):
        fail("native","ETSI ITS BER decoder accepted UPER framing")
    if not _refused(lambda: uper.decode("ItsPdu",frames[:-1]),"asn1tools"):
        fail("native","ETSI ITS UPER decoder accepted a truncated message")
    if not _refused(lambda: uper.encode("ItsPdu",message(-1)),"asn1tools"):
        fail("native","ETSI ITS compiler accepted a negative station identifier")
    measured("etsi_its_cam_uper_u32","the UPER and BER framings asn1tools built for this station identifier",n,
             uper_octets=len(frames),ber_octets=len(ber_frames),
             optional_sub_cause_octets=len(explicit_frames),uper_framing=frames.hex(),
             ber_framing=ber_frames.hex(),decoded_station_id=read_back["cam"]["stationID"])
    return _result(contract,p,n)

def sae_j2735_bsm_uper_u32(contract,p,value):
    """Carry one observation as a J2735 station identifier inside a BSM choice alternative."""
    p=check_plan(contract,p,"sae_j2735_bsm_uper_u32");n=checked_value(contract,p,value)
    uper=_asn_compile(_J2735_ASN,"uper","sae_j2735_bsm_uper_u32")
    ber=_asn_compile(_J2735_ASN,"ber","sae_j2735_bsm_uper_u32")
    def message(station):
        return ("bsm",{"cnt":96,"id":station,"route":4194303,
                       "pts":[{"lon":-131072,"lat":131071},{"lon":0,"lat":1}]})
    observation=message(n)
    frames=uper.encode("DsrcMsg",observation)
    if n in _J2735_VECTORS and frames.hex()!=_J2735_VECTORS[n]:
        fail("native","SAE J2735 UPER framing differs from the pinned byte vector")
    read_back=uper.decode("DsrcMsg",frames)
    if read_back!=observation:
        fail("native","SAE J2735 UPER roundtrip differs from the observation")
    if uper.decode("DsrcMsg",uper.encode("DsrcMsg",("unknown",None)))!=("unknown",None):
        fail("native","SAE J2735 unfavoured choice alternative does not survive the codec")
    ber_frames=ber.encode("DsrcMsg",observation)
    if ber.decode("DsrcMsg",ber_frames)!=observation or ber_frames==frames:
        fail("native","SAE J2735 BER roundtrip differs from the observation or from UPER framing")
    if not _refused(lambda: ber.decode("DsrcMsg",frames),"asn1tools"):
        fail("native","SAE J2735 BER decoder accepted UPER framing")
    if uper.decode("DsrcMsg",ber_frames)==observation:
        fail("native","SAE J2735 UPER decoder reproduced BER framing")
    if not _refused(lambda: uper.decode("DsrcMsg",frames[:-1]),"asn1tools"):
        fail("native","SAE J2735 UPER decoder accepted a truncated message")
    measured("sae_j2735_bsm_uper_u32","the UPER and BER framings asn1tools built for this station identifier",n,
             uper_octets=len(frames),ber_octets=len(ber_frames),uper_framing=frames.hex(),
             ber_framing=ber_frames.hex(),decoded_choice=read_back[0],
             decoded_station_id=read_back[1]["id"],decoded_point_count=len(read_back[1]["pts"]))
    return _result(contract,p,n)

_AIS140="1.0.0"

def _ais140_pinned():
    """Refuse any ais140-parser other than the pinned AIS-140 sentence parser."""
    import importlib.metadata as metadata
    try:
        found=metadata.version("ais140-parser")
    except metadata.PackageNotFoundError as exc:
        blocked("ais140_packet_u32","the pinned AIS-140 sentence parser",
                "the ais140-parser distribution this slice dissects its sentence with",str(exc))
        raise
    if found!=_AIS140:
        blocked("ais140_packet_u32","the pinned AIS-140 sentence parser",
            "the ais140-parser release every header table and refusal text here was measured against",
            "this interpreter resolves %s"%found)
        fail("native",f"ais140-parser {_AIS140} is the pinned AIS-140 sentence parser, found {found}")

# The reviewed thirty-five field tracking sentence. Position 33 is the cell-identity field,
# which carries the observation as decimal text; the pinned model checks no width and no range.
_AIS140_FIELDS=("$PKT","VID1234","FW1.2.3","OA","1","N","123456789012345","KA01AB1234","100","22","0",
                "06042025","143015","12.971598","N","77.594566","E","48.5","270.0","10","920.0","1.8",
                "0.9","Airtel","1","1","12.6","0","0","000123","404","45","5678","OBS","25")
_AIS140_LABELS=("Header","vendor_id","firmware_version","Packet type","gps_fix","vehicle_mode","imei",
                "vehicle_registration_number","alert_id","gps_signal_strength","packet_status","date",
                "time","latitude","lat_direction","longitude","long_direction","speed","heading",
                "satellites","altitude","pdop","hdop","network_operator","ignition","main_power_status",
                "battery_voltage","emergency_status","tamper_alert","frame_number","mcc","mnc","lac",
                "cell_id","signal_strength")
_AIS140_HEALTH=("$PKT","VID","FW","HL","123456789012345","KA01AB1234","06042025","143015","12.5","12.6",
                "30.2","1","1","90")
_AIS140_LOGGING=("$PKT","VID","FW","LG","123456789012345","KA01AB1234","06042025143015")
_AIS140_LOGGING_LABELS=("Header","vendor_id","firmware_version","imei","vehicle_registration_number",
                        "log_timestamp","log_data")
# The first example sentence of the parser's own shipped test module, measured verbatim.
_AIS140_EXAMPLE=("$Header,VendorId,VC4.40,OA,12,L,123456789012345,MH01AB1234,1,06042025,120100,28.6139,N,"
                 "77.2090,E,45.0,303,12,194.0,0.00,1.38,airtel,0,0,0.0,3.7,0,C,24,404,10,93e,96d640b,186,"
                 "ffff,137,174,ffff,84,0,0,0,0,0,0,000000,1111,002958,0.0,0.0,0.0,0,(domain.com:12345,115,1)")
_AIS140_LENGTHS={0:175,1:175,305419896:183,4294967295:184}
_AIS140_CHECKSUMS={0:"7C",1:"7D",305419896:"71",4294967295:"41"}

def _ais140_sentence(n):
    """The reviewed tracking sentence with the observation as the cell-identity field."""
    return ",".join(_AIS140_FIELDS[:33]+(str(n),)+_AIS140_FIELDS[34:])

def _ais140_exchange(n):
    """Carry one observation through the pinned AIS-140 parser, its header tables, positional dissection and checksum helper."""
    _ais140_pinned()
    from ais140 import parser as m
    from ais140 import kpi as km
    import functools, math, operator, warnings
    parser=m.AIS140Parser(); twin=m.AIS140Parser()
    if len(parser.tracking_headers)!=35 or tuple(parser.tracking_headers)!=_AIS140_LABELS:
        fail("native",f"the pinned tracking table now holds {len(parser.tracking_headers)} labels beginning {list(parser.tracking_headers)[:4]} rather than the reviewed thirty-five in order")
    if len(parser.health_headers)!=14:
        fail("native",f"the pinned health table now holds {len(parser.health_headers)} labels rather than fourteen")
    if tuple(parser.logging_headers)!=_AIS140_LOGGING_LABELS:
        fail("native",f"the pinned logging table now reports {list(parser.logging_headers)} rather than the reviewed seven labels")
    if parser.tracking_headers is twin.tracking_headers:
        fail("native","two freshly built parsers now share one tracking list, so the reviewed widening would leak between observations")
    if not issubclass(m.AIS140ParserError,Exception):
        fail("native",f"the pinned error type now derives from {m.AIS140ParserError.__bases__} rather than Exception, which changes what the batch call catches")
    body=_ais140_sentence(n)
    if len(body)!=174+len(str(n)):
        fail("native",f"the tracking sentence carrying the observation is {len(body)} characters rather than {174+len(str(n))}")
    if n in _AIS140_LENGTHS and len(body)!=_AIS140_LENGTHS[n]:
        fail("native",f"the sentence for this observation is {len(body)} characters rather than the measured {_AIS140_LENGTHS[n]}")
    if len(body.encode("ascii"))!=len(body):
        fail("native","the reviewed sentence is no longer pure ASCII, so its character count and its octet count diverge")
    xor="%02X"%functools.reduce(operator.xor,(ord(c) for c in body),0)
    cs=parser.calculate_checksum(body)
    if cs!=xor:
        fail("native",f"the checksum helper reports {cs} rather than the exclusive-or of the sentence character codes, {xor}")
    if n in _AIS140_CHECKSUMS and cs!=_AIS140_CHECKSUMS[n]:
        fail("native",f"the checksum helper reports {cs} for this sentence rather than the measured {_AIS140_CHECKSUMS[n]}")
    if len(cs)!=2 or cs!=cs.upper():
        fail("native",f"the checksum helper now renders {cs} outside the reviewed two uppercase hexadecimal characters")
    if (parser.calculate_checksum(""),parser.calculate_checksum("A"),parser.calculate_checksum("AB"))!=("00","41","03"):
        fail("native",f"the helper now reports {(parser.calculate_checksum(''),parser.calculate_checksum('A'),parser.calculate_checksum('AB'))} for no character, one character and the two characters AB rather than the reviewed 00, 41 and 03")
    if "%02X"%(sum(ord(c) for c in "AB")%256)!="83" or parser.calculate_checksum("AB")=="83":
        fail("native","the helper no longer differs from a running adder on the two characters AB, so the reviewed exclusive-or semantics changed")
    seen=[]
    for code,packet,reviewed in (("OA",body,"tracking"),
                                ("NR",",".join(_AIS140_FIELDS[:3]+("NR",)+_AIS140_FIELDS[4:]),"tracking"),
                                ("HL",",".join(_AIS140_HEALTH),"health"),
                                ("LG",",".join(_AIS140_LOGGING),"logging")):
        _,kind=parser.parse_packet(packet)
        seen.append(kind)
        if kind!=reviewed:
            fail("native",f"a packet whose fourth field is {code} now dissects as {kind} rather than the reviewed {reviewed}")
    if seen!=["tracking","tracking","health","logging"]:
        fail("native",f"the four reviewed packet types now categorise as {seen}")
    observation,_=parser.parse_packet(body)
    if observation["cell_id"]!=str(n) or int(observation["cell_id"])!=n:
        fail("native",f"the cell-identity field no longer yields the observation; it reports {observation['cell_id']!r}")
    if len(observation)!=35 or list(observation)!=list(_AIS140_LABELS):
        fail("native",f"the dissected tracking packet now labels {len(observation)} fields beginning {list(observation)[:4]} rather than the reviewed thirty-five in table order")
    if {type(v).__name__ for v in observation.values()}!={"str"}:
        fail("native",f"the pinned parser now coerces at least one field out of text: {sorted({type(v).__name__ for v in observation.values()})}")
    if observation["Packet type"]!="OA" or observation["imei"]!="123456789012345":
        fail("native",f"the reviewed labels no longer land on the packet-type and device-identity fields: {observation['Packet type']!r} and {observation['imei']!r}")
    if observation["date"]!="06042025" or observation["speed"]!="48.5" or observation["mcc"]!="404":
        fail("native","the reviewed date, speed and mobile-country labels no longer hold the fields the sentence places under them")
    if parser.parse_packet(_ais140_sentence(10**20))[0]["cell_id"]!=str(10**20):
        fail("native","the parser no longer carries a cell identity wider than any numeric field verbatim")
    if parser.parse_packet(_ais140_sentence(-5))[0]["cell_id"]!="-5":
        fail("native",f"a negative cell identity now dissects as {parser.parse_packet(_ais140_sentence(-5))[0]['cell_id']!r} rather than being carried verbatim")
    starred=parser.parse_packet(body+"*00")[0]
    wrong=parser.parse_packet(body+"*FF")[0]
    unsigned=parser.parse_packet(body)[0]
    if starred!=wrong or starred!=unsigned:
        fail("native","the pinned parser now discriminates on the trailing checksum, which the measured release never reads")
    if list(starred.values())[-1]!="25" or cs in starred.values():
        fail("native",f"the dissected fields now end with {list(starred.values())[-1]!r} rather than the reviewed signal strength, so the checksum split changed")
    clipped=body.replace("12.6","1*2.6",1)
    if len(clipped.split("*")[0].split(","))!=27:
        fail("native",f"an asterisk inside a field now leaves {len(clipped.split('*')[0].split(','))} fields rather than the reviewed twenty-seven")
    clipped_outcome=None
    try:
        clipped_outcome=f"accepted as {len(parser.parse_packet(clipped+'*68')[0])} fields"
    except m.AIS140ParserError as err:
        clipped_outcome=str(err)
    if clipped_outcome!="Invalid tracking packet format":
        fail("native",f"a sentence truncated by an asterisk inside a field now reports {clipped_outcome!r} rather than the reviewed refusal")
    health,health_kind=parser.parse_packet(",".join(_AIS140_HEALTH))
    if health_kind!="health" or len(health)!=14 or health["imei"]!="HL":
        fail("native",f"the fourteen-field health packet now dissects as {health_kind} with {len(health)} labels and the device identity {health['imei']!r}; the measured table has no packet-type column, so the fourth field lands on the device identity")
    if health["vehicle_registration_number"]!="123456789012345" or health["date"]!="KA01AB1234":
        fail("native",f"the reviewed health labels no longer sit one position behind the sentence fields: {health['vehicle_registration_number']!r} and {health['date']!r}")
    logged,logging_kind=parser.parse_packet(",".join(_AIS140_LOGGING))
    if logging_kind!="logging" or len(logged)!=7 or logged["imei"]!="LG":
        fail("native",f"the seven-field logging packet now dissects as {logging_kind} with {len(logged)} labels and the device identity {logged['imei']!r}")
    if logged["log_data"]!="06042025143015" or logged["log_timestamp"]!="KA01AB1234":
        fail("native",f"the logging payload labels now hold {logged['log_data']!r} and {logged['log_timestamp']!r} rather than the reviewed timestamp text and registration number")
    health_short=None
    try:
        health_short=f"accepted as {len(parser.parse_packet(','.join(_AIS140_HEALTH[:13]))[0])} fields"
    except m.AIS140ParserError as err:
        health_short=str(err)
    if health_short!="Invalid health packet format":
        fail("native",f"a thirteen-field health packet now reports {health_short!r} rather than the reviewed refusal")
    logging_short=None
    try:
        logging_short=f"accepted as {len(parser.parse_packet(','.join(_AIS140_LOGGING[:6]))[0])} fields"
    except m.AIS140ParserError as err:
        logging_short=str(err)
    if logging_short!="Invalid logging packet format":
        fail("native",f"a six-field logging packet now reports {logging_short!r} rather than the reviewed refusal")
    tracking_short=None
    try:
        tracking_short=f"accepted as {len(parser.parse_packet(','.join(_AIS140_FIELDS[:34]))[0])} fields"
    except m.AIS140ParserError as err:
        tracking_short=str(err)
    if tracking_short!="Invalid tracking packet format":
        fail("native",f"a thirty-four-field tracking packet now reports {tracking_short!r} rather than the reviewed refusal")
    lowered=None
    try:
        lowered=f"accepted as {parser.parse_packet(body.replace(',OA,',',oa,',1))[1]}"
    except m.AIS140ParserError as err:
        lowered=str(err)
    if lowered!="Unknown packet type: oa":
        fail("native",f"a lower-case packet type now reports {lowered!r} rather than the reviewed case-sensitive refusal")
    unmapped=None
    try:
        unmapped=f"accepted as {parser.parse_packet(body.replace(',OA,',',XX,',1))[1]}"
    except m.AIS140ParserError as err:
        unmapped=str(err)
    if unmapped!="Unknown packet type: XX":
        fail("native",f"an unlisted packet type now reports {unmapped!r} rather than the reviewed refusal naming it")
    blank=None
    try:
        blank=f"accepted as {parser.parse_packet(body.replace(',OA,',',,',1))[1]}"
    except m.AIS140ParserError as err:
        blank=str(err)
    if blank!="Unknown packet type: ":
        fail("native",f"an empty packet type now reports {blank!r} rather than the reviewed refusal with its trailing space")
    unprefixed=None
    try:
        unprefixed=f"accepted as {parser.parse_packet(body[1:])[1]}"
    except m.AIS140ParserError as err:
        unprefixed=str(err)
    if unprefixed!="Invalid AIS-140 message format":
        fail("native",f"a sentence without the leading dollar sign now reports {unprefixed!r} rather than the reviewed refusal")
    nothing=None
    try:
        nothing=f"accepted as {parser.parse_packet('')[1]}"
    except m.AIS140ParserError as err:
        nothing=str(err)
    if nothing!="Invalid AIS-140 message format":
        fail("native",f"an empty message now reports {nothing!r} rather than the reviewed refusal")
    thin=None
    try:
        thin=f"accepted as {parser.parse_packet('$OA')[1]}"
    except Exception as err:
        thin=f"{type(err).__name__}: {err}"
    if thin!="IndexError: list index out of range":
        fail("native",f"a one-field sentence now reports {thin!r}; the measured release reads the fourth field blindly and lets the index error escape its own error type")
    dollar=None
    try:
        dollar=f"accepted as {parser.parse_packet('$')[1]}"
    except Exception as err:
        dollar=f"{type(err).__name__}: {err}"
    if dollar!="IndexError: list index out of range":
        fail("native",f"a bare dollar sign now reports {dollar!r} rather than the reviewed escaping index error")
    typed=None
    try:
        typed=f"accepted as {parser.parse_packet(body.encode('ascii'))[1]}"
    except Exception as err:
        typed=f"{type(err).__name__}: {err}"
    if typed!="TypeError: startswith first arg must be bytes or a tuple of bytes, not str":
        fail("native",f"a byte string message now reports {typed!r} rather than the reviewed type error from the text comparison")
    absent=None
    try:
        absent=f"accepted as {parser.parse_packet(None)[1]}"
    except Exception as err:
        absent=f"{type(err).__name__}: {err}"
    if absent!="AttributeError: 'NoneType' object has no attribute 'startswith'":
        fail("native",f"a missing message now reports {absent!r} rather than the reviewed attribute error")
    widened=m.AIS140Parser()
    wide,_=widened.parse_packet(body+",EXTRA1,EXTRA2")
    if [x for x in wide if x.startswith("unknown")]!=["unknown1","unknown2"]:
        fail("native",f"two surplus fields now label as {[x for x in wide if x.startswith('unknown')]} rather than unknown1 and unknown2")
    if len(widened.tracking_headers)!=37 or len(twin.tracking_headers)!=35:
        fail("native",f"the widened parser now carries {len(widened.tracking_headers)} tracking labels while the untouched instance carries {len(twin.tracking_headers)}")
    narrower=None
    try:
        narrower=f"accepted as {len(widened.parse_packet(body)[0])} fields"
    except m.AIS140ParserError as err:
        narrower=str(err)
    if narrower!="Invalid tracking packet format":
        fail("native",f"the sentence that dissected before the wide packet now reports {narrower!r}; the measured instance keeps the widened table and refuses the ordinary packet afterwards")
    if len(m.AIS140Parser().tracking_headers)!=35:
        fail("native",f"a newly constructed parser now starts from {len(m.AIS140Parser().tracking_headers)} tracking labels rather than the reviewed thirty-five")
    batch=parser.parse_packets([body+"*00","$PKT,VID,FW,XX,1",",".join(_AIS140_HEALTH)+"*00",",".join(_AIS140_LOGGING)+"*00"])
    if len(batch)!=4 or [type(f).__name__ for f in batch]!=["DataFrame","DataFrame","DataFrame","DataFrame"]:
        fail("native",f"the batch call now returns {len(batch)} results of kinds {[type(f).__name__ for f in batch]} rather than four data frames")
    if [tuple(f.shape) for f in batch]!=[(1,35),(1,14),(1,7),(1,1)]:
        fail("native",f"the four reviewed frames now have shapes {[tuple(f.shape) for f in batch]}")
    if list(batch[3].columns)!=["raw_packet"] or batch[3]["raw_packet"].tolist()!=["$PKT,VID,FW,XX,1"]:
        fail("native",f"the unknown bucket now holds {batch[3]['raw_packet'].tolist()} under {list(batch[3].columns)} rather than the refused sentence under raw_packet")
    if batch[0]["cell_id"].tolist()!=["%s"%n]:
        fail("native",f"the frame column under the cell-identity label holds {batch[0]['cell_id'].tolist()} rather than the observation text")
    idle=parser.parse_packets([])
    if [tuple(f.shape) for f in idle]!=[(0,35),(0,14),(0,7),(0,1)]:
        fail("native",f"an empty batch now yields shapes {[tuple(f.shape) for f in idle]} rather than four labelled but empty frames")
    escaped=None
    try:
        escaped=f"accepted as {len(parser.parse_packets(['$OA'])[0])} rows"
    except Exception as err:
        escaped=f"{type(err).__name__}: {err}"
    if escaped!="IndexError: list index out of range":
        fail("native",f"the batch call now reports {escaped!r} for a one-field sentence; the measured release catches only its own error type, so the index error aborts the whole batch")
    held=parser.parse_packets(["nope"])
    if held[3]["raw_packet"].tolist()!=["nope"] or tuple(held[0].shape)!=(0,35):
        fail("native",f"a sentence without the leading dollar sign now batches to {held[3]['raw_packet'].tolist()} and shape {tuple(held[0].shape)}")
    unpacked=None
    try:
        first,second=parser.parse_packets([body+"*00"])
        unpacked=f"accepted as {type(first).__name__}"
    except ValueError as err:
        unpacked=str(err)
    if unpacked!="too many values to unpack (expected 2)":
        fail("native",f"unpacking the batch result into two names now reports {unpacked!r} rather than the measured error that shows the shipped test is out of sync with the four frames")
    example=m.AIS140Parser()
    example_row,example_kind=example.parse_packet(_AIS140_EXAMPLE+"*68")
    if example_kind!="tracking" or len(example_row)!=55:
        fail("native",f"the shipped fifty-five field example now dissects as {example_kind} with {len(example_row)} labels")
    if list(example_row)[-1]!="unknown20" or example_row["cell_id"]!="186" or example_row["date"]!="28.6139":
        fail("native",f"the reviewed example labels now run to {list(example_row)[-1]!r} with cell identity {example_row['cell_id']!r} and date {example_row['date']!r}")
    if len(example.tracking_headers)!=55 or len(m.AIS140Parser().tracking_headers)!=35:
        fail("native",f"the example widened its parser to {len(example.tracking_headers)} labels and a new parser starts at {len(m.AIS140Parser().tracking_headers)}")
    if example.calculate_checksum(_AIS140_EXAMPLE)!="22":
        fail("native",f"the helper now derives {example.calculate_checksum(_AIS140_EXAMPLE)} for the parser's own example sentence rather than the measured 22, which the 68 the example carries already contradicts")
    frames=parser.parse_packets([body+"*"+cs])
    kpi=km.AIS140KPI(frames[0])
    devices=kpi.total_devices()
    if devices!=1:
        fail("native",f"the device count for the observation packet is {kpi.total_devices()} rather than one")
    if float(kpi.average_speed())!=48.5:
        fail("native",f"the average speed over the reviewed sentence is {float(kpi.average_speed())} rather than 48.5")
    if kpi.overspeeding_devices(speed_limit=60)!=0 or kpi.overspeeding_devices(speed_limit=10)!=1:
        fail("native",f"the over-speed count now reports {kpi.overspeeding_devices(speed_limit=60)} at a limit of 60 and {kpi.overspeeding_devices(speed_limit=10)} at a limit of 10 rather than zero and one")
    boundary=km.AIS140KPI(parser.parse_packets([",".join(_AIS140_FIELDS[:17]+("60.0",)+_AIS140_FIELDS[18:])+"*00"])[0])
    if boundary.overspeeding_devices(speed_limit=60)!=0 or boundary.overspeeding_devices(speed_limit=59)!=1:
        fail("native",f"a sentence whose speed equals the limit now counts {boundary.overspeeding_devices(speed_limit=60)} at that limit and {boundary.overspeeding_devices(speed_limit=59)} one below, so the comparison is no longer strict")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        online=kpi.online_devices(threshold_minutes=5)
    offline=kpi.offline_devices(threshold_minutes=5)
    if (online,offline)!=(0,1):
        fail("native",f"the reviewed device counts now report {online} online and {offline} offline against a five minute threshold rather than zero and one")
    if [w.category.__name__ for w in caught]!=["DeprecationWarning"]:
        fail("native",f"the online-device count now raises {[w.category.__name__ for w in caught]} rather than the single deprecation warning the measured release emits from its naive universal-time call")
    places=kpi.current_locations()
    if tuple(places.shape)!=(1,3) or list(places.columns)!=["imei","latitude","longitude"]:
        fail("native",f"the location frame now has shape {tuple(places.shape)} and columns {list(places.columns)} rather than one row under the device identity, latitude and longitude")
    if places["latitude"].tolist()!=["12.971598"] or places["longitude"].tolist()!=["77.594566"]:
        fail("native",f"the reviewed latitude and longitude no longer reach the location frame: {places['latitude'].tolist()} and {places['longitude'].tolist()}")
    if str(kpi.tracking_df["timestamp"].dtype)!="datetime64[us]":
        fail("native",f"the derived timestamp column now has dtype {kpi.tracking_df['timestamp'].dtype} rather than the measured microsecond datetime")
    if str(kpi.tracking_df["timestamp"].iloc[0])!="2025-04-06 14:30:15":
        fail("native",f"the reviewed date and time fields now combine to {str(kpi.tracking_df['timestamp'].iloc[0])!r} rather than the measured instant, so the day-first reading changed")
    if len(kpi.tracking_df.columns)!=36:
        fail("native",f"the device-figures frame now carries {len(kpi.tracking_df.columns)} columns rather than the reviewed thirty-five labels plus the derived timestamp")
    if str(kpi.tracking_df["speed"].dtype)!="float64" or str(kpi.tracking_df["imei"].dtype)!="str":
        fail("native",f"the coerced columns now report {kpi.tracking_df['speed'].dtype} and {kpi.tracking_df['imei'].dtype} rather than the measured float64 and string dtypes")
    if sorted(kpi.get_all_kpis())!=["Average Speed","Current Locations","Health Status Summary","Logging Events Summary",
                                    "Offline Devices","Online Devices","Over-speeding Devices","Total Devices"]:
        fail("native",f"the figures summary now reports the keys {sorted(kpi.get_all_kpis())}")
    if kpi.get_health_status_summary()!="No health data available" or kpi.get_logging_events_summary()!="No logging data available":
        fail("native",f"the empty-frame summaries now return {kpi.get_health_status_summary()!r} and {kpi.get_logging_events_summary()!r} rather than the reviewed sentences")
    figures=km.AIS140KPI(frames[0],parser.parse_packets([",".join(_AIS140_HEALTH)+"*00"])[1],
                          parser.parse_packets([",".join(_AIS140_LOGGING)+"*00"])[2])
    health_summary=None
    try:
        health_summary=f"accepted as {figures.get_health_status_summary()}"
    except KeyError as err:
        health_summary=f"KeyError: {err}"
    if health_summary!="KeyError: 'engine_status'":
        fail("native",f"a populated health frame now reports {health_summary!r} rather than the measured missing column that the reviewed header table never produces")
    logging_summary=None
    try:
        logging_summary=f"accepted as {figures.get_logging_events_summary()}"
    except KeyError as err:
        logging_summary=f"KeyError: {err}"
    if logging_summary!="KeyError: 'event'":
        fail("native",f"a populated logging frame now reports {logging_summary!r} rather than the measured missing event column")
    coerced=km.AIS140KPI(parser.parse_packets([",".join(_AIS140_FIELDS[:17]+("fast",)+_AIS140_FIELDS[18:])+"*00"])[0])
    if not math.isnan(float(coerced.average_speed())):
        fail("native",f"a non-numeric speed now averages to {float(coerced.average_speed())} rather than the measured not-a-number")
    if coerced.overspeeding_devices(speed_limit=10)!=0:
        fail("native",f"a non-numeric speed now counts {coerced.overspeeding_devices(speed_limit=10)} devices over a limit of 10")
    stale=km.AIS140KPI(parser.parse_packets([",".join(_AIS140_FIELDS[:11]+("32042025",)+_AIS140_FIELDS[12:])+"*00"])[0])
    if int(stale.tracking_df["timestamp"].isna().sum())!=1:
        fail("native",f"an impossible day of the month now yields {int(stale.tracking_df['timestamp'].isna().sum())} missing timestamps rather than the measured one")
    if stale.total_devices()!=1 or stale.online_devices(threshold_minutes=5)!=0:
        fail("native",f"a packet with a missing timestamp now counts {stale.total_devices()} devices and {stale.online_devices(threshold_minutes=5)} online rather than one and zero")
    pair=parser.parse_packets([body+"*00",",".join(_AIS140_FIELDS[:6]+("999999999999999",)+_AIS140_FIELDS[7:])+"*00"])[0]
    if tuple(pair.shape)!=(2,35) or km.AIS140KPI(pair).total_devices()!=2:
        fail("native",f"two sentences from two device identities now yield shape {tuple(pair.shape)} and the count {km.AIS140KPI(pair).total_devices()}")
    repeat=parser.parse_packets([body+"*00",body.replace(",100,",",101,",1)+"*00"])[0]
    if tuple(repeat.shape)!=(2,35) or km.AIS140KPI(repeat).total_devices()!=1:
        fail("native",f"two sentences from one device identity now yield shape {tuple(repeat.shape)} and the count {km.AIS140KPI(repeat).total_devices()}")
    measured("ais140_packet_u32","the AIS-140 tracking sentence this slice dissected with the pinned parser",n,
             sentence_octets=len(body),parser_checksum=cs,
             dissected_field_count=len(observation),dissected_cell_id=observation["cell_id"],
             distinct_packet_types=len(set(seen)),kpi_device_count=devices,
             location_frame_shape=tuple(places.shape),
             derived_tracking_columns=len(kpi.tracking_df.columns))

def ais140_packet_u32(contract,p,value):
    """Encode and dissect one observation as the cell identity of an AIS-140 tracking sentence through the pinned parser."""
    return _exchange_slice(contract,p,value,"ais140_packet_u32")
