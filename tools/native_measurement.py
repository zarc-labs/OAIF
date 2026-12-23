"""ECU measurement and calibration slices: an XCP transaction over the pinned session model, an A2L description document.

This module owns 2 of the 50 native profiles: xcp_can_u32, a2l_description_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from oaif.contract import fail
from tools.native_ceremony import _exchange_slice, _refused
from tools.native_evidence import measured


_XCP="0.31.0"

def _pyxcp_pinned():
    """Refuse any pyxcp other than the pinned XCP master model."""
    import importlib.metadata as metadata
    found=metadata.version("pyxcp")
    if found!=_XCP:
        fail("native",f"pyxcp {_XCP} is the pinned XCP master model, found {found}")

def _xcp_exchange(n):
    """Carry one observation through the pinned XCP command table, response model and CAN transport framing."""
    _pyxcp_pinned()
    from pyxcp import checksum,types
    from pyxcp.transport import can as xcp
    import can as pycan
    le=n.to_bytes(4,"little");big=n.to_bytes(4,"big")
    intel=types.ByteOrder.INTEL;motorola=types.ByteOrder.MOTOROLA
    for name,code in (("CONNECT",255),("DISCONNECT",254),("GET_STATUS",253),("GET_SEED",248),("SET_MTA",246),
                      ("UPLOAD",245),("SHORT_UPLOAD",244),("BUILD_CHECKSUM",243),("DOWNLOAD",240),("SHORT_DOWNLOAD",237)):
        got=int(getattr(types.Command,name))
        if got!=code:
            fail("native",f"the pinned command table reports {name} as {got} rather than {code:#04x}; the reviewed request framing needs re-measurement")
    if int(types.Command.GET_VERSION)!=49152:
        fail("native",f"the pinned command table now reports GET_VERSION as {int(types.Command.GET_VERSION)} rather than the measured 49152; an upstream correction to the documented octet changes how the reviewed command table decodes and needs re-measurement")
    if types.COMMAND_CATEGORIES[types.Command.DOWNLOAD] is not types.CommandCategory.CAL_PAG:
        fail("native","the pinned category table no longer classifies the download command with the reviewed category, so the request that was measured is not the request being carried")
    req=bytes([int(types.Command.DOWNLOAD),4])+le
    if len(req)!=6 or req[:2]!=bytes([0xF0,4]) or req[2:]!=le:
        fail("native",f"the download request for the observation serialises to {req.hex()} rather than six octets with the command octet 0xf0, the element count four and the observation little-endian last")
    element={"bitOffset":1,"size":4,"address":n,"addressExt":0}
    wide=types.DaqElement.build(element,byteOrder=intel)
    tight=types.DaqElement.build(element,byteOrder=motorola)
    if wide!=bytes([1,4])+le+bytes(2) or tight!=bytes([1,4])+big+bytes(2):
        fail("native",f"the reviewed acquisition element encodes to {wide.hex()} and {tight.hex()} rather than eight octets carrying the observation at octets two to five in each byte order")
    for blob,order,label in ((wide,intel,"little-endian"),(tight,motorola,"big-endian")):
        if int(types.DaqElement.parse(blob,byteOrder=order)["address"])!=n:
            fail("native",f"the {label} acquisition element dissection does not report the observation")
    if not _refused(lambda: types.DaqElement.build(element),"pyxcp"):
        fail("native","an acquisition element built without a byte-order context was accepted; the pinned model was measured to refuse to choose an octet order on its own")
    if not _refused(lambda: types.DaqElement.sizeof(),"pyxcp"):
        fail("native","the acquisition element now reports a fixed size; it was measured as context-dependent because its address field follows the byte-order context")
    total=sum(req)
    for algo,modulus in (("XCP_ADD_11",256),("XCP_ADD_12",65536),("XCP_ADD_14",2**32)):
        if checksum.calculate_checksum(req,algo)!=total%modulus:
            fail("native",f"{algo} no longer equals the octet sum of the request reduced modulo {modulus}, so the reviewed adder behaviour changed")
    if checksum.calculate_checksum(req,"XCP_ADD_12")!=checksum.calculate_checksum(req,"XCP_ADD_14"):
        fail("native","the two-byte and four-byte adders now disagree for a request whose octet sum fits both widths; the reviewed equivalence needs re-measurement")
    cs16=checksum.calculate_checksum(req,"XCP_CRC_16")
    csccitt=checksum.calculate_checksum(req,"XCP_CRC_16_CITT")
    cs32=checksum.calculate_checksum(req,"XCP_CRC_32")
    for algo,value in (("XCP_ADD_11",checksum.calculate_checksum(req,"XCP_ADD_11")),("XCP_ADD_12",checksum.calculate_checksum(req,"XCP_ADD_12")),
                      ("XCP_CRC_16",cs16),("XCP_CRC_16_CITT",csccitt),("XCP_CRC_32",cs32)):
        width=8 if algo=="XCP_ADD_11" else (16 if algo.startswith("XCP_CRC_16") or algo=="XCP_ADD_12" else 32)
        if not 0<=value<2**width:
            fail("native",f"{algo} returned {value}, outside the {width}-bit range the reviewed algorithm is bounded to")
    if cs16==csccitt:
        fail("native","the crc-16 and crc-16-ccitt tables now agree on the request carrying the observation; the measured algorithm tables never agree for this frame")
    if total>=256 and checksum.calculate_checksum(req,"XCP_ADD_11")==checksum.calculate_checksum(req,"XCP_ADD_14"):
        fail("native",f"the one-byte adder no longer truncates the octet sum {total} below the four-byte adder's result")
    if total<256 and checksum.calculate_checksum(req,"XCP_ADD_11")!=checksum.calculate_checksum(req,"XCP_ADD_14"):
        fail("native",f"with an octet sum of {total} below one byte the one- and four-byte adders now disagree")
    words=[checksum.calculate_checksum(req,algo) for algo in ("XCP_ADD_22","XCP_ADD_24","XCP_ADD_44")]
    if any(not 0<=value<2**32 for value in words):
        fail("native",f"the word adders now report {words}, outside the thirty-two-bit range the reviewed helpers are bounded to")
    if sorted(checksum.ALGO)!=sorted(("XCP_ADD_11","XCP_ADD_12","XCP_ADD_14","XCP_ADD_22","XCP_ADD_24","XCP_ADD_44",
                                      "XCP_CRC_16","XCP_CRC_16_CITT","XCP_CRC_32","XCP_USER_DEFINED")):
        fail("native",f"the pinned algorithm table now offers {sorted(checksum.ALGO)} rather than the reviewed ten names")
    if checksum.check is not checksum.calculate_checksum:
        fail("native","the pinned module's public checksum entry point is no longer the reviewed alias of the same function")
    unknown=None
    try:
        unknown=f"accepted as {checksum.check(req,'XCP_NONE')}"
    except ValueError as err:
        unknown=str(err)
    if unknown!="Unknown format code 'd' for object of type 'str'":
        fail("native",f"an algorithm name the table does not hold now reports {unknown!r}; the reviewed refusal is an error-path defect in the pinned module that raises a formatting error instead of its intended message")
    user=None
    try:
        user=f"accepted as {checksum.check(req,'XCP_USER_DEFINED')}"
    except ValueError as err:
        user=str(err)
    if "requires a master" not in user:
        fail("native",f"the user-defined algorithm without a configured master now reports {user!r} rather than the reviewed refusal")
    if checksum.pad_to_word_size(req,4)!=req+bytes(2) or checksum.pad_to_word_size(req,8)!=req+bytes(2):
        fail("native","zero-padding a six-octet request to a four- or eight-octet word no longer appends exactly two reserved octets")
    if checksum.pad_to_word_size(req,6)!=req:
        fail("native","a request whose length is already an exact multiple of the word size is no longer returned unchanged; the measured helper adds a full padding word rather than none")
    cs=checksum.calculate_checksum(req,"XCP_CRC_16")
    for order,octets in ((intel,cs.to_bytes(4,"little")),(motorola,cs.to_bytes(4,"big"))):
        resp=types.BuildChecksumResponse.build({"checksumType":"XCP_CRC_16","checksum":cs},byteOrder=order)
        if len(resp)!=7 or resp[0]!=0x07 or resp[1:3]!=bytes(2) or resp[3:]!=octets:
            fail("native",f"the checksum response built under the reviewed byte order serialises to {resp.hex()} rather than seven octets with the algorithm identifier 0x07, two reserved octets and the checksum in that order")
        parsed=types.BuildChecksumResponse.parse(resp,byteOrder=order)
        if str(parsed.checksumType)!="XCP_CRC_16" or int(parsed.checksum)!=cs:
            fail("native","the dissected checksum response does not report the reviewed algorithm identifier and checksum")
        if checksum.validate_checksum(req,parsed) is not True:
            fail("native","the pinned validator does not accept its own checksum response for the request the observation travelled in")
        broken=bytearray(resp);broken[6]^=1
        if checksum.validate_checksum(req,types.BuildChecksumResponse.parse(bytes(broken),byteOrder=order)) is not False:
            fail("native","the pinned validator accepts a checksum response whose last octet was altered")
    plain=None
    try:
        plain=f"accepted as {checksum.validate_checksum(req,{'checksumType':'XCP_CRC_16','checksum':cs})}"
    except TypeError as err:
        plain=str(err)
    if plain!="paramter `cs` shall be the return value of buldChecksum().":
        fail("native",f"a plain mapping in place of the parsed response now reports {plain!r}; the reviewed text is pinned upstream spelling and needs re-measurement")
    for octet,name in ((0xFF,"OK"),(0xFE,"ERR"),(0xFD,"EV"),(0xFC,"SERV")):
        got=types.Response.parse(bytes([octet]))["type"]
        if str(got)!=name:
            fail("native",f"the status octet {octet:#04x} dissects as {got} rather than the reviewed {name}")
    raw=types.Response.parse(b"\x00")["type"]
    if int(raw)!=0 or isinstance(raw,str):
        fail("native",f"an unlisted status octet now reports {raw!r} of type {type(raw).__name__}; the measured model returns the numeric value without a name and without refusing it")
    if not _refused(lambda: types.Response.parse(b""),"pyxcp"):
        fail("native","an empty response packet now dissects; the measured model requires the status octet to be present")
    for width in (4,8):
        rmw=types.DbgReadModifyWriteResponse.build({"value":n},width=width,byteOrder=intel)
        if rmw!=bytes(width-1)+n.to_bytes(width,"little"):
            fail("native",f"a debug read-modify-write response at width {width} encodes to {rmw.hex()} rather than {width-1} reserved octets and the observation")
    rmw_big=types.DbgReadModifyWriteResponse.build({"value":n},width=4,byteOrder=motorola)
    if rmw_big!=bytes(3)+big:
        fail("native",f"a debug read-modify-write response at width four under the big-byte order encodes to {rmw_big.hex()} rather than three reserved octets and the observation")
    if int(types.DbgReadModifyWriteResponse.parse(rmw_big,width=4,byteOrder=motorola)["value"])!=n:
        fail("native","the dissected debug response does not report the observation")
    if not _refused(lambda: types.DbgReadModifyWriteResponse.build({"value":n},width=4),"pyxcp"):
        fail("native","a debug response built with a width but no byte order was accepted; the measured model refuses before choosing an octet order")
    if not _refused(lambda: types.DbgReadModifyWriteResponse.build({"value":n},byteOrder=intel),"pyxcp"):
        fail("native","a debug response built without a width context was accepted; the measured model refuses before selecting the value field")
    if types.DbgReadModifyWriteResponse.build({"value":n},width=3,byteOrder=intel)!=b"":
        fail("native",f"a debug response at the unlisted width three no longer encodes to nothing; the measured model silently drops the observation, which the reviewed refusal cases depend on")
    for width in (1,2):
        enc=None
        try:
            enc=types.DbgReadModifyWriteResponse.build({"value":n},width=width,byteOrder=intel)
        except Exception as err:
            enc=f"refused as {type(err).__name__}"
        if n>=256**width:
            if not isinstance(enc,str):
                fail("native",f"an observation too wide for the debug width {width} was encoded to {bytes(enc).hex()}")
        elif enc!=bytes(width-1)+n.to_bytes(width,"little"):
            fail("native",f"an observation that fits the debug width {width} encodes to {bytes(enc).hex()} rather than {width-1} reserved octets and {width} little-endian octets")
    frame=xcp.pad_frame(req,True,0x00)
    if len(frame)!=8 or frame[:6]!=req or frame[6:]!=bytes(2):
        fail("native",f"the request on a padded CAN frame is {frame.hex()} rather than the six request octets followed by two zero octets")
    if int.from_bytes(frame[2:6],"little")!=n:
        fail("native","the observation cannot be recovered from the octets of the padded frame where it was placed")
    if xcp.pad_frame(req,False,0x00)!=req:
        fail("native","a request on an unpadded frame is no longer returned as its own six octets")
    if (xcp.set_DLC(len(req)),xcp.set_DLC(8),xcp.set_DLC(0),xcp.set_DLC(9),xcp.set_DLC(13))!=(6,8,0,12,16):
        fail("native",f"the reviewed data-length-code mapping now reports {(xcp.set_DLC(len(req)),xcp.set_DLC(8),xcp.set_DLC(0),xcp.set_DLC(9),xcp.set_DLC(13))} rather than six, eight, zero, twelve and sixteen")
    if not _refused(lambda: xcp.set_DLC(-1),"pyxcp"):
        fail("native","a negative frame length is now accepted by the data-length-code helper")
    standard=xcp.Identifier(0x123)
    if (standard.raw_id,standard.is_extended,standard.type_str)!=(291,False,"S"):
        fail("native",f"the reviewed eleven-bit identifier now reports {(standard.raw_id,standard.is_extended,standard.type_str)} rather than 291, not extended and the standard type letter")
    if standard.create_filter_from_id()!={"can_id":291,"can_mask":2047,"extended":False}:
        fail("native",f"the identifier filter the pinned model derives now reports {standard.create_filter_from_id()} rather than the reviewed identifier, full eleven-bit mask and standard-frame flag")
    widened=xcp.Identifier.make_identifier(0x18DAF110,True)
    if (widened.raw_id,widened.is_extended,widened.type_str)!=(2564485392,True,"E"):
        fail("native",f"the reviewed twenty-nine-bit identifier now reports {(widened.raw_id,widened.is_extended,widened.type_str)} rather than the flagged raw value, extended and the extended type letter")
    if xcp.stripIdentifier(0x18DAF110)!=0x18DAF110 or xcp.stripIdentifier(0x123)!=0x123:
        fail("native","the reviewed identifier-stripping helper no longer returns the identifier it was given")
    if xcp.is_extended_identifier(0x80000123) is not True or xcp.is_extended_identifier(0x18DAF110) is not False:
        fail("native",f"the pinned extended-identifier predicate now reports {xcp.is_extended_identifier(0x80000123)} for a flagged identifier and {xcp.is_extended_identifier(0x18DAF110)} for a twenty-nine-bit identifier without the flag; the measured predicate reads the extended flag bit rather than the magnitude")
    if xcp.is_extended_identifier(widened.raw_id) is not True:
        fail("native","the raw value the identifier factory produced is not reported as extended by the pinned predicate, so the two helpers no longer agree")
    out_of_range=None
    try:
        out_of_range=f"accepted as {xcp.Identifier(0x800).raw_id}"
    except xcp.IdentifierOutOfRangeError as err:
        out_of_range=str(err)
    if out_of_range!="11-bit identifier 2048 is out of range":
        fail("native",f"an eleven-bit constructor given an over-wide identifier now reports {out_of_range!r} rather than the reviewed refusal")
    pair=[0x123,0x124]
    if xcp.calculate_filter(pair)!=(pair[0]&pair[1],0x7FF&~(pair[0]^pair[1])):
        fail("native",f"the derived filter pair now reports {xcp.calculate_filter(pair)} rather than the conjunction of the identifiers and the mask of their difference")
    if xcp.calculate_filter([0x7FF])!=(2047,2047):
        fail("native",f"a single identifier now derives {xcp.calculate_filter([0x7FF])} rather than the reviewed identifier with the full eleven-bit mask")
    if xcp.calculate_filter([0x18DAF110])!=(0x18DAF110,2047):
        fail("native",f"a twenty-nine-bit identifier now derives {xcp.calculate_filter([0x18DAF110])}; the measured helper keeps the eleven-bit mask regardless of the identifier width")
    if not _refused(lambda: xcp.calculate_filter([]),"pyxcp"):
        fail("native","an empty identifier list is now accepted by the filter helper; the measured reduction refuses with no initial value")
    bus=pycan.Message(arbitration_id=0x123,data=req,is_extended_id=False)
    other=pycan.Message(arbitration_id=0x323,data=req,is_extended_id=False)
    wide_bus=pycan.Message(arbitration_id=0x123,data=req,is_extended_id=True)
    accept=xcp.SoftwareFilter()
    if accept.state is not xcp.FilterState.REJECT_ALL or accept.accept(bus):
        fail("native","a fresh software filter no longer starts by rejecting every frame")
    accept.accept_all()
    if not accept.accept(other) or accept.state is not xcp.FilterState.ACCEPT_ALL:
        fail("native","the reviewed accept-all transition no longer lets every frame through")
    if not accept.accept(0x123) or not accept.accept(None):
        fail("native","under accept-all the pinned helper no longer answers before inspecting the frame; the measured short-circuit reports a bare integer as accepted")
    accept.set_filters([{"can_id":0x123,"can_mask":0x7FF,"extended":False}])
    if (accept.accept(bus),accept.accept(other),accept.accept(wide_bus))!=(True,False,False):
        fail("native","the reviewed filter now admits a different set of frames than the matching identifier alone")
    if accept.state is not xcp.FilterState.FILTERING:
        fail("native","setting a filter list no longer moves the reviewed state to filtering")
    bare=None
    try:
        bare=f"accepted as {accept.accept(0x123)}"
    except AttributeError as err:
        bare=str(err)
    if bare!="'int' object has no attribute 'is_extended_id'":
        fail("native",f"the filter now reports {bare!r} for a bare integer while filtering; the measured refusal is an attribute error on the frame's extended flag")
    accept.reject_all()
    if accept.accept(bus) or accept.accept(0x123):
        fail("native","the reviewed reject-all transition no longer drops every frame and every value alike")
    accept.set_filters([0x123])
    if accept.state is not xcp.FilterState.FILTERING:
        fail("native","a filter list holding a bare integer no longer moves the reviewed state to filtering, so the measured silent acceptance at set time changed")
    loose=None
    try:
        loose=f"accepted as {accept.accept(bus)}"
    except TypeError as err:
        loose=str(err)
    if loose!="argument of type 'int' is not iterable":
        fail("native",f"matching a frame against a bare integer filter entry now reports {loose!r}; the measured refusal is a type error from iterating the entry")
    accept.set_filters([])
    if accept.accept(bus) or accept.state is not xcp.FilterState.FILTERING:
        fail("native","an empty filter list no longer leaves the reviewed state filtering while dropping every frame")
    accept.set_filters([{"can_id":0x123,"can_mask":0x7FF}])
    if not accept.accept(bus):
        fail("native","a filter entry without an explicit frame-type key no longer matches the reviewed standard frame; the measured helper treats the absent flag as a match")
    # The framed request, its octet sum, the answers of the pinned algorithm table, the identifier the
    # model reads back for each width and the state the filter reached are what this leg measured; the
    # observation only sits inside the request octets the transport padded.
    measured("xcp_can_u32","the XCP download request the pinned master model framed and checksummed",n,
        request_octets=len(req),request_frame=req.hex(),padded_frame_octets=len(frame),
        padded_frame=frame.hex(),request_octet_sum=total,crc16_of_request=cs,
        crc16_differs_from_ccitt=cs16!=csccitt,word_adder_results=words,
        published_algorithms=len(checksum.ALGO),standard_identifier_reads=standard.raw_id,
        widened_identifier_reads=widened.raw_id,filter_state=str(accept.state))

def xcp_can_u32(contract,p,value):
    """Encode and dissect one observation with the pinned XCP model and its CAN transport framing."""
    return _exchange_slice(contract,p,value,"xcp_can_u32")

_A2LMODEL = "0.0.2"


def _a2lmodel_pinned():
    """Refuse any a2lmodel other than the pinned A2L description model."""
    import importlib.metadata as metadata
    found = metadata.version("a2lmodel")
    if found != _A2LMODEL:
        fail("native", f"a2lmodel {_A2LMODEL} is the pinned A2L description model, found {found}")


_A2L_ELEMENT_NAMES = ["A2LBlock", "A2LModel", "A2LParser", "AxisPts", "BlockBuilder",
                      "Characteristic", "CompuMethod", "CompuVTab", "DaqConfig", "DaqEvent",
                      "Function", "Group", "Measurement", "MemorySegment", "PageInfo",
                      "ProtocolLayer", "RecordLayout", "SegmentInfo", "XcpOnCanConfig",
                      "XcpOnCanFdConfig"]

_A2L_DICT_KEYS = ["axis_pts", "characteristics", "compu_methods", "compu_vtabs", "daq",
                  "daq_events", "functions", "groups", "measurements", "memory_segments",
                  "module_name", "project_name", "protocol_layer", "raw_blocks",
                  "record_layouts", "xcp_on_can"]


def _a2l_description_text(n):
    """One repository-authored description carrying the observation in every address slot."""
    hx = "0x" + format(n, "x")
    return "\n".join([
        "ASAP2_VERSION 1 61",
        "/begin PROJECT OaifMinimum \"OAIF minimum description\"",
        "/begin HEADER \"0001.00.00\"",
        "/end HEADER",
        "/begin MODULE OaifEcu \"minimum module\"",
        "/begin IF_DATA XCPplus",
        "/begin PROTOCOL_LAYER",
        "1000 1 2 3 4 5 6 7 240 255",
        "BYTE_ORDER_MSBL_FIRST ADDRESS_GRANULARITY_DWORD",
        "OPTIONAL_CMD GET_VERSION",
        "OPTIONAL_CMD SET_MTA",
        "COMMUNICATION_MODE_SUPPORTED MASTER 4 1",
        "/end PROTOCOL_LAYER",
        "/end IF_DATA",
        "/begin IF_DATA XCPplus",
        "/begin DAQ",
        "DYNAMIC 64 32 1",
        "IDENTIFICATION_FIELD_TYPE_2",
        "GRANULARITY_ODT_ENTRY_SIZE_DAQ 1 2",
        "BIT_STIM_SUPPORTED",
        "/begin EVENT",
        "1",
        "\"OaifEvent\"",
        "\"OE\"",
        "DAQ",
        "8 1000 1 0",
        "/end EVENT",
        "/end DAQ",
        "/end IF_DATA",
        "/begin IF_DATA XCPplus",
        "/begin XCP_ON_CAN",
        "100",
        "CAN_ID_BROADCAST 0x457",
        "CAN_ID_MASTER 0x456",
        "CAN_ID_SLAVE 0x455",
        "BAUDRATE 500000",
        "SAMPLE_POINT 87",
        "SAMPLE_RATE_3",
        "BTL_CYCLES 9",
        "SJW 1",
        "SYNC_EDGE_PASSIVE",
        "/begin CAN_FD",
        "MAX_DLC_REQUIRED",
        "MAX_DLC 64",
        "CAN_FD_DATA_TRANSFER_BAUDRATE 2000000",
        "SECONDARY_SAMPLE_POINT 80",
        "TRANSCEIVER_DELAY_COMPENSATION 4",
        "/end CAN_FD",
        "/end XCP_ON_CAN",
        "/end IF_DATA",
        "/begin MOD_PAR",
        "/begin MOD_COMMON \"common\"",
        "BYTE_ORDER_MSBL_FIRST",
        "DEPOSIT ABSOLUTE",
        "/end MOD_COMMON",
        "/begin MEMORY_SEGMENT OaifCode \"code segment\"",
        "CODE FLASH",
        "INTERN " + hx + " 0x1000 -1 -1 -1 -1 -1",
        "/begin IF_DATA",
        "/begin XCPplus",
        "/begin SEGMENT",
        "0 2 0 0 0",
        "/begin CHECKSUM",
        "XCP_CRC_16",
        "/end CHECKSUM",
        "/begin PAGE",
        "0 ECU_ACCESS_READ XCP_READ_ACCESS_ALLOWED XCP_WRITE_ACCESS_DENIED",
        "/end PAGE",
        "/begin PAGE",
        "1 ECU_ACCESS_READ_WRITE XCP_READ_ACCESS_ALLOWED XCP_WRITE_ACCESS_ALLOWED",
        "/end PAGE",
        "/end SEGMENT",
        "/end XCPplus",
        "/end IF_DATA",
        "/end MEMORY_SEGMENT",
        "/end MOD_PAR",
        "/begin RECORD_LAYOUT RL_Oaif",
        "FNC_VALUE 1",
        "NOP 3",
        "REC_LAYOUT_VERSION_4 254",
        "/end RECORD_LAYOUT",
        "/begin COMPU_METHOD CM_IDENT",
        "\"identity\"",
        "IDENTICAL",
        "\"%6.1\"",
        "\"unitless\"",
        "COEFFS 0 1 0 0 0 0",
        "/end COMPU_METHOD",
        "/begin COMPU_VTAB CV_STATE",
        "\"state\"",
        "TAB_VERB",
        "2",
        "0 \"idle\"",
        "1 \"live\"",
        "/end COMPU_VTAB",
        "/begin MEASUREMENT OaifMeas",
        "\"observation value\"",
        "UBYTE",
        "CM_IDENT",
        "1 65535",
        "ECU_ADDRESS " + hx,
        "SYMBOL_LINK \"OaifSymbol\" 2",
        "/end MEASUREMENT",
        "/begin CHARACTERISTIC OaifChar",
        "\"observation parameter\"",
        "VALUE",
        hx,
        "RL_Oaif",
        "0",
        "CM_IDENT",
        "0",
        "4294967295",
        "SYMBOL_LINK \"OaifParam\" 0",
        "/end CHARACTERISTIC",
        "/begin AXIS_PTS OaifAxis",
        "\"observation axis\"",
        hx,
        "OaifMeas",
        "RL_Oaif",
        "4",
        "CM_IDENT",
        "3",
        "0",
        "10",
        "BYTE_ORDER_MSB_FIRST",
        "FORMAT \"%8.2\"",
        "/end AXIS_PTS",
        "/begin GROUP OaifGroup",
        "\"observation group\"",
        "/begin REF_MEASUREMENT",
        "OaifMeas",
        "/end REF_MEASUREMENT",
        "/end GROUP",
        "/begin FUNCTION OaifFunction",
        "\"observation function\"",
        "/begin LOC_MEASUREMENT",
        "OaifMeas",
        "OaifChar",
        "/end LOC_MEASUREMENT",
        "/end FUNCTION",
        "/end MODULE",
        "/end PROJECT",
    ])


def _a2l_description_exchange(n):
    """Carry one observation through the pinned A2L parser, its element tables and its writer."""
    _a2lmodel_pinned()
    from a2lmodel import a2l_model as am
    import json
    hx = "0x" + format(n, "x")
    counted = "305419896"
    text = _a2l_description_text(n)
    parser = am.A2LParser()
    model = parser.parse_text(text)
    if (model.project_name, model.module_name) != ("OaifMinimum", "OaifEcu"):
        fail("native", f"the description header block reports {(model.project_name, model.module_name)} rather than the reviewed project and module names")
    if text.count("\n") + 1 != 142:
        fail("native", f"the authored description is {text.count(chr(10)) + 1} lines rather than the reviewed one hundred forty-two that carry every element")
    if sorted(name for name in _A2L_ELEMENT_NAMES if not hasattr(am, name)):
        fail("native", f"the pinned model no longer publishes {sorted(name for name in _A2L_ELEMENT_NAMES if not hasattr(am, name))} of the reviewed element classes")
    root = model.raw_blocks[0]
    if root.name != "ROOT" or [c.name for c in root.children] != ["PROJECT"] or root.lines != ["ASAP2_VERSION 1 61"]:
        fail("native", f"the block tree root is {root.name} holding {[c.name for c in root.children]} with loose lines {root.lines}; the reviewed tree keeps the version line outside the project block")
    proj = root.get_first_child("PROJECT")
    if proj.args != ["OaifMinimum", "OAIF minimum description"]:
        fail("native", f"the project block arguments are {proj.args!r}; the reviewed tokenizer folds the quoted long identifier into one argument")
    if root.get_first_child("project") is not proj or proj.get_children("NOPE") != [] or proj.get_first_child("NOPE") is not None:
        fail("native", "the reviewed case-insensitive child lookup or the empty answer for an unknown block name changed")
    module = proj.get_first_child("MODULE")
    if [c.name for c in module.children] != ["IF_DATA", "IF_DATA", "IF_DATA", "MOD_PAR",
                                             "RECORD_LAYOUT", "COMPU_METHOD", "COMPU_VTAB",
                                             "MEASUREMENT", "CHARACTERISTIC", "AXIS_PTS",
                                             "GROUP", "FUNCTION"]:
        fail("native", f"the module holds {[c.name for c in module.children]} rather than the twelve reviewed child blocks")
    if proj.get_first_child("HEADER").lines != []:
        fail("native", f"the header block retains {proj.get_first_child('HEADER').lines!r}; the reviewed parser records quoted header text only in the block arguments")
    pl = model.protocol_layer
    if pl is None:
        fail("native", "the pinned parser reports no protocol layer for a description that carries one, so the reviewed XCP configuration is not being read")
    if (pl.version, pl.byte_order, pl.address_granularity) != (1000, "BYTE_ORDER_MSBL_FIRST", "ADDRESS_GRANULARITY_DWORD"):
        fail("native", f"the protocol layer reports {(pl.version, pl.byte_order, pl.address_granularity)} rather than the reviewed version, byte order and address granularity")
    if pl.timing_values != [1, 2, 3, 4, 5, 6, 7, 240, 255]:
        fail("native", f"the timing run reads {pl.timing_values} rather than the nine reviewed integers up to the byte-order keyword")
    if (pl.max_cto, pl.max_dto) != (7, 240):
        fail("native", f"the pinned parser reports the command and data maxima as {(pl.max_cto, pl.max_dto)}; the reviewed reading takes the third and second integers from the end of the run, so the description's final integer 255 is never reported as a maximum")
    if pl.optional_cmds != ["GET_VERSION", "SET_MTA"] or pl.communication_mode != "MASTER" or (pl.master_max_bs, pl.master_min_st) != (4, 1):
        fail("native", f"the optional-command list, communication mode and master pair read {(pl.optional_cmds, pl.communication_mode, pl.master_max_bs, pl.master_min_st)} rather than the reviewed values; the pinned model stores the token following COMMUNICATION_MODE_SUPPORTED, which is the MASTER keyword and not its mode value")
    if len(pl.raw) != 5:
        fail("native", f"the protocol layer keeps {len(pl.raw)} raw lines rather than the reviewed five")
    dq = model.daq
    if dq is None or (dq.mode, dq.max_daq, dq.max_event_channel, dq.min_daq) != ("DYNAMIC", 64, 32, 1):
        fail("native", f"the acquisition configuration reads {None if dq is None else (dq.mode, dq.max_daq, dq.max_event_channel, dq.min_daq)} rather than the reviewed dynamic mode with sixty-four lists, thirty-two channels and one minimum")
    if (dq.identification_field_type, dq.odt_entry_granularity_daq, dq.max_odt_entry_size_daq, dq.max_odt_entry_size_stim, dq.bit_stim_supported) != ("IDENTIFICATION_FIELD_TYPE_2", "GRANULARITY_ODT_ENTRY_SIZE_DAQ", 1, None, True):
        fail("native", f"the acquisition granularity fields read {(dq.identification_field_type, dq.odt_entry_granularity_daq, dq.max_odt_entry_size_daq, dq.max_odt_entry_size_stim, dq.bit_stim_supported)}; the pinned model stores the granularity keyword without its suffix and reads only the DAQ-side entry size")
    if len(model.daq_events) != 1 or model.daq_events is model.daq.events:
        fail("native", f"the event list holds {len(model.daq_events)} entries and is {'the same object' if model.daq_events is model.daq.events else 'a copy'}; the reviewed model copies the acquisition events")
    ev = dq.events[0]
    if (ev.name, ev.short_name, ev.event_channel_number, ev.type, ev.max_daq_list, ev.cycle, ev.time_unit, ev.priority) != ("", None, 1, "DAQ", 8, 1000, 1, 0):
        fail("native", f"the event reads {(ev.name, ev.short_name, ev.event_channel_number, ev.type, ev.max_daq_list, ev.cycle, ev.time_unit, ev.priority)}; the pinned model only accepts a name from a token that still carries its quotes, and the tokenizer removes them first, so an event name is never recorded")
    xc = model.xcp_on_can
    if (xc.version, xc.can_id_broadcast, xc.can_id_master, xc.can_id_slave, xc.baudrate, xc.sample_point, xc.btl_cycles, xc.sjw) != (100, 1111, 1110, 1109, 500000, 87, 9, 1):
        fail("native", f"the CAN layer reads {(xc.version, xc.can_id_broadcast, xc.can_id_master, xc.can_id_slave, xc.baudrate, xc.sample_point, xc.btl_cycles, xc.sjw)} rather than the reviewed identifiers and bit timing")
    if (xc.sample_rate, xc.sync_edge, xc.max_dlc_required, xc.max_bus_load, xc.can_id_get_daq_clock_multicast) != (None, None, False, None, None):
        fail("native", f"the CAN layer reports {(xc.sample_rate, xc.sync_edge, xc.max_dlc_required, xc.max_bus_load, xc.can_id_get_daq_clock_multicast)}; the pinned reader needs a key and a value on one line, so the single-token ASAM keywords SAMPLE_RATE_3, SYNC_EDGE_PASSIVE and MAX_DLC_REQUIRED are not carried")
    fd = xc.can_fd
    if (fd.max_dlc, fd.data_transfer_baudrate, fd.secondary_sample_point, fd.tdc, fd.max_dlc_required, fd.sample_point) != (64, 2000000, 80, "4", False, None):
        fail("native", f"the flexible-data-rate layer reads {(fd.max_dlc, fd.data_transfer_baudrate, fd.secondary_sample_point, fd.tdc, fd.max_dlc_required, fd.sample_point)}; the transceiver delay value is kept as text rather than as a number")
    ms = model.memory_segments[0]
    if (ms.name, ms.long_identifier, ms.class_type, ms.memory_type, ms.size, ms.address) != ("OaifCode", "code segment", "CODE", "FLASH", 4096, n):
        fail("native", f"the memory segment reports {(ms.name, ms.long_identifier, ms.class_type, ms.memory_type, ms.size, ms.address)} rather than the reviewed class, type, size and the observation as its address")
    if ms.attributes != ["-1", "-1", "-1", "-1", "-1"] or not isinstance(ms.address, int):
        fail("native", f"the segment carries {ms.attributes!r} of type {type(ms.address).__name__}; the reviewed surplus reserved tokens stay text")
    si = ms.segment_info
    if si is None:
        fail("native", "the segment reports no nested interface data, so the reviewed page model is not being read")
    if (si.segment_number, si.num_pages, si.address_extension, si.compression_method, si.encryption_method, si.checksum_type) != (0, 2, 0, 0, 0, "XCP_CRC_16"):
        fail("native", f"the segment information reads {(si.segment_number, si.num_pages, si.address_extension, si.compression_method, si.encryption_method, si.checksum_type)} rather than the reviewed five integers and checksum name")
    if len(si.pages) != 2 or (si.pages[0].page_number, si.pages[0].ecu_access, si.pages[0].xcp_read_access, si.pages[0].xcp_write_access) != (0, "ECU_ACCESS_READ", "XCP_READ_ACCESS_ALLOWED", "XCP_WRITE_ACCESS_DENIED"):
        fail("native", f"the page table reads {[(p.page_number, p.ecu_access, p.xcp_read_access, p.xcp_write_access) for p in si.pages]} rather than the reviewed two pages with their three access tokens")
    rl = model.record_layouts[0]
    if rl.entries != ["FNC_VALUE 1", "NOP 3", "REC_LAYOUT_VERSION_4 254"]:
        fail("native", f"the record layout entries are {rl.entries!r}; the reviewed model keeps each whole line as one entry without tokenising it")
    cm = model.compu_methods[0]
    if (cm.name, cm.description, cm.method_type, cm.format_str, cm.unit, cm.coeffs) != ("CM_IDENT", "identity", "IDENTICAL", "%6.1", "unitless", [0.0, 1.0, 0.0, 0.0, 0.0, 0.0]):
        fail("native", f"the computation method reads {(cm.name, cm.description, cm.method_type, cm.format_str, cm.unit, cm.coeffs)} rather than the reviewed identity method with six floating-point coefficients")
    cv = model.compu_vtabs[0]
    if (cv.tab_type, cv.entries) != ("TAB_VERB", [(0, "idle"), (1, "live")]):
        fail("native", f"the verbal table reads {(cv.tab_type, cv.entries)} rather than the reviewed two counted pairs")
    me = model.measurements[0]
    if (me.name, me.description, me.datatype, me.compu_method, me.params, me.address, me.symbol_link) != ("OaifMeas", "observation value", "UBYTE", "CM_IDENT", [], None, ("OaifSymbol", 2)):
        fail("native", f"the measurement reads {(me.name, me.description, me.datatype, me.compu_method, me.params, me.address, me.symbol_link)} rather than the reviewed typed measurement with its symbol link")
    if me.ecu_address != n or (me.lower_limit, me.upper_limit) != (1.0, 65535.0):
        fail("native", f"the measurement carries {me.ecu_address} with limits {(me.lower_limit, me.upper_limit)} rather than the observation at an ECU address and the reviewed floating-point limit pair")
    ch = model.characteristics[0]
    if (ch.name, ch.char_type, ch.address, ch.record_layout, ch.compu_method, ch.max_diff, ch.symbol_link) != ("OaifChar", "VALUE", n, "RL_Oaif", "CM_IDENT", 0.0, ("OaifParam", 0)):
        fail("native", f"the characteristic reads {(ch.name, ch.char_type, ch.address, ch.record_layout, ch.compu_method, ch.max_diff, ch.symbol_link)} rather than the reviewed value characteristic at the observation address")
    if (ch.lower_limit, ch.upper_limit) != (0.0, 4294967295.0):
        fail("native", f"the characteristic limits read {(ch.lower_limit, ch.upper_limit)}; the reviewed parser takes one value per line for a characteristic, unlike the measurement pair on a single line")
    ax = model.axis_pts[0]
    if (ax.address, ax.input_quantity, ax.record_layout, ax.deposit, ax.compu_method, ax.max_axis_points, ax.format_str) != (n, "OaifMeas", "RL_Oaif", 4, "CM_IDENT", 3, "%8.2"):
        fail("native", f"the axis reads {(ax.address, ax.input_quantity, ax.record_layout, ax.deposit, ax.compu_method, ax.max_axis_points, ax.format_str)} rather than the reviewed axis at the observation address")
    if (ax.lower_limit, ax.upper_limit, ax.byte_order) != (0.0, 10.0, None):
        fail("native", f"the axis reports {(ax.lower_limit, ax.upper_limit, ax.byte_order)}; the reviewed byte-order keyword on its own is not read because the model needs the ASAM form written as a key and a value")
    if model.groups[0].ref_measurements != ["OaifMeas"] or model.functions[0].loc_measurements != ["OaifMeas", "OaifChar"]:
        fail("native", f"the reference lists read {(model.groups[0].ref_measurements, model.functions[0].loc_measurements)} rather than the reviewed references")
    if [len(model.measurements), len(model.characteristics), len(model.compu_methods), len(model.compu_vtabs), len(model.record_layouts), len(model.groups), len(model.functions), len(model.axis_pts), len(model.memory_segments), len(model.raw_blocks)] != [1, 1, 1, 1, 1, 1, 1, 1, 1, 1]:
        fail("native", f"the element counts are {[len(model.measurements), len(model.characteristics), len(model.compu_methods), len(model.compu_vtabs), len(model.record_layouts), len(model.groups), len(model.functions), len(model.axis_pts), len(model.memory_segments), len(model.raw_blocks)]} rather than one of each reviewed element")
    written = model.to_a2l()
    if "\n" in written or written.count("\r") < 100:
        fail("native", f"the writer joins its lines with {written.count(chr(13))} carriage returns and {written.count(chr(10))} newlines rather than the reviewed bare carriage returns")
    head = written.split("\r")
    if head[0] != "ASAP2_VERSION 1 70" or head[2] != "/begin PROJECT OaifMinimum\"\"":
        fail("native", f"the re-serialised description opens with {head[0]!r} and {head[2]!r}; the reviewed writer always states version 1 70 whatever the input declares and leaves no space before the project long identifier")
    if "\t/begin A2ML" not in written or "\t/begin IF_DATA XCPplus" not in written:
        fail("native", "the writer no longer emits the reviewed empty interface-description block or the XCPplus interface tag it writes for the protocol layer")
    if [line.strip() for line in head if "0x" in line] != ["INTERN " + hx + " 0x1000", hx, "ECU_ADDRESS " + hx, hx]:
        fail("native", f"the observation is written to {sorted(line.strip() for line in head if '0x' in line)} rather than the four reviewed address positions")
    again = parser.parse_text(written)
    if (again.measurements[0].ecu_address, again.characteristics[0].address, again.memory_segments[0].address, again.axis_pts[0].address) != (n, n, n, n):
        fail("native", f"the observation survives re-serialisation in {(again.measurements[0].ecu_address, again.characteristics[0].address, again.memory_segments[0].address, again.axis_pts[0].address)} rather than in all four address positions")
    if again.xcp_on_can is not None or again.daq is None or again.daq.max_odt_entry_size_daq is not None or again.daq.identification_field_type is not None:
        fail("native", f"the re-read description reports the CAN layer as {again.xcp_on_can is not None} and the acquisition detail as {(None if again.daq is None else again.daq.identification_field_type, None if again.daq is None else again.daq.max_odt_entry_size_daq)}; the reviewed writer emits no CAN layer and drops the acquisition granularity tokens")
    if again.memory_segments[0].segment_info is not None or again.memory_segments[0].long_identifier is not None or again.memory_segments[0].attributes != []:
        fail("native", "the re-read segment keeps the reviewed page detail, long identifier or reserved attributes that the writer does not emit")
    if again.measurements[0].symbol_link is not None or again.characteristics[0].symbol_link is not None:
        fail("native", "the re-read description keeps a symbol link; the reviewed writer never emits one")
    if again.characteristics[0].upper_limit is not None:
        fail("native", f"the re-read characteristic upper limit is {again.characteristics[0].upper_limit}; the writer puts both limits on one line, which the characteristic reader consumes as its single lower value")
    if (again.protocol_layer.max_cto, again.protocol_layer.max_dto, again.protocol_layer.optional_cmds, again.protocol_layer.communication_mode) != (255, 7, [], None):
        fail("native", f"the re-read protocol layer reports {(again.protocol_layer.max_cto, again.protocol_layer.max_dto, again.protocol_layer.optional_cmds, again.protocol_layer.communication_mode)} rather than the reviewed drift: the writer appends the two maxima to the timing run and emits neither the optional commands nor the communication mode")
    third = parser.parse_text(again.to_a2l())
    if (third.protocol_layer.max_cto, third.protocol_layer.max_dto) != (240, 255):
        fail("native", f"a third pass reports the maxima as {(third.protocol_layer.max_cto, third.protocol_layer.max_dto)}; the reviewed reading drifts back to the description's own pair rather than settling")
    payload = model.to_dict()
    if sorted(payload) != _A2L_DICT_KEYS:
        fail("native", f"the mapping exposes {sorted(payload)} rather than the sixteen reviewed keys")
    if json.loads(json.dumps(payload))["project_name"] != "OaifMinimum" or payload["measurements"][0]["ecu_address"] != n or len(payload["raw_blocks"]) != 1:
        fail("native", "the model no longer survives a JSON round trip with the observation at the measurement address")
    if payload["measurements"][0]["symbol_link"] != ("OaifSymbol", 2):
        fail("native", f"the exported symbol link is {payload['measurements'][0]['symbol_link']!r}; the reviewed mapping keeps the stored pair as a tuple and only the JSON encoding turns it into a list")
    if json.loads(json.dumps(payload))["measurements"][0]["symbol_link"] != ["OaifSymbol", 2]:
        fail("native", f"the re-encoded symbol link is {json.loads(json.dumps(payload))['measurements'][0]['symbol_link']!r} rather than a two-element list")
    if am.to_int("0x12345678") != 305419896 or am.to_int(counted) != 305419896 or am.to_int("0XABC") != 2748 or am.to_int("+7") != 7 or am.to_int("1_0") != 10:
        fail("native", f"the integer reader now treats {(am.to_int('0x12345678'), am.to_int(counted), am.to_int('0XABC'), am.to_int('+7'), am.to_int('1_0'))} rather than three hundred and five million four hundred nineteen thousand eight hundred and ninety-six twice, 2748, seven and ten; hexadecimal, upper-case prefix, signed and underscore forms are all accepted")
    if am.to_int(hx) != n:
        fail("native", f"the observation read back from its own hexadecimal spelling is {am.to_int(hx)} rather than {n}")
    if (am.to_int("1.5"), am.to_int("abc"), am.to_int("")) != (None, None, None):
        fail("native", f"the integer reader reports {(am.to_int('1.5'), am.to_int('abc'), am.to_int(''))} rather than nothing for a fractional, a lettered and an empty token")
    if am.to_float("2.5") != 2.5 or am.to_float("0x10") is not None or am.to_float("inf") != float("inf") or am.to_float("x") is not None:
        fail("native", f"the decimal reader now treats a hexadecimal token as {am.to_float('0x10')!r} and an infinity as {am.to_float('inf')!r}; the reviewed reader never reads a hexadecimal as a decimal")
    if am.strip_block_comments("a /* b\nc */ d") != "a  d" or am.strip_block_comments("a /* b") != "a /* b":
        fail("native", f"the comment stripper reports {am.strip_block_comments('a /* b')!r} for an unterminated comment and {am.strip_block_comments('a /* b c */ d')!r} for a terminated one; the reviewed rule spans lines, removes the comment and leaves both surrounding spaces")
    if am.tokenize_line('NAME "Long Description" VALUE') != ["NAME", "Long Description", "VALUE"]:
        fail("native", f"the tokenizer returns {am.tokenize_line('NAME ' + chr(34) + 'Long Description' + chr(34) + ' VALUE')!r} rather than grouping a quoted long name into one token")
    if am.unquote('"x"') != "x" or am.unquote("'x'") != "x" or am.unquote("x") != "x" or am.unquote('"') != '"':
        fail("native", f"the quote remover reports {(am.unquote(chr(34) + 'x' + chr(34)), am.unquote(chr(39) + 'x' + chr(39)), am.unquote(chr(34)))} rather than the reviewed behaviour of leaving a lone quote in place")
    unbalanced = "accepted"
    try:
        unbalanced = f"accepted as {am.tokenize_line('NAME \"unclosed')!r}"
    except ValueError as err:
        unbalanced = str(err)
    if unbalanced != "No closing quotation":
        fail("native", f"a line with an unterminated quote now reports {unbalanced!r}; the reviewed tokenizer raises the standard library's own message")
    builder = am.BlockBuilder()
    for line in ("/begin ALPHA", "text", "/end BETA", "/end", "loose"):
        builder.feed_line(line)
    closed = builder.get_root()
    if [c.name for c in closed.children] != ["ALPHA"] or closed.lines != ["loose"]:
        fail("native", f"the builder that was fed a closing directive naming a different block yields {[(c.name, c.lines) for c in closed.children]} with loose lines {closed.lines!r}; the reviewed builder closes whatever block is open without checking its name")
    nested = am.BlockBuilder()
    for line in ("/begin NESTED", "/begin INNER", "deep", "/end INNER", "shallow", "/end NESTED"):
        nested.feed_line(line)
    if nested.get_root().children[0].lines != ["shallow"] or nested.get_root().children[0].children[0].lines != ["deep"]:
        fail("native", f"the nested builder reports {[c.lines for c in nested.get_root().children]} with children {[c.lines for c in nested.get_root().children[0].children]}; the reviewed parent keeps only its own lines even though the field is documented as including children")
    upper = am.BlockBuilder()
    for line in ("/BEGIN GAMMA", "content", "/END GAMMA"):
        upper.feed_line(line)
    if [c.name for c in upper.get_root().children] != ["GAMMA"]:
        fail("native", f"uppercase directives yield {[c.name for c in upper.get_root().children]}; the reviewed directives are matched case-insensitively while the block name is kept as written")
    at_root = am.BlockBuilder()
    at_root.feed_line("/end")
    at_root.feed_line("/begin")
    if len(at_root.stack) != 1 or at_root.get_root().lines != ["/begin"]:
        fail("native", f"a closing directive at the root leaves a stack of {len(at_root.stack)} and loose lines {at_root.get_root().lines!r}; the reviewed builder never empties the root and records a bare opening directive as content")
    empty = parser.parse_text("")
    if (empty.project_name, empty.module_name, empty.protocol_layer, empty.daq, empty.xcp_on_can, empty.memory_segments, len(empty.raw_blocks)) != (None, None, None, None, None, [], 1):
        fail("native", f"an empty description parses to {(empty.project_name, empty.module_name, empty.protocol_layer, empty.daq, empty.xcp_on_can, empty.memory_segments, len(empty.raw_blocks))}; the reviewed model reports nothing but still keeps a root block")
    inline = parser.parse_text("/begin PROJECT P \"\"\n/begin MODULE M \"\"\n/begin MEASUREMENT X \"long name\" UBYTE CM 0 1\nECU_ADDRESS 0x10\n/end MEASUREMENT\n/end MODULE\n/end PROJECT")
    if (inline.measurements[0].description, inline.measurements[0].datatype, inline.measurements[0].compu_method, inline.measurements[0].ecu_address) != ("ECU_ADDRESS 0x10", "", "", None):
        fail("native", f"a measurement written with its attributes on the opening line reads {(inline.measurements[0].description, inline.measurements[0].datatype, inline.measurements[0].compu_method, inline.measurements[0].ecu_address)}; the reviewed element readers take their fields from the lines after the opening directive, so attributes written on that line shift every field")
    tagged = parser.parse_text("/begin PROJECT P \"\"\n/begin MODULE M \"\"\n/begin IF_DATA XCP\n/begin PROTOCOL_LAYER\n1 2 3\n/end PROTOCOL_LAYER\n/end IF_DATA\n/end MODULE\n/end PROJECT")
    if tagged.protocol_layer is not None:
        fail("native", "an interface-data block tagged with the ASAM keyword XCP reports a protocol layer; the reviewed parser reads only the tag spelled XCPplus, so the standard keyword is not recognised at all")
    lower = parser.parse_text("/begin PROJECT P \"\"\n/begin MODULE M \"\"\n/begin IF_DATA xcpplus\n/begin PROTOCOL_LAYER\n1 2 3\n/end PROTOCOL_LAYER\n/end IF_DATA\n/end MODULE\n/end PROJECT")
    if lower.protocol_layer is not None:
        fail("native", "an interface-data tag in lower case is read; the reviewed tag comparison is exact while block names are matched case-insensitively")
    stray = parser.parse_text("/begin PROJECT P \"\"\n/begin MODULE M \"\"\n/end NOTHING\n/begin MEASUREMENT X\n\"d\"\nUBYTE\ncm\n0 1\n/end MEASUREMENT\n/end MODULE\n/end PROJECT")
    if len(stray.measurements) != 0 or stray.module_name != "M":
        fail("native", f"a closing directive naming nothing leaves {len(stray.measurements)} measurements with module {stray.module_name!r}; the reviewed builder let that stray directive close the module and detached the following element from it")
    misplaced = parser.parse_text("/begin PROJECT P \"\"\n/begin MODULE M \"\"\n/begin MEMORY_SEGMENT S \"d\"\nCODE FLASH\nINTERN 0x1 0x2\n/end MEMORY_SEGMENT\n/end MODULE\n/end PROJECT")
    if len(misplaced.memory_segments) != 0:
        fail("native", f"a segment written outside the module parameters is read {len(misplaced.memory_segments)} times; the reviewed parser looks only inside the module-parameters block")
    apostrophe = "\n".join(["/begin PROJECT P \"\"", "/begin MODULE M \"\"", "/begin MEASUREMENT X",
                            "\"won't end\"", "UBYTE", "cm", "0 1", "/end MEASUREMENT",
                            "/end MODULE", "/end PROJECT"])
    if parser.parse_text(apostrophe).measurements[0].description != "won't end":
        fail("native", f"a quoted long name holding an apostrophe reads back as {parser.parse_text(apostrophe).measurements[0].description!r} rather than the reviewed spelling with its apostrophe kept")
    unterminated = "\n".join(["/begin PROJECT P \"\"", "/begin MODULE M \"\"", "/begin MEASUREMENT X",
                              "\"unterminated name", "UBYTE", "cm", "0 1", "/end MEASUREMENT",
                              "/end MODULE", "/end PROJECT"])
    escaped = "accepted"
    try:
        escaped = f"accepted as {parser.parse_text(unterminated).measurements[0].description!r}"
    except ValueError as err:
        escaped = f"refused as {err}"
    if escaped != "refused as No closing quotation":
        fail("native", f"a long name whose closing quote is missing now reports {escaped!r}; the reviewed tokenizer aborts the whole parse with the standard library's own message")
    upper_text = text.replace(hx, "0x" + format(n, "X"))
    upper = parser.parse_text(upper_text)
    if (upper.measurements[0].ecu_address, upper.characteristics[0].address, upper.memory_segments[0].address) != (n, n, n):
        fail("native", f"the observation written with capital hexadecimal digits reads back as {(upper.measurements[0].ecu_address, upper.characteristics[0].address, upper.memory_segments[0].address)} rather than {n} in each address; the reviewed reader lowercases the hexadecimal prefix before converting")
    if "0X" in upper.to_a2l() or ("0x" + format(n, "x")) not in upper.to_a2l():
        fail("native", "the writer no longer normalises an address to the lower-case hexadecimal spelling Python prints, so a round trip changes how the observation is written")
    missing = "accepted"
    try:
        missing = f"accepted as {parser.parse_file('/nonexistent/oaif.a2l')}"
    except FileNotFoundError as err:
        missing = str(err)
    if not missing.startswith("[Errno 2] No such file or directory"):
        fail("native", f"a missing description file now reports {missing!r} rather than the operating system's own message")
    # The description the slice authored, the tables the parse answers with, and the maxima the second
    # and third passes report are the measurements this leg took; the observation sits in the four
    # address positions the writer re-emitted, not in any of them.
    measured("a2l_description_u32","the A2L description the pinned parser read and re-serialised",n,
        authored_lines=text.count(chr(10))+1,re_serialised_lines=len(head),
        written_octets=len(written),protocol_version=pl.version,protocol_byte_order=pl.byte_order,
        protocol_address_granularity=pl.address_granularity,timing_run=pl.timing_values,
        re_read_protocol_maxima=(again.protocol_layer.max_cto,again.protocol_layer.max_dto,
            third.protocol_layer.max_cto,third.protocol_layer.max_dto),
        re_read_communication_mode=str(again.protocol_layer.communication_mode),
        exported_mapping_keys=len(payload),
        exported_symbol_link=str(payload["measurements"][0]["symbol_link"]))


def a2l_description_u32(contract,p,value):
    """Parse, write and re-parse one A2L description carrying the observation in its addresses."""
    return _exchange_slice(contract,p,value,"a2l_description_u32")
