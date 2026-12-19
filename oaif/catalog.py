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
    if any(e["profile_version"]!=wire.VERSION or e["exercise_kind"]!=ALL_PROFILES[e["profile"]] for e in implemented):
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

PLANNED="PLANNED_NOT_TESTED"

def planned_entries():
    """Additive cross-check for the catalog half ``entries`` leaves unexamined.

    ``entries`` enforces catalog-to-code agreement for executable slices only. This
    covers declared-but-not-executable rows: such a row must not carry executable
    registry fields, must not shadow an executable technology and must state its own
    scope, next qualification action and public reference. Nothing here widens the
    behavior of ``entries`` or ``summary``.
    """
    rows=entries()
    executable=[e for e in rows if e["state"]=="EXECUTABLE_SLICE"]
    executable_ids={e["id"] for e in executable}
    planned=[e for e in rows if e["state"]==PLANNED]
    if len(executable)+len(planned)!=len(rows):fail("catalog","catalog state partition mismatch")
    for e in planned:
        if e["profile"] or e["profile_version"] or e["exercise_kind"]:
            fail("catalog","planned entry carries executable registry fields")
        if e["id"] in executable_ids:fail("catalog","planned entry duplicates executable technology")
        if not e["scope"] or not e["qualification"] or not e["reference"].startswith("https://"):
            fail("catalog","planned entry lacks scope, next action or reference")
    return planned

def claim_surface():
    """Derived counts for specification prose; every such number must come from here.

    Raises when the flat ``summary`` fields drift from ``PROFILE_GROUPS`` (for example
    a new group with no summary field) or when the planned rows disagree with the
    executable registry.
    """
    groups={kind:len(members) for kind,members in PROFILE_GROUPS.items()}
    report=summary()
    for kind,count in groups.items():
        if report.get(kind.lower()+"_slices")!=count:fail("catalog","summary omits or misstates group "+kind)
    if sum(groups.values())!=len(ALL_PROFILES):fail("catalog","profile groups overlap or omit entries")
    if report["executable_slices"]!=len(ALL_PROFILES):fail("catalog","executable slice count disagrees with registry")
    planned=planned_entries()
    if len(planned)!=report["planned_not_tested"]:fail("catalog","planned entry count mismatch")
    if report["catalog_entries"]!=len(planned)+len(ALL_PROFILES):fail("catalog","catalog total mismatch")
    return {"groups":groups,"executable":len(ALL_PROFILES),"planned":len(planned),
            "catalog_entries":report["catalog_entries"],"completion":report["completion"],
            "fully_qualified":report["fully_qualified"],"qualification":report["qualification"]}
