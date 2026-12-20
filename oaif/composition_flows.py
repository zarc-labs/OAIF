"""Member-level flow model: dependencies, transformations, component isolation, end-to-end paths.

OAIF-002. The composition document pins contracts and names which roles a component plays, but it
says nothing about *which member of a contract feeds which member of the next*: the graph in
``specification/architecture.md:21`` is a review graph of contracts, and a review that inferred a
flow from contract order would be inventing structure the author never declared. So this module
defines the shape of an explicit flow model, enforces it, and refuses the near-misses.

The model is a separate document handed to ``validate_composition`` beside the composition and its
pins, because ``schemas/composition.schema.json`` closes the composition document at every level it
declares (its root, ``components.*`` and ``connections[]`` items all set ``additionalProperties``
false), so new model content cannot be added to a composition without a schema change this reviewer
does not own. Four sections exist, each a list of entries with exactly the keys below:

    dependencies     id, from{contract,member}, to{contract,member}, via, boundary?, transformations
    transformations  id, contract, member, facet, fields, effect
    boundaries       id, component, isolation, separates
    paths            id, steps, obligations

Every identifier must match the name production the composition schema declares, every endpoint
must resolve to a pinned contract and to a member that contract declares, every facet must be one
the interface schema declares, and every isolation level must be one it enumerates. Nothing is
invented: the closed key sets, the name pattern, the facet groups and the isolation vocabulary are
read from the two schemas at call time.

Three rules keep the model honest rather than merely well-formed:

  * a dependency names the component that carries it (``via``), so the model cannot smuggle in a
    topology the composition does not draw;
  * a dependency whose endpoints declare different state disciplines must be separated by an
    isolating component boundary *and* must cite a transformation stating what carries the state
    across, or it is refused (OAIF-001's data-flow scope);
  * a transformation must be cited by a dependency, and a boundary must be crossed by one: an
    uncited transformation or an unexercised isolation claim is a declaration the review would get
    credit for and no path uses.

A composition that declares no flow model at all is not refused: the model is additional content,
and the pre-OAIF-002 reviews in ``examples/`` carry none. What changes is that the absence becomes a
reported, unresolved state instead of a silent one -- ``flows`` says ``declared: false`` and every
component seam contributes an unresolved obligation naming the members it never related.
"""
from __future__ import annotations

import re

from .composition_scopes import facet_group, isolates, isolation_levels
from .contract import fail, read_local_schema

# The four sections a flow model may declare, and the exact keys of their entries. A key outside
# this table is refused rather than ignored: a typo in a flow model reads as an absent obligation,
# which is the failure mode OAIF-002 exists to close.
MODEL_SECTIONS = ("dependencies", "transformations", "boundaries", "paths")
ENTRY_KEYS = {
    "dependencies": ("id", "from", "to", "via", "boundary", "transformations"),
    "transformations": ("id", "contract", "member", "facet", "fields", "effect"),
    "boundaries": ("id", "component", "isolation", "separates"),
    "paths": ("id", "steps", "obligations"),
}
# One key may be absent: a dependency that stays inside one subsystem states no boundary. Every
# other key of every section is required, and the flow endpoint object names exactly these two.
OPTIONAL_KEYS = frozenset({("dependencies", "boundary")})
# The singular noun each section's entry is called in a refusal. Truncating the "s" would print
# "dependencie" and "boundarie" in a reason sentence a reader is meant to act on, so the nouns are
# declared next to the key sets they describe.
ENTRY_NOUN = {"dependencies": "dependency", "transformations": "transformation",
              "boundaries": "boundary", "paths": "path"}
ENDPOINT_KEYS = ("contract", "member")
# The state facet is the one this module compares across a dependency, because OAIF-001 made the
# state discipline scoped: a crossing of two disciplines is exactly the hand-off a reader must see.
_STATE_FACET = "state"
_MODE_KEY = "mode"


def flow_name_pattern() -> str:
    """The identifier production the composition schema declares for a name."""
    return read_local_schema("composition.schema.json")["$defs"]["name"]["pattern"]


def facet_groups() -> tuple[str, ...]:
    """The facet groups a transformation or a path obligation may name, from the interface schema."""
    groups = tuple(read_local_schema("interface.schema.json")["$defs"]["facets"]["properties"])
    if not groups:
        fail("model", "the interface schema declares no facet groups for a flow model to name")
    return groups


def _is_name(value) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(flow_name_pattern(), value))


def _named(value, where: str) -> str:
    if not _is_name(value):
        fail(where, f"{value!r} is not an identifier the composition schema declares")
    return value


def _entry_keys(entry: dict, section: str, where: str) -> None:
    declared = ENTRY_KEYS[section]
    unknown = sorted(set(entry) - set(declared))
    missing = sorted(key for key in declared
                     if (section, key) not in OPTIONAL_KEYS and key not in entry)
    if unknown:
        fail(where, "declares key(s) " + ", ".join(repr(key) for key in unknown)
             + f"; a flow model {ENTRY_NOUN[section]} states only " + ", ".join(declared))
    if missing:
        fail(where, "omits key(s) " + ", ".join(repr(key) for key in missing)
             + f"; every flow model {ENTRY_NOUN[section]} states them, because an absent field here "
               "reads as an obligation nobody declared")


def _endpoint(value, pinned: dict, where: str) -> tuple[str, str]:
    if not isinstance(value, dict) or set(value) != set(ENDPOINT_KEYS):
        fail(where, "must be an object naming exactly " + ", ".join(ENDPOINT_KEYS)
             + "; a flow dependency is between two declared members, never between two contracts")
    alias = _named(value["contract"], where + ".contract")
    member = _named(value["member"], where + ".member")
    if alias not in pinned:
        fail(where, f"names contract {alias!r}, which the review pins under no such alias")
    members = pinned[alias].get("members") or {}
    if member not in members:
        fail(where, f"names member {member!r} of contract {alias}, which declares "
             + (", ".join(sorted(members)) if members else "no members")
             + "; a flow endpoint that resolves to nothing is how an obligation goes missing")
    return alias, member


def _reference_list(values, known: dict, section: str, where: str, *, allow_empty: bool) -> list[str]:
    if not isinstance(values, list):
        fail(where, "must be a list of " + section + " identifiers")
    if not values and not allow_empty:
        fail(where, "must list at least one " + section + " identifier; an empty list states that "
             "nothing relates here, which this reviewer reports rather than reading as satisfaction")
    named = [_named(value, f"{where}[{index}]") for index, value in enumerate(values)]
    if len(set(named)) != len(named):
        fail(where, "repeats an identifier; the model must say each thing once")
    for value in named:
        if value not in known:
            fail(where, f"names {section} {value!r}, which the model does not declare")
    return named


def check_model(model, pinned: dict, components: dict, *, where: str = "model") -> dict | None:
    """Validate a member-level flow model against the pins and the graph, and normalise it.

    Returns ``{section: {id: entry}}`` with dependency endpoints resolved to ``(alias, member)``
    pairs, or ``None`` when the composition declares no model. Raises ``InvalidContract`` for a
    shape, a reference or a rule that does not hold.
    """
    if model is None:
        return None
    if not isinstance(model, dict):
        fail(where, "must be an object declaring flow model sections")
    unknown = sorted(set(model) - set(MODEL_SECTIONS))
    if unknown:
        fail(where, "declares section(s) " + ", ".join(repr(key) for key in unknown)
             + "; this reviewer reads " + ", ".join(MODEL_SECTIONS))
    normalized: dict[str, dict] = {}
    for section in MODEL_SECTIONS:
        entries = model.get(section) or []
        if not isinstance(entries, list):
            fail(f"{where}.{section}", "must be a list of entries")
        by_id: dict[str, dict] = {}
        for index, entry in enumerate(entries):
            origin = f"{where}.{section}[{index}]"
            if not isinstance(entry, dict):
                fail(origin, "must be an object")
            _entry_keys(entry, section, origin)
            identifier = _named(entry["id"], origin + ".id")
            if identifier in by_id:
                fail(origin, f"repeats the {ENTRY_NOUN[section]} identifier {identifier!r}")
            by_id[identifier] = {"id": identifier, **entry, "origin": origin}
        normalized[section] = by_id
    dependencies = normalized["dependencies"]
    transformations = normalized["transformations"]
    boundaries = normalized["boundaries"]
    if not dependencies:
        fail(where + ".dependencies", "declares no dependency; a flow model that relates no members "
             "leaves every obligation of the assembly unresolved by construction")
    for dependency in dependencies.values():
        origin = dependency["origin"]
        if not isinstance(dependency["from"], dict) or not isinstance(dependency["to"], dict):
            fail(origin, "'from' and 'to' must each be an endpoint object")
        dependency["source"] = _endpoint(dependency["from"], pinned, origin + ".from")
        dependency["sink"] = _endpoint(dependency["to"], pinned, origin + ".to")
        if dependency["source"] == dependency["sink"]:
            fail(origin, "flows a member into itself; a dependency relates two declared members")
        carrier = _named(dependency["via"], origin + ".via")
        if carrier not in components:
            fail(origin + ".via", f"names component {carrier!r}, which the composition draws no "
                 "such node; a dependency must be carried by a component the review already names, "
                 "so the model adds no topology")
        roles = set(components[carrier].get("provides") or ()) | set(
            components[carrier].get("requires") or ())
        for alias, _member in (dependency["source"], dependency["sink"]):
            if alias not in roles:
                fail(origin + ".via", f"carries {dependency['id']} through {carrier}, which names "
                     f"contract {alias} among none of its roles; the component that carries a "
                     "dependency is the component that plays both ends of it")
        dependency["cited"] = _reference_list(dependency["transformations"], transformations,
                                             "transformation", origin + ".transformations",
                                             allow_empty=True)
        # ``boundary`` is the one optional key of a dependency (OPTIONAL_KEYS): a dependency that
        # stays inside one subsystem states no boundary, and the normalised entry carries the key
        # only when the author wrote it. Reading it with the dict index would raise KeyError -- an
        # unwrapped traceback, not a refusal -- for exactly the shape the docstring allows.
        boundary = dependency.get("boundary")
        if boundary is None:
            dependency["boundary_id"] = None
        else:
            dependency["boundary_id"] = _named(boundary, origin + ".boundary")
            if dependency["boundary_id"] not in boundaries:
                fail(origin + ".boundary", f"names boundary {dependency['boundary_id']!r}, which "
                     "the model declares no such boundary")
    for transformation in transformations.values():
        origin = transformation["origin"]
        transformation["endpoint"] = _endpoint({"contract": transformation["contract"],
                                               "member": transformation["member"]}, pinned, origin)
        facet = _named(transformation["facet"], origin + ".facet")
        if facet not in facet_groups():
            fail(origin + ".facet", "names facet group " + repr(facet) + "; the interface schema "
                 "declares " + ", ".join(facet_groups()))
        transformation["facet_group"] = facet
        fields = transformation["fields"]
        if not isinstance(fields, list) or not fields:
            fail(origin + ".fields", "must list the facet fields the transformation acts on; an "
                 "unnamed field is an obligation attributed to nothing")
        alias, _member = transformation["endpoint"]
        stated = facet_group(pinned[alias], facet)
        for field in fields:
            if not _is_name(field):
                fail(origin + ".fields", f"names field {field!r}, which is not an identifier the "
                     "composition schema declares")
            if field not in stated:
                fail(origin + ".fields", f"acts on {facet}.{field} of contract {alias}, which "
                     f"declares {(', '.join(sorted(stated)) or 'no ' + facet + ' facet')}; a "
                     "transformation may not act on a field the pinned declaration does not state")
        if not isinstance(transformation["effect"], str) or not transformation["effect"].strip():
            fail(origin + ".effect", "must state in prose what the transformation does; this "
                 "reviewer records the sentence and never assesses it")
    for boundary in boundaries.values():
        origin = boundary["origin"]
        carrier = _named(boundary["component"], origin + ".component")
        if carrier not in components:
            fail(origin + ".component", f"names component {carrier!r}, which the composition draws "
                 "no such node")
        level = boundary["isolation"]
        if not isinstance(level, str) or level not in isolation_levels():
            fail(origin + ".isolation", "names isolation level " + repr(level)
                 + "; the interface schema enumerates " + ", ".join(isolation_levels()))
        boundary["isolating"] = isolates(level, origin + ".isolation")
        separated = _reference_list(boundary["separates"], dependencies, "dependency",
                                   origin + ".separates", allow_empty=False)
        for identifier in separated:
            if dependencies[identifier]["via"] != carrier:
                fail(origin + ".separates", f"separates dependency {identifier}, which is carried by "
                     f"component {dependencies[identifier]['via']}; a boundary separates the "
                     "dependencies that cross the component it names, and no others")
    cited_by = {identifier for dependency in dependencies.values()
                for identifier in dependency["cited"]}
    for identifier, transformation in sorted(transformations.items()):
        if identifier not in cited_by:
            fail(transformation["origin"], f"declares transformation {identifier}, which no "
                 "dependency cites; a transformation nobody crosses is a claim no path uses")
    crossed = {dependency["boundary_id"] for dependency in dependencies.values()
               if dependency["boundary_id"]}
    for identifier, boundary in sorted(boundaries.items()):
        if identifier not in crossed:
            fail(boundary["origin"], f"declares boundary {identifier}, which no dependency crosses; "
                 "an isolation claim nothing passes through is unexercised, and a boundary listed "
                 "only in 'separates' does not exercise it either")
    for path in normalized["paths"].values():
        origin = path["origin"]
        path["resolved"] = _reference_list(path["steps"], dependencies, "dependency",
                                          origin + ".steps", allow_empty=False)
        for index in range(len(path["resolved"]) - 1):
            upstream = dependencies[path["resolved"][index]]
            downstream = dependencies[path["resolved"][index + 1]]
            if upstream["sink"] != downstream["source"]:
                fail(origin + ".steps", f"joins {upstream['id']} to {downstream['id']}, but the "
                     f"first ends at {upstream['sink'][0]}.{upstream['sink'][1]} and the second "
                     f"starts at {downstream['source'][0]}.{downstream['source'][1]}; an end-to-end "
                     "path is contiguous through declared members, not a list of unrelated hops")
        obligations = path["obligations"]
        if not isinstance(obligations, list) or not obligations:
            fail(origin + ".obligations", "must list the facet groups the path must discharge; a "
                 "path that discharges nothing is a drawing, not an obligation")
        path["facet_groups"] = [_named(group, f"{origin}.obligations[{index}]")
                               for index, group in enumerate(obligations)]
        for group in path["facet_groups"]:
            if group not in facet_groups():
                fail(origin + ".obligations", "names facet group " + repr(group)
                     + "; the interface schema declares " + ", ".join(facet_groups()))
    return normalized


def separated_pairs(model: dict | None) -> set[frozenset[str]]:
    """Contract pairs joined only across an isolating component boundary.

    These are the pairs ``subsystem_scopes`` must not merge: the composition says the two contracts
    are handled by one component and also says a boundary of that component keeps their address
    spaces apart, so the component is a crossing rather than an assembly. A boundary whose isolation
    level the interface schema ranks below the first level that is not a shared address space merges
    the subsystems, because a weaker level is not a separation the reviewer may credit.
    """
    if not model:
        return set()
    pairs: set[frozenset[str]] = set()
    for dependency in model["dependencies"].values():
        boundary_id = dependency["boundary_id"]
        if not boundary_id or not model["boundaries"][boundary_id]["isolating"]:
            continue
        pairs.add(frozenset((dependency["source"][0], dependency["sink"][0])))
    return pairs


def check_state_crossings(model: dict | None, pinned: dict, modes: tuple[str, ...]) -> list[dict]:
    """Refuse a dependency that crosses two state disciplines without saying how.

    OAIF-001's data-flow scope. Two contracts that declare different state disciplines may coexist
    in independent subsystems; what may not happen quietly is a member-level flow that carries data
    from one discipline into the other. Such a hop must name an isolating boundary and cite a
    transformation, which is the model stating the hand-off the reader would otherwise have to trust.
    """
    if not model:
        return []
    rows = []
    for dependency in model["dependencies"].values():
        source_mode = facet_group(pinned[dependency["source"][0]], _STATE_FACET).get(_MODE_KEY)
        sink_mode = facet_group(pinned[dependency["sink"][0]], _STATE_FACET).get(_MODE_KEY)
        if source_mode not in modes or sink_mode not in modes or source_mode == sink_mode:
            rows.append({"id": dependency["id"], "crossing": False,
                         "disciplines": sorted({m for m in (source_mode, sink_mode) if m})})
            continue
        where = "model.dependencies." + dependency["id"]
        if not dependency["boundary_id"]:
            fail(where, f"flows {dependency['source'][0]} ({source_mode}) into "
                 f"{dependency['sink'][0]} ({sink_mode}) across two state disciplines and names no "
                 "component boundary; subsystems that carry different disciplines may coexist, but a "
                 "member-level dependency that crosses them must state the boundary that separates "
                 "them, or the review asserts a coexistence it has not drawn")
        boundary = model["boundaries"][dependency["boundary_id"]]
        if not boundary["isolating"]:
            fail(where, f"crosses boundary {boundary['id']} at isolation level "
                 f"{boundary['isolation']!r} between the {source_mode} and {sink_mode} disciplines; "
                 "the interface schema ranks isolation weakest first, and a level at or below a "
                 "shared address space keeps both contracts in one subsystem, where profiles.md:48 "
                 "rejects the contradiction rather than resolving it by precedence")
        if not dependency["cited"]:
            fail(where, f"crosses from a {source_mode} contract into a {sink_mode} contract with no "
                 "transformation cited; the discipline changes at this hop, so the model must state "
                 "what carries the state across, and an uncited boundary alone does not")
        rows.append({"id": dependency["id"], "crossing": True,
                     "disciplines": sorted({source_mode, sink_mode}),
                     "boundary": boundary["id"], "isolation": boundary["isolation"],
                     "transformations": list(dependency["cited"])})
    return sorted(rows, key=lambda row: row["id"])


def flow_rows(model: dict | None, scopes: dict[str, str], crossings: list[dict]) -> list[dict]:
    """Per-dependency report rows: the members, the component, and the subsystems they belong to."""
    if not model:
        return []
    crossing_by_id = {row["id"]: row for row in crossings if row["crossing"]}
    rows = []
    for dependency in model["dependencies"].values():
        source_alias, source_member = dependency["source"]
        sink_alias, sink_member = dependency["sink"]
        row = {"dependency": dependency["id"],
               "from": f"{source_alias}.{source_member}",
               "to": f"{sink_alias}.{sink_member}",
               "component": dependency["via"],
               "from_subsystem": scopes.get(source_alias),
               "to_subsystem": scopes.get(sink_alias),
               "across_subsystems": scopes.get(source_alias) != scopes.get(sink_alias),
               "boundary": dependency["boundary_id"],
               "transformations": list(dependency["cited"])}
        if dependency["id"] in crossing_by_id:
            row["state_crossing"] = crossing_by_id[dependency["id"]]
        rows.append(row)
    return sorted(rows, key=lambda row: row["dependency"])


def boundary_rows(model: dict | None) -> list[dict]:
    """Per-boundary report rows: the component, the isolation level and what crosses it."""
    if not model:
        return []
    rows = []
    for boundary in model["boundaries"].values():
        rows.append({"boundary": boundary["id"], "component": boundary["component"],
                     "isolation": boundary["isolation"], "isolating": boundary["isolating"],
                     "crossed_by": sorted(identifier for identifier, dependency
                                          in model["dependencies"].items()
                                          if dependency["boundary_id"] == boundary["id"])})
    return sorted(rows, key=lambda row: row["boundary"])


def transformation_rows(model: dict | None) -> list[dict]:
    """Per-transformation report rows, including the dependencies that cite each one."""
    if not model:
        return []
    rows = []
    for transformation in model["transformations"].values():
        rows.append({"transformation": transformation["id"],
                     "member": "{}.{}".format(*transformation["endpoint"]),
                     "facet": transformation["facet_group"],
                     "fields": list(transformation["fields"]),
                     "effect": transformation["effect"],
                     "cited_by": sorted(identifier for identifier, dependency
                                        in model["dependencies"].items()
                                        if transformation["id"] in dependency["cited"])})
    return sorted(rows, key=lambda row: row["transformation"])


def path_rows(model: dict | None, pinned: dict, scopes: dict[str, str]) -> list[dict]:
    """Per-path report rows: the members it walks, the subsystems it crosses, its obligations.

    ``undischarged`` lists the facet groups no contract on the path states. That is a finding the
    review carries openly (``unresolved_flow``), not a satisfied obligation: nothing here measures a
    target, and a facet nobody declares on the path cannot have been met by it.
    """
    if not model:
        return []
    rows = []
    for path in model["paths"].values():
        aliases: list[str] = []
        members: list[str] = []
        for identifier in path["resolved"]:
            dependency = model["dependencies"][identifier]
            for alias, member in (dependency["source"], dependency["sink"]):
                if not aliases or aliases[-1] != alias:
                    aliases.append(alias)
                members.append(f"{alias}.{member}")
        stated = {group for alias in set(aliases) if alias in pinned
                  for group in (pinned[alias].get("facets") or {})}
        rows.append({"path": path["id"], "dependencies": list(path["resolved"]),
                     "members": members, "contracts": sorted(set(aliases)),
                     "subsystems": sorted({scopes[alias] for alias in set(aliases)
                                           if alias in scopes}),
                     "obligations": list(path["facet_groups"]),
                     "discharged": sorted(set(path["facet_groups"]) & stated),
                     "undischarged": sorted(set(path["facet_groups"]) - stated)})
    return sorted(rows, key=lambda row: row["path"])


def path_scopes(model: dict | None, scopes: dict[str, str]) -> dict[str, str]:
    """path identifier -> subsystem containing its first hop, for obligation attribution.

    A path that walks more than one subsystem is attributed to the subsystem containing its first
    declared hop: an obligation belongs where the interaction starts, and this reviewer does not
    invent a merged scope to hold a path that crosses one.
    """
    if not model:
        return {}
    origins = {}
    for path in model["paths"].values():
        first = model["dependencies"][path["resolved"][0]]
        scope = scopes.get(first["source"][0])
        if scope:
            origins[path["id"]] = scope
    return dict(sorted(origins.items()))


def unresolved_flow(model: dict | None, pinned: dict, scopes: dict[str, str],
                    seams: list[dict]) -> list[dict]:
    """Obligations the flow model leaves open, which the review reports and never passes silently.

    Two kinds. A path obligation no contract on the path declares: the model asserts data reaches
    there, and nothing in the pins says what must hold on the way. And a component seam that no
    member-level dependency relates: the composition says two contracts are handled by one component
    but never says which member feeds which, so the seam has no flow to assess.
    """
    entries = []
    for row in path_rows(model, pinned, scopes):
        for group in row["undischarged"]:
            entries.append({"kind": "path_obligation", "path": row["path"], "facet": group,
                            "contracts": row["contracts"],
                            "reason": "path " + row["path"] + " carries data through "
                                      + ", ".join(row["members"]) + " and states the " + group
                                      + " obligation, but no contract on the path declares a "
                                      + group + " facet; the review reports the obligation as open "
                                      "rather than reading it as met"})
    if not model:
        for seam in seams:
            entries.append({"kind": "unrelated_seam", "seam": seam["seam"],
                            "component": seam["component"],
                            "reason": "component " + seam["component"] + " joins " + seam["from"]
                                      + " into " + seam["to"] + " and no member-level dependency "
                                      "relates a member of one to a member of the other, so the "
                                      "review assesses the contract seam and nothing above it"})
        return entries
    related = {(dependency["source"][0], dependency["sink"][0])
               for dependency in model["dependencies"].values()}
    for seam in seams:
        if (seam["from"], seam["to"]) not in related:
            entries.append({"kind": "unrelated_seam", "seam": seam["seam"],
                            "component": seam["component"],
                            "reason": "component " + seam["component"] + " joins " + seam["from"]
                                      + " into " + seam["to"] + " and no member-level dependency "
                                      "relates a member of one to a member of the other, so the "
                                      "contract seam is assessed while the flow across it is not"})
    return entries


def check_flow_claims(entries: list[dict], claiming: tuple[str, ...], registry: dict) -> None:
    """Refuse a claimed profile whose required facet a declared path leaves undischarged.

    A path obligation nobody on the path declares is reported as open, and the review passes on it
    while it claims nothing. A composition that names a profile requiring that facet has made the
    obligation its own (``specification/profiles.md:52``), so the open obligation is a claim the
    review cannot substantiate and the path that left it open is where the refusal points.
    """
    for entry in entries:
        if entry["kind"] != "path_obligation":
            continue
        required = sorted(profile for profile in set(claiming)
                          if entry["facet"] in registry[profile]["required_facets"])
        if required:
            fail("model.paths." + entry["path"], "leaves the " + entry["facet"]
                 + " facet undischarged while the composition claims "
                 + ", ".join("profiles." + profile for profile in required) + "; a claim the review "
                 "names for itself is discharged by the path it binds, and this path states no "
                 "declaration of that facet on any contract it walks")
