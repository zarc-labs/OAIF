"""Constrained native model projections. No full native parser or importer claim."""
import json,re
import yaml
from .contract import validate,digest,fail,parse_yaml,canonical,check_tree,structural
from .semantics import IDENTITY_AFFINE,affine_image,integer_span,urn_for
from .wire import MAX_U32,PROFILE_VERSION,parse_json

# One row per model slice: the member kind it projects, the native-syntax family its restricted
# reader dispatches on, whether the projected member name is written into that language as an
# identifier, and the technology prose the plan carries. This table is the declaration; every set
# below is a view of one of its columns, so adding a model slice is one row and not four edits in
# lockstep. The published ``PROFILES`` shape is kept as the name -> (kind, technology) map callers
# and tests already read.
#
# The family column is declared and not inferred. The reserved-word refusal binds to the IDL family
# as a language property, so deriving it from the technology prose would let a reworded description
# silently narrow which projections refuse a reserved identifier; tests/test_model_projection.py
# compares the declared column with the prose in both directions instead, and names any profile
# that joins one without the other.
SLICES={
    "vss_sensor_u32":("property","yaml",False,"COVESA VSS synthetic scalar sensor vspec"),
    "ifex_event_u32":("event","yaml",True,"COVESA IFEX core event IDL documented field subset"),
    "wot_property_u32":("property","json",False,"W3C WoT Thing Description 1.1"),
    "asyncapi_event_u32":("event","json",False,"AsyncAPI 3.0.0"),
    "dbc_signal_u32":("property","text",False,"DBC synthetic unsigned little-endian signal subset"),
    "omg_idl_property_u32":("property","text",True,"OMG IDL readonly unsigned long attribute"),
    "yang_leaf_u32":("property","text",False,"RFC 7950 YANG 1.1 config false unsigned leaf"),
    "wit_property_u32":("property","text",False,"WIT component-model uint32 read function signature"),
}
FAMILIES=("yaml","json","text")

def declared_slices() -> dict:
    """The slice table, refused if a row leaves the closed family set or mislabels its shape."""
    for name, row in SLICES.items():
        if len(row)!=4 or row[1] not in FAMILIES or not isinstance(row[2],bool):
            fail("profile",f"{name} does not declare a kind, a native-syntax family from {FAMILIES} "
                           "and an identifier flag")
        if not row[0] or not row[3]:
            fail("profile",f"{name} declares an empty member kind or technology description")
    return SLICES

def slice_view(column: int, accepted) -> frozenset:
    """The profiles whose declared column value is accepted, as a set the guards dispatch on."""
    return frozenset(name for name,row in declared_slices().items() if accepted(row[column]))

PROFILES={name:(row[0],row[3]) for name,row in declared_slices().items()}

IDL_RESERVED = frozenset("""abstract annotation any attribute bitfield bitmask bitset boolean case char component connector const consumes context custom default double emits enum exception factory false finder fixed float getraises home import in inout interface local long manages map mirrorport module multiple native object octet oneway out port porttype primarykey private provides public publishes raises readonly sequence setraises short string struct supports switch true truncatable typedef typeid typeprefix unsigned union uses valuebase valuetype void wchar wstring observation oaifreview int8 uint8 int16 uint16 int32 uint32 int64 uint64 """.split())

IDL_PROFILES = slice_view(2, lambda flag: flag)

# Native-syntax families that assert_exact_projection dispatches on. A profile missing from
# all three is refused rather than defaulted into the JSON reader, and export() dumps the
# YAML family and returns the text family verbatim; the disjointness and coverage of these
# three views is gated by tests/test_model_projection.py against the same table they come from.
YAML_PROFILES = slice_view(1, lambda family: family=="yaml")
JSON_PROFILES = slice_view(1, lambda family: family=="json")
TEXT_PROFILES = slice_view(1, lambda family: family=="text")
# The AsyncAPI specification revision the projection emits. It is an external standard
# number, not an OAIF identity: bumping the candidate version must not move it, and
# tests/test_version_authority.py refuses a model module that writes an oaif-namespaced
# identity as a literal for any reason.
ASYNCAPI_SPEC_VERSION = "3.0.0"

# The owner of the projection byte bound. No JSON Schema states it because it bounds the text a
# caller hands the checker, not a document the checker validates, so it belongs here rather than in
# a schema; every caller imports it, and tests/test_profile_vocabulary.py refuses a second module
# that writes the number out again.
MAX_PROJECTION_BYTES = 65536

# One entry per facet in schemas/interface.schema.json $defs/facets: the specialized semantic
# clause that a single-member native projection cannot carry and therefore refuses by name.
# The table is bound to the schema property list, so a facet added there cannot be silently
# accepted here as if it were mapped.
FACET_CLAUSES = {
    "adaptation": "approved-only change class, fallback and evidence reference",
    "agent": "exposed member set, approval level and policy reference",
    "ai": "model artifact reference, digest, version, intended use, uncertainty and fallback",
    "compute": "device class, buffer transfer mode, ownership, synchronization and lifetime",
    "delivery": "QoS, ordering, queue depth, deadline and cancellation",
    "diagnostics": "correlation identity and privacy handling",
    "distribution": "connectivity, discovery mode, partition response and scope",
    "resource": "finite payload, memory, concurrency and allocation budget",
    "robotics": "coordinate frame set, reference frame, convention and frame time semantics",
    "safety": "operational assumptions, degraded behavior and acceptance evidence",
    "simulation": "time mode, seed, replay behavior and scenario reference",
    "state": "state mode, initial state and named transitions",
    "timing": "clock domain and kind, deadline, freshness, jitter and miss response",
    "trust": "authenticated identity, integrity, confidentiality, audit and revocation",
}

IDL_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")


def check_idl_identifier(name, where):
    """Refuse a native identifier that is not a legal OMG IDL identifier or is reserved.

    The reserved set also carries ``observation`` and ``oaifreview`` because the IDL slices
    declare a ``module OaifReview`` / ``interface Observation`` enclosing scope: a projected
    member or declared type that collides with an enclosing identifier is refused here, not
    left for an external compiler to reject.
    """
    if not isinstance(name, str) or not IDL_NAME.match(name):
        fail(where, "not a legal OMG IDL identifier")
    if name.lower() in IDL_RESERVED:
        fail(where, "reserved or enclosing IDL identifier")


def plan(contract,member,profile):
    validate(contract)
    if not isinstance(profile,str) or profile not in PROFILES:
        fail("profile","unknown model projection")
    if not isinstance(member,str) or member not in contract["members"]:
        fail("member","unknown member")
    kind,technology=PROFILES[profile];m=contract["members"][member]
    where="members."+member
    if m["kind"]!=kind:
        fail(where+".kind",f"this projection maps one {kind}, not a {m['kind']} member")
    if contract.get("types",{}).get(m.get("type"),{}).get("kind")=="tensor":
        fail(where+".type","tensor shape, element and buffer semantics need an admitted tensor mapping")
    if m.get("type")!="uint32":
        fail(where+".type","restricted model projection carries a bare uint32 primitive only")
    if kind=="property" and m["access"]!="read":
        fail(where+".access","restricted model projection maps a read-only property")
    for p in sorted(contract.get("profiles") or []):
        fail("profiles."+p,"profiled semantics require independently admitted mapping")
    for name in sorted(contract.get("facets") or {}):
        fail("facets."+name,"single-member projection cannot express the "+FACET_CLAUSES[name]+" clause")
    # A declared mandatory extension never reaches this guard: the shared validator the
    # projection calls first already fails closed on required_extensions and names the keys,
    # which tests/test_model_projection.py pins so this stays true if either side changes.
    if m.get("unit"):
        fail(where+".unit","unit vocabulary is not mapped by this model projection")
    if m.get("availability")=="optional":
        fail(where+".availability","optional availability has no declared mapping disposition here")
    # The bound pair is validated through the shared fixed-point span check, so a malformed
    # bound token is refused by name here rather than surfacing as a bare int() error below.
    lo,hi=integer_span(m.get("range",["0","4294967295"]),where+".range",0,MAX_U32)
    if profile in ("ifex_event_u32","omg_idl_property_u32","wit_property_u32") and (lo,hi)!=(0,MAX_U32):
        fail(where+".range","restricted model projection cannot express narrower range")
    if profile in IDL_PROFILES:
        check_idl_identifier(member,where+".name")
    if profile=="wit_property_u32" and not re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z][a-z0-9]*)*",member):
        fail(where+".name","WIT projection requires lowercase name components")
    return {"format":f"oaif.model-plan/{PROFILE_VERSION}","profile":profile,"profile_version":PROFILE_VERSION,
            "contract":{"id":contract["id"],"version":contract["version"],"sha256":digest(contract)},
            "member":member,"technology":technology,"scope":"ONE_MEMBER_MODEL_REVIEW_ONLY"}

def check_plan(contract,p):
    if not isinstance(p,dict):fail("plan","invalid model plan")
    structural(p,"model-plan.schema.json")
    expected=plan(contract,p.get("member"),p.get("profile"))
    if canonical(p)!=canonical(expected):fail("plan","exact model plan mismatch")
    return expected

def native_object(contract,p):
    p=check_plan(contract,p);m=contract["members"][p["member"]];name=p["member"]
    desc=m.get("description",contract["description"])
    lo,hi=integer_span(m.get("range",["0","4294967295"]),"members."+name+".range",0,MAX_U32)
    schema={"type":"integer","minimum":lo,"maximum":hi}
    profile=p["profile"]
    if profile=="vss_sensor_u32":
        path="Vehicle.OaifCandidate."+name[0].upper()+name[1:]
        return {"Vehicle":{"type":"branch","description":"Synthetic example root."},
            "Vehicle.OaifCandidate":{"type":"branch","description":"Synthetic OAIF observation group."},
            path:{"type":"sensor","datatype":"uint32","description":desc,"min":lo,"max":hi}}
    if profile=="ifex_event_u32":
        return {"name":"oaif_candidate","namespaces":[{"name":"observation",
            "events":[{"name":name,"description":desc,"input":[{"name":"value","datatype":"uint32"}]}]}]}
    if profile=="wot_property_u32":
        return {"@context":"https://www.w3.org/2022/wot/td/v1.1","id":urn_for(contract["id"]),
            "title":"OAIF synthetic observation","securityDefinitions":{"synthetic_nosec":{"scheme":"nosec"}},
            "security":["synthetic_nosec"],"properties":{name:dict(schema,description=desc,
            readOnly=True,observable=False,forms=[{"href":"https://example.invalid/oaif/"+name,
                "contentType":"application/json","op":"readproperty"}])}}
    if profile=="asyncapi_event_u32":
        return {"asyncapi":ASYNCAPI_SPEC_VERSION,"info":{"title":contract["id"],"version":contract["version"]},
            "channels":{name:{"address":name,"messages":{"observation":{"name":"observation",
                "contentType":"application/json","payload":schema}}}},
            "operations":{"sendObservation":{"action":"send","channel":{"$ref":"#/channels/"+name},
                "messages":[{"$ref":"#/channels/"+name+"/messages/observation"}]}}}
    if profile=="omg_idl_property_u32":
        return "module OaifReview {\n  interface Observation {\n    readonly attribute unsigned long "+name+";\n  };\n};\n"
    if profile=="yang_leaf_u32":
        return f'module oaif-observation {{\n  yang-version 1.1;\n  namespace "urn:oaif:review:observation";\n  prefix obs;\n  container observation {{\n    config false;\n    leaf {name} {{\n      type uint32 {{ range "{lo}..{hi}"; }}\n    }}\n  }}\n}}\n'
    if profile=="wit_property_u32":
        return "package oaif:review@"+PROFILE_VERSION+";\ninterface observation {\n  read-"+name.replace("_","-")+": func() -> u32;\n}\nworld observation-provider {\n  export observation;\n}\n"
    if profile=="dbc_signal_u32":
        # Standalone synthetic frame definition; no real vehicle CAN identifier. The scaling
        # pair is the identity affine of oaif/semantics.py, and the physical interval written
        # beside it must be exactly the declared raw interval under that pair: a projection
        # whose stated bounds are not the image of its own scaling is refused, not emitted.
        factor,offset=IDENTITY_AFFINE
        if affine_image(str(factor),str(offset),str(lo),str(hi),"dbc_signal_u32.range")!= (str(lo),str(hi)):
            fail("dbc_signal_u32.range","identity scaling must map the declared interval onto itself")
        return f'VERSION "OAIF review"\n\nNS_ :\n\nBS_:\n\nBU_: OaifSource OaifSink\n\nBO_ 100 OaifObservation: 4 OaifSource\n SG_ {name} : 0|32@1+ ({factor},{offset}) [{lo}|{hi}] "" OaifSink\n'
    fail("profile","unknown model projection")

def export(contract,p):
    artifact=native_object(contract,p)
    if isinstance(artifact,str):return artifact
    if p["profile"] in YAML_PROFILES:
        return yaml.safe_dump(artifact,sort_keys=False,allow_unicode=True)
    # Byte identity of a checked-in projection must not rest on dictionary insertion order. That
    # order is a property of this module's construction sequence under CPython, not a normative
    # guarantee a second implementation inherits, so an independent checker building the same
    # artifact in a different order would produce different bytes for the same model. Sorting the
    # keys makes the projection a function of the artifact alone. The indent, the non-ASCII
    # stance, the refusal of out-of-band number tokens and the single terminating LF are all
    # stated rather than left to defaults, because the claim being made is exact byte equality.
    return json.dumps(artifact,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)+"\n"

def refuse_non_json(profile,text):
    """Name the refused input class for a JSON-native projection before the strict reader runs.

    Without this the reader's own message is the only report, so a YAML, JSONC, multi-document
    or truncated input and a genuinely malformed document all collapse into one string. The
    document is still handed to the strict reader afterwards: this gate classifies syntax, it
    does not decide acceptance.
    """
    try:
        json.loads(text)
    except json.JSONDecodeError as exc:
        fail("artifact",f"{profile} is a JSON-native projection: non-JSON input "
                        f"at line {exc.lineno} column {exc.colno} ({exc.msg})")
    except (ValueError,RecursionError) as exc:
        fail("artifact",f"{profile} is a JSON-native projection: unreadable document "
                        f"{str(exc)[:120]}")

def assert_exact_projection(contract,p,text):
    """Import/check only the exact restricted native projection; no lossy fallback."""
    p=check_plan(contract,p)
    profile=p["profile"]
    if not isinstance(text,str):fail("artifact","native projection input must be bounded text")
    try:
        width=len(text.encode("utf-8"))
    except UnicodeEncodeError:
        # A str holding an unpaired surrogate has no UTF-8 encoding, so it is not a
        # document any native reader could accept; refuse it as a bounded-text failure
        # instead of letting the encoder escape the checker's own error type.
        fail("artifact","native text is not encodable as UTF-8")
    if width>MAX_PROJECTION_BYTES:
        fail("artifact",f"native text exceeds the {MAX_PROJECTION_BYTES} byte projection bound")
    expected=native_object(contract,p)
    if profile in TEXT_PROFILES:
        # This small DBC profile has no generic DBC parser; parse the normative
        # signal declaration then compare the entire restricted document.
        if not isinstance(expected,str):fail("artifact","unsupported native text projection")
        if text!=expected:fail("artifact","unsupported or changed native text projection")
        if profile=="dbc_signal_u32":
            # The accepted signal shape is read from the same identity affine the exporter
            # writes, so an edit that changes the emitted scaling cannot leave this parser
            # silently refusing every projection (or, worse, accepting an old one).
            factor,offset=IDENTITY_AFFINE
            signal_rx=r'^ SG_ ([A-Za-z][A-Za-z0-9_]*) : 0\|32@1\+ \('+re.escape(f"{factor},{offset}")+r'\) \[([0-9]+)\|([0-9]+)\] "" OaifSink$'
            match=re.search(signal_rx,text,re.M)
            if not match:fail("artifact","unsupported DBC signal declaration")
            actual=match.group(1)
        else:
            actual=p["member"]
    elif profile in YAML_PROFILES or profile in JSON_PROFILES:
        if profile in JSON_PROFILES:
            refuse_non_json(profile,text)
        if not isinstance(expected,dict):fail("artifact","unsupported structured native projection")
        try:
            actual_object=(parse_yaml(text) if profile in YAML_PROFILES
                           else parse_json(text.encode("utf-8"),"model"))
            check_tree(actual_object)
        except (ValueError,yaml.YAMLError,RecursionError) as exc:
            fail("artifact",f"invalid restricted model: {exc}")
        if canonical(actual_object)!=canonical(expected):
            fail("artifact","model semantics or unsupported fields differ")
        actual=p["member"]
    else:
        # An unmapped family is refused rather than defaulted into the JSON reader.
        fail("profile","no restricted reader is bound to this native syntax family")
    m=contract["members"][p["member"]]
    return {"status":"EXACT_RESTRICTED_PROJECTION","profile":p["profile"],"contract":p["contract"],
            "member":actual,"kind":m["kind"],"type":"uint32",
            "range":m.get("range",["0","4294967295"]),"native_tool_conformance":"NOT_ASSESSED"}
