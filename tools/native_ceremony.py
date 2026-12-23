"""The plan ceremony every native slice runs, held in one module.

A native slice carries one observation through a pinned library and returns it as an oaif.value
document. The steps of that ceremony -- plan, value, exchange, result -- are shared by all 50
profiles, so they are stated here once and every technology module imports them. Nothing in this
module touches a vendor library, and no exchange body lives here either: the profile -> exchange
rows are registered by ``tools/native.py`` beside the slice entry points they name, so a renamed
exchange is an import-time NameError rather than a row that silently dispatches to nothing.

A pass here is a reference-implementation observation made on the host. It is not an independent,
interoperability, hardware or approval claim.
"""

from __future__ import annotations
import ctypes as C
from oaif.contract import InvalidContract, canonical, digest, fail, structural, validate
from oaif.wire import PROFILE_VERSION, checked_value
from tools.native_pins import ONNXRUNTIME_SDK_INPUT
from tools.native_evidence import blocked, observation
from oaif.profile_registry import NATIVE_PROFILES

# One row per folded native profile: the pinned library's own exchange it dispatches to. It is
# declared empty here and filled by ``tools/native.py``, where the slice entry points and the profile
# table live, so the module that owns the sequence never has to know a technology's name. The
# dictionary object is the one ``tools.native.EXCHANGE_SLICES`` reads, so a caller that replaces a row
# is dispatching through this module.
EXCHANGE_SLICES={}


# The two SDK releases a profile description names, held as the one literal each is written as.
# FlatBuffers stays at 25.2.10 because that release is the recorded evidence of this slice, not a
# dependency choice; the ONNX Runtime series is derived from the fetched-input record so the
# description cannot outlive the header the verification environment pins.
_FLATBUFFERS_SDK="25.2.10"
_ONNXRUNTIME_SERIES=".".join(ONNXRUNTIME_SDK_INPUT["version"].split(".")[:2])

# One home per table: the native registry leaf owns this map, so the slice modules bind to its
# object rather than carrying a second copy. ``native.PROFILES`` is then the very dict every reader
# and schema cross-check resolves -- the same binding ``wire.py`` and ``models.py`` make.
PROFILES = NATIVE_PROFILES

# What the runner offered a slice, recorded while the slice ran. A frozen candidate has to answer the
# same contract the same way whether or not the machine happens to hold a GPU runtime, so an
# environment fact is never a verdict of its own: the verdict comes from the reviewed library texts,
# and this record is what makes a drift found on an unusual runner attributable to that runner.
ENVIRONMENT={}

def _loader_observation(profile,names):
    """Record which of ``names`` this runner's platform loader resolves, and phrase it for a report.

    A binding-layer slice is evidence that a device was never reached, and that evidence is the
    refusal text the pinned layer itself produces. A loader that happens to resolve a runtime library
    does not by itself reach a device, and a layer that searches its own way can find nothing while
    the loader finds the library, so the probe result is recorded per profile and carried into the
    drift message it would explain rather than deciding an outcome of its own.
    """
    visible=tuple(name for name in names if C.util.find_library(name) is not None)
    ENVIRONMENT[profile]=visible
    return "the platform loader resolves "+(", ".join(visible) if visible else "none of "+" ".join(names))

def plan(contract,member,profile):
    validate(contract)
    if not isinstance(profile,str) or profile not in PROFILES:
        fail("profile","unknown native profile")
    if not isinstance(member,str) or member not in contract["members"]:
        fail("member","unknown member")
    m=contract["members"][member]
    if m["kind"]!="property" or m.get("type")!="uint32" or m.get("access")!="read":
        fail("member","native slice requires read-only uint32 property")
    if contract.get("profiles") or contract.get("facets") or contract.get("required_extensions"):
        fail("contract","specialized semantics require separate admission")
    return {"format":f"oaif.native-plan/{PROFILE_VERSION}","profile":profile,"profile_version":PROFILE_VERSION,
            "contract":{"id":contract["id"],"version":contract["version"],"sha256":digest(contract)},
            "member":member,"technology":PROFILES[profile],"scope":"ONE_MEMBER_NATIVE_REVIEW_ONLY"}

def check_plan(contract,p,profile):
    if not isinstance(p,dict):fail("plan","invalid native plan")
    structural(p,"native-plan.schema.json")
    expected=plan(contract,p.get("member"),profile)
    if canonical(p)!=canonical(expected):
        fail("plan","exact native plan or profile mismatch")
    return expected

def _result(contract,p,n):
    """Build the value document a slice answers with, after its measurement is accounted for.

    The document itself is the one every native slice has always returned -- format, member and
    value, nothing else, because ``schemas/value.schema.json`` admits no other property. The
    observation step is therefore not carried inside it: ``tools/native_evidence.py`` holds what the
    harness answered, and a slice that reaches this point without having recorded one is refused
    here rather than returned. That refusal is the only behaviour this function adds; the plan,
    value and shape refusals below it are the ones it already made, in the same order.
    """
    if type(n) is not int:fail("native","expected uint32 value")
    v=str(n);checked_value(contract,p,v)
    observation(p["profile"],v)
    return {"format":f"oaif.value/{PROFILE_VERSION}","member":p["member"],"value":v}

# The ceremony every pinned-library slice shared, held in one place. A folded slice declares only
# the profile its plan must name; the exchange it runs is that profile's row in ``EXCHANGE_SLICES``,
# which ``tools/native.py`` fills beside the slice entry points. The sequence is the one the folded
# slices already had, in the same order: refuse a plan that is not the exact one for this profile,
# refuse a value the contract's member range refuses, hand the checked integer to the pinned
# library's own exchange, then return the observation as a value document. No outcome vocabulary
# moves: ``check_plan`` still refuses under plan, member and contract, ``checked_value`` and
# ``_result`` still refuse under native, and this function decides nothing of its own. The exchange
# answers the measurement step: it records what the library gave back before ``_result`` is reached,
# and a row that records nothing is refused there. tests/test_native_slice_ceremony.py proves each
# row is a live public slice that dispatches here, and re-runs the plan, value and result refusals of
# every folded slice against the texts the per-slice ceremony produced before the fold.
def _exchange_slice(contract,p,value,profile):
    exchange=EXCHANGE_SLICES.get(profile)
    if exchange is None:fail("native","no pinned exchange is declared for profile "+profile)
    p=check_plan(contract,p,profile);n=checked_value(contract,p,value)
    exchange(n)
    return _result(contract,p,n)

_LOOPBACK_REBIND_TRIES=4

def _loopback_port(datagram=False):
    """Ask the kernel for a loopback port and release it again, which is the window this documents.

    The number is free to any other process from the moment this probe closes until the caller binds
    it, so a leg takes one only where its own pinned release gives it no way to read back the port its
    listener ended up on. ``zenoh_keyexpr_u32`` is such a leg: the pinned eclipse-zenoh 1.10.2 opens
    its listener inside ``open``, reports no bound endpoint anywhere -- ``Session.info`` answers with
    identifiers, links and transports and never with an address -- takes no socket from the caller, and
    a foreign listener that permitted address reuse was measured opening over the same number without a
    word. The gRPC, DoIP, OCPP and OPC UA legs bind port 0 and read the assignment off their own live
    listener instead; ``quic_datagram_u32`` cannot, because the pinned aioquic's ``serve`` takes no
    socket and hands back only the protocol whose transport is private, so it re-probes under a bound
    through ``_loopback_rebind``. A probe is asked for the socket kind the leg will bind: the stream and
    datagram port namespaces on loopback are independent, so a stream probe reserves nothing a UDP
    listener needs.
    """
    import socket
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM if datagram else socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1",0))
        return probe.getsockname()[1]

async def _loopback_rebind(what,bind,datagram):
    """Hand ``bind`` freshly probed loopback ports until one of them is a port the bind takes.

    This bounds the window ``_loopback_port`` documents rather than closing it, and a leg reaches for it
    only when its pinned release offers neither a bound socket to be handed nor a public readback of the
    assignment it got. ``aioquic.asyncio.serve`` is that shape: its signature has no socket or transport
    parameter and the returned server keeps the opened transport on a private attribute, so a number this
    module probed cannot be confirmed as still its own before the client dials it. Here each attempt
    re-probes, only a bind refused because another process claimed the number is retried, any other
    error keeps its own exception, and an exhausted bound is a refusal -- never a passing exchange.
    """
    import errno
    for _ in range(_LOOPBACK_REBIND_TRIES):
        port=_loopback_port(datagram)
        try:
            return port,await bind(port)
        except OSError as refused:
            if refused.errno!=errno.EADDRINUSE:raise
    fail("native","%s refused a loopback bind on %d probed ports"%(what,_LOOPBACK_REBIND_TRIES))

def _executor():
    from concurrent.futures import ThreadPoolExecutor
    return ThreadPoolExecutor(max_workers=1)

# Exception names that can only mean the probe never reached the pinned library: a vanished global,
# a vanished dependency or malformed authored source. Counting one as "the library refused the input"
# turns a broken runner into a passing review, so a refusal probe reports these instead of recording
# them. TypeError and AttributeError are deliberately absent -- several pinned codecs refuse an
# out-of-domain observation with exactly those names, so treating them as a broken probe would invent
# findings the reviewed texts do not support.
BROKEN_PROBE=(NameError,ImportError,SyntaxError)

# The refusal vocabulary of every pinned library a refusal probe drives, as (module, attribute) rows,
# one of which may carry the refusal text as a third element. Classifying a probe against the library
# it actually calls is what turns "the library refused this input" into a claim about the library: an
# exception the row does not name is an unrelated failure of the runner, and counting one as a refusal
# lets a slice that never reached its pinned library record a pass. Each row was measured against the
# release the slice pins, on the probe this lane issues, not inferred from what the library documents.
#
#   asn1tools 0.169.0          every codec refusal descends asn1tools.Error. The negative station
#                              identifier probe never reaches a constraint check: the compiler formats
#                              the value as hex and dies as binascii.Error inside its own path, so that
#                              name is carried as the measured shape of the refusal in this release, and
#                              a release that refuses through Error instead still matches.
#   ldfparser 0.26.0           the frame codec delegates signal packing to bitstruct 8.24.0, which
#                              refuses a width or element-count violation as bitstruct.Error -- neither
#                              a ValueError nor a TypeError, so a vocabulary chosen from the usual codec
#                              names would have missed it.
#   can 4.6.1 / can-j1939 2.0.12  an oversized PDU is refused while the stack builds its message, as a
#                              bare ValueError from the frame length check.
#   pyxcp 0.31.0               the model is construct 2.10.70 based: a build with no byte-order context
#                              is a KeyError from the context lookup, an unresolvable size or a short
#                              stream is a construct.ConstructError, and the two transport helpers raise
#                              ValueError and TypeError from their own code.
#   franca-idl 0.1.11          the parsed views are read-only slots, refused as AttributeError, whose
#                              exact text the slice pins below.
#
# scapy 2.8.0 is the one row that needs more than a name: the pinned EtherCAT model answers with a bare
# Exception, so declaring only the class would leave that probe as unbounded as the catch-all it
# replaces, and the measured text is what bounds it.
PROBE_REFUSALS={
    "asn1tools":(("asn1tools","Error"),("binascii","Error")),
    "can-j1939":(("builtins","ValueError"),),
    "franca_idl":(("builtins","AttributeError"),),
    "ldfparser":(("bitstruct","Error"),),
    "pyxcp":(("construct","ConstructError"),("builtins","KeyError"),
             ("builtins","ValueError"),("builtins","TypeError")),
    "scapy":(("builtins","Exception","missing Ether layer"),),
}

def _probe_refusal_vocabulary(adapter):
    """Resolve one adapter's declared rows into exception classes, refusing a row that cannot stand.

    Resolution happens before the probe is guarded on purpose. A row naming nothing, or naming a name in
    ``BROKEN_PROBE``, is a declaration that would turn every broken runner into a wall of recorded
    refusals, and a report raised from inside the guard that provokes it never reaches the campaign.
    """
    import importlib
    declared=PROBE_REFUSALS.get(adapter)
    if not declared:
        fail("native",f"the refusal probe for {adapter} declares no refusal vocabulary")
    classes=[]
    text=None
    for row in declared:
        kind=getattr(importlib.import_module(row[0]),row[1],None)
        if not isinstance(kind,type) or not issubclass(kind,Exception):
            fail("native",f"the refusal row {row[0]}.{row[1]} for {adapter} names no exception class")
        if issubclass(kind,BROKEN_PROBE):
            fail("native",f"the refusal row {row[0]}.{row[1]} for {adapter} names a broken-probe exception, which no probe may count as a refusal")
        if len(row)>2:
            text=row[2]
        classes.append(kind)
    return tuple(classes),text

def _refused(action,adapter):
    """True only when the pinned library named by ``adapter`` rejected the probe in its recorded way.

    A name in ``BROKEN_PROBE`` means the probe never reached the library, which is a broken slice
    rather than a refusal, so it is reported with its class name instead of counted as evidence that
    an input was refused. A name outside that adapter's declared row is an unrelated failure of the
    runner and is reported the same way: the oracle holds no evidence that the library answered.
    ``InvalidContract`` is never a refusal even where a row declares ``ValueError``, because it is this
    checker's own report and a probe can raise it only by failing inside the guard built to catch it.
    """
    classes,text=_probe_refusal_vocabulary(adapter)
    try:
        action()
    except BROKEN_PROBE as exc:
        fail("native",f"a refusal probe raised {type(exc).__name__}: {exc} before the pinned library answered")
    except InvalidContract as exc:
        fail("native",f"a refusal probe for {adapter} reported {exc} instead of the pinned library answering")
    except classes as exc:
        if text is not None and text not in str(exc):
            fail("native",f"a refusal probe for {adapter} raised {type(exc).__name__}: {exc}, which is not the measured refusal {text!r}")
        return True
    except Exception as exc:
        fail("native",f"a refusal probe for {adapter} raised {type(exc).__name__}: {exc}, which is not a refusal {adapter} states")
    return False

_SCAPY="2.8.0"

def _scapy_pinned(profile=None):
    """Refuse any scapy other than the pinned automotive message model.

    With a profile named, an absent or diverging release is recorded as a blocked observation before
    the refusal, so the ledger reports the profile as reaching for a harness that is not installed
    rather than leaving it indistinguishable from a profile no slice ran. The refusal texts, and the
    category they carry, stay exactly as they were.
    """
    import importlib.metadata as metadata
    try:
        found=metadata.version("scapy")
    except metadata.PackageNotFoundError as exc:
        if profile:
            blocked(profile,"the scapy distribution this interpreter resolves","scapy=="+_SCAPY,
                    "importlib.metadata: %s"%exc)
        fail("native",f"scapy {_SCAPY} is the pinned SOME/IP and EtherCAT message model, none is installed")
    if found!=_SCAPY:
        if profile:
            blocked(profile,"the scapy distribution this interpreter resolves","scapy=="+_SCAPY,
                    f"found {found}")
        fail("native",f"scapy {_SCAPY} is the pinned SOME/IP and EtherCAT message model, found {found}")

class _quiet_model_log:
    """Silence the pinned model's own log line for a datagram that carries no next layer."""

    def __enter__(self):
        import logging
        from scapy.config import conf
        self.previous = conf.logLevel
        conf.logLevel = logging.CRITICAL
        return self

    def __exit__(self, *exc):
        from scapy.config import conf
        conf.logLevel = self.previous
        return False

def _dissected_as_message(model,blob,field,value):
    """True when a buffer still dissects into the reviewed message layer.

    Failing to build the layer is the answer the callers want, so an ordinary model error reads as
    "not dissected". A name in ``BROKEN_PROBE`` does not: the model never saw the buffer, and reading
    that as a refusal would turn a runner that cannot dissect anything into passing evidence that a
    truncated buffer loses its fields.
    """
    try:
        packet=model(blob)
    except BROKEN_PROBE as exc:
        fail("native",f"dissecting {len(blob)} octets raised {type(exc).__name__}: {exc} before the pinned model answered")
    except Exception:
        return False
    return packet.getfieldval(field)==value
