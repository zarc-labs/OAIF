"""Review-only profile declaration, capability selection and negotiation model.

Vendor-neutral: the model operates on abstract profile declarations only and
carries no implementation-specific assumptions. Every refusal is a structured
outcome (a status plus details); there are no silent defaults. Nothing in this
module admits normative status, approves a profile, or authorizes a release.
"""
import re

FORMAT = "oaif.profile-declaration-catalog/1"
MAX_AMOUNT = 10 ** 12
TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9._-]{0,63}")
REVISION = re.compile(r"(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}")

DIMENSIONS = ("capability", "version", "representation", "resource", "combination")

REFUSAL_STATUSES = frozenset({
    "INVALID_CATALOG", "INVALID_ENDPOINT", "UNKNOWN_PROFILE_REVISION",
    "UNKNOWN_CAPABILITY", "INVALID_SELECTION", "UNSUPPORTED_FEATURE",
    "MISSING_FEATURE_DEPENDENCY", "INCOMPATIBLE_CAPABILITY_VERSION",
    "NO_SHARED_REPRESENTATION", "RESOURCE_BUDGET_MISSING",
    "RESOURCE_UNSATISFIED", "INCOMPATIBLE_COMBINATION",
})


def token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


def revision(value):
    return (isinstance(value, str) and REVISION.fullmatch(value) is not None
            and all(int(part) <= 65535 for part in value.split(".")))


def fields(value, expected):
    return isinstance(value, dict) and set(value) == set(expected)


def unique_tokens(value):
    return (isinstance(value, list) and all(token(x) for x in value)
            and len(set(value)) == len(value))


def amount(value, minimum):
    return (isinstance(value, int) and not isinstance(value, bool)
            and minimum <= value <= MAX_AMOUNT)


def ref(profile):
    return profile["id"] + "@" + profile["revision"]


def profile_ref(value):
    return fields(value, ("id", "revision")) and token(value["id"]) and revision(value["revision"])


def pair_list(value):
    return (isinstance(value, list) and all(profile_ref(x) for x in value)
            and len({ref(x) for x in value}) == len(value))


def acyclic(graph):
    # Iterative topological validation also handles long, acyclic chains.
    remaining = {node: set(edges) for node, edges in graph.items()}
    if any(not edges <= graph.keys() for edges in remaining.values()):
        raise ValueError("missing reference")
    while remaining:
        roots = {node for node, edges in remaining.items() if not edges}
        if not roots:
            raise ValueError("cycle")
        remaining = {node: edges - roots for node, edges in remaining.items()
                     if node not in roots}


def validate_catalog(doc):
    """Return {ref: profile} for a well-formed catalog; raise ValueError otherwise."""
    if (not fields(doc, ("format", "status", "normative_admission", "profiles"))
            or doc["format"] != FORMAT or doc["status"] != "REVIEW_ONLY"
            or doc["normative_admission"] is not False
            or not isinstance(doc["profiles"], list) or not doc["profiles"]):
        raise ValueError("catalog")
    catalog = {}
    for profile in doc["profiles"]:
        if (not fields(profile, ("id", "revision", "capabilities", "depends", "excludes"))
                or not token(profile["id"]) or not revision(profile["revision"])
                or ref(profile) in catalog
                or not isinstance(profile["capabilities"], list)
                or not pair_list(profile["depends"]) or not pair_list(profile["excludes"])):
            raise ValueError("profile")
        capabilities = {}
        for capability in profile["capabilities"]:
            if (not fields(capability, ("id", "version", "requires", "representations", "resources"))
                    or not token(capability["id"]) or capability["id"] in capabilities
                    or not revision(capability["version"])
                    or not unique_tokens(capability["requires"])
                    or not unique_tokens(capability["representations"])
                    or not capability["representations"]):
                raise ValueError("capability")
            resources = capability["resources"]
            if (not isinstance(resources, list)
                    or not all(fields(r, ("kind", "amount")) and token(r["kind"])
                               and amount(r["amount"], 1) for r in resources)
                    or len({r["kind"] for r in resources}) != len(resources)):
                raise ValueError("resource annotation")
            capabilities[capability["id"]] = capability
        if not all(dep <= capabilities.keys() for dep in
                   (set(c["requires"]) for c in capabilities.values())):
            raise ValueError("unknown feature requirement")
        acyclic({cid: c["requires"] for cid, c in capabilities.items()})
        key = ref(profile)
        if any(ref(d) == key for d in profile["depends"]) or any(
                ref(x) == key for x in profile["excludes"]):
            raise ValueError("self reference")
        catalog[key] = profile
    for key, profile in catalog.items():
        if any(ref(d) not in catalog for d in profile["depends"]):
            raise ValueError("invalid dependency")
        if any(ref(x) not in catalog for x in profile["excludes"]):
            raise ValueError("invalid exclusion")
    acyclic({key: [ref(d) for d in profile["depends"]] for key, profile in catalog.items()})
    return catalog


def select_capabilities(doc, profile, requested):
    """Expand a capability selection with transitive intra-profile requirements."""
    try:
        catalog = validate_catalog(doc)
    except ValueError as error:
        return {"status": "INVALID_CATALOG", "details": {"reason": str(error)}}
    if not profile_ref(profile):
        return {"status": "INVALID_ENDPOINT", "details": {"side": "selection", "reason": "profile"}}
    key = ref(profile)
    if key not in catalog:
        return {"status": "UNKNOWN_PROFILE_REVISION", "details": {"profile": key}}
    if not unique_tokens(requested):
        return {"status": "INVALID_SELECTION", "details": {"reason": "capabilities"}}
    declared = {c["id"]: c for c in catalog[key]["capabilities"]}
    for capability in sorted(requested):
        if capability not in declared:
            return {"status": "UNKNOWN_CAPABILITY",
                    "details": {"profile": key, "capability": capability}}
    selected = set(requested)
    changed = True
    while changed:
        changed = False
        for capability in sorted(selected):
            for dependency in declared[capability]["requires"]:
                if dependency not in selected:
                    selected.add(dependency)
                    changed = True
    return {"status": "OK", "profile": key, "selected": [
        {"id": capability, "version": declared[capability]["version"],
         "representations": sorted(declared[capability]["representations"])}
        for capability in sorted(selected)]}


def depends_closure(catalog, key):
    closure = {key}
    changed = True
    while changed:
        changed = False
        for member in sorted(closure):
            for dependency in catalog[member]["depends"]:
                target = ref(dependency)
                if target not in closure:
                    closure.add(target)
                    changed = True
    return closure


def composition_failure(catalog, closure):
    for member in sorted(closure):
        for exclusion in catalog[member]["excludes"]:
            target = ref(exclusion)
            if target in closure:
                return {"excluded_by": member, "excluded": target}
    return None


def compose(doc, refs):
    """Resolve the transitive dependency closure of selected profile refs."""
    try:
        catalog = validate_catalog(doc)
    except ValueError as error:
        return {"status": "INVALID_CATALOG", "details": {"reason": str(error)}}
    if not (isinstance(refs, list) and all(profile_ref(x) for x in refs)
            and len({ref(x) for x in refs}) == len(refs)):
        return {"status": "INVALID_SELECTION", "details": {"reason": "profile refs"}}
    closure = set()
    for item in refs:
        key = ref(item)
        if key not in catalog:
            return {"status": "UNKNOWN_PROFILE_REVISION", "details": {"profile": key}}
        closure |= depends_closure(catalog, key)
    failure = composition_failure(catalog, closure)
    if failure:
        return {"status": "INCOMPATIBLE_COMBINATION", "details": failure}
    return {"status": "OK", "closure": sorted(closure)}


def _provider_shape(value):
    return (fields(value, ("profile", "offers")) and profile_ref(value["profile"])
            and unique_tokens(value["offers"]) and bool(value["offers"]))


def _consumer_shape(value):
    if not (fields(value, ("profile", "needs", "representations", "budget"))
            and profile_ref(value["profile"]) and isinstance(value["needs"], list)
            and all(fields(n, ("id",)) or fields(n, ("id", "version")) for n in value["needs"])
            and all(token(n["id"]) for n in value["needs"])
            and len({n["id"] for n in value["needs"]}) == len(value["needs"])
            and all(revision(n["version"]) for n in value["needs"] if "version" in n)
            and unique_tokens(value["representations"]) and value["representations"]
            and isinstance(value["budget"], dict)
            and all(token(k) and amount(v, 0) for k, v in value["budget"].items())):
        return False
    return True


def negotiate(doc, provider, consumer):
    """Negotiate one provider endpoint against one consumer endpoint.

    Returns a structured outcome: {"status": "OK", ...} or a refusal carrying
    a status from REFUSAL_STATUSES plus non-empty details. Every refusal case
    produces this structured outcome; nothing defaults silently.
    """
    try:
        catalog = validate_catalog(doc)
    except ValueError as error:
        return {"status": "INVALID_CATALOG", "details": {"reason": str(error)}}
    if not _provider_shape(provider):
        return {"status": "INVALID_ENDPOINT", "details": {"side": "provider", "reason": "shape"}}
    if not _consumer_shape(consumer):
        return {"status": "INVALID_ENDPOINT", "details": {"side": "consumer", "reason": "shape"}}
    provider_key = ref(provider["profile"])
    consumer_key = ref(consumer["profile"])
    if provider_key not in catalog:
        return {"status": "UNKNOWN_PROFILE_REVISION",
                "details": {"side": "provider", "profile": provider_key}}
    if consumer_key not in catalog:
        return {"status": "UNKNOWN_PROFILE_REVISION",
                "details": {"side": "consumer", "profile": consumer_key}}
    declared = {c["id"]: c for c in catalog[provider_key]["capabilities"]}
    for capability in sorted(provider["offers"]):
        if capability not in declared:
            return {"status": "UNKNOWN_CAPABILITY",
                    "details": {"side": "provider", "profile": provider_key,
                                "capability": capability}}
    # Dependency composition: offered capabilities pull in their transitive
    # intra-profile requirements; an unoffered requirement is a refusal.
    for capability in sorted(provider["offers"]):
        missing = sorted(d for d in declared[capability]["requires"]
                         if d not in provider["offers"])
        if missing:
            return {"status": "MISSING_FEATURE_DEPENDENCY",
                    "details": {"capability": capability, "dependency": missing[0]}}
    offered = set(provider["offers"])
    needs = {n["id"]: n for n in consumer["needs"]}
    unsupported, mismatched, selected = [], [], []
    for capability in sorted(needs):
        if capability not in offered:
            unsupported.append(capability)
        elif "version" in needs[capability] and needs[capability]["version"] != declared[capability]["version"]:
            mismatched.append(capability)
        else:
            selected.append(capability)
    # Representation compatibility per selected capability.
    shared, representation_failures = {}, []
    for capability in selected:
        common = sorted(set(declared[capability]["representations"])
                        & set(consumer["representations"]))
        if not common:
            representation_failures.append(capability)
        shared[capability] = common
    # Resource requirements: aggregate annotations must fit the consumer budget.
    required = {}
    for capability in selected:
        for resource in declared[capability]["resources"]:
            required[resource["kind"]] = required.get(resource["kind"], 0) + resource["amount"]
    budget_failures = []
    for kind in sorted(required):
        if kind not in consumer["budget"]:
            budget_failures.append(("RESOURCE_BUDGET_MISSING", {"kind": kind}))
        elif consumer["budget"][kind] < required[kind]:
            budget_failures.append(("RESOURCE_UNSATISFIED", {"kind": kind,
                                    "required": required[kind],
                                    "available": consumer["budget"][kind]}))
    # Combination dimension: exclusions inside the dependency closures.
    closure = depends_closure(catalog, provider_key) | depends_closure(catalog, consumer_key)
    failure = composition_failure(catalog, closure)
    matrix = {
        "capability": "INCOMPATIBLE" if unsupported else "COMPATIBLE",
        "version": "INCOMPATIBLE" if mismatched else "COMPATIBLE",
        "representation": "INCOMPATIBLE" if representation_failures else "COMPATIBLE",
        "resource": "INCOMPATIBLE" if budget_failures else "COMPATIBLE",
        "combination": "INCOMPATIBLE" if failure else "COMPATIBLE",
    }
    if unsupported:
        return {"status": "UNSUPPORTED_FEATURE",
                "details": {"capability": unsupported[0]}, "matrix": matrix}
    if mismatched:
        capability = mismatched[0]
        return {"status": "INCOMPATIBLE_CAPABILITY_VERSION",
                "details": {"capability": capability,
                            "required": needs[capability]["version"],
                            "offered": declared[capability]["version"]},
                "matrix": matrix}
    if representation_failures:
        return {"status": "NO_SHARED_REPRESENTATION",
                "details": {"capability": representation_failures[0]}, "matrix": matrix}
    if budget_failures:
        status, details = budget_failures[0]
        return {"status": status, "details": details, "matrix": matrix}
    if failure:
        return {"status": "INCOMPATIBLE_COMBINATION", "details": failure, "matrix": matrix}
    return {"status": "OK", "matrix": matrix,
            "selected": [{"id": c, "version": declared[c]["version"],
                          "representations": shared[c]} for c in sorted(selected)],
            "closure": sorted(closure)}