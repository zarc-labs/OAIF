"""Global binding catalogue summary: no unqualified entries become eligible."""
from .contract import ROOT,load,structural,fail
from . import wire,models,native

PROFILE_GROUPS={"WIRE":wire.PROFILES,"MODEL":models.PROFILES,"NATIVE":native.PROFILES}
ALL_PROFILES={name:kind for kind,group in PROFILE_GROUPS.items() for name in group}

def entries():
    catalog=load(ROOT/"bindings/catalog.json")
    structural(catalog,"binding-catalog.schema.json")
    entries=catalog["entries"]
    ids=[e["id"] for e in entries]
    if len(set(ids))!=len(ids):fail("catalog","duplicate technology ID")
    implemented=[e for e in entries if e["state"]=="EXECUTABLE_SLICE"]
    if {e["profile"] for e in implemented}!=set(ALL_PROFILES) or len(implemented)!=len(ALL_PROFILES):
        fail("catalog","executable profile registry mismatch")
    if any(e["profile_version"]!=wire.PROFILE_VERSION or e["exercise_kind"]!=ALL_PROFILES[e["profile"]] for e in implemented):
        fail("catalog","executable version or exercise category mismatch")
    return entries

def summary(include_remaining=False):
    catalog=entries()
    implemented=[e for e in catalog if e["state"]=="EXECUTABLE_SLICE"]
    r={"catalog_entries":len(catalog),"executable_slices":len(implemented),
        "wire_slices":len(wire.PROFILES),"model_slices":len(models.PROFILES),"native_slices":len(native.PROFILES),
        "planned_not_tested":len(catalog)-len(implemented),
        "fully_qualified":0,"completion":"BLOCKED",
        "qualification":"NOT_ASSESSED_BY_REFERENCE_TOOL",
        "unqualified_ids":sorted(e["id"] for e in catalog)}
    if include_remaining:
        r["remaining"]=[{"id":e["id"],"name":e["name"],"layer":e["layer"],
                         "next_qualification_action":e["qualification"],"publisher":e["reference"]}
                        for e in catalog if e["state"]=="PLANNED_NOT_TESTED"]
    return r
