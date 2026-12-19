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

QUALIFIED_STATES=frozenset()  # no catalog state records an approved qualification

def unqualified_entries(catalog):
    """Entries whose qualification is still outstanding.

    ``binding-catalog.schema.json`` allows only EXECUTABLE_SLICE and PLANNED_NOT_TESTED, so
    every entry is unqualified and this is the whole register; an executable slice proves a
    reference exercise ran, not that an independent party approved it.
    """
    return [e for e in catalog if e["state"] not in QUALIFIED_STATES]

def backlog_row(e):
    return {"id":e["id"],"name":e["name"],"layer":e["layer"],"state":e["state"],
            "exercise_kind":e["exercise_kind"],"executable_slice":e["state"]=="EXECUTABLE_SLICE",
            "next_qualification_action":e["qualification"],"publisher":e["reference"]}

def summary(include_remaining=False):
    catalog=entries()
    implemented=[e for e in catalog if e["state"]=="EXECUTABLE_SLICE"]
    planned=[e for e in catalog if e["state"]=="PLANNED_NOT_TESTED"]
    unqualified=unqualified_entries(catalog)
    # The two backlogs are different populations: the implementation backlog is the targets with
    # no slice yet, the qualification backlog is every target whose evidence still needs approval,
    # which includes the executable-but-unqualified slices a planned-only list silently drops.
    r={"catalog_entries":len(catalog),"executable_slices":len(implemented),
        "wire_slices":len(wire.PROFILES),"model_slices":len(models.PROFILES),"native_slices":len(native.PROFILES),
        "planned_not_tested":len(planned),
        "fully_qualified":0,"completion":"BLOCKED",
        "qualification":"NOT_ASSESSED_BY_REFERENCE_TOOL",
        "unqualified_ids":sorted(e["id"] for e in unqualified)}
    if include_remaining:
        # ``remaining`` keeps its published meaning (planned targets only) because the CLI
        # dispatch prints this payload as-is; the explicit partitions below are the honest
        # split and must be used whenever "what is left" is enumerated.
        r["remaining"]=[backlog_row(e) for e in planned]
        r["implementation_backlog"]=[backlog_row(e) for e in planned]
        r["qualification_backlog"]=[backlog_row(e) for e in unqualified]
        r["backlog_partition_counts"]={"remaining":len(r["remaining"]),
            "implementation_backlog":len(r["implementation_backlog"]),
            "qualification_backlog":len(r["qualification_backlog"]),
            "executable_and_unqualified":len([e for e in unqualified if e["state"]=="EXECUTABLE_SLICE"])}
    return r
