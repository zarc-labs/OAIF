"""Global binding catalogue summary: no unqualified entries become eligible."""
from .contract import ROOT,load,structural,fail
from .wire import PROFILES,VERSION

def summary():
    catalog=load(ROOT/"bindings/catalog.json")
    structural(catalog,"binding-catalog.schema.json")
    entries=catalog["entries"]
    ids=[e["id"] for e in entries]
    if len(set(ids))!=len(ids):fail("catalog","duplicate technology ID")
    implemented=[e for e in entries if e["state"]=="EXECUTABLE_SLICE"]
    if {e["profile"] for e in implemented}!=set(PROFILES) or len(implemented)!=len(PROFILES):
        fail("catalog","executable profile registry mismatch")
    if any(e["profile_version"]!=VERSION for e in implemented):
        fail("catalog","executable version mismatch")
    return {"catalog_entries":len(entries),"executable_slices":len(implemented),
            "planned_not_tested":len(entries)-len(implemented),
            "fully_qualified":0,"completion":"BLOCKED",
            "qualification":"NOT_ASSESSED_BY_REFERENCE_TOOL",
            "unqualified_ids":sorted(ids)}
