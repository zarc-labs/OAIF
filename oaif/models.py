"""Constrained native model projections. No full native parser or importer claim."""
import json,re
import yaml
from .contract import validate,digest,fail,parse_yaml,canonical,check_tree,structural
from .wire import MAX_U32,PROFILE_VERSION,parse_json

PROFILES={
    "vss_sensor_u32":("property","COVESA VSS synthetic scalar sensor vspec"),
    "ifex_event_u32":("event","COVESA IFEX core event IDL documented field subset"),
    "wot_property_u32":("property","W3C WoT Thing Description 1.1"),
    "asyncapi_event_u32":("event","AsyncAPI 3.0.0"),
    "dbc_signal_u32":("property","DBC synthetic unsigned little-endian signal subset"),
    "omg_idl_property_u32":("property","OMG IDL readonly unsigned long attribute"),
    "yang_leaf_u32":("property","RFC 7950 YANG 1.1 config false unsigned leaf"),
    "wit_property_u32":("property","WIT component-model uint32 read function signature"),
}

IDL_RESERVED = frozenset("""abstract annotation any attribute bitfield bitmask bitset boolean case char component connector const consumes context custom default double emits enum exception factory false finder fixed float getraises home import in inout interface local long manages map mirrorport module multiple native object octet oneway out port porttype primarykey private provides public publishes raises readonly sequence setraises short string struct supports switch true truncatable typedef typeid typeprefix unsigned union uses valuebase valuetype void wchar wstring observation oaifreview int8 uint8 int16 uint16 int32 uint32 int64 uint64 """.split())

def plan(contract,member,profile):
    validate(contract)
    if not isinstance(profile,str) or profile not in PROFILES:
        fail("profile","unknown model projection")
    if not isinstance(member,str) or member not in contract["members"]:
        fail("member","unknown member")
    kind,technology=PROFILES[profile];m=contract["members"][member]
    if m["kind"]!=kind or m.get("type")!="uint32" or (kind=="property" and m["access"]!="read"):
        fail("member","unsupported interaction or type for this model projection")
    if contract.get("profiles") or contract.get("facets") or contract.get("required_extensions"):
        fail("contract","specialized semantics require independently admitted mapping")
    if m.get("unit") or m.get("availability")=="optional":
        fail("member","unit vocabulary or optional availability is not mapped")
    lo,hi=map(int,m.get("range",["0","4294967295"]))
    if profile in ("ifex_event_u32","omg_idl_property_u32","wit_property_u32") and (lo,hi)!=(0,MAX_U32):
        fail("member","restricted model projection cannot express narrower range")
    if profile=="omg_idl_property_u32" and member.lower() in IDL_RESERVED:
        fail("member","reserved or enclosing IDL identifier")
    if profile=="wit_property_u32" and not re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z][a-z0-9]*)*",member):
        fail("member","WIT projection requires lowercase name components")
    return {"format":"oaif.model-plan/2.0.0","profile":profile,"profile_version":PROFILE_VERSION,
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
    lo,hi=map(int,m.get("range",["0","4294967295"]))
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
        return {"@context":"https://www.w3.org/2022/wot/td/v1.1","id":"urn:oaif:"+contract["id"],
            "title":"OAIF synthetic observation","securityDefinitions":{"synthetic_nosec":{"scheme":"nosec"}},
            "security":["synthetic_nosec"],"properties":{name:dict(schema,description=desc,
            readOnly=True,observable=False,forms=[{"href":"https://example.invalid/oaif/"+name,
                "contentType":"application/json","op":"readproperty"}])}}
    if profile=="asyncapi_event_u32":
        return {"asyncapi":"3.0.0","info":{"title":contract["id"],"version":contract["version"]},
            "channels":{name:{"address":name,"messages":{"observation":{"name":"observation",
                "contentType":"application/json","payload":schema}}}},
            "operations":{"sendObservation":{"action":"send","channel":{"$ref":"#/channels/"+name},
                "messages":[{"$ref":"#/channels/"+name+"/messages/observation"}]}}}
    if profile=="omg_idl_property_u32":
        return "module OaifReview {\n  interface Observation {\n    readonly attribute unsigned long "+name+";\n  };\n};\n"
    if profile=="yang_leaf_u32":
        return f'module oaif-observation {{\n  yang-version 1.1;\n  namespace "urn:oaif:review:observation";\n  prefix obs;\n  container observation {{\n    config false;\n    leaf {name} {{\n      type uint32 {{ range "{lo}..{hi}"; }}\n    }}\n  }}\n}}\n'
    if profile=="omg_idl_property_u32" and member.lower() in IDL_RESERVED:
        fail("member","reserved or enclosing IDL identifier")
    if profile=="wit_property_u32":
        return "package oaif:review@"+PROFILE_VERSION+";\ninterface observation {\n  read-"+name.replace("_","-")+": func() -> u32;\n}\nworld observation-provider {\n  export observation;\n}\n"
    if profile=="dbc_signal_u32":
        # Standalone synthetic frame definition; no real vehicle CAN identifier.
        return f'VERSION "OAIF review"\n\nNS_ :\n\nBS_:\n\nBU_: OaifSource OaifSink\n\nBO_ 100 OaifObservation: 4 OaifSource\n SG_ {name} : 0|32@1+ (1,0) [{lo}|{hi}] "" OaifSink\n'
    fail("profile","unknown model projection")

def export(contract,p):
    artifact=native_object(contract,p)
    if isinstance(artifact,str):return artifact
    if p["profile"] in ("vss_sensor_u32","ifex_event_u32"):
        return yaml.safe_dump(artifact,sort_keys=False,allow_unicode=True)
    return json.dumps(artifact,indent=2,ensure_ascii=False)+"\n"

def assert_exact_projection(contract,p,text):
    """Import/check only the exact restricted native projection; no lossy fallback."""
    p=check_plan(contract,p)
    if not isinstance(text,str) or len(text.encode("utf-8"))>65536:fail("artifact","bounded text required")
    expected=native_object(contract,p)
    if isinstance(expected,str):
        # This small DBC profile has no generic DBC parser; parse the normative
        # signal declaration then compare the entire restricted document.
        if text!=expected:fail("artifact","unsupported or changed native text projection")
        if p["profile"]=="dbc_signal_u32":
            match=re.search(r'^ SG_ ([A-Za-z][A-Za-z0-9_]*) : 0\|32@1\+ \(1,0\) \[([0-9]+)\|([0-9]+)\] "" OaifSink$',text,re.M)
            if not match:fail("artifact","unsupported DBC signal declaration")
            actual=match.group(1)
        else:
            actual=p["member"]
    else:
        try:
            actual_object=(parse_yaml(text) if p["profile"] in ("vss_sensor_u32","ifex_event_u32") else parse_json(text.encode("utf-8")))
            check_tree(actual_object)
        except (ValueError,yaml.YAMLError,RecursionError) as exc:
            fail("artifact",f"invalid restricted model: {exc}")
        if canonical(actual_object)!=canonical(expected):
            fail("artifact","model semantics or unsupported fields differ")
        actual=p["member"]
    m=contract["members"][p["member"]]
    return {"status":"EXACT_RESTRICTED_PROJECTION","profile":p["profile"],"contract":p["contract"],
            "member":actual,"kind":m["kind"],"type":"uint32",
            "range":m.get("range",["0","4294967295"]),"native_tool_conformance":"NOT_ASSESSED"}
