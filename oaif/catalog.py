"""Global binding catalogue summary: qualification and evidence basis are read off every row.

Dependency direction (OAIF-QA-007). This module answers one question -- does the published register
describe exactly the profiles this candidate can execute, and under which exercise category -- and it
answers it from tables, never from behaviour. It used to obtain those tables by importing the three
execution modules it reports on; it now imports the registry leaf ``oaif/profile_registry.py`` and the
stable abstraction ``oaif.contract``, and none of ``wire``, ``models`` or the quarantined native
lane. An encoder, a
projection or an SDK ceremony can therefore change without moving what the catalogue means, and the
leaf has no edge back out, so the arrangement cannot form a cycle. ``PROFILE_GROUPS`` and
``ALL_PROFILES`` stay resolvable from this module because ``oaif.status``, ``oaif.vocabulary`` and the
published projections read them through it.
"""
from .contract import data_path,load,structural,fail,digest,validate
from .profile_registry import (ALL_PROFILES, MODEL_PROFILES, NATIVE_PROFILES, PROFILE_GROUPS,
                               PROFILE_VERSION, WIRE_PROFILES)

# The two reading rules a register row carries beside its state, each named for the value it holds:
# NOT_ASSESSED means something else in oaif/digest_index.py and oaif/tck.py, so this module never
# binds that name. ``schemas/binding-catalog.schema.json`` remains the authority on admitted values.
NOT_ASSESSED_BY_REFERENCE_TOOL="NOT_ASSESSED_BY_REFERENCE_TOOL"
QUALIFIED_BY_DECISION="QUALIFIED_BY_DECISION_RECORD"
EVIDENCE_BASES=frozenset(("DEVICE_EXERCISED","HOST_BINDING_ONLY","ABSENCE_REFUTED","NO_SLICE_RECORDED"))
# A row whose recorded proof is the refusal of a dependency the runner does not have refutes that a
# device was reached; it exercises no device capability, so it cannot be promoted by its own result.
ABSENCE_REFUTED="ABSENCE_REFUTED"
DEVICE_BASES=frozenset(("DEVICE_EXERCISED",))

def native_plan(contract: dict, member: str, profile: str) -> dict:
    """Declare one native review profile without importing or executing a provider."""
    validate(contract)
    if not isinstance(profile,str) or profile not in NATIVE_PROFILES:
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
            "member":member,"technology":NATIVE_PROFILES[profile],"scope":"ONE_MEMBER_NATIVE_REVIEW_ONLY"}


def entries() -> list:
    catalog=load(data_path("bindings/catalog.json"))
    structural(catalog,"binding-catalog.schema.json")
    # The merged registry is a dict comprehension keyed by profile name, so a name reused across
    # two layers silently overwrites the earlier row and shrinks the merged set -- and both
    # guards below derive from that shrunken set, so the collision would pass them. The per-layer
    # total is the count the merge must preserve; a mismatch names a reused name, and the gate is
    # closed before the shrunken set can vouch for itself.
    if sum(len(group) for group in PROFILE_GROUPS.values())!=len(ALL_PROFILES):
        fail("catalog","profile name reused across layers")
    entries=catalog["entries"]
    ids=[e["id"] for e in entries]
    if len(set(ids))!=len(ids):fail("catalog","duplicate technology ID")
    implemented=[e for e in entries if e["state"]=="EXECUTABLE_SLICE"]
    if {e["profile"] for e in implemented}!=set(ALL_PROFILES) or len(implemented)!=len(ALL_PROFILES):
        fail("catalog","executable profile registry mismatch")
    if any(e["profile_version"]!=PROFILE_VERSION or e["exercise_kind"]!=ALL_PROFILES[e["profile"]] for e in implemented):
        fail("catalog","executable version or exercise category mismatch")
    # Every row declares an evidence basis from the closed set, and a basis may not claim more than
    # the row's state allows: only an executed slice can claim any exercise, and a planned target
    # records none. The schema bounds the values; this bounds the pairing with ``state``.
    if any(e["evidence_basis"] not in EVIDENCE_BASES for e in entries):
        fail("catalog","evidence basis outside the declared closed set")
    if any(e["evidence_basis"]=="NO_SLICE_RECORDED" for e in implemented):
        fail("catalog","executable slice records no evidence basis")
    if any(e["evidence_basis"]!="NO_SLICE_RECORDED" for e in entries if e["state"]=="PLANNED_NOT_TESTED"):
        fail("catalog","planned target claims an exercised evidence basis")
    return entries

QUALIFIED_STATES=frozenset((QUALIFIED_BY_DECISION,))
# ``QUALIFIED_STATES`` is no longer empty, so the census below is a measurement of the register and
# not a restatement of a constant: a row that records a real qualification with its decision
# identifier moves ``fully_qualified``, and the schema refuses such a row without that identifier.

def qualification_counts(catalog) -> dict:
    """Derive the qualification census from each row's own recorded state.

    ``fully_qualified`` counts the rows whose ``qualification_state`` is a state the schema admits
    only beside a decision record. ``completion`` is a floor rather than an opinion: it rises to
    COMPLETE only when every catalogued target carries one, which is why no amount of executable
    evidence alone can lift the gate.
    """
    qualified=[e for e in catalog if e["qualification_state"] in QUALIFIED_STATES]
    return {"fully_qualified":len(qualified),
            "qualified_ids":sorted(e["id"] for e in qualified),
            "completion":"COMPLETE" if catalog and len(qualified)==len(catalog) else "BLOCKED"}

def evidence_counts(catalog) -> dict:
    """Partition the register by the evidence basis each row declares for itself."""
    bases={}
    for name in sorted(EVIDENCE_BASES):
        bases[name]=len([e for e in catalog if e["evidence_basis"]==name])
    return {"evidence_basis_counts":bases,
            "absence_refuted_slices":bases[ABSENCE_REFUTED],
            "device_exercised_slices":len([e for e in catalog if e["evidence_basis"] in DEVICE_BASES]),
            "absence_refuted_ids":sorted(e["id"] for e in catalog if e["evidence_basis"]==ABSENCE_REFUTED),
            "device_exercised_ids":sorted(e["id"] for e in catalog if e["evidence_basis"] in DEVICE_BASES)}

def unqualified_entries(catalog) -> list:
    """Entries whose qualification is still outstanding.

    A row is qualified only when it carries ``QUALIFIED_BY_DECISION_RECORD`` beside the decision
    identifier its state demands; an executable slice proves a reference exercise ran, not that an
    independent party approved it, so the register's authored rows stay on this list.
    """
    return [e for e in catalog if e["qualification_state"] not in QUALIFIED_STATES
            or not e.get("qualification_decision","").strip()]

def backlog_row(e) -> dict:
    return {"id":e["id"],"name":e["name"],"layer":e["layer"],"state":e["state"],
            "exercise_kind":e["exercise_kind"],"executable_slice":e["state"]=="EXECUTABLE_SLICE",
            "evidence_basis":e["evidence_basis"],
            "qualification_state":e["qualification_state"],
            "next_qualification_action":e["qualification"],"publisher":e["reference"]}

def summary(include_remaining=False) -> dict:
    catalog=entries()
    implemented=[e for e in catalog if e["state"]=="EXECUTABLE_SLICE"]
    planned=[e for e in catalog if e["state"]=="PLANNED_NOT_TESTED"]
    unqualified=unqualified_entries(catalog)
    qualification=qualification_counts(catalog)
    evidence=evidence_counts(catalog)
    # The two backlogs are different populations: the implementation backlog is the targets with
    # no slice yet, the qualification backlog is every target whose evidence still needs approval,
    # which includes the executable-but-unqualified slices a planned-only list silently drops.
    r={"catalog_entries":len(catalog),"executable_slices":len(implemented),
        "wire_slices":len(WIRE_PROFILES),"model_slices":len(MODEL_PROFILES),"native_slices":len(NATIVE_PROFILES),
        "planned_not_tested":len(planned),
        "fully_qualified":qualification["fully_qualified"],"completion":qualification["completion"],
        "qualification":NOT_ASSESSED_BY_REFERENCE_TOOL if all(e["qualification_state"]==NOT_ASSESSED_BY_REFERENCE_TOOL for e in catalog)
                        else "MIXED_REGISTER_STATES",
        "unqualified_ids":sorted(e["id"] for e in unqualified)}
    r.update(evidence)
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
